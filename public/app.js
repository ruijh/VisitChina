(() => {
const search = document.getElementById('province-search');
const cards = [...document.querySelectorAll('.province')];
const total = document.querySelector('.total');
const pending = id => { const c=document.getElementById(id); if(!c||!c.classList.contains('is-published')) return false; return true; };
let region='全部';
function filter(){const terms=search.value.toLocaleLowerCase('zh-CN').trim().split(/\s+/).filter(Boolean);let n=0;for(const c of cards){const text=(c.dataset.name+' '+c.dataset.region+' '+c.textContent).toLocaleLowerCase('zh-CN');c.hidden=(region!=='全部'&&region!==c.dataset.region)||!terms.every(t=>text.includes(t));if(!c.hidden)n++;}total.textContent=n+' 个目的地';document.getElementById('no-results').hidden=n>0;document.getElementById('no-results').id='no-results';}
document.querySelectorAll('.filter').forEach(b=>b.addEventListener('click',()=>{region=b.dataset.region;document.querySelectorAll('.filter').forEach(x=>x.setAttribute('aria-pressed',String(x===b)));filter();}));
search.addEventListener('input',filter);
document.addEventListener('click',e=>{const a=e.target.closest('.province.pending a');if(a)e.preventDefault();});
})();