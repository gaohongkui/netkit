---
name: netkit
description: >-
  维护个人跨平台网络分流与插件仓库 gaohongkui/netkit（统一覆盖 Loon、Mihomo/Clash.Meta、OpenClash、Sub-Store）。
  支持通过自然语言增删查迁分流规则（自动补全产品关联域名、内网 DNS/Fake-IP 豁免联动）、新增地区/场景分流桶、编写自定义 Loon 插件（.lpx）与 Mihomo/Sub-Store 覆写脚本，并同步推送至 GitHub。
  当用户提到“netkit”、“加分流规则”、“让某网站/App 走美国/日本/香港/新加坡/直连/AI组”、“加内网直连”、“防 Fake-IP 劫持”、“写个 Loon 插件”、“修改代理规则”时立即激活。
  Use when managing routing rules, Loon plugins, or Mihomo/Sub-Store overrides in the gaohongkui/netkit repository.
license: MIT
compatibility: 需要 git、python3 与 gh CLI（无本地克隆时自动通过 gh 克隆或操作远端仓库）。
metadata:
  version: 0.1.0
  category: network
  tags: [proxy, loon, mihomo, clash, substore, routing-rules]
  summary-en: Maintain cross-platform routing rules, Loon plugins, and Mihomo/Sub-Store overrides in gaohongkui/netkit.
allowed-tools: Read Write Edit Bash
---

# Netkit 维护指南

通过自然语言维护 `https://github.com/gaohongkui/netkit` 仓库，确保一处修改同时在 **Loon（iOS/macOS）** 与 **Mihomo / OpenClash / Sub-Store（Windows/软路由）** 两端原生生效。

## 一、定位与同步仓库

执行任何修改前，先定位仓库并拉取远端最新提交（GitHub Actions 可能自动追加过构建 commit）：

1. 依次检查常见本地路径：`./`（若当前已在 `netkit` 仓库内）、`~/github/netkit`、`~/netkit`。
2. 找到本地仓库后，**必须先执行** `git pull --rebase origin main`，避免与远端 `github-actions[bot]` 的自动构建提交冲突。
3. 若当前机器尚未克隆 `netkit`，克隆到工作目录（如 `gh repo clone gaohongkui/netkit ~/github/netkit`）后再操作。

## 二、仓库不变量（严禁破坏）

1. **单一数据源**：所有常规分流规则**只能编辑 `ruleset/*.list`**。`loon/plugins/*.lpx`、`mihomo/override.yaml` 以及 `substore/mihomo-patch.js` 顶部的 `WORK_DIRECT_DOMAINS` 均由 `python3 scripts/build.py` 自动生成，切勿手改生成区。
2. **无策略纯文本格式**：`ruleset/*.list` 中每行只能写 `TYPE,VALUE`（IP 规则允许 `TYPE,CIDR,no-resolve`），**严禁在行尾写 `,US` / `,PROXY` / `,DIRECT` 等策略名**，否则 Mihomo `format: text` 会解析失败。
3. **仅限 5 种跨端 100% 兼容类型**：`DOMAIN`、`DOMAIN-SUFFIX`、`DOMAIN-KEYWORD`、`IP-CIDR`、`IP-CIDR6`，注释统一用 `#`。遇到单端专属规则（如 URL Rewrite、MITM、端口规则 `DEST-PORT` vs `DST-PORT`），放到 `loon/custom/` 或 `substore/`，绝不混入 `ruleset/*.list`。
4. **公开仓库隐私红线**：`gaohongkui/netkit` 为 **Public 公开仓库**。严禁提交任何机场订阅链接、节点密码、Token、真实内网 IP、MITM 私钥（`ca-p12` / `ca-passphrase`）或私有凭据。

## 三、六大默认分流桶判别准则

用户用自然语言提需求时，按以下准则选桶：

| 分流桶参数 | 对应文件 | 适用场景与特殊联动 |
| :--- | :--- | :--- |
| `work` | `ruleset/work-direct.list` | **企业办公与内网域名/网段**（如飞书、企微、公司内部后缀与企业借用网段）。除 `DIRECT` 外，`build.py` 会**自动将其注入 Loon `[General] real-ip / skip-proxy / bypass-tun`、`[Host] server:system` 及 Mihomo `dns.fake-ip-filter` + `sniffer.skip-domain`**，防止 Fake-IP 与 TUN 劫持企业 VPN 与内网解析。 |
| `direct` | `ruleset/direct.list` | **普通直连**（被公共 GFW/AI 规则误伤的国内网站、PT、联机游戏等，不需要系统 DNS 强绑定的放这里）。 |
| `ai` | `ruleset/ai.list` | **AI 与效率生产力工具**（Notion、Claude、ChatGPT、Gemini、Cursor、Perplexity 等）。Mihomo 端对应 `✦ 个人AI` 面板组，方便用户一键整体切地区。 |
| `us` | `ruleset/us.list` | **锁美区长尾桶**（零散需要固定走美国节点的网站/App）。 |
| `jp` | `ruleset/jp.list` | **锁日区长尾桶**（零散需要固定走日本节点的网站/App）。 |
| `hk` | `ruleset/hk.list` | **锁港区长尾桶**（零散需要固定走香港节点的网站/App，如 `orca.dev`）。 |

## 四、标准操作流程（SOP）

### 场景 1：增删查迁分流规则（最常用）

1. **全家桶域名补全（关键增值步骤）**：
   - 当用户说的是**产品名**而非单一静态域名（例如“让 Gemini 走 AI 组”、“把 Linear 放美区”、“加一下 Telegram/Discord/某服务”），先思考并补全该服务实际依赖的核心主域名、静态资源 CDN 域名与 API 域名（例如 Notion 需包含 `notion.com`、`notion.so`、`notion-static.com`、`notion.site`），避免页面半残或鉴权接口漏分流。
   - 若只是明确的单个小网站（如 `muse.ai`），直接添加主域名即可，不要过度发散无关公共 CDN（如 `cloudflare.com`、`amazonaws.com` 绝不能整站加进去）。
2. **使用内置 CLI 修改并自动构建校验**：
   ```bash
   # 查询现有规则防止冲突
   python3 scripts/netkit_ctl.py search <keyword>

   # 新增规则（支持直接传 URL、域名或显式 TYPE,VALUE；加 --move 可自动从旧桶迁移）
   python3 scripts/netkit_ctl.py add <work|direct|ai|us|jp|hk> <domain1> [domain2 ...] -c "产品注释名" --move

   # 删除规则
   python3 scripts/netkit_ctl.py remove <domain1> [domain2 ...]
   ```
   > `netkit_ctl.py` 会在修改 `.list` 后自动调用 `python3 scripts/build.py`，一次性重编 `loon/plugins/*.lpx`、同步 `substore/mihomo-patch.js` 内网豁免列表并更新 `mihomo/override.yaml`。若你在编辑器里手动改了 `.list`，必须手动补跑一次 `python3 scripts/build.py`。
3. **检查 Diff、提交并推送**：
   - 运行 `git status` 与 `git diff` 确认 `.list` 及生成的 `.lpx` / `.js` / `.yaml` 一并包含在本次提交中（本地直接把构建产物一起提交推送，省去等远端 Action 二次构建的延迟，客户端下一秒拉取即是最新）。
   - Commit 并执行 `git push origin main`。
4. **告知用户刷新方式**：
   - **OpenClash / Mihomo**：面板「规则 → 更新外部规则集」（若改动了 `work-direct.list` 内网域名且需立即生效 Fake-IP 豁免，提醒顺手点一次「更新订阅」）。
   - **Loon**：插件页下拉刷新。

### 场景 2：新增一个全新的分流桶（例如新增新加坡桶 `sg.list` 或流媒体桶）

新增分流桶必须**四处联动**，缺一不可：

1. **创建数据源**：新建 `ruleset/<key>.list`。
2. **注册 CLI 别名**：在 `scripts/netkit_ctl.py` 的 `BUCKET_ALIASES` 中登记 `<key>`。
3. **注册 Loon 插件与独立 YAML**：在 `scripts/build.py` 的 `PLUGIN_SPECS` 中新增对应项（图标统一优先选用 `https://cdn.jsdelivr.net/gh/Koolson/Qure@master/IconSet/Color/<Icon>.png`，先用 `curl -I` 验证返回 `200`；非直连插件 `policy` 设为 `"PROXY"`，头部使用无空格 `#!key=value`），并在 `render_standalone_mihomo_override()` 中补充对应组与 `rule-providers`。
4. **注册 Mihomo / Sub-Store 面板组**：在 `substore/mihomo-patch.js` 中：
   - `netkitGroupNames`、`personalGroups` 增加 `✦ 个人<名称>`（`type: "select"`，首位默认用 `ensureRegionGroup()` 自适应嗅探对应地区）；
   - `providerDefs` 与 `injectedRules` 增加 `netkit-<key>`；
   - 运行 `python3 scripts/build.py` 并用 `node` 测试 `mihomo-patch.js` 幂等性与输出无误后提交推送。
   - **提醒用户**：新生成的 `loon/plugins/my-<key>.lpx` 首次需要加进 Loon `[Plugin]`（若在本机 Mac 上且用户允许，可直接帮用户备份并写入 `~/Library/Mobile Documents/iCloud~com~ruikq~decar/Documents/Configs/Loon_Advanced_Config_By_iKeLee.lcf`，加上 `policy=<对应自动场景>, pin=true, enabled=true`）。

### 场景 3：编写独立 Loon 插件（去广告 / Rewrite / MITM / 脚本）

当需求涉及 URL 重写、Header 修改、去开屏广告或 JS 脚本时：

1. 在 `loon/custom/<plugin-name>.lpx` 创建插件（不要放进 `loon/plugins/`，以免与自动编译产物混淆）；若附带 JS 脚本，放于 `scripts/http/<name>.js` 并通过 GitHub Raw URL 引用。
2. 插件头部规范（等号两侧不留空格以确保全版本图标兼容）：
   ```ini
   #!name=Netkit - <插件名称>
   #!desc=<功能简述与参数说明>
   #!author=gaohongkui
   #!homepage=https://github.com/gaohongkui/netkit
   #!icon=https://cdn.jsdelivr.net/gh/Koolson/Qure@master/IconSet/Color/<Icon>.png
   ```
3. 若插件内含需要走代理的 `[Rule]`，策略统一写 `, PROXY` 让用户在 Loon UI 选择策略组。
4. 推送至 `main` 后，给出直装 Raw 链接：`https://raw.githubusercontent.com/gaohongkui/netkit/main/loon/custom/<plugin-name>.lpx`。
