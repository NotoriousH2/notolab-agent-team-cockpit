import crypto from "node:crypto";
import fs from "node:fs";
import path from "node:path";
import { chromium, prepareHome, startDashboard, cleanHome } from "./helpers.mjs";

const repo = process.cwd();
const home = prepareHome(repo, "d1");
const db = path.join(home, "kanban/boards/perf/kanban.db");
const digest = () => crypto.createHash("sha256").update(fs.readFileSync(db)).digest("hex");
const before = digest();
const server = await startDashboard(home);
const browser = await chromium.launch({ headless: true });
const page = await browser.newPage({ viewport: { width: 1440, height: 900 } });
const errors = [];
page.on("pageerror", (error) => errors.push(`page:${error.message}`));
page.on("console", (message) => { if (message.type() === "error") errors.push(`console:${message.text()}`); });

try {
  await page.goto(`${server.baseURL}/cockpit`);
  await page.locator('[data-testid="instructor-mode-toggle"]').click();
  await page.locator('[data-testid="scenario-title"]').waitFor();
  const first = await page.locator('[data-testid="chapter-title"]').innerText();
  await page.locator('[data-testid="learner-choice"] input').first().check();
  const rubric = await page.locator('[data-testid="rubric-feedback"]').innerText();
  const stored = await page.evaluate(() => sessionStorage.getItem("notolab-lecture-choices"));

  await page.reload();
  await page.locator('[data-testid="instructor-mode-toggle"]').click();
  await page.locator('[data-testid="rubric-feedback"]').waitFor();
  const persisted = await page.locator('[data-testid="learner-choice"] input').first().isChecked();

  for (let index = 0; index < 7; index += 1) {
    await page.locator('[data-testid="chapter-next"]').click();
  }
  const last = await page.locator('[data-testid="chapter-title"]').innerText();
  const progress = await page.locator('[data-testid="chapter-progress"]').innerText();

  const downloadPromise = page.waitForEvent("download");
  await page.locator('[data-testid="lecture-report-export"]').click();
  const download = await downloadPromise;
  const output = "/tmp/notolab-lecture-mvp-debrief.md";
  await download.saveAs(output);
  const report = fs.readFileSync(output, "utf8");
  const sections = ["## Scenario", "## Chapters", "## Choices", "## Evidence Expectations", "## Rubric"];

  await page.setViewportSize({ width: 390, height: 844 });
  await page.evaluate(() => new Promise((resolve) => requestAnimationFrame(() => requestAnimationFrame(resolve))));
  const overflow = await page.evaluate(() => document.documentElement.scrollWidth > innerWidth);
  const after = digest();

  if (first !== "Claim versus record" || last !== "Debrief export" || !progress.includes("8 / 8")) {
    throw new Error(`chapter navigation failed: ${first} -> ${last} (${progress})`);
  }
  if (!rubric.includes("8/10") || !stored || !persisted) throw new Error("learner rehearsal persistence failed");
  if (!sections.every((section) => report.includes(section))) throw new Error("Markdown export sections missing");
  if (before !== after) throw new Error("learner rehearsal mutated the Kanban database");
  if (overflow) throw new Error("390px horizontal overflow");
  if (errors.length) throw new Error(`browser errors: ${JSON.stringify(errors)}`);

  console.log(JSON.stringify({
    chapters: `${first} -> ${last}`,
    rubric_score: "8/10",
    session_storage: true,
    reload_persisted: true,
    kanban_db_unchanged: true,
    download: download.suggestedFilename(),
    report_sections: sections,
    mobile390_no_overflow: true,
    browser_errors: errors,
  }, null, 2));
} finally {
  await browser.close();
  await server.stop();
  cleanHome(home);
}
