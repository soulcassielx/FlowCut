"""Per-project Grill Me, reusable style profiles and safe checkpoint diagnosis."""
import json, re, shutil
from pathlib import Path
from .common import ROOT, read, write, digest, utc, settings
from . import references, shared
MODES={"quick":0,"standard":1,"deep":2}
FIELDS=("audience","goal","look","pacing","typography","palette","captions","motion","sound","avoid")
def v5(p):return read(p/"project.json").get("workflow_version",4)>=5

def builtin_styles():
    return {x["id"]:x for x in read(ROOT/"registry/styles.json")["styles"]}
def style_path(id):
    if not references.ID.fullmatch(id):raise ValueError("Invalid style ID")
    p=shared.profiles_dir()/(id+".json")
    if p.is_file():return p
    return ROOT/"style-profiles"/(id+".json")
def validate_profile(obj):
    if not isinstance(obj,dict) or not references.ID.fullmatch(str(obj.get("id",""))):raise ValueError("Invalid style ID")
    if not isinstance(obj.get("description"),str) or not obj["description"].strip() or not isinstance(obj.get("techniques"),list) or not obj["techniques"] or any(not isinstance(s,str) or not s.strip() for s in obj["techniques"]):raise ValueError("Describe actual transferable techniques")
    if obj.get("status") not in ("observed","approved"):raise ValueError("Style must be observed or explicitly approved")
    if not obj.get("preview_evidence") or obj["preview_evidence"]=="pending":raise ValueError("Supply actual observed or original preview evidence")
    refs=obj.get("references",[])
    if not isinstance(refs,list):raise ValueError("References must be a list")
    seen=set(); observed=0
    for r in refs:
        url=r.get("url",""); access=r.get("access")
        if not isinstance(url,str) or not (url.startswith("https://") or url.startswith("user-clip:")) or url in seen:raise ValueError("Invalid/duplicate reference")
        seen.add(url)
        if access not in ("full","partial","unavailable"):raise ValueError("Record actual reference access")
        if not isinstance(r.get("limitations"),str):raise ValueError("Record limitations even for full access")
        if access in ("full","partial"):
            if not r.get("observations") or not isinstance(r["observations"],list):raise ValueError("Observed reference needs evidence")
            observed+=1
        elif r.get("observations"):raise ValueError("Do not invent observations for inaccessible reference")
    if obj["status"]=="observed" and not observed:raise ValueError("Observed profile requires at least one genuinely inspected reference")
    mapping=obj.get("recipe_mapping",{})
    if not isinstance(mapping,dict):raise ValueError("Invalid recipe mapping")
    from .motion import registry
    known={r["id"] for r in registry()["recipes"]}
    if any(not isinstance(ids,list) or not ids or any(not isinstance(i,str) or i not in known for i in ids) for ids in mapping.values()):raise ValueError("Unknown motion recipe in style")
    return obj

def saved_style(id):
    if id in builtin_styles():raise ValueError("Built-in IDs cannot be used as saved profiles")
    obj=validate_profile(read(style_path(id)))
    if obj["id"]!=id:raise ValueError("Profile ID does not match filename")
    return obj

def save_style(file, confirmed=False):
    obj=validate_profile(read(file))
    if obj["status"]=="approved" and not confirmed:raise ValueError("User confirmation required for approved style")
    id=obj["id"]
    if id in builtin_styles():raise ValueError("Choose a separate reusable style ID")
    target=shared.profiles_dir()/(id+".json")
    existing=style_path(id)
    if existing.exists() and read(existing)!=obj:raise ValueError("Style already exists; use a new versioned ID to preserve previous profiles")
    if not target.exists():write(target,obj)
    return {"passed":True,"profile":id,"path":str(target),"status":obj["status"],"message":"The reusable style has been saved. New projects can choose it independently."}

def list_styles():
    seen={**builtin_styles()}
    ids={f.stem for folder in (ROOT/"style-profiles",shared.profiles_dir()) for f in folder.glob("*.json")}
    for id in sorted(ids-set(seen)):
        try:seen[id]=saved_style(id)
        except (ValueError,OSError,TypeError,KeyError,AttributeError):continue
    return [{"id":k,"name":v.get("name",k),"description":v["description"],"status":v.get("status","builtin"),"family":v.get("family",k),"style_mode":"builtin" if k in builtin_styles() else "saved","defaults":v.get("defaults",{})} for k,v in seen.items()]
def begin(p):
    if not v5(p):raise ValueError("This is a legacy job; preserve its existing workflow")
    request=references.prepare(p)
    existing=p/"analysis/project-grill.json"
    if existing.is_file():
        try:
            require_ready(p)
            return {"passed":True,"status":"approved","selection":read(p/"analysis/reference-selection.json"),"message":"Your choices for this video are already saved."}
        except ValueError:pass
    return {"passed":True,"status":"needs_confirmation","reference_route":request,"saved_defaults":read(p/"analysis/style-preferences.json"),"choices":list_styles(),"canvas":read(p/"project.json")["canvas"],"review_modes":MODES,"answer_template":str(ROOT/"templates/project-grill.example.json"),"message":"What should this particular video look and feel like? Confirm a saved style, a reference style or a custom look."}

def approve(p, file, confirmed=False):
    if not v5(p):raise ValueError("This is not a v0.5 project")
    if not confirmed:raise ValueError("Confirm the actual Project Grill Me choices with the user first")
    data=read(file); request=read(p/"analysis/reference-request.json")
    if not isinstance(data,dict) or any(not isinstance(data.get(k),str) or not data[k].strip() or data[k].startswith("REPLACE") for k in FIELDS):raise ValueError("Complete the project answers in simple English (use 'none' explicitly when appropriate)")
    mode=data.get("review_mode")
    if mode not in MODES:raise ValueError("Choose quick, standard or deep review")
    if type(data.get("allow_high_cost")) is not bool:raise ValueError("Specify permission for high-cost scenes")
    if request["reference_sha256"]!=digest(references.input_path(p)) or request["preferences_sha256"]!=digest(p/"analysis/style-preferences.json"):raise ValueError("References/preferences changed; prepare again")
    project=read(p/"project.json"); style=data.get("style_id"); kind=data.get("style_mode")
    if kind=="builtin":
        if style not in builtin_styles():raise ValueError("Choose an existing style family")
        snapshot=builtin_styles()[style]
    elif kind=="saved":
        snapshot=saved_style(str(style))
    elif kind=="custom":
        if style!="custom":raise ValueError("Use style_id custom")
        snapshot={"id":"custom","description":data["look"],"family":"custom","techniques":[data["motion"]]}
    elif kind=="saved-defaults":
        prefs=read(p/"analysis/style-preferences.json")
        if style!="saved-defaults" or prefs.get("status")!="approved":raise ValueError("Saved default preferences are not confirmed")
        snapshot={"id":"saved-defaults","description":data["look"],"family":"custom","preferences":prefs,"techniques":[data["motion"]]}
    else:raise ValueError("Choose builtin, saved, custom or saved-defaults")
    canvas=project["canvas"].copy()
    aspect=data.get("aspect","")
    if aspect:
        if aspect not in ("16:9","9:16","1:1"):raise ValueError("Choose a supported aspect ratio or leave blank to retain the current canvas")
        video=settings()["video"];w,h=video["width"],video["height"]
        canvas["width"],canvas["height"]=(h,w) if aspect=="9:16" else (1080,1080) if aspect=="1:1" else (w,h)
    refs=request["links"]
    if refs:
        # All active links must be accounted for. Unavailable references have explicit limitations.
        reports={x.get("url"):x for x in data.get("reference_observations",[])}
        for url in refs:
            r=reports.get(url,{})
            if r.get("access") not in ("full","partial","unavailable") or not isinstance(r.get("limitations"),str):raise ValueError("Record access and limitations for each project reference: "+url)
            if r["access"]!="unavailable" and not r.get("observations"):raise ValueError("Missing viewed evidence: "+url)
            if r["access"]=="unavailable" and r.get("observations"):raise ValueError("Unavailable reference cannot have observations")
        if not any(reports[u]["access"]!="unavailable" for u in refs) and not str(data.get("fallback_reason","")).strip():raise ValueError("Explain the fallback if all references were unavailable")
    from .motion import snapshot as snapshot_motion
    snapshot_motion(p)
    decision={"schema":1,"request":request,"answers":data,"profile_snapshot":snapshot,"canvas":canvas,"review_mode":mode,"reviewer_budget":MODES[mode],"approved":True}
    f=p/"analysis/project-grill.json"
    if f.exists() and read(f)==decision:
        try:
            require_ready(p)
            return {"passed":True,"unchanged":True,"style":style,"review_mode":mode}
        except (ValueError,OSError,KeyError):pass
    write(f,decision)
    selection={"mode":"project-grill-me","profile":style,"profile_snapshot":snapshot,"request":request,"grill_sha256":digest(f)}
    write(p/"analysis/reference-selection.json",selection)
    project["selected_style"]=style;project["canvas"]=canvas;write(p/"project.json",project)
    from .plan import mark
    mark(p,"matches","pending",{"reason":"Project creative decisions confirmed; update matching and planning"})
    return {"passed":True,"style":style,"review_mode":mode,"reviewer_budget":MODES[mode],"message":"Your editing style is confirmed for this video."}

def require_ready(p):
    s=p/"analysis/reference-selection.json"; f=p/"analysis/project-grill.json"; req=p/"analysis/reference-request.json"
    if not all(x.is_file() for x in (s,f,req)):raise ValueError("Finish and confirm Project Grill Me first")
    d=read(f); r=read(req); selection=read(s)
    if d.get("approved") is not True or d.get("review_mode") not in MODES or d.get("reviewer_budget")!=MODES[d["review_mode"]] or d.get("request")!=r or selection.get("request")!=r or selection.get("grill_sha256")!=digest(f) or selection.get("profile_snapshot")!=d.get("profile_snapshot"):raise ValueError("Project Grill Me is stale; confirm choices again")
    project=read(p/"project.json")
    if selection.get("profile")!=project.get("selected_style") or selection.get("profile")!=d.get("answers",{}).get("style_id") or ("canvas" in d and d["canvas"]!=project.get("canvas")):raise ValueError("Selected style or canvas changed; reconfirm Project Grill Me")
    if r["reference_sha256"]!=digest(references.input_path(p)) or r["preferences_sha256"]!=digest(p/"analysis/style-preferences.json"):raise ValueError("References/preferences changed; reconfirm Project Grill Me")
    return d

def resume(p):
    """Inspect actual fingerprints; never restart, install, or falsely declare completion."""
    from . import plan, research, render
    from .references import STAGE_TEXT
    state=read(p/"state.json")["stages"]
    def result(stage,reason):return {"passed":True,"next_stage":stage,"reason":reason,"message":STAGE_TEXT.get(stage,"Let's choose the editing style for this video." if stage=="project_grill" else "The saved work is ready."),"stages":references.simple_status(p)}
    if v5(p):
        try:require_ready(p)
        except (ValueError,OSError,KeyError) as e:return result("project_grill",str(e))
    # Stage passes are not evidence when original files have changed.
    for stage in plan.STAGES:
        if state[stage]["status"]!="passed":return result(stage,"Next unfinished stage")
        try:
            if stage=="transcript":
                tr=read(p/"analysis/transcript.json"); f=Path(tr["source"])
                if not f.is_file() or digest(f)!=tr["sha256"]:return result(stage,"Narration changed")
            if stage=="catalog":
                from .catalog import require_inventory
                cat=read(p/"analysis/catalog.json");require_inventory(p,cat)
                for a in cat["assets"]+cat.get("components",[]):
                    f=Path(a["path"])
                    if not f.is_file() or digest(f)!=a["sha256"]:return result(stage,"Indexed source changed")
            if stage=="matches" and read(p/"analysis/match-context.json")!=research.match_fingerprint(p):return result(stage,"Matching inputs changed")
            if stage=="direction" and state[stage]["evidence"].get("sha256")!=[digest(p/"plan/DIRECTION.md"),digest(p/"plan/ASSET_PLAN.md")]:return result(stage,"Direction changed")
            if stage=="timeline" and state[stage]["evidence"].get("timeline_sha256")!=digest(p/"plan/timeline.json"):return result(stage,"Timeline changed")
            if stage in ("preview","render","final_verify"):
                phase="preview" if stage=="preview" else "final"; r=read(p/"reports"/f"{phase}-render.json")
                render.verified_receipt(p,phase,Path(r["file"]))
                if stage=="final_verify" and v5(p):
                    from .reviewpolicy import check,media_hashes
                    ev=read(p/"reports/final-evidence.json")
                    if ev.get("video_sha256")!=r["final_sha256"] or not ev.get("technical_ok") or any(not (p/x["file"]).is_file() or digest(p/x["file"])!=x["sha256"] for x in ev["frames"]):return result(stage,"Final evidence changed")
                    check(p,"final",media_hashes(p,"final",ev))
            if stage=="review":
                from .review import review_gate
                if not review_gate(p,update_state=False,write_report=False)["passed"]:return result(stage,"Review evidence is no longer current")
        except (ValueError,OSError,KeyError,RuntimeError,TypeError) as e:return result(stage,"Checkpoint invalid: "+str(e))
    return result("complete","All recorded checkpoints current; no new rendering requested")
