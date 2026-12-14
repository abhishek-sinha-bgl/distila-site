(() => {
 const cards=[...document.querySelectorAll('.network-profile')],size=8;
 if(cards.length<=size)return;
 const $=id=>document.getElementById(id),q=$('network-query'),exp=$('network-experience'),interest=$('network-interest');
 const values=(c,k)=>JSON.parse(c.dataset[k]), lower=s=>s.toLocaleLowerCase();
 for(const [el,key] of [[exp,'experience'],[interest,'interests']]){
  [...new Set(cards.flatMap(c=>values(c,key)))].sort((a,b)=>a.localeCompare(b)).forEach(v=>el.add(new Option(v,v)));
  el.disabled=el.options.length===1;
 }
 let page=0;
 function show(){
  const term=lower(q.value.trim()), matches=cards.filter(c=>(!term||lower([c.dataset.name,...values(c,'experience'),...values(c,'interests')].join(' ')).includes(term))&&(!exp.value||values(c,'experience').includes(exp.value))&&(!interest.value||values(c,'interests').includes(interest.value)));
  const pages=Math.ceil(matches.length/size);page=Math.min(page,Math.max(0,pages-1));
  const shown=new Set(matches.slice(page*size,(page+1)*size));cards.forEach(c=>c.hidden=!shown.has(c));
  $('network-count').textContent=matches.length+' of '+cards.length+' collaborators'+(matches.length?'':' — no matching profiles');
  $('network-pages').hidden=pages<=1;$('network-page').textContent='Page '+(page+1)+' of '+pages;
  $('network-prev').disabled=page===0;$('network-next').disabled=page+1>=pages;
 }
 function reset(){page=0;show()}
 q.addEventListener('input',reset);exp.addEventListener('change',reset);interest.addEventListener('change',reset);
 $('network-clear').addEventListener('click',()=>{q.value=exp.value=interest.value='';reset();q.focus()});
 function go(delta){page+=delta;show();$('network-profiles').focus();$('network-profiles').scrollIntoView({block:'start'})}
 $('network-prev').addEventListener('click',()=>go(-1));$('network-next').addEventListener('click',()=>go(1));
 $('network-controls').hidden=false;show();
})();
