/* Preview-only interaction. No form submission, fetch, storage, provider or telemetry. */
(()=>{"use strict";
const el=id=>document.getElementById("enquiry-"+id),fields=["name","email","org","role","question","timing"],labels=["Name","Professional email","Organisation","Professional responsibility","Question or concern","Timing"],status=el("status"),review=el("review"),confirm=el("confirm");
let snapshot=null;function announce(text){status.textContent=text}
function resetReview(){snapshot=null;confirm.hidden=true;el("summary").textContent="";announce("Enquiry edited. Review again before testing.");}
for(const key of [...fields,"synthetic"])el(key).addEventListener("input",()=>{if(snapshot)resetReview()});
review.addEventListener("click",()=>{for(const key of [...fields,"synthetic"]){const node=el(key);if(key==="question"){node.setCustomValidity(node.value.trim().length<10?"Describe the question in at least 10 characters.":"")}else if(["name","org"].includes(key)){node.setCustomValidity(!node.value.trim()?"Please complete this field.":"")}if(!node.reportValidity()){announce("Please complete the highlighted field.");return}}
snapshot=fields.map(k=>el(k).value.trim());el("summary").textContent=labels.map((l,i)=>l+": "+(snapshot[i]||"Not specified")).join("\n\n");confirm.hidden=false;announce("Review the synthetic enquiry. Nothing has been sent.");el("test").focus()});
el("edit").addEventListener("click",()=>{resetReview();el("name").focus()});
el("test").addEventListener("click",()=>{if(!snapshot)return;for(const k of fields)el(k).value="";el("synthetic").checked=false;snapshot=null;confirm.hidden=true;el("summary").textContent="";announce("Test complete. A successful delivery acknowledgement was simulated. Nothing was transmitted or stored.");review.focus()});
el("failure").addEventListener("click",()=>{if(snapshot)announce("Simulated delivery failure. Your draft remains available for review. No enquiry has been transmitted.")});
})();