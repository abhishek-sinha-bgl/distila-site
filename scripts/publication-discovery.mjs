// Shared projections. Work date, never edition or artifact date, governs recency.
import fs from "node:fs";
import path from "node:path";
import {reportArtifact} from "./publication-expressions.mjs";
export function sortP(items){return [...items].sort((a,b)=>b.date.slice(0,7).localeCompare(a.date.slice(0,7))||(Number(b.pending_release==="first_publication")-Number(a.pending_release==="first_publication"))||b.date.localeCompare(a.date)||a.title.localeCompare(b.title)||a.id.localeCompare(b.id))}
export function reportsOf(d){return sortP(d.publications.filter(p=>p.standing==="published"&&p.type==="institutional_report"))}
export function reportIndustries(reports){return [...new Set(reports.flatMap(p=>p.industries))].sort((a,b)=>a.localeCompare(b)).map(name=>({name,count:reports.filter(p=>p.industries.includes(name)).length}))}
// Provisional discovery rule, not a permanent semantic classification.
export function enterpriseReports(reports){return reports.filter(p=>p.industries.length===0)}
export function reportLink(industry,scope){return "/insights/publications/?type=institutional_report"+(industry?"&industry="+encodeURIComponent(industry):"")+(scope?"&scope="+encodeURIComponent(scope):"")}
export function coverInfo(p,root){
 const artifact=reportArtifact(p);
 if(!artifact)throw Error("Missing current report artifact: "+p.id);
 const folder=path.posix.dirname(artifact.path);
 // Optional website-only portfolio presentation; the approved cover.jpg remains the original artifact.
 const display=path.posix.join(folder,"portfolio-cover.jpg");
 const relative=p.website_presentation?.artwork|| (fs.existsSync(path.join(root,display))?display:path.posix.join(folder,"cover.jpg"));
 if(p.website_presentation&&(relative!==display||p.website_presentation.publication_month!==p.date.slice(0,7)))throw Error("Invalid report presentation record: "+p.id);
 const b=fs.readFileSync(path.join(root,relative));
 if(b.readUInt16BE(0)!==0xffd8)throw Error("Expected approved JPEG cover: "+relative);
 for(let i=2;i<b.length;){
  if(b[i++]!==0xff)throw Error("Invalid JPEG segment: "+relative);
  while(b[i]===0xff)i++;
  const marker=b[i++];
  if(marker===0xd9||marker===0xda)break;
  if(marker===0x01||(marker>=0xd0&&marker<=0xd7))continue;
  const length=b.readUInt16BE(i);
  if(length<2||i+length>b.length)throw Error("Invalid JPEG length: "+relative);
  if([0xc0,0xc1,0xc2,0xc3,0xc5,0xc6,0xc7,0xc9,0xca,0xcb,0xcd,0xce,0xcf].includes(marker)){
   const height=b.readUInt16BE(i+3),width=b.readUInt16BE(i+5);
   if(!width||!height)throw Error("Invalid JPEG dimensions: "+relative);
   return {src:"/"+relative,width,height};
  }
  i+=length;
 }
 throw Error("No JPEG frame: "+relative);
}
