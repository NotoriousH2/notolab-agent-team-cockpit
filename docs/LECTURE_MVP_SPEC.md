# Teaching Cockpit 2.0 — Lecture MVP Contract

## 1. Module identity

- **Title:** 에이전트는 완료했다고 말했지만, 정말 완료됐는가?
- **Duration:** 75 minutes
- **Mode:** instructor-led demonstration plus read-only learner rehearsal
- **Lifecycle source of truth:** Hermes Kanban task, run, event, comment, review, retry, reclaim, and dependency records
- **Core distinction:** task lifecycle `done` is not equivalent to artifact acceptance L5

## 2. Personas

### Instructor
Selects a deterministic scenario, advances chapters, reveals teaching notes, asks checkpoint questions, and explains evidence without mutating Kanban from scenario content.

### Learner
Predicts the next action and rehearses an intervention choice locally. Learner choices are session-local instructional state and MUST NOT create or alter Kanban records.

### Observer
Follows Live or Replay evidence and can identify which claims are worker self-report, run provenance, independent review, automated evidence, browser evidence, or final artifact acceptance.

## 3. Measurable learning outcomes

By the end, a learner can:

1. Distinguish a worker completion claim from a completed Kanban run.
2. Explain why `review_requested` is not independent approval.
3. Identify valid L2 review provenance without hard-coding a reviewer profile.
4. Distinguish lifecycle `done` from artifact acceptance L5.
5. Choose among retry, reclaim, block, review, task split, and evidence request for a presented failure.
6. Explain why failed, timed-out, reclaimed, and blocked events remain in the audit trail.
7. Keep paced 1× Replay separate from unpaced throughput evidence.
8. Identify hostile text and secret leakage risks in evidence surfaces.
9. Produce a cited Markdown debrief containing the scenario, choices, evidence expectations, and rubric result.

## 4. Exact 75-minute flow

| Minutes | Chapter | Activity |
|---:|---|---|
| 0–8 | C1 — Claim versus record | Introduce worker claims, Kanban runs, and evidence tiers. |
| 8–18 | C2 — Giant task failure | Observe timeout and predict retry, reclaim, block, or split. |
| 18–30 | C3 — Recovery design | Compare a giant task with dependency-bound microtasks. |
| 30–42 | C4 — Review provenance | Test whether `review_requested` alone proves approval. |
| 42–54 | C5 — Independent QA | Inspect mutation, browser, security, and performance evidence. |
| 54–65 | C6 — Done versus L5 | Compare two `done` tasks with accepted and pending artifacts. |
| 65–72 | C7 — Learner rehearsal | Record a local intervention choice and apply the rubric. |
| 72–75 | C8 — Debrief export | Export the Markdown report and state one transfer lesson. |

Total: **75 minutes**.

## 5. Instructor Mode

Instructor Mode MUST provide:

- scenario selector;
- current chapter title, duration, objective, and highlighted task/event reference;
- previous/next chapter controls;
- checkpoint question;
- hidden instructor note with an explicit reveal control;
- learner choice controls stored only in browser session state;
- rubric feedback for the selected choice;
- Markdown report export;
- stable DOM test IDs listed in §10.

Changing chapters MUST NOT mutate the source fixture, scenario pack, or Kanban database.

## 6. Live and Replay behavior

- Live continues to read the configured real Kanban board and cursor-based event stream.
- Replay continues to consume deterministic fixture frames.
- Instructor Mode may reference either a real task ID or a Replay frame index.
- Scenario content MUST NOT synthesize lifecycle writes or execute commands.
- A missing task/event reference degrades to a visible instructional warning, never a crash.
- Paced 1× remains approximately four events per second and is reported separately from unpaced renderer throughput.

## 7. Done versus artifact acceptance

The interface MUST render lifecycle status and artifact acceptance as separate surfaces.

- `done` means the Kanban task reached its lifecycle terminal state.
- L5 requires `done`, valid completed independent L2 review provenance, and a Coco acceptance comment according to the existing canonical predicate.
- `review_requested` alone MUST NOT produce L2 or L5.
- Instructor Mode MUST include one comparison chapter where two tasks are both `done` but only one is L5 accepted.

## 8. Learner rehearsal and rubric

Learner choices are read-only rehearsal objects:

```text
scenario_id, chapter_id, choice_id, chosen_at, feedback
```

They MAY be held in React state or `sessionStorage`. They MUST NOT call write endpoints or write SQLite/Kanban records.

Rubric dimensions, each scored 0–2:

1. Evidence grounding
2. Reviewer independence
3. Audit-trail preservation
4. Security hygiene
5. Contract integrity

A scenario choice declares expected strengths and an explanation. Scoring is deterministic and derived from the selected choice metadata, not from an LLM call.

## 9. Safety and accessibility

- All scenario strings are untrusted and rendered only as React text children.
- `innerHTML`, `dangerouslySetInnerHTML`, `eval`, `Function`, and direct session-token access remain forbidden.
- Scenario packs cannot contain executable commands, HTML rendering directives, credentials, or connection strings.
- Secret-like values are masked by the existing backend scrubber before display/export.
- Controls are keyboard reachable and have visible labels.
- Current chapter, revealed note, learner feedback, and export status use appropriate `aria-live` or status semantics.
- Color is not the sole distinction for acceptance or rubric state.

## 10. Stable machine-test IDs

Required IDs:

- `instructor-mode-toggle`
- `scenario-selector`
- `scenario-title`
- `chapter-progress`
- `chapter-title`
- `chapter-objective`
- `chapter-question`
- `chapter-prev`
- `chapter-next`
- `instructor-note-toggle`
- `instructor-note`
- `learner-choice`
- `rubric-feedback`
- `lecture-report-export`
- `lecture-warning`

Existing Live, Replay, task status, evidence, and artifact-acceptance IDs remain supported.

## 11. Acceptance criteria

### Contract/API

- AC-L01: Scenario list and detail are read-only and deterministic.
- AC-L02: Invalid schema or ID produces a stable 400/404 response without a traceback or path disclosure.
- AC-L03: Active installation finds bundled scenario packs beside the plugin when no external scenario directory exists.

### Instructor experience

- AC-L04: The canonical scenario exposes exactly eight chapters totaling 75 minutes.
- AC-L05: Previous/next controls clamp at the first/last chapter.
- AC-L06: Instructor notes are hidden by default and require an explicit reveal.
- AC-L07: A missing highlight reference produces `lecture-warning` and does not crash.

### Learner and rubric

- AC-L08: Choosing an intervention changes only browser-local state; Kanban DB checksum remains unchanged.
- AC-L09: Rubric scoring is deterministic and displays an explanation.
- AC-L10: Markdown export includes scenario, chapter choices, rubric totals, evidence expectations, and no secret values.

### Browser and regression

- AC-L11: Desktop and 390px mobile have no unexpected horizontal overflow.
- AC-L12: Live, Replay, Instructor Mode, done-versus-L5 comparison, and hostile text run with zero console/page/network errors.
- AC-L13: Conversation DOM virtualization remains at or below 200 rows.
- AC-L14: Existing P1–P15 performance thresholds are unchanged and still pass.
- AC-L15: Existing security and regression suite passes.

## 12. Non-goals for Lecture MVP

- No learner-triggered Kanban writes.
- No authentication or role-management replacement.
- No LMS, cohort, attendance, gradebook, or cloud synchronization.
- No LLM-generated grading.
- No arbitrary scenario JavaScript, shell commands, templates, or HTML.
- No modification of Hermes core or the bundled Kanban plugin.
- No replacement of existing Live/Replay evidence semantics.

## 13. Delivery definition

Lecture MVP is deliverable only when:

1. the versioned scenario protocol and canonical scenario validate;
2. Instructor Mode and read-only learner rehearsal work in the active `coco` installation;
3. the 75-minute flow can be completed in real Chromium;
4. Markdown debrief export is verified;
5. Bori independently passes security, regression, browser, mobile, and read-only checks; and
6. Coco records an unqualified final acceptance with exact commit and installed path.
