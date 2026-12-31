import fs from "node:fs";
import path from "node:path";
import {fileURLToPath} from "node:url";
import crypto from "node:crypto";
import {institutionalNavigation} from "./institutional-navigation.mjs";
import {isPublic,publicInstitutionalArtifacts} from "./publication-expressions.mjs";
import {reportsOf} from "./publication-discovery.mjs";
import {projectExplorerSources,explorerGuides,projectExplorerPublication,projectExplorerSitemap} from "./research-explorer-discovery.mjs";
const root=path.resolve(path.dirname(fileURLToPath(import.meta.url)),".."), out=path.join(root,"public-build");
const read=p=>JSON.parse(fs.readFileSync(path.join(root,p),"utf8"));
const p=read("data/public-boundary.json"), registry=read("data/publications.json"), approved=new Set();
// Check managed discovery projections before serving approved standalone bytes.
projectExplorerSources(root,registry,p,{check:true});
const guides=explorerGuides(root), sitemap=fs.readFileSync(path.join(root,"sitemap.xml"),"utf8");
if(projectExplorerSitemap(sitemap,guides)!==sitemap)throw Error("Stale Explorer sitemap projection");
for(const work of registry.publications){
 if(!Object.keys(guides).some(slug=>work.canonical_url==="https://epistamate.com/insights/research/"+slug+"/"))continue;
 const actual=fs.readFileSync(path.join(root,work.source.path),"utf8");
 if(projectExplorerPublication(work,actual,guides)!==actual)throw Error("Stale publication guide "+work.id);
}

function add(rel){
 if(typeof rel!=="string"||rel.startsWith("/")||rel.includes("\\")||rel.split("/").some(x=>!x||x==="."||x===".."||x.startsWith(".")))throw Error("Unsafe public path");
 const src=path.join(root,rel), st=fs.lstatSync(src);
 if(!st.isFile()||st.isSymbolicLink()||fs.realpathSync(src)!==src)throw Error("Invalid public file "+rel);
 approved.add(rel);
}
const hash=f=>crypto.createHash("sha256").update(fs.readFileSync(path.join(root,f))).digest("hex");
for(const k of ["root_pages","root_assets","generated_pages","shared_assets"])for(const f of p[k])add(f);
// Standalone research companions are explicitly pinned; no navigation or analytics injection.
const standalone=new Set();
for(const e of p.research_explorers||[]){
 if(!/^insights\/research\/[^/]+\/explorer\.html$/.test(e.path)||!/^[0-9a-f]{64}$/.test(e.sha256)||standalone.has(e.path)||approved.has(e.path))throw Error("Invalid standalone research explorer");
 if(hash(e.path)!==e.sha256)throw Error("Unapproved Explorer bytes "+e.path);
 standalone.add(e.path);add(e.path);
}
// Sharing artwork is separately approved and pinned; no unrelated assets are included.
for(const e of p.research_explorer_images||[]){
 if(!/^insights\/research\/[^/]+\/explorer-sharing\.jpg$/.test(e.path)||!/^[0-9a-f]{64}$/.test(e.sha256)||approved.has(e.path)||!standalone.has(e.path.replace(/explorer-sharing\.jpg$/,"explorer.html")))throw Error("Invalid Explorer sharing image");
 if(hash(e.path)!==e.sha256)throw Error("Unapproved Explorer sharing image bytes "+e.path);
 add(e.path);
}
function images(dir){for(const e of fs.readdirSync(path.join(root,dir),{withFileTypes:true})){
 const f=dir+"/"+e.name;if(e.isSymbolicLink())throw Error("Symlink "+f);
 if(e.isDirectory())images(f);else if(/\.(?:jpe?g|png|webp|svg|gif|avif|ico)$/i.test(f))add(f);else throw Error("Non-image in public artwork root "+f);
}}
for(const dir of p.asset_roots)images(dir);
if(registry.publications.some(w=>w.pending_release)&&(process.env.EPISTAMATE_PRIVATE_PREVIEW!=="1"||process.env.VERCEL_ENV==="production"))throw Error("Unassigned publication release dates: private preview only");
publicInstitutionalArtifacts(registry); // fail closed on roles and public PDF paths
for(const work of registry.publications){
 if(work.standing!=="published")continue;
 if(!work.source.repository){
   if(!/^insights\/(?:research|articles)\/.+\.html$/.test(work.source.path))throw Error("Unexpected publication source path");
   add(work.source.path);
 }
 for(const a of work.local_aliases||[])add(a.slice(1));
 for(const e of work.editions||[])for(const a of e.artifacts||[]){
   if(!isPublic(a))continue;
   if(!/^insights\/research\/[^/]+\/[^/]+\.pdf$/.test(a.path))throw Error("Unexpected report rendition path");
   const m=read(a.manifest)[a.key];
   if(!m||m.pdf_sha256!==hash(a.path)||(m.pdf_bytes!==undefined&&m.pdf_bytes!==fs.statSync(path.join(root,a.path)).size))throw Error("Unapproved PDF bytes "+work.id);
   add(a.path);
   if(a.versioned_path){if(hash(a.versioned_path)!==m.pdf_sha256)throw Error("Unapproved fixed-edition PDF bytes "+work.id);add(a.versioned_path);}
   for(const [name,digest] of Object.entries(m.artwork||{})){
     if(!/^[^/]+\.(?:jpe?g|png|webp)$/i.test(name))throw Error("Unexpected artwork "+name);
     const f=path.posix.join(path.posix.dirname(a.path),name);
     if(hash(f)!==digest)throw Error("Unapproved artwork "+f);
     add(f);
   }
 }
}
for(const [f,m] of Object.entries(read("docs/portfolio-display-artwork.json"))){
 if(hash(f)!==m.sha256)throw Error("Display asset mismatch "+f);
 add(f);
}
if(p.public_information)for(const f of p.approved_public_information)add(f);
if(p.agent_navigation){if(!p.public_information)throw Error("Navigation requires public information");add("llms.txt");}
const functions=fs.readdirSync(path.join(root,"api")).map(x=>"api/"+x).sort();
if(JSON.stringify(functions)!==JSON.stringify([...p.runtime_functions].sort()))throw Error("Review new API source before release");
fs.rmSync(out,{recursive:true,force:true});fs.mkdirSync(out,{recursive:true});
for(const f of [...approved].sort()){const dest=path.join(out,f);fs.mkdirSync(path.dirname(dest),{recursive:true});if(f.endsWith(".html")&&!standalone.has(f)&&!/^google[0-9a-f]+\.html$/.test(f)){
 const html=institutionalNavigation(fs.readFileSync(path.join(root,f),"utf8"),f);
 const analytics='<script data-epistamate-analytics>(function(){if(!["epistamate.com","www.epistamate.com"].includes(location.hostname))return;window.va=window.va||function(){(window.vaq=window.vaq||[]).push(arguments)};const script=document.createElement("script");script.defer=true;script.src="/_vercel/insights/script.js";document.head.appendChild(script);})();</script>';
 if(!/<\/head>/i.test(html))throw Error("Missing HTML head for analytics: "+f);
 fs.writeFileSync(dest,html.replace(/<\/head>/i,analytics+"</head>"));
 }else fs.copyFileSync(path.join(root,f),dest);}
const feedPath="insights/research/latest.json";
const feed={schema_version:1,reports:reportsOf(registry).slice(0,6).map(w=>({title:w.title,url:w.canonical_url,date:w.pending_release?null:w.date,month:w.date.slice(0,7),pending:!!w.pending_release}))};
fs.writeFileSync(path.join(out,feedPath),JSON.stringify(feed,null,2)+"\n");
approved.add(feedPath);
console.log(JSON.stringify({staticFiles:approved.size,functions,publicInformation:p.public_information,agentNavigation:p.agent_navigation,output:"public-build"}));
