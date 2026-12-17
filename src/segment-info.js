// Read-only, keyframe-to-next segment summary. Uses stored poses and easing only.
(()=>{'use strict';
 const panel=document.getElementById('ta-segment-info');
 const tracks=document.getElementById('ta-tracks');
 if(!panel||!tracks)return;
 // The object lanes stay visible above both tabs, so a key remains selectable.
 const tabs=document.createElement('div');tabs.className='ta-segment-tabs';tabs.setAttribute('role','tablist');tabs.setAttribute('aria-label','Visualização da linha do tempo');
 tabs.innerHTML='<button type="button" id="ta-frames-tab" role="tab" aria-selected="true" aria-controls="ta-frames-panel">Linha do tempo</button><button type="button" id="ta-segment-tab" role="tab" aria-selected="false" aria-controls="ta-segment-info">Propriedades neste trecho</button>';
 const framesPanel=document.createElement('div');framesPanel.id='ta-frames-panel';framesPanel.setAttribute('role','tabpanel');framesPanel.setAttribute('aria-labelledby','ta-frames-tab');
 document.body.append(tabs);tracks.insertAdjacentElement('afterend',framesPanel);framesPanel.insertAdjacentElement('afterend',panel);
 panel.setAttribute('aria-labelledby','ta-segment-tab');
 const frameTab=tabs.querySelector('#ta-frames-tab'),segmentTab=tabs.querySelector('#ta-segment-tab');
 function chooseTab(showSegment){document.body.classList.toggle('ta-segment-open',showSegment);panel.hidden=!showSegment;framesPanel.hidden=showSegment;frameTab.setAttribute('aria-selected',String(!showSegment));segmentTab.setAttribute('aria-selected',String(showSegment));frameTab.tabIndex=showSegment?-1:0;segmentTab.tabIndex=showSegment?0:-1;document.dispatchEvent(new CustomEvent('ta:segment-view',{detail:{open:showSegment}}))}
 frameTab.addEventListener('click',()=>chooseTab(false));segmentTab.addEventListener('click',()=>chooseTab(true));
 tabs.addEventListener('keydown',event=>{if(event.key!=='ArrowLeft'&&event.key!=='ArrowRight')return;event.preventDefault();const next=document.activeElement===frameTab?segmentTab:frameTab;next.click();next.focus()});
 chooseTab(false);
 const status=document.getElementById('ta-segment-status');
 const list=document.getElementById('ta-segment-properties');
 const easing=document.getElementById('ta-segment-easing');
 const time=document.getElementById('time');
 const labels={x:'Posição X',y:'Posição Y',rotation:'Rotação',scale:'Escala',scaleX:'Escala X',scaleY:'Escala Y',opacity:'Opacidade',deformation:'Deformação',deform:'Deformação',smoothing:'Suavização'};
 const easingNames={linear:'Linear','ease-in':'Entrada suave','ease-out':'Saída suave','ease-in-out':'Entrada e saída suaves'};
 const label=key=>labels[key]||key.replace(/([a-z0-9])([A-Z])/g,'$1 $2').replace(/^./,c=>c.toUpperCase());
 const normalize=value=>{
  if(Array.isArray(value))return value.map(normalize);
  if(value&&typeof value==='object')return Object.fromEntries(Object.keys(value).sort().map(k=>[k,normalize(value[k])]));
  return value;
 };
 const same=(a,b)=>{
  if(typeof a==='number'&&typeof b==='number')return Math.abs(a-b)<1e-9;
  return JSON.stringify(normalize(a))===JSON.stringify(normalize(b));
 };
 const display=value=>typeof value==='number'?Number(value.toFixed(3)).toString():typeof value==='string'?value:JSON.stringify(value);
 function update(){
  list.replaceChildren();easing.textContent='';
  if(typeof selected==='undefined'||!selected||!selected.frames||!Array.isArray(selected.frames)){
   status.textContent='Selecione um objeto animável e um quadro exato.';return;
  }
  const frames=selected.frames;
  const index=frames.findIndex(f=>Number.isFinite(Number(f?.t))&&Math.abs(Number(time.value)-f.t)<.001);
  if(index<0){status.textContent='Vá exatamente a um quadro-chave para ver o trecho seguinte.';return}
  const from=frames[index],to=frames[index+1];
  if(!to){status.textContent='Último quadro: não há trecho seguinte para comparar.';return}
  const aKeys=Object.keys(from).filter(k=>k!=='t'&&k!=='easing');
  const bKeys=Object.keys(to).filter(k=>k!=='t'&&k!=='easing');
  const keys=[...new Set([...aKeys,...bKeys])].sort((a,b)=>{
   const preferred=['x','y','rotation','scale','scaleX','scaleY','deformation','deform','opacity'];
   const ai=preferred.indexOf(a),bi=preferred.indexOf(b);return (ai<0?999:ai)-(bi<0?999:bi)||a.localeCompare(b);
  });
  let comparable=0,missing=[];
  for(const key of keys){
   if(!Object.hasOwn(from,key)||!Object.hasOwn(to,key)){missing.push(key);continue}
   comparable++;
   const changed=!same(from[key],to[key]);
   const item=document.createElement('li');item.className=changed?'is-changed':'is-constant';
   const name=document.createElement('span');name.className='ta-segment-name';name.textContent=label(key);
   const value=document.createElement('span');value.className='ta-segment-value';value.textContent=display(from[key])+' → '+display(to[key]);
   const state=document.createElement('span');state.className='ta-segment-state';state.textContent=changed?'Varia':'Não varia';
   item.append(name,value,state);list.append(item);
  }
  status.textContent='Quadro '+Number(from.t).toFixed(1).replace('.',',')+' s → '+Number(to.t).toFixed(1).replace('.',',')+' s'+(comparable?'':' · sem propriedades comparáveis');
  if(missing.length){const item=document.createElement('li');item.className='is-unavailable';item.textContent='Sem dados nos dois quadros: '+missing.map(label).join(', ');list.append(item)}
  const stored=typeof easingFor==='function'?easingFor(from):(easingNames[from.easing]?from.easing:'linear');
  easing.textContent='Suavização que sai deste quadro: '+(easingNames[stored]||'Linear')+' (afeta todas as propriedades que variam no trecho).';
 }
 const schedule=()=>setTimeout(update,0);
 document.addEventListener('ta:render',schedule);
 document.addEventListener('ta:selection',schedule);
 time.addEventListener('input',schedule);
 document.getElementById('ta-easing-apply').addEventListener('click',schedule);
 const keys=document.getElementById('keys');
 new MutationObserver(schedule).observe(keys,{childList:true,subtree:true,characterData:true});
 update();
})();
