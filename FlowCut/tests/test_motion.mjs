import assert from 'node:assert/strict';
import {sampleRecipe,supportedRecipes,appendGsapRecipe} from '../animation-library/components/motion.mjs';
import {readFileSync} from 'node:fs';
const manifest=JSON.parse(readFileSync(new URL('../animation-library/manifest.json',import.meta.url),'utf8'));
assert.deepEqual(supportedRecipes.slice().sort(),manifest.recipes.filter(r=>r.status==='local-helper').map(r=>r.id).sort());
for(const r of manifest.recipes.filter(r=>r.status==='local-helper')){
 let expected=Array.from({length:90},(_,i)=>sampleRecipe(r.id,i,0,90,{}));
 for(const i of [89,17,0,40,4,88,3,17])assert.deepEqual(sampleRecipe(r.id,i,0,90,{}),expected[i]);
 for(const frame of expected)for(const role of r.roles){assert.ok(frame[role]);for(const k of ['x','y','scale','opacity'])assert.ok(Number.isFinite(frame[role][k]));assert.ok(frame[role].opacity>=0&&frame[role].opacity<=1);}
 let calls=[];const timeline={set:(...a)=>calls.push(['set',...a]),fromTo:(...a)=>calls.push(['fromTo',...a])};const roles=Object.fromEntries(r.roles.map(k=>[k,{setAttribute(){}}]));appendGsapRecipe(timeline,r.id,90,180,30,roles);assert.ok(calls.length>0&&calls.length<60);
 for(const c of calls)assert.ok(c.at(-1)>=3&&c.at(-1)<6);
}
assert.throws(()=>sampleRecipe('bad',0,0,1));assert.throws(()=>sampleRecipe('doc.parallax',0,1,1));assert.throws(()=>sampleRecipe('doc.parallax',0,0,10,{dx:Infinity}));
console.log('PASS: 17 local recipes, 1,530 sequential samples, 136 out-of-order seeks, all role values and compact GSAP timeline adapters. No actual renderer/GPU invoked.');
const {applyState}=await import('../animation-library/components/motion.mjs');
let props={};const fake={style:{},setAttribute:(k,v)=>props[k]=v};applyState(fake,{x:22,y:-4,scale:1.1,opacity:.5,draw:.4,reveal:.2});assert.equal(props.pathLength,'1');assert.equal(fake.style.strokeDashoffset,'0.6');assert.ok(fake.style.clipPath.includes('80%'));assert.equal(fake.style.opacity,'0.5');console.log('PASS: direct role-state application to a DOM-like test object.');
