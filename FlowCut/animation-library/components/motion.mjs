/* Original FlowCut frame-state helpers. No external fetches, timers or second playhead.
   Use with an upstream HyperFrames-owned paused GSAP timeline. All inputs are authored/approved. */
const clamp = x => Math.max(0,Math.min(1,x));
const lerp = (a,b,p) => a+(b-a)*p;
const smooth = p => {p=clamp(p);return p*p*(3-2*p);};
const out = p => 1-Math.pow(1-clamp(p),3);
const delay = (p,d=.15) => clamp((p-d)/(1-d));
const state=(x=0,y=0,scale=1,opacity=1,extra={})=>({x,y,scale,opacity,...extra});
const reveal=(p,n=1)=>clamp(p*n);
const recipes={
 'doc.parallax':(p,o)=>{let q=smooth(p);return {background:state(lerp(0,-12,q),0,lerp(1.05,1.12,q)),foreground:state(lerp(12,-18,q),lerp(5,-9,q),lerp(1,1.08,q)),caption:state(0,lerp(12,0,out(delay(p,.12))),1,out(delay(p,.12)))};},
 'doc.archive_reveal':(p,o)=>({paper:state(0,lerp(35,0,out(p)),lerp(.96,1,out(p)),out(p)),highlight:state(0,0,1,smooth(delay(p,.25)),{draw:out(delay(p,.25))})}),
 'doc.timeline':(p,o)=>({line:state(0,0,1,1,{draw:smooth(p)}),marker:state(0,0,lerp(.8,1,out(delay(p,.3))),out(delay(p,.3))),label:state(0,lerp(16,0,out(delay(p,.4))),1,out(delay(p,.4)))}),
 'doc.evidence_board':(p,o)=>({card:state(lerp(-24,0,out(p)),0,1,out(p)),link:state(0,0,1,1,{draw:smooth(delay(p,.2))}),detail:state(0,lerp(14,0,out(delay(p,.45))),1,out(delay(p,.45)))}),
 'map.route':(p,o)=>({route:state(0,0,1,1,{draw:smooth(p)}),camera:state(lerp(0,o.dx??0,smooth(p)),lerp(0,o.dy??0,smooth(p)),lerp(1,o.zoom??1.15,smooth(p))),label:state(0,0,1,out(delay(p,.5)))}),
 'map.region_focus':(p,o)=>({map:state(lerp(0,o.dx??0,smooth(p)),lerp(0,o.dy??0,smooth(p)),lerp(1,o.zoom??1.2,smooth(p))),region:state(0,0,1,lerp(.12,.8,smooth(p))),label:state(0,0,1,out(delay(p,.3)))}),
 'data.comparison':(p,o)=>({bar:state(0,0,1,1,{scaleY:lerp(0,1,out(p)),origin:'50% 100%'}),value:state(0,lerp(10,0,out(delay(p,.4))),1,out(delay(p,.4))),axis:state(0,0,1,1,{draw:out(p)})}),
 'flow.network':(p,o)=>({nodes:state(0,0,lerp(.85,1,out(p)),out(p)),path:state(0,0,1,1,{draw:smooth(delay(p,.2))}),pulse:state(lerp(0,o.dx??40,smooth(p)),lerp(0,o.dy??0,smooth(p)),1,out(delay(p,.35)))}),
 'type.kinetic':(p,o)=>({text:state(0,lerp(26,0,out(p)),lerp(.96,1,out(p)),out(p)),accent:state(0,0,1,1,{draw:out(delay(p,.25))})}),
 'type.editorial':(p,o)=>({title:state(0,lerp(24,0,out(p)),1,out(p),{reveal:out(p)}),subhead:state(0,lerp(12,0,out(delay(p,.25))),1,out(delay(p,.25)))}),
 'tech.screen_demo':(p,o)=>({screen:state(lerp(0,o.dx??0,smooth(p)),lerp(0,o.dy??0,smooth(p)),lerp(1,o.zoom??1.2,smooth(p))),highlight:state(0,0,1,out(delay(p,.45)),{draw:out(delay(p,.45))}),callout:state(0,lerp(10,0,out(delay(p,.5))),1,out(delay(p,.5)))}),
 'tech.feature_morph':(p,o)=>({source:state(lerp(0,o.dx??0,smooth(p)),lerp(0,o.dy??0,smooth(p)),lerp(1,.88,smooth(p)),1-smooth(p)),target:state(lerp(-(o.dx??0),0,smooth(p)),lerp(-(o.dy??0),0,smooth(p)),lerp(.88,1,smooth(p)),smooth(p))}),
 'camera.match_move':(p,o)=>({camera:state(lerp(o.x0??0,o.x1??0,smooth(p)),lerp(o.y0??0,o.y1??0,smooth(p)),lerp(o.s0??1,o.s1??1,smooth(p)))}),
 'camera.object_follow':(p,o)=>({camera:state(lerp(o.x0??0,o.x1??0,smooth(p)),lerp(o.y0??0,o.y1??0,smooth(p)),lerp(o.s0??1,o.s1??1,smooth(p))),object:state(lerp(0,o.dx??25,smooth(p)),lerp(0,o.dy??0,smooth(p)))}),
 'transition.shape_bridge':(p,o)=>({shape:state(lerp(o.x0??0,o.x1??0,smooth(p)),lerp(o.y0??0,o.y1??0,smooth(p)),lerp(o.s0??1,o.s1??1,smooth(p)),1,{draw:out(p)}),next:state(0,0,1,smooth(delay(p,.25)))}),
 'transition.reveal':(p,o)=>({next:state(0,0,1,1,{reveal:smooth(p)}),edge:state(lerp(o.x0??0,o.x1??100,smooth(p)),0,1,1)}),
 'transition.optical_match':(p,o)=>({old:state(0,0,1,p<.5?1:0),next:state(0,0,1,p<.5?0:1)}),
};
export const supportedRecipes=Object.freeze(Object.keys(recipes));
export function sampleRecipe(id,frame,start,end,options={}){
 if(!Number.isInteger(frame)||!Number.isInteger(start)||!Number.isInteger(end)||end<=start)throw Error('Use integer frame and nonempty interval');
 if(!Object.hasOwn(recipes,id))throw Error('Unknown local recipe: '+id);
 for(const x of Object.values(options))if(typeof x!=='number'||!Number.isFinite(x))throw Error('Recipe options must be finite numbers');
 // End is exclusive; last displayed frame reaches the final state.
 let p=end-start===1?1:clamp((frame-start)/(end-start-1));
 return recipes[id](p,options);
}
export function applyState(el,s){
 if(!el||!s)return;
 el.style.transformOrigin=s.origin||'50% 50%';
 el.style.transform=`translate(${s.x}px,${s.y}px) scale(${s.scale}) scaleY(${s.scaleY??1})`;
 el.style.opacity=String(clamp(s.opacity));
 if(s.draw!==undefined){el.setAttribute('pathLength','1');el.style.strokeDasharray='1';el.style.strokeDashoffset=String(1-clamp(s.draw));}
 if(s.reveal!==undefined)el.style.clipPath=`inset(0 ${100*(1-clamp(s.reveal))}% 0 0)`;
}
// Converts the deterministic recipe into a GSAP set of frame-addressed values; the caller owns timeline registration.
export function renderRecipe(id,frame,start,end,roles,options={}){
 const sampled=sampleRecipe(id,frame,start,end,options);
 for(const [role,value] of Object.entries(sampled))applyState(roles[role],value);
 return sampled;
}

function cssFor(s){
 const v={x:s.x,y:s.y,scale:s.scale,opacity:s.opacity,transformOrigin:s.origin||'50% 50%'};
 if(s.scaleY!==undefined){v.scaleY=s.scaleY;v.scaleX=s.scale;delete v.scale;}
 if(s.draw!==undefined){v.strokeDasharray='1';v.strokeDashoffset=1-clamp(s.draw);}
 if(s.reveal!==undefined)v.clipPath=`inset(0 ${100*(1-clamp(s.reveal))}% 0 0)`;
 return v;
}
// Author a compact seekable GSAP sequence (no onUpdate callbacks / independent clock).
// Sample at most 13 knots to approximate the original smooth curves with explicit endpoints.
// Clip visibility belongs to HyperFrames. Each caller chooses real typography, safe layout and content.
export function appendGsapRecipe(timeline,id,start,end,fps,roles,options={}){
 if(!timeline||typeof timeline.fromTo!=='function'||typeof timeline.set!=='function'||!Number.isFinite(fps)||fps<=0)throw Error('Use the upstream paused GSAP timeline');
 const last=end-1;
 if(last<start)throw Error('Empty interval');
 const points=[...new Set(Array.from({length:13},(_,i)=>Math.round(start+(last-start)*i/12)))];
 if(id==='transition.optical_match'&&last>start)points.push(Math.ceil(start+(last-start)/2));
 const frames=[...new Set(points)].sort((a,b)=>a-b);
 let prev=null;
 for(const frame of frames){
  const sampled=sampleRecipe(id,frame,start,end,options);
  for(const [name,s] of Object.entries(sampled)){
   const el=roles[name];if(!el)continue;
   if(s.draw!==undefined&&typeof el.setAttribute==='function')el.setAttribute('pathLength','1');
   if(!prev||id==='transition.optical_match')timeline.set(el,cssFor(s),frame/fps);
   else timeline.fromTo(el,cssFor(prev.values[name]),{...cssFor(s),duration:(frame-prev.frame)/fps,ease:'none',immediateRender:false},prev.frame/fps);
  }
  prev={frame,values:sampled};
 }
 return timeline;
}
