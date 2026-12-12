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
    await page.getByRole("button",{name:"+ New case"}).click();
    await page.getByLabel("Fictional name").fill("Demo Test");
    await page.getByLabel("This is a fictional").check();
    await page.getByRole("button",{name:"Create case"}).click();
    await page.waitForFunction(()=>document.querySelector("#caseSelect")?.selectedOptions[0].text==="Demo Test");
    await page.getByRole("button",{name:"Use sample note"}).click();
    if(process.env.SANDHI_TEST_LIVE_MODEL==="1"){
      await page.getByRole("button",{name:"Prepare draft"}).click({timeout:180000});
      await page.getByText("Draft for review",{exact:true}).waitFor({timeout:180000});
    } else {
      await page.getByRole("button",{name:"Enter manually"}).click();
    }
    await page.getByLabel("Finding",{exact:true}).fill("Pain when bending the knee.");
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
    await page.goto(url+"/report");
    await page.getByRole("heading",{name:"Retrieval and citation fidelity"}).waitFor();
    if(process.env.SANDHI_REPORT_PDF) await page.pdf({path:process.env.SANDHI_REPORT_PDF,preferCSSPageSize:true,printBackground:true});
    assert.deepEqual(errors,[]);
    console.log("PASS: case creation, citation review, sign-off, follow-up, adverse event, history, lookup, refusal, persistence, mobile layout and report.");
  } finally {
    if(browser)await browser.close();
    if(app.exitCode===null){const exited=once(app,"exit");app.kill();await exited;}
    for(const name of fs.readdirSync(dir)){fs.unlinkSync(path.join(dir,name));}
    fs.rmdirSync(dir);
  }
}
main().catch(err=>{console.error(err);process.exitCode=1;});
