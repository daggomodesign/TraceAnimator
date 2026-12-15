// Operações estruturais conservadoras: wrappers animados nunca são desmontados.
const objectModel=(()=>{
 const skip=new Set(['defs','metadata','title','desc','style','clipPath','mask','pattern','marker','symbol','linearGradient','radialGradient','filter']);
 const rootOf=el=>tracks.get(el)?.outer||el;
 const logical=el=>{if(el.getAttribute('data-trace-wrapper')==='1')return [...tracks.values()].find(t=>t.outer===el)?.element||null;return !skip.has(el.localName)?el:null};
 const entries=parent=>[...parent.children].map(el=>({root:el,node:logical(el)})).filter(x=>x.node);
 const isGroup=el=>el?.localName==='g'&&el.getAttribute('data-trace-wrapper')!=='1';
 const cssOK=()=>!svg.querySelector('style');
 function refTo(el){const id=el.getAttribute('id');if(!id)return false;return [...svg.querySelectorAll('*')].some(n=>[...n.attributes].some(a=>{const v=a.value;return ((a.localName==='href')&&v==='#'+id)||v.includes('url(#'+id+')')||v.includes('url("#'+id+'")')||v.includes("url('#"+id+"')")}))}
 function plainGroup(el){return isGroup(el)&&[...el.attributes].every(a=>['id','data-name','data-ta-name','data-ta-group'].includes(a.name))&&!refTo(el)}
 const unsafe='Esta operação está bloqueada para preservar estilos, efeitos ou referências do SVG.';
 function group(nodes){
  if(!cssOK())return {error:unsafe};if(nodes.length<2)return {error:'Marque pelo menos dois objetos vizinhos para agrupar.'};
  const roots=nodes.map(rootOf),parent=roots[0]?.parentElement;if(!parent||roots.some(n=>n.parentElement!==parent))return {error:'Marque objetos que estejam no mesmo grupo.'};
  const list=entries(parent).map(x=>x.root),positions=roots.map(r=>list.indexOf(r)).sort((a,b)=>a-b);
  if(positions.some((p,i)=>p<0||(i&&p!==positions[i-1]+1)))return {error:'Marque objetos vizinhos para manter a ordem do desenho.'};
  const ordered=positions.map(i=>list[i]),g=make('g',{'data-ta-name':'Novo grupo','data-ta-group':'1'});parent.insertBefore(g,ordered[0]);ordered.forEach(n=>g.append(n));return {node:g};
 }
 function ungroup(node){
  if(!isGroup(node))return {error:'Selecione um grupo para desagrupar.'};
  if(!cssOK()||!plainGroup(node))return {error:unsafe};
  const parent=node.parentElement;while(node.firstChild)parent.insertBefore(node.firstChild,node);node.remove();return {node:null};
 }
 function order(node,forward){
  if(!node)return {error:'Selecione um objeto.'};const root=rootOf(node),parent=root.parentElement,list=entries(parent).map(x=>x.root),i=list.indexOf(root),j=i+(forward?1:-1);
  if(i<0||j<0||j>=list.length)return {error:'O objeto já está no limite deste grupo.'};
  if(forward)parent.insertBefore(root,list[j].nextSibling);else parent.insertBefore(root,list[j]);return {node};
 }
 function indent(node){
  if(!node)return {error:'Selecione um objeto.'};if(!cssOK())return {error:unsafe};
  const root=rootOf(node),parent=root.parentElement,list=entries(parent),i=list.findIndex(x=>x.root===root),previous=list[i-1];
  if(!previous||!isGroup(previous.node))return {error:'O objeto precisa estar logo após um grupo para entrar nele.'};
  if(!plainGroup(previous.node))return {error:unsafe};previous.node.append(root);return {node};
 }
 function outdent(node){
  if(!node)return {error:'Selecione um objeto.'};if(!cssOK())return {error:unsafe};
  const root=rootOf(node),parent=root.parentElement;if(!isGroup(parent)||parent===svg)return {error:'Este objeto não está dentro de um grupo.'};
  if(!plainGroup(parent))return {error:unsafe};const list=entries(parent);if(list[list.length-1]?.root!==root)return {error:'Mova o objeto para o fim do grupo antes de retirá-lo.'};
  parent.parentElement.insertBefore(root,parent.nextSibling);return {node};
 }
 return {rootOf,entries,isGroup,group,ungroup,order,indent,outdent};
})();
