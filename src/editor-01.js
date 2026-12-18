'use strict';
const NS='http://www.w3.org/2000/svg', $=s=>document.querySelector(s), stage=$('#stage'),status=$('#status'), time=$('#time'), duration=$('#duration'), keysBox=$('#keys');
let svg=null,selected=null,tracks=new Map(), playing=false, raf=0, started=0,startTime=0;
const defaults={x:0,y:0,rotation:0,scale:100,scaleX:100,scaleY:100,opacity:100},props=Object.keys(defaults), fields=[...document.querySelectorAll('[data-prop]')],allowed=new Set(['path','rect','circle','ellipse','line','polyline','polygon','text','use']),trackable=new Set([...allowed,'g']);
const EASING_CURVES=Object.freeze({linear:[0,0,1,1],'ease-in':[.42,0,1,1],'ease-out':[0,0,.58,1],'ease-in-out':[.42,0,.58,1]});
const easingProgress=function easingProgress(mode,x){const c=EASING_CURVES[mode]||EASING_CURVES.linear;if(mode==='linear')return x;const bez=(a,b,t)=>3*(1-t)*(1-t)*t*a+3*(1-t)*t*t*b+t*t*t;let lo=0,hi=1,t=x;for(let i=0;i<16;i++){const bx=bez(c[0],c[2],t);if(Math.abs(bx-x)<1e-7)break;if(bx<x)lo=t;else hi=t;t=(lo+hi)/2}return bez(c[1],c[3],t)};
const easingFor=function easingFor(frame){return frame?.easing&&Object.hasOwn(EASING_CURVES,frame.easing)?frame.easing:'linear'};
// v1 projects predating axis deformation omit scaleX/scaleY; 100% is an identity multiplier.
const normalizeFrame=function normalizeFrame(frame){return {...defaults,...frame,scaleX:Number.isFinite(frame?.scaleX)?frame.scaleX:100,scaleY:Number.isFinite(frame?.scaleY)?frame.scaleY:100}};
const msg = function msg(s){status.textContent=s};
const make = function make(tag,attrs={}){const e=document.createElementNS(NS,tag);for(const [k,v] of Object.entries(attrs))e.setAttribute(k,v);return e};
const clean = function clean(doc){doc.querySelectorAll('script,foreignObject,iframe,object,embed,animate,animateTransform,animateMotion,set').forEach(x=>x.remove());for(const el of [doc.documentElement,...doc.querySelectorAll('*')]){for(const a of [...el.attributes]){const n=a.name.toLowerCase(),v=a.value.trim();if(n.startsWith('on')||n==='xml:base'||((n==='href'||n.endsWith(':href'))&&v&&!v.startsWith('#'))||(/url\s*\(/i.test(v)&&/url\s*\(\s*['"]?(?!#)/i.test(v)))el.removeAttribute(a.name)}if(el.localName==='style'&&/(@import|url\s*\(\s*['"]?(?!#)|expression\s*\()/i.test(el.textContent))el.remove()}};
const load = function load(text){const d=new DOMParser().parseFromString(text,'image/svg+xml');if(d.querySelector('parsererror')||d.documentElement.localName!=='svg'||d.documentElement.namespaceURI!==NS)throw Error('Arquivo SVG inválido.');clean(d);stop();tracks=new Map();selected=null;svg=document.importNode(d.documentElement,true);svg.removeAttribute('width');svg.removeAttribute('height');if(!svg.hasAttribute('viewBox'))svg.setAttribute('viewBox','0 0 500 350');stage.replaceChildren(svg);svg.addEventListener('click',choose);time.value=0;$('#selection').textContent='Nenhuma forma selecionada';refresh();historyAPI.clear();msg('Desenho aberto. Toque em uma forma para selecioná-la.')};

// Snapshot-based, bounded undo history. Kept in this already-loaded script so both
// index.html and the offline builder use exactly the same implementation.
const historyAPI=(()=>{
 const MAX_STATES=60, MAX_BYTES=12*1024*1024;
 let states=[],labels=[],cursor=-1,bytes=0,transaction=null,depth=0,disabledReason='';
 const limits=Object.freeze({maxStates:MAX_STATES,maxApproxBytes:MAX_BYTES,scope:'SVG DOM hierarchy, animation tracks/keyframes/pivots and duration; selection, playback and unsaved field previews are excluded.'});
 const pathOf=node=>{const path=[];while(node&&node!==svg){const parent=node.parentElement;if(!parent)return null;path.unshift([...parent.children].indexOf(node));node=parent}return node===svg?path:null};
 const byPath=(root,path)=>{let n=root;for(const i of path){n=n?.children?.[i];if(!n)return null}return n};
 function capture(){
  if(!svg)return null;
  const clone=svg.cloneNode(true);clone.querySelector('[data-ta-pivot-handle]')?.remove();clone.querySelectorAll('.selected').forEach(e=>e.classList.remove('selected'));
  const trackData=[];
  for(const t of tracks.values()){const path=pathOf(t.outer);if(!path)continue;trackData.push({path,cx:t.cx,cy:t.cy,frames:t.frames.map(f=>({...f}))})}
  return JSON.stringify({svg:clone.outerHTML,duration:Number(duration.value),tracks:trackData});
 }
 const sizeOf=s=>s.length*2;
 function updateButtons(){const u=$('#ta-undo'),r=$('#ta-redo');if(u){u.disabled=cursor<=0;u.title=cursor>0?'Desfazer '+(labels[cursor]||'alteração'):'Nada para desfazer'}if(r){r.disabled=cursor<0||cursor>=states.length-1;r.title=cursor<states.length-1?'Refazer '+(labels[cursor+1]||'alteração'):'Nada para refazer'}}
 function clear(){transaction=null;depth=0;states=[];labels=[];cursor=-1;bytes=0;disabledReason='';const s=capture();if(s!==null){const n=sizeOf(s);if(n<=MAX_BYTES){states=[s];labels=[''];cursor=0;bytes=n}else disabledReason='O desenho excede o limite de memória do histórico.'}updateButtons()}
 function begin(label='Alteração') {if(transaction){depth++;return true}const before=capture();if(before===null)return false;transaction={before,label:String(label||'Alteração')};depth=1;return true}
 function commit(){if(!transaction)return false;if(--depth>0)return false;const tx=transaction;transaction=null;depth=0;const after=capture();if(after===null||after===tx.before){updateButtons();return false}const n=sizeOf(after);if(n>MAX_BYTES){disabledReason='Alteração não registrada: o estado excede o limite do histórico.';clear();disabledReason='Alteração não registrada: o estado excede o limite do histórico.';msg(disabledReason);return false}
  states.splice(cursor+1);labels.splice(cursor+1);bytes=states.reduce((a,x)=>a+sizeOf(x),0);states.push(after);labels.push(tx.label);cursor=states.length-1;bytes+=n;
  while(states.length>MAX_STATES||bytes>MAX_BYTES){if(states.length<=1)break;bytes-=sizeOf(states.shift());labels.shift();cursor--}
  disabledReason='';updateButtons();document.dispatchEvent(new Event('ta:history-change'));return true
 }
 function restore(serialized){let data,d,root;
  try{data=JSON.parse(serialized);d=new DOMParser().parseFromString(data.svg,'image/svg+xml');if(d.querySelector('parsererror')||d.documentElement.localName!=='svg'||d.documentElement.namespaceURI!==NS||!Number.isFinite(data.duration)||data.duration<.1||data.duration>60||!Array.isArray(data.tracks))return false;root=document.importNode(d.documentElement,true);const rebuilt=new Map();for(const item of data.tracks){if(!item||!Array.isArray(item.path)||!Number.isFinite(item.cx)||!Number.isFinite(item.cy)||!Array.isArray(item.frames)||!item.frames.length)return false;const outer=byPath(root,item.path),rot=outer?.firstElementChild,offset=rot?.firstElementChild,scale=offset?.firstElementChild,back=scale?.firstElementChild,element=back?.firstElementChild;if(!outer||outer.getAttribute('data-trace-wrapper')!=='1'||!element||!trackable.has(element.localName)||!item.frames.every(f=>f&&Number.isFinite(f.t)&&f.t>=0&&f.t<=data.duration&&['x','y','rotation','scale','opacity'].every(k=>Number.isFinite(f[k]))&&(['scaleX','scaleY'].every(k=>!(k in f)||Number.isFinite(f[k])&&f[k]>=10&&f[k]<=300))&&(!('easing' in f)||Object.hasOwn(EASING_CURVES,f.easing))&&f.scale>=1&&f.scale<=1000&&f.opacity>=0&&f.opacity<=100)||item.frames.some((f,i)=>i&&f.t<=item.frames[i-1].t))return false;rebuilt.set(element,{outer,rot,offset,scale,back,element,cx:item.cx,cy:item.cy,frames:item.frames.map(normalizeFrame)})}
   stop();selected=null;stage.replaceChildren(root);svg=root;svg.addEventListener('click',choose);tracks=rebuilt;$('#selection').textContent='Nenhuma forma selecionada';duration.value=data.duration;time.max=data.duration;if(Number(time.value)>data.duration)time.value=data.duration;refresh();return true
  }catch(_){return false}}
 function cancel(){if(!transaction)return false;const before=transaction.before;transaction=null;depth=0;restore(before);updateButtons();return true}
 function travel(to){if(transaction)commit();if(to<0||to>=states.length||to===cursor)return false;const prev=cursor;if(!restore(states[to])){disabledReason='Não foi possível restaurar um estado do histórico.';return false}cursor=to;updateButtons();msg((to<prev?'Desfeito: ':'Refeito: ')+(labels[to<prev?prev:to]||'alteração')+'.');return true}
 function undo(){return travel(cursor-1)}function redo(){return travel(cursor+1)}
 function perform(label,fn){const owns=!transaction;if(owns)begin(label);try{const result=fn();if(owns)commit();return result}catch(e){if(owns)cancel();throw e}}
 // MUPI requires a guaranteed undo: never prune either side of this operation.
 function performUndoable(label,fn){
  if(transaction)throw Error('Finalize a edição em andamento antes de aplicar.');
  const before=capture();
  if(before===null||sizeOf(before)*2>MAX_BYTES)throw Error('O projeto é grande demais para garantir o desfazer desta operação.');
  const result=fn(),after=capture();
  if(after===null||sizeOf(before)+sizeOf(after)>MAX_BYTES)throw Error('O projeto é grande demais para garantir o desfazer desta operação.');
  if(after===before)return result;
  states.splice(cursor+1);labels.splice(cursor+1);
  if(cursor<0||states[cursor]!==before){states.push(before);labels.push('');cursor=states.length-1}
  states.push(after);labels.push(String(label||'Alteração'));cursor=states.length-1;
  bytes=states.reduce((sum,state)=>sum+sizeOf(state),0);
  while((states.length>MAX_STATES||bytes>MAX_BYTES)&&states.length>2){bytes-=sizeOf(states.shift());labels.shift();cursor--}
  disabledReason='';updateButtons();document.dispatchEvent(new Event('ta:history-change'));return result;
 }
 const controls=document.createElement('span');controls.className='ta-history-controls';const undoButton=document.createElement('button');undoButton.id='ta-undo';undoButton.type='button';undoButton.textContent='↶ Desfazer';undoButton.disabled=true;undoButton.onclick=undo;const redoButton=document.createElement('button');redoButton.id='ta-redo';redoButton.type='button';redoButton.textContent='↷ Refazer';redoButton.disabled=true;redoButton.onclick=redo;controls.append(undoButton,redoButton);$('#play').parentElement.prepend(controls);
 return {begin,commit,cancel,undo,redo,clear,perform,performUndoable,get canUndo(){return cursor>0},get canRedo(){return cursor>=0&&cursor<states.length-1},get limits(){return limits},get disabledReason(){return disabledReason}};
})();
window.TraceAnimatorHistory=historyAPI;
