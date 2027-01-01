"""Offline format/linkage inventory; no installation, downloads, or use of a GPU.
Run from an extracted FlowCut root: python scripts/audit-package.py --csv ledger.csv --summary summary.json
Optional --zip checks the exact archive against the verified extracted files.
Requires Python/Pillow and Node, plus ffmpeg/ffprobe and fontconfig for media decoding.
"""
import argparse, ast, csv, hashlib, io, json, re, shutil, stat, subprocess, sys, tempfile, wave, zipfile
from collections import Counter
from html.parser import HTMLParser
from pathlib import Path, PurePosixPath
from urllib.parse import unquote, urlsplit

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from flowcut import motion, projectflow, resources

def unique_json(p):
    def pairs(items):
        out={}
        for k,v in items:
            if k in out:raise ValueError("Duplicate JSON key "+k)
            out[k]=v
        return out
    return json.loads(p.read_text(encoding="utf-8-sig"),object_pairs_hook=pairs,parse_constant=lambda x: (_ for _ in ()).throw(ValueError("Non-finite JSON "+x)))

def command(args):
    p=subprocess.run(list(map(str,args)),capture_output=True,text=True,timeout=90)
    if p.returncode:raise ValueError(f"{args[0]}: {p.stderr[-300:] or 'nonzero exit'}")
    return p.stdout

def text(p):return p.read_text(encoding="utf-8-sig")
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def check(ok,message):
    if not ok:raise ValueError(message)
class HTML(HTMLParser):
    def __init__(self):super().__init__();self.scripts=[];self.current=None;self.refs=[];self.tags=set()
    def handle_starttag(self,tag,attrs):
        self.tags.add(tag);a=dict(attrs)
        if tag=="script":
            if "src" in a:self.refs.append(a["src"])
            else:self.current=[]
    def handle_endtag(self,tag):
        if tag=="script" and self.current is not None:self.scripts.append("".join(self.current));self.current=None
    def handle_data(self,data):
        if self.current is not None:self.current.append(data)

def check_format(p):
    ext=p.suffix.lower(); rel=p.relative_to(ROOT).as_posix()
    if ext==".json":unique_json(p);return "JSON parsed; unique keys"
    if ext==".py":ast.parse(text(p),filename=rel);return "Python AST parsed"
    if ext==".mjs":command(["node","--check",p]);return "JavaScript module parsed"
    if ext==".svg":resources.safe_svg(p.read_bytes());return "XML parsed; safe SVG policy"
    if ext in (".png",".jpg",".jpeg"):
        from PIL import Image
        with Image.open(p) as im:im.verify()
        with Image.open(p) as im:im.load();check(im.width>0 and im.height>0,"Empty image")
        return "Pillow verified and decoded"
    if ext==".wav":
        with wave.open(str(p),"rb") as w:
            check(w.getnframes()>0 and w.getframerate()>0,"Empty WAV")
            check(len(w.readframes(w.getnframes()))==w.getnframes()*w.getnchannels()*w.getsampwidth(),"Truncated WAV")
        return "WAV header and full PCM decoded"
    if ext==".ogg":
        command(["ffprobe","-v","error","-show_streams","-of","json",p])
        command(["ffmpeg","-v","error","-xerror","-i",p,"-f","null","-"])
        return "FFprobe parsed; FFmpeg fully decoded"
    if ext==".woff2":
        b=p.read_bytes();check(b[:4]==b"wOF2" and int.from_bytes(b[8:12],"big")==len(b),"Invalid WOFF2 header/length")
        family=command(["fc-scan","--format","%{family}",p]);check(bool(family.strip()),"No font face")
        return "WOFF2 length and font face verified"
    if ext==".csv":
        with p.open(encoding="utf-8-sig",newline="") as f:
            rows=list(csv.reader(f,strict=True));check(bool(rows),"Empty CSV")
            check(all(len(r)==len(rows[0]) for r in rows),"CSV row width mismatch")
        return "CSV parsed; consistent columns"
    if ext==".html":
        h=HTML();h.feed(text(p));h.close();check({"html","head","body"}<=h.tags,"Incomplete HTML document")
        with tempfile.TemporaryDirectory() as d:
            for i,s in enumerate(h.scripts):
                f=Path(d)/f"script{i}.mjs";f.write_text(s);command(["node","--check",f])
        # Inline module imports are part of the dependency graph too.
        for script in h.scripts:
            h.refs.extend(re.findall(r"""from\s+['"]([^'"]+)['"]""",script))
        missing=[r for r in h.refs if not urlsplit(r).scheme and not (p.parent/r).is_file()]
        allowed={"./vendor/gsap.min.js","./flowcut-motion/motion.mjs"}
        check(all(r in allowed and rel=="examples/hyperframes-demo.html" for r in missing),"Unexpected absent HTML script/module: "+str(missing))
        return "HTML + inline JS parsed; module links checked"+("; demo requires staged GSAP and motion helper" if missing else "")
    if ext==".md":
        content=text(p);check("\x00" not in content,"NUL in Markdown")
        visible=re.sub(r"```.*?```","",content,flags=re.S)
        for target in re.findall(r"(?<!!)\[[^\]\n]+\]\(([^)\s]+)\)",visible):
            url=urlsplit(target)
            if url.scheme or url.netloc or not url.path:continue
            dest=(p.parent/unquote(url.path)).resolve()
            check(dest.is_relative_to(ROOT) and dest.exists(),"Broken local Markdown link: "+target)
        return "UTF-8 Markdown; explicit local links checked"
    if ext==".ps1":
        check(bool(text(p).strip()),"Empty PowerShell script")
        if shutil.which("pwsh"):
            script='[void][System.Management.Automation.Language.Parser]::ParseFile($args[0],[ref]$null,[ref]$errors); if ($errors) { $errors; exit 1 }'
            command(["pwsh","-NoProfile","-Command","$errors=$null; "+script,p])
            return "PowerShell parser passed; not executed"
        return "STATIC ONLY: UTF-8; PowerShell parser/Windows unavailable"
    if ext==".txt" or p.name in (".gitignore",".gitkeep"):
        check("\x00" not in text(p),"NUL in text")
        return "UTF-8 text"
    raise ValueError("No format check configured for "+ext)

def main():
    ap=argparse.ArgumentParser();ap.add_argument("--csv",required=True,type=Path);ap.add_argument("--summary",required=True,type=Path);ap.add_argument("--zip",type=Path);a=ap.parse_args()
    files=sorted(p for p in ROOT.rglob("*") if p.is_file() and "__pycache__" not in p.parts and p.suffix!=".pyc" and ".git" not in p.parts)
    ledger=[];errors=[];manifests={};assets={}
    def registry(rel):return unique_json(ROOT/rel)
    for folder in (ROOT/"asset-library/resource-cache").iterdir():
        if not folder.is_dir() or not (folder/"manifest.json").is_file():continue
        m=resources.verified_manifest(folder)
        manifests[(folder/"manifest.json").relative_to(ROOT).as_posix()]=folder.name
        for item in m["items"]:
            for key in ("path","license_file"):assets[(folder/item[key]).relative_to(ROOT).as_posix()]=folder.name
    def linkage():
        upstream=registry("registry/upstreams.json")["entries"];ids={x["id"] for x in upstream}
        check(len(ids)==len(upstream),"Duplicate upstream ID")
        routes=registry("registry/routing.json");check(all(x in ids for k,values in routes.items() if k!="rules" for x in values),"Unknown upstream route")
        catalogue=registry("registry/resource-catalog.json")["entries"];cids={x["id"] for x in catalogue}
        check(len(cids)==len(catalogue),"Duplicate catalogue ID")
        with (ROOT/"docs/RESOURCE_CATALOGUE.csv").open(encoding="utf-8-sig",newline="") as f:csv_ids=[x["id"] for x in csv.DictReader(f)]
        check(len(csv_ids)==len(cids) and set(csv_ids)==cids,"CSV catalogue IDs differ")
        packs=registry("registry/resource-packs.json")["packs"];check(len({x["id"] for x in packs})==len(packs) and all(x["id"] in cids for x in packs),"Pack registry mismatch")
        builtin=registry("registry/styles.json")["styles"];check(len({x["id"] for x in builtin})==len(builtin),"Duplicate built-in profile")
        recipes={r["id"] for r in motion.registry()["recipes"]}
        profiles=projectflow.list_styles()
        check(len(profiles)==len(builtin)+len(list((ROOT/"style-profiles").glob("*.json"))),"Bundled profiles not all selectable (run without external styles)")
        check(all(x["id"] in (ROOT/"docs/FLOWCUT_PROFILES.md").read_text() for x in profiles),"Profile missing from catalogue")
        for x in builtin+[unique_json(p) for p in (ROOT/"style-profiles").glob("*.json")]:
            check(all(i in recipes for group in x.get("recipe_mapping",{}).values() for i in group),"Profile recipe ID unknown")
        check(motion.verify_registry()["passed"],"Motion registry invalid")
        check(resources.verify_registry()["passed"],"Resource registry invalid")
        return {"profiles":len(profiles),"motion_recipes":len(recipes),"upstreams":len(ids),"catalogue_records":len(cids),"pinned_packs":len(packs),"starter_manifests":len(manifests)}
    try:links=linkage()
    except Exception as e:errors.append("Registry linkage: "+str(e));links={}
    for p in files:
        rel=p.relative_to(ROOT).as_posix(); group="starter asset / notice: "+assets[rel] if rel in assets else "starter manifest: "+manifests[rel] if rel in manifests else rel.split("/")[0] if "/" in rel else "root contract"
        try:
            check(not p.is_symlink() and p.resolve().is_relative_to(ROOT),"Unsafe file path")
            detail=check_format(p);status="STATIC ONLY" if detail.startswith("STATIC ONLY") else "PASS"
        except Exception as e:status="FAIL";detail=str(e);errors.append(rel+": "+detail)
        ledger.append({"path":"FlowCut/"+rel,"bytes":p.stat().st_size,"sha256":sha(p),"format_status":status,"verification":detail,"integration_group":group})
    if a.zip:
        try:
            with zipfile.ZipFile(a.zip) as z:
                rows=[i for i in z.infolist() if not i.is_dir()]
                names=[i.filename for i in rows]
                check(z.testzip() is None,"Archive CRC failure")
                check(len(names)==len(set(n.casefold() for n in names)),"Duplicate/case-colliding archive path")
                check(all(not PurePosixPath(n).is_absolute() and ".." not in PurePosixPath(n).parts and "\\" not in n for n in names),"Unsafe archive path")
                check(not any(stat.S_ISLNK(i.external_attr>>16) for i in rows),"Archive symlink")
                check(set(names)=={r["path"] for r in ledger},"Archive/extraction file list mismatch")
                for r in ledger:check(hashlib.sha256(z.read(r["path"])).hexdigest()==r["sha256"],"Archive byte mismatch: "+r["path"])
        except Exception as e:errors.append("ZIP: "+str(e))
    with a.csv.open("w",newline="",encoding="utf-8-sig") as f:
        writer=csv.DictWriter(f,fieldnames=list(ledger[0]));writer.writeheader();writer.writerows(ledger)
    summary={"passed":not errors,"files":len(ledger),"statuses":dict(Counter(r["format_status"] for r in ledger)),"extensions":dict(Counter(Path(r["path"]).suffix or "(none)" for r in ledger)),"linkage":links,"errors":errors,"zip_verified":bool(a.zip) and not any(e.startswith("ZIP:") for e in errors)}
    a.summary.write_text(json.dumps(summary,indent=2)+"\n");print(json.dumps(summary,indent=2));return 0 if not errors else 1
if __name__=="__main__":sys.exit(main())
