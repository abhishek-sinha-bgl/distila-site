// Candidate server-side validation and transport contract. Not a public function.
// No provider, credentials, persistence, logging, or network connection.
const limits={name:100,email:254,organisation:160,role:160,question:2500,timing:250};
const allowed=new Set([...Object.keys(limits),"website","requestId"]);
export function validateEnquiry(body){
 if(!body||typeof body!=="object"||Array.isArray(body)||Object.keys(body).some(k=>!allowed.has(k)))return {ok:false,error:"Invalid enquiry."};
 if(typeof body.website!=="string"||body.website!=="")return {ok:false,error:"Invalid enquiry."};
 let result={};for(const [k,max] of Object.entries(limits)){
  let v=body[k]??"";if(typeof v!=="string"||v.length>max||/[\u0000-\u0008\u000b\u000c\u000e-\u001f\u007f]/.test(v))return {ok:false,error:"Please check the enquiry fields."};
  v=v.trim();if(!["question","timing"].includes(k)&&/[\r\n]/.test(v))return {ok:false,error:"Please check the enquiry fields."};result[k]=v;
 }
 if(!result.name||!result.organisation||result.question.length<10||!/^[-.!#$%&'*+/=?^_`{|}~A-Za-z0-9]+@[A-Za-z0-9](?:[A-Za-z0-9-]*[A-Za-z0-9])?(?:\.[A-Za-z0-9](?:[A-Za-z0-9-]*[A-Za-z0-9])?)+$/.test(result.email))return {ok:false,error:"Please complete the required fields."};
 if(typeof body.requestId!=="string"||!/^[a-f0-9-]{36}$/.test(body.requestId))return {ok:false,error:"Invalid request identity."};
 return {ok:true,data:result,requestId:body.requestId};
}
export function createControlledEnquiryHandler({origin,rateLimit,deliver,enabled=false}={}){
 // This is only a controlled-test adapter. Never mount as a deployed endpoint.
 return async function handle({method,headers={},body}){
  const response=(status,message)=>({status,headers:{"Cache-Control":"no-store","Content-Type":"application/json"},body:{message}});
  if(method!=="POST")return response(405,"Method not allowed.");
  if(!enabled||typeof rateLimit!=="function"||typeof deliver!=="function")return response(503,"Enquiry submission is not available.");
  if(headers.origin!==origin||String(headers["content-type"]||"").split(";")[0]!=="application/json")return response(403,"Request not accepted.");
  if(typeof body!=="string"||Buffer.byteLength(body,"utf8")>8192)return response(413,"Enquiry is too large.");
  let parsed;try{parsed=JSON.parse(body)}catch{return response(400,"Invalid enquiry.")}
  const v=validateEnquiry(parsed);if(!v.ok)return response(400,v.error);
  let permitted=false;try{permitted=await rateLimit()}catch{return response(503,"Submission is temporarily unavailable.")}
  if(!permitted)return response(429,"Too many requests. Please try later.");
  try{
   const message=Object.entries(v.data).map(([k,value])=>k+": "+value).join("\n\n");
   const accepted=await deliver({subject:"Enterprise research enquiry",replyTo:v.data.email,text:message,requestId:v.requestId});
   if(accepted!==true)return response(502,"Delivery could not be confirmed. Your enquiry has not been acknowledged.");
   return response(200,"Controlled test accepted. No live delivery was attempted.");
  }catch{return response(502,"Delivery could not be confirmed. Your enquiry has not been acknowledged.")}
 };
}
