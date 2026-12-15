"use strict";
const token=location.hash.slice(1);
history.replaceState(null,"",location.pathname);
const form=document.getElementById("responses");
form.onsubmit=async event=>{
 event.preventDefault();
 const data=Object.fromEntries(new FormData(form));
 const button=form.querySelector("button");button.disabled=true;
 try {
  const r=await fetch("/api/patient-checkin",{method:"POST",credentials:"omit",headers:{"Content-Type":"application/json"},body:JSON.stringify({...data,token,pain:data.pain===""?null:Number(data.pain)})});
  if(!r.ok)throw Error((await r.json()).error);
  form.reset();form.hidden=true;form.remove();
  document.querySelector("h1").textContent="Responses sent";
  document.getElementById("error").textContent="";
 }catch(error){document.getElementById("error").textContent=error.message;button.disabled=false;}
};
