"""Build evidence, use actual independent EGM agent reports, block final delivery."""
import subprocess, json, math
from pathlib import Path
from .common import ROOT, run, read, write, settings, digest, inspect_media, utc
from .plan import require_stage, mark
from .gpu import doctor
from .render import verified_receipt
def evidence(p, video, phase="preview"):
    if phase not in ("preview","final"):raise ValueError(phase)
    if not video.is_file():raise FileNotFoundError(video)
    require_stage(p,"timeline"); receipt=verified_receipt(p,phase,video)
    previous=p/"reports"/f"{phase}-evidence.json"
    if read(p/"project.json").get("workflow_version",4)>=5 and previous.is_file():
        ev=read(previous)
        if ev.get("video_sha256")==digest(video) and ev.get("timeline_sha256")==digest(p/"plan/timeline.json") and ev.get("match_context_sha256")==digest(p/"analysis/match-context.json") and ev.get("technical_ok") and ev.get("frames") and all((p/x["file"]).is_file() and digest(p/x["file"])==x["sha256"] for x in ev["frames"]):
            if phase=="preview" and read(p/"state.json")["stages"]["preview"]["status"]!="passed":mark(p,"preview","passed",{"sha256":ev["video_sha256"]})
            return {**ev,"reused":True}
    t=read(p/"plan/timeline.json")
    info=inspect_media(video); fps=t["fps"]; limit=t["duration_frames"]
    if not info.get("video_codec") or not info["has_audio"]:raise RuntimeError("Preview must include both video and audio")
    # Extract every scene boundary (+/- 1 frame), every element boundary, and regular one-second samples.
    frames={0,limit-1}
    for s in t["shots"]:
        for x in [s["start_frame"],s["end_frame"],(s["start_frame"]+s["end_frame"])//2]+[x for e in s.get("elements",[]) for x in (e["start_frame"],e["end_frame"])]:
            frames.update(y for y in (x-1,x,x+1) if 0<=y<limit)
    frames.update(range(0,limit,fps))
    out=p/phase/"frames";out.mkdir(parents=True,exist_ok=True)
    options=[]
    if read(p/"project.json").get("workflow_version",4)>=5:
        import tempfile, shutil
        # One sequential GPU decode for all samples rather than one process per frame.
        # FFmpeg filter script avoids Windows command-line length limits.
        with tempfile.TemporaryDirectory(prefix="flowcut-evidence-",dir=out) as temp:
            temp=Path(temp); filter_script=temp/"select.txt"
            expr="+".join(f"eq(n,{ix})" for ix in sorted(frames))
            filter_script.write_text("hwdownload,format=nv12,select='"+expr+"'",encoding="utf-8")
            run(["ffmpeg","-hide_banner","-loglevel","error","-y","-hwaccel","cuda","-hwaccel_device",str(settings()["gpu"]["device"]),"-hwaccel_output_format","cuda","-i",video,"-an","-filter_script:v",filter_script,"-fps_mode","passthrough","-q:v","3",temp/"%08d.jpg"],timeout=1800)
            files=sorted(temp.glob("*.jpg"))
            if len(files)!=len(frames) or any(not f.stat().st_size for f in files):raise RuntimeError("Batch frame sampling count differs from exact frame plan")
            for ix,f in zip(sorted(frames),files):
                dest=out/f"{ix:08}.jpg";shutil.move(f,dest)
                options.append({"frame":ix,"time":ix/fps,"file":str(dest.relative_to(p)),"sha256":digest(dest)})
    else:
        for ix in sorted(frames):
            dest=out/f"{ix:08}.jpg"
            if dest.exists():dest.unlink()
            # Video GPU decode. JPEG writing/host transfer are CPU-assisted.
            run(["ffmpeg","-hide_banner","-loglevel","error","-y","-hwaccel","cuda","-hwaccel_device",str(settings()["gpu"]["device"]),"-hwaccel_output_format","cuda","-ss",f"{ix/fps:.6f}","-i",video,"-frames:v","1","-vf","hwdownload,format=nv12","-q:v","3",dest],timeout=90)
            if not dest.is_file() or dest.stat().st_size==0:raise RuntimeError(f"Missing sampled frame {ix}")
            options.append({"frame":ix,"time":ix/fps,"file":str(dest.relative_to(p)),"sha256":digest(dest)})
    # FFmpeg blackdetect/volumedetect are CPU-assisted diagnostics, not inference or rendering.
    metrics=run(["ffmpeg","-hide_banner","-hwaccel","cuda","-hwaccel_device",str(settings()["gpu"]["device"]),"-hwaccel_output_format","cuda","-i",video,"-vf","hwdownload,format=nv12,blackdetect=d=0.12:pix_th=0.10","-af","volumedetect","-f","null","-"],timeout=600).stderr
    raw=p/"reports"/f"{phase}-ffmpeg.txt";raw.write_text(metrics,encoding="utf-8")
    report={"time":utc(),"phase":phase,"video":str(video.resolve()),"video_sha256":digest(video),"match_context_sha256":digest(p/"analysis/match-context.json"),"timeline_sha256":digest(p/"plan/timeline.json"),"media":info,"frames":options,"diagnostics":str(raw.relative_to(p))}
    report["duration_ok"]=abs(info["duration"]-limit/fps)<=settings()["quality"]["duration_tolerance_sec"]
    expected=receipt.get("expected_canvas",[t["width"],t["height"]]) if phase=="preview" else [t["width"],t["height"]]
    report["canvas_ok"]=[info["width"],info["height"]]==expected and abs(info.get("fps",0)-fps)<0.1
    import re
    report["black_events"]=re.findall(r"black_start:[^\r\n]+",metrics)
    volume=re.findall(r"max_volume:\s*(-?[\d.]+) dB",metrics)
    report["peak_db"]=float(volume[-1]) if volume else None
    report["audio_present"]=report["peak_db"] is not None and report["peak_db"]>-55
    report["technical_ok"]=report["duration_ok"] and report["canvas_ok"] and report["audio_present"]
    write(p/"reports"/f"{phase}-evidence.json",report)
    if phase=="preview":mark(p,"preview","passed" if report["technical_ok"] else "failed",{"sha256":report["video_sha256"]})
    return report
AUDIT_ROLES={"creative","visual","motion","audio","technical"}
def review_gate(p,update_state=True,write_report=True):
    require_stage(p,"preview")
    ev=read(p/"reports/preview-evidence.json")
    timeline=digest(p/"plan/timeline.json")
    current=Path(ev["video"])
    folders=p/"reports"/"goldfish"
    if write_report:folders.mkdir(exist_ok=True)
    errors=[]; audited=set(); reviewers=set()
    if not current.is_file() or digest(current)!=ev["video_sha256"]:errors.append("Preview media changed")
    context=digest(p/"analysis/match-context.json")
    if ev.get("match_context_sha256")!=context:errors.append("Match input changed after preview")
    if timeline!=ev["timeline_sha256"]:errors.append("Timeline changed after preview")
    try:verified_receipt(p,"preview",current)
    except Exception as exc:errors.append("Preview receipt: "+str(exc))
    if not ev.get("technical_ok"):errors.append("Preview duration, canvas, frame rate or audible audio check failed")
    for frame in ev["frames"]:
        path=p/frame["file"]
        if not path.exists() or digest(path)!=frame["sha256"]:errors.append(f"Frame evidence missing/changed: {frame['frame']}")
    if read(p/"project.json").get("workflow_version",4)>=5:
        from .reviewpolicy import check,media_hashes
        try:
            policy=check(p,"preview",media_hashes(p,"preview",ev));audited=set(policy["domains"])
        except (OSError,ValueError,KeyError,TypeError) as exc:errors.append("Consolidated review: "+str(exc))
    else:
        for path in sorted(folders.glob("*.json")):
            try:
                r=read(path); role=r["role"]; rid=r["agent_run_id"]
                if role not in AUDIT_ROLES or role in audited or not rid or rid in reviewers:raise ValueError("Duplicate role/agent or invalid role")
                if r.get("fresh_context") is not True:raise ValueError("Missing fresh-context attestation")
                if r.get("preview_sha256")!=ev["video_sha256"] or r.get("timeline_sha256")!=timeline or r.get("match_context_sha256")!=context:raise ValueError("Stale evidence")
                if r["verdict"]!="pass" or any(x.get("severity") in ("critical","major") and x.get("status")!="resolved" for x in r.get("findings",[])):
                    errors.append(f"{role}: unresolved review")
                if not r.get("evidence_checked") or not r.get("summary"):raise ValueError("Review lacks evidence references/summary")
                audited.add(role);reviewers.add(rid)
            except (KeyError,TypeError,ValueError) as exc:errors.append(f"{path.name}: {exc}")
        missing=AUDIT_ROLES-audited
        if missing:errors.append(f"Missing independent roles: {', '.join(sorted(missing))}")
    result={"time":utc(),"passed":not errors,"errors":errors,"audited_roles":sorted(audited),"preview_sha256":ev["video_sha256"],"timeline_sha256":timeline,"match_context_sha256":context,"limitation":"Report checks enforce completeness and evidence hashes; only the host's EGM runtime can establish authentic independent agents."}
    if write_report:write(p/"reports/review-gate.json",result)
    md="# Review report\n\n"+("PASS" if result["passed"] else "BLOCKED")+"\n\n" + "\n".join("- "+e for e in errors)+"\n\nAudited roles: "+", ".join(sorted(audited))
    if write_report:(p/"reports"/"REVIEW_REPORT.md").write_text(md,encoding="utf-8")
    if update_state:mark(p,"review","passed" if not errors else "failed",result)
    return result
def final_gate(p,video):
    require_stage(p,"review")
    if not review_gate(p,update_state=False)["passed"]:raise ValueError("Preview review expired")
    gate=read(p/"reports/review-gate.json")
    if not gate["passed"] or gate["timeline_sha256"]!=digest(p/"plan/timeline.json"):raise ValueError("Stale review approval")
    # Actual device smoke tests mandatory at delivery.
    gpu=doctor(deep=False)
    if not gpu["passed"]:raise RuntimeError("GPU policy failed; final delivery blocked.")
    receipt=verified_receipt(p,"final",video)
    if receipt.get("gpu_requested") is not True or receipt.get("hardware_evidence_verified") is not True or receipt.get("final_sha256")!=digest(video):raise ValueError("Final render hardware proof/receipt missing or stale.")
    if read(p/"project.json").get("workflow_version",4)>=5:
        result=read(p/"reports/final-evidence.json")
        if result.get("video_sha256")!=digest(video) or result.get("timeline_sha256")!=digest(p/"plan/timeline.json") or result.get("match_context_sha256")!=digest(p/"analysis/match-context.json"):raise ValueError("Final evidence stale; run evidence --phase final first")
        for frame in result["frames"]:
            f=p/frame["file"]
            if not f.is_file() or digest(f)!=frame["sha256"]:raise ValueError("Final frame evidence changed")
    else:result=evidence(p,video,"final")
    canvas=read(p/"project.json")["canvas"]
    if result["media"]["width"]!=canvas["width"] or result["media"]["height"]!=canvas["height"] or not result["technical_ok"]:
        raise ValueError("Final resolution/duration differs from plan")
    # Independently inspect fresh final frames; no auto-pass from preview alone.
    if read(p/"project.json").get("workflow_version",4)>=5:
        from .reviewpolicy import check,media_hashes
        check(p,"final",media_hashes(p,"final",result))
    else:
        final_report=read(p/"reports/final-review.json")
        if final_report.get("fresh_context") is not True or final_report.get("verdict")!="pass" or final_report.get("video_sha256")!=digest(video) or not final_report.get("evidence_checked") or not final_report.get("agent_run_id") or final_report.get("match_context_sha256")!=digest(p/"analysis/match-context.json"):
            raise ValueError("Fresh final independent review required")
    mark(p,"render","passed",receipt)
    mark(p,"final_verify","passed",{"final_sha256":digest(video),"path":str(video)})
    return {"passed":True,"path":str(video),"sha256":digest(video)}
