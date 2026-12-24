# si

[English](README.md)

本仓库维护 [pstack](https://github.com/cursor/plugins/tree/main/pstack)（上游 v0.15.51）的多客户端移植版本、Claude Code 与 Antigravity 的命令行状态栏脚本，以及配套架构图与分享文档。

## 仓库目录结构

| 路径 | 说明 |
| --- | --- |
| `plugins/pstack/` | 上游 Cursor 插件快照（v0.15.51），包含 60 个技能（36 个工作流技能与 24 条工程原则）、`poteto-mode` 内置 22 个剧本，以及休眠态 `benny` 自动化包。 |
| `plugins/pstack-claude/` | Claude Code 移植版，包含 61 个技能（60 个上游 + `deslop`）、22 个剧本、`.claude-plugin/plugin.json` 及 [Claude Code 适配文档](plugins/pstack-claude/docs/harness/claude-code.md)。 |
| `plugins/pstack-codex/` | Codex CLI 移植版，包含 61 个技能（60 个上游 + `deslop`）、23 个剧本（新增按需 `benny.md`）、`agents/` 下 6 个托管角色 TOML 文件、安装管理脚本（`install.sh`、`update.sh`、`uninstall.sh`）与校验脚本 `scripts/validate.sh`。 |
| `plugins/pstack-gemini/` | Antigravity（`agy`）与 Gemini 移植版，包含 61 个技能（60 个上游 + `deslop`）、22 个剧本、Gemini 优先模型路由配置 [rules/pstack-models.md](plugins/pstack-gemini/rules/pstack-models.md) 及 [Antigravity 适配文档](plugins/pstack-gemini/docs/harness/antigravity.md)。 |
| `docs/pstack_tutorial.md` | 研发内部分享讲义与逐字演讲稿，覆盖 `pstack` 四层架构、五要素 Prompt 写法与团队落地建议。 |
| `docs/images/` | 可编辑 `.drawio` 源文件及 2x 高清导出 PNG，包含四层架构图、粘性会话流程图以及中英双版技能全景图。 |
| `docs/scripts/` | 技能全景图的确定性生成脚本（`build_pstack_skills_map.py`）与结构校验脚本（`verify_skills_map.py`）。 |
| `.claude/statusline.sh` | Claude Code 状态栏脚本，展示当前模型、上下文窗口占比以及 5 小时与 7 天额度使用率。 |
| `.gemini/antigravity-cli/statusline.sh` | Antigravity（`agy`）状态栏脚本，展示 Agent 状态、子代理任务数、模式、模型、上下文占比及多厂商额度桶。 |

## 技能与剧本全景图

![pstack Agent Skills 与 Playbooks 全景图](docs/images/pstack-skills-map.zh-CN.drawio.png)

可编辑源文件与配套图表均位于 `docs/images/`：

- [pstack-skills-map.zh-CN.drawio](docs/images/pstack-skills-map.zh-CN.drawio) 与 [pstack-skills-map.zh-CN.drawio.png](docs/images/pstack-skills-map.zh-CN.drawio.png)（中文技能全景图）
- [pstack-skills-map.drawio](docs/images/pstack-skills-map.drawio) 与 [pstack-skills-map.drawio.png](docs/images/pstack-skills-map.drawio.png)（英文技能全景图）
- [pstack-architecture.drawio](docs/images/pstack-architecture.drawio) 与 [pstack-architecture.drawio.png](docs/images/pstack-architecture.drawio.png)（四层系统架构图）
- [pstack-sticky.drawio](docs/images/pstack-sticky.drawio) 与 [pstack-sticky.drawio.png](docs/images/pstack-sticky.drawio.png)（粘性会话流程图）

## 多客户端插件对照

| 目录 | 目标客户端 | 技能数 | 剧本数 | 主入口命令 | 参考文档 |
| --- | --- | --- | --- | --- | --- |
| `plugins/pstack` | Cursor | 60 | 22 | `/poteto-mode` | [README](plugins/pstack/README.md) |
| `plugins/pstack-claude` | Claude Code | 61（`+deslop`） | 22 | `/pstack:poteto-mode` | [Claude 适配说明](plugins/pstack-claude/docs/harness/claude-code.md) |
| `plugins/pstack-codex` | Codex CLI | 61（`+deslop`） | 23 | `$pstack-codex:poteto-mode` | [Codex 中文说明](plugins/pstack-codex/README.zh-CN.md)、[兼容性矩阵](plugins/pstack-codex/docs/compatibility.md) |
| `plugins/pstack-gemini` | Antigravity（`agy`） | 61（`+deslop`） | 22 | `/pstack:poteto-mode` | [Antigravity 适配说明](plugins/pstack-gemini/docs/harness/antigravity.md) |

### Codex CLI 安装

在 macOS 或 Linux 上使用 Bash、Python 3.11 及以上版本，以及 Codex CLI 0.172.0 或兼容版本运行：

```sh
cd plugins/pstack-codex
./install.sh
```

拉取更新后运行 `./update.sh` 刷新缓存，卸载运行 `./uninstall.sh`，打包与工作树校验运行 `./scripts/validate.sh`。

### Antigravity（`agy`）配置

将 `plugins/pstack-gemini` 部署至 `~/.gemini/config/plugins/pstack`。该移植版提供 Gemini 优先的分角色模型规则 [plugins/pstack-gemini/rules/pstack-models.md](plugins/pstack-gemini/rules/pstack-models.md) 与工具映射说明 [plugins/pstack-gemini/docs/harness/antigravity.md](plugins/pstack-gemini/docs/harness/antigravity.md)。

### Claude Code 与 Cursor 配置

Cursor 用户可通过 `/add-plugin pstack` 安装上游版本或加载 `plugins/pstack`。Claude Code 用户可从 `cursor/plugins` 安装或使用 `plugins/pstack-claude`，随后执行 `/pstack:setup-pstack` 生成 `~/.claude/rules/pstack-models.md`。

## 命令行状态栏脚本

两份状态栏脚本均从 `stdin` 读取会话 JSON 状态并依赖 `jq`：

- `.claude/statusline.sh` 用于 Claude Code，输出模型名称、上下文占比与 5 小时/7 天限流窗口。
- `.gemini/antigravity-cli/statusline.sh` 用于 `agy`，输出 Agent 运行状态、子代理任务、模式、模型、上下文占比及多厂商额度桶。

## 重新生成与校验全景图

重新生成中英双版 `.drawio` 并对照 `plugins/pstack/skills/` 校验技能覆盖率与几何重叠：

```sh
python3 docs/scripts/build_pstack_skills_map.py --lang all
python3 docs/scripts/verify_skills_map.py docs/images/pstack-skills-map.drawio
python3 docs/scripts/verify_skills_map.py docs/images/pstack-skills-map.zh-CN.drawio
```

在 macOS 上通过本地 draw.io Desktop 导出 2x 高清 PNG：

```sh
/Applications/draw.io.app/Contents/MacOS/draw.io -x -f png -s 2 -b 10 \
	-o docs/images/pstack-skills-map.drawio.png \
	docs/images/pstack-skills-map.drawio

/Applications/draw.io.app/Contents/MacOS/draw.io -x -f png -s 2 -b 10 \
	-o docs/images/pstack-skills-map.zh-CN.drawio.png \
	docs/images/pstack-skills-map.zh-CN.drawio
```

## 上游来源与许可证

仓库内置的 `pstack` 插件跟踪上游 [cursor/plugins `pstack` v0.15.51](https://github.com/cursor/plugins/tree/main/pstack)，遵循 [MIT 许可证](plugins/pstack/LICENSE)。
