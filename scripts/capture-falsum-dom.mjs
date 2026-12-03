import fs from "node:fs/promises";
import {chromium} from "playwright";
const base="https://falsum-evidence-lab.vercel.app";
const out="dom-kit"; await fs.mkdir(out,{recursive:true});
const browser=await chromium.launch({headless:true});
const page=await browser.newPage({viewport:{width:1649,height:834},deviceScaleFactor:1});
const states=[];
async function open(route){const r=await page.goto(base+route,{waitUntil:"networkidle",timeout:60000});if(r.status()!==200)throw Error(route+" "+r.status());await page.evaluate(()=>document.fonts.ready);}
async function snap(name,selectors=[]){
 const info=await page.evaluate((selectors)=>{
  const rect=(s)=>{const el=document.querySelector(s);if(!el)return null;const r=el.getBoundingClientRect();return {x:r.x+scrollX,y:r.y+scrollY,w:r.width,h:r.height,text:el.innerText?.slice(0,150)}};
  const copy=document.documentElement.cloneNode(true);
  copy.querySelectorAll("script,meta[http-equiv='Content-Security-Policy']").forEach(e=>e.remove());
  const inputs=document.querySelectorAll("input,textarea,select"), clones=copy.querySelectorAll("input,textarea,select");
  inputs.forEach((el,i)=>{const c=clones[i];if(el.tagName==="TEXTAREA")c.textContent=el.value;else if(el.tagName==="SELECT") [...c.options].forEach((o,j)=>o.toggleAttribute("selected",j===el.selectedIndex));else{c.setAttribute("value",el.value);c.toggleAttribute("checked",el.checked)}});
  return {html:"<!doctype html>"+copy.outerHTML,width:innerWidth,height:document.documentElement.scrollHeight,scrollY,targets:Object.fromEntries(selectors.map(s=>[s,rect(s)])),title:document.title,verdict:document.querySelector("#verdict")?.getAttribute("data-result"),word:document.querySelector("#verdict-word")?.innerText};
 },selectors);
 await fs.writeFile(out+"/"+name+".html",info.html);delete info.html;
 await page.screenshot({path:out+"/"+name+".png",animations:"disabled"});
 states.push({name,url:page.url(),...info}); return info;
}
const controls=["#case-list","#revision-parent","#revision-fixed","#integrity-original","#integrity-tampered","#verify","#verdict","#verdict-word","#run-link","#source-link","#receipt","#claim-list","#workbench"];
try{
 await open("/");
 for(const [id,v] of [["#real-feature-heading","REAL CODE. REAL VERDICTS."],["#application-feature-heading","APPLICATION EVIDENCE."]])if((await page.locator(id).innerText()).trim()!==v)throw Error("Homepage mismatch: "+id);
 await snap("home",[".brand","#real-feature-heading","#application-feature-heading","#main-heading","a[href='/witness/']","a[href='/applications/']"]);
 await open("/witness/");await snap("witness-hero",["#hero-title","#workbench"]);
 await page.locator("#workbench").scrollIntoViewIfNeeded();await page.waitForTimeout(600);await snap("workbench",controls);
 await page.locator(".case-button").first().click();await page.locator("#revision-parent").click();await page.locator("#integrity-original").click();await snap("parent-selected",controls);
 await page.locator("#verify").click();if(await page.locator("#verdict").getAttribute("data-result")!=="CONTRADICTED")throw Error("unexpected parent");await snap("parent-result",controls);
 await page.locator("#revision-fixed").click();await snap("fixed-selected",controls);await page.locator("#verify").click();if(await page.locator("#verdict").getAttribute("data-result")!=="SUPPORTED")throw Error("unexpected fixed");await snap("fixed-result",controls);
 await page.locator("#integrity-tampered").click();await snap("tampered-selected",controls);await page.locator("#verify").click();if(await page.locator("#verdict").getAttribute("data-result")!=="ABSTAIN")throw Error("unexpected tampered");await snap("tampered-result",controls);
 await page.locator("#integrity-original").click();await page.locator('#claim-list button[data-claim="CONFIRMED_PRODUCTION_EXPLOIT"]').click();await snap("overclaim-selected",[...controls,'#claim-list button[data-claim="CONFIRMED_PRODUCTION_EXPLOIT"]']);await page.locator("#verify").click();if(await page.locator("#verdict").getAttribute("data-result")!=="ABSTAIN")throw Error("unexpected overclaim");await snap("overclaim-result",controls);
 await page.locator("#run-link").scrollIntoViewIfNeeded();await page.waitForTimeout(600);await snap("provenance",controls);
 await open("/applications/");await snap("applications",["h1",".facts","#comparison","#integrity","#solana","#replay"]);
 for(const id of ["comparison","integrity","solana","replay"]){await page.locator("#"+id).scrollIntoViewIfNeeded();await page.waitForTimeout(600);await snap("applications-"+id,["#"+id]);}
 await fs.writeFile(out+"/manifest.json",JSON.stringify({source_commit:"fb4f42a1565ffd1e2148cdfb11e460dab717b37d",captured:new Date().toISOString(),source:base,states,note:"Real rendered DOM captured from live site, scripts removed for deterministic animation; no simulated verdicts."},null,2));
}finally{await browser.close()}
