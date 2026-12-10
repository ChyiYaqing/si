---
name: setup-pstack
description: Configure which models pstack uses per role and at what reasoning budget. Detects your available models and writes an always-applied rule that overrides the skill defaults. Use for /setup-pstack, "configure pstack models", "pstack budget", or changing pstack's model choices.
---

# Setup pstack

Write `~/.gemini/config/plugins/pstack/rules/pstack-models.md`, an always-applied Antigravity plugin rule that sets pstack's model per role.

## Steps

### 1. Detect available models

Run `agy models` (or inspect the available models list) to enumerate the user's entitled model slugs, and remember that `invoke_subagent` accepts the 4 Antigravity model tiers: `inherit`, `pro`, `flash`, and `flash_lite`. Never write a real slug you have not confirmed is available via `agy models`. The tiers `inherit`, `pro`, `flash`, `flash_lite` (and aliases `inherit-parent`, `auto`) are always valid.

### 2. Load current state

The default role-to-model mapping is the Gemini-first rule shape shown in step 5 below. If `~/.gemini/config/plugins/pstack/rules/pstack-models.md` already exists, read it and treat its `# budget` line and its role values as the current choices. Otherwise start from those defaults. A line whose role is not in step 5, such as `hardest tasks`, `architect runners`, `reflect tooling`, or `why investigators`, is from a retired role. Drop it.

If migrating from an older Cursor config that contains unavailable Cursor-only slugs (such as `claude-opus-5-5-*-fast`, `claude-fable-*`, or `grok-*`), replace them with the Gemini-first Antigravity defaults from step 5 and tell the user which entries you replaced.

### 3. Budget, map, and confirm

**(a) Ask for a budget.** Prefer `ask_question` over free text. Offer these three options with these exact labels, and name the current budget when the rule records one. With no rule, say that `large` matches the skill defaults.

- `large — xhigh reasoning`
- `medium — high reasoning`
- `small — medium reasoning`

**(b) Apply it.** Build the working table from the skill defaults, and on a re-run keep any role the user changed by family, list, or tier (`inherit`, `pro`, `flash`, `flash_lite`). Each role using an exact Gemini 4 slug has a target effort moved by the budget on the ladder `xhigh` > `high` > `medium` > `low`: `large` keeps it, `medium` lowers it one step, and `small` lowers it two steps (clamped at the ladder bounds). For example, `gemini-4-neon-xhigh` becomes `gemini-4-neon-high` on `medium` and `gemini-4-neon-medium` on `small`; `gemini-4-carbon-high` (which tops out at `high`) becomes `gemini-4-carbon-medium` on `medium` and `gemini-4-carbon-low` on `small`. If the shifted slug is not in `agy models`, pick the highest available effort at or below the target in the same family. Tier values (`inherit`, `pro`, `flash`, `flash_lite`) do not rewrite unless the user changes them.

**(c) Show the roles and confirm.** Show every role with its model, marking any real slug not in the `agy models` output as needing a choice. Also list each line step 2 dropped. Ask whether to accept as-is or change specific roles, offering `inherit` / `pro` / `flash` / `flash_lite` plus the detected Gemini and cross-vendor models. Prefer `ask_question` over free text. For panel roles (`arena runners`, `interrogate reviewers`) the value is a list, and one subagent runs per entry, so the list length sets the count. `arena cross-judge pool` is also a list, but Arena runs one judge from a vendor other than the parent's when available (e.g., `claude-opus-5-5-high` when the parent is Gemini, or `gemini-4-neon-xhigh` when the parent is Claude). `swarm workers` is the default model for every worker unless a race or comparison assigns another model per arm.

### 4. Validate

Every real slug written must appear in `agy models`, and every tier value must be one of `inherit`, `pro`, `flash`, `flash_lite` (or alias `inherit-parent`, `auto`). If a chosen slug is unavailable, stop and ask again.

### 5. Write the rule

Write `~/.gemini/config/plugins/pstack/rules/pstack-models.md` with Antigravity YAML frontmatter (`trigger: always_on`), the `# defaults: 3` line, a `# budget` line with the chosen label and effort, and one line per role, using the same labels `poteto-mode` uses. Overwrite the whole file so re-runs stay idempotent. Shape:

```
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
```

### 6. Confirm

Tell the user the rule was written to `~/.gemini/config/plugins/pstack/rules/pstack-models.md` and that it applies automatically to new Antigravity sessions. Re-running this skill updates it.

### 7. Offer a verification skill (optional)

Check whether the project has a way to drive the real app for proof (a `verify-*` skill, or an existing harness). If not, offer once: "want a project-local verification skill, so agents can drive the app the way a user does and prove changes work? I can generate one with /create-verification-skill." On yes, invoke `/create-verification-skill` (resolves wherever pstack is installed: workspace, user, or plugin). On no, move on without pushing.

### 8. Offer a formal verification skill (optional)

Check whether the project already has a formal verification skill (a project skill that runs a model checker, a proof, or another verifier against the code). If not, offer once: "want a formal verification skill, so agents can prove a key property of your code holds in every case in scope, not only the cases tests reach? I can generate one with /create-formal-verification-skill." On yes, invoke `/create-formal-verification-skill` (resolves wherever pstack is installed: workspace, user, or plugin). On no, move on without pushing.
