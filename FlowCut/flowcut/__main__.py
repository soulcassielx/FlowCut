import argparse, json, sys, shutil
from pathlib import Path
from .common import ROOT, project, read, write, digest, utc
from . import gpu,sources,plan,catalog,transcribe,review,render,research,acquire,resources,references,shared,projectflow,motion,reviewpolicy
def main():
    shared.env()
    parser=argparse.ArgumentParser(prog="flowcut",description="GPU-first video editing orchestration, asset matching and verification")
    subs=parser.add_subparsers(dest="cmd",required=True)
    init=subs.add_parser("initialize",aliases=["initialize-flowcut"]);init.add_argument("--register-skill",action="store_true")
    ce=subs.add_parser("check-engine");ce.add_argument("--deep",action="store_true")
    up=subs.add_parser("update-tools");up.add_argument("runtime_id",nargs="?");up.add_argument("--promote",action="store_true")
    st=subs.add_parser("add-style");st.add_argument("file",type=Path);st.add_argument("--confirmed",action="store_true")
    subs.add_parser("list-styles")
    subs.add_parser("motion-check")
    ms=subs.add_parser("motion-search");ms.add_argument("query",nargs="?",default="");ms.add_argument("--style")
    for action in ("project-grill","resume-project"):
        sp=subs.add_parser(action);sp.add_argument("name")
    ap=subs.add_parser("approve-project");ap.add_argument("name");ap.add_argument("answers",type=Path);ap.add_argument("--confirmed",action="store_true")
    rb=subs.add_parser("review-brief");rb.add_argument("name");rb.add_argument("phase",choices=sorted(reviewpolicy.DOMAIN))
    d=subs.add_parser("doctor");d.add_argument("--deep",action="store_true")
    u=subs.add_parser("upstreams");u.add_argument("--clone",action="store_true");u.add_argument("--id",action="append")
    subs.add_parser("sync-drive")
    rs=subs.add_parser("resource-sync");rs.add_argument("--starter",action="store_true");rs.add_argument("--id",action="append")
    rs=subs.add_parser("resource-search");rs.add_argument("query");rs.add_argument("--role",choices=sorted(resources.ROLES));rs.add_argument("--limit",type=int,default=10)
    subs.add_parser("resource-inventory")
    subs.add_parser("resource-check")
    subs.add_parser("resource-export")
    rs=subs.add_parser("resource-local-use");rs.add_argument("name");rs.add_argument("path",type=Path);rs.add_argument("--role",choices=sorted(resources.ROLES),required=True);rs.add_argument("--basis",required=True);rs.add_argument("--reviewed",action="store_true");rs.add_argument("--owned",action="store_true");rs.add_argument("--notice",type=Path)
    rs=subs.add_parser("resource-prepare");rs.add_argument("name")
    rs=subs.add_parser("resource-resolve");rs.add_argument("name");rs.add_argument("--fetch-missing",action="store_true")
    rs=subs.add_parser("resource-use");rs.add_argument("name");rs.add_argument("resource_id");rs.add_argument("--role",choices=sorted(resources.ROLES),required=True);rs.add_argument("--basis",required=True);rs.add_argument("--reviewed",action="store_true")
    rs=subs.add_parser("resource-import");rs.add_argument("name");rs.add_argument("path",type=Path);rs.add_argument("--source-id",required=True);rs.add_argument("--role",choices=sorted(resources.ROLES),required=True);rs.add_argument("--basis",required=True);rs.add_argument("--item-url",required=True);rs.add_argument("--license",required=True);rs.add_argument("--license-url",required=True);rs.add_argument("--notice",type=Path);rs.add_argument("--reviewed",action="store_true")

    rights=subs.add_parser("rights");rights.add_argument("name");rights.add_argument("asset_id");rights.add_argument("status",choices=["approved","owned","licensed","public-domain"]);rights.add_argument("--basis",required=True);rights.add_argument("--source-reviewed",action="store_true",help="Only after actual source page/license and asset content review")
    n=subs.add_parser("new",aliases=["new-project"]);n.add_argument("name");n.add_argument("--aspect",choices=["16:9","9:16","1:1"],default="16:9");n.add_argument("--audio",type=Path);n.add_argument("--research",type=Path);n.add_argument("--references",type=Path,help="Project reference.md; defaults to root reference.md")
    rp=subs.add_parser("reference-prepare");rp.add_argument("name");rp.add_argument("--refresh-preferences",action="store_true")
    rs=subs.add_parser("reference-select");rs.add_argument("name");rs.add_argument("--profile");rs.add_argument("--fallback-reason")
    for name in ("status","transcribe","prepare-research","index","match","retrieve","auto-source","validate","stage-assets","render","verify-hardware","evidence","review-gate","final-gate"):
        s=subs.add_parser(name);s.add_argument("name")
        if name=="status":s.add_argument("--simple",action="store_true")
        if name=="transcribe":s.add_argument("audio",type=Path);s.add_argument("--language")
        if name=="prepare-research":s.add_argument("--research",type=Path)
        if name in ("render","verify-hardware"):s.add_argument("--phase",choices=["preview","final"],default="preview")
        if name=="evidence":s.add_argument("video",type=Path);s.add_argument("--phase",choices=["preview","final"],default="preview")
        if name=="final-gate":s.add_argument("video",type=Path)
    a=parser.parse_args()
    def out(x):
        print(json.dumps(x,indent=2,ensure_ascii=False,default=str))
        return 1 if isinstance(x,dict) and x.get("passed") is False else 0
    try:
        if a.cmd in ("initialize","initialize-flowcut"):return out(shared.initialize(a.register_skill))
        if a.cmd=="check-engine":return out(shared.inspect(a.deep))
        if a.cmd=="update-tools":
            if not a.runtime_id:return out({"passed":True,"active":shared.active_id(),"message":"Choose a new versioned candidate ID after reviewing upstream release notes. No update performed."})
            return out(shared.promote(a.runtime_id) if a.promote else shared.prepare_update(a.runtime_id))
        if a.cmd=="add-style":return out(projectflow.save_style(a.file,a.confirmed))
        if a.cmd=="list-styles":return out(projectflow.list_styles())
        if a.cmd=="motion-check":return out(motion.verify_registry())
        if a.cmd=="motion-search":return out(motion.search(a.query,a.style))
        if a.cmd=="doctor":return out(gpu.doctor(a.deep))
        if a.cmd=="upstreams":
            rows=sources.upstream(a.id,a.clone)
            return out({"passed":all(r["state"] in ("checkout_verified","remote_verified") for r in rows.values()),"entries":rows})
        if a.cmd=="sync-drive":return out(sources.sync_drive())
        if a.cmd=="resource-sync":return out(resources.sync(a.id,a.starter))
        if a.cmd=="resource-search":
            if not 1<=a.limit<=50:raise ValueError("Search limit 1–50")
            return out(resources.search(a.query,a.role,a.limit))
        if a.cmd=="resource-check":return out(resources.verify_registry())
        if a.cmd=="resource-export":return out(resources.export_catalogue())
        if a.cmd=="resource-inventory":
            inv=resources.inventory()
            from collections import Counter
            return out({"count":len(inv),"by_kind":dict(Counter(x["kind"] for x in inv)),"sources":dict(Counter(x["source_id"] for x in inv)),"credit":resources.cfg()["poly_haven_credit"]})
        if a.cmd in ("new","new-project"):
            if a.audio and (not a.audio.is_file() or a.audio.suffix.lower() not in catalog.AUDIO):raise ValueError("Provide a supported local audio file")
            if a.research and (not a.research.is_file() or a.research.suffix.lower()!=".md"):raise ValueError("Provide a Markdown research file")
            references.links(a.references or ROOT/"reference.md")
            p=plan.new_project(a.name,a.aspect,workflow_version=5)
            if a.audio:shutil.copy2(a.audio,p/"input/voiceover"/("narration"+a.audio.suffix.lower()))
            if a.research:research.intake_research(p,a.research)
            references.copy_input(p,a.references)
            motion.snapshot(p)
            route=projectflow.begin(p)
            return out({"path":str(p),"audio_only_supported":True,"research_present":bool(a.research),"project_grill":route,"next":"Confirm this video’s style choices before editing."})
        p=project(a.name)
        if not(p/"project.json").is_file():raise ValueError("Project not initialized")
        if a.cmd=="project-grill":return out(projectflow.begin(p))
        if a.cmd=="approve-project":return out(projectflow.approve(p,a.answers,a.confirmed))
        if a.cmd=="resume-project":return out(projectflow.resume(p))
        if a.cmd=="review-brief":return out(reviewpolicy.brief(p,a.phase))
        if projectflow.v5(p) and a.cmd not in ("status","reference-prepare","reference-select"):
            shared.ensure_project_runtime(p)
            projectflow.require_ready(p)
        if a.cmd=="status":return out(references.simple_status(p) if a.simple else read(p/"state.json"))
        if a.cmd=="reference-prepare":return out(references.prepare(p,a.refresh_preferences))
        if a.cmd=="reference-select":return out(references.select(p,a.profile,a.fallback_reason))
        if a.cmd=="resource-prepare":return out(resources.prepare(p))
        if a.cmd=="resource-resolve":return out(resources.resolve(p,a.fetch_missing))
        if a.cmd=="resource-use":return out(resources.approve(p,a.resource_id,a.role,a.basis,a.reviewed))
        if a.cmd=="resource-local-use":return out(resources.local_use(p,a.path,a.role,a.basis,a.reviewed,a.notice,a.owned))
        if a.cmd=="resource-import":return out(resources.manual_import(p,a.source_id,a.path,a.role,a.basis,a.item_url,a.license,a.license_url,a.reviewed,a.notice))
        if a.cmd=="rights":
            f=p/"analysis/catalog.json";data=read(f)
            catalog.require_inventory(p,data)
            match=next((x for x in data["assets"] if x["id"]==a.asset_id),None)
            if not match:raise ValueError("Unknown asset ID")
            if len(a.basis.strip())<6:raise ValueError("Provide concrete user authorization or license basis")
            if match.get("provider")=="wikimedia-commons":
                if not a.source_reviewed or a.status!="licensed":raise ValueError("Retrieved candidate: after actual source, license and media review use licensed --source-reviewed --basis <evidence>.")
                path=Path(match["path"]);side=path.with_suffix(path.suffix+".json")
                if not path.is_relative_to((p/"input/researched/open-assets").resolve()) or digest(path)!=match["sha256"]:raise ValueError("Retrieved source location/hash mismatch")
                meta=read(side)
                if meta.get("sha256")!=match["sha256"] or meta.get("source_url")!=match["source_url"] or meta.get("license_url")!=match["license_url"]:raise ValueError("Provenance mismatch")
                attestation={"asset_sha256":match["sha256"],"source_url":match["source_url"],"license_url":match["license_url"],"basis":a.basis,"reviewed_at":utc()}
                match.update(source_reviewed=True,source_review=attestation)
                meta.update(source_reviewed=True,source_review=attestation,rights="licensed",rights_basis=a.basis)
                write(side,meta)
            else:
                if digest(Path(match["path"]))!=match["sha256"]:raise ValueError("Local asset changed; re-index")
                registry=p/"analysis/rights-approvals.json";approved=read(registry) if registry.exists() else {}
                approved[match["sha256"]]={"rights":a.status,"basis":a.basis,"recorded_at":utc()}
                write(registry,approved)
            match["rights"]=a.status;match["rights_basis"]=a.basis
            if "source_inventory" in data:data["source_inventory"]=catalog.source_inventory(p)
            write(f,data);plan.mark(p,"catalog","passed" if not data["errors"] else "failed",{"assets":len(data["assets"])})
            return out({"asset_id":a.asset_id,"rights":a.status,"basis":a.basis})
        if a.cmd=="transcribe":
            if not a.audio.is_file():raise FileNotFoundError(a.audio)
            if projectflow.v5(p) and (p/"analysis/transcript.json").is_file():
                old=read(p/"analysis/transcript.json")
                if old.get("source") and Path(old["source"]).is_file() and digest(Path(old["source"]))==old.get("sha256")==digest(a.audio) and old.get("asr_config")==transcribe.asr_config(a.language) and read(p/"state.json")["stages"]["transcript"]["status"]=="passed":return out({"passed":True,"reused":True,"segments":len(old["segments"]),"language":old["language"]})
            plan.mark(p,"intake","passed",{"audio_sha256":digest(a.audio)})
            result=transcribe.transcribe(p,a.audio,a.language);plan.mark(p,"transcript","passed",result);return out(result)
        if a.cmd=="prepare-research":return out(research.prepare(p,a.research))
        if a.cmd=="index":
            plan.require_stage(p,"transcript");result=catalog.index_assets(p)
            plan.mark(p,"catalog","failed" if result["errors"] else "passed",result)
            return out({"passed":not result["errors"],**result})
        if a.cmd=="match":
            plan.require_stage(p,"catalog")
            if projectflow.v5(p) and read(p/"state.json")["stages"]["matches"]["status"]=="passed" and (p/"analysis/match-context.json").is_file() and read(p/"analysis/match-context.json")==research.match_fingerprint(p):return out({"passed":True,"reused":True,"message":"Current matches already exist."})
            result=catalog.match(p);plan.mark(p,"matches","passed",result);return out(result)
        if a.cmd=="retrieve":return out(acquire.retrieve(p))
        if a.cmd=="auto-source":
            plan.require_stage(p,"transcript")
            research.require_current(p)
            resource_status=resources.ensure_ready(p)
            local=catalog.index_assets(p)
            plan.mark(p,"catalog","failed" if local["errors"] else "passed",local)
            if local["errors"]:return out({"passed":False,"local_index":local})
            matched=catalog.match(p);plan.mark(p,"matches","passed",matched)
            fetched=acquire.retrieve(p)
            if fetched["downloaded"] or fetched["reused"]:
                local=catalog.index_assets(p);plan.mark(p,"catalog","failed" if local["errors"] else "passed",local)
                if local["errors"]:return out({"passed":False,"local_index":local,"retrieval":fetched})
                matched=catalog.match(p);plan.mark(p,"matches","passed",matched)
            return out({"passed":True,"resources":resource_status,"local_index":local,"matches":matched,"retrieval":fetched,"next":"Review candidate source/license and actual content; approve selected assets then rematch. Fill remaining gaps with original directed graphics or no SFX."})
        if a.cmd=="validate":
            plan.require_stage(p,"matches")
            # Direction is an agent-authored artifact; validation checks completion marker and timeline.
            if not projectflow.v5(p):plan.mark(p,"direction","pending")
            files=[p/"plan/DIRECTION.md",p/"plan/ASSET_PLAN.md"]
            if all(f.is_file() and "REPLACE_TEMPLATE" not in f.read_text(encoding="utf-8") for f in files):
                plan.mark(p,"direction","passed",{"sha256":[digest(f) for f in files]})
            else:
                plan.mark(p,"direction","failed",{"reason":"Incomplete direction or asset plan"})
                raise ValueError("Finalize direction and asset plan first")
            return out(plan.validate_project(p))
        if a.cmd=="stage-assets":return out(plan.stage_assets(p))
        if a.cmd=="render":return out(render.launch(p,a.phase))
        if a.cmd=="verify-hardware":return out(render.verify_hardware(p,a.phase))
        if a.cmd=="evidence":return out(review.evidence(p,a.video,a.phase))
        if a.cmd=="review-gate":return out(review.review_gate(p))
        if a.cmd=="final-gate":return out(review.final_gate(p,a.video))
    except Exception as exc:
        print(f"BLOCKED: {exc}",file=sys.stderr);return 1
if __name__=="__main__":sys.exit(main())
