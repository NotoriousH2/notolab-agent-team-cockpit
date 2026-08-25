# NotoLAB Agent Team Cockpit — Project Brief

## Goal

Build a standalone Hermes web-dashboard plugin that turns the existing durable Kanban board into a lecture-ready multi-agent development cockpit without modifying Hermes core.

## Runtime integration

- Installable under `~/.hermes/plugins/notolab-agent-team-cockpit/`.
- Uses the Hermes Dashboard Plugin SDK and authenticated plugin API routes.
- Reads the same per-board Kanban SQLite data used by workers, CLI, gateway dispatcher, and the built-in Kanban dashboard.
- Must work with named profiles `coco`, `nari`, `kongyi`, `bori`, and `dori`.

## Required teaching surfaces

1. Pipeline/task graph and profile lanes.
2. Structured live conversation generated from task comments, events, heartbeats, review transitions, and run summaries.
3. Evidence panel that distinguishes worker claims, independent review, CI, browser gate, and final acceptance.
4. Human controls for comment, dispatch nudge, task inspection, and external evidence links.
5. Live mode and deterministic replay mode.
6. Presentation-friendly Korean UI with explicit role colors and accessible status labels.

## Non-goals

- Do not fork or patch Hermes core.
- Do not expose raw chain-of-thought, credentials, environment secrets, or unbounded terminal logs.
- Do not treat Kanban `done` as artifact acceptance.
- Do not require a GitHub token for local/Kanban-only use.

## Quality gates

- Deterministic backend and frontend tests.
- Browser E2E against a real local Hermes dashboard/plugin install.
- Security checks for HTML injection, path traversal, command injection, and secret leakage.
- Performance benchmark with explicit dataset, latency, payload, and event-render targets.
- Independent Bori review and Coco final acceptance.
