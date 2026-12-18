let ignoreNextClick=false;
const choose = function choose(e){if(e?.target?.closest?.('[data-ta-pivot-handle]'))return;if(e?.type==='click'&&ignoreNextClick){ignoreNextClick=false;e.stopPropagation();return}const target=e?.target;let el=target?.nodeType===1&&target.localName==='g'?target:target?.closest('path,rect,circle,ellipse,line,polyline,polygon,text,use');if(!el||!svg.contains(el)||el.getAttribute('data-trace-wrapper')==='1'||el.closest('defs,clipPath,mask,pattern,marker')||!trackable.has(el.localName))return;let track=[...tracks.values()].find(t=>t.element===el);if(!track){let box;const saved=[...tracks.values()].map(t=>({t,outerTransform:t.outer.getAttribute('transform'),opacity:t.outer.getAttribute('opacity'),rotation:t.rot.getAttribute('transform'),scale:t.scale.getAttribute('transform')}));try{tracks.forEach(t=>apply(t,at(t,0)));box=el.getBBox()}catch(err){msg('Não foi possível selecionar este objeto.');return}finally{for(const s of saved){const restore=(node,name,value)=>value===null?node.removeAttribute(name):node.setAttribute(name,value);restore(s.t.outer,'transform',s.outerTransform);restore(s.t.outer,'opacity',s.opacity);restore(s.t.rot,'transform',s.rotation);restore(s.t.scale,'transform',s.scale)}}let pt=svg.createSVGPoint();pt.x=box.x+box.width/2;pt.y=box.y+box.height/2;let m;try{m=el.transform?.baseVal?.consolidate()}catch(_){}if(m)pt=pt.matrixTransform(m.matrix);const outer=make('g',{'data-trace-wrapper':'1'}),rot=make('g'),offset=make('g',{transform:`translate(${pt.x} ${pt.y})`}),scale=make('g'),back=make('g',{transform:`translate(${-pt.x} ${-pt.y})`});el.parentNode.insertBefore(outer,el);outer.append(rot);rot.append(offset);offset.append(scale);scale.append(back);back.append(el);track={element:el,outer,rot,offset,scale,back,cx:pt.x,cy:pt.y,frames:[{t:0,...defaults}]};tracks.set(el,track)}if(selected)selected.element.classList.remove('selected');selected=track;el.classList.add('selected');const name=el.getAttribute('data-ta-name')||el.getAttribute('id')||(el.localName==='g'?'grupo':el.localName);$('#selection').textContent='Selecionado: '+name;syncFields();renderKeys();msg((el.localName==='g'?'Grupo':'Forma')+' selecionado. Arraste o alvo amarelo para mover o pivô; ajuste os valores e adicione um quadro.');document.dispatchEvent(new Event('ta:selection'));pivotAPI.render();e.stopPropagation?.()};
let dragState=null;
stage.addEventListener('mousedown',e=>{
 if(e.button!==0||!svg)return;
 const target=e.target;if(target?.closest?.('[data-ta-pivot-handle]'))return;let el=target?.nodeType===1&&target.localName==='g'?target:target?.closest('path,rect,circle,ellipse,line,polyline,polygon,text,use');
 if(selected?.element?.localName==='g'&&selected.element.contains(target))el=selected.element;
 if(!el||!trackable.has(el.localName)||!svg.contains(el)||el.getAttribute('data-trace-wrapper')==='1'||el.closest('defs,clipPath,mask,pattern,marker'))return;
 if(selected?.element!==el){choose({target:el,stopPropagation(){}});return}
 const axis=window.TracePropertySelection?.selected();
 if(axis!=='x'&&axis!=='y')return;
 const track=selected,parent=track.outer.parentNode,ctm=parent.getScreenCTM();if(!ctm)return;
 let inverse;try{inverse=ctm.inverse()}catch(_){return}
 const p=svg.createSVGPoint();p.x=e.clientX;p.y=e.clientY;
 const t=Math.round(Number(time.value)*10)/10;
 dragState={track,axis,inverse,start:p.matrixTransform(inverse),clientX:e.clientX,clientY:e.clientY,initial:at(track,t),t,moved:false};historyAPI.begin('Arrastar objeto');
 stop();e.preventDefault();
});
document.addEventListener('mousemove',e=>{
 if(!dragState)return;
 if(!(e.buttons&1))return;
 const d=dragState,p=svg.createSVGPoint();p.x=e.clientX;p.y=e.clientY;
 if(!d.moved&&Math.hypot(e.clientX-d.clientX,e.clientY-d.clientY)<3)return;
 d.moved=true;const pos=p.matrixTransform(d.inverse),v={...d.initial};v[d.axis]=d.initial[d.axis]+pos[d.axis]-d.start[d.axis];
 d.value=v;apply(d.track,v);fields.forEach(f=>f.value=Number(v[f.dataset.prop].toFixed(2)));pivotAPI.render();
});
document.addEventListener('mouseup',e=>{
 if(!dragState||e.button!==0)return;
 const d=dragState;dragState=null;if(!d.moved){historyAPI.commit();return}ignoreNextClick=true;setTimeout(()=>{ignoreNextClick=false},250);
 const frame={...d.value,t:d.t},i=d.track.frames.findIndex(f=>Math.abs(f.t-d.t)<.001);
 if(i>=0)d.track.frames[i]={...d.track.frames[i],...frame};else d.track.frames.push(frame);
 d.track.frames.sort((a,b)=>a.t-b.t);historyAPI.commit();refresh();msg('Posição salva no quadro de '+d.t.toFixed(1).replace('.',',')+' s.');
});
const at = function at(track,t){const f=track.frames;if(t<=f[0].t)return normalizeFrame(f[0]);if(t>=f[f.length-1].t)return normalizeFrame(f[f.length-1]);let i=1;while(f[i].t<t)i++;let a=f[i-1],b=f[i],p=(t-a.t)/(b.t-a.t);p=easingProgress(easingFor(a),p);const v={};props.forEach(k=>{const av=normalizeFrame(a)[k],bv=normalizeFrame(b)[k];v[k]=av+(bv-av)*p});return v};


// Explicit, non-canvas deselection keeps the animation track and frames intact.
const deselectObjectButton=document.createElement('button');
deselectObjectButton.type='button';deselectObjectButton.id='ta-deselect-object';
deselectObjectButton.textContent='Desselecionar objeto';
deselectObjectButton.setAttribute('aria-label','Desselecionar objeto sem apagar sua animação');
$('#selection').insertAdjacentElement('afterend',deselectObjectButton);
deselectObjectButton.addEventListener('click',()=>{
 if(!selected)return;
 stop();
 if(dragState){dragState=null;historyAPI.cancel();}
 selected.element.classList.remove('selected');
 selected=null;
 $('#selection').textContent='Nenhuma forma selecionada';
 renderKeys();
 // The established selection signal cancels live gesture recording and MUPI
 // preview listeners, and resets property selection without touching tracks.
 document.dispatchEvent(new Event('ta:selection'));
 refresh();
 pivotAPI.render();
 msg('Objeto desselecionado. A animação e os quadros foram mantidos.');
});
