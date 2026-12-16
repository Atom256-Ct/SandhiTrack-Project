// Optional Chromium smoke test, always uses a fresh, fictional database.
const { chromium, webkit, devices } = require("playwright");
const { spawn } = require("node:child_process");
const { once } = require("node:events");
const assert = require("node:assert/strict");
const fs = require("node:fs");
const os = require("node:os");
const path = require("node:path");
const root = path.resolve(__dirname, "..");
async function main() {
  const dir = fs.mkdtempSync(path.join(os.tmpdir(), "sandhitrack-ui-"));
  const app = spawn(process.env.PYTHON || "python", ["-u", "app.py", "--port", "0"], {
    cwd:root, env:{...process.env,SANDHITRACK_DB:path.join(dir,"browser.db")}, windowsHide:true
  });
  let browser;
  try {
    const [line] = await once(app.stdout,"data");
    const url = String(line).match(/http:\/\/127\.0\.0\.1:\d+/)[0];
    const device=devices[process.env.SANDHI_DEVICE];
    if(process.env.SANDHI_DEVICE && !device)throw Error("Unknown test device");
    const engine=device?.defaultBrowserType==="webkit"?webkit:chromium;
    browser = await engine.launch({executablePath:engine===chromium?process.env.CHROME_PATH:undefined,headless:true});
    const page = await browser.newPage(device||{viewport:{width:1360,height:900}});
    const errors=[];
    page.on("pageerror",e=>errors.push(e.message));
    await page.goto(url);
    await page.getByRole("heading",{name:"Practitioner sign in"}).waitFor();
    if(process.env.SANDHI_QA_DIR)await page.screenshot({path:path.join(process.env.SANDHI_QA_DIR,"signin.png")});
    const manifest=await (await page.request.get(url+"/app.webmanifest")).json();
    assert.equal(manifest.display,"standalone");
    for(const icon of manifest.icons)assert.ok((await page.request.get(url+icon.src)).ok());
    await page.getByRole("button",{name:"Create an account"}).click();
    await page.getByLabel("Display name").fill("Demo reviewer");
    await page.getByLabel("Username",{exact:true}).fill("demo.reviewer");
    await page.getByLabel("Password",{exact:true}).fill("fictional-browser-test");
    await page.getByRole("button",{name:"Show password"}).click();
    assert.equal(await page.locator("#authPassword").getAttribute("type"),"text");
    await page.getByRole("button",{name:"Hide password"}).click();
    const startup=page.waitForResponse(r=>r.url()===url+"/api/drafting/start" && r.request().method()==="POST");
    await page.getByRole("button",{name:"Create account",exact:true}).click();
    assert.equal((await startup).status(),200);
    await page.getByRole("button",{name:"Use sample note"}).waitFor();
    const account=page.getByRole("button",{name:/Account options/});
    await account.focus();
    await account.press("Enter");
    await page.getByRole("button",{name:"My profile"}).waitFor();
    await page.keyboard.press("Escape");
    assert.equal(await account.getAttribute("aria-expanded"),"false");
    assert.ok(await account.evaluate(el=>el===document.activeElement));
    await account.click();
    if(process.env.SANDHI_QA_DIR)await page.screenshot({path:path.join(process.env.SANDHI_QA_DIR,"account-menu.png")});
    await page.locator(".masthead .brand").click();
    assert.equal(await account.getAttribute("aria-expanded"),"false");
    if(device){
      assert.ok(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth),"Case chart overflows viewport");
      const nav=await page.locator("#nav").boundingBox();
      assert.ok(nav.y+nav.height >= page.viewportSize().height-2,"Tab bar must be reachable at the bottom");
    }
    if(process.env.SANDHI_QA_DIR) await page.screenshot({path:path.join(process.env.SANDHI_QA_DIR,"desktop.png")});
    await page.getByLabel("Select synthetic case").selectOption({label:"+ Add another complaint"});
    assert.equal(await page.getByLabel("Select synthetic case").inputValue(),"ST-001");
    await page.getByLabel("Fictional name").fill("Custom Test");
    assert.equal(await page.locator("#complaint optgroup option").count(),41);
    await page.getByLabel("Main complaint").selectOption("custom");
    await page.getByLabel("Describe the complaint").fill("Voice change after rehearsal");
    await page.getByLabel("This is a fictional").check();
    await page.getByRole("button",{name:"Create case",exact:true}).click();
    await page.getByText("Voice change after rehearsal",{exact:false}).waitFor();
    await page.getByRole("button",{name:"Use sample note"}).click();
    assert.match(await page.locator("#note").inputValue(),/Voice change after rehearsal/);
    if(process.env.SANDHI_TEST_LIVE_MODEL==="1"){
      await page.getByRole("button",{name:"Prepare draft"}).click({timeout:45000});
      const reason=page.locator('textarea[name="rationale"]');
      await reason.waitFor({timeout:25000});
      assert.equal(await reason.inputValue(),"The diary records how symptoms affect daily activities.");
      await page.getByRole("button",{name:"Reject draft"}).click();
      await page.getByRole("button",{name:"Use sample note"}).waitFor();
    }
    const noteText=await page.locator("#note").inputValue();
    for(const [lang,label] of [["hi","कंधे में दर्द"],["sa","स्कन्धशूलम्"]]){
      await page.locator("#language").selectOption(lang);
      await page.locator("#newCase").click();
      assert.equal(await page.locator('#complaint option[value="Shoulder pain"]').textContent(),label);
      assert.ok((await page.locator("#complaint optgroup option").allTextContents()).every(x=>/[ऀ-ॿ]/.test(x)));
      await page.locator("#complaint").selectOption({label});
      assert.equal(await page.locator("#complaint").inputValue(),"Shoulder pain");
      await page.locator("#closeDialog").click();
      assert.equal(await page.locator("#note").inputValue(),noteText);
    }
    await page.locator("#language").selectOption("en");
    await page.getByRole("button",{name:"+ New case"}).click();
    assert.equal(await page.getByLabel("Describe the complaint").isVisible(),false);
    await page.getByLabel("Fictional name").fill("Demo Test");
    await page.getByLabel("Main complaint").selectOption("Shoulder pain");
    await page.getByLabel("This is a fictional").check();
    await page.getByRole("button",{name:"Create case"}).click();
    await page.waitForFunction(()=>document.querySelector("#caseSelect")?.selectedOptions[0].text==="Demo Test");
    const demos=[
      ["Sandhigata Vata demo",/Vata-Kapha/],
      ["Hindi / Sanskrit demo",/दक्षिण जानु/],
      ["Vata-Pitta clean demo",/Vata-Pitta/],
      ["Safety block demo",/atrial fibrillation/]
    ];
    for(const [label,expected] of demos){
      await page.getByRole("button",{name:label,exact:true}).click();
      assert.match(await page.locator("#note").inputValue(),expected);
      assert.equal(await page.getByLabel("Use source context for drafting").isChecked(),true);
    }
    for(const lang of ["hi","sa"]){
      await page.locator("#language").selectOption(lang);
      const labels=await page.locator('.note-heading [data-act^="demo"]').allTextContents();
      assert.equal(labels.length,demos.length);
      assert.ok(labels.every(label=>/[ऀ-ॿ]/.test(label)));
      assert.ok(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth),"Demo buttons overflow");
    }
    await page.locator("#language").selectOption("en");
    await page.getByRole("button",{name:"Use sample note"}).click();
    assert.match(await page.locator("#note").inputValue(),/shoulder pain/i);
    if(process.env.SANDHI_TEST_LIVE_MODEL==="1"){
      await page.locator("#note").fill("Pain with shoulder flexion. Review the diary. The earlier record is incomplete.");
      await page.getByLabel("Use source context").check();
      await page.getByRole("button",{name:"Prepare draft"}).click({timeout:180000});
      await page.getByText("Draft for review",{exact:true}).waitFor({timeout:180000});
      const context=page.getByText("Context for this draft",{exact:true});
      await context.click({timeout:10000});
      const quotes=page.locator(".draft-context article");
      assert.ok((await quotes.count())>=1 && (await quotes.count())<=3);
      await context.click();
    } else {
      await page.getByRole("button",{name:"Enter manually"}).click();
    }
    await page.getByLabel("Finding",{exact:true}).fill("Pain with shoulder flexion.");
    await page.getByLabel("Planned care").fill("Review diary.");
    await account.click();
    await page.getByRole("button",{name:"My profile"}).click();
    const profile=page.getByRole("dialog",{name:"My profile"});
    assert.equal(await profile.getByLabel("Username").inputValue(),"demo.reviewer");
    if(device && page.viewportSize().width<=660){
      await profile.evaluate(el=>Promise.all(el.getAnimations().map(animation=>animation.finished)));
      const bounds=await profile.boundingBox();
      assert.ok(Math.abs(bounds.y+bounds.height-page.viewportSize().height)<3,`Profile sheet bottom ${bounds.y+bounds.height}, viewport ${page.viewportSize().height}`);
    }
    await profile.getByLabel("Display name").fill("Demo practitioner");
    await profile.getByRole("button",{name:"Save changes"}).click();
    await profile.waitFor({state:"hidden"});
    assert.equal(await page.getByLabel("Planned care").inputValue(),"Review diary.");
    await page.getByLabel("Practitioner’s rationale").fill("Compare observations across visits.");
    await page.getByRole("button",{name:"Find candidate passages"}).click();
    await page.getByLabel("Candidate passage").selectOption("CS-CI-28-37");
    await page.getByLabel("I checked the quoted passage").check();
    assert.equal(await page.getByLabel("Reviewer name").inputValue(),"Demo practitioner");
    await page.getByLabel("I reviewed the source note").check();
    // Simulate one review reminder, then let the real server check the next submission.
    await page.route("**/api/cases/*/safety",route=>route.fulfill({
      json:{status:"review",flags:[{message:"Fictional review reminder."}]}
    }),{times:1});
    await page.getByRole("button",{name:"Sign decision"}).click();
    await page.locator('input[name="safety_reviewed"]:focus').waitFor({timeout:5000});
    await page.locator('input[name="safety_reviewed"]').check();
    await page.getByRole("button",{name:"Sign decision"}).click();
    await page.getByRole("heading",{name:"Visit history"}).waitFor();
    await page.getByText("View signed entry",{exact:true}).click();
    await page.getByRole("link",{name:"View source edition"}).waitFor();
    await page.getByRole("button",{name:"Follow-up",exact:true}).click();
    await page.getByLabel("Care actually received").fill("Diary completed.");
    await page.getByLabel("Reported pain").fill("3");
    await page.getByLabel("Patient-reported function").fill("Paused once on the stairs.");
    await page.getByLabel("A suspected adverse event").check();
    await page.getByLabel("Date of onset").fill("2026-11-10");
    await page.getByLabel("Event and suspected association").fill("Fictional symptom with uncertain relation.");
    await page.getByLabel("Reviewer action").fill("Flagged for review.");
    await page.getByRole("button",{name:"Record follow-up",exact:true}).click();
    await page.getByRole("heading",{name:"Visit history"}).waitFor();
    assert.equal(await page.locator("#eventList .event").count(),4);
    if(process.env.SANDHI_QA_DIR)await page.screenshot({path:path.join(process.env.SANDHI_QA_DIR,"history.png")});
    await page.locator("#filter").selectOption("Adverse event");
    assert.equal(await page.locator("#eventList .event").count(),1);
    await page.getByRole("button",{name:"Sources",exact:true}).click();
    const summary=page.getByText("Where do the passages come from?",{exact:true});
    await summary.click();
    const expectedBooks=process.env.SANDHI_TEST_HOSTED==="1"?4:6;
    const expectedRecords=process.env.SANDHI_TEST_HOSTED==="1"?26:38;
    assert.equal(await page.locator(".source-breakdown li").count(),expectedBooks);
    assert.equal(await page.locator("#results article").count(),expectedRecords);
    const counts=await page.locator(".source-breakdown strong").allTextContents();
    assert.equal(counts.reduce((total,v)=>total+Number(v),0),await page.locator("#results article").count());
    assert.equal(await page.locator('a[href="/sources"]').count(),0);
    await page.getByRole("button",{name:"Dry cough",exact:true}).click();
    await page.locator("#results").getByText("dry and frequent coughs",{exact:true}).waitFor();
    await page.getByRole("button",{name:"Knee swelling",exact:true}).click();
    await page.locator("#results").getByText("painful swelling in the knee-joints",{exact:true}).waitFor();
    assert.equal(await page.getByLabel("Search the collection").inputValue(),"Knee swelling");
    await page.getByRole("button",{name:"Show all passages"}).click();
    assert.equal(await page.getByLabel("Search the collection").inputValue(),"");
    await page.getByLabel("Search the collection").fill("What dose should I take?");
    await page.getByRole("button",{name:"Search",exact:true}).click();
    await page.getByText("SandhiTrack can look up wording",{exact:false}).waitFor();
    await page.getByLabel("Search the collection").fill("Bluetooth");
    await page.getByRole("button",{name:"Search",exact:true}).click();
    await page.getByText("No matching passage in this collection.").waitFor();
    await page.setViewportSize({width:390,height:844});
    await page.getByRole("button",{name:"Visit notes",exact:true}).click();
    assert.ok(await page.evaluate(()=>document.documentElement.scrollWidth<=window.innerWidth),"Mobile viewport overflow");
    if(process.env.SANDHI_QA_DIR) await page.screenshot({path:path.join(process.env.SANDHI_QA_DIR,"mobile.png")});
    await page.reload();
    await page.getByRole("button",{name:"Use sample note"}).waitFor();
    await page.getByLabel("Select synthetic case").selectOption({label:"Demo Test"});
    await page.getByRole("button",{name:"History",exact:true}).click();
    await page.waitForFunction(()=>document.querySelectorAll("#eventList .event").length===4);
    await account.click();
    await page.getByRole("button",{name:"Sign out"}).click();
    await page.getByRole("heading",{name:"Practitioner sign in"}).waitFor();
    assert.ok(await page.evaluate(()=>document.documentElement.scrollWidth<=window.innerWidth),"Mobile sign-in overflow");
    await page.getByLabel("Username",{exact:true}).fill("demo.reviewer");
    await page.getByLabel("Password",{exact:true}).fill("fictional-browser-test");
    await page.locator("#authForm").getByRole("button",{name:"Sign in",exact:true}).click();
    await page.getByRole("button",{name:"Use sample note"}).waitFor();
    assert.equal(await account.getAttribute("aria-label"),"Account options for Demo practitioner");
    await page.locator("#language").selectOption("hi");
    await page.getByRole("button",{name:"अनुवर्ती भेंट",exact:true}).click();
    await page.locator("#language").selectOption("en");
    await page.getByRole("button",{name:"Create check-in link"}).click();
    const invite=await page.locator("#invitation a").getAttribute("href");
    const participant=await browser.newPage();
    await participant.goto(invite);
    await participant.getByLabel("Daily activity").fill("Demo walk in the park.");
    await participant.getByRole("button",{name:"Send responses"}).click();
    await participant.getByRole("heading",{name:"Responses sent"}).waitFor();
    await participant.close();
    await page.getByRole("button",{name:"Refresh responses"}).click();
    await page.getByRole("button",{name:"Use latest responses"}).click();
    assert.equal(await page.getByLabel("Patient-reported function").inputValue(),"Demo walk in the park.");
    await page.goto(url+"/report");
    await page.getByRole("heading",{name:"Retrieval and citation fidelity"}).waitFor();
    if(process.env.SANDHI_REPORT_PDF) await page.pdf({path:process.env.SANDHI_REPORT_PDF,preferCSSPageSize:true,printBackground:true});
    assert.deepEqual(errors,[]);
    console.log("PASS: participant check-in, language change, case creation, citation review, sign-off, follow-up, adverse event, history, lookup, refusal, persistence, mobile layout and report.");
  } finally {
    if(browser)await browser.close();
    if(app.exitCode===null){const exited=once(app,"exit");app.kill();await exited;}
    if(path.dirname(dir)===path.resolve(os.tmpdir()) && path.basename(dir).startsWith("sandhitrack-ui-"))fs.rmSync(dir,{recursive:true,force:true});
  }
}
main().catch(err=>{console.error(err);process.exitCode=1;});
