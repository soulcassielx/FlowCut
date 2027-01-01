"""Versioned user-level runtime and cache. No implicit installation or upgrade."""
import os, re, shutil, sys, subprocess, hashlib, tempfile
from pathlib import Path
from .common import ROOT, read, write, digest, utc

DEFAULT = "v05"
ID = re.compile(r"[A-Za-z0-9][A-Za-z0-9_-]{0,63}")
def home():
    return Path(os.environ.get("FLOWCUT_HOME", str(Path.home()/".flowcut"))).expanduser().resolve()
def valid_id(value):
    if not isinstance(value,str) or not ID.fullmatch(value): raise ValueError("Invalid runtime ID")
    return value
def saved_active_id():
    f=home()/"active.json"
    return valid_id(read(f)["runtime_id"]) if f.is_file() else DEFAULT
def active_id():
    if os.environ.get("FLOWCUT_RUNTIME_ID"): return valid_id(os.environ["FLOWCUT_RUNTIME_ID"])
    return saved_active_id()
def runtime(ident=None): return home()/"runtimes"/valid_id(ident or active_id())
def configured(): return os.environ.get("FLOWCUT_LEGACY_LOCAL")!="1" and (home()/"layout.json").is_file()
def python_path(ident=None): return runtime(ident)/"venv"/("Scripts/python.exe" if os.name=="nt" else "bin/python")
def cache_path(name, fallback):
    return home()/"cache"/name if configured() else Path(fallback)
def upstream_path():
    return runtime()/"upstream" if configured() else ROOT/"upstream"
def upstream_lock():
    return runtime()/"upstreams-lock.json" if configured() else ROOT/"registry/lock.json"
def profiles_dir(): return home()/"styles" if configured() else ROOT/"style-profiles"
def env():
    if configured():
        for key, name in (("HF_HOME","models"),("PLAYWRIGHT_BROWSERS_PATH","browsers"),("HYPERFRAMES_CONFIG_DIR","hyperframes-"+active_id())):
            os.environ.setdefault(key,str(home()/"cache"/name))
def ensure_project_runtime(p):
    data=read(p/"project.json")
    if data.get("workflow_version",4)>=5 and configured() and (runtime()/ "install-receipt.json").is_file():
        expected=python_path()
        if not expected.is_file() or os.path.normcase(os.path.abspath(sys.executable))!=os.path.normcase(os.path.abspath(expected)):raise ValueError("Use the installed project runtime Python: "+str(expected))
    if data.get("workflow_version",4)>=5 and data.get("runtime_id")!=active_id():
        raise ValueError("Project runtime differs; set FLOWCUT_RUNTIME_ID="+str(data.get("runtime_id"))+" and use its Python. Never silently switch versions.")
def add_global_skill():
    target=Path.home()/".gemini/config/skills/flowcut-master/SKILL.md"
    source=ROOT/".agents/skills/master-editor/SKILL.md"
    content=source.read_text(encoding="utf-8").replace("name: master-editor","name: flowcut-master",1)
    if target.exists() and target.read_text(encoding="utf-8")!=content:
        raise ValueError(f"Existing global skill differs; inspect and update it explicitly: {target}")
    if not target.exists():
        target.parent.mkdir(parents=True,exist_ok=True);target.write_text(content,encoding="utf-8")
    return str(target)
def initialize(register_skill=False):
    """Create shared directories, seed verified assets once; installer remains explicit."""
    from . import resources
    h=home(); first=not configured(); h.mkdir(parents=True,exist_ok=True)
    for folder in ("runtimes","styles","cache/resources","cache/embeddings","cache/models","cache/browsers","cache/recipes"):
        (h/folder).mkdir(parents=True,exist_ok=True)
    runtime().mkdir(parents=True,exist_ok=True)
    shared=h/"cache/resources"; original=ROOT/"asset-library/resource-cache"; seeded=0
    # Preserve existing local or shared data; only copy verified, immutable missing entries.
    for f in sorted(original.iterdir()) if original.is_dir() else []:
        if not f.is_dir() or f.name.startswith("."):continue
        dest=shared/f.name
        if dest.exists():
            if first:resources.verified_manifest(dest)
            continue
        resources.verified_manifest(f)
        with tempfile.TemporaryDirectory(dir=shared,prefix=".seed-") as d:
            candidate=Path(d)/f.name;shutil.copytree(f,candidate);resources.verified_manifest(candidate);candidate.rename(dest)
        seeded+=1
    if first:write(h/"layout.json",{"schema":1,"created":utc()})
    # Reuse, never automatically overwrite user profiles.
    for file in (ROOT/"style-profiles").glob("*.json"):
        if file.is_file() and not (profiles_dir()/file.name).exists():shutil.copy2(file,profiles_dir()/file.name)
    if not (h/"active.json").exists():write(h/"active.json",{"runtime_id":active_id()})
    env()
    return {"passed":True,"layout_ready":True,"first_setup":first,"home":str(h),"runtime_id":active_id(),"seeded_packs":seeded,"python":str(python_path()),"runtime_installed":(runtime()/"install-receipt.json").is_file(),"global_skill":add_global_skill() if register_skill else None,"message":"Shared folders are ready. Only install missing tools using the documented setup; run check-engine first."}
def inspect(deep=False):
    """Read-only diagnostic. Never invokes pip/npm/git clone or model download."""
    from . import gpu, resources, motion
    r=runtime(); checks={}
    checks['shared_layout']={"pass":configured(),"detail":str(home())}
    py=python_path(); receipt=r/"install-receipt.json"
    checks['runtime_python']={"pass":py.is_file(),"detail":str(py)}
    for name in ("python-freeze.txt","package-lock.json","install-receipt.json"):
        checks[name]={"pass":(r/name).is_file(),"detail":str(r/name)}
    try:
        from .render import hyperframes_command
        cmd=hyperframes_command();checks['hyperframes']={"pass":True,"detail":cmd}
    except Exception as e:checks['hyperframes']={"pass":False,"detail":str(e)}
    for name in ("hyperframes","gsap","playwright"):
        file=r/"node_modules"/name/"package.json"
        try:
            lock=read(r/"package-lock.json");version=read(file)["version"];expected=lock["packages"]["node_modules/"+name]["version"]
            checks[name+"_version"]={"pass":version==expected,"detail":version,"locked":expected}
        except (ValueError,KeyError,OSError):checks[name+"_version"]={"pass":False,"detail":"Missing or invalid installed package/lock"}
    checks['resource_integrity']=resources.verify_registry()
    checks['motion_registry']=motion.verify_registry()
    if py.is_file() and Path(sys.executable).absolute()!=py.absolute():
        checks['gpu']={"passed":False,"detail":"Run check-engine using the shared runtime Python for GPU package checks."}
    else:checks['gpu']=gpu.doctor(deep=deep,record=False,offline=True)
    return {"passed":all(v.get("pass",v.get("passed",False)) for v in checks.values()),"runtime_id":active_id(),"checks":checks,"install_performed":False,"message":"I checked the existing tools without reinstalling anything."}
def prepare_update(ident):
    ident=valid_id(ident)
    if ident==saved_active_id() or runtime(ident).exists():raise ValueError("Choose a new runtime ID; active/old runtime stays unchanged")
    if not configured():raise ValueError("Initialize the shared layout first")
    target=runtime(ident);target.mkdir(parents=True)
    write(target/"update-plan.json",{"created":utc(),"parent":saved_active_id(),"runtime_id":ident,"status":"candidate","requirements_sha256":digest(ROOT/"requirements-gpu.txt"),"package_sha256":digest(ROOT/"package.json")})
    return {"passed":True,"runtime_id":ident,"active_unchanged":saved_active_id(),"path":str(target),"message":"Candidate prepared. Install/test it explicitly; do not replace the existing runtime."}
def promote(ident):
    ident=valid_id(ident);r=runtime(ident)
    # Only an explicit promotion, using artifacts from the candidate's real setup and full checks.
    f=r/"qualification.json"
    if not f.is_file():raise ValueError("Candidate qualification missing; run target GPU, regression and representative real render checks")
    q=read(f)
    if q.get("runtime_id")!=ident or q.get("gpu_passed") is not True or q.get("offline_tests_passed") is not True or q.get("representative_render_passed") is not True:raise ValueError("Candidate not qualified")
    for name in ("python-freeze.txt","package-lock.json","install-receipt.json"):
        if not (r/name).is_file() or q.get("hashes",{}).get(name)!=digest(r/name):raise ValueError("Candidate qualification missing/stale: "+name)
    proofs=q.get("proofs",{})
    for key in ("gpu","tests","render"):
        proof=proofs.get(key,{})
        f=Path(str(proof.get("path",""))).expanduser()
        if not f.is_absolute() or not f.is_file() or proof.get("sha256")!=digest(f):raise ValueError("Missing or changed candidate evidence: "+key)
    gpu_result=read(Path(proofs["gpu"]["path"]))
    render_result=read(Path(proofs["render"]["path"]))
    if gpu_result.get("passed") is not True or gpu_result.get("deep") is not True:raise ValueError("Candidate deep GPU test did not pass")
    if render_result.get("hardware_evidence_verified") is not True or render_result.get("gpu_requested") is not True or render_result.get("software_fallback_log_lines"):raise ValueError("Candidate real render hardware proof required")
    output=Path(str(render_result.get("file","")))
    if not output.is_file() or digest(output)!=render_result.get("final_sha256"):raise ValueError("Candidate render output missing or changed")
    write(home()/"active.json",{"runtime_id":ident,"promoted":utc(),"previous":saved_active_id()})
    return {"passed":True,"runtime_id":ident,"message":"Candidate promoted; previous runtimes remain available."}
