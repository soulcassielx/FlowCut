"""Timeline contract, validation and staged project state. Time is integer frame indices."""
import json, math, shutil
from pathlib import Path
from .common import ROOT, settings, read, write, utc, digest, project, inspect_media
STAGES=("intake","transcript","catalog","matches","direction","timeline","preview","review","render","final_verify")
def new_project(name,aspect="16:9",workflow_version=4):
    p=project(name)
    if p.exists(): raise FileExistsError(f"Project already exists: {name}")
    for folder in ("input/footage","input/researched","input/voiceover","analysis","plan","composition","preview/frames","reports","output"):
        (p/folder).mkdir(parents=True,exist_ok=True)
    cfg=settings()["video"].copy()
    if aspect=="9:16": cfg["width"],cfg["height"]=cfg["height"],cfg["width"]
    if aspect=="1:1": cfg["height"]=cfg["width"]=1080
    data={"name":name,"created":utc(),"canvas":cfg,"engine":"hyperframes","selected_style":None}
    if workflow_version>=5:
        from .shared import active_id
        data.update(workflow_version=5,runtime_id=active_id())
    write(p/"project.json",data)
    write(p/"state.json",{"stages":{s:{"status":"pending"} for s in STAGES},"history":[]})
    shutil.copyfile(ROOT/"templates/DIRECTION.md",p/"plan/DIRECTION.md")
    shutil.copyfile(ROOT/"templates/ASSET_PLAN.md",p/"plan/ASSET_PLAN.md")
    shutil.copyfile(ROOT/"templates/project-brief.md",p/"input/BRIEF.md")
    return p
def mark(p,stage,status,evidence=None):
    if stage not in STAGES or status not in ("pending","passed","blocked","failed"):raise ValueError("Invalid stage/status")
    state=read(p/"state.json")
    # A recheck of identical hashed plans is not a new upstream change.
    previous=state["stages"][stage]
    comparable=lambda e:{k:v for k,v in (e or {}).items() if k!="time"}
    if read(p/"project.json").get("workflow_version",4)>=5 and stage in ("direction","timeline") and status==previous["status"]=="passed" and evidence and comparable(previous.get("evidence"))==comparable(evidence):return
    # New upstream input invalidates all downstream passes, never report stale reviews.
    index=STAGES.index(stage)
    for s in STAGES[index+1:]:
        state["stages"][s]={"status":"pending","reason":f"Invalidated by {stage}"}
    entry={"status":status,"time":utc(),"evidence":evidence or {}}
    state["stages"][stage]=entry; state["history"].append({"stage":stage,**entry})
    write(p/"state.json",state)
    if read(p/"project.json").get("workflow_version",4)>=5:
        from .references import STAGE_TEXT
        label={"pending":"Not yet complete","passed":"Ready","blocked":"Needs attention","failed":"Could not finish"}[status]
        with (p/"reports/USER_PROGRESS.md").open("a",encoding="utf-8") as f:f.write(f"- {STAGE_TEXT[stage]} **{label}.**\n")
def require_stage(p,stage):
    state=read(p/"state.json")
    if state["stages"][stage]["status"]!="passed": raise ValueError(f"Stage {stage} has not passed.")
def _num(x): return isinstance(x,(float,int)) and not isinstance(x,bool) and math.isfinite(x)
def _int(x): return isinstance(x,int) and not isinstance(x,bool)
def valid_source_review(asset):
    r=asset.get("source_review") or {}
    return bool(asset.get("source_reviewed") is True and r.get("asset_sha256")==asset.get("sha256") and r.get("source_url")==asset.get("source_url") and r.get("license_url")==asset.get("license_url") and r.get("basis") and asset.get("license") and asset.get("creator") and asset.get("provider_sha1"))
def validate_timeline(t,assets,transcript=None):
    errors=[]; warnings=[]
    def fail(s):errors.append(s)
    for k in ("fps","width","height","duration_frames"):
        if not _int(t.get(k)) or t[k]<=0:fail(f"{k} must be positive integer")
    if errors:return errors,warnings
    fps,width,height,total=[t[k] for k in ("fps","width","height","duration_frames")]
    if not 1<=fps<=120:fail("fps outside supported range")
    if any(x>8192 or x%2 for x in (width,height)):fail("canvas dimensions must be even and <=8192")
    if t.get("engine") not in ("hyperframes","remotion"):fail("Unknown primary timeline engine")
    if transcript:
        if abs(total/fps-transcript["duration"])>settings()["quality"]["duration_tolerance_sec"]:
            fail("Timeline duration differs from voiceover duration")
    shots=t.get("shots",[]); ids=set()
    if not isinstance(shots,list) or not shots:fail("No shots");return errors,warnings
    intervals=[]
    for i,shot in enumerate(shots):
        label=f"shot[{i}]"; ident=shot.get("id")
        if not isinstance(ident,str) or not ident or ident in ids:fail(f"{label} invalid/repeated id")
        ids.add(ident)
        start,end=shot.get("start_frame"),shot.get("end_frame")
        if not(_int(start) and _int(end) and 0<=start<end<=total):fail(f"{label} invalid frame interval");continue
        intervals.append((start,end,label))
        if not shot.get("intent") or not shot.get("narration"):fail(f"{label} missing intent/narration")
        if shot.get("kind") not in ("asset","graphic"):fail(f"{label} unknown kind")
        if shot.get("kind")=="asset":
            if shot.get("asset_id") not in assets:fail(f"{label} unknown asset")
            else:
                asset=assets[shot["asset_id"]]
                if asset.get("type")!="visual":fail(f"{label} nonvisual base asset")
                if asset.get("rights") not in ("approved","owned","licensed","public-domain") or (asset.get("provider")=="wikimedia-commons" and not valid_source_review(asset)):
                    fail(f"{label} requires media rights confirmation")
                source_start=shot.get("source_start_sec")
                if not _num(source_start) or source_start<0:fail(f"{label} invalid source_start_sec")
                elif asset["media"].get("duration",0)>0 and source_start+(end-start)/fps>asset["media"]["duration"]+0.05 and not shot.get("loop"):
                    fail(f"{label} exceeds source duration")
        elif not shot.get("recipe"):fail(f"{label} graphic requires upstream recipe reference or explicit original scene direction")
        if not isinstance(shot.get("transition"),str) or not shot["transition"]:fail(f"{label} must specify transition purpose")
        for j,e in enumerate(shot.get("elements",[])):
            el=f"{label}.element[{j}]"; a,b=e.get("start_frame"),e.get("end_frame")
            if not(_int(a) and _int(b) and start<=a<b<=end):fail(f"{el} outside scene")
            if not e.get("engine") or not e.get("animation") or not e.get("easing"):fail(f"{el} motion direction incomplete")
            if not _int(e.get("layer")):fail(f"{el} missing layer")
            bounds=e.get("bounds")
            if not isinstance(bounds,list) or len(bounds)!=4 or not all(_num(x) for x in bounds):fail(f"{el} bounds must be [x,y,w,h]")
            else:
                x,y,w,h=bounds
                if w<=0 or h<=0:fail(f"{el} invalid bounds")
                if (x<0 or y<0 or x+w>width or y+h>height) and not e.get("intentional_overflow"):
                    fail(f"{el} unintended out of bounds")
            if e.get("kind")=="text" and not e.get("intentional_overflow") and isinstance(bounds,list) and len(bounds)==4 and all(_num(x) for x in bounds):
                x,y,w,h=bounds
                if x<width*.05 or y<height*.05 or x+w>width*.95 or y+h>height*.95:
                    warnings.append(f"{el} outside 5% title-safe margin: must visually inspect")
        # Detect planned same-layer clashes; animated motion paths need frame inspection.
        elems=shot.get("elements",[])
        for j,e in enumerate(elems):
            for q in elems[j+1:]:
                try:
                    if e.get("layer")!=q.get("layer") or e.get("allow_overlap") or q.get("allow_overlap"):continue
                    a,b=e["bounds"],q["bounds"]
                    if max(e["start_frame"],q["start_frame"])>=min(e["end_frame"],q["end_frame"]):continue
                    if min(a[0]+a[2],b[0]+b[2])>max(a[0],b[0]) and min(a[1]+a[3],b[1]+b[3])>max(a[1],b[1]):
                        warnings.append(f"{label}: overlapping same-layer elements; check frame evidence")
                except (KeyError,TypeError,IndexError):pass
    cursor=0
    for a,b,label in sorted(intervals):
        if a!=cursor:fail(f"Visual {'gap' if a>cursor else 'overlap'} before {label}: expected frame {cursor}, got {a}")
        cursor=max(cursor,b)
    if cursor!=total:fail(f"Last shot ends at {cursor}, expected {total}")
    for i,a in enumerate(t.get("audio",[])):
        label=f"audio[{i}]"; start,end=a.get("start_frame"),a.get("end_frame")
        if not(_int(start) and _int(end) and 0<=start<end<=total):fail(f"{label} invalid timing")
        if not _num(a.get("gain_db")):fail(f"{label} gain required")
        if a.get("role")=="voiceover":continue
        if a.get("role") not in ("sfx","music","ambience"):fail(f"{label} unknown audio role")
        asset=assets.get(a.get("asset_id"))
        if not asset or asset.get("type")!="audio":fail(f"{label} missing audio asset")
        elif asset["rights"] not in ("approved","owned","licensed","public-domain") or (asset.get("provider")=="wikimedia-commons" and not valid_source_review(asset)):fail(f"{label} lacks approved rights")
        elif asset.get("provider") in ("wikimedia-commons","flowcut-resource") and (a.get("role")=="music" or a.get("role")!=asset.get("sound_role")):fail(f"{label} retrieved sound cannot be used as music or another role")
        elif _int(start) and _int(end):
            source_start=a.get("source_start_sec",0)
            if not _num(source_start) or source_start<0:fail(f"{label} invalid source start")
            elif source_start+(end-start)/fps>asset["media"].get("duration",0)+0.05 and not a.get("loop"):fail(f"{label} exceeds source duration")
    voice=[a for a in t.get("audio",[]) if a.get("role")=="voiceover"]
    if len(voice)!=1 or voice[0].get("start_frame")!=0 or voice[0].get("end_frame")!=total:fail("Timeline requires one full-duration voiceover track")
    return errors,warnings
def validate_project(p):
    from .references import require_ready
    require_ready(p)
    require_stage(p,"matches"); require_stage(p,"direction")
    from .research import match_fingerprint
    if not (p/"analysis/match-context.json").is_file() or read(p/"analysis/match-context.json")!=match_fingerprint(p):raise ValueError("Research, transcript, catalog or matches changed; re-match before planning")
    catalog=read(p/"analysis/catalog.json")
    assets={a["id"]:a for a in catalog["assets"]}
    transcript=read(p/"analysis/transcript.json")
    t=read(p/"plan/timeline.json")
    errors,warnings=validate_timeline(t,assets,transcript)
    if read(p/"project.json").get("workflow_version",4)>=5:
        if t.get("engine")!="hyperframes" or read(p/"project.json").get("engine")!="hyperframes":errors.append("v0.5 primary renderer must be HyperFrames; optional Remotion is a separately reviewed upstream workflow")
        from .motion import validate as validate_motion
        e,w=validate_motion(p,t);errors.extend(e);warnings.extend(w)
    # Project config is the single canvas authority.
    canvas=read(p/"project.json")["canvas"]
    for k in ("fps","width","height"):
        if t.get(k)!=canvas[k]: errors.append(f"Timeline {k} differs from project configuration")
    for ident in {s.get("asset_id") for s in t.get("shots",[]) if s.get("kind")=="asset"}|{a.get("asset_id") for a in t.get("audio",[]) if a.get("role")!="voiceover"}:
        asset=assets.get(ident)
        if asset:
            f=Path(asset["path"])
            if not f.is_file() or digest(f)!=asset["sha256"]:errors.append(f"Missing or changed selected asset {ident}")
    from .resources import chosen, verify_audio
    try:
        chosen(p,t)
        for ident in {a.get("asset_id") for a in t.get("audio",[]) if a.get("role")!="voiceover"}:
            if ident in assets:verify_audio(p,assets[ident])
    except (ValueError,KeyError,OSError) as exc:errors.append("Resource validity: "+str(exc))
    for fname in ("DIRECTION.md","ASSET_PLAN.md"):
        f=p/"plan"/fname
        if not f.exists() or "REPLACE_TEMPLATE" in f.read_text(encoding="utf-8"):errors.append(f"{fname} not finalized")
    result={"passed":not errors,"time":utc(),"timeline_sha256":digest(p/"plan/timeline.json"),"errors":errors,"warnings":warnings}
    write(p/"reports/timeline-validation.json",result)
    mark(p,"timeline","passed" if not errors else "failed",result)
    return result
def require_plan_review(p):
    from .references import require_ready
    require_ready(p)
    from .research import match_fingerprint
    if not (p/"analysis/match-context.json").is_file() or read(p/"analysis/match-context.json")!=match_fingerprint(p):raise ValueError("Inputs changed since matching; re-run matching and plan review")
    if read(p/"project.json").get("workflow_version",4)>=5:
        from .reviewpolicy import check,plan_hashes
        return check(p,"plan",plan_hashes(p))
    r=read(p/"reports/plan-review.json")
    expected={"match_context_sha256":digest(p/"analysis/match-context.json"),"timeline_sha256":digest(p/"plan/timeline.json"),"direction_sha256":digest(p/"plan/DIRECTION.md"),"asset_plan_sha256":digest(p/"plan/ASSET_PLAN.md")}
    if any(r.get(k)!=v for k,v in expected.items()) or r.get("verdict")!="pass":raise ValueError("Plan EGM review missing or stale")
    valid=[x for x in r.get("reviewers",[]) if x.get("agent_run_id") and x.get("fresh_context") is True and x.get("verdict")=="pass"]
    if len({x["agent_run_id"] for x in valid})<2 or not {"direction","timeline"}.issubset({x.get("focus") for x in valid}):raise ValueError("Two independent fresh EGM plan reviewers required")
    if any(f.get("severity") in ("critical","major") and f.get("status")!="resolved" for f in r.get("findings",[])):raise ValueError("Unresolved plan review findings")
    return True
def verify_staged_assets(p):
    if read(p/"project.json").get("workflow_version",4)>=5:
        from .motion import verify_staged
        verify_staged(p)
    timeline=read(p/"plan/timeline.json")
    ids={s["asset_id"] for s in timeline["shots"] if s["kind"]=="asset"}|{a["asset_id"] for a in timeline["audio"] if a["role"]!="voiceover"}
    catalog={a["id"]:a for a in read(p/"analysis/catalog.json")["assets"]}
    assets=read(p/"composition/asset-map.json")
    from .resources import chosen, check_record, verify_audio
    selected=chosen(p,timeline)
    if set(assets)!=ids|{"voiceover"}|set(selected):raise ValueError("Staged asset map differs from timeline")
    transcript=read(p/"analysis/transcript.json")
    for ident,entry in assets.items():
        if ident in selected:
            source=selected[ident];src,lic=check_record(p,source)
            notice=(p/"composition"/entry["license_path"]).resolve()
            if not notice.is_relative_to((p/"composition/assets").resolve()) or not notice.is_file() or digest(notice)!=source["license_sha256"]:raise ValueError("Staged resource license mismatch")
        else:
            source=transcript if ident=="voiceover" else catalog[ident]
            src=Path(source["source"] if ident=="voiceover" else source["path"])
            if ident!="voiceover":
                verify_audio(p,source)
                if source.get("provider")=="flowcut-resource":
                    from .resources import approved
                    r=approved(p)[source["resource_id"]];notice=(p/"composition"/entry["license_path"]).resolve()
                    if not notice.is_relative_to((p/"composition/assets").resolve()) or not notice.is_file() or digest(notice)!=r["license_sha256"]:raise ValueError("Staged audio license mismatch")
        f=(p/"composition"/entry["path"]).resolve()
        expected=source["sha256"]
        if not src.is_file() or digest(src)!=expected or entry["sha256"]!=expected or not f.is_relative_to((p/"composition/assets").resolve()) or not f.is_file() or digest(f)!=expected:
            raise ValueError("Staged/source asset mismatch: "+ident)
    return True
def stage_assets(p):
    """Copy exact used, approved files into composition/assets; no external URLs."""
    result=validate_project(p)
    if not result["passed"]: raise RuntimeError("Timeline invalid: "+str(result["errors"]))
    plan_review=require_plan_review(p)
    if read(p/"project.json").get("workflow_version",4)>=5:
        from .reviewpolicy import bind_plan
        bind_plan(p,plan_review)
    catalog={a["id"]:a for a in read(p/"analysis/catalog.json")["assets"]}
    timeline=read(p/"plan/timeline.json")
    ids={s["asset_id"] for s in timeline["shots"] if s["kind"]=="asset"}|{a["asset_id"] for a in timeline["audio"] if a["role"]!="voiceover"}
    dest=p/"composition/assets";dest.mkdir(parents=True,exist_ok=True)
    result={}
    for ident in sorted(ids):
        a=catalog[ident];src=Path(a["path"]);target=dest/(ident+src.suffix.lower())
        if not target.exists() or digest(target)!=a["sha256"]:shutil.copy2(src,target)
        result[ident]={"path":"assets/"+target.name,"sha256":a["sha256"],"source_url":a.get("source_url"),"rights":a["rights"],**{k:a[k] for k in ("title","license","license_url","creator","attribution","provider","source_review","rights_basis") if k in a}}
    from .resources import chosen, check_record,approved
    for ident,r in chosen(p,timeline).items():
        src,lic=check_record(p,r);target=dest/(ident+src.suffix.lower());shutil.copy2(src,target)
        notice=dest/(ident+"-LICENSE.txt");shutil.copy2(lic,notice)
        result[ident]={"path":"assets/"+target.name,"sha256":r["sha256"],"rights":"licensed","title":r["name"],"creator":r["creator"],"source_url":r["source_url"],"license":r["license"],"license_url":r["license_url"],"rights_basis":r["basis"],"license_path":"assets/"+notice.name,"license_sha256":r["license_sha256"],"role":r["role"]}
    # Carry original notices for selected resource-pack sounds, as well as icons/fonts.
    for ident in sorted(ids):
        a=catalog[ident]
        if a.get("provider")=="flowcut-resource":
            r=approved(p)[a["resource_id"]];_,lic=check_record(p,r)
            notice=dest/(ident+"-LICENSE.txt");shutil.copy2(lic,notice)
            result[ident].update(license_path="assets/"+notice.name,license_sha256=r["license_sha256"])
    transcript=read(p/"analysis/transcript.json")
    src=Path(transcript["source"])
    if not src.is_file() or digest(src)!=transcript["sha256"]:raise ValueError("Voiceover changed since transcription")
    target=dest/("voiceover"+src.suffix.lower());shutil.copy2(src,target)
    result["voiceover"]={"path":"assets/"+target.name,"sha256":digest(target)}
    write(p/"composition/asset-map.json",result)
    if read(p/"project.json").get("workflow_version",4)>=5:
        from .motion import stage
        stage(p)
    credits=["# Asset credits / license provenance","", "Only assets selected by the timeline are listed. Edits, cropping, timing and effects are described in DIRECTION.md and timeline.json.",""]
    for ident,a in result.items():
        if ident=="voiceover":continue
        if a.get("source_url"):
            credits.extend([f"- {a.get('title',ident)} — {a.get('creator','See source')} | {a.get('license',a['rights'])}",f"  Source: {a['source_url']}",f"  License: {a.get('license_url','See source/evidence')}",f"  Attribution: {a.get('attribution','')}",f"  Changes: edited for timing and composition; see project plan.",""])
    if any("polyhaven.com" in (a.get("source_url") or "") for a in result.values()):credits.extend(["Powered by Poly Haven (https://polyhaven.com).",""])
    (p/"output/CREDITS.md").write_text("\n".join(credits),encoding="utf-8")
    return result
