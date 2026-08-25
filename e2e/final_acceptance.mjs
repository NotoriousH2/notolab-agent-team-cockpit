import { createRequire } from "node:module";
import fs from "node:fs";
import path from "node:path";

const require = createRequire(import.meta.url);
const root = process.env.PLAYWRIGHT_ROOT || "/tmp/notolab-playwright";
const { chromium } = require(path.join(root, "node_modules/playwright"));
const baseURL = process.env.FINAL_COCKPIT_URL || "http://127.0.0.1:19319";
const acceptedTask = process.env.ACCEPTED_TASK_ID || "t_858b7c5d";
const pendingTask = process.env.PENDING_TASK_ID || "t_34863063";
const evidenceDir = process.env.FINAL_EVIDENCE_DIR || "/tmp/notolab-cockpit-final-evidence";
fs.mkdirSync(evidenceDir, { recursive: true });

const browser = await chromium.launch({ headless: true });
const page = await browser.newPage({ viewport: { width: 1440, height: 900 } });
const errors = [];
page.on("pageerror", (error) => errors.push(`page:${error.message}`));
page.on("console", (message) => { if (message.type() === "error") errors.push(`console:${message.text()}`); });
page.on("response", (response) => {
  if (response.status() >= 400) errors.push(`http:${response.status()}:${response.url()}`);
});
try {
  await page.goto(`${baseURL}/cockpit`);
  await page.locator(`[data-task-id="${acceptedTask}"]`).waitFor({ timeout: 15000 });
  const board = await page.getByLabel("보드 선택").inputValue();

  async function inspectTask(taskId, expectedAccepted, screenshot) {
    await page.locator(`[data-task-id="${taskId}"]`).click();
    const acceptance = page.locator(`[data-testid="artifact-acceptance"][data-accepted="${expectedAccepted}"]`);
    await acceptance.waitFor({ timeout: 10000 });
    const result = {
      status: await page.locator('.tk-panel-detail [data-testid="status-badge"]').innerText(),
      title: await page.locator(".tk-panel-detail h3").first().innerText(),
      text: await acceptance.innerText(),
      accepted: await acceptance.getAttribute("data-accepted"),
      border: await acceptance.evaluate((element) => getComputedStyle(element).borderColor),
      items: await page.locator('[data-testid="evidence-item"]').count(),
    };
    await page.screenshot({ path: path.join(evidenceDir, screenshot), fullPage: true });
    return result;
  }

  const accepted = await inspectTask(acceptedTask, "true", "done-l5-accepted.png");
  const pending = await inspectTask(pendingTask, "false", "done-artifact-pending.png");
  if (accepted.status !== "done" || pending.status !== "done") throw new Error("status badge is not separately visible as done");
  if (accepted.text === pending.text || accepted.border === pending.border) throw new Error("artifact acceptance surfaces are not visually distinct");

  await page.locator('[data-testid="mode-replay"]').click();
  await page.locator('[data-testid="cockpit-root"][data-mode="replay"]').waitFor({ timeout: 5000 });
  const fixtures = page.getByLabel("리플레이 픽스처 선택");
  await fixtures.waitFor({ timeout: 10000 });
  await fixtures.selectOption("demo-lecture");
  await page.locator(".tk-replay-frame").waitFor({ timeout: 10000 });
  await page.setViewportSize({ width: 390, height: 844 });
  await page.evaluate(() => new Promise((resolve) => requestAnimationFrame(() => requestAnimationFrame(resolve))));
  const mobileOverflow = await page.evaluate(() => document.documentElement.scrollWidth > innerWidth);
  await page.screenshot({ path: path.join(evidenceDir, "replay-mobile-390.png"), fullPage: true });
  if (mobileOverflow) throw new Error("390px horizontal overflow");
  if (errors.length) throw new Error(`browser errors: ${JSON.stringify(errors)}`);
  console.log(JSON.stringify({ board, accepted, pending, replay: true, mobile390_no_overflow: true, browser_errors: errors }, null, 2));
} finally {
  await browser.close();
}
