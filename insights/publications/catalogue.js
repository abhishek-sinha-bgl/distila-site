(()=>{
"use strict";
const form=document.getElementById("catalogue-controls"),cards=[...document.querySelectorAll(".catalogue-record")],count=document.getElementById("catalogue-count"),empty=document.getElementById("catalogue-empty");
if(!form||!cards.length)return;
const fields=["q","type","industry","theme","enterprise","scope","investigation"].filter(k=>form.elements.namedItem(k));
const el=k=>form.elements.namedItem(k),val=k=>el(k)?.value||"",parts=(card,key)=>(card.dataset[key]||"").split("|").filter(Boolean);
const more=document.getElementById("catalogue-more"),active=document.getElementById("catalogue-active-filters"),actions=document.getElementById("catalogue-actions");
// Collapse supplementary controls initially on narrow screens; never reopen or move focus during search.
if(matchMedia("(max-width:700px)").matches)more.open=false;
const params=new URLSearchParams(location.search);
for(const k of fields){const e=el(k),v=params.get(k);if(v!==null){if(e.tagName==="SELECT"&&![...e.options].some(o=>o.value===v))continue;e.value=v}}
const title=document.getElementById("catalogue-title"),intro=document.getElementById("catalogue-intro"),kicker=document.getElementById("catalogue-kicker"),context=document.getElementById("catalogue-context"),related=document.getElementById("catalogue-related"),scopeField=document.getElementById("catalogue-scope-field"),invField=document.getElementById("catalogue-investigation-field"),main=form.closest("main");
function apply(changed){
 const research=val("type")==="institutional_report";
 if(changed==="industry"&&val("industry"))el("scope").value="";
 if(changed==="scope"&&val("scope"))el("industry").value="";
 if(!research){el("scope").value="";el("investigation").value=""}
 if(val("industry")&&val("scope"))el("scope").value="";
 const scope=val("scope"),industry=val("industry");
 scopeField.hidden=!research;
 const eligible=cards.filter(c=>c.dataset.type==="institutional_report"&&(!industry||parts(c,"industries").includes(industry))&&(!scope||!parts(c,"industries").length));
 const ids=new Set(eligible.flatMap(c=>parts(c,"investigations")));
 for(const option of el("investigation").options)if(option.value)option.hidden=!ids.has(option.value);
 if(!ids.has(val("investigation")))el("investigation").value="";
 invField.hidden=!research||ids.size<2;
 const words=val("q").toLowerCase().trim().split(/\s+/);
 let n=0;
 for(const card of cards){
  const yes=(!val("type")||card.dataset.type===val("type"))&&(!industry||parts(card,"industries").includes(industry))&&(!scope||(card.dataset.type==="institutional_report"&&!parts(card,"industries").length))&&(!val("investigation")||parts(card,"investigations").includes(val("investigation")))&&(!val("theme")||parts(card,"themes").includes(val("theme")))&&(!val("enterprise")||parts(card,"enterprises").includes(val("enterprise")))&&words.every(w=>card.dataset.search.includes(w));
  card.hidden=!yes;if(yes)n++;
 }
 main.classList.toggle("research-collection",research);
 kicker.textContent=research?"EPISTEMATE · RESEARCH":"EPISTEMATE · PUBLICATIONS";
 title.textContent=research?(industry?industry+" research":scope?"Enterprise research":"Institutional research reports"):"Explore the publications.";
 intro.textContent=research?(industry?"Published institutional research associated with "+industry+".":scope?"Research currently not associated with a specific industry.":"Explore the complete published institutional research collection."):"Search independent research, articles, individual perspectives and technical papers.";
 context.hidden=!research;
 related.href="/insights/publications/"+(industry?"?industry="+encodeURIComponent(industry):"");
 related.textContent=industry?"Explore all "+industry+" publications →":"Explore all publications →";
 const resultCount=research?n+" of "+eligible.length+" report"+(eligible.length===1?"":"s"):n+" of "+cards.length+" publications";
 // Avoid repeating identical announcements during input/change events.
 if(count.textContent!==resultCount)count.textContent=resultCount;
 const activeCount=fields.filter(k=>k!=="q"&&k!=="type"&&val(k)).length;
 const activeLabel=activeCount?" ("+activeCount+" active)":"";
 if(active.textContent!==activeLabel)active.textContent=activeLabel;
 empty.hidden=n!==0;
 try{const p=new URLSearchParams(location.search);for(const k of fields){if(val(k))p.set(k,val(k));else p.delete(k)}history.replaceState(null,"",location.pathname+(p.size?"?"+p.toString():"")+location.hash)}catch{}
}
form.addEventListener("input",e=>apply(e.target.name));form.addEventListener("change",e=>apply(e.target.name));
form.addEventListener("submit",e=>{e.preventDefault();apply()});
form.addEventListener("reset",()=>setTimeout(apply,0));
apply();form.hidden=false;actions.hidden=false;form.dataset.ready="true";
})();
