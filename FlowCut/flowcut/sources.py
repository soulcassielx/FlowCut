"""Read-only Drive ingestion and original upstream checkout, never auto-execute third-party code."""
import re, shutil, urllib.parse, subprocess
from pathlib import Path
from .common import ROOT, read, write, run, utc
def drive_id(url):
    parsed=urllib.parse.urlparse(url)
    if parsed.scheme!="https" or parsed.hostname!="drive.google.com": raise ValueError("Expected an HTTPS Google Drive folder URL.")
    matches=re.search(r"/folders/([A-Za-z0-9_-]+)(?:/|$)",parsed.path)
    if not matches: raise ValueError("Expected drive.google.com/drive/folders/<id>")
    return matches.group(1)
def sync_drive():
    cfg=read(ROOT/"config/google-drive.json")
    if not(cfg.get("read_only") and cfg.get("authorized_assets_only")): raise ValueError("Only approved read-only asset libraries are supported.")
    target=Path(cfg.get("local_folder") or "asset-library/drive-cache").expanduser()
    if not target.is_absolute(): target=ROOT/target
    if cfg["mode"]=="disabled" or (not cfg.get("folder_url") and not cfg.get("local_folder")):
        return {"mode":"disabled","available":False,"reason":"Drive optional; use local/researched assets or open asset fallback."}
    if cfg["mode"]=="local":
        if not target.is_dir():return {"mode":"local","available":False,"reason":"Drive mount unavailable; proceed with licensed asset fallback."}
        count=sum(p.is_file() for p in target.rglob("*"))
        return {"mode":"local","available":count>0,"path":str(target.resolve()),"count":count}
    if cfg["mode"]!="rclone": raise ValueError("mode must be local or rclone")
    if not cfg.get("folder_url") or not cfg.get("rclone_remote"):return {"mode":"rclone","available":False,"reason":"Drive not configured; fallback available"}
    folder=drive_id(cfg["folder_url"])
    remote=cfg["rclone_remote"]
    if not re.fullmatch(r"[\w.-]+",remote): raise ValueError("Set rclone_remote to an existing authorized Google Drive remote name (without colon).")
    target.mkdir(parents=True,exist_ok=True)
    # 'copy' is read-only remotely and never deletes cached files. User sets credentials directly in rclone.
    try:
        remotes=run(["rclone","listremotes","--long"],timeout=30).stdout.splitlines()
        if not any(line.split()==[remote+":","drive"] for line in remotes):raise ValueError("Configured remote is not a Google Drive backend")
        run(["rclone","copy",remote+":",target,"--drive-root-folder-id",folder,"--drive-scope","drive.readonly","--checksum","--transfers","2"],timeout=3600)
    except (RuntimeError,OSError,TimeoutError,subprocess.TimeoutExpired,ValueError) as exc:
        out={"mode":"rclone","available":False,"reason":"Drive sync unavailable; proceed with local/open assets.","detail":str(exc)[:500]}
        write(ROOT/"reports/drive-sync.json",{"time":utc(),**out});return out
    count=sum(p.is_file() for p in target.rglob("*"))
    out={"mode":"rclone","available":count>0,"path":str(target.resolve()),"count":count,"folder_url":cfg["folder_url"],"remote":remote}
    write(ROOT/"reports/drive-sync.json",{"time":utc(),**out}); return out
def upstream(ids=None, clone=False):
    registry=read(ROOT/"registry/upstreams.json")["entries"]
    if ids and set(ids)-{x["id"] for x in registry}: raise ValueError("Unknown upstream ID")
    from .shared import upstream_path, upstream_lock
    lock_path=upstream_lock()
    prior=read(lock_path).get("entries",{}) if lock_path.exists() else {}
    results={}
    for item in registry:
        if ids and item["id"] not in ids: continue
        ident=item["id"]; repo=item["repository"]; dst=upstream_path()/ident
        entry={"repository":repo,"state":"pending","expected_docs":item["docs"],"install":item["install"]}
        try:
            if dst.exists() and not (dst/".git").exists(): raise ValueError(f"Non-git path already exists: {dst}")
            if (dst/".git").exists():
                remote=run(["git","-C",dst,"remote","get-url","origin"]).stdout.strip()
                if remote.removesuffix(".git")!=repo.removesuffix(".git"): raise ValueError("Unexpected Git origin")
                if run(["git","-C",dst,"status","--porcelain"]).stdout.strip(): raise ValueError("Upstream checkout modified; preserve and inspect.")
                commit=run(["git","-C",dst,"rev-parse","HEAD"]).stdout.strip()
            elif clone:
                dst.parent.mkdir(exist_ok=True)
                run(["git","clone","--depth","1",repo,dst],timeout=600)
                commit=run(["git","-C",dst,"rev-parse","HEAD"]).stdout.strip()
            else:
                commit=run(["git","ls-remote",repo,"HEAD"],timeout=45).stdout.split()[0]
            if not re.fullmatch(r"[0-9a-f]{40,64}",commit): raise ValueError("Invalid Git commit response")
            old=prior.get(ident,{}).get("commit")
            if old and old!=commit: raise ValueError("Version drift; review upstream update and explicitly remove old lock entry before repinning.")
            entry["commit"]=commit
            if dst.exists():
                entry["docs_found"]=[p for p in item["docs"] if (dst/p).is_file()]
                entry["docs_missing"]=[p for p in item["docs"] if not (dst/p).is_file()]
                entry["license_files"]=[p.name for p in dst.iterdir() if p.is_file() and p.name.lower().startswith(("license","copying"))]
                entry["state"]="checkout_verified" if not entry["docs_missing"] else "docs_changed_review_required"
            else: entry["state"]="remote_verified"
        except Exception as exc:
            entry["state"]="blocked"; entry["error"]=str(exc)
            if prior.get(ident,{}).get("commit"): entry["commit"]=prior[ident]["commit"]
        results[ident]=entry
    write(lock_path,{"time":utc(),"entries":{**prior,**results}}); return results
