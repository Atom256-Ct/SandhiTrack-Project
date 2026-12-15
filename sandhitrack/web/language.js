"use strict";
// Translate interface labels only. Never rewrite saved notes or source text.
(()=>{
 const terms={
 "Visit notes":["भेंट के नोट","परामर्शविवरणम्"],"Follow-up":["अनुवर्ती भेंट","पुनर्दर्शनम्"],"History":["इतिहास","इतिहासः"],"Sources":["स्रोत","स्रोतांसि"],
 "+ New case":["+ नया केस","+ नूतनवृत्तम्"],"New demo case":["नया काल्पनिक केस","नूतनं काल्पनिकवृत्तम्"],"Fictional name":["काल्पनिक नाम","काल्पनिकं नाम"],"Age band":["आयु वर्ग","वयोवर्गः"],"Main complaint":["मुख्य समस्या","मुख्यलक्षणम्"],"Choose a complaint":["समस्या चुनें","लक्षणं चिनुत"],"Other (type your own)":["अन्य (स्वयं लिखें)","अन्यत् (लिखत)"],"Describe the complaint":["समस्या लिखें","लक्षणं लिखत"],"Create case":["केस बनाएँ","वृत्तं रचयत"],"This is a fictional demonstration case.":["यह एक काल्पनिक केस है।","इदं काल्पनिकं वृत्तम्।"],
 "Consultation note":["परामर्श का विवरण","परामर्शलेखः"],"Use sample note":["नमूना भरें","उदाहरणं पश्यत"],"Prepare draft":["प्रारूप बनाएँ","प्रारूपं रचयत"],"Enter manually":["स्वयं भरें","स्वयं लिखत"],"Use source context for drafting":["प्रारूप में स्रोत जोड़ें","स्रोतांसि योजयत"],"Recent entries":["हाल की प्रविष्टियाँ","नवीनलेखाः"],"View history":["इतिहास देखें","इतिहासं पश्यत"],
 "Review decision":["निर्णय की समीक्षा","निर्णयसमीक्षा"],"Finding":["अवलोकन","लक्षणम्"],"Planned care":["दर्ज योजना","योजना"],"Practitioner’s rationale":["चिकित्सक का कारण","कारणम्"],"Ayurvedic assessment":["आयुर्वेदिक मूल्यांकन","आयुर्वेदपरीक्षा"],"Review flags":["समीक्षा संकेत","समीक्षासूचनाः"],"Check entry":["प्रविष्टि जाँचें","लेखं परीक्षताम्"],"Classical reference":["शास्त्रीय संदर्भ","शास्त्रीयसन्दर्भः"],"Find candidate passages":["अंश खोजें","अंशान् अन्विष्यत"],"Sign decision":["निर्णय पर हस्ताक्षर करें","निर्णयं हस्ताक्षरयत"],"Visit history":["भेंट का इतिहास","परामर्शेतिहासः"],
 "Case permissions":["अनुमतियाँ","अनुमतयः"],"Care documentation":["देखभाल का रिकॉर्ड","परिचर्यालेखः"],"Follow-up contact":["अनुवर्ती संपर्क","पुनः सम्पर्कः"],"Research export":["अनुसंधान हेतु निर्यात","शोधाय निर्यातः"],"Save permissions":["अनुमतियाँ सहेजें","अनुमतीः रक्षत"],"Export scores":["अंक निर्यात करें","अङ्कान् निर्यातयत"],
 "Patient check-in":["रोगी की जानकारी","रोगिविवरणम्"],"Create check-in link":["लिंक बनाएँ","सम्पर्कसूत्रं रचयत"],"Refresh responses":["उत्तर फिर देखें","उत्तराणि पश्यत"],"Adherence":["अनुपालन","अनुपालनम्"],"Reported pain (0–10)":["दर्द (0–10)","वेदना (0–10)"],"Daily activity":["दैनिक गतिविधि","दैनिकक्रिया"],"New or unwanted symptoms":["नए या अवांछित लक्षण","नूतनानि लक्षणानि"],"Send responses":["उत्तर भेजें","उत्तराणि प्रेषयत"],"Responses sent":["उत्तर भेज दिए गए","उत्तराणि प्रेषितानि"],"Unknown":["पता नहीं","अज्ञातम्"],"Full":["पूरा","पूर्णम्"],"Partial":["आंशिक","आंशिकम्"],"None":["नहीं","नास्ति"],
 "Outcome scores":["परिणाम के अंक","फलाङ्काः"],"Record follow-up":["अनुवर्ती भेंट सहेजें","पुनर्दर्शनं लिखत"],"Care actually received":["प्राप्त देखभाल","प्राप्तपरिचर्या"],"Patient-reported function":["रोगी की दैनिक क्षमता","दैनिकक्रियाशक्तिः"],"Adverse event review":["प्रतिकूल घटना की समीक्षा","प्रतिकूलघटनासमीक्षा"],"Find a passage":["अंश खोजें","अंशान् अन्विष्यत"],"Search the collection":["संग्रह में खोजें","सङ्ग्रहे अन्विष्यत"],"Search":["खोजें","अन्विष्यत"],"Show all passages":["सभी अंश","सर्वे अंशाः"],
 "Sign in":["साइन इन","प्रविशत"],"Practitioner sign in":["चिकित्सक प्रवेश","चिकित्सकप्रवेशः"],"Create an account":["खाता बनाएँ","खातं रचयत"],"Create account":["खाता बनाएँ","खातं रचयत"],"Display name":["दिखाया जाने वाला नाम","नाम"],"Username":["उपयोगकर्ता नाम","उपयोक्तृनाम"],"Password":["पासवर्ड","गुप्तशब्दः"],"Sign out":["साइन आउट","निर्गच्छत"],"Fictional cases only. Practitioner review required. No medical advice.":["केवल काल्पनिक केस। चिकित्सक की समीक्षा ज़रूरी है। यह चिकित्सा सलाह नहीं है।","केवलं काल्पनिकवृत्तानि। चिकित्सकसमीक्षा आवश्यकी। अयं चिकित्सोपदेशः नास्ति।"]
 };
 const picker=document.getElementById("language");
 if(!picker)return;
 picker.value=localStorage.getItem("language")||"en";
 const original=new WeakMap();
 function translate(){
  const lang=picker.value;
  document.documentElement.lang=lang;
  for(const el of document.querySelectorAll("h1,h2,h3,button,label,summary,.notice small,span[id^='label-'],option")){
   if(el.closest(".event,.case-picker,.sourceitem,#language"))continue;
   for(const node of el.childNodes){
    if(node.nodeType!==3)continue;
    const text=node.nodeValue.trim();
    if(Object.hasOwn(terms,text))original.set(node,text);
    const key=original.get(node);
    if(!key||!(text===key||terms[key].includes(text)))continue;
    if(el.tagName==="OPTION"&&!el.hasAttribute("value"))el.value=key;
    const value=lang==="en"?key:terms[key][lang==="hi"?0:1];
    if(value!==text)node.nodeValue=node.nodeValue.replace(text,value);
   }
  }
 }
 picker.onchange=()=>{localStorage.setItem("language",picker.value);translate();};
 new MutationObserver(translate).observe(document.body,{childList:true,subtree:true});
 translate();
})();
