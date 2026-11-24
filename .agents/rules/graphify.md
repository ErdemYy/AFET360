---
trigger: always_on
description: Consult the shared AFET360 graphify knowledge graph at graphify-out/ for codebase and architecture questions.
---

## Graphify (AFET360 workspace rule)

This project maintains a single shared Graphify knowledge graph at `graphify-out/` used by both Codex and Google Antigravity.

Rules:
- For codebase or architecture questions when `graphify-out/graph.json` exists, start with the local Windows CLI at `.tools/bin/graphify.exe`:
  - `.\.tools\bin\graphify.exe query "<question>" --budget 900`
  - `.\.tools\bin\graphify.exe path "<A>" "<B>" --undirected --graph graphify-out/graph.json`
  - `.\.tools\bin\graphify.exe explain "<symbol>" --graph graphify-out/graph.json`
  - `.\.tools\bin\graphify.exe section "<heading>" --graph graphify-out/graph.json`
- Read `graphify-out/GRAPH_REPORT.md` and `graphify-out/scope-manifest.json` to verify graph freshness and Git scope before relying on graph output.
- Always distinguish `EXTRACTED` edges from `INFERRED` edges and verify critical architectural or scientific decisions against the actual source code and technical documentation.
- Do not create a second independent knowledge graph, do not enable watch daemons, Git hooks, MCP auto-servers, or Graphify Cloud/external providers without explicit user approval.
- After modifying allowlisted code or technical docs at the end of an accepted phase, check `.graphifyignore` and perform the supported incremental update per `docs/GRAPHIFY_WORKFLOW.md`.
