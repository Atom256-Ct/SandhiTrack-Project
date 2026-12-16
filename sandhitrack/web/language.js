"use strict";
// Translate interface labels only. Never rewrite saved notes or source text.
(()=>{
 const terms={
  "Sandhigata Vata demo": [
    "संधिगत वात डेमो",
    "सन्धिगतवातनिदर्शनम्"
  ],
  "Hindi / Sanskrit demo": [
    "हिन्दी / संस्कृत डेमो",
    "हिन्दी-संस्कृतनिदर्शनम्"
  ],
  "Vata-Pitta clean demo": [
    "वात-पित्त स्वच्छ डेमो",
    "वातपित्तशुद्धनिदर्शनम्"
  ],
  "Safety block demo": [
    "सुरक्षा अवरोध डेमो",
    "सुरक्षाप्रतिबन्धनिदर्शनम्"
  ],
  "Export CSV": [
    "CSV डाउनलोड करें",
    "CSV अवतारयत"
  ],
  "CSV export failed.": [
    "CSV निर्यात विफल रहा।",
    "CSV निर्यातः विफलः।"
  ],
  "Clinical quick tags": [
    "त्वरित नैदानिक टैग",
    "शीघ्रचिकित्सासङ्केताः"
  ],
  "Quick tags:": [
    "त्वरित टैग",
    "त्वरितसङ्केताः"
  ],
  "AyurParam is ready. Select Prepare draft to review the extracted fields.": [
    "AyurParam तैयार है। जानकारी जाँचने के लिए प्रारूप बनाएँ।",
    "AyurParam सज्जम्। विवरणपरीक्षणाय प्रारूपं रचयत।"
  ],
  "Copy only documented information. Review all flags before signing.": [
    "केवल दर्ज जानकारी लिखें। हस्ताक्षर से पहले सभी संकेत जाँचें।",
    "केवलं लिखितविवरणं योजयत। हस्ताक्षरात् पूर्वं सर्वसूचनाः परीक्षध्वम्।"
  ],
  "Exact corpus span verified": [
    "संग्रह से सटीक अंश मिला",
    "सङ्ग्रहे यथावत् पाठः प्राप्तः"
  ],
  "Corpus ID verified": [
    "संग्रह की पहचान सत्यापित",
    "सङ्ग्रहस्य परिचयः प्रमाणितः"
  ],
  "Invalid server response.": [
    "सर्वर का उत्तर अमान्य है।",
    "सेवकस्य प्रत्युत्तरम् अमान्यम्।"
  ],
  "WARNING": [
    "चेतावनी",
    "चेतावनी"
  ],
  "HOLD": [
    "रोक",
    "स्थगनम्"
  ],
  "REVIEW": [
    "समीक्षा",
    "समीक्षा"
  ],
  "HIGH": [
    "उच्च",
    "उच्चम्"
  ],
  "Blocked by deterministic safety rules. Correct the regimen or enter manually.": [
    "सुरक्षा नियमों ने रोका। विवरण जाँचें या स्वयं दर्ज करें।",
    "सुरक्षानियमैः अवरुद्धम्। विवरणं परीक्षध्वं स्वयं वा लिखत।"
  ],
  "+ Add another complaint":["+ दूसरी समस्या जोड़ें", "+ अन्यलक्षणं योजयत"],
  "+ New case":["+ नया केस", "+ नूतनवृत्तम्"],
  "A revision must be dated on or after the decision it revises.":["संशोधन की तारीख निर्णय के दिन या उसके बाद की हो।", "संशोधनदिनाङ्कः निर्णयदिने तदनन्तरं वा भवेत्।"],
  "A signed decision is needed":["हस्ताक्षर किया हुआ निर्णय आवश्यक है", "हस्ताक्षरितः निर्णयः आवश्यकः"],
  "A signed decision is needed.":["हस्ताक्षरित निर्णय आवश्यक है।", "हस्ताक्षरितः निर्णयः आवश्यकः।"],
  "A suspected adverse event was reported.":["एक संदिग्ध प्रतिकूल घटना बताई गई।", "सन्दिग्धा प्रतिकूलघटना कथिता।"],
  "Abdominal pain":["पेट में दर्द", "उदरशूलम्"],
  "About this casebook":["केसबुक के बारे में", "वृत्तपुस्तिकायाः परिचयः"],
  "Account access":["खाते में प्रवेश", "खातप्रवेशः"],
  "Account options":["खाते के विकल्प", "खातविकल्पाः"],
  "Account options for":["खाते के विकल्प", "खातविकल्पाः"],
  "Active case":["चुना हुआ केस", "चयनितं वृत्तम्"],
  "Adherence":["अनुपालन", "अनुपालनम्"],
  "Adverse event":["प्रतिकूल घटना", "प्रतिकूलघटना"],
  "Adverse event review":["प्रतिकूल घटना की समीक्षा", "प्रतिकूलघटनासमीक्षा"],
  "Age":["आयु", "वयः"],
  "Age band":["आयु वर्ग", "वयोवर्गः"],
  "Agni":["अग्नि", "अग्निः"],
  "All events":["सभी घटनाएँ", "सर्वघटनाः"],
  "Ama":["आम", "आमः"],
  "Ankle or foot pain":["टखने या पैर में दर्द", "गुल्फे पादे वा शूलम्"],
  "Anupana":["अनुपान", "अनुपानम्"],
  "Anupana compatibility is unverified.":["अनुपान की संगतता सत्यापित नहीं है।", "अनुपानस्य अनुकूलता अपरीक्षिता।"],
  "At this visit":["इस भेंट पर", "अस्मिन् दर्शने"],
  "Atopa (0–3)":["आटोप (0–3)", "आटोपः (0–3)"],
  "AyurParam received the note alone.":["AyurParam को केवल नोट भेजा गया था।", "केवलं लेखः AyurParam प्रति प्रेषितः।"],
  "AyurParam received these passages with the note. Review citations separately before signing.":["ये अंश नोट के साथ AyurParam को भेजे गए थे। हस्ताक्षर से पहले संदर्भ अलग से जाँचें।", "लेखेन सह एते अंशाः AyurParam प्रति प्रेषिताः। हस्ताक्षरात् पूर्वं सन्दर्भान् परीक्षध्वम्।"],
  "Ayurvedic assessment":["आयुर्वेदिक मूल्यांकन", "आयुर्वेदपरीक्षा"],
  "Back pain":["पीठ में दर्द", "पृष्ठशूलम्"],
  "Bloating":["पेट फूलना", "आध्मानम्"],
  "Both knees":["दोनों घुटने", "उभे जानुनी"],
  "Breathing and throat":["साँस और गला", "श्वसनं कण्ठश्च"],
  "Breathlessness":["साँस फूलना", "श्वासकष्टम्"],
  "Browse passages":["अंश देखें", "अंशान् पश्यत"],
  "Cancel":["रद्द करें", "निरस्यत"],
  "Candidate passage":["संभावित अंश", "सम्भावितः अंशः"],
  "Care actually received":["प्राप्त देखभाल", "प्राप्तपरिचर्या"],
  "Care documentation":["देखभाल का रिकॉर्ड", "परिचर्यालेखः"],
  "Care documentation is off.":["देखभाल का रिकॉर्ड बंद है।", "परिचर्यालेखनं निषिद्धम्।"],
  "Case permissions":["केस की अनुमतियाँ", "वृत्तस्य अनुमतयः"],
  "Casebook":["केसबुक", "वृत्तपुस्तिका"],
  "Casebook decryption unavailable.":["केसबुक का कूटलेख नहीं खुला।", "वृत्तपुस्तिकायाः कूटलेखः न उद्घाटितः।"],
  "Change in appetite":["भूख में बदलाव", "क्षुधापरिवर्तनम्"],
  "Changes or deviations":["बदलाव या अंतर", "परिवर्तनानि"],
  "Check each field against your visit note.":["हर प्रविष्टि को मूल नोट से मिलाएँ।", "प्रत्येकं पदं मूललेखेन सह परीक्षताम्।"],
  "Check entry":["प्रविष्टि जाँचें", "लेखं परीक्षताम्"],
  "Check lactation status with a reviewer.":["समीक्षक से स्तनपान की स्थिति जाँचें।", "समीक्षकेन सह स्तनपानस्थितिं परीक्षध्वम्।"],
  "Check the form and try again.":["फॉर्म जाँचकर फिर प्रयास करें।", "पत्रं परीक्ष्य पुनः प्रयतध्वम्।"],
  "Check the passage against the finding and confirm support.":["अवलोकन से अंश मिलाकर पुष्टि करें।", "अंशम् अवलोकनेन सह परीक्ष्य पुष्टिं कुरुत।"],
  "Check the responses.":["उत्तर जाँचें।", "उत्तराणि परीक्षध्वम्।"],
  "Check the review flags before signing.":["हस्ताक्षर से पहले संकेत जाँचें।", "हस्ताक्षरात् पूर्वं सूचनाः परीक्षध्वम्।"],
  "Check the token field (up to 64 characters).":["निजी चेक-इन लिंक से पृष्ठ खोलें।", "निजसम्पर्कसूत्रेण पृष्ठम् उद्घाटयत।"],
  "Check your username and password.":["उपयोगकर्ता नाम और पासवर्ड जाँचें।", "उपयोक्तृनाम गुप्तशब्दं च परीक्षताम्।"],
  "Check-in":["रोगी का उत्तर", "रोगिणः उत्तरम्"],
  "Check-in link expired or invalid.":["चेक-इन लिंक अमान्य है या उसकी अवधि समाप्त हुई।", "सम्पर्कसूत्रम् अमान्यं कालातीतं वा।"],
  "Choose a complaint":["समस्या चुनें", "लक्षणं चिनुत"],
  "Choose a password with at least 10 characters.":["कम से कम 10 अक्षरों का पासवर्ड चुनें।", "दशवर्णयुक्तं दीर्घतरं वा गुप्तशब्दं चिनुत।"],
  "Choose all three permissions.":["तीनों अनुमतियों का चयन करें।", "तिस्रः अनुमतीः चिनुत।"],
  "Classical reference":["शास्त्रीय संदर्भ", "शास्त्रीयसन्दर्भः"],
  "Close":["बंद करें", "पिदधातु"],
  "Close profile":["प्रोफ़ाइल बंद करें", "परिचयं पिदधातु"],
  "Collection":["संग्रह", "सङ्ग्रहः"],
  "Confirm that this is a fictional case.":["काल्पनिक केस की पुष्टि करें।", "काल्पनिकवृत्तम् इति पुष्टिं कुरुत।"],
  "Confirm the review before signing.":["हस्ताक्षर से पहले समीक्षा की पुष्टि करें।", "हस्ताक्षरात् पूर्वं समीक्षां पुष्टयत।"],
  "Constipation":["कब्ज", "मलबन्धः"],
  "Consultation note":["परामर्श का विवरण", "परामर्शलेखः"],
  "Context for this draft":["इस प्रारूप के स्रोत", "प्रारूपस्य स्रोतांसि"],
  "Copy only documented information. Medication decisions cannot be signed in this demo.":["केवल दर्ज जानकारी लिखें। डेमो में दवा के निर्णय पर हस्ताक्षर नहीं कर सकते।", "केवलं लिखितविवरणं योजयत। अत्र औषधनिर्णये हस्ताक्षरं न शक्यम्।"],
  "Cough":["खाँसी", "कासः"],
  "Could not open the workspace.":["कार्यक्षेत्र नहीं खुला।", "कार्यक्षेत्रं न उद्घाटितम्।"],
  "Create account":["खाता बनाएँ", "खातं रचयत"],
  "Create an account":["खाता बनाएँ", "खातं रचयत"],
  "Create case":["केस बनाएँ", "वृत्तं रचयत"],
  "Create check-in link":["लिंक बनाएँ", "सम्पर्कसूत्रं रचयत"],
  "Create your practitioner account":["चिकित्सक खाता बनाएँ", "चिकित्सकखातं रचयत"],
  "Creating account…":["खाता बन रहा है…", "खातं निर्मीयते…"],
  "Current decision":["वर्तमान निर्णय", "वर्तमाननिर्णयः"],
  "Current medicines":["वर्तमान दवाएँ", "वर्तमानौषधानि"],
  "Daily activity":["दैनिक गतिविधि", "दैनिकक्रिया"],
  "Date of onset":["शुरू होने की तारीख", "आरम्भदिनाङ्कः"],
  "Decision":["निर्णय", "निर्णयः"],
  "Decision date":["निर्णय की तारीख", "निर्णयदिनाङ्कः"],
  "Decision signed. Your entry is in visit history.":["निर्णय पर हस्ताक्षर हो गए। प्रविष्टि इतिहास में है।", "निर्णयः हस्ताक्षरितः। लेखः इतिहासे अस्ति।"],
  "Delivered care":["दी गई देखभाल", "प्रदत्ता परिचर्या"],
  "Delivery":["दी गई देखभाल", "परिचर्या"],
  "Demo case":["काल्पनिक केस", "काल्पनिकं वृत्तम्"],
  "Demo case created.":["काल्पनिक केस बन गया।", "काल्पनिकवृत्तं निर्मितम्।"],
  "Demo workspace · Fictional cases only":["डेमो · केवल काल्पनिक केस", "प्रदर्शनम् · केवलं काल्पनिकवृत्तानि"],
  "Dental pain":["दाँत का दर्द", "दन्तशूलम्"],
  "Describe the complaint":["समस्या लिखें", "लक्षणं लिखत"],
  "Deviations":["बदलाव", "परिवर्तनानि"],
  "Dhatu":["धातु", "धातुः"],
  "Diarrhoea":["दस्त", "अतिसारः"],
  "Digestion":["पाचन", "पाचनम्"],
  "Discard manual entry":["प्रविष्टि हटाएँ", "लेखं निरस्यत"],
  "Display name":["दिखाया जाने वाला नाम", "नाम"],
  "Dizziness":["चक्कर", "भ्रमः"],
  "Dosha":["दोष", "दोषः"],
  "Draft failed the field check. Use manual entry.":["प्रारूप की जाँच विफल हुई। स्वयं भरें।", "प्रारूपपरीक्षा असफला। स्वयं पूरयत।"],
  "Draft failed the source-span check. Use manual entry.":["मूल नोट से मिलान नहीं हुआ। स्वयं भरें।", "मूललेखेन साम्यं नास्ति। स्वयं पूरयत।"],
  "Draft for review":["समीक्षा हेतु प्रारूप", "समीक्षार्थं प्रारूपम्"],
  "Draft unavailable. Enter the visit manually.":["प्रारूप उपलब्ध नहीं है। स्वयं लिखें।", "प्रारूपम् अनुपलब्धम्। स्वयं लिखत।"],
  "Drafting is temporarily unavailable. You can still enter the fields yourself.":["प्रारूप अभी उपलब्ध नहीं है। स्वयं भरें।", "प्रारूपम् इदानीम् अनुपलब्धम्। स्वयं पूरयत।"],
  "Drafting is unavailable right now. You can enter the visit yourself.":["प्रारूप अभी उपलब्ध नहीं है। आप स्वयं लिख सकते हैं।", "प्रारूपम् इदानीं न उपलब्धम्। स्वयं लेखितुं शक्नुथ।"],
  "Drafting is unavailable. You can still enter the fields yourself.":["प्रारूप उपलब्ध नहीं है। स्वयं भरें।", "प्रारूपम् अनुपलब्धम्। स्वयं पूरयत।"],
  "Dravya":["द्रव्य", "द्रव्यम्"],
  "Dry cough":["सूखी खाँसी", "शुष्ककासः"],
  "Dry skin":["रूखी त्वचा", "त्वग्रौक्ष्यम्"],
  "Duplicate draft spans. Use manual entry.":["वाक्य दोहराया गया है। स्वयं भरें।", "वाक्यं पुनरुक्तम्। स्वयं पूरयत।"],
  "Ear discomfort":["कान की तकलीफ", "कर्णकष्टम्"],
  "Elbow pain":["कोहनी में दर्द", "कूर्परशूलम्"],
  "Enable “Use source context for drafting” to send up to three matching passages to AyurParam. Some complaints have no match.":["प्रारूप में स्रोत जोड़ने पर अधिकतम तीन संबंधित अंश AyurParam को भेजे जाते हैं। कुछ समस्याओं के लिए कोई अंश नहीं मिलता।", "स्रोतांसि योजयत इति विकल्पेन अधिकतमं त्रयः अंशाः AyurParam प्रति प्रेष्यन्ते। केषाञ्चित् लक्षणानां सन्दर्भः न लभ्यते।"],
  "Enter a display name of up to 48 characters.":["48 अक्षरों तक का नाम लिखें।", "अष्टचत्वारिंशद्वर्णपर्यन्तं नाम लिखत।"],
  "Enter a fictional note or use the sample first.":["काल्पनिक नोट लिखें या नमूना चुनें।", "काल्पनिकं लेखं लिखत अथवा उदाहरणं चिनुत।"],
  "Enter a symptom or concern":["लक्षण या समस्या लिखें", "लक्षणं समस्यां वा लिखत"],
  "Enter manually":["स्वयं भरें", "स्वयं लिखत"],
  "Enter the main complaint on one line.":["मुख्य समस्या एक पंक्ति में लिखें।", "मुख्यलक्षणम् एकपङ्क्तौ लिखत।"],
  "Enter the observed finding first.":["पहले अवलोकन लिखें।", "प्रथमम् अवलोकनं लिखत।"],
  "Enter the practitioner’s documented observations and reasoning.":["चिकित्सक के दर्ज अवलोकन और कारण लिखें।", "चिकित्सकस्य लिखितान्यवलोकनानि कारणानि च लिखत।"],
  "Enter your username and password.":["उपयोगकर्ता नाम और पासवर्ड लिखें।", "उपयोक्तृनाम गुप्तशब्दं च लिखत।"],
  "Entry":["प्रविष्टि", "लेखः"],
  "Entry method":["प्रविष्टि का तरीका", "लेखनविधिः"],
  "Event and suspected association":["घटना और संभावित संबंध", "घटना सम्भावितसम्बन्धश्च"],
  "Explain the missing outcome data.":["परिणाम न होने का कारण लिखें।", "फलाभावस्य कारणं लिखत।"],
  "Export scores":["अंक निर्यात करें", "अङ्कान् निर्यातयत"],
  "Eye discomfort":["आँख की तकलीफ", "नेत्रकष्टम्"],
  "Failed to fetch":["कनेक्शन जाँचें और पुनः प्रयास करें।", "सम्पर्कं परीक्ष्य पुनः प्रयतध्वम्।"],
  "Fatigue":["थकान", "श्रान्तिः"],
  "Fever":["बुखार", "ज्वरः"],
  "Fictional cases only. Practitioner review required. No medical advice.":["केवल काल्पनिक केस। चिकित्सक की समीक्षा ज़रूरी है। यह चिकित्सा सलाह नहीं है।", "केवलं काल्पनिकवृत्तानि। चिकित्सकसमीक्षा आवश्यकी। अयं चिकित्सोपदेशः नास्ति।"],
  "Fictional name":["काल्पनिक नाम", "काल्पनिकं नाम"],
  "Fictional observations only.":["केवल काल्पनिक विवरण।", "केवलं काल्पनिकविवरणम्।"],
  "Find a passage":["अंश खोजें", "अंशान् अन्विष्यत"],
  "Find candidate passages":["अंश खोजें", "अंशान् अन्विष्यत"],
  "Finding":["अवलोकन", "लक्षणम्"],
  "Follow-up":["अनुवर्ती भेंट", "पुनर्दर्शनम्"],
  "Follow-up contact":["अनुवर्ती संपर्क", "पुनः सम्पर्कः"],
  "Follow-up contact is off":["अनुवर्ती संपर्क बंद है", "पुनःसम्पर्कः निषिद्धः"],
  "Follow-up precedes the linked decision.":["अनुवर्ती भेंट निर्णय से पहले की है।", "पुनर्दर्शनं निर्णयात् पूर्वम् अस्ति।"],
  "Follow-up recorded.":["अनुवर्ती भेंट दर्ज की गई।", "पुनर्दर्शनं लिखितम्।"],
  "Form is too large.":["फॉर्म बहुत बड़ा है।", "पत्रम् अतिविशालम्।"],
  "Full":["पूरा", "पूर्णम्"],
  "Function":["कार्य क्षमता", "क्रियाशक्तिः"],
  "General":["सामान्य", "सामान्यम्"],
  "General discomfort":["सामान्य बेचैनी", "अस्वास्थ्यम्"],
  "Hair loss":["बाल झड़ना", "केशपातः"],
  "Head and senses":["सिर और इंद्रियाँ", "शिरः इन्द्रियाणि च"],
  "Headache":["सिरदर्द", "शिरःशूलम्"],
  "Heartburn":["सीने में जलन", "उरोदाहः"],
  "Hide":["छिपाएँ", "गोपयत"],
  "Hide password":["पासवर्ड छिपाएँ", "गुप्तशब्दं गोपयत"],
  "Hip pain":["कूल्हे में दर्द", "नितम्बशूलम्"],
  "History":["इतिहास", "इतिहासः"],
  "I checked the quoted passage and its context against the recorded finding.":["मैंने अंश और उसका संदर्भ दर्ज अवलोकन से मिलाया है।", "मया उद्धृतांशः तस्य प्रसङ्गश्च अवलोकनेन सह परीक्षितौ।"],
  "I reviewed any flags. This entry is fictional.":["मैंने सभी संकेत जाँचे हैं। यह प्रविष्टि काल्पनिक है।", "मया सूचनाः परीक्षिताः। अयं लेखः काल्पनिकः।"],
  "I reviewed the source note, corrections and any attached citation.":["मैंने मूल नोट, सुधार और संलग्न संदर्भ जाँच लिए हैं।", "मया मूललेखः संशोधनानि सन्दर्भाश्च परीक्षिताः।"],
  "Instrument":["मापन पैमाना", "मापनसाधनम्"],
  "Interval":["अवधि", "कालः"],
  "Invalid form.":["फॉर्म अमान्य है।", "पत्रम् अमान्यम्।"],
  "Itching":["खुजली", "कण्डूः"],
  "Joint stiffness":["जोड़ों में जकड़न", "सन्धिस्तम्भः"],
  "KOOS pain (0–100)":["KOOS दर्द (0–100)", "KOOS शूलम् (0–100)"],
  "Knee swelling":["घुटने की सूजन", "जानुशोथः"],
  "Lactation":["स्तनपान", "स्तनपानम्"],
  "Language":["भाषा", "भाषा"],
  "Language settings":["भाषा की सेटिंग", "भाषाविकल्पाः"],
  "Latest reported pain":["दर्द का नवीनतम अंक", "नवीनतमः वेदनाङ्कः"],
  "Leave unlinked":["संदर्भ न जोड़ें", "सन्दर्भं मा योजयत"],
  "Left knee":["बायाँ घुटना", "वामजानु"],
  "Linked decision":["संबंधित निर्णय", "सम्बद्धनिर्णयः"],
  "Linked to the decision signed on":["संबंधित निर्णय की तारीख", "सम्बद्धनिर्णयस्य दिनाङ्कः"],
  "Loading case…":["केस खुल रहा है…", "वृत्तम् उद्घाट्यते…"],
  "Local storage unavailable. Check the server console and disk space.":["स्थानीय संग्रह उपलब्ध नहीं। सर्वर और डिस्क जाँचें।", "स्थानीयसङ्ग्रहः अनुपलब्धः। सङ्गणकं परीक्षध्वम्।"],
  "Main complaint":["मुख्य समस्या", "मुख्यलक्षणम्"],
  "Manual entry":["स्वयं लिखी प्रविष्टि", "स्वलिखितः लेखः"],
  "Matra":["मात्रा", "मात्रा"],
  "Medication decisions require signed clinical rules. This demo cannot sign them.":["दवा के लिए स्वीकृत नियम आवश्यक हैं। डेमो में हस्ताक्षर उपलब्ध नहीं हैं।", "औषधनिर्णयाय स्वीकृतनियमाः आवश्यकाः। अत्र हस्ताक्षरं निषिद्धम्।"],
  "Medication sign-off is disabled in this demo.":["डेमो में दवा के निर्णय पर हस्ताक्षर बंद हैं।", "अत्र औषधनिर्णये हस्ताक्षरं निषिद्धम्।"],
  "Menstrual symptoms":["मासिक धर्म की समस्या", "आर्तवविकाराः"],
  "Missing":["उपलब्ध नहीं", "अनुपलब्धम्"],
  "Missing data":["अनुपलब्ध जानकारी", "अनुपलब्धविवरणम्"],
  "Mood changes":["मनोदशा में बदलाव", "मनोभावपरिवर्तनम्"],
  "Multiple concerns":["एक से अधिक समस्याएँ", "अनेकाः समस्याः"],
  "Muscle pain":["मांसपेशियों में दर्द", "पेशीशूलम्"],
  "Muscles and joints":["मांसपेशियाँ और जोड़", "पेश्यः सन्धयश्च"],
  "My profile":["मेरी प्रोफ़ाइल", "मम परिचयः"],
  "Nasal congestion":["नाक बंद होना", "नासावरोधः"],
  "Nausea":["मितली", "हृल्लासः"],
  "Neck pain":["गर्दन में दर्द", "ग्रीवाशूलम्"],
  "New demo case":["नया काल्पनिक केस", "नूतनं काल्पनिकवृत्तम्"],
  "New or unwanted symptoms":["नए या अवांछित लक्षण", "नूतनानि लक्षणानि"],
  "No":["नहीं", "न"],
  "No approved dose limits on file.":["स्वीकृत मात्रा सीमाएँ उपलब्ध नहीं हैं।", "स्वीकृतमात्रासीमा अनुपलब्धा।"],
  "No decision signed yet.":["अभी कोई निर्णय हस्ताक्षरित नहीं है।", "अद्यापि हस्ताक्षरितः निर्णयः नास्ति।"],
  "No events of this type.":["इस तरह की कोई घटना नहीं है।", "एतादृशी घटना नास्ति।"],
  "No listed flags detected. Safety is unassessed.":["कोई सूचीबद्ध संकेत नहीं मिला। सुरक्षा का आकलन नहीं हुआ है।", "सूचीकृतसङ्केताः न प्राप्ताः। सुरक्षा अपरीक्षिता।"],
  "No matching passage in this collection.":["संग्रह में संबंधित अंश नहीं मिला।", "सङ्ग्रहे समुचितः अंशः न प्राप्तः।"],
  "No matching passages. AyurParam received the note alone.":["कोई अंश नहीं मिला। AyurParam को केवल नोट भेजा गया था।", "अंशः न प्राप्तः। केवलं लेखः AyurParam प्रति प्रेषितः।"],
  "No pending proposal.":["कोई लंबित प्रारूप नहीं।", "प्रारूपं न शेषम्।"],
  "No score recorded yet":["अभी कोई अंक दर्ज नहीं है", "अद्यापि अङ्कः न लिखितः"],
  "No signed visits yet":["अभी कोई हस्ताक्षरित भेंट नहीं", "हस्ताक्षरितः लेखः नास्ति"],
  "No source-backed fields were extracted. Use manual entry.":["मूल नोट में उपयुक्त जानकारी नहीं मिली। स्वयं भरें।", "मूललेखे समुचितं विवरणं न प्राप्तम्। स्वयं पूरयत।"],
  "Non-serious":["गंभीर नहीं", "अगम्भीरम्"],
  "None":["नहीं", "नास्ति"],
  "Older adult review required.":["वृद्ध व्यक्ति के लिए समीक्षा आवश्यक है।", "वृद्धस्य समीक्षा आवश्यकी।"],
  "Onset":["शुरुआत", "आरम्भः"],
  "Onset cannot follow the visit.":["शुरुआत की तारीख भेंट के बाद की नहीं हो सकती।", "आरम्भः दर्शनात् परं न भवेत्।"],
  "Open SandhiTrack from its published address.":["SandhiTrack को प्रकाशित पते से खोलें।", "प्रकाशितस्थानात् SandhiTrack उद्घाटयत।"],
  "Open check-in":["चेक-इन खोलें", "विवरणपत्रम् उद्घाटयत"],
  "Open report":["रिपोर्ट खोलें", "प्रतिवेदनम् उद्घाटयत"],
  "Open visit notes":["भेंट के नोट खोलें", "परामर्शलेखान् उद्घाटयत"],
  "Open your case notes and follow-up visits.":["अपने नोट और अनुवर्ती भेंट देखें।", "परामर्शलेखान् पुनर्दर्शनानि च पश्यत।"],
  "Original note":["मूल नोट", "मूललेखः"],
  "Original suggested draft":["मूल सुझाया गया प्रारूप", "मूलप्रारूपम्"],
  "Other (type your own)":["अन्य (स्वयं लिखें)", "अन्यत् (लिखत)"],
  "Other concerns":["अन्य समस्याएँ", "अन्यसमस्याः"],
  "Other medicines":["अन्य दवाएँ", "अन्यानि औषधानि"],
  "Other medicines reported":["बताई गई अन्य दवाएँ", "अन्यानि कथितानि औषधानि"],
  "Outcome":["परिणाम", "फलम्"],
  "Outcome data missing":["परिणाम उपलब्ध नहीं", "फलम् अनुपलब्धम्"],
  "Outcome scores":["परिणाम के अंक", "फलाङ्काः"],
  "Pain (0–10)":["दर्द (0–10)", "शूलम् (0–10)"],
  "Pain must be 0–10 or missing.":["दर्द का अंक 0–10 रखें या खाली छोड़ें।", "शूलाङ्कः ०–१० भवेत् अथवा रिक्तः।"],
  "Pain when bending":["मोड़ने पर दर्द", "आकुञ्चने शूलम्"],
  "Partial":["आंशिक", "आंशिकम्"],
  "Password":["पासवर्ड", "गुप्तशब्दः"],
  "Pathya":["पथ्य", "पथ्यम्"],
  "Patient check-in":["रोगी की जानकारी", "रोगिविवरणम्"],
  "Patient-reported NRS 0–10":["रोगी द्वारा दिया गया NRS 0–10", "रोगिणा कथितः NRS 0–10"],
  "Patient-reported function":["रोगी की दैनिक क्षमता", "दैनिकक्रियाशक्तिः"],
  "Pediatric review required.":["बाल रोग विशेषज्ञ की समीक्षा आवश्यक है।", "बालचिकित्सकसमीक्षा आवश्यकी।"],
  "Permission is off for this action. Review case permissions.":["इस कार्य की अनुमति नहीं है। अनुमतियाँ जाँचें।", "अस्य कार्यस्य अनुमतिः नास्ति। अनुमतीः परीक्षध्वम्।"],
  "Permissions changed. Reload before saving.":["अनुमतियाँ बदली हैं। सहेजने से पहले फिर खोलें।", "अनुमतयः परिवर्तिताः। पुनः उद्घाटयत।"],
  "Permissions saved.":["अनुमतियाँ सहेजी गईं।", "अनुमतयः रक्षिताः।"],
  "Planned care":["दर्ज योजना", "योजना"],
  "Please sign in again.":["फिर से प्रवेश करें।", "पुनः प्रविशत।"],
  "Please sign in.":["प्रवेश करें।", "प्रविशत।"],
  "Possible medicine combination needs pharmacist review. No interaction has been confirmed.":["दवाओं के संभावित संयोजन की जाँच फार्मासिस्ट से कराएँ। किसी परस्पर प्रभाव की पुष्टि नहीं हुई है।", "औषधसंयोगस्य औषधज्ञसमीक्षा आवश्यकी। परस्परप्रभावः अप्रमाणितः।"],
  "Practitioner account":["चिकित्सक का खाता", "चिकित्सकस्य खातम्"],
  "Practitioner sign in":["चिकित्सक प्रवेश", "चिकित्सकप्रवेशः"],
  "Practitioner’s rationale":["चिकित्सक का कारण", "कारणम्"],
  "Prakriti":["प्रकृति", "प्रकृतिः"],
  "Pregnancy":["गर्भावस्था", "गर्भावस्था"],
  "Pregnancy requires qualified review.":["गर्भावस्था की जाँच योग्य चिकित्सक से कराएँ।", "गर्भावस्थायाः योग्यसमीक्षा आवश्यकी।"],
  "Prepare draft":["प्रारूप बनाएँ", "प्रारूपं रचयत"],
  "Preparing draft…":["प्रारूप बन रहा है…", "प्रारूपं निर्मीयते…"],
  "Preparing the note assistant… You can enter the visit yourself.":["सहायक तैयार हो रहा है। आप स्वयं भी लिख सकते हैं।", "सहायकः सज्जीभवति। स्वयं लेखितुं शक्नुथ।"],
  "Private check-in link":["निजी चेक-इन लिंक", "निजं सम्पर्कसूत्रम्"],
  "Profile saved.":["प्रोफ़ाइल सहेजी गई।", "परिचयः रक्षितः।"],
  "Rash":["त्वचा पर चकत्ते", "त्वग्विकारः"],
  "Rationale":["कारण", "कारणम्"],
  "Read how passages were selected and tested.":["अंशों के चयन और जाँच के बारे में पढ़ें।", "अंशानां चयनं परीक्षणं च पठत।"],
  "Reason for any missing outcome (e.g. pain not applicable)":["अनुपलब्ध परिणाम का कारण (जैसे दर्द लागू नहीं)", "अनुपलब्धफलस्य कारणम्"],
  "Recent entries":["हाल की प्रविष्टियाँ", "नवीनलेखाः"],
  "Record a decision":["निर्णय दर्ज करें", "निर्णयं लिखत"],
  "Record a revision":["संशोधन दर्ज करें", "संशोधनं लिखत"],
  "Record and sign a decision before linking care and outcomes.":["देखभाल और परिणाम जोड़ने से पहले निर्णय दर्ज कर हस्ताक्षर करें।", "प्रथमं निर्णयं लिखित्वा हस्ताक्षरं कुरुत।"],
  "Record follow-up":["अनुवर्ती भेंट सहेजें", "पुनर्दर्शनं लिखत"],
  "Recorded":["दर्ज किया गया", "लिखितम्"],
  "Recorded by":["दर्ज करने वाले", "लेखकः"],
  "Refresh responses":["उत्तर फिर देखें", "उत्तराणि पश्यत"],
  "Reject draft":["प्रारूप अस्वीकार करें", "प्रारूपं निरस्यत"],
  "Reported pain":["दर्द का अंक", "वेदनाङ्कः"],
  "Reported pain (0–10)":["दर्द (0–10)", "वेदना (0–10)"],
  "Reporting interval":["रिपोर्ट की अवधि", "विवरणकालः"],
  "Request a new check-in link.":["नया लिंक माँगें।", "नूतनं सम्पर्कसूत्रं याचत।"],
  "Request failed.":["अनुरोध पूरा नहीं हुआ।", "अनुरोधः असफलः।"],
  "Research export":["अनुसंधान हेतु निर्यात", "शोधाय निर्यातः"],
  "Responses sent":["उत्तर भेज दिए गए", "उत्तराणि प्रेषितानि"],
  "Review Ama and Agni before any formulation decision.":["औषधि के निर्णय से पहले आम और अग्नि की समीक्षा करें।", "औषधनिर्णयात् पूर्वम् आमम् अग्निं च परीक्षध्वम्।"],
  "Review NSAID history.":["NSAID का इतिहास जाँचें।", "NSAID प्रयोगेतिहासं परीक्षध्वम्।"],
  "Review and acknowledge the safety flags before signing.":["हस्ताक्षर से पहले सुरक्षा संकेतों की समीक्षा और पुष्टि करें।", "हस्ताक्षरात् पूर्वं सुरक्षासूचनाः परीक्ष्य पुष्टिं कुरुत।"],
  "Review anticoagulant or antiplatelet history.":["रक्त का थक्का रोकने वाली दवाओं का इतिहास जाँचें।", "रक्तस्कन्दनरोधकौषधेतिहासं परीक्षध्वम्।"],
  "Review decision":["निर्णय की समीक्षा", "निर्णयसमीक्षा"],
  "Review flags":["समीक्षा संकेत", "समीक्षासूचनाः"],
  "Review steroid history.":["स्टेरॉयड का इतिहास जाँचें।", "स्टेरॉयडप्रयोगेतिहासं परीक्षध्वम्।"],
  "Review the current signed decision first.":["पहले वर्तमान हस्ताक्षरित निर्णय जाँचें।", "प्रथमं हस्ताक्षरितं निर्णयं परीक्षध्वम्।"],
  "Reviewed AyurParam draft":["समीक्षित AyurParam प्रारूप", "परीक्षितम् AyurParam प्रारूपम्"],
  "Reviewer action":["समीक्षक की कार्रवाई", "समीक्षकस्य कार्यम्"],
  "Reviewer name":["समीक्षक का नाम", "समीक्षकस्य नाम"],
  "Revises event":["संशोधित घटना", "संशोधितघटना"],
  "Right knee":["दायाँ घुटना", "दक्षिणजानु"],
  "Ritu":["ऋतु", "ऋतुः"],
  "Ritucharya review is pending.":["ऋतुचर्या की समीक्षा बाकी है।", "ऋतुचर्यासमीक्षा अवशिष्टा।"],
  "Samprapti":["सम्प्राप्ति", "सम्प्राप्तिः"],
  "SandhiTrack can look up wording in its classical source collection. A qualified clinician must review questions about diagnosis, treatment, dosing or safety.":["SandhiTrack शास्त्रीय अंश खोज सकता है। निदान, इलाज, मात्रा या सुरक्षा से जुड़े प्रश्न योग्य चिकित्सक से पूछें।", "SandhiTrack शास्त्रीयांशान् अन्विष्यति। निदानचिकित्सामात्रासुरक्षाविषयकान् प्रश्नान् योग्यचिकित्सकः परीक्षेत।"],
  "SandhiTrack searches a curated local library. AyurParam does not fetch or generate these passages.":["SandhiTrack स्थानीय संग्रह में खोजता है। AyurParam इन अंशों को न तो ढूँढता है, न बनाता है।", "SandhiTrack स्थानीयसङ्ग्रहे अन्वेषणं करोति। AyurParam एतान् अंशान् न अन्विष्यति न च रचयति।"],
  "Save changes":["बदलाव सहेजें", "परिवर्तनानि रक्षत"],
  "Save permissions":["अनुमतियाँ सहेजें", "अनुमतीः रक्षत"],
  "Search":["खोजें", "अन्विष्यत"],
  "Search the collection":["संग्रह में खोजें", "सङ्ग्रहे अन्विष्यत"],
  "Search the local collection in English, Hindi or Sanskrit.":["स्थानीय संग्रह में अंग्रेज़ी, हिन्दी या संस्कृत में खोजें।", "स्थानीयसङ्ग्रहे आङ्ग्लभाषया हिन्दीभाषया संस्कृतेन वा अन्विष्यत।"],
  "Search the local collection separately. Leave the reference blank if no passage supports the finding.":["संग्रह में अलग से खोजें। उपयुक्त अंश न मिले तो संदर्भ खाली छोड़ें।", "सङ्ग्रहे पृथक् अन्विष्यत। उचितांशाभावे सन्दर्भं रिक्तं त्यजत।"],
  "Search wording or an observation":["शब्द या अवलोकन खोजें", "शब्दम् अवलोकनं वा अन्विष्यत"],
  "Select a seriousness value.":["गंभीरता चुनें।", "गाम्भीर्यं चिनुत।"],
  "Select an adherence value.":["अनुपालन चुनें।", "अनुपालनं चिनुत।"],
  "Select synthetic case":["काल्पनिक केस चुनें", "काल्पनिकं वृत्तं चिनुत"],
  "Send responses":["उत्तर भेजें", "उत्तराणि प्रेषयत"],
  "Serious":["गंभीर", "गम्भीरम्"],
  "Seriousness":["गंभीरता", "गाम्भीर्यम्"],
  "Shoola (0–3)":["शूल (0–3)", "शूलम् (0–3)"],
  "Shotha (0–3)":["शोथ (0–3)", "शोथः (0–3)"],
  "Shoulder pain":["कंधे में दर्द", "स्कन्धशूलम्"],
  "Show":["दिखाएँ", "दर्शयत"],
  "Show all passages":["सभी अंश", "सर्वे अंशाः"],
  "Show password":["पासवर्ड दिखाएँ", "गुप्तशब्दं दर्शयत"],
  "Sign decision":["निर्णय पर हस्ताक्षर करें", "निर्णयं हस्ताक्षरयत"],
  "Sign in":["साइन इन", "प्रविशत"],
  "Sign in to open the practitioner workspace.":["कार्यक्षेत्र खोलने के लिए प्रवेश करें।", "कार्यक्षेत्राय प्रविशत।"],
  "Sign out":["साइन आउट", "निर्गच्छत"],
  "Sign the first visit to start this case history.":["इतिहास शुरू करने के लिए पहली भेंट पर हस्ताक्षर करें।", "इतिहासारम्भाय प्रथमे लेखे हस्ताक्षरं कुरुत।"],
  "Sign-in is unavailable. Try again.":["प्रवेश उपलब्ध नहीं है। पुनः प्रयास करें।", "प्रवेशः अनुपलब्धः। पुनः प्रयतध्वम्।"],
  "Signed entries will appear here.":["हस्ताक्षर की गई प्रविष्टियाँ यहाँ दिखेंगी।", "हस्ताक्षरिताः लेखाः अत्र दृश्यन्ते।"],
  "Signing in…":["प्रवेश हो रहा है…", "प्रवेशः क्रियते…"],
  "Simulated consent for this fictional case. Changes revoke unused check-in links.":["इस काल्पनिक केस की डेमो सहमति। बदलाव करने से अप्रयुक्त लिंक रद्द हो जाएँगे।", "काल्पनिकवृत्तस्य अनुमतिः। परिवर्तनेन अप्रयुक्तानि सम्पर्कसूत्राणि निरस्तानि भवन्ति।"],
  "Single use · 30 minutes · fictional data only":["एक बार उपयोग · 30 मिनट · केवल काल्पनिक जानकारी", "एकवारम् · ३० निमेषाः · केवलं काल्पनिकविवरणम्"],
  "Skin and hair":["त्वचा और बाल", "त्वक् केशाश्च"],
  "Skip to workspace":["कार्यस्थल पर जाएँ", "कार्यक्षेत्रं गच्छत"],
  "Sleep":["नींद", "निद्रा"],
  "Sleep difficulty":["नींद की समस्या", "निद्राकष्टम्"],
  "Sore throat":["गले में दर्द", "कण्ठशूलम्"],
  "Sources":["स्रोत", "स्रोतांसि"],
  "Stambha (0–3)":["स्तम्भ (0–3)", "स्तम्भः (0–3)"],
  "Stress":["तनाव", "मानसिकतनावः"],
  "Suspected association":["संभावित संबंध", "सम्भावितसम्बन्धः"],
  "Symptoms and function":["लक्षण और काम करने की क्षमता", "लक्षणानि क्रियाशक्तिश्च"],
  "Synthetic demonstration":["काल्पनिक प्रदर्शन", "काल्पनिकप्रदर्शनम्"],
  "That username is already in use.":["यह उपयोगकर्ता नाम पहले से लिया गया है।", "इदं नाम पूर्वमेव प्रयुक्तम्।"],
  "The Ayurveda":["आयुर्वेद", "आयुर्वेदस्य"],
  "The Ayurveda casebook":["आयुर्वेद केसबुक", "आयुर्वेदवृत्तपुस्तिका"],
  "The CCRAS entry is a protocol heading. Each record links to its source edition.":["CCRAS की प्रविष्टि एक प्रोटोकॉल का शीर्षक है। प्रत्येक अंश के साथ मूल स्रोत का लिंक है।", "CCRAS इत्यस्य प्रविष्टिः प्रोटोकॉलस्य शीर्षकम्। प्रत्येकस्य अंशस्य मूलस्रोतसः सम्पर्कसूत्रम् अस्ति।"],
  "The casebook could not reach the laptop. Check the connection and try again.":["लैपटॉप से संपर्क नहीं हुआ। कनेक्शन जाँचकर दोबारा प्रयास करें।", "सङ्गणकेन सम्पर्कः न जातः। सम्पर्कं परीक्ष्य पुनः प्रयतध्वम्।"],
  "The decision has changed. Reload the case and review again.":["निर्णय बदल गया। केस फिर खोलकर जाँचें।", "निर्णयः परिवर्तितः। पुनः उद्घाट्य परीक्षध्वम्।"],
  "The draft could not be prepared. You can still enter the fields yourself.":["प्रारूप नहीं बन पाया। स्वयं भरें।", "प्रारूपं न सिद्धम्। स्वयं पूरयत।"],
  "The host needs to connect the SandhiTrack laptop.":["होस्ट को SandhiTrack लैपटॉप जोड़ना होगा।", "सञ्चालकेन SandhiTrack सङ्गणकः संयोजनीयः।"],
  "The laptop service is unavailable. Check the connection and try again.":["लैपटॉप सेवा उपलब्ध नहीं है। कनेक्शन जाँचकर फिर प्रयास करें।", "सङ्गणकसेवा अनुपलब्धा। सम्पर्कं परीक्ष्य पुनः प्रयतध्वम्।"],
  "The note changed during extraction. Extract the updated note.":["नोट बदल गया है। फिर से प्रारूप बनाएँ।", "लेखः परिवर्तितः। पुनः प्रारूपं रचयत।"],
  "The sign-in session could not be verified.":["प्रवेश की पुष्टि नहीं हुई।", "प्रवेशः न प्रमाणितः।"],
  "The visit was already saved with different data. Reload the case.":["भेंट अलग जानकारी के साथ सहेजी गई थी। केस दोबारा खोलें।", "दर्शनम् अन्यविवरणेन रक्षितम्। पुनः उद्घाटयत।"],
  "This draft does not match the source note or has already been reviewed.":["प्रारूप नोट से मेल नहीं खाता या समीक्षा हो चुकी है।", "प्रारूपं मूललेखेन न समं पूर्वमेव परीक्षितं वा।"],
  "This is a fictional demonstration case.":["यह एक काल्पनिक केस है।", "इदं काल्पनिकं वृत्तम्।"],
  "This name appears on visits you sign.":["हस्ताक्षर की गई प्रविष्टियों पर यह नाम दिखेगा।", "हस्ताक्षरितेषु लेखेषु एतन्नाम दृश्यते।"],
  "Unassessed":["मूल्यांकन नहीं हुआ", "अपरीक्षितम्"],
  "Under 18":["18 वर्ष से कम", "१८ वर्षेभ्यः न्यूनम्"],
  "Unknown":["पता नहीं", "अज्ञातम्"],
  "Unknown case.":["केस नहीं मिला।", "वृत्तं न प्राप्तम्।"],
  "Unsigned manual entry":["बिना हस्ताक्षर की प्रविष्टि", "अहस्ताक्षरितः लेखः"],
  "Urinary symptoms":["पेशाब की समस्या", "मूत्रविकाराः"],
  "Use 3–24 letters, numbers, dots, dashes or underscores for your username.":["नाम में 3–24 अंग्रेज़ी अक्षर, अंक, बिंदु, डैश या अंडरस्कोर रखें।", "नाम्नि ३–२४ आङ्ग्लवर्णान् अङ्कान् बिन्दून् रेखाः वा प्रयुञ्जत।"],
  "Use at least 10 characters.":["कम से कम 10 अक्षर लिखें।", "न्यूनातिन्यूनं दश वर्णान् लिखत।"],
  "Use latest responses":["नवीनतम उत्तर भरें", "नवीनतमानि उत्तराणि योजयत"],
  "Use sample note":["नमूना भरें", "उदाहरणं पश्यत"],
  "Use source context for drafting":["प्रारूप में स्रोत जोड़ें", "स्रोतांसि योजयत"],
  "Use this account to review and sign visits.":["इस खाते से भेंट के नोट जाँचें और हस्ताक्षर करें।", "अनेन खातेन लेखान् परीक्ष्य हस्ताक्षरं कुरुत।"],
  "Username":["उपयोगकर्ता नाम", "उपयोक्तृनाम"],
  "View history":["इतिहास देखें", "इतिहासं पश्यत"],
  "View signed entry":["हस्ताक्षरित प्रविष्टि देखें", "हस्ताक्षरितं लेखं पश्यत"],
  "View source edition":["मूल संस्करण देखें", "मूलसंस्करणं पश्यत"],
  "Visit date":["भेंट की तारीख", "दर्शनदिनाङ्कः"],
  "Visit history":["भेंट का इतिहास", "परामर्शेतिहासः"],
  "Visit notes":["भेंट के नोट", "परामर्शविवरणम्"],
  "Visit notes and follow-up":["भेंट के नोट और अनुवर्ती भेंट", "परामर्शलेखाः पुनर्दर्शनं च"],
  "WOMAC total (0–96)":["WOMAC कुल (0–96)", "WOMAC योगः (0–96)"],
  "We couldn’t prepare a draft from this note. Try up to nine short sentences or enter the fields yourself.":["प्रारूप नहीं बन सका। अधिकतम नौ छोटे वाक्य लिखें या स्वयं भरें।", "प्रारूपं न सिद्धम्। नवपर्यन्तानि लघुवाक्यानि लिखत अथवा स्वयं पूरयत।"],
  "What did you observe? Record the plan and your reason for it.":["आपने क्या देखा? योजना और उसका कारण लिखें।", "किम् अवलोकितम्? योजनां कारणं च लिखत।"],
  "Where do the passages come from?":["ये अंश कहाँ से आए हैं?", "एते अंशाः कुतः आगताः?"],
  "Wrist or hand pain":["कलाई या हाथ में दर्द", "मणिबन्धे हस्ते वा शूलम्"],
  "Yes":["हाँ", "आम्"],
  "Yoga":["योग", "योगः"],
  "casebook":["केसबुक", "वृत्तपुस्तिका"],
  "events":["घटनाएँ", "घटनाः"],
  "passages":["अंश", "अंशाः"]
 };
 const picker=document.getElementById("language");
 if(!picker)return;
 const saved=localStorage.getItem("language");
 picker.value=["en","hi","sa"].includes(saved)?saved:"en";
 const original=new WeakMap(), attributes=new WeakMap();
 const translated=key=>picker.value==="en"||!Object.hasOwn(terms,key)?key:terms[key][picker.value==="hi"?0:1];
 function localize(key){
  if(!key||picker.value==="en")return key;
  if(Object.hasOwn(terms,key))return translated(key);
  for(const prefix of ["Account options for","Reported pain","Linked to the decision signed on","Could not open the workspace."]){
   if(key.startsWith(prefix+" "))return translated(prefix)+" "+localize(key.slice(prefix.length+1));
  }
  if(/^\d+ (events|passages)$/.test(key))return key.replace(/events|passages/,translated);
  if(/^(Check the .+ field|Check \w+ \(|\w+ must be between|Invalid isoformat)/.test(key))return translated("Check the form and try again.");
  if(key.includes(". ")){
   const parts=key.split(/(?<=\.) /);
   if(parts.every(part=>Object.hasOwn(terms,part)))return parts.map(translated).join(" ");
  }
  return key;
 }
 const selector="h1,h2,h3,button,label,summary,[data-copy],.notice small,span[id^='label-'],option,dt,.event-type,.entry-heading strong,.kicker,.pill,.helper,.trend-empty,.cardhead p,.error,.statusbox,.empty p,.signin-foot,.book-title,.book-edition,.skip,#authIntro,#announce,#error,#flags,.flagitem,.flagitem strong,#draftAvailability,.sourceurl,.clinical p,.sub";
 function translate(){
  document.documentElement.lang=picker.value;
  for(const el of document.querySelectorAll(selector)){
   if(el.closest("#language,[data-verbatim]")||(el.closest(".case-picker")&&el.value!=="new"))continue;
   if(el.closest(".sourceitem")&&!el.matches(".sourceurl"))continue;
   for(const node of el.childNodes){
    if(node.nodeType!==3)continue;
    const text=node.nodeValue.trim();
    if(!text)continue;
    if(!original.has(node))original.set(node,text);
    const value=localize(original.get(node));
    if(value===text)continue;
    if(el.tagName==="OPTION"&&!el.hasAttribute("value"))el.value=original.get(node);
    node.nodeValue=node.nodeValue.replace(text,()=>value);
   }
  }
  for(const el of document.querySelectorAll("[aria-label],[placeholder],optgroup")){
   let keys=attributes.get(el);
   if(!keys){keys={};attributes.set(el,keys);}
   for(const attr of ["aria-label","placeholder","label"]){
    if(!el.hasAttribute(attr))continue;
    const current=el.getAttribute(attr);
    if(!keys[attr]||current!==keys[attr].value)keys[attr]={key:current};
    const value=localize(keys[attr].key);
    keys[attr].value=value;
    if(current!==value)el.setAttribute(attr,value);
   }
  }
  const interval=document.querySelector('input[name="interval"]');
  if(interval&&["At this visit",...terms["At this visit"]].includes(interval.value))
   interval.value=translated("At this visit");
  const title=document.querySelector("#title,#authTitle,#checkin h1");
  if(title){
   const target="SandhiTrack · "+title.textContent;
   if(document.title!==target)document.title=target;
  }
 }
 picker.onchange=()=>{localStorage.setItem("language",picker.value);translate();};
 new MutationObserver(translate).observe(document.body,{childList:true,subtree:true,attributes:true,attributeFilter:["aria-label"]});
 translate();
})();
