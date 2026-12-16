# pstack for Codex

[English](README.md) · [工作流指南](docs/guide/README.md) · [兼容性矩阵](docs/compatibility.md)

pstack 将可验证的工程工作流带到 Codex。插件包含上游的 60 个 Skills、6 个原生子 Agent 角色，以及会话恢复、PR 监控和形式化验证工具。

## 安装

macOS 或 Linux 需要 Bash、Python 3.11 及以上，以及支持本地插件命令的 Codex CLI。已验证的 CLI 版本为 0.172.0。

```sh
cd pstack-codex
./install.sh
```

安装脚本注册本地 marketplace、启用插件，并在 `$CODEX_HOME/agents/` 下安装六个普通 TOML 角色文件。默认目录为 `~/.codex/agents/`。保持源码目录的位置稳定，方便 Codex 刷新缓存。三个安装管理脚本都接受 `--codex-home PATH`，可用于独立配置目录。

- 更新源码后执行 `./update.sh`。版本号相同时也会刷新插件缓存。
- 安装和更新会自动迁移旧版角色软链接，并在 `$CODEX_HOME/.pstack-roles.json` 中记录文件的 SHA-256 摘要。遇到用户修改过的角色或同名自建文件时，安装和更新会停止，卸载会保留这些文件。
- 执行 `./uninstall.sh` 可移除插件、marketplace 和安装脚本管理且未经修改的角色文件。
- 可在受信任项目的 `.codex/agents/` 中添加同名角色，覆盖用户级角色并设置当前环境支持的模型。

## 调用

安装后打开新 Codex 会话，从 `$` 选择器选中技能，或输入完整名称。

```text
$pstack-codex:poteto-mode 重构 RPC 模块。验收条件是现有 API 保持兼容，相关用例全部通过。
$pstack-codex:how 说明 RPC 请求从入口到 handler 的调用链，并定位到文件与符号。
$pstack-codex:arena 比较两种缓存数据结构，用相同用例验证。
$pstack-codex:interrogate 独立审查当前 diff，找出有证据的行为回归。
```

子 Agent、会话恢复及其他工具用法见 [Codex 运行指南](docs/harness/codex.md)。GitHub PR 监控需要 `gh` 和 Bun。TLA+ 与 Lean 检查需要对应工具链。

## 维护

通过 `scripts/validate.sh` 验证插件布局、Git 工作树审计和隔离环境中的 Codex 安装流程。固定版本、补丁和更新方法见 [上游同步说明](docs/upstream.md)。

上游为 [Cursor pstack 0.15.51](https://github.com/cursor/plugins/tree/aa9d1dfec8a1e0a24e6cd71fb4f85d8ce66e75cb/pstack)，保留 [MIT 许可证](LICENSE)。
