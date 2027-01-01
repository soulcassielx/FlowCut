import tempfile, sys, shutil
from pathlib import Path
from .common import ROOT, run, utc, write, settings
SOFTWARE=("swiftshader","llvmpipe","software rasterizer","microsoft basic render","softpipe")
def renderer_ok(s):
    l=s.lower()
    return "nvidia" in l and not any(x in l for x in SOFTWARE)
def doctor(deep=False,record=True,offline=False):
    cfg=settings(); results={}
    def check(name, f):
        try: results[name]={"pass":True,"detail":str(f())}
        except Exception as exc: results[name]={"pass":False,"detail":str(exc)}
    def nvidia():
        return run(["nvidia-smi","--query-gpu=name,driver_version,memory.total","--format=csv,noheader"]).stdout.strip()
    def torch_cuda():
        import torch
        if not torch.cuda.is_available(): raise RuntimeError("CUDA unavailable; no CPU fallback")
        device=cfg["gpu"]["device"]; torch.cuda.set_device(device)
        x=torch.randn(512,512,device=f"cuda:{device}")
        y=x@x; torch.cuda.synchronize()
        return f"{torch.cuda.get_device_name(device)}; torch {torch.__version__}; CUDA {torch.version.cuda}; {y.device}"
    def nvenc():
        with tempfile.TemporaryDirectory() as d:
            out=Path(d)/"probe.mp4"
            run(["ffmpeg","-hide_banner","-loglevel","error","-y","-f","lavfi","-i","color=c=black:s=128x128:r=30","-frames:v","15","-c:v","h264_nvenc","-gpu",str(cfg["gpu"]["device"]),out])
            if out.stat().st_size<=0: raise RuntimeError("Empty NVENC output")
            return f"NVENC encoded {out.stat().st_size} bytes"
    def nvdec():
        with tempfile.TemporaryDirectory() as d:
            out=Path(d)/"probe.mp4"
            run(["ffmpeg","-hide_banner","-loglevel","error","-y","-f","lavfi","-i","color=c=black:s=128x128:r=30","-frames:v","15","-c:v","h264_nvenc","-gpu",str(cfg["gpu"]["device"]),out])
            run(["ffmpeg","-hide_banner","-loglevel","error","-hwaccel","cuda","-hwaccel_device",str(cfg["gpu"]["device"]),"-hwaccel_output_format","cuda","-i",out,"-vf","hwdownload,format=nv12","-f","null","-"])
            return "NVDEC CUDA frames successfully downloaded"
    def ct2():
        import ctranslate2
        d=cfg["gpu"]["device"]
        if ctranslate2.get_cuda_device_count()<=d: raise RuntimeError("CTranslate2 cannot see requested CUDA device")
        types=ctranslate2.get_supported_compute_types("cuda",d)
        if cfg["gpu"]["whisper_compute"] not in types: raise RuntimeError(f"Unsupported compute type: {types}")
        return f"CTranslate2 {ctranslate2.__version__}: {sorted(types)}"
    def browser():
        p=run(["node",ROOT/"scripts/gpu-browser.mjs"],timeout=60)
        detail=p.stdout.strip()
        if not renderer_ok(detail): raise RuntimeError("NVIDIA hardware WebGL not proven: "+detail)
        return detail
    def whisper():
        from faster_whisper import WhisperModel
        import numpy as np
        model=WhisperModel(cfg["gpu"]["whisper_model"],device="cuda",device_index=cfg["gpu"]["device"],compute_type=cfg["gpu"]["whisper_compute"],local_files_only=offline)
        segs,_=model.transcribe(np.zeros(16000*2,dtype=np.float32),vad_filter=False)
        list(segs); return "CUDA Whisper model performed actual inference (silence probe)"
    check("nvidia_smi",nvidia); check("torch_cuda",torch_cuda); check("nvenc",nvenc); check("nvdec",nvdec)
    check("ctranslate2_cuda",ct2); check("browser_webgl",browser)
    if deep: check("whisper_cuda_inference",whisper)
    result={"time":utc(),"deep":deep,"passed":all(x["pass"] for x in results.values()),"checks":results}
    if record:write(ROOT/"reports/runtime-gpu.json",result)
    return result
def require_gpu(component="torch"):
    cfg=settings()
    if component=="torch":
        import torch
        if not torch.cuda.is_available(): raise RuntimeError("CUDA unavailable. CPU fallback forbidden.")
        d=cfg["gpu"]["device"]; torch.cuda.set_device(d); return f"cuda:{d}"
    if component=="whisper":
        import ctranslate2
        d=cfg["gpu"]["device"]
        if ctranslate2.get_cuda_device_count()<=d: raise RuntimeError("CUDA ASR unavailable. CPU fallback forbidden.")
        return d
    raise ValueError(component)
