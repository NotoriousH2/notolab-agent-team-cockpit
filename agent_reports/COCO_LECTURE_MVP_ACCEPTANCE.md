# Coco Lecture MVP Final Acceptance

## Verdict

**REJECT — remediation required; not an unqualified ACCEPT.**

Functional, security, performance, installation, instructor walkthrough, learner rehearsal, persistence, Kanban immutability, and Markdown export gates pass on the exact final product tree `87ea6e44e1e72f4faae76cf745fa941d82fa6ec9`. The final visual teaching-clarity gate does not pass: the active 1440×900 Instructor surface renders both the panel body and Chapter heading at 14px. This is readable at a close desktop distance but is not an unqualified projector/classroom presentation surface.

Acceptance run: `2026-08-26T10:21:29+09:00`.

## Exact tree and active installation

- Branch: `feature/lecture-mvp`
- Pre-report commit: `87ea6e44e1e72f4faae76cf745fa941d82fa6ec9`
- Pre-report status: clean
- Active profile: `coco`
- Install root: `/home/notorioush2/.hermes/profiles/coco/plugins/notolab-agent-team-cockpit`
- Active Dashboard: `http://127.0.0.1:19319/cockpit`
- Active board: `notolab-agent-team-cockpit`
- Active board DB: `/home/notorioush2/.hermes/kanban/boards/notolab-agent-team-cockpit/kanban.db`

`scripts/install.sh` was run twice with `HERMES_HOME=/home/notorioush2/.hermes/profiles/coco`. The second run succeeded, confirming idempotence. Source and installed hashes matched for the manifest, plugin API, JS bundle, CSS bundle, and requirements file. `scripts/verify.sh` against the installed root returned `VERIFY PASS`.

## Objective gates

All commands below exited 0:

```text
bash scripts/verify.sh
  VERIFY PASS

uv run --no-project --with fastapi --with httpx --with pytest \
  --with jsonschema --with websockets --with pyyaml python -m pytest tests -q
  93 passed, 1 warning in 7.16s

node e2e/lecture_mvp.e2e.mjs
  chapters: Claim versus record -> Debrief export
  rubric: 8/10
  sessionStorage: true
  reload persisted: true
  Kanban DB unchanged: true
  Markdown five sections: true
  390px overflow: false
  browser errors: 0

bash e2e/run_all.sh --perf
  93 passed, 1 warning in 6.78s
  P9: 453.2ms <= 2000ms PASS
  P10: 963.3ms <= 5000ms PASS
  P11: 1434.2ms <= 3000ms PASS
  P13: 27 rows <= 200 PASS
  P14: p95=1795.6ms <= 3000ms PASS
  P15b: min=27622.5 events/s >= 60 PASS
  paced_1x: 3.64 events/s target≈4 PASS
  PLAYWRIGHT PERFORMANCE PASS
  E2E WRAPPER + PLAYWRIGHT PERFORMANCE PASS
```

The existing non-failing Starlette/httpx deprecation warning remains.

## Active instructor and learner rehearsal

A fresh real Chromium process exercised the active `coco` installation, not an isolated fixture install.

Instructor walkthrough:

1. Opened Instructor Mode on the canonical scenario “에이전트는 완료했다고 말했지만, 정말 완료됐는가?”.
2. Traversed C1 through C8 in order and verified all chapter titles, objectives, progress labels, prompts, and instructor notes.
3. Verified the sequence and durations displayed as 8, 10, 12, 12, 12, 11, 7, and 3 minutes, totaling 75 minutes.
4. Verified Chapter 6 explicitly teaches lifecycle `done` versus artifact L5 and presents the accepted-versus-unaccepted choice.

Learner rehearsal:

1. Selected the evidence-grounded intervention for every checkpoint C1–C7.
2. Verified all five rubric dimensions after each choice: evidence grounding, reviewer independence, audit-trail preservation, security hygiene, and contract integrity.
3. Reloaded the active page and verified the C7 choice persisted in `sessionStorage`.
4. Compared SHA-256 of the active Kanban DB before and after the full interaction; it remained unchanged.
5. Exported `lecture-done-vs-l5-debrief.md` and verified `Scenario`, `Chapters`, `Choices`, `Evidence Expectations`, and `Rubric` sections.
6. Scanned the export for raw AWS, GitHub, `sk-`, and private-key patterns; none were present.
7. Observed zero page errors, console errors, or failed network requests.
8. Verified no horizontal overflow at 1440px or 390px.

External run evidence:

- `/tmp/coco-lecture-active-evidence/active-acceptance.json`
- `/tmp/coco-lecture-active-evidence/chapter-1.png`
- `/tmp/coco-lecture-active-evidence/chapter-6.png`
- `/tmp/coco-lecture-active-evidence/chapter-7.png`
- `/tmp/coco-lecture-active-evidence/chapter-8.png`
- `/tmp/coco-lecture-active-evidence/learner-mobile-390.png`
- `/tmp/coco-lecture-active-evidence/lecture-done-vs-l5-debrief.md`

## Blocking visual teaching-clarity finding

The active Chromium computed-style probe returned the same values for all eight chapters:

```text
Instructor panel body font: 14px
Chapter heading font:       14px
Panel horizontal clipping:  false
Panel vertical clipping:    false
```

The source of the inherited body size is `dashboard/dist/style.css:52` (`font-size: 14px`). The Instructor-specific CSS at `dashboard/dist/style.css:762-894` does not establish a classroom-scale typographic hierarchy for the Chapter heading, teaching prompt, checkpoint, choices, or rubric.

At 1440×900, the screen is orderly and has adequate contrast, but the scenario title, Chapter title, prompt, learner options, rubric explanation, and rubric dimensions are all compact desktop-dashboard text. In particular, Chapter 6’s central “done versus L5” distinction has no presentation-scale visual emphasis beyond small text and colored containers. This fails the task’s explicit requirement to verify visual teaching clarity and the operating guide’s projector-readability check.

The 390px learner layout has no horizontal overflow or clipping, and controls remain usable, but the desktop projector failure is independently blocking.

## Required remediation and re-acceptance

1. Add an Instructor Mode typography hierarchy suitable for classroom projection without changing the normal Live/Replay dashboard density.
2. Make the scenario and Chapter headings visibly dominant, and raise prompt, checkpoint, choice, rubric explanation, and navigation text to presentation-readable sizes.
3. Preserve responsive 390px behavior, no overflow, keyboard access, contrast, and current functional/security/performance gates.
4. Add a deterministic browser assertion for the intended Instructor typography so the regression cannot return silently.
5. Reinstall the exact remediated tree into active `coco`, rerun every command and active-browser walkthrough in this report, then replace this verdict only if every gate produces an unqualified ACCEPT.

No product acceptance is granted by this report.
