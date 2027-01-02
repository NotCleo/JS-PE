---
description: "Phase 9: submission docs (architecture, ISA reference, verification write-up, AI-use disclosure, TT datasheet)"
---
Write/refresh, sourcing facts only from docs/spec/, 22_decisions.md, PROGRESS.md, test and formal results:
- README.md: what it is, block diagram, quick start (assemble → load → run), protocol table with measured limits.
- docs/02_architecture.md and docs/03_isa.md (from arch.md / isa.md, cleaned for readers).
- docs/10_verification.md: methodology, levels, coverage per protocol, formal results, GLS, timing, known limitations.
- docs/02_architecture.md: the key decisions from 22_decisions.md as a narrative, with rejected alternatives.
- docs/20_ai_usage.md: how Claude Code was used (phases, models, subagents, what humans decided/verified).
- docs/info.md: TT datasheet page.
No marketing language. Every number must have a source (test, report, or estimate marked as such).
