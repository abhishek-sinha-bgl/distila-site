import assert from "node:assert/strict";
import {validateInstitutionalArtifacts,publicInstitutionalArtifacts,renderChoices,projectExpressionPage,projectExpressionMetadata,reportArtifact} from "./publication-expressions.mjs";
const base="insights/research/fixture-expression/",canon="https://epistamate.com/"+base;
const make=(id,path,standing,role,title)=>({id,path:base+path,standing,role,title,manifest:"docs/fixture.json",key:id,manifest_revision:"0".repeat(40)});
const report=make("r","report.pdf","current","report"),brief=make("b","executive-research-brief.pdf","current","executive_research_brief","Fixture executive expression"),prior=make("old","report-edition-1.0.pdf","archived","report");
const w={id:"fixture-expression",type:"institutional_report",standing:"published",date:"2000-01-01",canonical_url:canon,editions:[{id:"v12",label:"1.2",date:"2000-02-01",artifacts:[brief,report]},{id:"v10",label:"1.0",date:"2000-01-01",artifacts:[prior]}]};
const clone=()=>JSON.parse(JSON.stringify(w));const m=()=>({pages:5});
assert.equal(reportArtifact(w).id,"r");assert.equal(publicInstitutionalArtifacts({publications:[w]}).length,3);
assert.equal(publicInstitutionalArtifacts({publications:[{...w,standing:"private"}]}).length,0);
const html=renderChoices(w,m);for(const s of ["Read complete report","Read executive research brief","Earlier published editions","report-edition-1.0.pdf","First published","2000-02-01"])assert(html.includes(s),s);
const page='<div class="publication-actions" aria-label="Full report actions"><a href="report.pdf">Read</a></div>';
const next=projectExpressionPage(w,page,m);assert.equal(projectExpressionPage(w,next,m),next);
const legacy={...w,editions:[{...w.editions[0],artifacts:[report]}]};assert.equal(projectExpressionPage(legacy,page,m),page);
const note=clone();note.editions[0].artifacts[0].role="executive_discussion_note";assert(renderChoices(note,m).includes("Read executive discussion note"));
for(const mutate of [x=>x.editions[0].artifacts.push({...report,id:"dup"}),x=>x.editions[0].artifacts[0].role="unknown",x=>x.editions[0].artifacts[0].title="",x=>x.editions[1].artifacts[0].path=base+"report.pdf",x=>x.editions[1].artifacts[0].standing="current",x=>x.editions[0].artifacts[0].path="private/note.pdf",x=>x.editions[0].artifacts[0].standing="archived"]){const f=clone();mutate(f);assert.throws(()=>validateInstitutionalArtifacts(f));}
console.log("PASS current report and executive roles, historical archive, labels, projection idempotence, legacy page unchanged, private and unsafe exclusions");

const authors={a:{name:"Fixture Author A"},b:{name:"Fixture Author B"}};
const joint={...w,title:"Fixture report",authors:["a","b"]};
const node={"@type":"Report","@id":canon+"#report",name:joint.title,author:[{"@type":"Person",name:authors.a.name},{"@type":"Person",name:authors.b.name}],datePublished:w.date,dateModified:w.editions[0].date,version:"1.2",numberOfPages:5,encoding:{contentUrl:"https://epistamate.com/"+report.path}};
const shell='<head><script type="application/ld+json">'+JSON.stringify({"@context":"https://schema.org","@graph":[node]})+'</script></head>';
const linked=projectExpressionMetadata(joint,shell,m,authors);
assert.equal(projectExpressionMetadata(joint,linked,m,authors),linked);
assert(linked.includes("executive-research-brief.pdf")&&linked.includes("report-edition-1.0.pdf")&&linked.includes("Fixture Author B"));
assert.throws(()=>projectExpressionMetadata({...joint,authors:["b","a"]},shell,m,authors));
assert.throws(()=>projectExpressionMetadata(joint,shell.replace("2000-02-01","2000-03-01"),m,authors));
console.log("PASS joint-author order, separate revision date, independently identified expression metadata and idempotence");
