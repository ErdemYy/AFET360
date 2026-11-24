---
trigger: always_on
description: AFET360 shared Codex and Google Antigravity development protocol, role boundaries, scientific integrity, and handoff discipline.
---

# AFET360 shared agent workflow

`AGENTS.md` is the canonical rule source for both Codex and Google Antigravity. Follow every rule in `AGENTS.md` plus these workspace guardrails:

## Session startup and handoff
- At session start, read `docs/PROJECT_STATUS.md`, `docs/ROADMAP.md`, `docs/AGENT_HANDOFF.md`, and inspect the Git working tree (`git status`, `git branch --show-current`, `git log --oneline`).
- Preserve the previous agent's work, Git history, local `.venv`, locked pnpm/Node toolchain, Docker Compose PostgreSQL volume, and shared `graphify-out/` graph.
- Never run destructive commands (`git reset --hard`, `git clean` on user files, force push, history rewrite, DB reset, or volume deletion).
- At the end of every development session, update `docs/AGENT_HANDOFF.md` without recording credentials, API keys, or personal paths.

## Permanent agent role split
- **Antigravity (Gemini 4 Neon High)**: Primary owner for backend (FastAPI), PostgreSQL/PostGIS, scientific data models, provider adapters (Open-Meteo, NASA FIRMS, AFAD, USGS), worker/scheduler, data processing & quality checks, approved ML & scientific compute engines, Docker/infrastructure, tests, technical documentation, and bug fixes.
- **Codex**: Primary owner for UI/UX design, frontend development, landing page, dashboard, design system, animations, 3D globe/maps, visual charts, premium UX, critical architecture reviews, and independent code audits.
- Antigravity must **not** create new visual designs or alter existing frontend design without explicit user approval. If a minimal frontend adjustment is strictly required for backend compatibility, report the rationale and exact scope first.

## Scope, science, and safety gates
- Never start a new phase without explicit user approval; keep unapproved phases outside active implementation.
- Preserve all scientific boundaries in `docs/SCIENTIFIC_BOUNDARIES.md` and `docs/TEMPORAL_SEMANTICS.md`: never invent `published_at` or `forecast_initialized_at`, never substitute `retrieved_at` for forecast issue time, keep `as_of_eligible=false` when provenance proof is absent, separate real vs synthetic data and official alerts vs research outputs.
- Run targeted, risk-focused tests; never fabricate test results or claim previous runs as re-executed.
- Never push unaccepted work to `main`; keep secrets, `.env`, raw provider archives, DB dumps, model weights, and personal identifiers out of Git and Graphify.
