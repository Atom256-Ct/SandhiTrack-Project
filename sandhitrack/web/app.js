"use strict";
const $ = id => document.getElementById(id);
const esc = value => String(value ?? "").replace(/[&<>"']/g, c => ({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[c]));
const paths = {
 case:'<rect x="4" y="5" width="16" height="16"/><path d="M9 5V3h6v2m-7 7h8m-8 4h5"/>',
 follow:'<path d="M3 12h4l3-8 4 16 3-8h4"/>',
 timeline:'<path d="M6 4v16m4-14h10m-10 6h8m-8 6h10"/><path d="M5 5h2v2H5zm0 6h2v2H5zm0 6h2v2H5z" fill="currentColor"/>',
 library:'<path d="M3 4h7l2 2 2-2h7v15h-7l-2 2-2-2H3zM12 6v15"/>',
 ai:'<rect x="5" y="5" width="14" height="14"/><path d="M9 2v3m6-3v3M9 19v3m6-3v3M2 9h3m-3 6h3m14-6h3m-3 6h3"/><rect x="9" y="9" width="6" height="6"/>'
};
const icon = k => `<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="square" stroke-linejoin="miter" aria-hidden="true">${paths[k]}</svg>`;
const views = {case:"Visit notes", follow:"Follow-up", timeline:"History", library:"Sources"};
const state = {user:null,cases:[], id:"ST-001", view:"case", events:[], model:{ready:false}, forms:{}, sources:[], version:0};
function sampleNote() {
 const complaint=current().complaint || current().joint;
 const finding=/^(Right knee|Left knee|Both knees)$/.test(complaint)
  ? "Pain when bending "+(complaint==="Both knees"?"both knees":"the "+complaint.toLowerCase())+" while taking the stairs."
  : "The visit note lists “"+complaint+"” as the main complaint.";
 return [finding,"Review the symptom diary at the next visit.","The diary records how symptoms affect daily activities."].join("\n");
}
function sandhiDemoNote() {
 return [
  "58-year-old female with Vata-Kapha Janu Sandhigata Vata, Mandagni, and knee pain on flexion and stairs, taking Ibuprofen 400 mg PRN.",
  "Advise Yogaraja Guggulu 500 mg BD with Ushna Jala Anupana and external Mahanarayana Taila Abhyanga for 4 weeks.",
  "Samprapti shows Asthi-Majja Vata prakopa with Sandhishoola; monitor GI tolerability because of concurrent NSAID use."
 ].join("\n");
}
const DEMO_NOTES = {
 demoCase: sandhiDemoNote,
 demoHindi: () => [
  "62-year-old patient with दक्षिण जानु सन्धिगत वात, तीव्र शूल (3/3), आटोप एवं प्रातः स्तम्भ। मन्दाग्नि।",
  "योजना: योगराज गुग्गुलु 500 mg दिन में दो बार उष्ण जल अनुपान के साथ तथा महानारायण तैल बाह्य अभ्यङ्ग।",
  "सम्प्राप्ति: वात प्रकोप व अस्थि-मज्जा दृष्टि।"
 ].join("\n"),
 demoClean: () => [
  "52-year-old female with Vata-Pitta Janu Sandhigata Vata, mild Sandhishoola and morning Stambha, Samagni, Nirama.",
  "Plan: Dashamoola Kwatha 40 ml BD before meals and Ksheerabala Taila external Abhyanga for 3 weeks.",
  "Samprapti: Vata anulomana and Sandhi snehana."
 ].join("\n"),
 demoSafety: () => [
  "64-year-old male with Janu Sandhigata Vata and atrial fibrillation on Warfarin 5 mg OD.",
  "Plan: Oral Mahanarayana Taila 15 ml BD and Yogaraja Guggulu 3 g BD with Ushna Jala.",
  "Samprapti: Vata prakopa in Janu sandhi."
 ].join("\n")
};
function formState() { return state.forms[state.id] ||= {case:{},follow:{}}; }
const current = () => state.cases.find(c=>c.id===state.id);
const decision = () => state.events.filter(e=>e.kind==="Decision").sort((a,b)=>b.id-a.id)[0];
const today = () => {const d=new Date();return [d.getFullYear(),String(d.getMonth()+1).padStart(2,"0"),String(d.getDate()).padStart(2,"0")].join("-");};
const niceDate = d => new Date(d+"T12:00:00").toLocaleDateString("en-GB",{day:"numeric",month:"short",year:"numeric"});
async function api(path, data) {
 const r=await fetch("/api/"+path,data===undefined?{}:{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify(data)});
 if(r.status===401){location.replace("/signin");throw Error("Please sign in again.");}
 const raw=await r.text();let value={};
 try{value=raw?JSON.parse(raw):{};}catch{value={error:r.ok?"Invalid server response.":"Service temporarily unavailable ("+r.status+"). Try again or enter manually."};}
 if(!r.ok) throw Error(value.error || "Request failed.");return value;
}
function notify(msg) { $("announce").textContent=msg;clearTimeout(notify.timer);notify.timer=setTimeout(()=>$("announce").textContent="",6000); }
function nav(view) { if(state.view!==view)history.pushState(null,"","#"+view); state.view=view; render(); window.scrollTo({top:0,behavior:"auto"}); }
async function refreshCase(id) {
 const rev=++state.version; const events=await api("cases/"+id+"/timeline");
 if(rev!==state.version)return;state.id=id;state.events=events;render();
}
function chart() {
 const outcomes=state.events.filter(e=>e.kind==="Outcome" && Number.isInteger(e.payload.pain)).reverse().slice(-8);
 if(!outcomes.length)return '<div class="trend"><span class="kicker">Reported pain</span><span class="trend-empty">No score recorded yet</span></div>';
 const xy=outcomes.map((e,i)=>[outcomes.length===1?90:6+168*i/(outcomes.length-1),4+(10-e.payload.pain)*3.8]);
 const points=xy.map(p=>p.join(",")).join(" ");
 const desc=outcomes.map(e=>niceDate(e.day)+" "+e.payload.pain+"/10").join(", ");
 return `<div class="trend"><span class="kicker">Latest reported pain</span><div class="trend-score"><strong>${outcomes.at(-1).payload.pain}</strong><span>/10</span></div><svg viewBox="0 0 180 48" role="img" aria-label="${esc(desc)}" preserveAspectRatio="none"><path d="M4 10H176M4 26H176M4 42H176" stroke="#c6c8bc" stroke-dasharray="2 5"/><polyline points="${points}" fill="none" stroke="#667449" stroke-width="2.4"/>${xy.map(([x,y])=>`<rect x="${x-3}" y="${y-3}" width="6" height="6" fill="#667449"/>`).join("")}</svg></div>`;
}
function hero() {
 const c=current();return `<section class="casebanner" aria-label="Active case"><div class="caseinfo"><div class="avatar" aria-hidden="true">${esc(c.initials)}</div><div><div class="kicker"><span data-copy>Demo case</span> · ${esc(c.id)}</div><div class="case-picker"><select id="caseSelect" aria-label="Select synthetic case">${state.cases.map(x=>`<option value="${esc(x.id)}" ${x.id===c.id?"selected":""}>${esc(x.name)}</option>`).join("")}<option value="new">+ Add another complaint</option></select></div><small><span data-copy>${esc(c.complaint || c.joint)}</span> · <span class="age-band"><span data-copy>Age</span> <span data-copy>${esc(c.age)}</span></span></small></div></div>${chart()}</section>`;
}
const cardTitle = (k,title,sub="")=>`<div class="cardhead"><div class="cardlabel"><span class="iconbox">${icon(k)}</span><div><h2>${title}</h2>${sub?`<p>${sub}</p>`:""}</div></div></div>`;
const btn=(name,label,style="secondary")=>`<button type="button" class="${style}" data-act="${name}">${label}</button>`;
const textArea=(key,label,value="",opts="")=>`<label><span id="label-${key}">${label}</span><textarea aria-labelledby="label-${key}" name="${key}" maxlength="1200" ${opts}>${esc(value)}</textarea></label>`;
const input=(key,label,value="",type="text",opts="")=>`<label>${label}<input type="${type}" name="${key}" value="${esc(value)}" ${opts}></label>`;
const select=(key,label,options,value)=>`<label>${label}<select name="${key}">${options.map(s=>`<option value="${esc(s)}" ${s===value?"selected":""}>${esc(s)}</option>`).join("")}</select></label>`;
const check=(key,label,marked,opts="")=>`<label class="check"><input type="checkbox" name="${key}" ${marked?"checked":""} ${opts}>${label}</label>`;
function updateDraftControl() {
 const button=document.querySelector('[data-act="extract"]');
 if(button && !button.dataset.busy)button.disabled=!state.model.ready;
 const hint=$("draftAvailability");
 if(hint)hint.textContent=state.model.ready?"AyurParam is ready. Select Prepare draft to review the extracted fields.":state.model.starting?"Preparing the note assistant… You can enter the visit yourself.":"Drafting is unavailable right now. You can enter the visit yourself.";
}
async function checkDrafting(start=false) {
 try {state.model=start?await api("drafting/start",{}):await api("model");}
 catch {state.model={ready:false};}
 updateDraftControl();
 window.setTimeout(()=>checkDrafting(),state.model.starting?3000:20000);
}
const eventSummary=e=>({"Check-in":e.payload.association||e.payload.adherence,Decision:e.payload.plan,Delivery:e.payload.actual,Outcome:e.payload.pain==null?(e.payload.function||"Outcome data missing"):`Reported pain ${e.payload.pain}/10`,"Adverse event":e.payload.association}[e.kind] || "");
function side() {
 return `<aside class="stack">${permissionsCard()}<section class="card"><div class="sectionHead"><h2>Recent entries</h2><span class="pill">${state.events.length} events</span></div>${state.events.slice(0,3).map(e=>`<div class="sideentry"><div class="entry-heading"><strong>${esc(e.kind)}</strong><span class="stamp">${niceDate(e.day)}</span></div><p ${e.kind==="Outcome"&&e.payload.pain!=null?"data-copy":""}>${esc(eventSummary(e))}</p></div>`).join("")||'<p class="sub">Signed entries will appear here.</p>'}<div class="actionrow">${btn("timeline","View history","linkbtn")}</div></section></aside>`;
}
function refCard(r) {
 return `<article class="sourceitem"><span class="kicker">${esc(r.title)}</span><h3>${esc(r.locator)}</h3><blockquote>${esc(r.span)}</blockquote>${r.iast?`<details><summary>IAST</summary><blockquote>${esc(r.iast)}</blockquote></details>`:""}<p>${esc(r.concept)}</p><p lang="hi">${esc(r.hi)}</p><p class="stamp">${esc(r.edition)}</p><a class="sourceurl" href="${esc(r.url)}" target="_blank" rel="noopener noreferrer">View source edition</a></article>`;
}
function draftContext(f) {
 if(!f.proposal)return "";
 const records=(f.contextIds||[]).map(id=>state.sources.find(r=>r.id===id)).filter(Boolean);
 if(!records.length)return `<p class="helper" data-copy>${f.assisted?"No matching passages. AyurParam received the note alone.":"AyurParam received the note alone."}</p>`;
 const verMap=new Map((f.citationVerification||[]).map(v=>[v.id,v]));
 return `<details class="draft-context"><summary>Context for this draft</summary>
  <p class="sub" data-copy>AyurParam received these passages with the note. Review citations separately before signing.</p>
  ${records.map(r=>{const v=verMap.get(r.id);return (v&&!v.fabricated?`<span class="pill">${v.span_verified?"Exact corpus span verified":"Corpus ID verified"}</span>`:"")+refCard(r);}).join("")}</details>`;
}
function reviewForm(f) {
 if(!f.review)return "";
 const refs=f.refs||[];
 return `<section class="card" id="reviewSection">${cardTitle("case","Review decision",f.proposal?"Check each field against your visit note.":"Enter the practitioner’s documented observations and reasoning.")}<span class="pill">${f.proposal?"Draft for review":"Unsigned manual entry"}</span>${draftContext(f)}
 ${["finding","plan","rationale"].map((k,i)=>textArea(k,["Finding","Planned care","Practitioner’s rationale"][i],f[k],"required")).join("")}
 ${structuredForm(f)}<hr class="rule"><h3>Classical reference</h3><p class="sub">Search the local collection separately. Leave the reference blank if no passage supports the finding.</p><div class="actionrow">${btn("findrefs","Find candidate passages")}</div>
 ${f.searched?`<div class="refbox">${refs.length?`<label>Candidate passage<select name="reference_id"><option value="">Leave unlinked</option>${refs.map(r=>`<option value="${r.id}" ${f.reference_id===r.id?"selected":""}>${esc(r.title)} · ${esc(r.locator)}</option>`).join("")}</select></label>${refs.filter(r=>r.id===f.reference_id).map(refCard).join("")}${f.reference_id?check("support_confirmed","I checked the quoted passage and its context against the recorded finding.",f.support_confirmed,"required"):""}`:"No matching passage in this collection."}</div>`:""}
 <div class="twocol">${input("reviewer","Reviewer name",state.user.name,"text","readonly")}${input("day","Decision date",f.day||today(),"date","required")}</div>
 ${check("confirmed","I reviewed the source note, corrections and any attached citation.",f.confirmed,"required")}
 <div class="actionrow"><button class="primary" type="submit">Sign decision</button>${btn("discard",f.proposal?"Reject draft":"Discard manual entry","quiet")}</div></section>`;
}
function caseView() {
 if(current().permissions?.care===false)return '<div class="grid"><section class="card"><h2>Case permissions</h2><p data-copy>Care documentation is off.</p></section>'+side()+'</div>';
 const f=formState().case;
 return `<div class="grid"><form id="decisionForm" class="stack"><section class="card"><div class="note-heading"><h2><label for="note">Consultation note</label></h2>${f.review?"":`<div class="actionrow">${btn("demoCase","Sandhigata Vata demo","quiet")}${btn("demoHindi","Hindi / Sanskrit demo","quiet")}${btn("demoClean","Vata-Pitta clean demo","quiet")}${btn("demoSafety","Safety block demo","quiet")}${btn("example","Use sample note","quiet")}</div>`}</div>
 <textarea id="note" class="notearea" name="note" maxlength="3000" placeholder="What did you observe? Record the plan and your reason for it." required ${f.review?"readonly":""}>${esc(f.note)}</textarea>
 ${clinicalChips(f)}
 <div class="row"><p class="helper">Fictional observations only.</p><span id="count" class="stamp">${(f.note||"").length}/3000</span></div>
 ${f.review?"":`${check("assisted","Use source context for drafting",f.assisted)}<div class="actionrow note-actions">${btn("extract","Prepare draft","primary")}${btn("manual","Enter manually")}</div><p id="draftAvailability" class="helper" role="status"></p>`}
 <div id="caseStatus" role="status" class="error">${esc(f.message)}</div></section>${reviewForm(f)}</form>${side()}</div>`;
}
function followView() {
 if(!current().permissions?.followup||!current().permissions?.care)return '<div class="grid"><section class="card"><h2>Follow-up contact is off</h2></section>'+side()+'</div>';
 const d=decision(), f=formState().follow;
 if(!d)return `<div class="grid"><section class="card"><h2>A signed decision is needed</h2><p data-copy>Record and sign a decision before linking care and outcomes.</p>${btn("case","Open visit notes","primary")}</section>${side()}</div>`;
 return `<div class="grid"><form id="followForm" class="stack">${participant()}<section class="card">${cardTitle("follow","Delivered care","Linked to the decision signed on "+niceDate(d.day)+".")}<div class="refbox">${esc(d.payload.plan)}</div>${textArea("actual","Care actually received",f.actual,"required")}${select("adherence","Adherence",["Unknown","Full","Partial","None"],f.adherence)}${textArea("changes","Changes or deviations",f.changes)}${input("medicines","Other medicines reported",f.medicines)}</section>
 <section class="card">${cardTitle("follow","Symptoms and function")}<div class="twocol">${input("pain","Reported pain (0–10)",f.pain,"number",'min="0" max="10" step="1"')}${input("interval","Reporting interval",f.interval??"At this visit","text","required")}</div>${textArea("function","Patient-reported function",f.function)}${input("missing","Reason for any missing outcome (e.g. pain not applicable)",f.missing)}${scoresForm(f)}</section>
 <section class="card"><h2>Adverse event review</h2>${check("ae","A suspected adverse event was reported.",f.ae)}<div id="aeFields" ${f.ae?"":"hidden"}>${input("onset","Date of onset",f.onset,"date",f.ae?"required":"")}${select("seriousness","Seriousness",["Unassessed","Non-serious","Serious"],f.seriousness)}${textArea("association","Event and suspected association",f.association,f.ae?"required":"")}${textArea("action","Reviewer action",f.action,f.ae?"required":"")}</div><hr class="rule"><div class="twocol">${input("reviewer","Reviewer name",state.user.name,"text","readonly")}${input("day","Visit date",f.day||today(),"date","required")}</div><div class="actionrow"><button class="primary">Record follow-up</button></div><p class="error" id="followStatus" role="status"></p></section></form>${side()}</div>`;
}
const fieldLabels={...clinicalLabels,...scoreLabels,finding:"Finding",plan:"Planned care",rationale:"Rationale",actual:"Delivered care",adherence:"Adherence",changes:"Deviations",medicines:"Other medicines",pain:"Pain (0–10)",function:"Function",interval:"Interval",instrument:"Instrument",missing:"Missing data",onset:"Onset",seriousness:"Seriousness",association:"Suspected association",action:"Reviewer action",origin:"Entry method",revises:"Revises event",decision_id:"Linked decision"};
function ayurBadges(p) {
 const items=[];
 for(const [k,lbl] of [["dosha","Dosha"],["agni","Agni"],["ama","Ama"],["yoga","Yoga"],["dravya","Dravya"],["anupana","Anupana"]]){if(p[k])items.push(`${lbl}: ${p[k]}`);}
 if(Number.isInteger(p.womac))items.push(`WOMAC ${p.womac}/96`);
 if(Number.isInteger(p.shoola))items.push(`Shoola ${p.shoola}/3`);
 if(p.safety?.status)items.push(`Safety: ${p.safety.status.toUpperCase()}`);
 if(!items.length)return "";
 return '<div class="pillrow">'+items.map(t=>`<span class="pill">${esc(t)}</span>`).join("")+'</div>';
}
function eventCard(e) {
 const p=e.payload;
 const fields=Object.entries(fieldLabels).filter(([k])=>Object.hasOwn(p,k) && p[k]!=="" && (p[k]!==null || k==="pain")).map(([k,label])=>`<div class="fieldrow"><dt>${label}</dt><dd ${["adherence","seriousness","instrument","origin","pregnancy","lactation","interval"].includes(k)||p[k]==null?"data-copy":""}>${esc(p[k]??"Missing")}</dd></div>`).join("");
 const extraction=p.original_extraction?.fields;
 return `<article class="card event" data-kind="${esc(e.kind)}"><div class="row"><span class="event-type">${esc(e.kind)}</span><span class="stamp">${niceDate(e.day)}</span></div><h3 ${e.kind==="Outcome"&&e.payload.pain!=null?"":"data-verbatim"}>${esc(eventSummary(e))}</h3>${ayurBadges(p)}<p class="sub"><span data-copy>Recorded by</span> ${esc(e.author)}</p><details><summary>View signed entry</summary><dl>${fields}</dl>${p.note?`<h3>Original note</h3><blockquote>${esc(p.note)}</blockquote>`:""}${extraction?`<h3>Original suggested draft</h3><dl>${Object.entries(extraction).map(([k,v])=>`<div class="fieldrow"><dt>${esc(fieldLabels[k]||k)}</dt><dd>${v?esc(v.text):"<span data-copy>Missing</span>"}</dd></div>`).join("")}</dl>`:""}${(p.references||[]).map(refCard).join("")}<p class="stamp"><span data-copy>Entry</span> #${e.id} · <span data-copy>${esc(current().consent)}</span> · <span data-copy>Recorded</span> ${esc(e.created)}</p></details></article>`;
}
function timelineView() {
 return `<div class="grid"><section class="timeline"><div class="sectionHead"><h2>Visit history</h2><label class="history-filter">Show <select id="filter">${["All events","Decision","Delivery","Outcome","Adverse event","Check-in"].map(k=>`<option>${k}</option>`).join("")}</select></label></div><div id="eventList" class="stack">${state.events.map(eventCard).join("")||'<div class="empty"><h3>No signed visits yet</h3><p>Sign the first visit to start this case history.</p><button type="button" class="linkbtn" data-act="case">Open visit notes</button></div>'}</div></section><aside class="stack"><section class="card"><h2>Current decision</h2><p class="smallnote" ${decision()?"data-verbatim":"data-copy"}>${esc(decision()?.payload.plan||"No decision signed yet.")}</p>${btn("case",decision()?"Record a revision":"Record a decision","primary")}</section></aside></div>`;
}
function libraryView() {
 const counts=new Map();
 for(const r of state.sources)counts.set(r.title,(counts.get(r.title)||0)+1);
 return `<div class="grid"><section class="card">${cardTitle("library","Find a passage","Search the local collection in English, Hindi or Sanskrit.")}
 <form id="lookupForm"><label for="query">Search the collection</label><div class="searchrow"><input id="query" name="query" maxlength="500" required type="search" enterkeyhint="search" placeholder="Search wording or an observation"><button class="primary">Search</button></div></form><div class="search-shortcuts" role="group" aria-label="Browse passages">${["Pain when bending","Knee swelling","Dry cough","Headache","Itching","Sleep","Fever","Shoulder pain","Back pain"].map(term=>`<button type="button" data-query="${term}">${term}</button>`).join("")}${btn("allSources","Show all passages","quiet")}</div><div id="results" aria-live="polite">${state.sources.map(refCard).join("")}</div></section>
 <aside class="stack"><section class="card sidecard"><span class="kicker">Collection</span><h2>${state.sources.length} passages</h2><p class="smallnote" data-copy>SandhiTrack searches a curated local library. AyurParam does not fetch or generate these passages.</p>
 <details class="source-breakdown"><summary>Where do the passages come from?</summary>
 <ul>${Array.from(counts,([title,n])=>`<li><span>${esc(title)}</span><strong>${n}</strong></li>`).join("")}</ul>
 <p class="smallnote" data-copy>The CCRAS entry is a protocol heading. Each record links to its source edition.</p>
 <p class="smallnote" data-copy>Enable “Use source context for drafting” to send up to three matching passages to AyurParam. Some complaints have no match.</p></details></section><section class="card"><h2>About this casebook</h2><p class="smallnote" data-copy>Read how passages were selected and tested.</p><a href="/report" target="_blank" rel="noopener">Open report</a></section></aside></div>`;
}
function render() {
 if(!current())return;
 $("nav").innerHTML=Object.entries(views).map(([key,label])=>`<button data-view="${key}" class="${state.view===key?"active":""}" ${state.view===key?'aria-current="page"':""}>${icon(key)}${label}</button>`).join("");
 const title=views[state.view]; $("title").textContent=title;document.title="SandhiTrack · "+title;
 const showCase=state.view!=="library"; $("casebar").hidden=!showCase; $("newCase").hidden=!showCase; $("casebar").innerHTML=showCase?hero():"";$("content").innerHTML=({case:caseView,follow:followView,timeline:timelineView,library:libraryView}[state.view])();
 updateDraftControl();
 $("content").setAttribute("aria-busy","false");
}
function syncField(el) {
 if(!el.name)return;
 const form=el.closest("form");
 if(!form || !["decisionForm","followForm"].includes(form.id))return;
 const f=formState()[form.id==="decisionForm"?"case":"follow"];
 f[el.name]=el.type==="checkbox"?el.checked:el.value;
 if(form.id==="decisionForm" && el.name!=="safety_reviewed" && (clinicalLabels[el.name]||["finding","plan","rationale"].includes(el.name))){
  f.safety=null;f.safety_reviewed=false;
  if($("flags"))$("flags").textContent="";
  if(form.elements.safety_reviewed)form.elements.safety_reviewed.checked=false;
 }
 if(el.name==="note" && $("count"))$("count").textContent=el.value.length+"/3000";
 if(el.name==="finding" && f.searched){f.refs=[];f.searched=false;f.reference_id="";f.support_confirmed=false;const box=form.querySelector(".refbox");if(box)box.remove();}
 if(el.name==="reference_id"){f.support_confirmed=false;render();}
 if(el.name==="ae"){const group=$("aeFields");group.hidden=!el.checked;for(const k of ["onset","association","action"])form.elements[k].required=el.checked;}
}
document.addEventListener("input",e=>syncField(e.target));
document.addEventListener("change",async e=>{
 if(e.target.id==="caseSelect"){
  if(e.target.value==="new"){
   e.target.value=state.id;
   $("newCase").click();
   return;
  }
  try{await refreshCase(e.target.value);}catch(err){notify(err.message);render();}}
 if(e.target.id==="filter"){const filtered=state.events.filter(r=>e.target.value==="All events"||r.kind===e.target.value);$("eventList").innerHTML=filtered.map(eventCard).join("")||'<p class="empty">No events of this type.</p>';}
});
let searchVersion=0;
async function lookup(query) {
 const version=++searchVersion, results=$("results");
 results.setAttribute("aria-busy","true");
 try {
  const result=await api("lookup",{query});
  if(version===searchVersion && results.isConnected){
   results.innerHTML=result.passages.length?result.passages.map(refCard).join(""):`<p class="statusbox">${esc(result.message)}</p>`;
  }
 } finally {
  if(version===searchVersion)results.removeAttribute("aria-busy");
 }
}
document.addEventListener("click", async e=>{
 const v=e.target.closest("[data-view]");if(v){nav(v.dataset.view);return;}
 const chip=e.target.closest("[data-chip]");
 if(chip){
  const item=quickChips[Number(chip.dataset.chip)];const f=formState().case;const ta=$("note");
  if(item&&ta&&!ta.readOnly){
   const cur=(ta.value||"").trim();
   if(!cur.includes(item.text)){ta.value=cur?cur+"\n"+item.text:item.text;f.note=ta.value;if($("count"))$("count").textContent=ta.value.length+"/3000";}
   ta.focus();
  }
  return;
 }
 const shortcut=e.target.closest("[data-query]");
 if(shortcut){$("query").value=shortcut.dataset.query;$("lookupForm").requestSubmit();return;}
 const b=e.target.closest("[data-act]");if(!b)return;
 const act=b.dataset.act,caseId=state.id,f=formState().case;
 if(views[act]){nav(act);return;}
 b.disabled=true;
 try {
  if(["invite","reload","import","screen","export","exportCsv"].includes(act))await featureAction(act,caseId,f);
  if(act==="example"){f.note=sampleNote();f.message="";render();$("note").focus();}
  if(DEMO_NOTES[act]){f.note=DEMO_NOTES[act]();f.assisted=true;f.message="";render();$("note").focus();}
  if(act==="manual"||act==="extract"){
   const note=(f.note||"").trim();if(!note)throw Error("Enter a fictional note or use the sample first.");
   f.note=note;f.message="";
   const baseId=decision()?.id??null;
   if(act==="extract"){b.dataset.busy="1";b.textContent="Preparing draft…";const data=await api("cases/"+caseId+"/extract",{note,assisted:!!f.assisted});
    if(f.note.trim()!==note)throw Error("The note changed during extraction. Extract the updated note.");
    Object.assign(f,data.clinical);f.clinicalOpen=!!Object.keys(data.clinical||{}).length;f.safety=data.safety;f.contextIds=data.context_ids;f.citationVerification=data.citation_verification;f.proposal=data.id;for(const k of ["finding","plan","rationale"])f[k]=data.fields[k]?.text||"";state.model.ready=true;}
   f.review=true;f.revises=baseId;if(state.id===caseId){render();$("reviewSection")?.scrollIntoView({block:"start"});}
  }
  if(act==="discard"){
   if(f.proposal)await api("cases/"+caseId+"/reject",{proposal_id:f.proposal});
   state.forms[caseId].case={note:f.note};if(state.id===caseId)render();
  }
  if(act==="findrefs"){
   const finding=f.finding||"";if(!finding.trim())throw Error("Enter the observed finding first.");
   const refs=await api("candidates",{finding});if(f.finding===finding){f.refs=refs;f.reference_id="";f.support_confirmed=false;f.searched=true;render();}
  }
  if(act==="allSources"){searchVersion++;$("results").removeAttribute("aria-busy");$("query").value="";$("results").innerHTML=state.sources.map(refCard).join("");}
 } catch(err){if(["manual","extract","findrefs","discard"].includes(act)){f.message=err.message;if(state.id===caseId && $("caseStatus"))$("caseStatus").textContent=err.message;}notify(err.message);}
 finally{b.disabled=false;if(act==="extract" && b.isConnected){delete b.dataset.busy;b.textContent="Prepare draft";updateDraftControl();}}
});
document.addEventListener("submit",async e=>{
 e.preventDefault();const form=e.target, data=Object.fromEntries(new FormData(form)), b=form.querySelector('button[type=submit],button.primary:not([type=button])');const id=state.id;
 if(b)b.disabled=true;
 try {
  if(form.id==="permissionsForm"){
   const permissions=await api("cases/"+id+"/consent",{care:!!data.care,followup:!!data.followup,rwe:!!data.rwe,revision:current().permissions.revision});
   state.cases.find(c=>c.id===id).permissions=permissions;
   if(!permissions.care)delete state.forms[id];
   if(state.id===id)await refreshCase(id);
   notify("Permissions saved.");
  }
  if(form.id==="caseForm"){
   if(data.complaint==="custom")data.complaint=$("customComplaint").value.trim();
   const r=await api("cases",{...data,permissions:{care:!!data.care,followup:!!data.followup,rwe:!!data.rwe,revision:0},synthetic:form.elements.synthetic.checked});state.cases=await api("cases");state.view="case";await refreshCase(r.id);$("caseDialog").close();form.reset();updateComplaint();notify("Demo case created.");}
  if(form.id==="lookupForm")await lookup(data.query);
  if(form.id==="decisionForm"){const f=formState().case;
   f.safety=await api("cases/"+id+"/safety",{...data,note:f.note});
   $("flags").innerHTML=reviewText(f.safety);
   if(f.safety.status==="hold"||(f.safety.flags.length&&!data.safety_reviewed)){$("flags").scrollIntoView({block:"center"});if(f.safety.status!=="hold"&&form.elements.safety_reviewed)form.elements.safety_reviewed.focus();throw Error(f.safety.hold_reason||"Check the review flags before signing.");}
   await api("cases/"+id+"/decisions",{...data,safety_reviewed:!!data.safety_reviewed,note:f.note,proposal_id:f.proposal??null,revises:f.revises,confirmed:!!data.confirmed,support_confirmed:!!data.support_confirmed});
   state.forms[id].case={};if(id===state.id){if(state.view!=="timeline")history.pushState(null,"","#timeline");state.view="timeline";await refreshCase(id);}notify("Decision signed. Your entry is in visit history.");}
  if(form.id==="followForm"){const request_id=formState().follow.request_id ||= crypto.randomUUID();await api("cases/"+id+"/followup",{...data,request_id,decision_id:decision().id,pain:data.pain===""?null:Number(data.pain),ae:!!data.ae});
   state.forms[id].follow={};if(id===state.id){if(state.view!=="timeline")history.pushState(null,"","#timeline");state.view="timeline";await refreshCase(id);}notify("Follow-up recorded.");}
 } catch(err){const dest=({caseForm:"dialogError",decisionForm:"caseStatus",followForm:"followStatus"})[form.id];if(dest && $(dest))$(dest).textContent=err.message;notify(err.message);}
 finally{if(b)b.disabled=false;}
});
function updateComplaint() {
 const custom=$("complaint").value==="custom";
 $("customLabel").hidden=$("customComplaint").disabled=!custom;
 $("customComplaint").required=custom;
 $("dialogError").textContent="";
 if(custom)$("customComplaint").focus();
}
$("complaint").onchange=updateComplaint;
$("newCase").onclick=()=>{$("dialogError").textContent="";$("caseDialog").showModal();};
$("closeDialog").onclick=()=>$("caseDialog").close();
function showIdentity(user) {
 state.user=user;
 const words=user.name.trim().split(/\s+/u);
 const initials=[words[0],...(words.length>1?[words.at(-1)]:[])].map(word=>Array.from(word)[0]).join("");
 $("accountInitials").textContent=initials.toLocaleUpperCase();
 $("signedInName").textContent=$("accountFullName").textContent=user.name;
 $("accountHandle").textContent="@"+user.username;
 $("accountButton").setAttribute("aria-label","Account options for "+user.name);
 $("accountButton").disabled=false;
 for(const field of document.querySelectorAll('input[name="reviewer"]'))field.value=user.name;
}
function setAccountOpen(open,returnFocus=false) {
 $("accountPanel").hidden=!open;
 $("accountButton").setAttribute("aria-expanded",String(open));
 if(returnFocus)$("accountButton").focus();
}
$("accountButton").onclick=()=>setAccountOpen($("accountPanel").hidden);
document.addEventListener("pointerdown",e=>{
 if(!$("accountTools").contains(e.target))setAccountOpen(false);
});
$("accountTools").addEventListener("focusout",e=>{
 if(e.relatedTarget && !$("accountTools").contains(e.relatedTarget))setAccountOpen(false);
});
document.addEventListener("keydown",e=>{
 if(e.key==="Escape" && !$("accountPanel").hidden){e.preventDefault();setAccountOpen(false,true);}
});
$("openProfile").onclick=()=>{
 setAccountOpen(false,true);
 $("profileUsername").value=state.user.username;
 $("profileName").value=state.user.name;
 $("profileError").textContent="";
 $("profileDialog").showModal();
 $("profileName").focus();
};
$("closeProfile").onclick=$("cancelProfile").onclick=()=>$("profileDialog").close();
$("profileDialog").addEventListener("close",()=>$("accountButton").focus());
$("profileForm").onsubmit=async event=>{
 event.preventDefault();event.stopPropagation();
 const save=$("profileForm").querySelector(".primary");
 save.disabled=true;
 try {
  showIdentity(await api("profile",{name:$("profileName").value.trim()}));
  $("profileDialog").close();notify("Profile saved.");
 }catch(err){$("profileError").textContent=err.message;}
 finally{save.disabled=false;}
};
$("signOut").onclick=async()=>{
 try {await api("signout",{});location.replace("/signin");}
 catch(err){notify(err.message);}
};
window.addEventListener("popstate",()=>{const key=location.hash.slice(1);state.view=Object.hasOwn(views,key)?key:"case";render();});
window.addEventListener("pageshow",event=>{if(event.persisted)location.reload();});
(async()=>{
 try {
  [state.user,state.cases,state.sources]=await Promise.all([api("session"),api("cases"),api("sources")]);
  showIdentity(state.user);
  const initialView=location.hash.slice(1);if(Object.hasOwn(views,initialView))state.view=initialView;
  state.model={ready:false,starting:true};
  void checkDrafting(true);
  await refreshCase(state.cases[0].id);
 }catch(err){$("content").textContent="Could not open the workspace. "+err.message;}
})();
