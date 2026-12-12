import assert from "node:assert/strict";
globalThis.fetch=()=>{throw Error("Network forbidden in method guard exercise");};
for(const f of ["research","verdict"]){
 const {default:handler}=await import("../api/"+f+".js");
 for(const method of ["GET","HEAD","OPTIONS"]){
  const headers={};const res={code:0,setHeader(k,v){headers[k]=v},status(n){this.code=n;return this},json(){return this},end(){return this}};
  await handler({method,headers:{origin:"https://epistamate.com"}},res);
  assert.equal(res.code,method==="OPTIONS"?200:405);
  assert.equal(headers["Access-Control-Allow-Origin"],"https://epistamate.com");
 }
}
console.log("PASS six actual local non-POST method guards; no external network or model invocation");
