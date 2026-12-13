/* Local enquiry preparation and user-controlled mailto handoff. No HTTP submission or website storage. */
(()=>{"use strict";
const el=id=>document.getElementById("enquiry-"+id),fields=["name","email","org","role","question","timing"],labels=["Name","Professional email","Organisation","Professional responsibility","Question or concern","Timing"],status=el("status"),review=el("review"),confirm=el("confirm"),summary=el("summary"),open=el("open"),handoff=el("handoff-status");
const recipient="hello@epistamate.com",subject="Enterprise research enquiry";
let snapshot=null;
function resetReview(message){snapshot=null;confirm.hidden=true;summary.value="";open.href="mailto:"+recipient;handoff.textContent="";status.textContent=message;}
for(const key of fields)el(key).addEventListener("input",()=>{el(key).setCustomValidity("");if(snapshot)resetReview("Enquiry edited. Review again before opening or copying the draft.");});
review.addEventListener("click",()=>{
 for(const key of fields){const node=el(key);const value=node.value.trim();
  node.setCustomValidity(key==="question"&&value.length<10?"Describe the question in at least 10 characters.":(["name","org"].includes(key)&&!value?"Please complete this field.":""));
  if(!node.reportValidity()){status.textContent="Please complete the highlighted field.";return;}
 }
 snapshot=fields.map(k=>el(k).value.trim());
 const body="Enterprise research enquiry\r\n\r\n"+labels.map((l,i)=>l+": "+(snapshot[i]||"Not specified")).join("\r\n\r\n");
 summary.value=body;open.href="mailto:"+recipient+"?subject="+encodeURIComponent(subject)+"&body="+encodeURIComponent(body);
 handoff.textContent="";confirm.hidden=false;status.textContent="Your enquiry is ready to review. Nothing has been sent.";open.focus();
});
open.addEventListener("click",event=>{
 if(!snapshot){event.preventDefault();return;}
 handoff.textContent="Email handoff requested. This website cannot confirm that an email application opened or that you sent your enquiry. If needed, copy the enquiry instead.";
});
el("edit").addEventListener("click",()=>{resetReview("Edit your enquiry, then review it again.");el("name").focus();});
el("copy").addEventListener("click",async()=>{
 if(!snapshot)return;const body=summary.value;
 try{if(!navigator.clipboard||!navigator.clipboard.writeText)throw Error("Clipboard unavailable");await navigator.clipboard.writeText(body);if(snapshot&&summary.value===body)handoff.textContent="Enquiry copied. Paste it into your email application and send it yourself. Nothing has been sent by this website.";}
 catch{if(!snapshot||summary.value!==body)return;summary.focus();summary.select();handoff.textContent="Automatic copying is unavailable. The enquiry is selected; use your device’s copy command, then paste it into an email.";}
});
})();
