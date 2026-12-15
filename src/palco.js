(()=>{'use strict';
const stage=document.getElementById('stage');
const reset=document.createElement('button');reset.type='button';reset.id='ta-reset-view';reset.textContent='Centralizar palco';reset.title='Voltar a visualização para o centro';document.querySelector('main .top').append(reset);
let x=0,y=0,drag=null;
function render(){stage.style.setProperty('--ta-pan-x',x+'px');stage.style.setProperty('--ta-pan-y',y+'px')}
function center(){x=0;y=0;drag=null;stage.classList.remove('ta-panning');render()}
reset.addEventListener('click',center);
stage.addEventListener('mousedown',e=>{if(e.button!==1||!stage.querySelector('svg'))return;drag={x:e.clientX,y:e.clientY,baseX:x,baseY:y};stage.classList.add('ta-panning');e.preventDefault()});
document.addEventListener('mousemove',e=>{if(!drag)return;if(!(e.buttons&4)){drag=null;stage.classList.remove('ta-panning');return}x=drag.baseX+e.clientX-drag.x;y=drag.baseY+e.clientY-drag.y;render();e.preventDefault()});
document.addEventListener('mouseup',e=>{if(e.button===1&&drag){drag=null;stage.classList.remove('ta-panning')}});
stage.addEventListener('auxclick',e=>{if(e.button===1)e.preventDefault()});
window.addEventListener('blur',()=>{drag=null;stage.classList.remove('ta-panning')});
new MutationObserver(center).observe(stage,{childList:true});render();
})();
