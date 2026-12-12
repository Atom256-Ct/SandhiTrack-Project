if ("serviceWorker" in navigator && window.isSecureContext) {
 window.addEventListener("load",()=>{
  // Some private-browsing modes disable workers. The online casebook still works.
  navigator.serviceWorker.register("/sw.js").catch(()=>{});
 });
}
