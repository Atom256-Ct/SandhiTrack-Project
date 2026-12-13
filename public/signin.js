"use strict";
const form=document.getElementById("authForm");
const byId=id=>document.getElementById(id);
let creating=false;
function revealPassword(show){
 form.elements.password.type=show?"text":"password";
 byId("showPassword").textContent=show?"Hide":"Show";
 byId("showPassword").setAttribute("aria-label",show?"Hide password":"Show password");
}
byId("showPassword").onclick=()=>revealPassword(form.elements.password.type==="password");
function setMode(register){
 if(register===creating)return;
 creating=register;
 byId("loginMode").setAttribute("aria-pressed",String(!creating));
 byId("registerMode").setAttribute("aria-pressed",String(creating));
 byId("authTitle").textContent=creating?"Create your practitioner account":"Practitioner sign in";
 byId("authIntro").textContent=creating?"Use this account to review and sign visits.":"Open your case notes and follow-up visits.";
 byId("nameLabel").hidden=byId("passwordHint").hidden=!creating;
 form.elements.name.required=creating;
 form.elements.password.value="";
 revealPassword(false);
 form.elements.password.autocomplete=creating?"new-password":"current-password";
 form.elements.password.minLength=creating?10:1;
 byId("authSubmit").textContent=creating?"Create account":"Sign in";
 byId("authError").textContent="";
 (creating?form.elements.name:form.elements.username).focus();
}
byId("loginMode").onclick=()=>setMode(false);
byId("registerMode").onclick=()=>setMode(true);
form.onsubmit=async event=>{
 event.preventDefault();
 form.setAttribute("aria-busy","true");
 byId("authSubmit").textContent=creating?"Creating account…":"Signing in…";
 byId("authSubmit").disabled=byId("loginMode").disabled=byId("registerMode").disabled=true;
 byId("authError").textContent="";
 try {
  const r=await fetch(creating?"/api/register":"/api/signin",{
   method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify(Object.fromEntries(new FormData(form)))
  });
  if(!r.ok)throw Error((await r.json()).error);
  location.replace("/");
 }catch(error){byId("authError").textContent=error.message||"Sign-in is unavailable. Try again.";}
 finally{form.removeAttribute("aria-busy");byId("authSubmit").textContent=creating?"Create account":"Sign in";byId("authSubmit").disabled=byId("loginMode").disabled=byId("registerMode").disabled=false;}
};
