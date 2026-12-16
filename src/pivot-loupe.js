let pivotHandle=null,pivotDrag=null,pivotLoupe=null,pivotLoupeSvg=null,pivotLoupeFrame=null;
let pivotLoupeIds=0;
function makePivotLoupeClone(){
 const clone=svg.cloneNode(true);clone.removeAttribute('width');clone.removeAttribute('height');clone.setAttribute('aria-hidden','true');clone.setAttribute('focusable','false');clone.querySelector('[data-ta-pivot-handle]')?.remove();
 clone.querySelectorAll('script,foreignObject,iframe,object,embed,animate,animateTransform,animateMotion,set').forEach(n=>n.remove());
 const prefix='ta-loupe-'+(++pivotLoupeIds)+'-',map=new Map();
 for(const el of [clone,...clone.querySelectorAll('[id]')]){const id=el.getAttribute?.('id');if(id){map.set(id,prefix+id);el.setAttribute('id',prefix+id)}}
 const rewrite=value=>value.replace(/url\(\s*(['\"]?)#([^)'\"\s]+)\1\s*\)/g,(all,q,id)=>map.has(id)?`url(${q}#${map.get(id)}${q})`:all);
 for(const el of [clone,...clone.querySelectorAll('*')])for(const a of [...el.attributes]){const n=a.name.toLowerCase(),v=a.value;if(n.startsWith('on')){el.removeAttribute(a.name);continue}if((n==='href'||n.endsWith(':href'))&&v.startsWith('#')&&map.has(v.slice(1)))el.setAttribute(a.name,'#'+map.get(v.slice(1)));else if(/url\s*\(/i.test(v))el.setAttribute(a.name,rewrite(v))}
 const escapeRegExp=s=>s.replace(/[.*+?^${}()|[\]\\]/g,'\\$&');clone.querySelectorAll('style').forEach(style=>{let css=rewrite(style.textContent);for(const [id,next] of map){const pattern=new RegExp('#'+escapeRegExp(CSS.escape(id))+'(?![\\w-])','g'),escaped=CSS.escape(next);css=css.replace(pattern,()=>'#'+escaped)}style.textContent=css});
 return clone
}
function hidePivotLoupe(){if(pivotLoupe){pivotLoupe.remove();pivotLoupe=null;pivotLoupeSvg=null;pivotLoupeFrame=null}}
function placePivotLoupe(x,y){if(!pivotLoupe)return;const w=pivotLoupe.offsetWidth||168,h=pivotLoupe.offsetHeight||138,gap=22,pad=8,sw=window.innerWidth,sh=window.innerHeight;
 const candidates=[[x+gap,y-h-gap],[x-w-gap,y-h-gap],[x+gap,y+gap],[x-w-gap,y+gap]];let chosen=null,best=-Infinity;
 for(const [rawX,rawY] of candidates){const left=Math.max(pad,Math.min(sw-w-pad,rawX)),top=Math.max(pad,Math.min(sh-h-pad,rawY));const overlapX=Math.max(0,Math.min(left+w,x+42)-Math.max(left,x-42)),overlapY=Math.max(0,Math.min(top+h,y+54)-Math.max(top,y-54)),score=-(overlapX*overlapY)-Math.abs(left-rawX)-Math.abs(top-rawY);if(score>best){best=score;chosen=[left,top]}}
 pivotLoupe.style.left=chosen[0]+'px';pivotLoupe.style.top=chosen[1]+'px'
}
function updatePivotLoupe(x,y){if(!pivotLoupe||!svg)return;try{const ctm=svg.getScreenCTM();if(!ctm)return;const p=svg.createSVGPoint();const hm=pivotHandle?.getScreenCTM();p.x=hm?hm.e:x;p.y=hm?hm.f:y;const center=p.matrixTransform(ctm.inverse()),sx=Math.hypot(ctm.a,ctm.b),sy=Math.hypot(ctm.c,ctm.d);if(!Number.isFinite(center.x)||!Number.isFinite(center.y)||!Number.isFinite(sx)||!Number.isFinite(sy)||sx<1e-6||sy<1e-6)return;const w=pivotLoupeFrame.clientWidth,h=pivotLoupeFrame.clientHeight,zoom=2.5,worldW=w/(sx*zoom),worldH=h/(sy*zoom);pivotLoupeSvg.setAttribute('viewBox',`${center.x-worldW/2} ${center.y-worldH/2} ${worldW} ${worldH}`);placePivotLoupe(x,y)}catch(_){hidePivotLoupe()}}
function showPivotLoupe(x,y){hidePivotLoupe();if(!svg)return;pivotLoupe=document.createElement('div');pivotLoupe.className='ta-pivot-loupe';pivotLoupe.id='ta-pivot-magnifier';pivotLoupe.setAttribute('aria-hidden','true');pivotLoupe.style.pointerEvents='none';pivotLoupeFrame=document.createElement('div');pivotLoupeFrame.className='ta-pivot-loupe-frame';pivotLoupeSvg=makePivotLoupeClone();pivotLoupeSvg.classList.add('ta-pivot-loupe-art');pivotLoupeFrame.append(pivotLoupeSvg);const cross=document.createElement('span');cross.className='ta-pivot-loupe-cross';pivotLoupeFrame.append(cross);pivotLoupe.append(pivotLoupeFrame);document.body.append(pivotLoupe);updatePivotLoupe(x,y)}
function cancelPivotDragForFocus(){if(pivotDrag)pivotAPI.cancelDrag()}
window.addEventListener('blur',cancelPivotDragForFocus);document.addEventListener('visibilitychange',()=>{if(document.hidden)cancelPivotDragForFocus()});
