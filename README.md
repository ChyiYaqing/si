# si

[中文说明](README_CN.md)

This repository maintains multi-runtime ports of [pstack](https://github.com/cursor/plugins/tree/main/pstack) (upstream v0.15.51), CLI statusline scripts for Claude Code and Antigravity, and visual architecture guides.

## Repository layout

| Path | Contents |
| --- | --- |
| `plugins/pstack/` | Upstream Cursor plugin snapshot (v0.15.51). Includes 60 skills (36 workflow skills and 24 engineering principles), 22 playbooks in `poteto-mode`, and the dormant `benny` automation pack. |
| `plugins/pstack-claude/` | Claude Code port with 61 skills (60 upstream plus `deslop`), 22 playbooks, `.claude-plugin/plugin.json`, and [Claude Code adapter docs](plugins/pstack-claude/docs/harness/claude-code.md). |
| `plugins/pstack-codex/` | Codex CLI port with 61 skills (60 upstream plus `deslop`), 23 playbooks (adds on-demand `benny.md`), 6 managed role TOML files under `agents/`, lifecycle scripts (`install.sh`, `update.sh`, `uninstall.sh`), and `scripts/validate.sh`. |
| `plugins/pstack-gemini/` | Antigravity (`agy`) and Gemini port with 61 skills (60 upstream plus `deslop`), 22 playbooks, Gemini-first role routing in [rules/pstack-models.md](plugins/pstack-gemini/rules/pstack-models.md), and [Antigravity adapter docs](plugins/pstack-gemini/docs/harness/antigravity.md). |
| `docs/pstack_tutorial.md` | Chinese technical sharing handout and speaker script covering the four-layer `pstack` architecture, five-part prompt structure, and team adoption notes. |
| `docs/images/` | Editable `.drawio` diagrams and 2x exported PNGs for the four-layer architecture, sticky session loop, and English/Chinese skills maps. |
| `docs/scripts/` | Deterministic generator (`build_pstack_skills_map.py`) and structural verifier (`verify_skills_map.py`) for the skills map diagrams. |
| `.claude/statusline.sh` | Claude Code statusline script that displays the active model, context window percentage, and 5-hour and 7-day rate-limit usage. |
| `.gemini/antigravity-cli/statusline.sh` | Antigravity (`agy`) CLI statusline script that displays agent state, subagent tasks, mode, model, context percentage, and multi-provider quotas. |

## Skills and playbooks map

![pstack Agent Skills and Playbooks Map](docs/images/pstack-skills-map.drawio.png)

Editable sources and related diagrams live in `docs/images/`:

- [pstack-skills-map.drawio](docs/images/pstack-skills-map.drawio) and [pstack-skills-map.drawio.png](docs/images/pstack-skills-map.drawio.png) (English map)
- [pstack-skills-map.zh-CN.drawio](docs/images/pstack-skills-map.zh-CN.drawio) and [pstack-skills-map.zh-CN.drawio.png](docs/images/pstack-skills-map.zh-CN.drawio.png) (Chinese map)
- [pstack-architecture.drawio](docs/images/pstack-architecture.drawio) and [pstack-architecture.drawio.png](docs/images/pstack-architecture.drawio.png) (four-layer architecture)
- [pstack-sticky.drawio](docs/images/pstack-sticky.drawio) and [pstack-sticky.drawio.png](docs/images/pstack-sticky.drawio.png) (sticky session workflow)

## Runtime plugins

| Directory | Target client | Skills | Playbooks | Entry command | Reference |
| --- | --- | --- | --- | --- | --- |
| `plugins/pstack` | Cursor | 60 | 22 | `/poteto-mode` | [README](plugins/pstack/README.md) |
| `plugins/pstack-claude` | Claude Code | 61 (`+deslop`) | 22 | `/pstack:poteto-mode` | [Claude adapter](plugins/pstack-claude/docs/harness/claude-code.md) |
| `plugins/pstack-codex` | Codex CLI | 61 (`+deslop`) | 23 | `$pstack-codex:poteto-mode` | [Codex README](plugins/pstack-codex/README.md), [Compatibility](plugins/pstack-codex/docs/compatibility.md) |
| `plugins/pstack-gemini` | Antigravity (`agy`) | 61 (`+deslop`) | 22 | `/pstack:poteto-mode` | [Antigravity adapter](plugins/pstack-gemini/docs/harness/antigravity.md) |

### Codex CLI setup

Run the bundled installer on macOS or Linux with Bash, Python 3.11 or later, and Codex CLI 0.172.0 or compatible:

```sh
cd plugins/pstack-codex
./install.sh
```

Run `./update.sh` after pulling changes, `./uninstall.sh` to remove managed files, and `./scripts/validate.sh` to verify packaging and worktree cleanliness.

### Antigravity (`agy`) setup

Install `plugins/pstack-gemini` into `~/.gemini/config/plugins/pstack`. The port ships a Gemini-first role configuration at [plugins/pstack-gemini/rules/pstack-models.md](plugins/pstack-gemini/rules/pstack-models.md) and tool mappings at [plugins/pstack-gemini/docs/harness/antigravity.md](plugins/pstack-gemini/docs/harness/antigravity.md).

### Claude Code and Cursor setup

For Cursor, install upstream `pstack` with `/add-plugin pstack` or load `plugins/pstack`. For Claude Code, install from `cursor/plugins` or use `plugins/pstack-claude`, then run `/pstack:setup-pstack` to write `~/.claude/rules/pstack-models.md`.

## CLI statusline scripts

Both statusline scripts read JSON state from `stdin` and require `jq`:

- `.claude/statusline.sh` formats model name, context window percentage, and 5-hour and 7-day rate-limit windows for Claude Code.
- `.gemini/antigravity-cli/statusline.sh` formats agent state, active subagents, mode, model, context usage, and provider quota buckets for `agy`.

## Regenerating and verifying diagrams

Regenerate both `.drawio` skills maps and verify them against `plugins/pstack/skills/`:

```sh
python3 docs/scripts/build_pstack_skills_map.py --lang all
python3 docs/scripts/verify_skills_map.py docs/images/pstack-skills-map.drawio
python3 docs/scripts/verify_skills_map.py docs/images/pstack-skills-map.zh-CN.drawio
```

Export high-resolution PNGs with local draw.io Desktop on macOS:

```sh
/Applications/draw.io.app/Contents/MacOS/draw.io -x -f png -s 2 -b 10 \
	-o docs/images/pstack-skills-map.drawio.png \
	docs/images/pstack-skills-map.drawio

/Applications/draw.io.app/Contents/MacOS/draw.io -x -f png -s 2 -b 10 \
	-o docs/images/pstack-skills-map.zh-CN.drawio.png \
	docs/images/pstack-skills-map.zh-CN.drawio
```

## Upstream and license

The bundled `pstack` plugins track [cursor/plugins `pstack` v0.15.51](https://github.com/cursor/plugins/tree/main/pstack) under the [MIT License](plugins/pstack/LICENSE).
