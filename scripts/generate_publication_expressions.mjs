import fs from "node:fs";
import path from "node:path";
import {fileURLToPath} from "node:url";
import {hasExpressions,projectExpressionPage,projectExpressionMetadata,publicInstitutionalArtifacts} from "./publication-expressions.mjs";
const root=path.resolve(path.dirname(fileURLToPath(import.meta.url)),".."),read=p=>fs.readFileSync(path.join(root,p),"utf8");
const d=JSON.parse(read("data/publications.json"));
publicInstitutionalArtifacts(d);
const manifest=a=>JSON.parse(read(a.manifest))[a.key];
let count=0;
for(const p of d.publications){
 if(p.standing!=="published"||!hasExpressions(p))continue;
 const actual=read(p.source.path),expected=projectExpressionMetadata(p,projectExpressionPage(p,actual,manifest),manifest,d.people);
 if(process.argv.includes("--check")){if(actual!==expected)throw Error("Publication expression projection stale: "+p.id)}
 else fs.writeFileSync(path.join(root,p.source.path),expected);
 count++;
}
console.log("PASS publication expression projections: "+count+" live works (zero permitted before package integration)");
