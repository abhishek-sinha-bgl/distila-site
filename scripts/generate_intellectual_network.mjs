import fs from "node:fs";
import path from "node:path";
import {fileURLToPath} from "node:url";
const root=path.resolve(path.dirname(fileURLToPath(import.meta.url)),".."),read=p=>fs.readFileSync(path.join(root,p),"utf8"), d=JSON.parse(read("data/intellectual-network.json")), boundary=JSON.parse(read("data/public-boundary.json"));
const esc=s=>String(s).replaceAll("&","&amp;").replaceAll("<","&lt;").replaceAll(">","&gt;").replaceAll('"',"&quot;").replaceAll("'","&#39;");
const string=s=>typeof s==="string"&&s.trim().length>0, strings=a=>Array.isArray(a)&&a.every(string);
const https=s=>{try{const u=new URL(s);return u.protocol==="https:"&&!u.username&&!u.password}catch{return false}};
if(d.schema_version!==1||!Array.isArray(d.collaborators))throw Error("Invalid collaborator registry");
const seen=new Set();
const cards=d.collaborators.map(c=>{
 if(!/^[a-z0-9]+(?:-[a-z0-9]+)*$/.test(c.id)||seen.has(c.id)||!string(c.name)||!string(c.headline)||!strings(c.profile)||!c.profile.length||!strings(c.experience)||!strings(c.intellectual_interests)||!Array.isArray(c.links)||!c.links.every(l=>string(l.label)&&https(l.url)))throw Error("Invalid collaborator "+c.id);
 seen.add(c.id);
 let photo="";
 if(c.photo!==null){if(!c.photo||!/^assets\/network\/[a-z0-9-]+\.(jpg|jpeg|png|webp)$/.test(c.photo.path)||!string(c.photo.alt)||!boundary.shared_assets.includes(c.photo.path))throw Error("Photo must be individually approved in distribution boundary");photo='<img src="/'+esc(c.photo.path)+'" alt="'+esc(c.photo.alt)+'" width="80" height="80" loading="lazy">'}
 return '<article class="network-profile" aria-labelledby="profile-'+c.id+'" data-name="'+esc(c.name)+'" data-experience="'+esc(JSON.stringify(c.experience))+'" data-interests="'+esc(JSON.stringify(c.intellectual_interests))+'">'+photo+'<h3 id="profile-'+c.id+'">'+esc(c.name)+'</h3><p class="network-headline">'+esc(c.headline)+'</p>'+c.profile.map(p=>'<p>'+esc(p)+'</p>').join('')+(c.intellectual_interests.length?'<p class="network-interests"><strong>Intellectual interests:</strong> '+esc(c.intellectual_interests.join(', '))+'</p>':'')+c.links.map(l=>'<a href="'+esc(l.url)+'">'+esc(l.label)+'<span class="network-link-name"> · '+esc(c.name)+'</span></a>').join(' ')+'</article>';
}).join("\n");
const home=read("index.html"),nav=home.match(/<nav\b[\s\S]*?<\/nav>/)[0],footer=home.match(/<footer\b[\s\S]*?<\/footer>/)[0];
const html=read("templates/intellectual-network.html").replace("<!-- network:nav -->",()=>nav.replace('href="/intellectual-network.html"','href="/intellectual-network.html" aria-current="page"')).replace("<!-- network:footer -->",()=>footer).replace("<!-- network:profiles -->",()=>cards);
const target="intellectual-network.html";
if(process.argv.includes("--check")){if(read(target)!==html)throw Error("Intellectual network projection stale");console.log("PASS network registry: "+d.collaborators.length+" collaborators")}else fs.writeFileSync(path.join(root,target),html);
