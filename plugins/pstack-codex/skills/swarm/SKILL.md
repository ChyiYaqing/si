---
name: swarm
description: "Fan out N parallel workers, drain them, and return one report. Use for $pstack-codex:swarm, 'swarm this', or parallel coverage, races, gauntlets, and exploration."
---

# Swarm

## Start

Track the following phases in the Codex session plan or a short checklist.

1. Frame
2. Fan out
3. Aggregate
4. Report

## Phase A: Frame

1. State the done predicate and the artifact or report the swarm must return.
2. Choose the shape. Partition into slices, race N workers on identical briefs, or mix both. For a race or mixed shape, declare `first pass`, `rank all`, or `best-of` before spawning.
3. Decide the role for each slice. Use a reviewer or verifier for read-only checks and an implementer for writes. Inherit the session model unless known compatible overrides were requested. Label arms by model only for a verified model race.
4. Give each worker its own writable output when it writes. When workers verify or measure commits, each brief names the exact SHAs. A measurement brief also names the method (sample count, what one sample is, order). The worker records both in its result.

## Phase B: Fan out


Launch native Codex subagents up to the session's capacity. Put the exact base SHA and assigned output directory or worktree in each brief. Use the [harness guide](../../docs/harness/codex.md#delegation) for fallback roles and isolation. If native delegation is unavailable, run the independent scopes sequentially and report which result lacked an independent worker.

Every brief stands alone. Include the goal, scope, exact slice or race arm, how to verify, and what to report. Reports use `PASS`, `ISSUES`, or `BLOCKED` with evidence. A worker that can prove a defect reports `ISSUES` and lists every issue it can prove, not only the first.

If a worker drops out, proceed with N-1 and note it.

## Phase C: Aggregate

Read the terminal results. Drop a result that does not record the SHAs and method its brief names, and respawn that worker once. After a second miss, record a gap. A gap does not count as a pass. For coverage, every required slice needs a result. For a race, apply the selection rule declared up front. Use first pass, rank all, or best-of. Do not paste raw worker dumps.

## Phase D: Report

Return one consolidated in-chat report with a result table, issue one-liners, gaps or dropouts, and the race rule when used.
