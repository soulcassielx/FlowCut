"""Resource registry, inert-only pack extraction, curated lazy downloads and per-job review.
No plugin execution; no music access; CPU I/O/metadata only, CUDA relevance in catalog.py.
"""
import base64, hashlib, io, json, re, shutil, tarfile, tempfile, urllib.parse, urllib.request, wave
from pathlib import Path, PurePosixPath
from xml.etree import ElementTree as ET
from .common import ROOT, read, write, digest, utc, inspect_media
from .plan import mark, require_stage

ROLES={"texture","background","overlay","icon","font","sfx","ambience","image","footage","illustration"}
VISUAL={"texture","background","overlay","image","footage","illustration"}
RASTER={".png",".jpg",".jpeg",".webp",".gif"}
AUDIO={".wav",".ogg",".oga",".opus",".flac",".mp3",".m4a"}
FONTS={".woff2",".woff",".ttf",".otf"}
VIDEOS={".mp4",".webm",".mov",".ogv"}
SAFE_TAGS={"svg","g","path","rect","circle","ellipse","line","polyline","polygon","title","desc"}
SAFE_ATTRS={"width","height","viewBox","fill","fill-rule","clip-rule","stroke","stroke-width","stroke-linecap","stroke-linejoin","stroke-miterlimit","stroke-dasharray","stroke-dashoffset","stroke-opacity","fill-opacity","opacity","d","x","y","x1","x2","y1","y2","cx","cy","r","rx","ry","points","transform","class","id","aria-hidden","data-slot","role","focusable","xmlns"}
SFX_NAMES=re.compile(r"^(?:click|switch|tick|toggle|drop|close|glass|select|pop|mouseclick|mouserelease|impact|back|open|tap)[_0-9.-]",re.I)
BAD_SOUND=re.compile(r"\b(?:song|music|melody|anthem|concert|soundtrack|instrumental|jingle|remix|vocals)\b",re.I)
def cfg():
    d=read(ROOT/"config/resources.json")
    for k,m in {"max_download_bytes":128*1024**2,"max_pack_expanded_bytes":512*1024**2,"max_pack_members":40000,"max_lazy_fetches_per_run":12,"timeout_seconds":120}.items():
        if type(d[k]) is not int or not 0<d[k]<=m:raise ValueError("Invalid resource budget: "+k)
    if d["texture_resolution"] not in ("1k","2k"):raise ValueError("Use 1k or 2k JPG textures")
    if d["cache_directory"]!="asset-library/resource-cache":raise ValueError("Resource cache must remain in asset-library/resource-cache")
    return d
def cache():
    from .shared import cache_path
    return cache_path("resources",ROOT/cfg()["cache_directory"])
def entries():
    rows=read(ROOT/"registry/resource-catalog.json")["entries"]
    result={r["id"]:r for r in rows}
    if len(result)!=len(rows):raise ValueError("Duplicate resource registry ID")
    return result
def packs():
    rows=read(ROOT/"registry/resource-packs.json")["packs"]
    result={r["id"]:r for r in rows}
    if len(result)!=len(rows):raise ValueError("Duplicate pack ID")
    return result
def safe_id(x):
    if not isinstance(x,str) or not re.fullmatch(r"[a-zA-Z0-9][a-zA-Z0-9_-]{0,149}",x):raise ValueError("Unsafe resource ID")
    return x
def target_for(id):return cache()/safe_id(id)
def checked_url(url,host,prefix="/"):
    u=urllib.parse.urlsplit(url)
    if u.scheme!="https" or u.hostname!=host or u.username or u.password or u.port not in (None,443) or not u.path.startswith(prefix) or "\\" in url or any(ord(x)<32 for x in url) or ".." in urllib.parse.unquote(u.path).split("/"):
        raise ValueError("Resource URL outside approved provider")
    return url
class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self,*args,**kwargs):raise ValueError("Unexpected provider redirect; inspect official source")
def fetch_bytes(url,host,prefix,limit=None):
    c=cfg()
    if not c["enabled"]:raise RuntimeError("Resource retrieval disabled")
    checked_url(url,host,prefix)
    ceiling=min(limit or c["max_download_bytes"],c["max_download_bytes"])
    req=urllib.request.Request(url,headers={"User-Agent":"FlowCut/0.3 (local editing asset resource manager)","Accept":"*/*"})
    opener=urllib.request.build_opener(NoRedirect())
    with opener.open(req,timeout=c["timeout_seconds"]) as r:
        checked_url(r.geturl(),host,prefix)
        if r.headers.get("Content-Length") and int(r.headers["Content-Length"])>ceiling:raise ValueError("Resource exceeds byte budget")
        b=r.read(ceiling+1)
    if len(b)>ceiling:raise ValueError("Resource exceeds byte budget")
    return b
def verify_pack(data,p):
    if p.get("size") is not None and len(data)!=p["size"]:raise ValueError("Pack size mismatch")
    if p.get("integrity"):
        expected="sha512-"+base64.b64encode(hashlib.sha512(data).digest()).decode()
        if expected!=p["integrity"]:raise ValueError("Pack integrity mismatch")
    elif hashlib.sha256(data).hexdigest()!=p.get("sha256"):raise ValueError("Pack SHA256 mismatch")
def safe_svg(b):
    if len(b)>200_000 or b"<!DOCTYPE" in b.upper() or b"<!ENTITY" in b.upper():raise ValueError("Unsafe SVG declaration/size")
    r=ET.fromstring(b)
    if r.tag.split("}")[-1]!="svg":raise ValueError("Not an SVG")
    for n in r.iter():
        if n.tag.split("}")[-1] not in SAFE_TAGS:raise ValueError("Unsupported SVG tag")
        for k,v in n.attrib.items():
            if k.split("}")[-1] not in SAFE_ATTRS or re.search(r"url\s*\(|https?:|javascript:|data:|@import",v,re.I):raise ValueError("Unsafe SVG attribute")
    return True
def verify_bytes(b,kind,ext):
    if kind=="icon" or ext==".svg":safe_svg(b)
    elif ext in FONTS:
        if b[:4] not in (b"wOF2",b"wOFF",b"\x00\x01\x00\x00",b"OTTO",b"true"):raise ValueError("Invalid font signature")
    elif kind=="sfx" and ext==".wav":
        with wave.open(io.BytesIO(b),"rb") as w:
            if not 0<w.getnframes()/w.getframerate()<=30:raise ValueError("Invalid SFX duration")
    elif ext in RASTER:
        from PIL import Image
        with Image.open(io.BytesIO(b)) as im:
            if not (0<im.width<=8192 and 0<im.height<=8192 and im.width*im.height<=40_000_000):raise ValueError("Invalid raster dimensions")
            im.verify()
    else:raise ValueError("Unexpected resource file type")
def selected_member(p,name):
    n=PurePosixPath(name);suffix=n.suffix.lower();parts=n.parts
    if p["kind"]=="font":
        # Inert WOFF2 Latin/Tamil (and symbols when relevant); preserve each weight/style.
        return suffix==".woff2" and "files" in parts and bool(re.search(r"-(?:latin|latin-ext|tamil|symbols|all)-",n.name))
    if p["kind"]=="icon":
        return suffix==".svg" and (
            p["package"]=="lucide-static" and len(parts)>2 and parts[-2]=="icons" or
            p["package"]=="heroicons" and ("outline" in parts or "solid" in parts) or
            p["package"]=="@tabler/icons" and ("outline" in parts or "filled" in parts))
    return suffix==".wav" and SFX_NAMES.match(n.name) is not None and not BAD_SOUND.search(n.stem)
def tokens(s):
    return set(re.findall(r"[\w]+",str(s).lower().replace("_"," ").replace("-"," "),re.UNICODE))-{"a","the","of","for","and","1k","2k","icon","resource"}
def item(id,kind,relative,b,row,license_rel,member=None):
    sha=hashlib.sha256(b).hexdigest()
    stem=Path(relative).stem
    tags=sorted(tokens(stem+" "+(row["name"] if kind!="icon" else "")+" "+" ".join(row["tags"] if kind!="icon" else [])))
    # Individual IDs include source pack + relative path to preserve license provenance across identical bytes.
    ident="r-"+hashlib.sha256((id+"/"+relative+":"+sha).encode()).hexdigest()[:32]
    return {"id":ident,"source_id":id,"name":stem,"kind":kind,"path":relative,"sha256":sha,"size":len(b),"license":row["license"],"license_url":row["terms"],"source_url":row["source"],"creator":row.get("provider","See publisher"),"tags":tags,"license_file":license_rel,"member":member,"status":"candidate"}
def manifest_fingerprint(m):
    # Pin the actual bundled resource identities, provenance and SHA256s, not install timestamp.
    return hashlib.sha256(json.dumps({"source_id":m["source_id"],"version":m["version"],"items":sorted(m["items"],key=lambda x:x["id"])},sort_keys=True,ensure_ascii=False,separators=(",",":")).encode()).hexdigest()
def verified_manifest(folder,full=True):
    if not (folder/"manifest.json").is_file():raise ValueError("Resource cache manifest missing")
    m=read(folder/"manifest.json");id=folder.name
    if m.get("source_id")!=id or id not in entries():raise ValueError("Invalid cache registry identity")
    row=entries()[id]
    if row["mode"]=="pinned-pack":
        if m.get("version")!=packs()[id]["version"]:raise ValueError("Resource version differs from approved pin")
    elif row["mode"]=="pinned-sfx":
        if m.get("version")!=row["version"]:raise ValueError("SFX pin differs")
    elif row["mode"]=="built-in":
        if m.get("version")!="1":raise ValueError("Original pack version differs")
    elif row["mode"]!="poly-api":raise ValueError("Unapproved cache source")
    if not m.get("items"):raise ValueError("Empty resource cache")
    lock=ROOT/"registry/starter-lock.json"
    if lock.exists():
        expected=read(lock).get("manifests",{}).get(id)
        if expected and manifest_fingerprint(m)!=expected:raise ValueError("Starter manifest differs from delivered integrity lock; inspect version drift")
    paths=set();ids=set()
    for x in m["items"]:
        if x["source_id"]!=id or x["license"]!=row["license"] or x["source_url"]!=row["source"] or x["license_url"]!=row["terms"] or x["id"] in ids:raise ValueError("Resource provenance mismatch")
        for key in ("path","license_file"):
            raw=folder/x[key];f=raw.resolve()
            if not f.is_relative_to(folder.resolve()) or not f.is_file() or raw.is_symlink() or any(q.is_symlink() for q in raw.parents if q!=folder and q.is_relative_to(folder)):raise ValueError("Unsafe cached resource")
        if full and (digest(folder/x["path"])!=x["sha256"] or digest(folder/x["license_file"])!=x["license_sha256"]):raise ValueError("Resource bytes/notice changed")
        expected="r-"+hashlib.sha256((id+"/"+x["path"]+":"+x["sha256"]).encode()).hexdigest()[:32]
        if x["id"]!=expected or x["path"] in paths:raise ValueError("Invalid/duplicate cached member identity")
        paths.add(x["path"]);ids.add(x["id"])
    return m
def extract_pack(p,data,folder):
    verify_pack(data,p);row=entries()[p["id"]];c=cfg();items=[];notices=[];used=0;members=0;seen=set()
    with tarfile.open(fileobj=io.BytesIO(data),mode="r:gz") as t:
        for m in t:
            members+=1;used+=m.size
            if members>c["max_pack_members"] or used>c["max_pack_expanded_bytes"]:raise ValueError("Expanded package budget exceeded")
            n=PurePosixPath(m.name)
            if n.is_absolute() or ".." in n.parts or "\\" in m.name or ":" in m.name or m.issym() or m.islnk():raise ValueError("Unsafe package member")
            if not m.isfile():continue
            if re.fullmatch(r"(?:license|licence|ofl)(?:\.(?:txt|md))?",n.name,re.I):
                if m.size<=100_000:notices.append(t.extractfile(m).read())
                continue
            if not selected_member(p,m.name):continue
            if m.size>8*1024**2:continue
            b=t.extractfile(m).read()
            try:verify_bytes(b,p["kind"],n.suffix.lower())
            except (ValueError,ET.ParseError,wave.Error,EOFError):continue
            # No JS, CSS scripts, symlinks or raw tar paths installed. unique safe name.
            name=re.sub(r"[^a-zA-Z0-9_.-]","-",n.name)
            if p["kind"]=="icon" and n.parts[-2] in ("outline","solid","filled"):name=n.parts[-2]+"-"+("-".join(n.parts[-3:-2])+"-" if n.parts[-3].isdigit() else "")+name
            rel="files/"+name
            if rel in seen:continue
            seen.add(rel);dest=folder/rel;dest.parent.mkdir(parents=True,exist_ok=True);dest.write_bytes(b)
            items.append(item(p["id"],p["kind"],rel,b,row,"LICENSE.txt",m.name))
    if not notices or not items:raise ValueError("Pack missing license or supported safe assets")
    notice=b"\n\n".join(dict.fromkeys(notices))
    keywords={"ISC":b"ISC","MIT":b"MIT","OFL-1.1":b"OPEN FONT LICENSE","CC0-1.0":b"CC0"}
    if keywords[p["license"]] not in notice.upper():raise ValueError("Package license text does not match verified license")
    (folder/"LICENSE.txt").write_bytes(notice)
    for x in items:x["license_sha256"]=digest(folder/"LICENSE.txt")
    return {"source_id":p["id"],"version":p["version"],"items":items,"packed_sha256":hashlib.sha256(data).hexdigest(),"time":utc()}
def poly_get(row,folder):
    k=row["asset_key"];safe_id(k);res=cfg()["texture_resolution"]
    url="https://api.polyhaven.com/files/"+k
    data=json.loads(fetch_bytes(url,"api.polyhaven.com","/files/",4*1024*1024))
    f=data.get("Diffuse",data.get("diff",{})).get(res,{}).get("jpg")
    if not isinstance(f,dict) or type(f.get("size")) is not int or f["size"]<=0 or not re.fullmatch(r"[0-9a-f]{32}",f.get("md5","")):raise ValueError("No verified diffuse JPG at requested resolution")
    checked_url(f["url"],"dl.polyhaven.org","/file/ph-assets/Textures/")
    b=fetch_bytes(f["url"],"dl.polyhaven.org","/file/ph-assets/Textures/",f["size"])
    if len(b)!=f["size"] or hashlib.md5(b).hexdigest()!=f["md5"]:raise ValueError("Texture integrity mismatch")
    verify_bytes(b,"texture",".jpg")
    rel="files/"+k+"-"+res+".jpg";(folder/"files").mkdir();(folder/rel).write_bytes(b)
    (folder/"LICENSE.txt").write_text("CC0-1.0: https://creativecommons.org/publicdomain/zero/1.0/\nAsset licence: https://polyhaven.com/license\nPowered by Poly Haven (https://polyhaven.com).\nSource: "+row["source"]+"\n",encoding="utf-8")
    x=item(row["id"],"texture",rel,b,row,"LICENSE.txt");x["license_sha256"]=digest(folder/"LICENSE.txt");x["provider_md5"]=f["md5"];x["download_url"]=f["url"]
    return {"source_id":row["id"],"version":res,"items":[x],"time":utc()}
def pinned_sfx_get(row,folder):
    b=fetch_bytes(row["raw_url"],"raw.githubusercontent.com","/Barty-Bart/motion-graphics/"+row["version"]+"/skills/sound-effects/sfx/kit/",1_000_000)
    h=hashlib.sha1(b"blob "+str(len(b)).encode()+b"\0"+b).hexdigest()
    if h!=row["git_blob_sha1"] or len(b)!=row["size"] or b[:4]!=b"OggS":raise ValueError("Pinned non-musical sound integrity mismatch")
    rel="files/"+row["id"]+".ogg";(folder/"files").mkdir();f=folder/rel;f.write_bytes(b)
    m=inspect_media(f)
    if not m["has_audio"] or m["video_codec"] or not 0<m["duration"]<=30:raise ValueError("Invalid SFX payload")
    (folder/"LICENSE.txt").write_text("CC0-1.0 — "+row["provider"]+"\nOriginal: "+row["source"]+"\nTerms: "+row["terms"]+"\nEdited OGG redistribution provenance: "+row["distribution"]+"\n",encoding="utf-8")
    x=item(row["id"],"sfx",rel,b,row,"LICENSE.txt");x["license_sha256"]=digest(folder/"LICENSE.txt")
    return {"source_id":row["id"],"version":row["version"],"items":[x],"time":utc()}
def built_in_get(row,folder):
    from .design_assets import generate
    (folder/"files").mkdir()
    (folder/"LICENSE.txt").write_text("Original FlowCut static design surfaces; CC0-1.0 dedication. https://creativecommons.org/publicdomain/zero/1.0/\nGenerated by flowcut/design_assets.py; no third-party material.\n",encoding="utf-8")
    items=[]
    for name,kind,im,tags in generate():
        rel="files/"+name+".png";im.save(folder/rel,optimize=True);b=(folder/rel).read_bytes()
        verify_bytes(b,kind,".png");x=item(row["id"],kind,rel,b,row,"LICENSE.txt")
        x["tags"]=sorted(tokens(name+" "+" ".join(tags)));x["license_sha256"]=digest(folder/"LICENSE.txt");items.append(x)
    return {"source_id":row["id"],"version":"1","items":items,"time":utc()}
def sync_one(id):
    allrows=entries();row=allrows[safe_id(id)]
    if row["mode"] in ("pack-member","built-in-member"):return sync_one(row["pack_id"])
    if row["mode"] not in ("pinned-pack","poly-api","pinned-sfx","built-in"):raise ValueError("Manual or original resource; use source link and verify per item")
    dest=target_for(id)
    if dest.exists():return {"source_id":id,"status":"cached","items":len(verified_manifest(dest)["items"])}
    cache().mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(prefix=".resource-",dir=cache()) as tmp:
        folder=Path(tmp)/id;folder.mkdir()
        if row["mode"]=="poly-api":m=poly_get(row,folder)
        elif row["mode"]=="pinned-sfx":m=pinned_sfx_get(row,folder)
        elif row["mode"]=="built-in":m=built_in_get(row,folder)
        else:
            p=packs()[id];u=urllib.parse.urlsplit(p["url"])
            host="registry.npmjs.org" if p.get("package") else "codeload.github.com"
            prefix="/"+p["package"]+"/-/" if p.get("package") else "/Calinou/"
            b=fetch_bytes(p["url"],host,prefix)
            m=extract_pack(p,b,folder)
        write(folder/"manifest.json",m)
        verified_manifest(folder)
        folder.rename(dest)
    return {"source_id":id,"status":"downloaded","items":len(m["items"]),"credit":cfg()["poly_haven_credit"] if row["mode"]=="poly-api" else None}
def sync(ids=None,starter=False):
    ids=(cfg()["starter_ids"] if starter else [])+list(ids or [])
    if not ids:raise ValueError("Choose --starter or explicit --id; never downloads the entire catalogue")
    result=[]
    for id in dict.fromkeys(ids):
        try:result.append(sync_one(id))
        except Exception as e:result.append({"source_id":id,"status":"blocked","reason":str(e)[:300]})
    return {"passed":all(x["status"]!="blocked" for x in result),"results":result}
def inventory():
    result=[]
    if cache().exists():
        for f in sorted(cache().iterdir()):
            if not f.is_dir() or f.name.startswith("."):continue
            try:
                for x in verified_manifest(f,False)["items"]:result.append({**x,"cache_folder":f.name})
            except (OSError,ValueError,KeyError,TypeError):continue
    return result
def categories(role):
    return {"background":{"background","texture","image"},"overlay":{"overlay","texture"},"image":{"image","illustration"},"footage":{"footage","background"},"ambience":{"sfx"}}.get(role,{role})
def relevance(query,fields):
    a=tokens(query);b=tokens(fields)
    return len(a&b)/len(a) if a else 0
def search(query,role=None,limit=10):
    cats=categories(role) if role else None
    hits=[]
    for x in inventory():
        if not cats or x["kind"] in cats:
            v=relevance(query,x["name"]+" "+" ".join(x["tags"]))
            if v>0:hits.append({**x,"score":round(v,3)})
    hits.sort(key=lambda x:(-x["score"],x["id"]))
    leads=[]
    for x in entries().values():
        if not cats or x["category"] in cats:
            v=relevance(query,x["name"]+" "+" ".join(x["tags"]))
            if v>0:leads.append({**x,"score":round(v,3)})
    leads.sort(key=lambda x:(-x["score"],x["mode"] not in ("poly-api","pinned-pack","pack-member","pinned-sfx","built-in","built-in-member"),x["id"]))
    return {"query":query,"role":role,"installed_candidates":hits[:limit],"catalogue_candidates":leads[:limit],"credit":cfg()["poly_haven_credit"],"note":"Metadata shortlist; inspect actual content. CUDA CLIP/CLAP used for selected B-roll/SFX by main catalog."}
def request_inputs(p):
    return {f:digest(p/f) if (p/f).is_file() else None for f in ("analysis/transcript.json","analysis/visual-queries.json","input/RESEARCH.md")}
def prepare(p):
    require_stage(p,"transcript")
    src=p/"analysis/visual-queries.json";rows=read(src) if src.exists() else []
    tr=read(p/"analysis/transcript.json")
    requests=[{"segment":"global","role":"font","query":"noto sans tamil" if tr.get("language")=="ta" else "inter","purpose":"Readable caption/headline baseline; director may choose another style."}]
    for r in rows:
        for x in r.get("resources",[]) if isinstance(r.get("resources"),list) else []:
            if isinstance(x,dict) and x.get("role") in ROLES and isinstance(x.get("query"),str) and x["query"].strip():
                requests.append({"segment":r["segment"],"role":x["role"],"query":x["query"][:160],"purpose":str(x.get("purpose","Research-grounded scene request"))[:300]})
        if r.get("sound") and r.get("sound_role") in ("sfx","ambience"):
            requests.append({"segment":r["segment"],"role":r["sound_role"],"query":r["sound"][:160],"purpose":"Narration cue; audition and mix under speech."})
    requests=list({(str(x["segment"]),x["role"],x["query"]):x for x in requests}.values())
    write(p/"analysis/resource-requests.json",requests)
    write(p/"analysis/resource-context.json",request_inputs(p))
    mark(p,"matches","pending",{"reason":"New resource requests; resolve, approve, index/match again"})
    return {"requests":len(requests),"path":"analysis/resource-requests.json","note":"Editor may add/remove scene-specific needs; no random decoration."}
def resolve(p,fetch_missing=False):
    require_stage(p,"transcript")
    context=p/"analysis/resource-context.json"
    if not context.is_file() or read(context)!=request_inputs(p):raise ValueError("Resource requests are stale; resource-prepare again")
    requests=read(p/"analysis/resource-requests.json")
    results=[];attempts=0;budget=cfg()["max_lazy_fetches_per_run"];synced=set()
    for q in requests:
        if q.get("role") not in ROLES or not isinstance(q.get("query"),str) or not q["query"].strip():raise ValueError("Invalid resource request")
        s=search(q["query"],q["role"],8);download=None
        local=local_candidates(p,q["role"],q["query"])
        if fetch_missing and not any(x["score"]>=.65 for x in local+s["installed_candidates"]) and attempts<budget:
            candidate=next((x for x in s["catalogue_candidates"] if x["mode"] in ("poly-api","pinned-pack","pack-member","pinned-sfx","built-in","built-in-member") and x["score"]>=.5 and x.get("pack_id",x["id"]) not in synced),None)
            # Installed Lucide library is searched per icon, not by pack title.
            fallback="icon-lucide-static" if q["role"]=="icon" and not target_for("icon-lucide-static").exists() else None
            if candidate or fallback:
                id=candidate.get("pack_id",candidate["id"]) if candidate else fallback
                synced.add(id);attempts+=1;download=sync([id]);s=search(q["query"],q["role"],8)
        results.append({"request":q,"local_candidates":local,"shortlist":s,"download":download,"fallback":"Director composes original graphics or omits optional SFX; manual source if suitable."})
    write(p/"analysis/resource-matches.json",{"requests_sha256":digest(p/"analysis/resource-requests.json"),"context_sha256":digest(context),"requests":results,"download_attempts":attempts,"credit":cfg()["poly_haven_credit"]})
    mark(p,"matches","pending",{"reason":"Resource candidates changed; rematch after actual approvals"})
    return {"requests":len(results),"download_attempts":attempts,"file":"analysis/resource-matches.json"}
def ensure_ready(p,fetch_missing=True):
    """Auto-source integration: refresh only changed inputs/requests; never auto-approve."""
    ctx=p/"analysis/resource-context.json";req=p/"analysis/resource-requests.json";hits=p/"analysis/resource-matches.json"
    prepared=False
    if not ctx.is_file() or not req.is_file() or read(ctx)!=request_inputs(p):
        prepare(p);prepared=True
    current=read(hits) if hits.is_file() else {}
    if prepared or current.get("requests_sha256")!=digest(req) or current.get("context_sha256")!=digest(ctx):
        return {"status":"resolved",**resolve(p,fetch_missing and cfg()["enabled"])}
    return {"status":"current","file":"analysis/resource-matches.json","note":"Review shortlist and use-resource before timeline."}
def approved(p):
    f=p/"analysis/selected-resources.json";return read(f) if f.exists() else {}
def approve(p,asset_id,role,basis,reviewed=False):
    if not reviewed or len(basis.strip())<12 or role not in ROLES:raise ValueError("Actual content/license review and concrete basis are mandatory")
    require_stage(p,"transcript")
    x=next((a for a in inventory() if a["id"]==asset_id),None)
    if not x or x["kind"] not in categories(role):raise ValueError("Resource type mismatch or unknown cache asset")
    if role=="ambience" and x["kind"]=="sfx":raise ValueError("UI sound is not ambience")
    folder=target_for(x["cache_folder"]);src=folder/x["path"];notice=folder/x["license_file"]
    if digest(src)!=x["sha256"] or digest(notice)!=x["license_sha256"]:raise ValueError("Cached resource changed; re-sync")
    return snapshot(p,src,notice,x,role,basis)
def snapshot(p,src,notice,x,role,basis):
    src=Path(src);ident=safe_id(x["id"]);dest=p/"input/resources"/ident;dest.mkdir(parents=True,exist_ok=True)
    f=dest/("asset"+src.suffix.lower());lic=dest/"LICENSE.txt"
    shutil.copy2(src,f);shutil.copy2(notice,lic)
    record={**x,"project_path":f.relative_to(p).as_posix(),"project_license":lic.relative_to(p).as_posix(),"role":role,"reviewed":True,"basis":basis,"reviewed_at":utc()}
    data=approved(p);data[ident]=record;write(p/"analysis/selected-resources.json",data)
    if role in ("sfx","ambience"):
        # Only chosen sounds enter main CLAP catalog; never embed thousands of static design assets.
        a=p/"input/researched/resource-audio"/(ident+src.suffix.lower());a.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(f,a)
        write(a.with_suffix(a.suffix+".json"),{"rights":"licensed","rights_basis":basis,"source_url":x["source_url"],"license":x["license"],"license_url":x["license_url"],"creator":x["creator"],"title":x.get("name",ident),"sound_role":role,"tags":x["tags"],"resource_id":ident,"provider":"flowcut-resource","sha256":x["sha256"]})
        record["catalog_id"]=x["sha256"][:24];write(p/"analysis/selected-resources.json",data)
    mark(p,"catalog","pending",{"reason":"Approved selected resource; re-index and match"})
    return {"resource_id":ident,"role":role,"catalog_id":record.get("catalog_id"),"project_path":record["project_path"]}
def check_record(p,rec):
    if not rec.get("reviewed") or not rec.get("basis") or not rec.get("license") or not rec.get("license_url"):raise ValueError("Resource not reviewed")
    f=(p/rec["project_path"]).resolve();lic=(p/rec["project_license"]).resolve();base=(p/"input/resources").resolve()
    if not f.is_relative_to(base) or not lic.is_relative_to(base) or not f.is_file() or not lic.is_file() or digest(f)!=rec["sha256"] or digest(lic)!=rec["license_sha256"]:raise ValueError("Selected resource or notice changed")
    return f,lic
def timeline_ids(t):
    ids=set()
    for s in t.get("shots",[]):
        for x in [s]+s.get("elements",[]):
            rr=x.get("resource_ids",[])
            if not isinstance(rr,list) or not all(isinstance(v,str) and re.fullmatch(r"r-[0-9a-f]{32}",v) for v in rr):raise ValueError("Invalid resource_ids")
            ids.update(rr)
    return ids
def chosen(p,t):
    data=approved(p);result={}
    for id in timeline_ids(t):
        rec=data.get(id)
        if not rec or rec["role"] in ("sfx","ambience"):raise ValueError("Visual resource missing/unapproved or sound used as element: "+id)
        check_record(p,rec);result[id]=rec
    return result
def verify_audio(p,asset):
    if asset.get("provider")!="flowcut-resource":return
    rec=approved(p).get(asset.get("resource_id"))
    if not rec or rec.get("catalog_id")!=asset["id"] or rec["role"] not in ("sfx","ambience") or rec["sha256"]!=asset["sha256"]:raise ValueError("Resource audio approval missing or stale")
    f,lic=check_record(p,rec)
    if digest(Path(asset["path"]))!=rec["sha256"]:raise ValueError("Resource audio import changed")

def manual_import(p,source_id,path,role,basis,item_url,license_name,license_url,reviewed=False,notice=None):
    """Import a user/agent-downloaded item only after actual commercial permission review.
    No fetching arbitrary URLs. Conditional stock remains scoped to this job.
    """
    require_stage(p,"transcript");row=entries().get(source_id)
    if not row or row["mode"] not in ("manual-lead","manual-drive","user-only"):raise ValueError("Choose a valid manual source")
    if not reviewed or len(basis.strip())<16 or role not in ROLES or not license_name.strip():raise ValueError("Actual item/content review and license basis required")
    if row["id"]=="local-music" or role=="music":raise ValueError("External music import forbidden; use authorized local audio workflow")
    if re.search(r"non[- ]?commercial|no[- ]?derivatives|personal use only|CC BY-NC|CC BY-ND|pending|unknown|uncertain",license_name,re.I):raise ValueError("Restricted or unverified license not eligible for this workflow")
    for u in (item_url,license_url):
        v=urllib.parse.urlsplit(u)
        if v.scheme!="https" or not v.hostname or v.username or v.password:raise ValueError("Actual HTTPS item and license links required")
    src=Path(path).resolve();ext=src.suffix.lower()
    if not src.is_file() or src.stat().st_size>cfg()["max_download_bytes"]:raise ValueError("Missing file or exceeds per-file limit")
    b=src.read_bytes()
    if role=="icon" and ext==".svg":verify_bytes(b,"icon",ext)
    elif role=="font" and ext in FONTS:verify_bytes(b,"font",ext)
    elif role in VISUAL and ext in RASTER:verify_bytes(b,"image",ext)
    elif role in VISUAL and ext in VIDEOS:
        m=inspect_media(src)
        if not m.get("video_codec") or m["has_audio"] or not 0<m["duration"]:raise ValueError("External video resource must be silent")
    elif role in ("sfx","ambience") and ext in AUDIO:
        m=inspect_media(src)
        if not m["has_audio"] or m.get("video_codec") or not 0<m["duration"]<=120 or BAD_SOUND.search(src.stem.replace("_"," ")):raise ValueError("Non-musical sound-only file required")
    else:raise ValueError("Unsupported role/file type; no runnable scripts")
    with tempfile.TemporaryDirectory() as tmp:
        n=Path(tmp)/"LICENSE.txt"
        if notice:
            no=Path(notice)
            if not no.is_file() or no.stat().st_size>100_000:raise ValueError("Provide actual notice text")
            n.write_bytes(no.read_bytes())
        elif role in ("font","icon"):raise ValueError("Font/icon imports require original LICENSE notice")
        else:n.write_text("Source: "+item_url+"\nLicense: "+license_name+" "+license_url+"\nReview: "+basis+"\n",encoding="utf-8")
        fake={**row,"source":item_url,"terms":license_url,"license":license_name}
        x=item(source_id,role,src.name,b,fake,"LICENSE.txt");x["license_sha256"]=digest(n);x["manual_project_only"]=True
        return snapshot(p,src,n,x,role,basis)

def local_candidates(p,role,query,limit=8):
    """Prefer provided/mounted resources; metadata shortlist, not permission or semantic proof."""
    from .catalog import discover, roots_for
    result=[]
    for label,f in discover(roots_for(p)):
        if f.is_relative_to((p/"input/researched/resource-audio").resolve()):continue
        side=f.with_suffix(f.suffix+".json")
        try:meta=read(side) if side.exists() else {}
        except Exception:continue
        ext=f.suffix.lower();explicit=meta.get("resource_role") or meta.get("sound_role")
        # Visual base B-roll is already handled by CUDA catalog, not assumed to be a texture.
        role_hint="font" if ext in FONTS else "icon" if ext==".svg" else explicit
        # Folder-name hints are candidate metadata only. Do not silently approve or fetch.
        if not role_hint and ext in RASTER|VIDEOS:
            folders=set(x.lower() for x in f.parts)
            if folders&{"textures","texture"}:role_hint="texture"
            elif folders&{"overlays","overlay"}:role_hint="overlay"
            elif folders&{"backgrounds","background"}:role_hint="background"
        if role_hint not in categories(role):continue
        if ext in AUDIO and role_hint not in ("sfx","ambience"):continue
        tags=meta.get("tags",[])
        if not isinstance(tags,list):tags=[]
        score=relevance(query,f.stem+" "+" ".join(f.parts[-3:-1])+" "+" ".join(str(x) for x in tags))
        if score>0:result.append({"path":str(f),"name":f.name,"source":label,"role":role_hint,"score":round(score,3),"rights":meta.get("rights","pending"),"source_url":meta.get("source_url"),"note":"Review media/source and import via resource-local-use."})
    return sorted(result,key=lambda x:(-x["score"],x["source"]!="supplied",x["path"]))[:limit]
def local_use(p,path,role,basis,reviewed=False,notice=None,owned=False):
    from .catalog import roots_for
    require_stage(p,"transcript")
    if not reviewed or len(basis.strip())<16 or role not in ROLES:raise ValueError("Confirm actual user authorization, content review and basis")
    src=Path(path).resolve()
    if not src.is_file() or not any(src.is_relative_to(Path(root).resolve()) for _,root in roots_for(p)):raise ValueError("Asset must be inside an authorized local or Drive root")
    side=src.with_suffix(src.suffix+".json");meta=read(side) if side.exists() else {}
    if not owned:
        if not (meta.get("source_url") and meta.get("license_url") and meta.get("license")):raise ValueError("Provide actual source/license metadata or explicitly confirm ownership")
        return manual_import(p,"user-drive",src,role,basis,meta["source_url"],meta["license"],meta["license_url"],reviewed,notice)
    # Owned material is not externally fetched; use actual user attestation and no invented URL.
    if src.stat().st_size>cfg()["max_download_bytes"]:raise ValueError("File exceeds resource limit")
    b=src.read_bytes();ext=src.suffix.lower()
    if role=="icon" and ext==".svg":verify_bytes(b,"icon",ext)
    elif role=="font" and ext in FONTS:verify_bytes(b,"font",ext)
    elif role in VISUAL and ext in RASTER:verify_bytes(b,"image",ext)
    elif role in VISUAL and ext in VIDEOS:
        m=inspect_media(src)
        if not m["video_codec"] or m["has_audio"] or not 0<m["duration"]:raise ValueError("Design overlay clips must be silent; use normal supplied-footage workflow otherwise")
    elif role in ("sfx","ambience") and ext in AUDIO:
        m=inspect_media(src)
        if not m["has_audio"] or m["video_codec"] or not 0<m["duration"]<=120 or BAD_SOUND.search(src.stem.replace("_"," ")):raise ValueError("Sound resource must be non-musical SFX/ambience")
    else:raise ValueError("Unsupported resource type")
    with tempfile.TemporaryDirectory() as tmp:
        f=Path(tmp)/"LICENSE.txt";f.write_text("User confirms ownership and permitted use. Review: "+basis,encoding="utf-8")
        row={"source":"local://authorized-user-resource/"+urllib.parse.quote(src.name),"terms":"local://user-authorization","license":"user-owned","provider":"user","name":src.name,"tags":[role]}
        x=item("user-drive",role,src.name,b,row,"LICENSE.txt");x["license_sha256"]=digest(f)
        return snapshot(p,src,f,x,role,basis)

def verify_registry():
    rows=entries();pp=packs();errors=[]
    for id,x in rows.items():
        try:
            safe_id(id)
            if x["mode"]=="pinned-pack" and id not in pp:raise ValueError("Missing pin")
            if x["mode"] in ("pack-member","built-in-member") and x.get("pack_id") not in rows:raise ValueError("Missing parent")
            if x["mode"]=="poly-api" and id!="poly-"+x.get("asset_key",""):raise ValueError("Wrong texture key")
            if x["mode"]=="pinned-sfx" and (not re.fullmatch(r"[0-9a-f]{40}",x["version"]) or not re.fullmatch(r"[0-9a-f]{40}",x["git_blob_sha1"])):raise ValueError("Bad SFX pin")
            if not x.get("license") or not x.get("tags") or not x.get("source"):raise ValueError("Incomplete entry")
            if x.get("drive_url"):checked_url(x["drive_url"],"drive.google.com","/")
        except Exception as e:errors.append(id+": "+str(e))
    for id,p in pp.items():
        if id not in rows or p["license"]!=rows[id]["license"]:errors.append("Unmatched pack "+id)
    cached=0
    for id in cfg()["starter_ids"]:
        try:cached+=len(verified_manifest(target_for(id))["items"])
        except Exception as e:errors.append("Starter "+id+": "+str(e))
    return {"passed":not errors,"catalogue_records":len(rows),"pinned_packs":len(pp),"starter_assets_verified":cached,"errors":errors,"credit":cfg()["poly_haven_credit"]}
def export_catalogue():
    import csv
    from collections import Counter
    rows=list(entries().values());counts=Counter(r["category"] for r in rows);modes=Counter(r["mode"] for r in rows)
    fields=["id","name","category","mode","provider","license","source","terms","drive_url","version","tags","note","availability"]
    with (ROOT/"docs/RESOURCE_CATALOGUE.csv").open("w",encoding="utf-8-sig",newline="") as f:
        w=csv.DictWriter(f,fieldnames=fields,extrasaction="ignore");w.writeheader()
        for r in rows:w.writerow({**r,"tags":"; ".join(r["tags"])})
    title=["# FlowCut comprehensive free editing resource catalogue","",f"{len(rows):,} source and asset records; {len(packs())} integrity-pinned packages. Powered by [Poly Haven](https://polyhaven.com).","",
           "Use the resource-search, resource-sync, resource-prepare, resource-resolve and resource-use CLI commands. See RESOURCE_MANAGER.md.","",
           "Automatic modes: poly-api (one 1K/2K diffuse texture), pinned-pack (verified media-only archive), pack-member (member of pinned archive), pinned-sfx (verified non-musical CC0 one-shot), built-in and built-in-member (original locally generated design layers).",
           "Manual leads and creator Drive links are not download guarantees or automatic permissions. Check exact item, commercial terms, access and content; account or free checkout may be required. Never redistribute raw custom-licensed assets or use leaked premium packs. No external music retrieval.","","## Coverage"]
    title += [f"- {k}: {v}" for k,v in sorted(counts.items())]+["","## Access routes"]+[f"- {k}: {v}" for k,v in sorted(modes.items())]
    for cat in sorted(counts):
        title+=["",f"## {cat.title()} ({counts[cat]})",""]
        for r in [x for x in rows if x["category"]==cat]:
            link=f"[{r['name']}]({r['source']})" if r["source"].startswith("https://") else r["name"]
            title.append(f"- **{link}** — {r['id']} · {r['mode']} · {r['license']}. Tags: {', '.join(r['tags'][:14])}. {r['note']}"+(f" [Creator-posted Drive]({r['drive_url']})." if r.get("drive_url") else "")+(f" {r['availability']}" if r.get("availability") else "")+(f" [Terms]({r['terms']})." if r['terms'].startswith("https://") and r['mode']!="poly-api" else ""))
    (ROOT/"docs/RESOURCE_CATALOGUE.md").write_text("\n".join(title)+"\n",encoding="utf-8")
    return {"records":len(rows),"categories":dict(counts),"access_modes":dict(modes),"files":["docs/RESOURCE_CATALOGUE.md","docs/RESOURCE_CATALOGUE.csv"]}
