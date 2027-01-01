from .common import settings, write, inspect_media, digest, utc
from .gpu import require_gpu
def asr_config(language=None):
    cfg=settings()["gpu"]
    return {"model":cfg["whisper_model"],"device":cfg["device"],"compute":cfg["whisper_compute"],"language_requested":language}
def transcribe(p, audio, language=None):
    from faster_whisper import WhisperModel
    cfg=settings()["gpu"]; device=require_gpu("whisper")
    model=WhisperModel(cfg["whisper_model"],device="cuda",device_index=device,compute_type=cfg["whisper_compute"])
    segments,info=model.transcribe(str(audio),language=language,word_timestamps=True,vad_filter=True)
    rows=[]
    for i,s in enumerate(segments):
        rows.append({"id":i,"start":s.start,"end":s.end,"text":s.text.strip(),"words":[{"text":w.word,"start":w.start,"end":w.end,"probability":w.probability} for w in (s.words or [])]})
    result={"time":utc(),"source":str(audio.resolve()),"sha256":digest(audio),"gpu":True,"asr_config":asr_config(language),"duration":inspect_media(audio)["duration"],"language":info.language,"segments":rows}
    if not rows: raise RuntimeError("No speech segments detected; check narrator audio.")
    write(p/"analysis/transcript.json",result); return {"segments":len(rows),"language":info.language}
