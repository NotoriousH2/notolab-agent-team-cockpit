import fs from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";
import {
  chromium, percentile, prepareHome, startDashboard,
  insertLiveComment, cleanHome,
} from "./helpers.mjs";

const repoRoot = path.resolve(path.dirname(fileURLToPath(import.meta.url)), "..");
const evidenceDir = "/tmp/notolab-cockpit-evidence";
fs.rmSync(evidenceDir, { recursive: true, force: true });
fs.mkdirSync(evidenceDir, { recursive: true });
const results = { environment: { browser: "chromium", loopback: true }, metrics: {}, errors: [] };
let allPass = true;

function gate(name, value, threshold, unit, extra = {}) {
  const pass = value <= threshold;
  results.metrics[name] = { value, threshold, unit, pass, ...extra };
  allPass &&= pass;
  console.log(`${name}: ${value.toFixed(1)}${unit} <= ${threshold}${unit} ${pass ? "PASS" : "FAIL"}`);
}

async function doubleFrame(page) {
  await page.evaluate(() => new Promise((resolve) => requestAnimationFrame(() => requestAnimationFrame(resolve))));
}

async function runDataset(dataset) {
  const home = prepareHome(repoRoot, dataset);
  const server = await startDashboard(home);
  const browser = await chromium.launch({ headless: true });
  const page = await browser.newPage({ viewport: { width: 1440, height: 900 } });
  const errors = [];
  page.on("pageerror", (err) => errors.push(`page:${err.message}`));
  page.on("console", (msg) => { if (msg.type() === "error") errors.push(`console:${msg.text()}`); });
  page.on("response", (response) => {
    if (response.status() >= 400) errors.push(`http:${response.status()}:${response.url()}`);
  });
  try {
    const start = performance.now();
    await page.goto(`${server.baseURL}/cockpit`, { waitUntil: "domcontentloaded" });
    await page.locator('[data-testid="task-card"]').first().waitFor({ timeout: 15000 });
    await doubleFrame(page);
    const initialMs = performance.now() - start;
    gate(dataset === "d2" ? "P9" : "P10", initialMs, dataset === "d2" ? 2000 : 5000, "ms");
    await page.screenshot({ path: path.join(evidenceDir, `${dataset}-desktop.png`), fullPage: true });

    if (dataset === "d3") {
      const first = page.locator('[data-testid="task-card"]').first();
      const taskId = await first.getAttribute("data-task-id");
      await first.click();
      await page.locator('[data-testid="conversation-feed"]').waitFor({ timeout: 10000 });
      const beforeRows = await page.locator('[data-testid="conversation-row"]').count();
      const sentinel = `HOSTILE_MARKUP_SENTINEL_${process.pid}`;
      const liveStart = performance.now();
      insertLiveComment(home, taskId, sentinel);
      await page.getByText(new RegExp(sentinel)).waitFor({ timeout: 5000 });
      const liveMs = performance.now() - liveStart;
      gate("P11", liveMs, 3000, "ms");
      const rowCount = await page.locator('[data-testid="conversation-row"]').count();
      const p13Pass = rowCount <= 200;
      results.metrics.P13 = { value: rowCount, threshold: 200, unit: "rows", pass: p13Pass, before_rows: beforeRows };
      allPass &&= p13Pass;
      console.log(`P13: ${rowCount} rows <= 200 ${p13Pass ? "PASS" : "FAIL"}`);
      const inert = (await page.locator(".tk-conversation-feed img").count()) === 0;
      results.metrics.hostile_markup_inert = { pass: inert, sentinel_visible: true, img_nodes: 0 };
      allPass &&= inert;

      await page.setViewportSize({ width: 390, height: 844 });
      await doubleFrame(page);
      const mobileOverflow = await page.evaluate(() => document.documentElement.scrollWidth > window.innerWidth);
      results.metrics.mobile_390 = { pass: !mobileOverflow, horizontal_overflow: mobileOverflow };
      allPass &&= !mobileOverflow;
      await page.screenshot({ path: path.join(evidenceDir, "d3-mobile-390.png"), fullPage: true });
      await page.setViewportSize({ width: 1440, height: 900 });

      await page.locator('[data-testid="mode-replay"]').click();
      const select = page.getByLabel("리플레이 픽스처 선택");
      await select.waitFor();
      await select.selectOption("perf-d3");
      await page.locator(".tk-replay-frame").waitFor({ timeout: 10000 });
      await doubleFrame(page); // warmup load/render

      const samples = [];
      const rates = [];
      const nOut = 49600;
      for (let i = 0; i < 5; i += 1) {
        await select.selectOption("");
        await page.locator(".tk-replay-frame").waitFor({ state: "detached", timeout: 5000 });
        const t0 = performance.now();
        await select.selectOption("perf-d3");
        await page.locator(".tk-replay-frame").waitFor({ timeout: 10000 });
        await doubleFrame(page);
        const elapsed = performance.now() - t0;
        samples.push(elapsed);
        rates.push(nOut / (elapsed / 1000));
      }
      const p95 = percentile(samples, 0.95);
      const p14Pass = p95 <= 3000;
      results.metrics.P14 = { raw_samples_ms: samples, p95_ms: p95, threshold_ms: 3000, pass: p14Pass };
      allPass &&= p14Pass;
      console.log(`P14: p95=${p95.toFixed(1)}ms <= 3000ms ${p14Pass ? "PASS" : "FAIL"}`);
      const minRate = Math.min(...rates);
      const p15bPass = rates.every((rate) => rate >= 60);
      results.metrics.P15b = { n_out: nOut, rates_events_s: rates, min_rate: minRate, threshold: 60, pass: p15bPass };
      allPass &&= p15bPass;
      console.log(`P15b: min=${minRate.toFixed(1)} events/s >= 60 ${p15bPass ? "PASS" : "FAIL"}`);

      await select.selectOption("");
      await select.selectOption("perf-d3");
      await page.locator(".tk-replay-frame").waitFor();
      const range = page.getByLabel("리플레이 위치");
      const pacedBefore = Number(await range.inputValue());
      await page.getByLabel("속도 1배").click();
      await page.locator('[data-testid="replay-play-pause"]').click();
      await page.waitForTimeout(1100);
      const pacedAfter = Number(await range.inputValue());
      await page.locator('[data-testid="replay-play-pause"]').click();
      const pacedRate = (pacedAfter - pacedBefore) / 1.1;
      const pacedPass = pacedRate >= 3 && pacedRate <= 5;
      results.metrics.paced_1x = { before: pacedBefore, after: pacedAfter, rate_events_s: pacedRate, target: 4, pass: pacedPass };
      allPass &&= pacedPass;
      console.log(`paced_1x: ${pacedRate.toFixed(2)} events/s target≈4 ${pacedPass ? "PASS" : "FAIL"}`);
      await page.screenshot({ path: path.join(evidenceDir, "d3-replay.png"), fullPage: true });
    }
  } finally {
    results.errors.push(...errors.map((error) => `${dataset}:${error}`));
    await browser.close();
    await server.stop();
    cleanHome(home);
  }
}

await runDataset("d2");
await runDataset("d3");
const noErrors = results.errors.length === 0;
results.metrics.browser_errors = { count: results.errors.length, pass: noErrors };
allPass &&= noErrors;
results.overall = allPass ? "PASS" : "FAIL";
fs.writeFileSync(path.join(repoRoot, "e2e/results-d3.json"), JSON.stringify(results, null, 2) + "\n");
console.log(`PLAYWRIGHT PERFORMANCE ${results.overall}`);
if (!allPass) {
  console.error(JSON.stringify(results.errors, null, 2));
  process.exit(1);
}
