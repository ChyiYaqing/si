# pstack in Antigravity (`agy`)

pstack skills were originally authored with Cursor names. In Antigravity (`agy`), map Cursor-specific tool calls, subagent fields, models, and paths using the tables below. Never pass a field or model value that Antigravity's tool schema rejects.

## Tools

| Cursor | Antigravity (`agy`) |
| --- | --- |
| `Task` | `invoke_subagent` |
| `AskQuestion` | `ask_question` |
| Open a todolist / copy steps into todolist | `update_steps` |
| Run another pstack skill (`/name` or "the **name** skill") | `read_file` on `~/.gemini/config/plugins/pstack/skills/<name>/SKILL.md` and follow it. |
| `Grep`, `Glob` | `run_command` with `rg` / `find` or `read_file`. |

## Subagent fields

| Cursor | Antigravity (`agy`) |
| --- | --- |
| `subagent_type: generalPurpose` | `TypeName: "self"` |
| `subagent_type: "poteto-agent"`, `"comment-sicko"` | `TypeName: "poteto-agent"`, `"comment-sicko"` |
| `readonly: true` | `TypeName: "research"` (read-only sandbox, no network) |
| `readonly: false` | `TypeName: "self"` or `TypeName: "poteto-agent"` |
| `environment: "cloud"` | `Workspace: "branch"` or `Workspace: "share"` |
| `environment: "local"` | `Workspace: "inherit"` (default) |
| `run_in_background: true` | Built-in default of `invoke_subagent` (always async, reactive wakeup). |
| `resume` | `send_message` using the subagent's returned `conversationId`, or spawn fresh per pstack rules. |

## Models (Gemini-first)

Antigravity has two model surfaces:

1. **`invoke_subagent` (`Model` parameter)** accepts only 4 tiers:
   - `inherit` (default — uses the parent session model, e.g., Gemini 4 Neon)
   - `pro` (heavy reasoning / high-judgment tasks)
   - `flash` (fast parallel workers / routine checks / transcript mining)
   - `flash_lite` (trivial high-volume lookups)
2. **Exact model IDs** (verified via `agy models`, usable in `agy --model` or `/swarm` workers):
   - Gemini 4 Neon: `gemini-4-neon-xhigh`, `gemini-4-neon-high`, `gemini-4-neon-medium`, `gemini-4-neon-low`
   - Gemini 4 Carbon: `gemini-4-carbon-high`, `gemini-4-carbon-medium`, `gemini-4-carbon-low`
   - Gemini 4 Hydrogen: `gemini-4-hydrogen-xhigh`, `gemini-4-hydrogen-high`, `gemini-4-hydrogen-medium`, `gemini-4-hydrogen-low`
   - Cross-vendor options (e.g., Arena cross-judge when parent is Gemini): `claude-opus-5-5-high`, `claude-sonnet-5-5-high`

When a skill specifies an exact slug (e.g., `gemini-4-neon-xhigh`) and you are calling `invoke_subagent`:
- Map `*-xhigh` / `*-high` to `Model: "inherit"` (when matching parent) or `Model: "pro"`.
- Map `*-medium` / `*-low` to `Model: "flash"` or `Model: "flash_lite"`.
- Never pass a raw Cursor slug (like `claude-opus-5-5-xhigh-fast` or `claude-fable-5-2-high`) to `invoke_subagent`.

## Paths

| Cursor | Antigravity (`agy`) |
| --- | --- |
| `~/.cursor/rules/pstack-models.mdc` | `~/.gemini/config/plugins/pstack/rules/pstack-models.md` |
| `~/.cursor/plugins/` | `~/.gemini/config/plugins/` |
| `.cursor/skills/`, `~/.cursor/skills/` | `.agents/skills/`, `~/.agents/skills/` |
| `.cursor/rules/*.mdc` | `GEMINI.md` / `AGENTS.md` / `.agents/rules/*.md` |
| `~/.cursor/projects/<slug>/agent-transcripts/...` | `~/.gemini/antigravity-cli/brain/<conversation-id>/.system_generated/logs/transcript.jsonl` |

## Cursor-only features

Antigravity has no Cursor Automations (`api2.cursor.sh/automations`), Cursor Bugbot, Cursor Custom Modes, or `cursor-team-kit` (`/deslop`, `control-ui`, `control-cli`). When a step requires one, note `Skipped in Antigravity: <step>. <reason>.` and continue, using standard CLI / `gh` equivalents where applicable.
