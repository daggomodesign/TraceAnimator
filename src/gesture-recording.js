// Integração opcional: carregar após editor-01..06.js e objects-ui.js.
// O script usa as bindings globais lexicais existentes do editor, sem expô-las no window.
(()=>{
 'use strict';
 if(typeof stage==='undefined'||typeof tracks==='undefined'||typeof selected==='undefined')return;
 const STEP=0.1, clamp=(n,a,b)=>Math.max(a,Math.min(b,n));
 let armed=false,drag=null,timer=0;
 const host=document.createElement('section');
 host.id='ta-gesture-controls';
 host.setAttribute('aria-label','Gravação de gestos');
 host.style.cssText='display:flex;align-items:center;gap:6px;margin:3px 0;min-width:0';
 const button=document.createElement('button');button.type='button';button.id='ta-gesture-record';button.textContent='Gravar gesto';button.setAttribute('aria-pressed','false');button.style.cssText='min-height:32px;padding:4px 9px;font-weight:700;white-space:nowrap';
 const note=document.createElement('span');note.id='ta-gesture-status';note.setAttribute('role','status');note.setAttribute('aria-live','polite');note.textContent='Selecione uma forma ou grupo; depois ative a gravação e arraste no palco.';
 const help=document.createElement('small');help.textContent='Arraste por toque ou mouse. O movimento é registrado a cada 0,1 s, até o fim da duração.';
 help.hidden=true;note.hidden=true;host.append(button,note,help);
 const timeline=document.querySelector('.timeline');
 if(timeline)timeline.querySelector('.top').append(host);
 function announce(text){note.textContent=text; if(typeof msg==='function')msg(text)}
 function setArmed(value){armed=!!value;button.setAttribute('aria-pressed',String(armed));button.textContent=armed?'Parar gravação':'Gravar gesto';if(!armed&&!drag)announce('Gravação desligada. Selecione uma forma ou grupo para continuar.')}
 function coord(e,d){const p=svg.createSVGPoint();p.x=e.clientX;p.y=e.clientY;return p.matrixTransform(d.inverse)}
 function interpolate(frames,t){if(t<=frames[0].t)return {...frames[0]};if(t>=frames[frames.length-1].t)return {...frames[frames.length-1]};let i=1;while(i<frames.length&&frames[i].t<t)i++;const a=frames[i-1],b=frames[i],q=(t-a.t)/(b.t-a.t),v={t};props.forEach(k=>v[k]=a[k]+(b[k]-a[k])*q);return v}
 function targetMatches(target,track){return target===track.element||track.element.contains(target)}
 function hitTarget(e){const target=e.target;if(target?.closest?.('[data-ta-pivot-handle]'))return null;return target?.nodeType===1?target:null}
 function begin(e){
  if(!armed||e.button!==0||!svg)return;
  const target=hitTarget(e);if(!target)return;
  // O pivô permanece independente; outros objetos não iniciam arrasto normal enquanto gravamos.
  if(!selected||!selected.outer?.isConnected||!targetMatches(target,selected)){
   e.preventDefault();e.stopImmediatePropagation();announce(selected?'Arraste a forma ou o grupo selecionado.':'Selecione uma forma ou grupo antes de gravar.');return;
  }
  const track=selected,parent=track.outer.parentNode,ctm=parent?.getScreenCTM();if(!ctm)return;
  let inverse;try{inverse=ctm.inverse()}catch(_){return}
  const timeAt=clamp(Math.round(Number(time.value)*10)/10,0,Number(duration.value));
  if(timeAt>=Number(duration.value)){e.preventDefault();e.stopImmediatePropagation();announce('Volte a linha do tempo antes do fim para gravar.');return}
  const baseline=track.frames.map(f=>({...f})),initial=interpolate(baseline,timeAt),p=coord(e,{inverse});
  drag={track,inverse,baseline,start:timeAt,started:performance.now(),first:p,last:p,initial,samples:[{t:timeAt,x:initial.x,y:initial.y}],changed:false,next:STEP,pointerId:e.pointerType==='touch'?e.pointerId:null};
  try{window.TraceAnimatorHistory?.begin?.('Gravar gesto')}catch(_){/* histórico é opcional */}
  stop();e.preventDefault();e.stopImmediatePropagation();
  if(e.pointerType==='touch'){try{stage.setPointerCapture(e.pointerId)}catch(_){}}
  timer=window.setInterval(sample,25);
  announce('Gravando. Arraste no palco; solte para terminar.');
 }
 function elapsed(d=drag){return Math.max(0,(performance.now()-d.started)/1000)}
 function positionAt(t,d=drag){const dx=d.last.x-d.first.x,dy=d.last.y-d.first.y;return {x:d.initial.x+dx,y:d.initial.y+dy}}
 function renderPose(t){const d=drag;if(!d)return;const pose=interpolate(d.baseline,t),xy=positionAt(t);pose.x=xy.x;pose.y=xy.y;time.value=String(t);refresh();apply(d.track,pose);fields.forEach(f=>f.value=Number(pose[f.dataset.prop].toFixed(2)));pivotAPI.render();}
 function sample(){if(!drag)return;const d=drag,durationEnd=Number(duration.value),elapsedNow=elapsed();
  while(d.start+d.next<=Math.min(durationEnd,d.start+elapsedNow)+1e-8){const t=Number((d.start+d.next).toFixed(1)),xy=positionAt(t);if(t>d.start+1e-8)d.samples.push({t,x:xy.x,y:xy.y});d.next=Number((d.next+STEP).toFixed(1));}
  const now=clamp(d.start+elapsedNow,d.start,durationEnd);renderPose(now);
  if(now>=durationEnd-1e-8)finish(true);
 }
 function move(e){if(!drag)return;if(e.buttons!==undefined&&!(e.buttons&1))return;const d=drag,p=coord(e,d);d.last=p;const delta=Math.hypot(p.x-d.first.x,p.y-d.first.y);if(delta>1e-7)d.changed=true;renderPose(clamp(d.start+elapsed(d),d.start,Number(duration.value)));e.preventDefault?.()}
 function finalFrames(d,endTime){
  const samples=d.samples.slice();
  const end=clamp(endTime,d.start,Number(duration.value));
  // Final pose is placed on a tenth-second boundary (unless duration caps it), never on every input event.
  if(d.changed){let t=Math.min(Number(duration.value),Math.max(d.start+STEP,Math.ceil((end+1e-7)*10)/10));if(t>d.start+1e-8){const xy=positionAt(t,d);samples.push({t,x:xy.x,y:xy.y})}}
  const unique=new Map();for(const s of samples)unique.set(Number(s.t.toFixed(6)),s);
  const ordered=[...unique.values()].sort((a,b)=>a.t-b.t);
  const movement=t=>{if(t<=ordered[0].t)return ordered[0];if(t>=ordered.at(-1).t)return ordered.at(-1);let i=1;while(ordered[i].t<t)i++;const a=ordered[i-1],b=ordered[i],q=(t-a.t)/(b.t-a.t);return {x:a.x+(b.x-a.x)*q,y:a.y+(b.y-a.y)*q}};
  const start=ordered[0].t,finishT=ordered.at(-1).t,byTime=new Map();
  // Existing keys in the recorded interval retain rotation, scale, opacity and any extra frame data.
  for(const frame of d.baseline){if(frame.t>=start-1e-8&&frame.t<=finishT+1e-8){const m=movement(frame.t);byTime.set(frame.t,{...frame,x:m.x,y:m.y})}}
  // New samples inherit the interpolated non-position attributes; only x/y come from the gesture.
  for(const s of ordered){let frame=byTime.get(s.t);if(!frame)frame=interpolate(d.baseline,s.t);byTime.set(s.t,{...frame,t:s.t,x:s.x,y:s.y})}
  const kept=d.baseline.filter(f=>f.t<start-1e-8||f.t>finishT+1e-8);
  return [...kept,...byTime.values()].sort((a,b)=>a.t-b.t);
 }
 function finish(commit=true){if(!drag)return;const d=drag,end=clamp(d.start+elapsed(d),d.start,Number(duration.value));drag=null;clearInterval(timer);timer=0;
  if(commit){if(d.changed){const frames=finalFrames(d,end);d.track.frames=frames;}
   refresh();try{window.TraceAnimatorHistory?.commit?.()}catch(_){/* histórico é opcional */}
   setArmed(false);announce(d.changed?'Gesto gravado na linha do tempo.':'Nenhum movimento foi registrado.');
  }else{apply(d.track,interpolate(d.baseline,Number(time.value)));refresh();setArmed(false);announce('Gravação cancelada.');}
 }
 button.addEventListener('click',()=>{if(drag){finish(true);return}setArmed(!armed);if(armed){if(!selected)announce('Selecione uma forma ou grupo antes de gravar.');else announce('Pronto. Arraste a forma ou grupo selecionado no palco.')} });
 // Capture before the editor's regular mousedown drag handler so recording never also runs a normal drag.
 stage.addEventListener('mousedown',begin,true);
 // Native touch is handled directly as Pointer Events; preventDefault suppresses its compatibility-mouse duplicate.
 stage.addEventListener('pointerdown',e=>{if(e.pointerType==='touch')begin(e)},true);
 document.addEventListener('pointermove',e=>{if(drag&&drag.pointerId===e.pointerId)move(e)},true);
 document.addEventListener('pointerup',e=>{if(drag&&drag.pointerId===e.pointerId)finish(true)},true);
 document.addEventListener('pointercancel',e=>{if(drag&&drag.pointerId===e.pointerId)finish(true)},true);
 document.addEventListener('mousemove',move,true);document.addEventListener('mouseup',e=>{if(drag&&e.button===0)finish(true)},true);
 window.addEventListener('blur',()=>{if(drag)finish(true)});
 window.TraceAnimatorGestureRecording={get armed(){return armed},get recording(){return !!drag},start(){if(!armed)setArmed(true)},stop(){if(drag)finish(true);else setArmed(false)},destroy(){if(drag)finish(false);stage.removeEventListener('mousedown',begin,true);host.remove();delete window.TraceAnimatorGestureRecording}};
})();
