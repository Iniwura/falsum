import fs from "node:fs/promises";
import path from "node:path";
import { chromium } from "playwright";

const BASE = "https://falsum-evidence-lab.vercel.app";
const OUT = process.env.OUTPUT_DIR || "falsum-demo-footage";
const RECORD_DIR = path.join(OUT, "recording");
const EVENTS = [];

await fs.mkdir(RECORD_DIR, { recursive: true });

const browser = await chromium.launch({ headless: true });
const context = await browser.newContext({
  viewport: { width: 1920, height: 1080 },
  deviceScaleFactor: 1,
  recordVideo: {
    dir: RECORD_DIR,
    size: { width: 1920, height: 1080 },
  },
});

const page = await context.newPage();
const wait = (ms) => page.waitForTimeout(ms);

async function recordStep(name, fn) {
  EVENTS.push({ step: name, started_at: new Date().toISOString() });
  await fn();
  EVENTS[EVENTS.length - 1].finished_at = new Date().toISOString();
}

async function openRoute(route, selector) {
  const response = await page.goto(`${BASE}${route}`, {
    waitUntil: "networkidle",
    timeout: 60000,
  });
  if (!response || response.status() !== 200) {
    throw new Error(`Public route ${route} returned ${response?.status() ?? "no response"}`);
  }
  if (selector) await page.locator(selector).waitFor({ state: "visible", timeout: 30000 });
  await wait(1800);
  return response.status();
}

async function installCapturePointer() {
  await page.evaluate(() => {
    if (document.getElementById("falsum-capture-pointer")) return;
    const style = document.createElement("style");
    style.textContent = `
      #falsum-capture-pointer {
        position: fixed; z-index: 2147483647; width: 18px; height: 18px;
        border: 2px solid rgba(224, 237, 255, .96); border-radius: 50%;
        box-shadow: 0 0 0 5px rgba(119, 166, 255, .18), 0 2px 12px rgba(0,0,0,.55);
        pointer-events: none; transform: translate(-50%, -50%);
        left: -40px; top: -40px;
      }
    `;
    document.head.appendChild(style);
    const dot = document.createElement("div");
    dot.id = "falsum-capture-pointer";
    document.body.appendChild(dot);
    document.addEventListener("mousemove", (event) => {
      dot.style.left = event.clientX + "px";
      dot.style.top = event.clientY + "px";
    }, { passive: true });
  });
}

async function verify(label) {
  await page.locator("#verify").click();
  await page.locator("#verdict").waitFor({ state: "visible", timeout: 10000 });
  await wait(2200);
  const verdict = await page.locator("#verdict").getAttribute("data-result");
  const word = await page.locator("#verdict-word").innerText();
  EVENTS.push({ interaction: label, verdict, visible_word: word });
}

try {
  await recordStep("01 — restored FALSUM source-witness interface", async () => {
    await openRoute("/witness/", "#hero-title");
    await installCapturePointer();
    await wait(3500);
    await page.locator("#workbench").scrollIntoViewIfNeeded();
    await wait(2200);
  });

  await recordStep("02 — inspect the vulnerable parent revision", async () => {
    await page.locator(".case-button").nth(0).click();
    await page.locator("#revision-parent").click();
    await page.locator("#integrity-original").click();
    await wait(900);
    await verify("Koa / vulnerable parent / claim: regression passes / pinned receipt");
  });

  await recordStep("03 — compare the fixed source revision", async () => {
    await page.locator("#revision-fixed").click();
    await wait(900);
    await verify("Koa / fixed commit / same claim / pinned receipt");
  });

  await recordStep("04 — fail closed when evidence integrity is broken", async () => {
    await page.locator("#integrity-tampered").click();
    await wait(900);
    await verify("Koa / fixed commit / tampered receipt");
  });

  await recordStep("05 — reject a claim that exceeds the evidence", async () => {
    await page.locator("#integrity-original").click();
    await page.locator('#claim-list button[data-claim="CONFIRMED_PRODUCTION_EXPLOIT"]').click();
    await wait(900);
    await verify("Koa / fixed commit / production-exploit overclaim");
  });

  await recordStep("06 — inspect a second authentic upstream case", async () => {
    await page.locator(".case-button").nth(4).click();
    await wait(1400);
    await verify("Flask / vulnerable parent / regression-passes claim / pinned receipt");
  });

  await recordStep("07 — inspect linked execution provenance", async () => {
    const runUrl = await page.locator("#run-link").getAttribute("href");
    if (!runUrl || !runUrl.startsWith("https://github.com/")) {
      throw new Error("Expected an authentic GitHub Actions provenance link");
    }
    await page.goto(runUrl, { waitUntil: "domcontentloaded", timeout: 60000 });
    await wait(6500);
    EVENTS.push({ evidence_page: "GitHub Actions run", url: runUrl, title: await page.title() });
    await page.goBack({ waitUntil: "domcontentloaded", timeout: 60000 }).catch(() => {});
    await wait(1800);
  });

  await recordStep("08 — recorded application evidence and measured trade-offs", async () => {
    await openRoute("/applications/", "h1");
    await installCapturePointer();
    await wait(3000);
    await page.locator("#comparison").scrollIntoViewIfNeeded();
    await wait(3500);
    const summaries = page.locator("details summary");
    const summaryCount = await summaries.count();
    if (summaryCount > 0) {
      await summaries.first().click();
      await wait(2600);
    }
    await page.locator("#integrity").scrollIntoViewIfNeeded();
    await wait(3500);
    await page.locator("#solana").scrollIntoViewIfNeeded();
    await wait(3500);
    await page.locator("#apps").scrollIntoViewIfNeeded();
    await wait(3500);
    await page.locator("#replay").scrollIntoViewIfNeeded();
    await wait(3500);
  });

  await recordStep("09 — return to the product's explicit evidence boundary", async () => {
    await openRoute("/witness/", "#bottom-heading");
    await page.locator("#bottom-heading").scrollIntoViewIfNeeded();
    await wait(4000);
  });
} finally {
  const video = page.video();
  await page.close();
  await context.close();
  await browser.close();
  const videoPath = video ? await video.path() : null;
  if (videoPath) {
    await fs.copyFile(videoPath, path.join(OUT, "falsum-live-product-walkthrough.webm"));
  }
  await fs.writeFile(
    path.join(OUT, "capture-manifest.json"),
    JSON.stringify({
      schema_version: 1,
      source_commit: "fb4f42a1565ffd1e2148cdfb11e460dab717b37d",
      source_branch: "main",
      capture_type: "real_public_site_browser_recording",
      public_routes: ["/witness/", "/applications/"],
      note: "The witness page presents precomputed source-bound decisions. This recording demonstrates actual UI interactions; it does not represent live AI inference.",
      events: EVENTS,
      video_file: "falsum-live-product-walkthrough.webm",
    }, null, 2) + "\n",
  );
}
