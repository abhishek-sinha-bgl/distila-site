// Institutional navigation projection; preserve publication content and metadata.
const links=[["/commissioned-research.html","Commissioned Research"],["/insights/research/","Research"],["/insights/","Insights"],["/intellectual-network.html","Our Network"],["/possibilities.html","Possibilities"],["/about.html","About"]];
export function institutionalNavigation(html,path){
 const active=path==="index.html"?null:path.startsWith("insights/research/")?"/insights/research/":path.startsWith("insights/")?"/insights/":"/"+path;
 return html.replace(/(<(div|nav)\b[^>]*\bclass="nav-links"[^>]*>)[\s\S]*?<\/\2>/g,(_,opening,tag)=>opening+links.map(([u,t])=>'<a href="'+u+'"'+(u===active?' aria-current="page"':'')+'>'+t+'</a>').join('')+'</'+tag+'>');
}
