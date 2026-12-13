// Never store case notes, sign-in pages or API responses on the phone.
self.addEventListener("fetch",event=>{
 if(event.request.mode!=="navigate" || new URL(event.request.url).origin!==self.location.origin)return;
 event.respondWith(fetch(event.request).catch(()=>new Response(
  '<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Reconnect to SandhiTrack</title><main style="max-width:28rem;margin:18vh auto;padding:1.5rem;font:1rem/1.55 system-ui;color:#253b3a"><h1>Casebook offline</h1><p>Check your connection to SandhiTrack and reopen the casebook.</p><a href="/">Open casebook</a></main></html>',
  {status:503,headers:{"Content-Type":"text/html; charset=utf-8","Cache-Control":"no-store"}}
  )));
});
