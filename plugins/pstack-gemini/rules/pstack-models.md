---
trigger: always_on
description: pstack per-role Gemini-first model choices for Antigravity
---

# pstack model configuration for Antigravity (Gemini-first)
# One line per role. Delete a line to fall back to the skill default.
# For `invoke_subagent`, map model choices to Antigravity tiers: `inherit`, `pro`, `flash`, `flash_lite`.
# For `swarm` or harnesses that accept exact model IDs, use slugs verified by `agy models`.
# See `~/.gemini/config/plugins/pstack/docs/harness/antigravity.md` for full tool/path mappings.
# defaults: 3
# budget: large (xhigh)
feature, refactoring: inherit
bug-fix: inherit
perf-issue: inherit
hillclimb: inherit
judgment and prose: pro
arena runners: gemini-4-neon-xhigh, gemini-4-carbon-high, gemini-4-hydrogen-high
arena cross-judge pool: gemini-4-neon-xhigh, claude-opus-5-5-high
swarm workers: flash
interrogate reviewers: gemini-4-neon-xhigh, gemini-4-carbon-high, claude-opus-5-5-high
