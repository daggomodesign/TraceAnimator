(()=>{'use strict';
const main=document.querySelector('main');
const workspace=main?.querySelector(':scope > section.panel');
const aside=main?.querySelector(':scope > aside.panel');
const timeline=workspace?.querySelector('.timeline');
const stage=workspace?.querySelector('#stage');
const transport=timeline?.querySelector(':scope > .top');
const keys=document.getElementById('keys');
if(!workspace||!aside||!timeline||!stage||!transport||!keys)return;
timeline.id='timeline';
// Keep the existing, handler-bound nodes; moving them preserves every listener.
transport.classList.remove('top');
transport.classList.add('ta-transport-bar');
const timeSlider=timeline.querySelector('#time');
const clock=document.getElementById('clock');
const timeRow=document.createElement('div');timeRow.className='ta-time-row';
timeSlider?.classList.add('ta-timeline-scrubber');
if(clock)timeRow.append(clock);
if(timeSlider)timeRow.append(timeSlider);
// Keep the clock, scrubber and original controls together on every tab.
function placeTransport(){
 if(timeRow.previousElementSibling!==stage)stage.insertAdjacentElement('afterend',timeRow);
 if(timeRow.nextElementSibling!==transport)timeRow.insertAdjacentElement('afterend',transport);
}
placeTransport();
new MutationObserver(placeTransport).observe(document.body,{attributes:true,attributeFilter:['class']});
const controls=document.createElement('nav');
controls.id='ta-dock-tabs';
controls.setAttribute('aria-label','Controles do espaço de trabalho');
controls.innerHTML='<button type="button" id="ta-timeline-toggle" aria-controls="timeline" aria-expanded="false" aria-label="Expandir linha do tempo">Expandir</button>';
// Keep expansion beside duration; a separate row wastes scarce mobile height.
const timehead=timeline.querySelector('.timehead');
(timehead||timeline).append(controls);
const timelineToggle=controls.querySelector('#ta-timeline-toggle');
function setTimelineExpanded(expanded){
 document.body.classList.toggle('ta-timeline-expanded',expanded);
 timelineToggle.setAttribute('aria-expanded',String(expanded));
 timelineToggle.textContent=expanded?'Recolher':'Expandir';
 timelineToggle.setAttribute('aria-label',expanded?'Recolher linha do tempo':'Expandir linha do tempo');
 timelineToggle.title=expanded?'Recolher linha do tempo':'Expandir linha do tempo';
}
timelineToggle.addEventListener('click',()=>setTimelineExpanded(timelineToggle.getAttribute('aria-expanded')!=='true'));
// Keep the stop action reachable while editing if a gesture recording is armed.
const stopRecording=document.createElement('button');
stopRecording.type='button';stopRecording.id='ta-stop-record';stopRecording.textContent='Parar gravação';stopRecording.hidden=true;
controls.append(stopRecording);
document.addEventListener('DOMContentLoaded',()=>{
 const record=document.getElementById('ta-gesture-record');
 if(!record)return;
 const sync=()=>{stopRecording.hidden=record.getAttribute('aria-pressed')!=='true'};
 stopRecording.addEventListener('click',()=>record.click());
 new MutationObserver(sync).observe(record,{attributes:true,attributeFilter:['aria-pressed']});
 sync();
});
setTimelineExpanded(false);
document.getElementById('keys-prev')?.addEventListener('click',()=>keys.scrollBy({left:-120,behavior:'smooth'}));
document.getElementById('keys-next')?.addEventListener('click',()=>keys.scrollBy({left:120,behavior:'smooth'}));

// Mobile: the inspector temporarily takes the timeline's space, not the stage's.
aside.id='ta-properties-panel';
const propertyToggle=document.createElement('button');
propertyToggle.id='ta-properties-toggle';propertyToggle.type='button';
propertyToggle.textContent='Propriedades';propertyToggle.setAttribute('aria-controls',aside.id);
propertyToggle.setAttribute('aria-expanded','false');
workspace.querySelector(':scope > .top')?.append(propertyToggle);
const propertyBar=document.createElement('div');propertyBar.className='ta-property-mobile-bar';
propertyBar.innerHTML=`<button type="button" id="ta-properties-close" aria-label="Voltar à linha do tempo" title="Voltar à linha do tempo"><svg viewBox="0 0 24 24" aria-hidden="true"><path d="M9 5 2 12l7 7M3 12h12M15 6h6M15 12h6M15 18h6"/></svg></button><button type="button" id="ta-properties-stop" hidden>Parar gravação</button>`;
aside.prepend(propertyBar);
const propertyMessage=document.createElement('span');propertyMessage.id='ta-property-message';propertyMessage.setAttribute('role','status');
propertyBar.insertAdjacentElement('afterend',propertyMessage);
// Do not interrupt a reversible MUPI preview by scrubbing time.
document.addEventListener('DOMContentLoaded',()=>{
 const editor=aside.querySelector('#mupi-editor');if(!editor)return;
 const sync=()=>{const locked=!editor.hidden;timeSlider.disabled=locked;timeSlider.title=locked?'Aplique ou cancele a edição MUPI primeiro':''};
 new MutationObserver(sync).observe(editor,{attributes:true,attributeFilter:['hidden']});sync();
});
const picker=document.createElement('div');picker.className='ta-property-mobile-picker';picker.setAttribute('role','group');picker.setAttribute('aria-label','Escolher propriedade');
const labels={x:'X',y:'Y',rotation:'Rotação',scale:'Escala',scaleX:'Deformar X',scaleY:'Deformar Y',opacity:'Opacidade'};
for(const [prop,label] of Object.entries(labels)){
 const button=document.createElement('button');button.type='button';button.dataset.mobileProp=prop;button.textContent=label;button.setAttribute('aria-pressed','false');
 button.addEventListener('click',()=>aside.querySelector(`[data-select-property="${prop}"]`)?.click());picker.append(button);
}
const properties=aside.querySelector('.property-controls');
properties?.insertAdjacentElement('beforebegin',picker);
const empty=document.createElement('p');empty.className='ta-property-mobile-empty';empty.setAttribute('aria-live','polite');
properties?.prepend(empty);
function syncMobileProperties(){
 const active=window.TracePropertySelection?.selected();
 picker.querySelectorAll('button').forEach(button=>{
  const original=aside.querySelector(`[data-select-property="${button.dataset.mobileProp}"]`);
  button.disabled=!original||original.disabled;
  button.setAttribute('aria-pressed',String(button.dataset.mobileProp===active));
 });
 const hasObject=[...picker.querySelectorAll('button')].some(button=>!button.disabled);
 empty.hidden=!!active;
 empty.textContent=hasObject?'Escolha uma propriedade acima para editar.':'Selecione um objeto no palco para editar suas propriedades.';
}
document.addEventListener('ta:selection',syncMobileProperties);
document.addEventListener('ta:property-selection',syncMobileProperties);
syncMobileProperties();
function showProperties(show){
 const mupiEditor=aside.querySelector('#mupi-editor');
 if(!show&&mupiEditor&&!mupiEditor.hidden){
  document.getElementById('ta-property-message').textContent='Aplique ou cancele a edição MUPI antes de voltar.';
  return;
 }
 document.getElementById('ta-property-message').textContent='';
 document.body.classList.toggle('ta-properties-open',show);
 propertyToggle.setAttribute('aria-expanded',String(show));
}
// MUPI cancels on outside pointerdown in capture phase. Intercept these two
// navigation controls first so an in-progress preview isn't discarded silently.
for(const type of ['pointerdown','mousedown','click','keydown']) document.addEventListener(type,event=>{
 if(!event.target.closest?.('#ta-properties-close,#ta-properties-toggle,#time'))return;
 if(type==='keydown' && event.key!=='Enter' && event.key!==' ')return;
 const editor=aside.querySelector('#mupi-editor');
 if(!document.body.classList.contains('ta-properties-open')||!editor||editor.hidden)return;
 document.getElementById('ta-property-message').textContent='Aplique ou cancele a edição MUPI antes de voltar.';
 event.preventDefault();event.stopImmediatePropagation();
},true);
propertyToggle.addEventListener('click',()=>showProperties(!document.body.classList.contains('ta-properties-open')));
propertyBar.querySelector('#ta-properties-close').addEventListener('click',()=>showProperties(false));
const mobileStop=propertyBar.querySelector('#ta-properties-stop');
const syncStop=()=>{mobileStop.hidden=stopRecording.hidden};
new MutationObserver(syncStop).observe(stopRecording,{attributes:true,attributeFilter:['hidden']});
mobileStop.addEventListener('click',()=>stopRecording.click());syncStop();

// Text alternatives stay in place when timeline buttons show only icons.
for(const [selector,label] of [['#play','Reproduzir animação'],['#add','Adicionar quadro'],['#remove','Apagar quadro'],['#ta-undo','Desfazer'],['#ta-redo','Refazer'],['#ta-gesture-record','Gravar gesto'],['#ta-stop-record','Parar gravação'],['#ta-properties-stop','Parar gravação']]){
 const button=document.querySelector(selector);if(button){button.setAttribute('aria-label',label);if(!button.title)button.title=label;}
}
// Compact icons on touch screens, with full labels kept for accessibility.
const toolbarIcons=[
 ['#objects-open','Objetos','M12 3 3 8l9 5 9-5-9-5ZM3 12l9 5 9-5M3 16l9 5 9-5'],
 ['#gravity-open','Física','M12 3a3 3 0 1 0 0 6 3 3 0 0 0 0-6Zm0 10v8m-4-4 4 4 4-4'],
 ['#ta-properties-toggle','Propriedades','M4 6h10m4 0h2M4 12h2m4 0h10M4 18h10m4 0h2M14 4v4M6 10v4m8 2v4'],
 ['#file','Abrir SVG','M12 3v11m-4-4 4 4 4-4M4 16v4h16v-4'],
 ['#project-file','Abrir projeto','M3 6h7l2 2h9v11H3V6Z'],
 ['#save-project','Salvar projeto','M4 3h14l3 3v15H3V3h1Zm3 0v6h9V3M7 21v-8h10v8'],
 ['#example','Abrir exemplo','m12 3 1.7 5.3L19 10l-5.3 1.7L12 17l-1.7-5.3L5 10l5.3-1.7L12 3Zm6 12 .7 2.3L21 18l-2.3.7L18 21l-.7-2.3L15 18l2.3-.7L18 15Z'],
 ['#export','Exportar SVG animado','M12 16V4m-4 4 4-4 4 4M4 16v4h16v-4']
];
for(const [selector,label,path] of toolbarIcons){
 const found=workspace.querySelector(selector);if(!found)continue;
 const control=found.matches('input[type=file]')?found.closest('label'):found;if(!control)continue;
 control.classList.add('ta-icon-action');control.setAttribute('aria-label',label);control.title=label;
 if(found!==control)found.setAttribute('aria-label',label);
 for(const node of [...control.childNodes])if(node.nodeType===Node.TEXT_NODE&&node.textContent.trim()){
  const span=document.createElement('span');span.className='ta-icon-label';span.textContent=node.textContent;node.replaceWith(span);
 }
 const svg=document.createElementNS('http://www.w3.org/2000/svg','svg');svg.setAttribute('viewBox','0 0 24 24');svg.setAttribute('aria-hidden','true');
 const shape=document.createElementNS('http://www.w3.org/2000/svg','path');shape.setAttribute('d',path);svg.append(shape);control.prepend(svg);
}
})();
