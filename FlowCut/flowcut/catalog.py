"""GPU CLIP/CLAP semantic indexing of user-authorized footage, images and sound.
Only lightweight metadata, frame transfer and audio PCM I/O are host-side.
"""
import re, subprocess, math
from pathlib import Path
from .common import ROOT, read, write, settings, inspect_media, digest, utc
from .gpu import require_gpu
from .research import require_current, match_fingerprint
VIDEO={".mp4",".mov",".mkv",".webm",".avi",".m4v",".ogv"}
IMAGE={".png",".jpg",".jpeg",".webp",".gif",".bmp"}
AUDIO={".mp3",".wav",".m4a",".aac",".flac",".ogg",".opus",".oga"}
COMPONENT={".svg",".ttf",".otf",".woff",".woff2",".lottie",".riv",".html",".tsx",".jsx",".js",".mjs",".css"}
def discover(roots):
    seen=set()
    for label,root in roots:
        root=Path(root)
        if not root.is_dir(): continue
        for path in sorted(root.rglob("*")):
            if not path.is_file() or path.suffix.lower() not in VIDEO|IMAGE|AUDIO|COMPONENT: continue
            p=path.resolve()
            if p in seen or not p.is_relative_to(root.resolve()): continue
            seen.add(p); yield label,p
def frame_times(duration,stride,max_samples):
    if duration<=0: return [0.0]
    step=max(stride,duration/max_samples)
    return [round(max(0,min(t,duration-0.04)),4) for t in [i*step for i in range(min(max_samples,max(1,math.ceil(duration/step))))] if t<duration]
def extract_frame(path,t):
    from PIL import Image
    from io import BytesIO
    p=subprocess.run(["ffmpeg","-v","error","-hwaccel","cuda","-hwaccel_device",str(settings()["gpu"]["device"]),"-hwaccel_output_format","cuda","-ss",str(t),"-i",str(path),"-frames:v","1","-vf","hwdownload,format=nv12,scale=512:-2","-f","image2pipe","-vcodec","png","-"],capture_output=True,timeout=90)
    if p.returncode or not p.stdout: raise RuntimeError("CUDA video frame decode failed: "+p.stderr.decode(errors="replace")[-600:])
    return Image.open(BytesIO(p.stdout)).convert("RGB")
def get_audio(path,t,seconds):
    import numpy as np
    p=subprocess.run(["ffmpeg","-v","error","-ss",str(t),"-i",str(path),"-t",str(seconds),"-vn","-ac","1","-ar","48000","-f","f32le","-"],capture_output=True,timeout=90)
    if p.returncode or not p.stdout: raise RuntimeError("Audio PCM extraction failed")
    return np.frombuffer(p.stdout,dtype=np.float32).copy()
class Embedding:
    def __init__(self,kind):
        self.device=require_gpu()
        import torch
        self.torch=torch
        from transformers import CLIPModel, CLIPProcessor, ClapModel, ClapProcessor
        cfg=settings()["gpu"]
        if kind=="visual":
            self.model=CLIPModel.from_pretrained(cfg["clip_model"]).to(self.device).eval()
            self.proc=CLIPProcessor.from_pretrained(cfg["clip_model"])
        else:
            self.model=ClapModel.from_pretrained(cfg["clap_model"]).to(self.device).eval()
            self.proc=ClapProcessor.from_pretrained(cfg["clap_model"])
        self.kind=kind
    def encode(self,value,mode):
        from torch.nn.functional import normalize
        if mode=="text": x=self.proc(text=[value],return_tensors="pt",padding=True,truncation=True)
        elif mode=="image": x=self.proc(images=value,return_tensors="pt")
        else: x=self.proc(audios=value,sampling_rate=48000,return_tensors="pt")
        x={k:v.to(self.device) for k,v in x.items()}
        with self.torch.inference_mode():
            if mode=="text": v=self.model.get_text_features(**x)
            elif mode=="image": v=self.model.get_image_features(**x)
            else: v=self.model.get_audio_features(**x)
            if not self.torch.is_tensor(v):
                v=v.pooler_output
            v=normalize(v.float(),dim=-1)
            if not v.is_cuda: raise RuntimeError("Unexpected CPU embedding")
            return v[0].cpu().tolist()
    def close(self):
        del self.model; self.torch.cuda.empty_cache()
def roots_for(p):
    cfg=settings(); drive=read(ROOT/"config/google-drive.json")
    if drive.get("mode") in ("local","rclone") and (drive.get("read_only") is not True or drive.get("authorized_assets_only") is not True):raise ValueError("Drive must be read-only and authorized-assets-only")
    drivepath=Path(drive.get("local_folder") or "asset-library/drive-cache").expanduser()
    libpath=Path(cfg["paths"]["local_asset_dir"]).expanduser()
    roots=[("supplied",p/"input"/"footage")]
    if drive.get("mode")=="local" and drive.get("local_folder"):roots.append(("library",drivepath if drivepath.is_absolute() else ROOT/drivepath))
    elif drive.get("mode")=="rclone" and drive.get("local_folder"):
        stamp=ROOT/"reports/drive-sync.json"
        current=read(stamp) if stamp.exists() else {}
        if current.get("available") and current.get("folder_url")==drive.get("folder_url") and current.get("remote")==drive.get("rclone_remote") and current.get("path")==str((drivepath if drivepath.is_absolute() else ROOT/drivepath).resolve()):
            roots.append(("library",drivepath if drivepath.is_absolute() else ROOT/drivepath))
    return roots+[("library",libpath if libpath.is_absolute() else ROOT/libpath),("researched",p/"input"/"researched")]
def source_inventory(p,files=None):
    """Cheap change detection for new/removed media, sidecars, settings and rights.
    Exact chosen bytes remain checked by timeline/staging; resume hashes all indexed bytes."""
    import hashlib, json
    cfg=settings();rows=[]
    for label,f in (discover(roots_for(p)) if files is None else files):
        st=f.stat(); side=f.with_suffix(f.suffix+".json")
        rows.append([label,str(f),st.st_size,st.st_mtime_ns,digest(side) if side.is_file() else None])
    return hashlib.sha256(json.dumps({"files":rows,"index":cfg["index"],"models":[cfg["gpu"]["clip_model"],cfg["gpu"]["clap_model"]],"rights_approvals":digest(p/"analysis/rights-approvals.json") if (p/"analysis/rights-approvals.json").is_file() else None,"roots":[[label,str(Path(path).resolve())] for label,path in roots_for(p)]},sort_keys=True).encode()).hexdigest()

def require_inventory(p,cat):
    if "source_inventory" in cat and cat["source_inventory"]!=source_inventory(p):
        raise ValueError("Asset inventory or sidecars changed; re-index before matching or rendering")

def index_assets(p):
    require_gpu()
    from PIL import Image
    cfg=settings(); limits=cfg["index"]
    report={"schema":1,"time":utc(),"assets":[],"errors":[],"skipped_open_assets":[],"gpu":True}
    files=list(discover(roots_for(p)))
    if read(p/"project.json").get("workflow_version",4)>=5:report["source_inventory"]=source_inventory(p,files)
    approvals_path=p/"analysis/rights-approvals.json"
    approvals=read(approvals_path) if approvals_path.exists() else {}
    from .shared import cache_path
    cache_dir=cache_path("embeddings",ROOT/"asset-library"/"embedding-cache");cache_dir.mkdir(parents=True,exist_ok=True)
    # Record components/fonts without running scripts supplied from external storage.
    report["components"]=[]
    for label,f in files:
        if f.suffix.lower() not in COMPONENT:continue
        try:
            meta_path=f.with_suffix(f.suffix+".json");meta=read(meta_path) if meta_path.is_file() else {}
            report["components"].append({"path":str(f),"filename":f.name,"sha256":digest(f),"source":label,"type":"font" if f.suffix.lower() in {".ttf",".otf",".woff",".woff2"} else "component","tags":meta.get("tags",[]),"rights":meta.get("rights","pending"),"source_url":meta.get("source_url"),"note":"Metadata-only; inspect actual content and license; never execute scripts from Drive automatically. Pair with an approved PNG preview for semantic search."})
        except Exception as e:report["errors"].append({"path":str(f),"error":str(e)})
    for kind in ("visual","audio"):
        selected=[(label,f) for label,f in files if f.suffix.lower() in ((VIDEO|IMAGE) if kind=="visual" else AUDIO)]
        if not selected: continue
        model=None
        try:
            for label,f in selected:
                try:
                    h=digest(f)
                    ident=h[:24]
                    prev=next((a for a in report["assets"] if a["id"]==ident),None)
                    if prev: continue
                    suffix=f.suffix.lower()
                    media=inspect_media(f) if suffix not in IMAGE else {"duration":0,"has_audio":False}
                    side=f.with_suffix(f.suffix+".json")
                    meta=read(side) if side.is_file() else {}
                    a={"id":ident,"path":str(f),"sha256":h,"source":label,"type":kind,"filename":f.name,"media":media,"tags":meta.get("tags",[]),"rights":meta.get("rights","user-supplied; confirm" if label=="supplied" else "pending"),"source_url":meta.get("source_url"),"sound_role":meta.get("sound_role"),"samples":[],
                       **{k:meta.get(k) for k in ("provider","license","license_url","creator","attribution","rights_basis","source_reviewed","source_review","provider_sha1","downloaded_at","title","resource_id") if k in meta}}
                    if f.is_relative_to((p/"input/researched/resource-audio").resolve()):
                        from .resources import verify_audio
                        if a.get("provider")!="flowcut-resource" or meta.get("sha256")!=h:raise ValueError("Resource sound approval missing")
                        verify_audio(p,a)
                    acquired=f.is_relative_to((p/"input/researched/open-assets").resolve())
                    if acquired or meta.get("provider")=="wikimedia-commons":
                        from .acquire import sha1_matches
                        import hashlib
                        if not acquired or meta.get("provider")!="wikimedia-commons" or meta.get("sha256")!=h or not meta.get("provider_sha1") or f.stat().st_size!=meta.get("bytes"):raise ValueError("Retrieved asset provenance/integrity mismatch")
                        sha=hashlib.sha1()
                        with f.open("rb") as stream:
                            for block in iter(lambda:stream.read(1024*1024),b""):sha.update(block)
                        if not sha1_matches(sha.hexdigest(),meta["provider_sha1"]):raise ValueError("Retrieved provider SHA1 mismatch")
                        # Never trust edited sidecar approval without explicit source review for this hash.
                        if a["rights"] in ("approved","owned","licensed","public-domain") and (a.get("source_reviewed") is not True or (a.get("source_review") or {}).get("asset_sha256")!=h):
                            a["rights"]="candidate-open-license"
                    elif h in approvals:
                        a.update(rights=approvals[h]["rights"],rights_basis=approvals[h]["basis"])
                    # Cache key includes full content hash, sampling policy and model identifier.
                    import json, hashlib
                    identity=json.dumps({"sha256":h,"kind":kind,"limits":limits,"model":cfg["gpu"]["clip_model" if kind=="visual" else "clap_model"],"schema":1},sort_keys=True)
                    cache=cache_dir/(hashlib.sha256(identity.encode()).hexdigest()+".json")
                    if cache.exists():
                        old=read(cache)
                        a["samples"]=old["samples"];a["media"].update(old["media"])
                        report["assets"].append(a); continue
                    if model is None:model=Embedding(kind)
                    if kind=="visual":
                        if suffix in IMAGE:
                            with Image.open(f) as im:
                                a["media"].update(width=im.width,height=im.height)
                                if suffix==".gif" and getattr(im,"n_frames",1)>1:
                                    durations=[]; indices=range(0,im.n_frames,max(1,im.n_frames//8))
                                    elapsed=0
                                    for i in range(im.n_frames):
                                        im.seek(i)
                                        if i in indices:a["samples"].append({"time":elapsed,"vector":model.encode(im.convert("RGB"),"image")})
                                        elapsed+=im.info.get("duration",100)/1000
                                    a["media"]["duration"]=elapsed
                                else: a["samples"].append({"time":0,"vector":model.encode(im.convert("RGB"),"image")})
                        else:
                            for t in frame_times(media["duration"],limits["video_stride_seconds"],limits["video_max_samples"]):
                                a["samples"].append({"time":t,"vector":model.encode(extract_frame(f,t),"image")})
                    else:
                        for t in frame_times(media["duration"],limits["audio_window_seconds"],limits["audio_max_samples"]):
                            a["samples"].append({"time":t,"vector":model.encode(get_audio(f,t,limits["audio_window_seconds"]),"audio")})
                    if not a["samples"]: raise ValueError("No usable samples")
                    write(cache,{"samples":a["samples"],"media":a["media"]})
                    report["assets"].append(a)
                except Exception as e:
                    # External media may use unsupported codecs. Reject that candidate instead of silently CPU-decoding
                    # or blocking the entire audio-only edit. Supplied/Drive errors stay blocking.
                    if label=="researched" and f.is_relative_to((p/"input/researched/open-assets").resolve()):
                        report["skipped_open_assets"].append({"path":str(f),"error":str(e)})
                    else: report["errors"].append({"path":str(f),"error":str(e)})
        finally:
            if model is not None:model.close()
    require_inventory(p,report)
    write(p/"analysis"/"catalog.json",report)
    return {"assets":len(report["assets"]),"errors":report["errors"],"skipped_open_assets":report["skipped_open_assets"]}
def rank_vectors(query,assets,top=5,kind="visual",sound_role=None):
    # Actual device similarity; avoid massive GPU VRAM. This runs after embeddings.
    import torch
    device=require_gpu()
    q=torch.tensor(query,device=device,dtype=torch.float32)
    ranks=[]
    for a in assets:
        if not a["samples"]:continue
        if kind=="audio" and sound_role and a.get("sound_role")!=sound_role:continue
        if a["rights"] not in ("approved","owned","licensed","public-domain","user-supplied; confirm","candidate-open-license"):continue
        v=torch.tensor([s["vector"] for s in a["samples"]],device=device,dtype=torch.float32)
        score,ix=torch.max(v@q,dim=0)
        ranks.append({"id":a["id"],"source":a["source"],"time":a["samples"][ix.item()]["time"],"score":round(score.item(),5),"rights":a["rights"],"filename":a["filename"]})
    # Priority tier only when the match clears the relevance threshold.
    floor=settings()["index"]["minimum_visual_similarity" if kind=="visual" else "minimum_audio_similarity"]
    return sorted(ranks,key=lambda x:(x["score"]>=floor,x["source"]=="supplied" and x["score"]>=floor,x["source"]=="library" and x["score"]>=floor,x["score"]),reverse=True)[:top]
def match(p):
    require_current(p)
    require_gpu()
    cat=read(p/"analysis/catalog.json");require_inventory(p,cat);catalog=cat["assets"]
    transcript=read(p/"analysis/transcript.json")
    queries={}
    query_path=p/"analysis/visual-queries.json"
    if query_path.exists():
        queries={str(x["segment"]):x for x in read(query_path)}
    result=[]
    # CLIP is predominantly English; for non-English scripts ask agent for grounded English visual queries.
    for seg in transcript["segments"]:
        q=queries.get(str(seg["id"]),{})
        if (query_path.exists() or transcript.get("language") not in ("en",None) or re.search(r"[\u0b80-\u0bff]",seg["text"])) and not q.get("visual"):
            raise ValueError("Resolve every narration segment in analysis/visual-queries.json with a grounded English visual query; use RESEARCH.md when present.")
        result.append({"segment":seg["id"],"start":seg["start"],"end":seg["end"],"text":seg["text"],"visual_query":q.get("visual",seg["text"]),"audio_query":q.get("sound","") if q.get("sound_role") in ("sfx","ambience") else "","sound_role":q.get("sound_role"),"visual":[],"audio":[]})
    for kind in ("visual","audio"):
        candidates=[a for a in catalog if a["type"]==kind]
        if not candidates: continue
        model=Embedding(kind)
        try:
            for r in result:
                q=r["visual_query"] if kind=="visual" else r["audio_query"]
                if not q: continue
                r[kind]=rank_vectors(model.encode(q,"text"),candidates,kind=kind,sound_role=r.get("sound_role") if kind=="audio" else None)
                
        finally: model.close()
    for r in result:
        # Open-license candidates are shown to the director but need a source review before final use.
        r["visual_gap"]=not any(x["score"]>=settings()["index"]["minimum_visual_similarity"] and x["rights"] in ("approved","owned","licensed","public-domain","user-supplied; confirm") for x in r["visual"])
        r["audio_gap"]=bool(r["audio_query"]) and not any(x["score"]>=settings()["index"]["minimum_audio_similarity"] and x["rights"] in ("approved","owned","licensed","public-domain") for x in r["audio"])
    write(p/"analysis/matches.json",result)
    write(p/"analysis/match-context.json",match_fingerprint(p))
    return {"segments":len(result),"visual_gaps":sum(x["visual_gap"] for x in result),"audio_gaps":sum(x["audio_gap"] for x in result)}
