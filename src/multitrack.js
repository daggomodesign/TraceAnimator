(()=>{'use strict';
// Read the actual animation tracks; this view never creates keyframes.
const timeline=document.querySelector('.timeline');
if(!timeline)return;
const container=document.createElement('section');
container.id='ta-tracks';container.setAttribute('aria-label','Trilhas dos objetos animados');
container.innerHTML='<div class="ta-tracks-heading"><span>Objeto</span><span>Quadros no tempo</span></div><div class="ta-track-rows"></div>';
timeline.append(container);
const rows=container.querySelector('.ta-track-rows');
let fingerprint='';
function label(track,index){return track.element.getAttribute('data-ta-name')||track.element.getAttribute('id')||`${track.element.localName} ${index+1}`}
function redraw(){
 const list=[...tracks.values()].filter(t=>t.element?.isConnected);
 const dur=Number(duration.value)||1;
 const next=JSON.stringify([dur,list.map((t,i)=>[label(t,i),t.frames.map(f=>f.t),t===selected])]);
 if(next===fingerprint)return; fingerprint=next;
 const fragment=document.createDocumentFragment();
 if(!list.length){const empty=document.createElement('p');empty.className='ta-track-empty';empty.textContent='Selecione um objeto para criar sua trilha.';fragment.append(empty)}
 list.forEach((track,i)=>{
  const name=label(track,i),row=document.createElement('div');row.className='ta-track-row'+(track===selected?' is-selected':'');
  const object=document.createElement('button');object.type='button';object.className='ta-track-name';object.textContent=name;object.title=name;object.setAttribute('aria-label','Selecionar objeto '+name);
  object.addEventListener('click',()=>{choose({target:track.element,stopPropagation(){}});redraw()});
  const lane=document.createElement('div');lane.className='ta-track-lane';lane.setAttribute('aria-label','Quadros de '+name);
  for(const frame of track.frames){const key=document.createElement('button');key.type='button';key.className='ta-track-key';key.style.left=(Math.max(0,Math.min(1,frame.t/dur))*100)+'%';key.title=frame.t.toFixed(1)+' s';key.setAttribute('aria-label',`${name}, quadro em ${frame.t.toFixed(1)} segundos`);key.addEventListener('click',()=>{choose({target:track.element,stopPropagation(){}});stop();time.value=frame.t;refresh()});lane.append(key)}
  const cursor=document.createElement('span');cursor.className='ta-track-cursor';cursor.setAttribute('aria-hidden','true');lane.append(cursor);
  row.append(object,lane);fragment.append(row);
 });
 rows.replaceChildren(fragment);updateCursor();
}
function updateCursor(){const pos=Math.max(0,Math.min(1,Number(time.value)/(Number(duration.value)||1)))*100;container.querySelectorAll('.ta-track-cursor').forEach(el=>el.style.left=pos+'%')}
document.addEventListener('ta:render',()=>{redraw();updateCursor()});
document.addEventListener('ta:selection',redraw);
new MutationObserver(()=>redraw()).observe(document.getElementById('keys'),{childList:true,subtree:true,characterData:true});
redraw();
})();
