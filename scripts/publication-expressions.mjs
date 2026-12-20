// Institutional report artifact roles, public version paths and complementary expression projection.
// Absence of role retains legacy complete-report semantics.
export const role=a=>a.role||"report";
export const isPublic=a=>["current","archived"].includes(a.standing);
export const labels=Object.freeze({report:"Complete research report",executive_research_brief:"Executive research brief",executive_discussion_note:"Executive discussion note",executive_research_note:"Executive research note"});
export const reportArtifact=p=>p.editions?.[0]?.artifacts?.find(a=>a.standing==="current"&&role(a)==="report");
const assert=(ok,m)=>{if(!ok)throw Error(m)};
const escape=s=>String(s??"").replace(/[&<>"']/g,x=>({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[x]));
export function validateInstitutionalArtifacts(p){
 if(p.type!=="institutional_report")return;
 const seen=new Set(),editions=p.editions||[];
 assert(editions.length&&reportArtifact(p),"Missing current complete report: "+p.id);
 for(const [i,e] of editions.entries()){
  const current=(e.artifacts||[]).filter(a=>a.standing==="current"),archived=(e.artifacts||[]).filter(a=>a.standing==="archived");
  if(current.some(a=>role(a)!=="report")||archived.length)assert(/^\d{4}-\d{2}-\d{2}$/.test(e.date||"")||(i===0&&p.pending_release&&e.date===null&&process.env.EPISTAMATE_PRIVATE_PREVIEW==="1"),"Accepted edition release date required: "+p.id);
  assert(i===0?current.filter(a=>role(a)==="report").length===1&&archived.length===0:current.length===0,"Current report must belong to latest edition: "+p.id);
  assert(current.filter(a=>role(a)!=="report").length<=1,"Only one complementary executive expression per edition: "+p.id);
  assert(archived.filter(a=>role(a)==="report").length<=1&&archived.filter(a=>role(a)!=="report").length<=1,"Duplicate historical expression: "+p.id);
  for(const a of e.artifacts||[]){
   assert(Object.hasOwn(labels,role(a)),"Unknown artifact role: "+p.id);
   if(role(a)!=="report")assert(typeof a.title==="string"&&a.title.trim(),"Executive expression requires accepted title: "+p.id);
   if(!isPublic(a))continue;
   assert(/^insights\/research\/[a-z0-9-]+\/[a-zA-Z0-9._-]+\.pdf$/.test(a.path)&&p.canonical_url==="https://epistamate.com/"+a.path.slice(0,a.path.lastIndexOf("/")+1),"Unexpected institutional PDF path: "+p.id);
   assert(!seen.has(a.path),"Duplicate public PDF path: "+p.id);seen.add(a.path);
   if(a.versioned_path){
    assert(role(a)==="report" && /^\d+\.\d+$/.test(e.label) && a.versioned_path===a.path.slice(0,a.path.lastIndexOf("/")+1)+"editions/"+e.label+"/report.pdf","Invalid fixed-edition PDF path: "+p.id);
    assert(!seen.has(a.versioned_path),"Duplicate fixed-edition PDF path: "+p.id);seen.add(a.versioned_path);
   }
   if(a.standing==="archived"){
    assert(i>0&&e.date&&e.label,"Archived PDF must belong to an earlier dated edition: "+p.id);
    assert(a.path.endsWith("-edition-"+e.label+".pdf"),"Archived PDF must have edition-specific path: "+p.id);
   }
  }
 }
}
export function publicInstitutionalArtifacts(d){
 const seen=new Set(),out=[];
 for(const p of d.publications){
  if(p.standing!=="published"||p.type!=="institutional_report"||!p.canonical_url.startsWith("https://epistamate.com/"))continue;
  validateInstitutionalArtifacts(p);
  for(const e of p.editions)for(const a of e.artifacts||[])if(isPublic(a)){
   assert(!seen.has(a.path),"Duplicate institutional PDF URL");seen.add(a.path);out.push({work:p,edition:e,artifact:a});
   if(a.versioned_path){assert(!seen.has(a.versioned_path),"Duplicate fixed-edition PDF URL");seen.add(a.versioned_path);out.push({work:p,edition:e,artifact:{...a,path:a.versioned_path}});}
  }
 }
 return out;
}
export function hasExpressions(p){return p.type==="institutional_report"&&(p.editions||[]).some(e=>(e.artifacts||[]).some(a=>isPublic(a)&&(role(a)!=="report"||a.standing==="archived")))}
export function renderChoices(p,manifest){
 validateInstitutionalArtifacts(p);
 const current=p.editions[0],report=reportArtifact(p),executive=current.artifacts.find(a=>a.standing==="current"&&role(a)!=="report");
 const metadata=a=>{const m=manifest(a);assert(m&&Number.isInteger(m.pages)&&m.pages>0,"Missing approved expression page count: "+a.id);return m.pages};
 const card=(a,full)=>'<div class="publication-expression"><h3>'+escape(labels[role(a)])+'</h3>'+(full?'':'<p class="publication-meta">'+escape(a.title)+'</p>')+'<div class="publication-actions"><a class="publication-button primary" href="/'+escape(a.path)+'"'+(full?' id="read-pdf"':'')+'>'+ (full?'Read complete report':'Read '+escape(labels[role(a)].toLowerCase()))+'</a><a class="publication-button secondary" href="/'+escape(a.path)+'" download'+(full?' id="download-pdf"':'')+'>Download PDF</a><span class="publication-file-note">'+metadata(a)+' pages · PDF</span></div></div>';
 const archives=p.editions.slice(1).flatMap(e=>(e.artifacts||[]).filter(a=>a.standing==="archived").map(a=>'<li><a href="/'+escape(a.path)+'">Edition '+escape(e.label)+' · '+escape(labels[role(a)])+'</a> · '+escape(e.date)+'</li>'));
 const dates=p.editions.length>1?'<p class="publication-meta">First published <time datetime="'+escape(p.date)+'">'+escape(p.date)+'</time> · Edition '+escape(current.label)+(p.pending_release?' · revision release date pending</p>':' released <time datetime="'+escape(current.date)+'">'+escape(current.date)+'</time></p>'):'';
 return '<section class="publication-expression-options" aria-label="Publication formats"><h2>Read the research</h2>'+dates+(executive?'<p class="publication-note">Choose either professional expression. The executive expression is independently composed from the same research foundation.</p>'+card(executive,false):'')+card(report,true)+(archives.length?'<details class="publication-edition-history"><summary>Earlier published editions</summary><ul>'+archives.join("")+'</ul></details>':'')+'</section>';
}
export function projectExpressionPage(p,html,manifest){
 if(!hasExpressions(p))return html;
 const start="<!-- registry:publication-expressions:start -->",end="<!-- registry:publication-expressions:end -->";
 const block=start+"\n"+renderChoices(p,manifest)+"\n"+end;
 if(html.includes(start)){
  assert(html.split(start).length===2&&html.split(end).length===2&&html.indexOf(end)>html.indexOf(start),"Invalid publication expression slot: "+p.id);
  return html.slice(0,html.indexOf(start))+block+html.slice(html.indexOf(end)+end.length);
 }
 const old=/<div class="publication-actions" aria-label="Full report actions">[\s\S]*?<\/div>/g;
 const matches=[...html.matchAll(old)];assert(matches.length===1,"Missing unambiguous publication action slot: "+p.id);
 return html.replace(old,()=>block);
}

// Preserve the accepted primary Report node; generate linked expression nodes in its graph.
export function projectExpressionMetadata(p,html,manifest,people){
 if(!hasExpressions(p))return html;
 const pattern=/<script type="application\/ld\+json">([\s\S]*?)<\/script>/g;
 const matches=[...html.matchAll(pattern)];assert(matches.length===1,"Expected one accepted publication metadata graph: "+p.id);
 const graph=JSON.parse(matches[0][1]),nodes=graph["@graph"];
 assert(Array.isArray(nodes),"Expected accepted publication graph: "+p.id);
 const main=nodes.filter(n=>n["@type"]==="Report"&&n["@id"]===p.canonical_url+"#report");
 assert(main.length===1,"Accepted report metadata missing: "+p.id);
 const n=main[0],e=p.editions[0],r=reportArtifact(p),names=(Array.isArray(n.author)?n.author:[n.author]).map(a=>a?.name),approved=p.authors.map(id=>people[id]?.name);
 assert(approved.every(Boolean)&&JSON.stringify(names)===JSON.stringify(approved),"Report author order differs from registry: "+p.id);
 assert(n.name===p.title&&(p.pending_release==="first_publication"?n.datePublished==null:n.datePublished===p.date)&&n.version===e.label&&n.encoding?.contentUrl==="https://epistamate.com/"+r.path&&n.numberOfPages===manifest(r).pages,"Report metadata differs from accepted work/edition: "+p.id);
 if(p.editions.length>1)assert((p.pending_release?n.dateModified==null:n.dateModified===e.date),"Actual revision date must be separate: "+p.id);
 const extra=p.editions.flatMap((ed,i)=>(ed.artifacts||[]).filter(a=>isPublic(a)&&(role(a)!=="report"||i>0)).map(a=>{
  const url="https://epistamate.com/"+a.path,record=manifest(a);assert(record&&record.pages>0,"Missing expression assurance record: "+a.id);
  const authors=(a.authors||p.authors).map(id=>{assert(people[id]?.name,"Unknown expression author: "+id);return {"@type":"Person",name:people[id].name,...(people[id].orcid?{sameAs:[people[id].orcid],identifier:people[id].orcid}:{})}});
  return {"@type":"CreativeWork","@id":url+"#expression",name:a.title||p.title,description:labels[role(a)],url,author:authors,version:ed.label,...(a.date||ed.date?{datePublished:a.date||ed.date}:{}),isPartOf:{"@id":n["@id"]},...(a.standing==="archived"?{isVersionOf:{"@id":n["@id"]}}:{}),encoding:{"@type":"MediaObject",contentUrl:url,encodingFormat:"application/pdf"},...(a.license?{license:a.license}:{})};
 }));
 const managed=x=>typeof x?.["@id"]==="string"&&x["@id"].startsWith(p.canonical_url)&&x["@id"].endsWith(".pdf#expression");
 n.hasPart=[...(Array.isArray(n.hasPart)?n.hasPart:n.hasPart?[n.hasPart]:[]).filter(x=>!managed(x)),...extra.map(x=>({"@id":x["@id"]}))];
 const page=x=>x?.["@id"]===p.canonical_url+"#page"&&x?.["@type"]==="WebPage";
 graph["@graph"]=[...nodes.filter(x=>!managed(x)&&!page(x)),...extra,...nodes.filter(page)];
 return html.replace(matches[0][0],()=>'<script type="application/ld+json">'+JSON.stringify(graph).replace(/</g,"\\u003c")+'</script>');
}
