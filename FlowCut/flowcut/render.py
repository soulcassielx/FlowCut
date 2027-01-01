"""Strict-GPU launch of installed HyperFrames, alongside device telemetry.
Composition authoring is delegated to original upstream skills; no bespoke renderer.
"""
import os, shutil, subprocess, threading, time, re, json, hashlib
from pathlib import Path
from .common import ROOT, read, write, settings, run, digest, utc, inspect_media
from .gpu import doctor
from .plan import require_stage, require_plan_review, verify_staged_assets
def composition_digest(p):
    root=p/"composition";h=hashlib.sha256()
    for f in sorted(root.rglob("*")):
        rel=f.relative_to(root)
        if not f.is_file() or any(part in ("node_modules",".git",".hyperframes","renders","dist") for part in rel.parts):continue
        if f.is_symlink() or not f.resolve().is_relative_to(root.resolve()):raise ValueError("External symlink in composition")
        h.update(rel.as_posix().encode());h.update(digest(f).encode())
    return h.hexdigest()
def hyperframes_command():
    # Prefer installed official skill wrapper. Upstream repo is a checkout, not a rewritten skill.
    from .shared import upstream_path, configured, runtime
    # Prefer the actual pinned executable, so the upstream skill wrapper cannot auto-fetch a package.
    local=(runtime() if configured() else ROOT)/"node_modules/.bin"/("hyperframes.cmd" if os.name=="nt" else "hyperframes")
    if local.is_file():return [str(local)]
    if configured():raise RuntimeError("Pinned shared HyperFrames executable missing; repair the selected runtime explicitly (no implicit npm fetch).")
    wrapper=upstream_path()/"hyperframes/skills/hyperframes/scripts/plugin-cli.mjs"
    if wrapper.is_file():return ["node",str(wrapper)]
    raise RuntimeError("Install upstream HyperFrames and its official skill/launcher first (see INITIALIZE_ANTIGRAVITY.md).")
def launch(p,phase):
    if phase not in ("preview","final"):raise ValueError(phase)
    from .shared import ensure_project_runtime
    ensure_project_runtime(p)
    require_stage(p,"timeline");require_stage(p,"direction");require_stage(p,"matches");require_plan_review(p)
    if not (p/"composition/index.html").exists():raise ValueError("Create composition/index.html with original HyperFrames skills first.")
    plan=read(p/"plan/timeline.json")
    if plan["engine"]!="hyperframes":raise ValueError("This launcher supports HyperFrames only. See docs/ENGINES.md for optional upstream Remotion workflow.")
    stage=read(p/"state.json")["stages"]["timeline"]["evidence"]
    if stage["timeline_sha256"]!=digest(p/"plan/timeline.json"):raise ValueError("Timeline changed; revalidate")
    verify_staged_assets(p)
    comp=composition_digest(p)
    if phase=="final":
        require_stage(p,"review")
        from .review import review_gate
        if not review_gate(p,update_state=False)["passed"]:raise ValueError("Review gate no longer valid")
        previous=read(p/"reports/preview-render.json")
        if previous.get("composition_sha256")!=comp or previous.get("timeline_sha256")!=stage["timeline_sha256"]:
            raise ValueError("Composition changed after preview: new preview and independent review required.")
    if read(p/"project.json").get("workflow_version",4)>=5:
        try:
            existing=read(p/"reports"/f"{phase}-render.json")
            current=verified_receipt(p,phase,Path(existing["file"]))
            return {**current,"reused":True}
        except (OSError,ValueError,KeyError,RuntimeError,TypeError):pass
    gpu=doctor(deep=False)
    if not gpu["passed"]: raise RuntimeError("GPU doctor failed; refusing render.")
    cmd=hyperframes_command()
    render_env={**os.environ,"npm_config_offline":"true"}
    help_=subprocess.run(cmd+["render","--help"],cwd=p/"composition",capture_output=True,text=True,timeout=60,env=render_env)
    helptext=help_.stdout+help_.stderr
    if help_.returncode or any(s not in helptext for s in ("--gpu","--browser-gpu","--workers","--output")):
        raise RuntimeError("Installed HyperFrames version lacks documented strict GPU options; inspect actual CLI, do not guess.")
    out=p/("preview/preview.mp4" if phase=="preview" else "output/final.mp4")
    out.parent.mkdir(exist_ok=True)
    # Do not let stale output satisfy verification.
    if out.exists():out.unlink()
    args=cmd+["render","--gpu","--browser-gpu","--workers",str(settings()["gpu"]["workers"]),"--output",str(out.resolve())]
    expected_canvas=[plan["width"],plan["height"]]
    if read(p/"project.json").get("workflow_version",4)>=5:
        if "--quality" in helptext and "draft" in helptext and "delivery" in helptext:args += ["--quality","draft" if phase=="preview" else "delivery"]
        # Only opt in to a lower-resolution preset when the installed CLI explicitly advertises it.
        if phase=="preview" and "--resolution" in helptext:
            w,h=expected_canvas; preset, dims={(1920,1080):("landscape-720p",[1280,720]),(1080,1920):("portrait-720p",[720,1280]),(1080,1080):("square-720p",[720,720])}.get((w,h),(None,None))
            if preset and preset in helptext:args += ["--resolution",preset];expected_canvas=dims
    logs=p/"reports"/f"{phase}-render.log";samples=[];stop=threading.Event()
    def poll():
        while not stop.is_set():
            try:
                q=run(["nvidia-smi","--query-gpu=index,name,utilization.gpu,utilization.encoder,memory.used","--format=csv,noheader,nounits"],timeout=5)
                samples.append({"time":utc(),"query":q.stdout.strip()})
            except Exception as exc:samples.append({"time":utc(),"error":str(exc)})
            stop.wait(0.4)
    thread=threading.Thread(target=poll,daemon=True);thread.start()
    try:
        with logs.open("w",encoding="utf-8") as fh:
            proc=subprocess.Popen(args,cwd=p/"composition",stdout=fh,stderr=subprocess.STDOUT,text=True,env=render_env)
            try:code=proc.wait(timeout=7200)
            except subprocess.TimeoutExpired:
                proc.kill();proc.wait();raise RuntimeError("Render timed out.")
    finally:stop.set();thread.join(timeout=6)
    write(p/"reports"/f"{phase}-gpu-telemetry.json",samples)
    text=logs.read_text(encoding="utf-8",errors="replace")
    if code or not out.is_file() or not out.stat().st_size:raise RuntimeError(f"HyperFrames render failed: {logs}")
    # Do not treat the presence of a hardware flag as proof; record observed encoder telemetry.
    encoder_activity=False; gpu_activity=False
    for sample in samples:
        for row in sample.get("query","").splitlines():
            vals=[v.strip() for v in row.split(",")]
            try:
                if int(vals[0])==settings()["gpu"]["device"]:
                    gpu_activity|=int(vals[2])>0;encoder_activity|=int(vals[3])>0
            except (ValueError,IndexError): pass
    # Failure phrases only; logs may mention disabled software paths, so auditor checks context.
    fallback_lines=[line for line in text.splitlines() if re.search(r"fall(?:ing)? back.*(?:software|cpu)|using.*(?:swiftshader|llvmpipe|libx264)",line,re.I)]
    report={"phase":phase,"time":utc(),"gpu_requested":True,"command":args,"doctor":gpu,"gpu_activity_observed":gpu_activity,"nvenc_activity_observed":encoder_activity,"software_fallback_log_lines":fallback_lines,"hardware_evidence_verified":False,"composition_sha256":comp,"match_context_sha256":digest(p/"analysis/match-context.json"),"timeline_sha256":stage["timeline_sha256"],"file":str(out.resolve()),"final_sha256":digest(out),"expected_canvas":expected_canvas,"media":inspect_media(out),"render_log":str(logs.relative_to(p)),"render_log_sha256":digest(logs),"telemetry_sha256":digest(p/"reports"/f"{phase}-gpu-telemetry.json")}
    write(p/"reports"/f"{phase}-render.json",report)
    if phase=="final":write(p/"reports/render-receipt.json",report)
    if fallback_lines:raise RuntimeError("Render reported possible software fallback. Inspect log; final gate remains blocked.")
    return report

def verify_hardware(p,phase):
    if phase not in ("preview","final"):raise ValueError(phase)
    require_plan_review(p);verify_staged_assets(p)
    path=p/"reports"/f"{phase}-render.json";receipt=read(path)
    if receipt.get("match_context_sha256")!=digest(p/"analysis/match-context.json"):raise ValueError("Stale match context")
    log=p/receipt["render_log"];telemetry=p/"reports"/f"{phase}-gpu-telemetry.json"
    if (digest(log)!=receipt["render_log_sha256"] or digest(telemetry)!=receipt["telemetry_sha256"] or digest(Path(receipt["file"]))!=receipt["final_sha256"] or receipt["composition_sha256"]!=composition_digest(p) or receipt["timeline_sha256"]!=digest(p/"plan/timeline.json")):raise ValueError("Stale hardware evidence")
    if not(receipt["gpu_requested"] and receipt["doctor"]["passed"] and receipt["nvenc_activity_observed"] and receipt["gpu_activity_observed"]) or receipt["software_fallback_log_lines"]:raise ValueError("Hardware usage unproven or fallback indicated; rerender/investigate rather than override")
    if read(p/"project.json").get("workflow_version",4)>=5:
        from .reviewpolicy import check,hardware_hashes,path as review_path
        check(p,phase+"-hardware",hardware_hashes(p,phase,receipt));audit_path=review_path(p,phase+"-hardware")
    else:
        audit_path=p/"reports"/f"{phase}-hardware-review.json";audit=read(audit_path)
        fields={"video_sha256":receipt["final_sha256"],"log_sha256":receipt["render_log_sha256"],"telemetry_sha256":receipt["telemetry_sha256"]}
        if any(audit.get(k)!=v for k,v in fields.items()) or audit.get("fresh_context") is not True or audit.get("verdict")!="pass" or not audit.get("agent_run_id") or not audit.get("browser_gpu_evidence") or not audit.get("nvenc_evidence"):raise ValueError("Independent hardware review missing or incomplete")
    receipt["hardware_evidence_verified"]=True
    receipt["hardware_review_sha256"]=digest(audit_path)
    write(path,receipt)
    if phase=="final":write(p/"reports/render-receipt.json",receipt)
    return {"passed":True,"phase":phase,"video_sha256":receipt["final_sha256"]}
def verified_receipt(p,phase,video):
    require_plan_review(p);verify_staged_assets(p)
    r=read(p/"reports"/f"{phase}-render.json")
    if r.get("match_context_sha256")!=digest(p/"analysis/match-context.json"):raise ValueError("Stale match context")
    if read(p/"project.json").get("workflow_version",4)>=5:
        from .reviewpolicy import path as review_path,check,hardware_hashes
        audit_path=review_path(p,phase+"-hardware")
        check(p,phase+"-hardware",hardware_hashes(p,phase,r))
    else:audit_path=p/"reports"/f"{phase}-hardware-review.json"
    if not r.get("hardware_evidence_verified") or r["hardware_review_sha256"]!=digest(audit_path):raise ValueError("Hardware proof must pass verify-hardware")
    if r["final_sha256"]!=digest(video) or r["composition_sha256"]!=composition_digest(p) or r["timeline_sha256"]!=digest(p/"plan/timeline.json"):raise ValueError("Video/plan/composition not bound to rendered receipt")
    if digest(p/r["render_log"])!=r["render_log_sha256"] or digest(p/"reports"/f"{phase}-gpu-telemetry.json")!=r["telemetry_sha256"]:raise ValueError("Render evidence changed")
    return r
