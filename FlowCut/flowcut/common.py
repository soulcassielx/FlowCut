import json, os, subprocess, hashlib
from pathlib import Path
from datetime import datetime, timezone

ROOT = Path(__file__).resolve().parents[1]
def utc():
    return datetime.now(timezone.utc).isoformat()
def read(path):
    return json.loads(Path(path).read_text(encoding="utf-8-sig"))
def write(path, data):
    path=Path(path); path.parent.mkdir(parents=True,exist_ok=True)
    temp=path.with_name(path.name+".tmp")
    temp.write_text(json.dumps(data,indent=2,ensure_ascii=False)+"\n",encoding="utf-8")
    temp.replace(path)
def settings():
    cfg=read(ROOT/"config/settings.json")
    if cfg["gpu"]["required"] is not True:
        raise ValueError("GPU policy cannot be disabled by configuration.")
    return cfg
def run(args,timeout=120,check=True):
    import shutil
    args=list(map(str,args))
    if os.name=="nt" and not Path(args[0]).is_absolute():
        resolved=shutil.which(args[0])
        if resolved: args[0]=resolved
    p=subprocess.run(args, text=True, capture_output=True, timeout=timeout)
    if check and p.returncode:
        raise RuntimeError(f"{Path(args[0]).name} exited {p.returncode}: {p.stderr[-1800:]}")
    return p
def digest(path):
    h=hashlib.sha256()
    with Path(path).open("rb") as f:
        for block in iter(lambda:f.read(1024*1024),b""): h.update(block)
    return h.hexdigest()
def project(name):
    import re
    if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_-]{0,79}",name):
        raise ValueError("Project ID must be 1–80 letters/digits/dashes/underscores.")
    return ROOT/"projects"/name
def ffprobe(path):
    return json.loads(run(["ffprobe","-v","error","-show_format","-show_streams","-of","json",path]).stdout)
def inspect_media(path):
    d=ffprobe(path); streams=d.get("streams",[])
    v=next((s for s in streams if s.get("codec_type")=="video"),{})
    a=next((s for s in streams if s.get("codec_type")=="audio"),{})
    try: duration=float(d.get("format",{}).get("duration",0) or 0)
    except (TypeError,ValueError): duration=0
    from fractions import Fraction
    try: fps=float(Fraction(v.get("avg_frame_rate","0/1")))
    except (ValueError,ZeroDivisionError,TypeError):fps=0
    return {"fps":fps,"duration":duration,"width":v.get("width"),"height":v.get("height"),"video_codec":v.get("codec_name"),"audio_codec":a.get("codec_name"),"has_audio":bool(a)}
