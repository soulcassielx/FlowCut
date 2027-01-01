"""Local recipe discovery, immutable project snapshots and continuity checks."""
import math, shutil
from pathlib import Path
from .common import ROOT,read,write,digest
from . import shared
BASE=ROOT/"animation-library"
def registry():return read(BASE/"manifest.json")
def verify_registry():
    m=registry();errors=[]; ids=set()
    f=BASE/m['local_component']
    if not f.is_file() or digest(f)!=m['component_sha256']:errors.append('Motion helper hash mismatch')
    for r in m['recipes']:
        if r['id'] in ids or not r['source_url'].startswith('https://') or r['cost'] not in ('low','high') or not r['styles'] or (r['status']=='local-helper' and not r['roles']):errors.append('Invalid recipe: '+r['id'])
        ids.add(r['id'])
    if any(r['fallback'] not in ids for r in m['recipes']):errors.append('Unknown fallback')
    return {'passed':not errors,'recipes':len(ids),'local_helpers':sum(r['status']=='local-helper' for r in m['recipes']),'optional_upstream':sum(r['status']=='optional-upstream' for r in m['recipes']),'errors':errors}
def snapshot(p):
    m=registry();d=p/'analysis/motion-library';d.mkdir(parents=True,exist_ok=True)
    if not verify_registry()['passed']:raise ValueError('Motion registry failed integrity')
    target=d/'manifest.json';code=d/'motion.mjs'
    if target.exists():
        existing=read(target)
        if not code.is_file() or digest(code)!=existing['component_sha256']:raise ValueError('Existing motion snapshot has changed')
        return existing
    src=BASE/m['local_component']
    if shared.configured():
        cached=shared.home()/'cache/recipes'/m['component_sha256']/'motion.mjs';cached.parent.mkdir(parents=True,exist_ok=True)
        if cached.exists() and digest(cached)!=m['component_sha256']:raise ValueError('Shared recipe cache corrupted')
        if not cached.exists():shutil.copy2(src,cached)
        src=cached
    shutil.copy2(src,code);write(target,m);return m

def search(query='',style=None):
    if style:
        from .projectflow import list_styles
        style=next((p["family"] for p in list_styles() if p["id"]==style),style)
    terms=set(query.lower().split());rows=registry()['recipes'];result=[]
    for r in rows:
        if style and style not in r['styles']:continue
        text=(' '.join([r['id'],r['name'],r['intent'],*r['styles']])).lower();score=sum(x in text for x in terms)
        if not terms or score:result.append((score,r))
    return [r for _,r in sorted(result,key=lambda x:(-x[0],x[1]['id']))]
def number(v):return type(v) in (int,float) and math.isfinite(v)
def anchor(s):
    return isinstance(s,dict) and isinstance(s.get('anchor'),str) and bool(s['anchor'].strip()) and all(number(s.get(k)) for k in ('x','y','scale')) and 0<=s['x']<=1 and 0<=s['y']<=1 and .1<=s['scale']<=10 and s.get('direction') in ('left','right','up','down','in','out','still')
def validate(p,t):
    from .projectflow import require_ready
    decision=require_ready(p);path=p/'analysis/motion-library/manifest.json';code=p/'analysis/motion-library/motion.mjs'
    if not path.is_file() or not code.is_file():return ['Missing motion library snapshot'],[]
    m=read(path); errors=[]; warnings=[]
    if digest(code)!=m['component_sha256']:return ['Motion helper snapshot hash mismatch'],[]
    recipes={r['id']:r for r in m['recipes']}; family=decision['profile_snapshot'].get('family','custom')
    shots=sorted(t.get('shots',[]),key=lambda s:s.get('start_frame',0)); previous=None
    for shot in shots:
        label='shot '+str(shot.get('id')); spec=shot.get('motion')
        if not isinstance(spec,dict):errors.append(label+': missing motion recipe and continuity states');previous=None;continue
        recipe=recipes.get(spec.get('recipe_id'))
        if not recipe:errors.append(label+': unknown motion recipe')
        else:
            if recipe['cost']=='high' and decision['answers'].get('allow_high_cost') is not True:errors.append(label+': high-cost scene not approved')
            if recipe['status']=='optional-upstream' and not (spec.get('plate_asset_id') and shot.get('kind')=='asset' and shot.get('asset_id')==spec['plate_asset_id'] and spec.get('plate_proof')):errors.append(label+': optional recipe requires an actual approved staged plate and proof')
            if family not in ('custom','saved-defaults') and family not in recipe['styles']:warnings.append(label+': recipe outside selected style; explain why it fits')
        ins,outs=spec.get('entry'),spec.get('exit');bridge=spec.get('bridge_to_next')
        if not anchor(ins) or not anchor(outs):errors.append(label+': invalid normalized entry/exit anchor (x,y,scale,direction)')
        if not isinstance(bridge,dict) or bridge.get('type') not in ('cut','match','reveal','dissolve','end') or not str(bridge.get('reason','')).strip():errors.append(label+': missing motivated bridge')
        if previous:
            prev_label,prev_exit,prev_bridge=previous
            kind=prev_bridge.get('type') if isinstance(prev_bridge,dict) else None
            if kind=='end':errors.append(prev_label+': end bridge before last shot')
            if kind=='match' and anchor(prev_exit) and anchor(ins):
                if prev_exit['anchor']!=ins['anchor'] or abs(prev_exit['x']-ins['x'])>.06 or abs(prev_exit['y']-ins['y'])>.06 or abs(math.log(prev_exit['scale']/ins['scale']))>.2 or (prev_exit['direction']!=ins['direction'] and 'still' not in (prev_exit['direction'],ins['direction'])):errors.append(prev_label+' → '+label+': shared anchor/motion discontinuity')
        previous=(label,outs,bridge)
    if previous and (not isinstance(previous[2],dict) or previous[2].get('type')!='end'):errors.append(previous[0]+': final shot must end the continuity sequence')
    return errors,warnings

def stage(p):
    d=p/'analysis/motion-library';m=read(d/'manifest.json');src=d/'motion.mjs'
    if digest(src)!=m['component_sha256']:raise ValueError('Motion snapshot changed')
    output=p/'composition/flowcut-motion';output.mkdir(parents=True,exist_ok=True)
    shutil.copy2(src,output/'motion.mjs');shutil.copy2(d/'manifest.json',output/'manifest.json')
    if shared.configured() and (shared.runtime()/"install-receipt.json").is_file():
        gsap=shared.runtime()/"node_modules/gsap/dist/gsap.min.js"
        if not gsap.is_file():raise ValueError("Installed shared GSAP missing; check engine rather than fetch at render time")
        vendor=p/"composition/vendor";vendor.mkdir(exist_ok=True);shutil.copy2(gsap,vendor/"gsap.min.js")
        package=read(shared.runtime()/"node_modules/gsap/package.json")
        lock=read(shared.runtime()/"package-lock.json")
        if package["version"]!=lock["packages"]["node_modules/gsap"]["version"]:raise ValueError("GSAP version differs from runtime lock")
        write(output/"vendor-proof.json",{"path":"vendor/gsap.min.js","sha256":digest(gsap),"version":package["version"],"license_url":"https://gsap.com/standard-license/"})
    return {'component':'flowcut-motion/motion.mjs','sha256':m['component_sha256']}
def verify_staged(p):
    d=p/'analysis/motion-library';out=p/'composition/flowcut-motion';m=read(d/'manifest.json')
    if digest(d/'motion.mjs')!=m['component_sha256'] or digest(out/'motion.mjs')!=m['component_sha256'] or digest(d/'manifest.json')!=digest(out/'manifest.json'):raise ValueError('Staged motion snapshots changed')
    proof=out/'vendor-proof.json'
    if proof.is_file():
        vendor=read(proof)
        if vendor.get('path')!='vendor/gsap.min.js' or digest(p/'composition/vendor/gsap.min.js')!=vendor['sha256']:raise ValueError('Staged GSAP changed')
