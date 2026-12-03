import fs from "node:fs/promises";
import {chromium} from "playwright";

const base = "https://falsum-evidence-lab.vercel.app";
const sourceCommit = "6d288f4f9628a9efb436ce0e9178d8e2d60596c2";
const out = "dom-kit";
await fs.mkdir(out,{recursive:true});
const fontPath = process.env.ANTON_FONT_PATH || "/tmp/Anton-Regular.ttf";
const fontStyle = `:root{--display:"Anton",Impact,"Arial Narrow","Helvetica Neue",Arial,sans-serif!important}html{scroll-behavior:auto!important}.hero h1,#headline,#main-heading{line-height:.96!important}.case-hero h3,.scene h2{line-height:.98!important}.section-head h2,.bottom h2{line-height:.98!important}.metric strong{line-height:.98!important}.verdict-word{line-height:1.05!important}`;
await fs.copyFile(fontPath,out+"/Anton-Regular.ttf");
if(process.env.ANTON_LICENSE_PATH) await fs.copyFile(process.env.ANTON_LICENSE_PATH,out+"/Anton-OFL.txt");
const browser = await chromium.launch({headless:true});
const page = await browser.newPage({viewport:{width:1920,height:920},deviceScaleFactor:1});
page.setDefaultTimeout(20000);
const states = [];

async function open(route) {
  const response = await page.goto(base+route,{waitUntil:"networkidle",timeout:60000});
  if (!response || response.status() !== 200) throw Error(route+" HTTP "+response?.status());
  await page.evaluate(()=>document.querySelectorAll("meta[http-equiv='Content-Security-Policy']").forEach(node=>node.remove()));
  await page.addStyleTag({content:fontStyle});
  await page.evaluate(()=>document.fonts.load("900 100px Anton"));
  await page.evaluate(()=>document.fonts.ready);
}
async function snap(name, selectors=[]) {
  const info = await page.evaluate((selectors)=>{
    const rect = s => {
      const node = document.querySelector(s);
      if (!node) return null;
      const r = node.getBoundingClientRect();
      return {x:r.x+scrollX,y:r.y+scrollY,w:r.width,h:r.height,text:(node.innerText||node.textContent||"").trim().slice(0,180)};
    };
    const copy = document.documentElement.cloneNode(true);
    copy.querySelectorAll("script,meta[http-equiv='Content-Security-Policy']").forEach(n=>n.remove());
    const inputs=document.querySelectorAll("input,textarea,select");
    const clones=copy.querySelectorAll("input,textarea,select");
    inputs.forEach((node,i)=>{
      const clone=clones[i]; if(!clone)return;
      if(node.tagName==="TEXTAREA") clone.textContent=node.value;
      else if(node.tagName==="SELECT") [...clone.options].forEach((o,j)=>o.toggleAttribute("selected",j===node.selectedIndex));
      else {clone.setAttribute("value",node.value);clone.toggleAttribute("checked",node.checked);}
    });
    return {
      html:"<!doctype html>"+copy.outerHTML,
      width:innerWidth,height:document.documentElement.scrollHeight,viewportHeight:innerHeight,scrollY,
      targets:Object.fromEntries(selectors.map(s=>[s,rect(s)])),
      title:document.title,pathname:location.pathname,
      verdict:document.querySelector("#verdict")?.getAttribute("data-result")||null,
      verdictWord:document.querySelector("#verdict-word")?.textContent?.trim()||null
    };
  },selectors);
  const missing=Object.entries(info.targets).filter(([,r])=>!r).map(([s])=>s);
  if(missing.length) throw Error(name+" missing required targets: "+missing.join(", "));
  await fs.writeFile(out+"/"+name+".html",info.html);
  delete info.html;
  await page.screenshot({path:out+"/"+name+".png",animations:"disabled"});
  states.push({name,...info});
  return info;
}
async function scrollTo(selector) {
  await page.locator(selector).scrollIntoViewIfNeeded();
  await page.waitForTimeout(450);
}
async function verify(expected) {
  await page.locator("#verify").click();
  await page.waitForFunction(expected=>document.querySelector("#verdict")?.getAttribute("data-result")===expected,expected,{timeout:10000});
  const actual=await page.locator("#verdict").getAttribute("data-result");
  if(actual!==expected) throw Error("Expected "+expected+", got "+actual);
}
try {
  // Main review site: real home navigation and the evidence-led review challenge.
  await open("/");
  for (const [selector,expected] of [
    ["#real-feature-heading","REAL CODE. REAL VERDICTS."],
    ["#application-feature-heading","APPLICATION EVIDENCE."]
  ]) {
    const actual=(await page.locator(selector).innerText()).trim();
    if(actual!==expected) throw Error("Homepage mismatch at "+selector+": "+actual);
  }
  await snap("home",[".nav",".navlinks","#real-feature-heading","#application-feature-heading",'a[href="/witness/"]']);
  await scrollTo("#challenge");
  await snap("home-review",["#main-heading","#stage-view","#answer-a","#answer-b","#show-proof"]);
  await page.locator("#answer-b").click();
  await snap("home-answer",["#main-heading","#answer-b","#feedback","#show-proof"]);
  await page.locator("#show-proof").click();
  await page.locator("#proof").waitFor({state:"visible"});
  await page.waitForTimeout(450);
  await snap("home-proof",["#proof","#proof-before-title","#proof-after-title","#proof-control"]);

  // Real Cases: current unified witness page and actual, source-bound verdict states.
  await open("/witness/");
  await snap("witness-hero",[".nav","#hero-title",".metric-strip","#workbench"]);
  await scrollTo("#workbench");
  await snap("workbench",["#workbench-title","#case-list","#case-title","#revision-parent","#revision-fixed","#claim-list","#integrity-original","#verify"]);
  await page.locator("#case-list .case-button").first().click();
  await page.locator("#revision-parent").click();
  await page.locator("#integrity-original").click();
  await snap("parent-selected",["#case-title","#revision-parent","#claim-list","#integrity-original","#verify"]);
  await verify("CONTRADICTED");
  await snap("parent-result",["#verdict","#verdict-word","#verdict-message","#observed"]);
  await page.locator("#revision-fixed").click();
  await snap("fixed-selected",["#revision-parent","#revision-fixed","#verify"]);
  await verify("SUPPORTED");
  await snap("fixed-result",["#verdict","#verdict-word","#verdict-message","#observed"]);
  await page.locator("#integrity-tampered").click();
  await snap("tampered-selected",["#integrity-original","#integrity-tampered","#verify"]);
  await verify("ABSTAIN");
  await snap("tampered-result",["#verdict","#verdict-word","#verdict-message","#observed"]);
  await page.locator("#integrity-original").click();
  await page.locator('#claim-list button[data-claim="CONFIRMED_PRODUCTION_EXPLOIT"]').click();
  await snap("overclaim-selected",["#claim-list",'#claim-list button[data-claim="CONFIRMED_PRODUCTION_EXPLOIT"]',"#verify"]);
  await verify("ABSTAIN");
  await snap("overclaim-result",["#verdict","#verdict-word","#verdict-message","#observed"]);
  await scrollTo("#run-link");
  await snap("provenance",["#receipt","#source-link","#test-link","#run-link"]);
  await scrollTo("#boundary");
  await snap("boundary",["#boundary","#bottom-heading"]);

  // Recorded model evidence: actual package/version controls and score states.
  await open("/proof/");
  await page.locator("#package-tabs").waitFor({state:"visible"});
  await snap("proof-hero",[".navright","#headline",".stats","#package-tabs",".analysis"]);
  await page.locator("#version-1").click();
  await snap("proof-fixed",["#package-title","#version-0","#version-1","#catalogue-answer","#selected","#expected","#score-a","#score-b","#verdict"]);
  await page.locator('#package-tabs button[data-project="1"]').click();
  await snap("proof-second-package",["#package-title","#version-0","#version-1","#catalogue-answer","#selected","#expected","#score-a","#score-b","#verdict"]);

  // Compare: actual source-controlled comparison page, not a mockup.
  await open("/compare/");
  await snap("compare-hero",[".nav","#hero-title",".metrics","#explore-title","#project-tabs"]);
  await scrollTo("#project-tabs");
  await snap("compare-workbench",["#project-tabs","#source-project","#revision-parent","#revision-fixed","#case-question","#model-answer","#source-answer","#verdict"]);
  await page.locator('#project-tabs button[data-case="1"]').click();
  await snap("compare-second-project",["#source-project","#revision-parent","#revision-fixed","#case-question","#model-answer","#source-answer","#verdict"]);
  await page.locator('[data-revision="1"]').click();
  await snap("compare-fixed",["#source-project","#revision-parent","#revision-fixed","#case-question","#model-answer","#source-answer","#verdict"]);

  const manifest = {
    source_commit:sourceCommit,
    source:base,
    captured_at:new Date().toISOString(),
    viewport:{width:1920,height:920,deviceScaleFactor:1},
    display_font:"Anton (SIL Open Font License; installed for deterministic Chromium capture and included with the DOM kit)",
    privacy_audit:"No credentials, private keys, real customer records or account identifiers are part of the captured pages. Fictional guided-review examples remain visibly labelled fictional.",
    state_count:states.length,
    states,
    notes:[
      "All snapshots are rendered DOM from the deployed production site.",
      "Inline CSS and current interactive text/state are preserved; scripts and CSP are removed only so the snapshots can be rendered deterministically in the film engine.",
      "Verdicts are real source-bound recorded outcomes, not portrayed as live AI inference.",
      "Capture is isolated to this video-production branch; no production files are changed."
    ]
  };
  await fs.writeFile(out+"/manifest.json",JSON.stringify(manifest,null,2));
  console.log("Captured "+states.length+" verified current UI states from "+sourceCommit);
} finally {
  await browser.close();
}
