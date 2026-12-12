// Read-only prototype. No remote MCP, no POST, no user context, no mutation.
export function createTools(snapshot, offerings) {
 const rows=snapshot.publications, by=new Map(rows.map(p=>[p.id,p]));
 const unknown=id=>({status:"not_found",id,scope:"Published portfolio only"});
 const bounded=s=>typeof s==="string"&&s.length<=240;
 return [
 {name:"find_publications",description:"Filter published works by optional industry, type and literal words across approved titles, summaries and abstracts. No semantic ranking.",inputSchema:{type:"object",properties:{query:{type:"string",maxLength:240},industry:{type:"string",maxLength:240},type:{type:"string",enum:["institutional_report","technical_paper","article","essay"]}},additionalProperties:false},execute:({query="",industry="",type=""}={})=>{
  if(![query,industry,type].every(bounded)||type&&!["institutional_report","technical_paper","article","essay"].includes(type))throw Error("Invalid filter");
  const words=query.toLowerCase().trim().split(/\s+/).filter(Boolean);
  return rows.filter(p=>(!industry||p.industries.includes(industry))&&(!type||p.type===type)&&words.every(w=>[p.title,p.summary,p.abstract||"",...p.themes,...p.industries].join(" ").toLowerCase().includes(w))).map(p=>({id:p.id,title:p.title,type:p.type,publication_date:p.publication_date,summary:p.summary,canonical_url:p.canonical_url}));
 }},
 {name:"get_publication",description:"Return a published work's exact metadata and all represented edition identities. Unknown ID returns not_found.",inputSchema:{type:"object",properties:{id:{type:"string",maxLength:240}},required:["id"],additionalProperties:false},execute:({id}={})=>{if(!bounded(id))throw Error("Invalid ID");return by.get(id)||unknown(id)}},
 {name:"get_related_publications",description:"Return explicit typed relationships (direction retained) and shared investigation membership. Not independent corroboration.",inputSchema:{type:"object",properties:{id:{type:"string",maxLength:240}},required:["id"],additionalProperties:false},execute:({id}={})=>{if(!bounded(id))throw Error("Invalid ID");const p=by.get(id);if(!p)return unknown(id);return {relationships:snapshot.relationships.filter(r=>r.from===id||r.to===id),shared_investigations:rows.filter(q=>q.id!==id&&q.investigations.some(x=>p.investigations.includes(x))).map(q=>({id:q.id,title:q.title,canonical_url:q.canonical_url}))}}},
 {name:"list_professional_offerings",description:"Return current public offering descriptions and conditions. Does not contact or book anything.",inputSchema:{type:"object",properties:{},additionalProperties:false},execute:()=>offerings.offerings}
 ];
}
export async function registerPrototype(context, snapshot, offerings) {
 if(!context||typeof context.registerTool!=="function")return {registered:false,reason:"WebMCP unavailable"};
 for(const t of createTools(snapshot,offerings)){
  await context.registerTool({...t,execute:async input=>({content:[{type:"text",text:JSON.stringify(t.execute(input))}]})});
 }
 return {registered:true};
}
