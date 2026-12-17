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
let visibleIndex=0;
const nav=document.createElement('span');nav.className='ta-track-navigation';nav.setAttribute('role','group');nav.setAttribute('aria-label','Navegar entre faixas de objetos');
nav.innerHTML='<button type="button" aria-label="Faixa anterior" title="Faixa anterior">▲</button><output aria-live="polite"></output><button type="button" aria-label="Próxima faixa" title="Próxima faixa">▼</button>';
container.querySelector('.ta-tracks-heading').append(nav);
const [previous,next]=nav.querySelectorAll('button'),counter=nav.querySelector('output');
function updateTrackWindow(followSelection=false){
 const all=[...rows.querySelectorAll('.ta-track-row')];
 if(followSelection){const selectedIndex=all.findIndex(row=>row.classList.contains('is-selected'));if(selectedIndex>=0)visibleIndex=selectedIndex}
 visibleIndex=Math.min(Math.max(visibleIndex,0),Math.max(0,all.length-1));
 all.forEach((row,i)=>row.classList.toggle('is-ta-track-visible',i===visibleIndex));
 previous.disabled=visibleIndex===0;next.disabled=!all.length||visibleIndex>=all.length-1;
 counter.textContent=all.length?`${visibleIndex+1}/${all.length}`:'0/0';
}
previous.addEventListener('click',()=>{visibleIndex--;updateTrackWindow()});
next.addEventListener('click',()=>{visibleIndex++;updateTrackWindow()});
document.addEventListener('ta:segment-view',event=>{if(event.detail?.open)updateTrackWindow(true)});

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
 rows.replaceChildren(fragment);updateTrackWindow();updateCursor();
}
function updateCursor(){const pos=Math.max(0,Math.min(1,Number(time.value)/(Number(duration.value)||1)))*100;container.querySelectorAll('.ta-track-cursor').forEach(el=>el.style.left=pos+'%')}
document.addEventListener('ta:render',()=>{redraw();updateCursor()});
document.addEventListener('ta:selection',()=>{redraw();updateTrackWindow(true)});
new MutationObserver(()=>redraw()).observe(document.getElementById('keys'),{childList:true,subtree:true,characterData:true});
redraw();
})();
