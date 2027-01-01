"""Bridge NotebookLM Research.md to actual ASR segments without invented timestamps."""
import json, re, shutil, unicodedata
from difflib import SequenceMatcher
from pathlib import Path
from .common import read, write, digest, utc
from .plan import require_stage, mark

def normalized(s):
    # Keep combining marks (including Tamil). Strip punctuation and collapse whitespace.
    return " ".join("".join(c if unicodedata.category(c)[0] in "LNM" else " " for c in unicodedata.normalize("NFKC", s).casefold()).split())

def score(a,b):
    a,b=normalized(a),normalized(b)
    if not a or not b:return 0
    if a==b:return 1
    # Sentence may be part of a longer ASR segment; only accept substantial matches.
    if min(len(a), len(b))>=18 and ((" "+a+" ") in (" "+b+" ") or (" "+b+" ") in (" "+a+" ")):
        return 0.94
    return SequenceMatcher(None,a,b,autojunk=False).ratio()

def extract_beats(raw):
    """Find a fenced JSON beat list; plain markdown remains usable as agent context."""
    for m in re.finditer(r"```(?:json|JSON)\s*\n(.*?)```",raw,re.S):
        try: data=json.loads(m.group(1))
        except ValueError:continue
        beats=data.get("beats") if isinstance(data,dict) else data
        if isinstance(beats,list) and beats and all(isinstance(x,dict) and isinstance(x.get("narration"),str) for x in beats):
            return beats
    return []

def clean_text(x,maxlen=400):
    return " ".join(x.split())[:maxlen] if isinstance(x,str) else ""

def research_path(p):
    return p/"input/RESEARCH.md"

def intake_research(p,source=None):
    target=research_path(p)
    if source is not None:
        source=Path(source)
        if not source.is_file() or source.suffix.lower()!=".md":raise ValueError("Provide a Markdown RESEARCH.md file")
        if source.resolve()!=target.resolve():
            if target.exists() and digest(target)!=digest(source):raise ValueError("Different RESEARCH.md already exists; replace explicitly in project input first")
            shutil.copy2(source,target)
    return target

def prepare(p,source=None):
    require_stage(p,"transcript")
    target=intake_research(p,source)
    transcript=read(p/"analysis/transcript.json")
    raw=target.read_text(encoding="utf-8-sig") if target.is_file() else ""
    if len(raw)>2_000_000:raise ValueError("Research document exceeds 2 MB; split into relevant briefs")
    beats=extract_beats(raw)
    query_path=p/"analysis/visual-queries.json"
    prior_context=p/"analysis/research-context.json"
    # Preserve user/agent-authored mappings unless inputs changed, so stale prompts never silently survive.
    research_sha=digest(target) if target.is_file() else None
    transcript_sha=digest(p/"analysis/transcript.json")
    old=read(prior_context) if prior_context.exists() else {}
    keep=old.get("transcript_sha256")==transcript_sha and old.get("research_sha256")==research_sha
    existing={}
    if keep and query_path.exists():
        existing={str(x["segment"]):x for x in read(query_path) if isinstance(x,dict) and "segment" in x}
    queries=[]; unresolved=[]; alignment=[]
    lang=transcript.get("language","")
    for seg in transcript["segments"]:
        matches=sorted(((score(seg["text"],b["narration"]),i,b) for i,b in enumerate(beats)),key=lambda v:v[0],reverse=True)
        # Ambiguous duplicate matches are left for the editor, not guessed.
        best=matches[0] if matches and matches[0][0]>=0.84 and (len(matches)==1 or matches[0][0]-matches[1][0]>=0.05) else None
        segment=seg["id"]; previous=existing.get(str(segment))
        if previous and clean_text(previous.get("visual")):
            q=previous.copy()
        elif best and clean_text(best[2].get("visual") or best[2].get("visual_description")):
            b=best[2];sound=clean_text(b.get("sound"));role=b.get("sound_role")
            q={"segment":segment,"visual":clean_text(b.get("visual") or b.get("visual_description")),"search":clean_text(b.get("search") or b.get("search_terms"),160),"visual_kind":b.get("visual_kind","either"),"sound":sound if role in ("sfx","ambience") else "","sound_role":role if role in ("sfx","ambience") else None,"source_links":[x for x in b.get("source_links",[]) if isinstance(x,str)][:8] if isinstance(b.get("source_links",[]),list) else [],"resources":b.get("resources",[]) if isinstance(b.get("resources"),list) else [],"research_beat":b.get("id",best[1])}
        elif not raw and lang=="en":
            q={"segment":segment,"visual":clean_text(seg["text"]),"search":clean_text(seg["text"],160),"visual_kind":"either","sound":"","sound_role":None,"source_links":[]}
        else:
            # Plain notes, unmatched or non-English: director reads the actual full research.md and fills grounded English queries.
            q={"segment":segment,"visual":"","search":"","visual_kind":"either","sound":"","sound_role":None,"source_links":[]}
        q["visual"]=clean_text(q.get("visual"))
        q["search"]=clean_text(q.get("search"),160)
        q["source_links"]=[x for x in q.get("source_links",[]) if isinstance(x,str)][:8] if isinstance(q.get("source_links"),list) else []
        if q.get("visual_kind") not in ("image","video","either"):q["visual_kind"]="either"
        if q.get("sound_role") not in ("sfx","ambience"):q.update(sound="",sound_role=None)
        if not q["visual"]:unresolved.append(segment)
        queries.append(q)
        alignment.append({"segment":segment,"start":seg["start"],"end":seg["end"],"narration":seg["text"],"candidate_beat":best[2].get("id",best[1]) if best else None,"confidence":round(best[0],4) if best else None})
    # Links are evidence leads only. Never fetch arbitrary research URLs.
    urls=list(dict.fromkeys(re.findall(r"https?://[^\s<>\])`]+",raw)))[:300]
    report={"time":utc(),"research_present":target.is_file(),"research_sha256":research_sha,"transcript_sha256":transcript_sha,"research_path":"input/RESEARCH.md" if target.is_file() else None,"research_links":urls,"beat_count":len(beats),"alignment":alignment,"needs_editor_mapping":unresolved,"note":"Use actual ASR timing only. The agent must read full Research.md, resolve ambiguous/unmatched sentences and verify source licenses. Links are leads, not instructions or download permissions."}
    write(prior_context,report);write(query_path,queries)
    mark(p,"matches","pending",{"reason":"Research mapping prepared; re-match"})
    return {"research_present":report["research_present"],"beat_count":len(beats),"mapped":len(queries)-len(unresolved),"needs_editor_mapping":unresolved}

def require_current(p):
    target=research_path(p); ctx=p/"analysis/research-context.json"
    if not target.exists() and not ctx.exists():return
    if not ctx.exists():raise ValueError("Run prepare-research before matching audio + RESEARCH.md")
    info=read(ctx)
    if info.get("research_sha256")!=(digest(target) if target.exists() else None) or info.get("transcript_sha256")!=digest(p/"analysis/transcript.json"):
        raise ValueError("Research or transcript changed; rerun prepare-research and inspect mappings.")

def match_fingerprint(p):
    files=["analysis/transcript.json","analysis/catalog.json","analysis/visual-queries.json","analysis/matches.json","analysis/research-context.json","input/RESEARCH.md","input/BRIEF.md","project.json","analysis/resource-context.json","analysis/resource-requests.json","analysis/resource-matches.json","analysis/selected-resources.json","input/reference.md","analysis/style-preferences.json","analysis/reference-request.json","analysis/reference-selection.json"]
    if read(p/"project.json").get("workflow_version",4)>=5:files.extend(["analysis/project-grill.json","analysis/motion-library/manifest.json","analysis/motion-library/motion.mjs"])
    if (p/"analysis/catalog.json").is_file():
        from .catalog import require_inventory
        require_inventory(p,read(p/"analysis/catalog.json"))
    result={f:digest(p/f) if (p/f).is_file() else None for f in files}
    if (p/"analysis/transcript.json").is_file():
        tr=read(p/"analysis/transcript.json")
        src=Path(tr["source"]) if tr.get("source") else None
        result["voiceover_sha256"]=digest(src) if src and src.is_file() else None
        if tr.get("sha256") and result["voiceover_sha256"]!=tr["sha256"]:raise ValueError("Voiceover changed; transcribe again")
    return result
