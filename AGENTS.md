# AGENTS.md

本仓库（`gaohongkui/netkit`）的 Agent 维护规范统一收敛于内置 Skill：[`skills/netkit/SKILL.md`](./skills/netkit/SKILL.md)。

任何在此仓库工作的 Agent（Claude Code、Codex、Cursor 等）在修改规则、插件或脚本前，请先阅读并严格遵守 [`skills/netkit/SKILL.md`](./skills/netkit/SKILL.md)：

- **唯一手改规则源**：`ruleset/*.list`（纯文本无策略格式，严禁在行尾写策略组名称）。
- **快捷增删查工具**：`python3 scripts/netkit_ctl.py <list|search|add|move|remove> ...`
- **构建与校验命令**：每次改动 `ruleset/` 后必须运行 `python3 scripts/build.py`，并将生成的 `loon/plugins/*.lpx`、`substore/mihomo-patch.js`、`mihomo/override.yaml` 一并提交推送。
- **公开仓库红线**：本仓库为 Public，严禁提交任何订阅链接、密码、Token、私钥或非公开敏感信息。
