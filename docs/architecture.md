# Netkit 网络分流与跨端协同架构

本文档说明基于 **Netkit** 构建的跨平台网络分流拓扑，覆盖 **家庭局域网（主旁路由三层解耦）** 与 **移动办公终端（Loon 与企业 VPN 零冲突共存）** 两大核心场景，所有规则均由同一份数据源自动编译并下发至多端运行。

---

## 一、全链路网络架构图

![Netkit 跨平台网络分流架构](../assets/architecture.svg)

> 上图为自适应矢量图，自动跟随 GitHub 浅色 / 深色主题切换配色。

---

## 二、可编辑 Mermaid 拓扑源码

以下为与矢量图等价的原生 Mermaid 拓扑描述，便于按需二次修改或复用于个人网络规划文档：

```mermaid
flowchart TB
  %% ========= 1. 单一配置真相源 =========
  subgraph S1["① 单一配置真相源：Netkit (GitHub) + Sub-Store"]
    direction LR
    LIST["ruleset/*.list<br/>work-direct | direct | ai | us | jp | hk"]
    BUILD["scripts/build.py<br/>编译 .lpx + 注入 real-ip / bypass-tun / fake-ip-filter"]
    SUB["Sub-Store 三级叠加<br/>rename.js → override-rules → mihomo-patch.js"]
    LIST --> BUILD --> SUB
  end

  %% ========= 2. 家庭局域网 =========
  subgraph S2["② 家庭局域网：主旁路由三层解耦架构"]
    direction TB
    IKUAI["主路由 iKuai (192.168.x.1)<br/>PPPoE 双栈 · 默认 DHCP · 独立 AdGuardHome"]
    OPENWRT["单臂旁路由 OpenWrt / iStoreOS (192.168.x.2)<br/>OpenClash (Mihomo) · 原生分流 DNS (Fake-IP / Redir-Host)"]
    IOT["普通家庭设备 / 电视 / IoT<br/>网关 .1 · DNS 走 AdGuardHome · 旁路由重启不断网"]
    DEV["桌面主机 / Apple TV / 需分流终端<br/>网关与 DNS 指向 .2 · 透明分流免客户端"]
    SSID["家庭 Wi-Fi 自适应衔接 (SSID 感知)<br/>移动终端回连家庭网络自动协同直连策略"]

    IOT --> IKUAI
    DEV --> OPENWRT
    OPENWRT -.-> IKUAI
    SSID -.-> IKUAI
  end

  %% ========= 3. 移动办公终端 =========
  subgraph S3["③ 移动办公终端：Loon + 企业 VPN 零冲突共存"]
    direction TB
    LOON_MAC["macOS 端 Loon<br/>HTTP Proxy &amp; TUN + 不作为默认路由 (保留 en0)<br/>work-direct.lpx 注入 real-ip / skip-proxy / bypass-tun / server:system"]
    VPN["企业 VPN (Cisco AnyConnect)<br/>utun0 · Split Include (LocalLanAccess=false)<br/>校验 en0 默认路由防 code 27 · 接管企业网段"]
    LOON_IOS["iOS 端 Loon (iPhone / iPad)<br/>TUN Only 全量接管 · iCloud 同步同一套规则插件"]
    MAC_FLOW["macOS 三路精确分流闭环<br/>企业内网 → utun0 | 国内服务 → en0 | 海外站点 → Loon"]

    LOON_MAC --- VPN
    LOON_MAC --> MAC_FLOW
    VPN --> MAC_FLOW
  end

  %% ========= 4. 上游目标网络平面 =========
  subgraph S4["④ 上游出口与目标网络平面"]
    direction LR
    UP_CN["国内互联网 &amp; 运营商 CDN (DIRECT)<br/>主路由直出 / 国内纯净 DoH 解析"]
    UP_PROXY["海外策略组池 (✦ 个人AI / 美 / 日 / 港)<br/>海外加密 DoH 防污染 · 跨端统一策略组"]
    UP_CORP["企业内网与研发集群 (Corporate Intranet)<br/>real-ip 真实解析 + bypass-tun 直入 utun0"]
  end

  %% 控制面下发
  BUILD -. ".lpx 插件直装" .-> LOON_MAC
  BUILD -. ".lpx 插件直装" .-> LOON_IOS
  SUB -. "Mihomo 订阅下发" .-> OPENWRT

  %% 数据面流量汇聚
  IKUAI ==> UP_CN
  OPENWRT ==> UP_PROXY
  MAC_FLOW ==> UP_CN
  MAC_FLOW ==> UP_PROXY
  LOON_IOS ==> UP_PROXY
  MAC_FLOW ==> UP_CORP
```

---

## 三、核心设计原理解析

### 1. 单一配置真相源（Single Source of Truth）

跨端维护代理规则最大的痛点在于「同一条规则要在 Loon、OpenClash、桌面端 Mihomo 各自抄一遍，且不同客户端的语法、策略名和 Fake-IP 豁免相互割裂」。Netkit 通过三层解耦消除重复维护：

1. **无策略纯文本数据源（`ruleset/*.list`）**：
   只允许使用双端 100% 原生兼容的 5 种规则类型（`DOMAIN`、`DOMAIN-SUFFIX`、`DOMAIN-KEYWORD`、`IP-CIDR`、`IP-CIDR6`），行尾严禁绑定策略名，保证 Mihomo `format: text` 原生直读。
2. **自动编译与豁免联动（`scripts/build.py`）**：
   每次变更 `ruleset/*.list`，自动编译出 `loon/plugins/*.lpx`，同时从 `ruleset/work-direct.list` 提取企业域名与网段，同步注入到：
   - Loon 插件的 `[General]`（`real-ip`、`skip-proxy`、`bypass-tun`）与 `[Host]`（`server:system`）；
   - Mihomo / Sub-Store 的 `dns.fake-ip-filter`、`dns.nameserver-policy` 与 `sniffer.skip-domain`。
3. **Sub-Store 三级叠加编排（`rename.js` → `override-rules` → `mihomo-patch.js`）**：
   机场订阅经过节点清洗与社区底包规则编排后，再由 `mihomo-patch.js` 置顶挂载个人策略组（`✦ 个人AI / 美 / 日 / 港 / 直连`）并自动嗅探对应地区节点组；更换机场或底层规则包时无需修改任何业务规则代码。

---

### 2. 家庭局域网：主旁路由三层解耦

家庭网络兼顾「家人设备绝对稳定」与「研发/影音终端透明分流」两个目标，核心原则是**控制面与数据面按需隔离，绝不让旁路由成为全屋单点故障**：

| 层级 | 承载节点 | 核心职责 | 故障隔离效果 |
| :--- | :--- | :--- | :--- |
| **第一层：基础承载** | 主路由 iKuai（`192.168.x.1`） | PPPoE 双栈拨号、NAT 与防火墙、全屋默认 DHCP 网关、独立 AdGuardHome 国内解析与去广告 | 旁路由升级内核、重启或停机时，普通家庭设备与 IoT **完全无感、不断网** |
| **第二层：透明分流** | 单臂旁路由 OpenWrt / iStoreOS（`192.168.x.2`） | 运行 OpenClash（Mihomo 内核），承接主动指向 `.2` 的桌面主机、Apple TV 等终端的透明代理 | 旁路由仅做纯粹的转发与分流网关，停用多余 DNS 组件，链路极简、易于排障 |
| **第三层：移动衔接** | 家庭 Wi-Fi（SSID 感知） | 移动设备连入家庭 Wi-Fi 时自动触发策略组切换（例如自动场景回落直连） | 手机/笔记本在家避免「本地代理 → 旁路由代理」双重封装减速 |

---

### 3. 现代解耦原生分流 DNS 收敛

传统软路由方案常把 `dnsmasq → AdGuardHome → MosDNS → OpenClash` 多级串联，容易产生 DNS 环路、国内 CDN 调度失真或 Fake-IP 缓存错乱。Netkit 在 `substore/mihomo-patch.js` 中直接采用 **Mihomo 原生分流 DNS** 收敛为单一职责链路，并同时兼容 **Fake-IP** 与 **Redir-Host** 双模式：

| 配置项 | 指向目标 | 设计意图 |
| :--- | :--- | :--- |
| `default-nameserver` | 国内纯 IP（如 `223.5.5.5`、`119.29.29.29`） | 仅用于引导解析加密 DoH 域名自身，不参与业务查询 |
| `proxy-server-nameserver` | 国内加密 DoH（阿里 / 腾讯） | 专供解析机场节点入口域名，彻底避免「解析节点需要走代理」的死锁 |
| `direct-nameserver` | 国内加密 DoH（阿里 / 腾讯） | 专供命中 `DIRECT` 的直连流量解析，确保拿到同省最优 CDN IP |
| `nameserver-policy` | `geosite:cn,private` 及企业办公域名 → 国内 DoH | 在 **Redir-Host** 真实 IP 模式下同样保证国内与内网域名本地直解，不被送往海外 DNS |
| `nameserver` | 海外加密 DoH（Cloudflare / Google，经主代理组出站） | 承接其余未知/海外域名，彻底移除旧时代 `fallback` 盲发陪跑，实现零 DNS 污染与零撞墙超时 |

> 如需在个别环境中保留底包原有 DNS 配置，可在 Sub-Store 脚本链接末尾追加 `#dns=keep` 跳过自动 DNS 覆写。

---

### 4. 移动办公终端：Loon + 企业 VPN（Cisco AnyConnect）零冲突共存

在办公电脑上同时运行代理工具与 Cisco AnyConnect 时，常见两类典型故障：

1. **路由表抢占导致 VPN 掉线（`code 27`）**：
   企业 VPN 策略通常启用 `Split Include` 且设置 `LocalLanAccess=false`，客户端会周期性校验系统默认路由是否仍指向物理网卡（如 `en0`）。一旦代理软件开启全量 `TUN Only` 并接管系统默认路由，AnyConnect 会立即触发安全策略告警并强制断连。
2. **Fake-IP 虚拟网段阻断内网访问**：
   代理接管 DNS 后，若对企业内网域名返回 `198.18.x.x` 虚拟 IP，数据包无法匹配 `utun0` 上的真实企业网段路由，导致内网研发平台、代码库与内部接口全部超时。

Netkit 通过「**设备模式隔离 + 编译期自动注入豁免**」形成三路零冲突闭环：

- **macOS 办公主力本**：
  - Loon 网络模式设为 **`HTTP Proxy & TUN`**，并保持**「不作为默认路由」**，将物理网卡 `en0` 完整留给系统与 AnyConnect 校验，彻底规避 `code 27` 掉线。
  - 安装由 `ruleset/work-direct.list` 自动编译的 `work-direct.lpx`，自动向 `[General]` 注入 `real-ip`（屏蔽 Fake-IP）、`skip-proxy`、`bypass-tun`（放行企业私有与借用网段），并向 `[Host]` 注入 `server:system`（交还企业内网 DNS 解析）。
  - 最终形成稳定三路分流：**企业内网 → 绕过代理 TUN 直入 `utun0`；国内服务 → `en0` 直连；海外 AI 与开发站点 → Loon 规则按组精确分流**。
- **iOS 随身移动设备（iPhone / iPad）**：
  - 由于 iCloud 仅同步配置文件与插件、不同步设备级 TUN 接管开关，iOS 端保持全量 **`TUN Only`** 模式，继续无缝共享同一套 Netkit 插件与分流策略。
