# Netkit

个人跨平台网络分流规则库、Loon 插件与 Mihomo 自适应覆写工具箱。  
支持 **Loon（iOS / macOS）**、**Mihomo / Clash.Meta（Clash Verge Rev / Mihomo Party / FlClash）**、**OpenClash** 与 **Sub-Store**。

> **核心理念**：站在任意社区底包（如 `iKeLee`、`powerfullz`、`ACL4SSR`）的肩膀上，只维护属于自己的 5% 增量规则。**只改 `ruleset/*.list` 一处，全平台原生生效；换机场、换底包零代码改动，日常切地区直接在客户端面板点选即可。**

![Netkit 跨平台网络分流架构](./assets/architecture.svg)

> 完整拓扑源码（Mermaid）以及**家庭主旁路由三层解耦**、**现代原生分流 DNS 收敛**与 **macOS Loon + 企业 VPN（Cisco AnyConnect）零冲突共存**的设计原理，请查看 [架构设计说明 (`docs/architecture.md`)](docs/architecture.md)。

---

## 一、分组与插件一览（含内置图标）

所有 Mihomo 策略组与 Loon 插件均已内置高清透明图标（基于 `Koolson/Qure` 图标集，与主流底包视觉风格统一）：

| 图标 | 数据源文件 | Mihomo 面板分组 | Loon 原生插件 | 默认行为与用途 |
| :---: | :--- | :--- | :--- | :--- |
| <img src="https://cdn.jsdelivr.net/gh/Koolson/Qure@master/IconSet/Color/Server.png" width="28" /> | [`ruleset/work-direct.list`](ruleset/work-direct.list) | 直接走 `DIRECT` + 自动注入 `fake-ip-filter` | [`work-direct.lpx`](loon/plugins/work-direct.lpx) | 大厂办公与企业内网直连，联动系统 DNS、Fake-IP (`real-ip`) 与企业网段 TUN/代理豁免 |
| <img src="https://cdn.jsdelivr.net/gh/Koolson/Qure@master/IconSet/Color/Direct.png" width="28" /> | [`ruleset/direct.list`](ruleset/direct.list) | **`✦ 个人直连`** | [`my-direct.lpx`](loon/plugins/my-direct.lpx) | 个人补充直连（防公共规则误伤，Mihomo 面板支持临时切代理） |
| <img src="https://cdn.jsdelivr.net/gh/Koolson/Qure@master/IconSet/Color/AI.png" width="28" /> | [`ruleset/ai.list`](ruleset/ai.list) | **`✦ 个人AI`** | [`my-ai.lpx`](loon/plugins/my-ai.lpx) | Notion / Claude / ChatGPT / Cursor 等效率工具（默认美区，可面板一键切新加坡/日本） |
| <img src="https://cdn.jsdelivr.net/gh/Koolson/Qure@master/IconSet/Color/United_States.png" width="28" /> | [`ruleset/us.list`](ruleset/us.list) | **`✦ 个人美区`** | [`my-us.lpx`](loon/plugins/my-us.lpx) | 零散锁美区长尾网站桶（如 `arc.net`） |
| <img src="https://cdn.jsdelivr.net/gh/Koolson/Qure@master/IconSet/Color/Japan.png" width="28" /> | [`ruleset/jp.list`](ruleset/jp.list) | **`✦ 个人日区`** | [`my-jp.lpx`](loon/plugins/my-jp.lpx) | 零散锁日区长尾网站桶（如 `muse.ai`） |
| <img src="https://cdn.jsdelivr.net/gh/Koolson/Qure@master/IconSet/Color/Hong_Kong.png" width="28" /> | [`ruleset/hk.list`](ruleset/hk.list) | **`✦ 个人港区`** | [`my-hk.lpx`](loon/plugins/my-hk.lpx) | 零散锁港区长尾网站桶（如 `orca.dev`） |

---

## 二、目录结构

```text
netkit/
├── ruleset/                  # ✍️【唯一手改数据源】无策略纯文本 .list（Mihomo 原生直读）
│   ├── work-direct.list      # 办公/内网域名（自动同步 Loon Host 与 Mihomo fake-ip-filter）
│   ├── direct.list           # 个人补充直连规则
│   ├── ai.list               # AI 与生产力工具规则
│   ├── us.list               # 个人美区长尾桶
│   ├── jp.list               # 个人日区长尾桶
│   └── hk.list               # 个人港区长尾桶
├── loon/
│   ├── plugins/              # 🤖 GitHub Actions 自动编译生成的 .lpx 插件（勿手改）
│   └── custom/               # ✍️ 手写的独立 Loon 插件（Rewrite / MITM / 去广告等）
├── substore/
│   └── mihomo-patch.js       # 三级自适应叠加脚本（Sub-Store 与 Mihomo 客户端通用）
├── mihomo/
│   └── override.yaml         # 🤖 独立版 Mihomo YAML 全局扩展覆写（无 JS 覆写环境时备用）
├── assets/
│   ├── architecture.svg      # 🖼️ 跨平台网络分流架构图（自适应 GitHub 明暗双色主题）
│   └── icons/                # ✍️ 自定义图标资源预留目录
├── docs/
│   └── architecture.md       # 📖 全链路架构设计说明（含 Mermaid 源码与核心原理解析）
├── skills/
│   └── netkit/SKILL.md       # 🤖 Agent Skill（支持通过 Claude Code / Codex 自然语言维护本仓）
└── scripts/
    ├── build.py              # 规则校验器 + Loon 插件编译器 + 内网豁免同步器
    ├── netkit_ctl.py         # 规则增删查迁 CLI 工具（自动去重提取域名并触发构建）
    └── http/                 # ✍️ 跨平台 HTTP 请求/响应脚本预留目录
```

---

## 三、各端接入步骤（一次性配置）

### 1. Sub-Store + OpenClash / Windows Mihomo 接入（推荐）

#### 配置步骤：
1. 打开 **Sub-Store** 后台 → 进入你正在使用的「文件管理 / 组合覆写」编辑页。
2. 在「脚本操作（Script Operator）」列表中，**保持原有的底包脚本（如 `powerfullz/override-rules`）在第 1 位不动**。
3. 在其**下方（第 2 位）新增一条脚本操作**，填入以下链接：
   - **GitHub Raw（推荐，改规则后约 1~3 分钟即刻生效）**：
     ```text
     https://raw.githubusercontent.com/gaohongkui/netkit/main/substore/mihomo-patch.js
     ```
   - **jsDelivr CDN（国内免代理直连拉取，但有数小时缓存）**：
     ```text
     https://cdn.jsdelivr.net/gh/gaohongkui/netkit@main/substore/mihomo-patch.js
     ```
4. 保存后，在 OpenClash 或 Windows Mihomo 客户端里点一次「更新订阅」即可。

#### 日常如何切换规则对应的地区？
**无需再进 Sub-Store！** 打开你的 OpenClash 控制面板（Metacubexd / Zashboard / Yacd）或桌面客户端，首屏会自动出现带图标的 **`✦ 个人AI`**、**`✦ 个人美区`**、**`✦ 个人日区`**、**`✦ 个人港区`**、**`✦ 个人直连`**：
- 默认第一顺位已经自动选好了对应的 `美国节点` / `日本节点` / `香港节点` / `DIRECT`，平时完全不用管。
- 想临时把 AI 规则切到新加坡？直接在面板点 **`✦ 个人AI`** → 选 **`新加坡节点`**，1 秒生效，重启也会自动记忆选择。

#### 高级可选参数（一般无需配置）：
如需自定义拉取源或默认分组，可在 Sub-Store 脚本 URL 末尾追加 `#key=value`：
- `#cdn=jsdelivr`：让 Mihomo 拉取 `ruleset/*.list` 时也走 jsDelivr 加速。
- `#cdn=https://gh-proxy.com/`：使用自定义 GitHub 加速前缀。
- `#ai=AI服务&us=美国节点&jp=日本节点&hk=香港节点`：显式覆盖默认首位的策略组名称。

---

### 2. 纯桌面 Mihomo 客户端接入（不经过 Sub-Store 时）

如果你在某台新电脑上直接使用 **Clash Verge Rev / Mihomo Party / FlClash** 订阅原始机场链接：
- **方式 A（推荐，JS 全局覆写）**：在客户端「覆写 / Override」中新建远程 JavaScript 覆写，直接粘贴上方的 `substore/mihomo-patch.js` 链接并开启全局生效（哪怕是裸机场订阅，脚本也会自动用正则帮你生成地区测速组）。
- **方式 B（YAML 全局覆写）**：导入远程 YAML 覆写链接：
  ```text
  https://raw.githubusercontent.com/gaohongkui/netkit/main/mihomo/override.yaml
  ```

---

### 3. iPhone / macOS（Loon）接入

进入 Loon →「配置」→「插件」→ 右上角 `+`，依次粘贴以下插件链接（已开 iCloud 同步则 Mac 添加后 iPhone 自动同步）：

| 插件名称 | 安装链接 | 安装后必做设置 |
| :--- | :--- | :--- |
| **办公与内网直连** | `https://raw.githubusercontent.com/gaohongkui/netkit/main/loon/plugins/work-direct.lpx` | 开启 **「置顶」**（策略已内置 `DIRECT`） |
| **个人补充直连** | `https://raw.githubusercontent.com/gaohongkui/netkit/main/loon/plugins/my-direct.lpx` | 开启 **「置顶」**（策略已内置 `DIRECT`） |
| **个人 AI 与生产力** | `https://raw.githubusercontent.com/gaohongkui/netkit/main/loon/plugins/my-ai.lpx` | 策略下拉选 **`美国自动场景`** + 开启 **「置顶」** |
| **个人美区分流** | `https://raw.githubusercontent.com/gaohongkui/netkit/main/loon/plugins/my-us.lpx` | 策略下拉选 **`美国自动场景`** + 开启 **「置顶」** |
| **个人日区分流** | `https://raw.githubusercontent.com/gaohongkui/netkit/main/loon/plugins/my-jp.lpx` | 策略下拉选 **`日本自动场景`** + 开启 **「置顶」** |
| **个人港区分流** | `https://raw.githubusercontent.com/gaohongkui/netkit/main/loon/plugins/my-hk.lpx` | 策略下拉选 **`香港自动场景`** + 开启 **「置顶」** |

> **清理旧规则**：安装完上述插件后，建议打开 Loon 配置文件，将以前在 `[Rule]` 和 `[Host]` 里手写的 `muse.ai`、`arc.net`、`sankuai.com`、`mt` 等零散条目删掉，避免手写规则优先级高于或干扰插件管理。

---

## 四、日常维护步骤（以后加规则怎么改？）

### 方式 A：直接跟 AI Agent 对话维护（最推荐，零心智负担）

本仓库内置了符合 [Agent Skills](https://agentskills.io) 标准的 [`skills/netkit/SKILL.md`](skills/netkit/SKILL.md)。新设备可通过以下命令一键安装该技能：

```bash
npx skills add gaohongkui/netkit
```

安装后在任意目录打开 Claude Code / Codex，直接说自然语言即可全自动完成「关联域名补全 → 查重写入 → 编译 `.lpx` 与 Fake-IP 豁免 → Git Push」：
- *“帮我把 Gemini 加到 netkit 的 AI 规则里”*
- *“让 linear.app 走美区”*
- *“把 muse.ai 从日区移到美区”*

也可以在本地使用内置 CLI 快速操作：
```bash
python3 scripts/netkit_ctl.py list
python3 scripts/netkit_ctl.py search notion
python3 scripts/netkit_ctl.py add ai https://www.perplexity.ai -c "Perplexity"
python3 scripts/netkit_ctl.py move arc.net --to ai
python3 scripts/netkit_ctl.py remove muse.ai
```

---

### 方式 B：GitHub 网页或本地直接改 `.list` 文件

平时也可以直接打开 GitHub 网页点铅笔图标在线编辑 `ruleset/*.list`：

```ini
# 示例：打开 ruleset/ai.list 新增一行
DOMAIN-SUFFIX,poe.com

# 示例：新增 IP 段规则（末尾可带 no-resolve，不要带策略名）
IP-CIDR,160.79.104.0/23,no-resolve
```

点击 Commit 保存到 `main` 分支后：
1. **GitHub Actions 自动构建**（约 10 秒完成）：自动校验语法 → 更新 `loon/plugins/*.lpx` → 若 `work-direct.list` 有变动，自动把新域名同步进 `substore/mihomo-patch.js` 与 `mihomo/override.yaml` 的 Fake-IP 豁免列表。
2. **立即生效方式**：
   - **OpenClash / Mihomo**：等待每小时自动更新，或在面板「规则（Rules）→ 点击刷新图标」立即拉取最新 `.list`（如果是新加了 `work-direct.list` 内网域名且依赖 Fake-IP 豁免，额外点一次「更新订阅」让 `mihomo-patch.js` 同步最新豁免表）。
   - **Loon**：等待定时更新，或在「插件」页面下拉刷新即可。

本地开发或提交前想手动测试语法，可运行：
```bash
python3 scripts/build.py
```

---

## 五、重要注意事项与避坑指南

1. **`.list` 里千万不要写策略组名称**  
   - 正确：`DOMAIN-SUFFIX,notion.com` 或 `IP-CIDR,1.2.3.0/24,no-resolve`  
   - 错误：`DOMAIN-SUFFIX,notion.com,US`（一旦写了策略名，Mihomo 的 `format: text` 会报错，`scripts/build.py` 也会自动拦截提醒）。
2. **只使用双端 100% 原生兼容的 5 种规则类型**  
   - 支持：`DOMAIN`、`DOMAIN-SUFFIX`、`DOMAIN-KEYWORD`、`IP-CIDR`、`IP-CIDR6`（注释统一用 `#`）。  
   - 避开两端命名分裂的冷门规则（例如目标端口 Loon 叫 `DEST-PORT` 而 Mihomo 叫 `DST-PORT`）；若确有 Loon 专属的复杂协议/Rewrite/MITM 规则，请单独放在 `loon/custom/` 目录下。
3. **Loon 插件务必开启「置顶（Pin）」开关**  
   - 分流规则是**从上往下匹配，命中第一条即终止**。如果不开启插件的「置顶」，底包自带的宽泛规则（例如远程 `AI.lsr` 或 `CN REGION`）可能会先一步拦截你的域名，导致个人覆盖失效。
4. **家里有软路由（OpenClash）时的 Loon 策略选择**  
   - 在使用 `iKeLee` 等带 SSID 分流的底包时，Loon 插件策略请选 **`美国自动场景`**（而非 `美国自动策略` 或具体节点）。这样在外面用蜂窝网络时走 Loon 节点，回到家连上软路由 Wi-Fi 时会自动切换为 `DIRECT` 交给软路由分流，**避免双重代理减速**。
5. **办公内网域名请放 `work-direct.list`，普通直连放 `direct.list`**  
   - 普通国内网站防误伤放 `direct.list` 即可。  
   - 公司内网 / OA / 飞书 / 企微等依赖内网 DNS 或企业 VPN 的域名必须放 `work-direct.list`——因为 Fake-IP 模式下如果不加入 `fake-ip-filter`，浏览器拿到 `198.18.x.x` 虚拟 IP 后会导致企业 VPN 路由或内网直连失败。
6. **以后更换第三方底包（抛弃 `iKeLee` 或 `powerfullz`）怎么办？**  
   - **Mihomo / Sub-Store 端**：**零操作**。`mihomo-patch.js` 内置三级嗅探，换 `ACL4SSR` 或裸机场订阅都会自动识别并绑定对应地区组。  
   - **Loon 端**：**零代码改动**。换完新底包后，点进 `my-ai` / `my-us` / `my-jp` / `my-hk` 四个插件详情页，在右上角下拉框重新选一下新底包里的美/日/港策略组即可。
7. **Raw 链接与 jsDelivr 缓存说明**  
   - `raw.githubusercontent.com` 在推送后 1~3 分钟内更新，有代理环境下优先使用。  
   - 若使用 `cdn.jsdelivr.net` 且希望改完规则立刻生效，可访问一次 `https://purge.jsdelivr.net/gh/gaohongkui/netkit@main/ruleset/你的文件名.list` 手动清除 CDN 缓存。
