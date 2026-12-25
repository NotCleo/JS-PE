---
description: "Phase 9: submission docs (architecture, ISA reference, verification write-up, AI-use disclosure, TT datasheet)"
---
Write/refresh, sourcing facts only from docs/spec/, DECISIONS.md, PROGRESS.md, test and formal results:
- README.md: what it is, block diagram, quick start (assemble → load → run), protocol table with measured limits.
- docs/ARCHITECTURE.md and docs/ISA_REFERENCE.md (from ARCH.md / ISA.md, cleaned for readers).
- docs/VERIFICATION.md: methodology, levels, coverage per protocol, formal results, GLS, timing, known limitations.
- docs/DESIGN_RATIONALE.md: the key decisions from DECISIONS.md as a narrative, with rejected alternatives.
- docs/AI_USAGE.md: how Claude Code was used (phases, models, subagents, what humans decided/verified).
- docs/info.md: TT datasheet page.
No marketing language. Every number must have a source (test, report, or estimate marked as such).
