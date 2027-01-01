"""Consolidated review policy for new projects; legacy report gates remain unchanged.
Assertions are checked against actual evidence, not a proof of agent identity.
"""
from pathlib import Path
from .common import read, write, digest, utc
from .projectflow import require_ready, MODES
DOMAIN={"plan":{"direction","timeline","rights","continuity"},"preview":{"creative","visual","motion","audio","technical","rights"},"final":{"creative","visual","motion","audio","technical","rights"},"preview-hardware":{"hardware"},"final-hardware":{"hardware"}}
def plan_hashes(p):
    return {"match_context_sha256":digest(p/"analysis/match-context.json"),"timeline_sha256":digest(p/"plan/timeline.json"),"direction_sha256":digest(p/"plan/DIRECTION.md"),"asset_plan_sha256":digest(p/"plan/ASSET_PLAN.md"),"grill_sha256":digest(p/"analysis/project-grill.json"),"motion_manifest_sha256":digest(p/"analysis/motion-library/manifest.json"),"motion_component_sha256":digest(p/"analysis/motion-library/motion.mjs")}
def media_hashes(p, phase, e):
    hashes={**plan_hashes(p),"video_sha256":e["video_sha256"],"evidence_sha256":digest(p/"reports"/f"{phase}-evidence.json")}
    return hashes

def hardware_hashes(p,phase,r):return {**plan_hashes(p),"video_sha256":r["final_sha256"],"log_sha256":r["render_log_sha256"],"telemetry_sha256":r["telemetry_sha256"]}

def path(p,phase):return p/"reports"/"consolidated"/(phase+".json")

def check(p, phase, hashes):
    decision=require_ready(p); mode=decision["review_mode"]; budget=MODES[mode]; r=read(path(p,phase)); covered=set(); identities=set()
    if r.get("phase")!=phase or r.get("review_mode")!=mode or r.get("verdict")!="pass" or r.get("hashes")!=hashes:raise ValueError("Consolidated "+phase+" review missing, stale or failed")
    def findings_ok(findings):return isinstance(findings,list) and not any(x.get("severity") in ("critical","major") and x.get("status")!="resolved" for x in findings)
    if not findings_ok(r.get("findings")):raise ValueError("Unresolved consolidated findings")
    editor=r.get("editor_check",{})
    if editor.get("verdict")!="pass" or not editor.get("evidence_checked") or not str(editor.get("summary","")).strip() or not DOMAIN[phase].issubset(set(editor.get("domains",[]))) or not findings_ok(editor.get("findings")):raise ValueError("Missing editor check of required domains")
    if phase in ("preview","final") and editor.get("playback_checked") is not True:raise ValueError("Editor must inspect actual moving video and audio playback")
    if phase.endswith("hardware") and not (editor.get("browser_gpu_evidence") and editor.get("nvenc_evidence")):raise ValueError("Hardware evidence must be explicitly inspected")
    reviewers=r.get("reviewers",[])
    if not isinstance(reviewers,list):raise ValueError("Reviewers must be a list")
    # Hardware review can be combined with the same ongoing independent reviewer; quick explicitly self-reviews.
    required=0 if budget==0 else (1 if phase.endswith("hardware") else budget)
    if len(reviewers)!=required:raise ValueError(f"{mode} mode requires {required} independent reviewers at {phase}; no automatic extra team")
    for a in reviewers:
        rid=a.get("agent_run_id")
        if not isinstance(rid,str) or not rid.strip() or "REPLACE" in rid or rid in identities or a.get("independent_context") is not True or a.get("verdict")!="pass" or not a.get("evidence_checked") or not str(a.get("summary","")).strip() or not findings_ok(a.get("findings")):raise ValueError("Independent reviewer attestation incomplete")
        if phase in ("preview","final") and a.get("playback_checked") is not True:raise ValueError("Independent review needs playback evidence")
        if phase.endswith("hardware") and not(a.get("browser_gpu_evidence") and a.get("nvenc_evidence")):raise ValueError("Independent hardware evidence missing")
        covered.update(a.get("domains",[]));identities.add(rid)
    if required and not DOMAIN[phase].issubset(covered):raise ValueError("Independent review domain coverage incomplete")
    assignments=p/"reports/consolidated/reviewer-assignment.json"
    if assignments.is_file():
        a=read(assignments)
        if a.get("mode")==mode:
            bound=set(a.get("reviewer_ids",[]))
            if phase=="plan" and identities!=bound:raise ValueError("Plan repair must reuse the original reviewer contexts; no extra reviewer team")
            if phase!="plan" and (not identities.issubset(bound) or len(bound)!=budget):raise ValueError("Review must reuse the bound independent contexts")
            if phase!="plan" and budget and {x.get("agent_run_id") for x in read(path(p,"plan")).get("reviewers",[])}!=bound:raise ValueError("Plan reviewer IDs differ from the bound assignment")
    # Plan's real independent reviewer IDs are the project's fixed budget (reuse the same isolated contexts).
    if phase!="plan" and budget:
        assigned={a.get("agent_run_id") for a in read(path(p,"plan")).get("reviewers",[])}
        if not identities.issubset(assigned) or len(assigned)!=budget:raise ValueError("Reuse the project's original independent reviewer contexts; do not spawn extra reviewers")
    return {"passed":True,"mode":mode,"reviewer_ids":sorted(identities),"domains":sorted(DOMAIN[phase]),"limitation":"Attestations are hash-bound; actual independent contexts and playback must be established by the host."}

def brief(p, phase):
    """Generate a deliberately failing draft with actual hashes, no invented review."""
    d=require_ready(p);mode=d["review_mode"];budget=MODES[mode]
    if phase=="plan":hashes=plan_hashes(p)
    elif phase.endswith("-hardware"):
        before=phase.split('-')[0];hashes=hardware_hashes(p,before,read(p/"reports"/f"{before}-render.json"))
    else:hashes=media_hashes(p,phase,read(p/"reports"/f"{phase}-evidence.json"))
    dest=path(p,phase)
    return {"phase":phase,"review_mode":mode,"required_independent_reviewers":0 if not budget else 1 if phase.endswith("hardware") else budget,"required_domains":sorted(DOMAIN[phase]),"destination":str(dest),"assigned_reviewers":[a["agent_run_id"] for a in read(path(p,"plan")).get("reviewers",[])] if phase!="plan" and budget else [],"draft":{"phase":phase,"review_mode":mode,"verdict":"fail","hashes":hashes,"editor_check":{"verdict":"fail","domains":sorted(DOMAIN[phase]),"summary":"","evidence_checked":[],"findings":[],"playback_checked":False,"browser_gpu_evidence":"","nvenc_evidence":""},"reviewers":[],"findings":[]}}


def bind_plan(p, result):
    if result.get("passed") is not True:raise ValueError("Cannot bind a failed plan review")
    path=p/"reports/consolidated/reviewer-assignment.json"
    value={"mode":result["mode"],"reviewer_ids":result["reviewer_ids"]}
    if path.is_file():
        before=read(path)
        if before.get("mode")==value["mode"]:
            if before!=value:raise ValueError("Reviewer context drift")
            return
    write(path,value)
