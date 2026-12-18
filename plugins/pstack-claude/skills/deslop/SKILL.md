---
name: deslop
description: "Strip slop from a branch's code diff before commit, keeping behavior."
disable-model-invocation: true
---

# Deslop

In Claude Code, read [the Claude Code adapter](../../docs/harness/claude-code.md) once per session before you follow this skill. It maps the Cursor names in pstack skills to Claude Code.

Strip the slop a branch adds to code. Keep behavior.

## Scope

Use the caller's files or diff. Otherwise use the current diff against the base branch, default `main`, including the working tree. Edit only lines the diff adds or changes, plus the lines a removal orphans.

## Slop

Slop is code the diff adds that the surrounding file would not have written. Judge each hunk against its own file's style, then against these classes:

- **Restating comments.** A comment that repeats the next line or narrates the change ("now we", "added to fix"). Delete it. Leave every other comment to **no-comments**.
- **Unsupported guards.** A `try`/`catch`, null check, fallback, retry, or validation on a path whose input is already trusted: an internal type, or a value checked at the boundary. Guards belong at system boundaries, per the **principle-boundary-discipline** skill. Keep a guard you cannot prove redundant, and report it open.
- **Type escapes.** A cast to `any`, `as unknown as`, `# type: ignore`, `@ts-expect-error`, `!`, or `cast()` that only silences the checker. Fix the type, or report it open.
- **Deep nesting.** Branches an early return or guard clause flattens.
- **Dead weight.** Unused imports, variables, parameters, and helpers; a one-caller wrapper the diff introduced; a compatibility shim or flag with no caller. Apply the **principle-laziness-protocol** skill.
- **Unrelated edits.** Reformatting, renames, and refactors outside the change's purpose. Revert them.
- **Local style breaks.** Naming, logging, error handling, or test shape that the file's own patterns contradict.

## Steps

1. Read the scoped diff hunk by hunk, with enough of each file to know its style. Done when every hunk is marked clean or slop with its class.
2. Fix each finding with the smallest edit. Change behavior only to fix a clear bug, and name the bug.
3. Run the repo's checks for the touched paths: tests, type check, lint. Done when they pass, or every failure also fails on the base.
4. Report in one to three sentences: removals by class, any bug fixed, and open guards or type escapes.
