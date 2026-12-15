(()=>{'use strict';
const panel=$('#objects-panel'),list=$('#objects-list'),note=$('#objects-feedback'),name=$('#object-new-name');
let active=null,marked=new Set();
const displayName=el=>el.getAttribute('data-ta-name')||el.getAttribute('data-name')||el.id||({g:'Grupo',path:'Caminho',rect:'Retângulo',circle:'Círculo',ellipse:'Elipse',text:'Texto',use:'Referência'})[el.localName]||el.localName;
function feedback(s){note.textContent=s}
function render(){
 list.replaceChildren();if(!svg)return;
 if(active&&!svg.contains(active))active=null;marked=new Set([...marked].filter(el=>svg.contains(el)));
 function visit(parent,depth){for(const {node} of objectModel.entries(parent)){
  const row=document.createElement('div');row.className='object-row'+(active===node?' active':'');row.style.paddingLeft=Math.min(depth*14+4,130)+'px';
  const mark=document.createElement('button');mark.type='button';mark.className='object-mark';mark.textContent=marked.has(node)?'✓':'+';mark.setAttribute('aria-label','Marcar '+displayName(node));mark.setAttribute('aria-pressed',String(marked.has(node)));mark.onclick=()=>{marked.has(node)?marked.delete(node):marked.add(node);render()};
  const label=document.createElement('button');label.type='button';label.className='object-name';label.textContent=displayName(node);label.title=displayName(node);label.onclick=()=>select(node);
  const kind=document.createElement('span');kind.className='object-kind';kind.textContent=objectModel.isGroup(node)?'grupo':node.localName;row.append(mark,label,kind);list.append(row);
  if(objectModel.isGroup(node))visit(node,depth+1);
 }}visit(svg,0);
}
function select(node){
 active=node;name.value=displayName(node);
 if(allowed.has(node.localName)){choose({target:node,stopPropagation(){}})}else{if(selected)selected.element.classList.remove('selected');selected=null;$('#selection').textContent='Selecionado: '+displayName(node)+' (grupo ou objeto)';renderKeys()}
 feedback(objectModel.isGroup(node)?'Grupo selecionado. Para animar, selecione uma forma dentro dele.':'Objeto selecionado. Marque + para agrupar vários.');render();
}
function run(result,success){if(result.error){feedback(result.error);return}stop();active=result.node;marked.clear();if(active)name.value=displayName(active);else name.value='';render();feedback(success)}
$('#objects-open').onclick=()=>{panel.hidden=false;render();feedback('Toque no nome para selecionar. Marque + para agrupar.')};
$('#objects-close').onclick=()=>panel.hidden=true;
$('#objects-scroll-up').onclick=()=>list.scrollBy({top:-130,behavior:'smooth'});
$('#objects-scroll-down').onclick=()=>list.scrollBy({top:130,behavior:'smooth'});
$('#object-rename').onclick=()=>{if(!active){feedback('Selecione um objeto primeiro.');return}const v=name.value.trim();if(!v){feedback('Escreva um nome.');return}active.setAttribute('data-ta-name',v.slice(0,80));if(selected?.element===active)$('#selection').textContent='Selecionado: '+v.slice(0,80);render();feedback('Nome alterado sem mudar o ID do SVG.')};
$('#object-group').onclick=()=>run(objectModel.group([...marked]),'Objetos agrupados. As trilhas continuam nas formas.');
$('#object-ungroup').onclick=()=>run(objectModel.ungroup(active),'Grupo desfeito.');
$('#object-back').onclick=()=>run(objectModel.order(active,false),'Objeto movido para trás na ordem de desenho.');
$('#object-forward').onclick=()=>run(objectModel.order(active,true),'Objeto movido para frente na ordem de desenho.');
$('#object-indent').onclick=()=>run(objectModel.indent(active),'Objeto colocado dentro do grupo anterior.');
$('#object-outdent').onclick=()=>run(objectModel.outdent(active),'Objeto retirado do grupo.');
document.addEventListener('ta:selection',()=>{if(selected){active=selected.element;name.value=displayName(active);if(!panel.hidden)render()}});
new MutationObserver(()=>{active=null;marked.clear();name.value='';if(!panel.hidden)render()}).observe(stage,{childList:true});
})();
