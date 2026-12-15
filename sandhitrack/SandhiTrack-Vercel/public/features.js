"use strict";
const clinicalLabels = {
 prakriti:"Prakriti",dosha:"Dosha",dhatu:"Dhatu",agni:"Agni",ama:"Ama",samprapti:"Samprapti",
 dravya:"Dravya",yoga:"Yoga",matra:"Matra",anupana:"Anupana",pathya:"Pathya",season:"Ritu",
 pregnancy:"Pregnancy",lactation:"Lactation",medicines:"Current medicines"
};
const scoreLabels = {womac:"WOMAC total (0–96)",koos:"KOOS pain (0–100)",shoola:"Shoola (0–3)",shotha:"Shotha (0–3)",atopa:"Atopa (0–3)",stambha:"Stambha (0–3)"};
const quickChips = [
 {label:"Vata-Kapha", text:"Dosha: Vata-Kapha."},
 {label:"Mandagni", text:"Agni: Mandagni."},
 {label:"Vishamagni", text:"Agni: Vishamagni."},
 {label:"Yogaraja Guggulu 500mg BD", text:"Plan: Yogaraja Guggulu 500 mg BD with Ushna Jala Anupana."},
 {label:"Mahanarayana Taila Abhyanga", text:"External Abhyanga with Mahanarayana Taila."},
 {label:"Ibuprofen 400mg PRN", text:"Current medicines: Ibuprofen 400 mg PRN."}
];
function clinicalChips(f){
 if(f.review)return "";
 return '<div class="chips" role="group" aria-label="Clinical quick tags"><span class="kicker">Quick tags:</span>'+
  quickChips.map((c,i)=>`<button type="button" class="chip" data-chip="${i}">${esc(c.label)}</button>`).join("")+'</div>';
}
function scoresForm(f){
 return '<details class="clinical"><summary>Outcome scores</summary><div class="twocol">'+Object.entries(scoreLabels).map(([key,label])=>
  input(key,label,f[key],"number",'min="0" max="'+(key==="womac"?96:key==="koos"?100:3)+'" step="1"')).join("")+'</div></details>';
}
function reviewText(screen){
 if(!screen)return "";
 if(!screen.flags.length)return "No listed flags detected. Safety is unassessed.";
 return screen.flags.map(x=>{
  const sev=(x.severity||"warning").toUpperCase();
  return `<span class="flagitem"><strong class="sev-${esc(x.severity||"warning")}">${esc(sev)}</strong> ${esc(x.message)}</span>`;
 }).join("");
}
function structuredForm(f){
 const mono=f.safety?.monographs_matched?.length?`<p class="helper">Matched monographs: ${esc(f.safety.monographs_matched.join(", "))}</p>`:"";
 const blocked=f.safety?.status==="hold"?`<p class="error" role="alert">${esc(f.safety.hold_reason||"Blocked by deterministic safety rules. Correct the regimen or enter manually.")}</p>`:"";
 return '<details class="clinical" '+(f.clinicalOpen?"open":"")+'><summary>Ayurvedic assessment</summary><p class="helper">Copy only documented information. Review all flags before signing.</p><div class="twocol">'+
 Object.entries(clinicalLabels).map(([key,label])=>["pregnancy","lactation"].includes(key)?select(key,label,["","Unknown","Yes","No"],f[key]):input(key,label,f[key],"text",'maxlength="180"')).join("")+
 '</div></details><section class="screening"><h3>Review flags</h3>'+btn("screen","Check entry","quiet")+
 mono+blocked+'<div id="flags" class="flaglist" role="status">'+reviewText(f.safety)+'</div>'+check("safety_reviewed","I reviewed any flags. This entry is fictional.",f.safety_reviewed)+'</section>';
}
function permissionsCard(){
 const p=current().permissions;
 if(!p)return "";
 return '<section class="card"><details '+(!p.care?"open":"")+'><summary>Case permissions</summary><p class="sub">Simulated consent for this fictional case. Changes revoke unused check-in links.</p><form id="permissionsForm">'+
 check("care","Care documentation",p.care)+check("followup","Follow-up contact",p.followup)+check("rwe","Research export",p.rwe)+
 '<div class="actionrow"><button class="secondary" type="submit">Save permissions</button>'+
 (p.care&&p.rwe?btn("export","Export scores","quiet")+btn("exportCsv","Export CSV","quiet"):"")+'</div></form></details></section>';
}
function participant(){
 const latest=state.events.find(e=>e.kind==="Check-in"&&e.payload.decision_id===decision()?.id);
 return '<section class="card"><h2>Patient check-in</h2><p class="sub">Single use · 30 minutes · fictional data only</p><div class="actionrow">'+btn("invite","Create check-in link")+'</div><div id="invitation"></div>'+
 (latest?'<div class="refbox"><strong>'+niceDate(latest.day)+' · <span data-copy>'+esc(latest.payload.adherence)+'</span></strong><p>'+esc(latest.payload.function)+'</p><p>'+esc(latest.payload.association)+'</p>'+btn("import","Use latest responses")+'</div>':"")+btn("reload","Refresh responses","quiet")+'</section>';
}
async function featureAction(act,id,f){
 const path="cases/"+id+"/";
 if(act==="screen"){
  f.safety=await api(path+"safety",Object.fromEntries(new FormData($("decisionForm"))));
  render();
 }
 if(act==="invite"){
  const dest=$("invitation");
  const r=await api(path+"invite",{});
  const link=new URL("/checkin.html",location.origin);link.hash=r.token;
  dest.innerHTML='<label>Private check-in link<input readonly></label><a target="_blank" rel="noreferrer" data-copy>Open check-in</a>';
  dest.querySelector("input").value=link.href;
  dest.querySelector("a").href=link.href;
  dest.querySelector("input").select();
 }
 if(act==="reload")await refreshCase(id);
 if(act==="import"){
  const p=state.events.find(e=>e.kind==="Check-in"&&e.payload.decision_id===decision().id).payload;
  const follow=formState().follow;
  for(const k of ["adherence","pain","function","association"])if(follow[k]==null||follow[k]==="")follow[k]=p[k]??"";
  if(p.association)follow.ae=true;
  render();
 }
 if(act==="export"){
  const r=await api(path+"export",{});
  const a=document.createElement("a");a.href=URL.createObjectURL(new Blob([JSON.stringify(r,null,2)],{type:"application/json"}));
  a.download=id+"-outcomes.json";a.click();setTimeout(()=>URL.revokeObjectURL(a.href),1000);
 }
 if(act==="exportCsv"){
  const res=await fetch("/api/"+path+"export",{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify({format:"csv"})});
  if(res.status===401){location.replace("/signin");throw Error("Please sign in again.");}
  if(!res.ok){const e=await res.json();throw Error(e.error||"CSV export failed.");}
  let csv;
  if(res.headers.get("content-type")?.startsWith("application/json")){
   // The laptop API exports only numeric outcome scores as JSON.
   const data=await res.json();
   if(!Array.isArray(data.outcomes))throw Error("CSV export failed.");
   const keys=["pain",...Object.keys(scoreLabels)];
   csv=[keys.join(","),...data.outcomes.map(row=>keys.map(k=>Number.isInteger(row[k])?row[k]:"").join(","))].join("\r\n");
  }else if(res.headers.get("content-type")?.startsWith("text/csv"))csv=await res.text();
  else throw Error("CSV export failed.");
  const a=document.createElement("a");a.href=URL.createObjectURL(new Blob([csv],{type:"text/csv"}));
  a.download=id+"-outcomes.csv";a.click();setTimeout(()=>URL.revokeObjectURL(a.href),1000);
 }
}
