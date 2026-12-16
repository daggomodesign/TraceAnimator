(()=>{'use strict';
const panel=$('#objects-panel'),list=$('#objects-list'),note=$('#objects-feedback'),name=$('#object-new-name');
const highlight=$('#objects-highlight'),highlightLabel=highlight.firstElementChild;
let active=null,marked=new Set(),previewFrame=0;
const displayName=el=>el.getAttribute('data-ta-name')||el.getAttribute('data-name')||el.id||({g:'Grupo',path:'Caminho',rect:'Retângulo',circle:'Círculo',ellipse:'Elipse',text:'Texto',use:'Referência'})[el.localName]||el.localName;
function feedback(s){note.textContent=s}
// A moldura é HTML, fora do SVG, e acompanha o objeto sem alterar o projeto.
function preview(){
 if(panel.hidden){highlight.hidden=true;return}
 if(active&&svg?.contains(active)){
  const a=active.getBoundingClientRect(),s=stage.getBoundingClientRect();
  const x=Math.max(a.left,s.left),y=Math.max(a.top,s.top),right=Math.min(a.right,s.right),bottom=Math.min(a.bottom,s.bottom);
  if(a.width>0&&a.height>0&&right>x&&bottom>y){
   highlight.hidden=false;highlight.style.left=x+'px';highlight.style.top=y+'px';highlight.style.width=Math.max(right-x,8)+'px';highlight.style.height=Math.max(bottom-y,8)+'px';
   highlightLabel.textContent=displayName(active);highlightLabel.style.top=y-s.top<22?'100%':'-20px';
  }else highlight.hidden=true;
 }else highlight.hidden=true;
 previewFrame=requestAnimationFrame(preview);
}
function render(){
 const scrollTop=list.scrollTop;list.replaceChildren();if(!svg)return;
 if(active&&!svg.contains(active))active=null;marked=new Set([...marked].filter(el=>svg.contains(el)));
 function visit(parent,depth){for(const {node} of objectModel.entries(parent)){
  const row=document.createElement('div');row.className='object-row'+(active===node?' active':'');row.style.paddingLeft=Math.min(depth*14+4,130)+'px';
  const mark=document.createElement('button');mark.type='button';mark.className='object-mark';mark.textContent=marked.has(node)?'✓':'+';mark.setAttribute('aria-label','Marcar '+displayName(node));mark.setAttribute('aria-pressed',String(marked.has(node)));mark.onclick=()=>{marked.has(node)?marked.delete(node):marked.add(node);select(node)};
  const label=document.createElement('button');label.type='button';label.className='object-name';label.textContent=displayName(node);label.title=displayName(node);label.onclick=()=>select(node);
  const kind=document.createElement('span');kind.className='object-kind';kind.textContent=objectModel.isGroup(node)?'grupo':node.localName;row.append(mark,label,kind);list.append(row);
  if(objectModel.isGroup(node))visit(node,depth+1);
 }}visit(svg,0);list.scrollTop=scrollTop;
}
function select(node){
 active=node;name.value=displayName(node);
 if(trackable.has(node.localName)){choose({target:node,stopPropagation(){}})}else{if(selected)selected.element.classList.remove('selected');selected=null;$('#selection').textContent='Selecionado: '+displayName(node)+' (objeto não animável)';renderKeys()}
 feedback(objectModel.isGroup(node)?'Grupo selecionado. Feche o painel para animar o conjunto.':'Objeto selecionado. Marque + para agrupar vários.');render();
}
function run(result,success){if(result.error){feedback(result.error);return}stop();active=result.node;marked.clear();if(active)name.value=displayName(active);else name.value='';render();feedback(success)}
function runAction(action,success,label){historyAPI.begin(label);let result;try{result=action();historyAPI.commit()}catch(e){historyAPI.cancel();throw e}run(result,success)}
$('#objects-open').onclick=()=>{panel.hidden=false;document.body.classList.add('objects-open');render();feedback('Toque no nome ou no + para ver a parte destacada.');cancelAnimationFrame(previewFrame);previewFrame=requestAnimationFrame(preview)};
$('#objects-close').onclick=()=>{panel.hidden=true;document.body.classList.remove('objects-open');cancelAnimationFrame(previewFrame);highlight.hidden=true};
$('#objects-scroll-up').onclick=()=>list.scrollBy({top:-130,behavior:'smooth'});
$('#objects-scroll-down').onclick=()=>list.scrollBy({top:130,behavior:'smooth'});
$('#object-rename').onclick=()=>{if(!active){feedback('Selecione um objeto primeiro.');return}const v=name.value.trim();if(!v){feedback('Escreva um nome.');return}historyAPI.begin('Renomear objeto');active.setAttribute('data-ta-name',v.slice(0,80));historyAPI.commit();if(selected?.element===active)$('#selection').textContent='Selecionado: '+v.slice(0,80);render();feedback('Nome alterado sem mudar o ID do SVG.')};
$('#object-group').onclick=()=>runAction(()=>objectModel.group([...marked]),'Objetos agrupados. As trilhas continuam nas formas.','Agrupar objetos');
$('#object-ungroup').onclick=()=>runAction(()=>objectModel.ungroup(active),'Grupo desfeito.','Desagrupar objetos');
$('#object-back').onclick=()=>runAction(()=>objectModel.order(active,false),'Objeto movido para trás na ordem de desenho.','Ordenar objetos');
$('#object-forward').onclick=()=>runAction(()=>objectModel.order(active,true),'Objeto movido para frente na ordem de desenho.','Ordenar objetos');
$('#object-indent').onclick=()=>runAction(()=>objectModel.indent(active),'Objeto colocado dentro do grupo anterior.','Entrar no grupo');
$('#object-outdent').onclick=()=>runAction(()=>objectModel.outdent(active),'Objeto retirado do grupo.','Sair do grupo');
document.addEventListener('ta:selection',()=>{active=selected?.element||null;name.value=active?displayName(active):'';if(!panel.hidden)render()});
new MutationObserver(()=>{active=null;marked.clear();name.value='';if(!panel.hidden)render()}).observe(stage,{childList:true});
})();
