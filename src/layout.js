(()=>{'use strict';
const keys=document.getElementById('keys');
document.getElementById('keys-prev').addEventListener('click',()=>keys.scrollBy({left:-120,behavior:'smooth'}));
document.getElementById('keys-next').addEventListener('click',()=>keys.scrollBy({left:120,behavior:'smooth'}));
})();
