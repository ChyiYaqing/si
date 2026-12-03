# Compatibility

| Upstream capability | Codex behavior | Preconditions and differences |
| --- | --- | --- |
| 59 Skills and 22 playbooks | Packaged native Skills, plus an on-demand Benny playbook | 58 retain explicit-only invocation. Setup remains eligible for implicit discovery. Use the plugin-qualified name. |
| Workflow routing and rules | `poteto-mode` routes work from the user's goal. The package uses `AGENTS.md` for its own maintenance instructions | Invoke the router at the start of a task. Target repos keep their existing project instructions. |
| Task, poteto-agent and Comment Sicko | Six custom TOML roles and native subagents | The installer registers roles separately because Codex does not discover custom agents from the plugin's cache by itself. Built-in roles accept equivalent briefs. |
| Multiple vendors and model rules | Independent reviewer contexts, role-specific briefs and Codex model configuration | Roles inherit the configured model and effort. Cross-provider results require actual separate provider runs. |
| Background agents and cloud isolation | Native delegate lifecycle and separate worktrees or output paths | Worktrees isolate files. Shared ports, build caches and other machine resources require their own allocation. |
| History, decisions and pickup | Scoped App Server thread history, decision TSV and `codex resume` | The history helper uses exact starting directories and a known thread ID for turns. Ephemeral or remote history depends on the current host. |
| GitHub watch-pr, reviews and stack shipping | Bundled watcher, `gh` or configured Origin, and Codex verifiers | Watcher runs with Bun and has no third-party runtime dependencies. Live checks require GitHub access and `gh`. Existing Bugbot feedback is handled as review evidence. |
| Live UI and CLI proof | Repository test driver and tools the session exposes | Record the actual surface and evidence. Tool availability can differ by client. |
| TLA+ and Lean | Bundled statechart implementation and regression corpus | See [statechart](../skills/statechart/SKILL.md) for supported JS runtimes, Java/TLC, Lean and toolchain pins. |
| Routine UI and Benny | On-demand [Benny](../skills/poteto-mode/playbooks/benny.md) and [bot UI](../skills/make-bot-ui/SKILL.md) | A live event trigger requires a scheduler and authorized connector. No Cursor webhook is packaged. |
| Hooks and MCP | Uses the Codex session's existing tooling | The upstream plugin has no lifecycle hook or bundled server to port. The package requires no new connector or credentials. |
| PR publishing and destructive actions | Scoped workflows obey current user authorization | Keep local verification evidence when a remote or irreversible step is outside the authorized scope. |

Sources: [plugin packaging](https://developers.openai.com/plugins/build/plugins), [Codex subagents](https://learn.chatgpt.com/docs/agent-configuration/subagents), [skill metadata](https://learn.chatgpt.com/docs/build-skills#optional-metadata), and [project instructions](https://learn.chatgpt.com/docs/agent-configuration/agents-md).
