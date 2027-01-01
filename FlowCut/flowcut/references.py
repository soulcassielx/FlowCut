"""Project-scoped reference intake and profile routing; no remote media downloading."""
import re, shutil
from pathlib import Path
from urllib.parse import urlsplit
from .common import ROOT, read, write, digest, utc

ID = re.compile(r"[A-Za-z0-9][A-Za-z0-9_-]{0,79}")

def links(path):
    # Only explicit bullets in the active section count, never examples/comments or research links.
    path=Path(path)
    if not path.is_file() or path.suffix.lower() != ".md":
        raise ValueError("Provide an existing reference Markdown file")
    raw = path.read_text(encoding="utf-8-sig")
    raw = re.sub(r"<!--.*?-->", "", raw, flags=re.S)
    if len(raw) > 200_000:
        raise ValueError("reference.md is too long")
    active = False
    result = []
    for line in raw.splitlines():
        if re.match(r"^#{1,6}\s+", line):
            active = line.strip().casefold() == "## active references"
        if not active:
            continue
        m = re.match(r"^\s*[-*]\s+(?:\[[^\]]+\]\()?((?:https://)[^\s<>\])]+)(?:\))?\s*$", line)
        if not m:
            if re.match(r"^\s*[-*]\s+", line):
                raise ValueError("Use a separate HTTPS video link per bullet in Active references")
            continue
        u = m.group(1)
        parsed = urlsplit(u)
        if not parsed.hostname or parsed.username or parsed.password:
            raise ValueError("Invalid reference URL; do not include credentials")
        if u not in result:
            result.append(u)
    if len(result) > 20:
        raise ValueError("Use at most 20 references per project")
    return result

def input_path(p):
    return p / "input/reference.md"

def copy_input(p, source=None):
    target = input_path(p)
    source = Path(source) if source else ROOT / "reference.md"
    if not source.is_file() or source.suffix.lower() != ".md":
        raise ValueError("Provide a reference Markdown file")
    links(source)
    if source.resolve() != target.resolve():
        if target.exists() and digest(target) != digest(source):
            raise ValueError("Project reference.md already exists; edit that file explicitly")
        if not target.exists():
            shutil.copy2(source, target)
    return target

def _preferences(p):
    # Snapshot persistent choices at intake. Existing projects remain reproducible.
    f = p / "analysis/style-preferences.json"
    if not f.exists():
        write(f, read(ROOT / "config/preferences.json"))
    return read(f)

def prepare(p, refresh_preferences=False):
    target = input_path(p)
    if not target.exists():
        copy_input(p)
    if refresh_preferences:
        write(p / "analysis/style-preferences.json", read(ROOT / "config/preferences.json"))
    prefs = _preferences(p)
    refs = links(target)
    request = {"reference_sha256": digest(target), "preferences_sha256": digest(p/"analysis/style-preferences.json"),
               "links": refs, "route": "reference" if refs else ("grill-me" if prefs.get("status")=="approved" else "onboarding")}
    path = p / "analysis/reference-request.json"
    if not path.exists() or read(path) != request:
        write(path, request)
        decision = p / "analysis/reference-selection.json"
        if decision.exists():
            decision.unlink()
        from .plan import mark
        mark(p, "matches", "pending", {"reason":"Editing references changed; update style and match again"})
    is_new=read(p/"project.json").get("workflow_version",4)>=5
    if not refs and prefs.get("status")=="approved" and not is_new:
        # Reuse existing choices automatically; don't interview again.
        select(p)
    if is_new:return {**request,"project_grill_required":True,"message":"Let us choose a style for this video and confirm your choices."}
    return {**request, "message": {"reference":"I will study the reference videos and choose an editing look.",
                                  "grill-me":"I will use your saved editing preferences.",
                                  "onboarding":"I need your one-time editing preferences before continuing."}[request["route"]]}

def select(p, profile=None, fallback_reason=None):
    if read(p/"project.json").get("workflow_version",4)>=5:raise ValueError("Use project-grill and approve-project for new v0.5 jobs")
    request = read(p/"analysis/reference-request.json")
    if request["reference_sha256"] != digest(input_path(p)) or request["preferences_sha256"] != digest(p/"analysis/style-preferences.json"):
        raise ValueError("The references or preferences changed; run reference-prepare")
    prefs = _preferences(p)
    if profile:
        if not ID.fullmatch(profile):
            raise ValueError("Invalid profile name")
        source = ROOT/"style-profiles"/(profile+".json")
        obj = read(source)
        if obj.get("id") != profile or obj.get("status") not in ("observed","approved"):
            raise ValueError("Use a real observed/approved profile, not a draft")
        if not isinstance(obj.get("description"),str) or not obj["description"].strip() or not obj.get("techniques"):
            raise ValueError("Profile must describe transferable techniques")
        refs = obj.get("references",[])
        observed = {x.get("url") for x in refs if x.get("access") in ("full","partial") and x.get("observations") and x.get("limitations") is not None}
        if request["links"] and not observed.intersection(request["links"]):
            raise ValueError("Profile must contain actual observations of at least one requested reference")
        if not request["links"] and (prefs.get("status")!="approved" or profile not in prefs.get("preferred_styles",[])):
            raise ValueError("No reference links: select only an approved Grill Me preference")
        result = {"mode":"reference-profile","profile":profile,"profile_snapshot":obj,"request":request}
    else:
        if prefs.get("status")!="approved":
            raise ValueError("Run Grill Me once and save confirmed preferences; then refresh preferences")
        if request["links"] and not (isinstance(fallback_reason,str) and fallback_reason.strip()):
            raise ValueError("References were provided; inspect them or explain why they could not be accessed")
        result = {"mode":"saved-grill-me","profile":None,"fallback_reason":fallback_reason,"request":request}
    metadata=p/"project.json"
    project_data=read(metadata)
    if project_data.get("selected_style") != (result["profile"] or "saved-grill-me"):
        project_data["selected_style"]=result["profile"] or "saved-grill-me"
        write(metadata,project_data)
    out=p/"analysis/reference-selection.json"
    if not out.exists() or read(out)!=result:
        write(out,result)
        from .plan import mark
        mark(p,"matches","pending",{"reason":"Style selected; match and plan on current inputs"})
    return {"mode":result["mode"],"profile":result["profile"],"message":"The editing look is selected. Next I will plan the visuals around your voice."}

def require_ready(p):
    if read(p/"project.json").get("workflow_version",4)>=5:
        from .projectflow import require_ready as project_ready
        return project_ready(p)
    # Legacy projects without a reference request retain backward compatibility.
    req=p/"analysis/reference-request.json"
    if not req.exists():
        return
    request=read(req)
    selection=p/"analysis/reference-selection.json"
    if not selection.exists() or read(selection).get("request")!=request:
        raise ValueError("Choose the editing look with reference-select before validating the plan")
    if request["reference_sha256"]!=digest(input_path(p)) or request["preferences_sha256"]!=digest(p/"analysis/style-preferences.json"):
        raise ValueError("Editing references changed; run reference-prepare and select again")

STAGE_TEXT = {
    "intake":"I am checking your audio and research.",
    "transcript":"I am listening to your narration and finding where each sentence begins.",
    "catalog":"I am finding suitable pictures, clips, textures and sounds.",
    "matches":"I am choosing visuals that explain each part of your story.",
    "direction":"I am deciding how each scene should look and move.",
    "timeline":"I am checking that everything appears at the right moment.",
    "preview":"I am creating a first version of your video.",
    "review":"I am watching the first version and fixing anything that looks or sounds wrong.",
    "render":"I am creating the high-quality video.",
    "final_verify":"I am checking the finished video before sharing it."
}
def simple_status(p):
    state=read(p/"state.json")["stages"]
    return [{"step":s, "description":STAGE_TEXT[s], "status":state[s]["status"]} for s in STAGE_TEXT]
