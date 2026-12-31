import fs from "node:fs";
import path from "node:path";
import crypto from "node:crypto";
export const explorerGuides=(root)=>JSON.parse(fs.readFileSync(path.join(root,"data/research-explorer-guides.json"),"utf8"));
const esc=s=>String(s??"").replace(/[&<>"']/g,x=>({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[x]));
const json=x=>JSON.stringify(x).replace(/</g,"\\u003c");
const assert=(ok,msg)=>{if(!ok)throw Error(msg)};
const base=slug=>"/insights/research/"+slug+"/";
const url=slug=>"https://epistamate.com"+base(slug);
const anchor=k=>"explorer-question-"+k;
const GUIDE_START="<!-- registry:explorer-guide:start -->",GUIDE_END="<!-- registry:explorer-guide:end -->";
const META_START="<!-- registry:explorer-metadata:start -->",META_END="<!-- registry:explorer-metadata:end -->";
const SHELL_START="<!-- registry:explorer-static-shell:start -->",SHELL_END="<!-- registry:explorer-static-shell:end -->";
const replaceRegion=(s,start,end,block,insert)=>{
 const a=s.indexOf(start),b=s.indexOf(end);
 assert((a<0)===(b<0),"Unpaired Explorer projection");
 if(a>=0){assert(b>a&&s.indexOf(start,a+1)<0&&s.indexOf(end,b+1)<0,"Repeated Explorer projection");return s.slice(0,a)+block+s.slice(b+end.length)}
 return insert(s,block);
};
export function validateGuides(g,registry,boundary){
 const slugs=Object.keys(g),approved=boundary.research_explorers.map(x=>x.path);
 assert(slugs.length===approved.length,"Every approved Explorer requires one intellectual guide");
 for(const slug of slugs){
  const v=g[slug];assert(approved.includes("insights/research/"+slug+"/explorer.html"),"Unapproved Explorer guide "+slug);
  assert(registry.publications.some(p=>p.canonical_url===url(slug)&&p.standing==="published"&&p.type==="institutional_report"),"Missing authoritative publication "+slug);
  assert(v.image==="insights/research/"+slug+"/explorer-sharing.jpg","Unexpected sharing image");
  const keys=v.cases.map(c=>c.key);
  assert(keys.length>0&&new Set(keys).size===keys.length&&keys.every(k=>/^[a-z0-9-]+$/.test(k)),"Invalid question anchors");
  assert(v.cases.every(c=>c.question&&c.context&&c.provenance&&c.qualification),"Incomplete guide "+slug);
 }
}
const authorNames=report=>(Array.isArray(report.author)?report.author:[report.author]).map(a=>a?.name).filter(Boolean).join(" and ");
function guide(slug,v,mode,source){
 const report=base(slug),ex=report+"explorer.html",isExplorer=mode==="explorer";
 const headings=v.cases.map(c=>'<li><a href="#'+anchor(c.key)+'">'+esc(c.question)+'</a></li>').join("");
 const cases=v.cases.map(c=>'<section class="ep-guide-case" aria-labelledby="'+anchor(c.key)+'"><h3 id="'+anchor(c.key)+'">'+esc(c.question)+'</h3><p>'+esc(c.context)+'</p><p><strong>Research basis.</strong> '+esc(c.provenance)+'</p><p><strong>Qualification.</strong> '+esc(c.qualification)+'</p>'+(isExplorer?'<p><a href="'+report+'#'+anchor(c.key)+'">Reference this question on the publication page</a></p>':'')+'</section>').join("\n");
 return '<section class="'+(isExplorer?'ep-explorer-guide':'publication-abstract ep-publication-guide')+'" id="explorer-guide" aria-labelledby="explorer-guide-title"><h2 id="explorer-guide-title">'+esc(v.title)+' — intellectual guide</h2><p><strong>'+esc(v.question)+'</strong></p><p>'+esc(v.description)+'</p><p>'+esc(v.boundary)+'</p><p><strong>Originating research.</strong> '+esc(source.name)+' · Edition '+esc(source.version)+' · '+esc(authorNames(source))+'.</p>'+
 (isExplorer?'<noscript><p><strong>Reading without JavaScript.</strong> The interactive examinations require JavaScript. The guide below remains readable and the originating research is available through the link.</p></noscript><p><a href="'+report+'">Read the authoritative research publication</a></p>':'<p>These are the professional questions in the accompanying Research Explorer. The originating publication and report remain the authoritative intellectual references. <a href="'+ex+'">Open the interactive Research Explorer</a>.</p>')+
 '<nav aria-label="Professional questions"><ol>'+headings+'</ol></nav>'+cases+'</section>';
}
function companion(slug,v,report){
 return {"@type":"CreativeWork","@id":url(slug)+"explorer.html#explorer",name:v.title+" — Research Explorer",description:v.description,url:url(slug)+"explorer.html",inLanguage:"en",genre:"Interactive research companion",datePublished:v.datePublished,dateModified:v.dateModified,image:"https://epistamate.com/"+v.image,isBasedOn:{"@id":report["@id"]},about:{"@id":report["@id"]},creditText:"Companion to "+report.name+" · Edition "+report.version+" · research by "+authorNames(report)+"."};
}
function graphOf(s){
 const m=[...s.matchAll(/<script type="application\/ld\+json">([\s\S]*?)<\/script>/g)];
 assert(m.length===1,"Expected one publication metadata graph");return {text:m[0][0],graph:JSON.parse(m[0][1])};
}
export function projectExplorerPublication(p,s,g){
 const slug=p.canonical_url.replace(/^https:\/\/epistamate\.com\/insights\/research\//,"").replace(/\/$/,""),v=g[slug];
 if(!v)return s;
 const {text,graph}=graphOf(s),id=p.canonical_url+"#report",report=graph["@graph"].find(n=>n["@id"]===id&&n["@type"]==="Report");
 assert(report,"Missing authoritative Report node "+slug);
 const work=companion(slug,v,report),link={"@id":work["@id"]};
 const existing=Array.isArray(report.subjectOf)?report.subjectOf:report.subjectOf?[report.subjectOf]:[];
 report.subjectOf=[...existing.filter(n=>n["@id"]!==work["@id"]),link];
 graph["@graph"]=[...graph["@graph"].filter(n=>n["@id"]!==work["@id"]),work];
 s=s.replace(text,()=>'<script type="application/ld+json">'+json(graph)+'</script>');
 // Place the guide after the authoritative abstract, not inside the publication hero.
 const block=GUIDE_START+"\n"+guide(slug,v,"publication",report)+"\n"+GUIDE_END;
 return replaceRegion(s,GUIDE_START,GUIDE_END,block,(s,b)=>{
  const m=s.match(/<section class="publication-abstract" aria-labelledby="abstract-title"[\s\S]*?<\/section>/);
  assert(m,"Missing accepted abstract "+slug);
  return s.replace(m[0],()=>m[0]+"\n"+b);
 });
}
const guideCSS=`<style>
.ep-explorer-guide{max-width:76ch;margin:2rem auto;padding:0 1.5rem 2rem;font:400 16px/1.6 system-ui,sans-serif;color:inherit}
.ep-explorer-guide h2{font:600 26px/1.25 system-ui,sans-serif;margin:0 0 1rem}
.ep-explorer-guide h3{font:600 19px/1.35 system-ui,sans-serif;margin:1.5rem 0 .5rem;scroll-margin-top:1rem}
.ep-explorer-guide p{margin:.65rem 0;line-height:1.6}
.ep-explorer-guide ol{padding-left:1.5rem}
.ep-explorer-guide a{color:inherit;text-decoration:underline;text-underline-offset:3px}
.ep-explorer-guide a:focus-visible,#ep-guide-dialog button:focus-visible{outline:2px solid currentColor;outline-offset:3px}
#ep-guide-dialog{width:min(860px,calc(100% - 28px));max-width:860px;height:auto;max-height:88dvh;inset:auto;margin:auto;padding:0;overflow:auto;overscroll-behavior:contain;box-sizing:border-box;color:#eef1ec;background:#12272b;border:1px solid #77908a;border-radius:12px}
#ep-guide-dialog::backdrop{background:rgba(0,0,0,.6)}
#ep-guide-dialog .ep-guide-bar{position:sticky;top:0;display:flex;align-items:center;justify-content:space-between;gap:10px;flex-wrap:wrap;padding:12px 18px;background:#12272b;border-bottom:1px solid #77908a;z-index:1;font:500 14px system-ui,sans-serif}
#ep-guide-dialog .ep-guide-bar a{color:inherit;text-decoration:underline}
.ep-guide-access{margin:.75rem 0;display:flex;align-items:center;gap:10px;flex-wrap:wrap}
.ep-guide-access button{font:500 13px/1.4 system-ui,sans-serif}
@media(max-width:600px){.ep-explorer-guide{padding:0 1rem 1.5rem}.ep-explorer-guide h2{font-size:22px}.ep-explorer-guide h3{font-size:18px}}
</style><noscript><style>html,body{display:block!important;height:auto!important;min-height:100%!important;overflow:auto!important}body>main,body>dialog,header .ep-actions{display:none!important}body>header{position:static!important}body>#explorer-guide{display:block!important;max-width:76ch;margin:2rem auto!important;padding:0 1.5rem 2rem!important}</style></noscript>`;
const guideJS=`<script data-explorer-guide>
(function(){
 const section=document.getElementById('explorer-guide'),header=document.querySelector('header');
 if(!section||!header||typeof HTMLDialogElement==='undefined')return;
 const research=header.querySelector('button[id="research"],button[id="sov-details"],button[id="ep-research"]');
 if(!research)return;
 const d=document.createElement('dialog');d.id='ep-guide-dialog';d.setAttribute('aria-labelledby','explorer-guide-title');
 const bar=document.createElement('div');bar.className='ep-guide-bar';
 const back=document.createElement('button');back.type='button';back.textContent='Return to exploration';back.addEventListener('click',()=>d.close());
 const exit=header.querySelector('.ep-exit').cloneNode(true);bar.append(back,exit);d.append(bar,section);document.body.append(d);
 d.addEventListener('close',()=>research.focus());
 function attach(){
  const native=document.querySelector('dialog[open]:not(#ep-guide-dialog)');if(!native||native.querySelector('.ep-guide-access'))return;
  const host=native.querySelector('.studio-dialog-body,article')||native;
  const row=document.createElement('div');row.className='ep-guide-access';
  const b=document.createElement('button');b.type='button';b.textContent='Read all professional questions';
  b.addEventListener('click',()=>{native.close();d.showModal();d.scrollTop=0;back.focus()});
  const link=document.createElement('a');link.href=exit.getAttribute('href')+'#explorer-guide';link.target='_blank';link.rel='noopener noreferrer';link.textContent='Question references on publication page ↗';
  row.append(b,link);host.prepend(row);
 }
 research.addEventListener('click',()=>queueMicrotask(attach));
 if(location.hash==='#explorer-guide'){d.showModal();back.focus()}
})();
</script>`;
export function projectExplorerHTML(slug,s,v,publication){
 // Generation 1 contains its accepted, self-contained metadata, guide and navigation.
 // Do not regenerate these compositions: exact bytes and every registered anchor are required.
 if(v.generation1Sha256){
  assert(/^[0-9a-f]{64}$/.test(v.generation1Sha256),"Invalid Generation 1 identity "+slug);
  assert(crypto.createHash("sha256").update(s).digest("hex")===v.generation1Sha256,"Generation 1 identity mismatch "+slug);
  const ids=[...s.matchAll(/id=["']explorer-question-([a-z0-9-]+)["']/g)].map(m=>m[1]);
  assert(ids.length===v.cases.length&&new Set(ids).size===ids.length&&v.cases.every(c=>ids.includes(c.key)),"Generation 1 anchor mismatch "+slug);
  assert(s.includes('href="'+url(slug)+'explorer.html"'),"Generation 1 canonical missing "+slug);
  return s;
 }

 const {graph}=graphOf(publication),report=graph["@graph"].find(n=>n["@type"]==="Report"&&n["@id"]===url(slug)+"#report");
 assert(report,"Missing report metadata");
 const work=companion(slug,v,report),canonical=work.url,title=v.title+" — "+report.name+" | Research Explorer";
 // Normalize the accepted Deere document's optional head/body tags without changing its native scripts.
 if(!/<head(?:\s|>)/i.test(s)){
  s=s.replace(/(<html\b[^>]*>)/i,"$1<head>");
  s=s.replace(/(<\/style>\s*)(<header\b)/i,"$1</head><body>$2");
  s=s.replace(/<\/html>\s*$/i,"</body></html>\n");
 }
 assert(/<\/head>/i.test(s)&&/<\/body>/i.test(s),"Explorer head/body normalization failed "+slug);
 s=s.replace(/<title>[\s\S]*?<\/title>/i,()=>"<title>"+esc(title)+"</title>");
 const tags=[["description",v.description],["robots","index,follow,max-image-preview:large"],["twitter:card","summary_large_image"],["twitter:title",v.title+" — Epistamate Research Explorer"],["twitter:description",v.description],["twitter:image",work.image]];
 const og=[["og:title",v.title+" — Epistamate Research Explorer"],["og:description",v.description],["og:url",canonical],["og:type","website"],["og:image",work.image],["og:image:width","1200"],["og:image:height","630"],["og:image:alt",v.title+" — "+v.question+"; illustration from the accepted Research Explorer"]];
 const meta=META_START+"\n"+tags.map(([k,val])=>'<meta name="'+k+'" content="'+esc(val)+'">').join("\n")+"\n"+og.map(([k,val])=>'<meta property="'+k+'" content="'+esc(val)+'">').join("\n")+'\n<link rel="canonical" href="'+canonical+'">\n<script type="application/ld+json">'+json({"@context":"https://schema.org","@graph":[work,{"@type":"WebPage","@id":canonical+"#page",url:canonical,name:title,mainEntity:{"@id":work["@id"]}}]})+'</script>\n'+guideCSS+"\n"+META_END;
 s=replaceRegion(s,META_START,META_END,meta,(s,b)=>s.replace(/<\/head>/i,()=>b+"\n</head>"));
 const shell=SHELL_START+"\n"+guide(slug,v,"explorer",report)+"\n"+guideJS+"\n"+SHELL_END;
 return replaceRegion(s,SHELL_START,SHELL_END,shell,(s,b)=>s.replace(/<\/body>/i,()=>b+"\n</body>"));
}
export function projectExplorerSitemap(s,g){
 const start="  <!-- registry:research-explorers:start -->\n",end="  <!-- registry:research-explorers:end -->\n";
 const block=start+Object.keys(g).sort().map(k=>"  <url><loc>"+url(k)+"explorer.html</loc><lastmod>"+g[k].dateModified+"</lastmod></url>\n").join("")+end;
 const without=replaceRegion(s,start,end,"",(s,b)=>s);
 const out=without.replace("</urlset>",()=>block+"</urlset>");
 const urls=[...out.matchAll(/<loc>([^<]+)<\/loc>/g)].map(x=>x[1]);
 assert(new Set(urls).size===urls.length,"Duplicate sitemap URL after Explorer projection");
 return out;
}
export function projectExplorerSources(root,registry,boundary,{check=false}={}){
 const g=explorerGuides(root);validateGuides(g,registry,boundary);
 for(const [slug,v] of Object.entries(g)){
  const rel="insights/research/"+slug+"/explorer.html",p=path.join(root,rel),s=fs.readFileSync(p,"utf8"),publication=fs.readFileSync(path.join(root,"insights/research/"+slug+"/index.html"),"utf8");
  const expected=projectExplorerHTML(slug,s,v,publication);
  if(check)assert(s===expected,"Stale standalone Explorer projection "+slug);
  else fs.writeFileSync(p,expected);
 }
}
