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
  const typography = await page.evaluate(() => {
    const px = (value) => parseFloat(value);
    const panel = document.querySelector('[data-testid="scenario-title"]');
    const heading = document.querySelector('[data-testid="chapter-title"]');
    const objective = document.querySelector('[data-testid="chapter-objective"]');
    const prompt = document.querySelector(".tk-instructor-prompt p");
    const checkpoint = document.querySelector(".tk-checkpoint p");
    const choice = document.querySelector(".tk-choice-row");
    const rubricText = document.querySelector(".tk-rubric-feedback p");
    const rubricItem = document.querySelector(".tk-rubric-feedback li");
    const navButton = document.querySelector('[data-testid="chapter-next"]');
    const modeButton = document.querySelector('[data-testid="instructor-mode-toggle"]');
    const boardSelect = document.querySelector(".tk-board-select-label select");
    const root = document.querySelector('[data-testid="cockpit-root"]');
    const panelBox = panel.getBoundingClientRect();
    const rootBox = root.getBoundingClientRect();
    return {
      mode: root.getAttribute("data-mode"),
      root: px(getComputedStyle(root).fontSize),
      panel: px(getComputedStyle(panel).fontSize),
      heading: px(getComputedStyle(heading).fontSize),
      objective: px(getComputedStyle(objective).fontSize),
      prompt: px(getComputedStyle(prompt).fontSize),
      checkpoint: checkpoint ? px(getComputedStyle(checkpoint).fontSize) : null,
      choice: choice ? px(getComputedStyle(choice).fontSize) : null,
      rubricText: rubricText ? px(getComputedStyle(rubricText).fontSize) : null,
      rubricItem: rubricItem ? px(getComputedStyle(rubricItem).fontSize) : null,
      navButton: px(getComputedStyle(navButton).fontSize),
      navButtonHeight: px(getComputedStyle(navButton).minHeight),
      modeButton: px(getComputedStyle(modeButton).fontSize),
      boardSelect: px(getComputedStyle(boardSelect).fontSize),
      clipped: panelBox.right > rootBox.right || panelBox.bottom > rootBox.bottom,
    };
  });
  const typographyFailures = [];
  if (typography.mode !== "instructor") typographyFailures.push(`mode=${typography.mode}`);
  if (typography.root !== 14) typographyFailures.push(`root=${typography.root}px`);
  if (typography.panel < 18) typographyFailures.push(`panel=${typography.panel}px`);
  if (typography.heading < 27) typographyFailures.push(`heading=${typography.heading}px`);
  if (typography.objective < 18) typographyFailures.push(`objective=${typography.objective}px`);
  if (typography.prompt < 18) typographyFailures.push(`prompt=${typography.prompt}px`);
  if (typography.checkpoint !== null && typography.checkpoint < 18) typographyFailures.push(`checkpoint=${typography.checkpoint}px`);
  if (typography.choice !== null && typography.choice < 18) typographyFailures.push(`choice=${typography.choice}px`);
  if (typography.rubricText !== null && typography.rubricText < 18) typographyFailures.push(`rubricText=${typography.rubricText}px`);
  if (typography.rubricItem !== null && typography.rubricItem < 16) typographyFailures.push(`rubricItem=${typography.rubricItem}px`);
  if (typography.navButton < 16) typographyFailures.push(`navButton=${typography.navButton}px`);
  if (typography.navButtonHeight < 44) typographyFailures.push(`navButtonHeight=${typography.navButtonHeight}px`);
  if (typography.modeButton < 16) typographyFailures.push(`modeButton=${typography.modeButton}px`);
  if (typography.boardSelect < 16) typographyFailures.push(`boardSelect=${typography.boardSelect}px`);
  if (typography.clipped) typographyFailures.push("panel clipped");
  if (typographyFailures.length) throw new Error(`projector typography failed: ${typographyFailures.join(", ")}`);
  const rubric = await page.locator('[data-testid="rubric-feedback"]').innerText();
  const stored = await page.evaluate(() => sessionStorage.getItem("notolab-lecture-choices"));
  const rubricTypography = await page.evaluate(() => {
    const px = (value) => parseFloat(value);
    const checkpoint = document.querySelector(".tk-checkpoint p");
    const choice = document.querySelector(".tk-choice-row");
    const rubricText = document.querySelector(".tk-rubric-feedback p");
    const rubricItem = document.querySelector(".tk-rubric-feedback li");
    return {
      checkpoint: checkpoint ? px(getComputedStyle(checkpoint).fontSize) : null,
      choice: choice ? px(getComputedStyle(choice).fontSize) : null,
      rubricText: rubricText ? px(getComputedStyle(rubricText).fontSize) : null,
      rubricItem: rubricItem ? px(getComputedStyle(rubricItem).fontSize) : null,
    };
  });
  if (rubricTypography.checkpoint === null || rubricTypography.checkpoint < 18) typographyFailures.push(`checkpoint=${rubricTypography.checkpoint}px`);
  if (rubricTypography.choice === null || rubricTypography.choice < 18) typographyFailures.push(`choice=${rubricTypography.choice}px`);
  if (rubricTypography.rubricText === null || rubricTypography.rubricText < 18) typographyFailures.push(`rubricText=${rubricTypography.rubricText}px`);
  if (rubricTypography.rubricItem === null || rubricTypography.rubricItem < 16) typographyFailures.push(`rubricItem=${rubricTypography.rubricItem}px`);
  if (typographyFailures.length) throw new Error(`projector typography failed: ${typographyFailures.join(", ")}`);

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
    projector_typography: typography,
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
