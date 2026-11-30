#!/usr/bin/env python3
"""
Netkit 构建与校验器
功能：
1. 校验 ruleset/*.list 语法（确保无策略耦合、跨端 100% 兼容）
2. 自动构建 loon/plugins/*.lpx 原生插件（支持 Loon 策略下拉选择与一键置顶）
3. 自动将 ruleset/work-direct.list 的内网域名同步至 substore/mihomo-patch.js 的 Fake-IP 豁免列表
4. 自动生成独立版 mihomo/override.yaml（供不经 Sub-Store 的纯 Mihomo 客户端备用）
"""

from __future__ import annotations

import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
RULESET_DIR = ROOT / "ruleset"
LOON_PLUGIN_DIR = ROOT / "loon" / "plugins"
SUBSTORE_JS = ROOT / "substore" / "mihomo-patch.js"
MIHOMO_OVERRIDE = ROOT / "mihomo" / "override.yaml"

REPO = "gaohongkui/netkit"
BRANCH = "main"

ALLOWED_TYPES = {
    "DOMAIN",
    "DOMAIN-SUFFIX",
    "DOMAIN-KEYWORD",
    "IP-CIDR",
    "IP-CIDR6",
}
IP_TYPES = {"IP-CIDR", "IP-CIDR6"}

PLUGIN_SPECS = [
    {
        "source": "work-direct.list",
        "output": "work-direct.lpx",
        "name": "Netkit - 办公与内网直连",
        "desc": "国内大厂办公与内网直连，联动系统 DNS、Fake-IP (real-ip) 及企业网段 TUN/代理豁免（自动同步自 GitHub）",
        "icon": "https://cdn.jsdelivr.net/gh/Koolson/Qure@master/IconSet/Color/Server.png",
        "policy": "DIRECT",
        "emit_system_host": True,
    },
    {
        "source": "direct.list",
        "output": "my-direct.lpx",
        "name": "Netkit - 个人补充直连",
        "desc": "防公共规则误伤与个人自定义直连规则（自动同步自 GitHub，建议在 Loon 插件页开启置顶）",
        "icon": "https://cdn.jsdelivr.net/gh/Koolson/Qure@master/IconSet/Color/Direct.png",
        "policy": "DIRECT",
        "emit_system_host": False,
    },
    {
        "source": "ai.list",
        "output": "my-ai.lpx",
        "name": "Netkit - 个人 AI 与生产力",
        "desc": "Notion / Claude / ChatGPT / Cursor 等效率工具分流。安装后请在插件详情页为 PROXY 选择目标策略组（如「美国自动场景」）并开启置顶",
        "icon": "https://cdn.jsdelivr.net/gh/Koolson/Qure@master/IconSet/Color/AI.png",
        "policy": "PROXY",
        "emit_system_host": False,
    },
    {
        "source": "us.list",
        "output": "my-us.lpx",
        "name": "Netkit - 个人美区分流",
        "desc": "个人锁美区网站分流。安装后请在插件详情页为 PROXY 选择美国策略组（如「美国自动场景」）并开启置顶",
        "icon": "https://cdn.jsdelivr.net/gh/Koolson/Qure@master/IconSet/Color/United_States.png",
        "policy": "PROXY",
        "emit_system_host": False,
    },
    {
        "source": "jp.list",
        "output": "my-jp.lpx",
        "name": "Netkit - 个人日区分流",
        "desc": "个人锁日区网站分流。安装后请在插件详情页为 PROXY 选择日本策略组（如「日本自动场景」）并开启置顶",
        "icon": "https://cdn.jsdelivr.net/gh/Koolson/Qure@master/IconSet/Color/Japan.png",
        "policy": "PROXY",
        "emit_system_host": False,
    },
    {
        "source": "hk.list",
        "output": "my-hk.lpx",
        "name": "Netkit - 个人港区分流",
        "desc": "个人锁港区网站分流。安装后请在插件详情页为 PROXY 选择香港策略组（如「香港自动场景」）并开启置顶",
        "icon": "https://cdn.jsdelivr.net/gh/Koolson/Qure@master/IconSet/Color/Hong_Kong.png",
        "policy": "PROXY",
        "emit_system_host": False,
    },
]


class RuleEntry:
    def __init__(self, rule_type: str, value: str, no_resolve: bool = False):
        self.rule_type = rule_type
        self.value = value
        self.no_resolve = no_resolve

    def to_loon_rule(self, policy: str) -> str:
        base = f"{self.rule_type}, {self.value}, {policy}"
        if self.no_resolve:
            return f"{base}, no-resolve"
        return base


def parse_list_file(path: Path) -> list[RuleEntry]:
    if not path.exists():
        raise FileNotFoundError(f"缺少规则文件: {path}")

    entries: list[RuleEntry] = []
    for lineno, raw in enumerate(path.read_text(encoding="utf-8").splitlines(), start=1):
        line = raw.strip()
        if not line or line.startswith("#") or line.startswith("//") or line.startswith(";"):
            continue

        parts = [p.strip() for p in line.split(",")]
        if len(parts) < 2:
            raise ValueError(f"{path.name}:{lineno} 格式错误（至少需要 TYPE,VALUE）: {raw}")

        rule_type = parts[0].upper()
        value = parts[1]

        if rule_type not in ALLOWED_TYPES:
            raise ValueError(
                f"{path.name}:{lineno} 不支持的跨端规则类型 '{rule_type}'（仅允许 {sorted(ALLOWED_TYPES)}）: {raw}"
            )

        no_resolve = False
        if len(parts) == 3:
            if rule_type in IP_TYPES and parts[2].lower() == "no-resolve":
                no_resolve = True
            else:
                raise ValueError(
                    f"{path.name}:{lineno} 请勿在 .list 中硬编码策略名 '{parts[2]}'，保持无策略纯文本以实现双端通用: {raw}"
                )
        elif len(parts) > 3:
            raise ValueError(f"{path.name}:{lineno} 字段过多: {raw}")

        entries.append(RuleEntry(rule_type=rule_type, value=value, no_resolve=no_resolve))

    return entries


def render_loon_plugin(spec: dict, entries: list[RuleEntry]) -> str:
    lines = [
        f"#!name={spec['name']}",
        f"#!desc={spec['desc']}",
        f"#!author=gaohongkui",
        f"#!homepage=https://github.com/{REPO}",
        f"#!icon={spec['icon']}",
        "",
    ]

    if spec["emit_system_host"]:
        real_ip_items: list[str] = []
        seen_real_ips: set[str] = set()
        bypass_cidrs: list[str] = []
        seen_cidrs: set[str] = set()
        host_lines: list[str] = []
        seen_hosts: set[str] = set()

        for entry in entries:
            if entry.rule_type == "DOMAIN":
                for h in (entry.value,):
                    if h not in seen_real_ips:
                        seen_real_ips.add(h)
                        real_ip_items.append(h)
                    if h not in seen_hosts:
                        seen_hosts.add(h)
                        host_lines.append(f"{h} = server:system")
            elif entry.rule_type == "DOMAIN-SUFFIX":
                for h in (entry.value, f"*.{entry.value}"):
                    if h not in seen_real_ips:
                        seen_real_ips.add(h)
                        real_ip_items.append(h)
                    if h not in seen_hosts:
                        seen_hosts.add(h)
                        host_lines.append(f"{h} = server:system")
            elif entry.rule_type == "IP-CIDR":
                if entry.value not in seen_cidrs:
                    seen_cidrs.add(entry.value)
                    bypass_cidrs.append(entry.value)

        if bypass_cidrs or real_ip_items:
            lines.append("[General]")
            if bypass_cidrs:
                cidr_str = ", ".join(bypass_cidrs)
                lines.append(f"skip-proxy = {cidr_str}")
                lines.append(f"bypass-tun = {cidr_str}")
            if real_ip_items:
                lines.append(f"real-ip = {', '.join(real_ip_items)}")
            lines.append("")

        if host_lines:
            lines.append("[Host]")
            lines.extend(host_lines)
            lines.append("")

    lines.append("[Rule]")
    for entry in entries:
        lines.append(entry.to_loon_rule(spec["policy"]))
    lines.append("")
    return "\n".join(lines)


def sync_work_domains_to_substore_js(work_entries: list[RuleEntry]) -> int:
    domains: list[str] = []
    seen: set[str] = set()
    for entry in work_entries:
        if entry.rule_type in {"DOMAIN", "DOMAIN-SUFFIX"} and entry.value not in seen:
            seen.add(entry.value)
            domains.append(entry.value)

    if not SUBSTORE_JS.exists():
        return len(domains)

    rendered_block = ["// AUTO-GENERATED WORK-DIRECT-DOMAINS START", "const WORK_DIRECT_DOMAINS = ["]
    for d in domains:
        rendered_block.append(f'  "{d}",')
    rendered_block.append("];")
    rendered_block.append("// AUTO-GENERATED WORK-DIRECT-DOMAINS END")
    replacement = "\n".join(rendered_block)

    js_text = SUBSTORE_JS.read_text(encoding="utf-8")
    pattern = re.compile(
        r"// AUTO-GENERATED WORK-DIRECT-DOMAINS START.*?// AUTO-GENERATED WORK-DIRECT-DOMAINS END",
        re.DOTALL,
    )
    if not pattern.search(js_text):
        raise RuntimeError(f"{SUBSTORE_JS} 中未找到 AUTO-GENERATED WORK-DIRECT-DOMAINS 标记块")

    updated = pattern.sub(replacement, js_text, count=1)
    SUBSTORE_JS.write_text(updated, encoding="utf-8")
    return len(domains)


def render_standalone_mihomo_override(work_entries: list[RuleEntry]) -> str:
    base_url = f"https://raw.githubusercontent.com/{REPO}/{BRANCH}/ruleset"
    fake_ip_lines = []
    seen = set()
    for entry in work_entries:
        if entry.rule_type in {"DOMAIN", "DOMAIN-SUFFIX"} and entry.value not in seen:
            seen.add(entry.value)
            fake_ip_lines.append(f'    - "+.{entry.value}"')

    fake_ip_yaml = "\n".join(fake_ip_lines) if fake_ip_lines else '    - "+.local"'

    policy_lines = ['    "geosite:cn,private":', '      - https://dns.alidns.com/dns-query', '      - https://doh.pub/dns-query']
    seen_policy = set()
    for entry in work_entries:
        if entry.rule_type in {"DOMAIN", "DOMAIN-SUFFIX"} and entry.value not in seen_policy:
            seen_policy.add(entry.value)
            policy_lines.append(f'    "+.{entry.value}":')
            policy_lines.append('      - https://dns.alidns.com/dns-query')
            policy_lines.append('      - https://doh.pub/dns-query')
    policy_yaml = "\n".join(policy_lines)

    return f"""# Netkit — 独立版 Mihomo 全局扩展覆写配置（自动生成，勿手改）
# 适用场景：不经过 Sub-Store，直接在 Clash Verge Rev / Mihomo Party / FlClash 中挂载任意原始机场订阅时使用。
# （注：若使用 Sub-Store 或支持 JS 覆写的客户端，优先推荐使用 substore/mihomo-patch.js，可自动融合现有底包分组）

prepend-proxy-groups:
  - name: "✦ 个人AI"
    type: select
    icon: "https://cdn.jsdelivr.net/gh/Koolson/Qure@master/IconSet/Color/AI.png"
    proxies:
      - "🇺🇸 美国自动"
      - "🇸🇬 新加坡自动"
      - "🇯🇵 日本自动"
      - "🇭🇰 香港自动"
      - DIRECT

  - name: "✦ 个人美区"
    type: select
    icon: "https://cdn.jsdelivr.net/gh/Koolson/Qure@master/IconSet/Color/United_States.png"
    proxies:
      - "🇺🇸 美国自动"
      - "🇸🇬 新加坡自动"
      - "🇯🇵 日本自动"
      - "🇭🇰 香港自动"
      - DIRECT

  - name: "✦ 个人日区"
    type: select
    icon: "https://cdn.jsdelivr.net/gh/Koolson/Qure@master/IconSet/Color/Japan.png"
    proxies:
      - "🇯🇵 日本自动"
      - "🇺🇸 美国自动"
      - "🇸🇬 新加坡自动"
      - "🇭🇰 香港自动"
      - DIRECT

  - name: "✦ 个人港区"
    type: select
    icon: "https://cdn.jsdelivr.net/gh/Koolson/Qure@master/IconSet/Color/Hong_Kong.png"
    proxies:
      - "🇭🇰 香港自动"
      - "🇺🇸 美国自动"
      - "🇸🇬 新加坡自动"
      - "🇯🇵 日本自动"
      - DIRECT

  - name: "✦ 个人直连"
    type: select
    icon: "https://cdn.jsdelivr.net/gh/Koolson/Qure@master/IconSet/Color/Direct.png"
    proxies:
      - DIRECT
      - "🇭🇰 香港自动"
      - "🇺🇸 美国自动"

  - name: "🇺🇸 美国自动"
    type: url-test
    icon: "https://cdn.jsdelivr.net/gh/Koolson/Qure@master/IconSet/Color/United_States.png"
    include-all: true
    filter: "(?i)🇺🇸|美国|波特兰|达拉斯|俄勒冈|凤凰城|费利蒙|硅谷|拉斯维加斯|洛杉矶|圣何塞|圣克拉拉|西雅图|芝加哥|纽约|\\\\b(?:US|USA|United States)(?:[-_ ]?\\\\d+)?\\\\b"
    url: "https://www.gstatic.com/generate_204"
    interval: 300
    tolerance: 50

  - name: "🇯🇵 日本自动"
    type: url-test
    icon: "https://cdn.jsdelivr.net/gh/Koolson/Qure@master/IconSet/Color/Japan.png"
    include-all: true
    filter: "(?i)🇯🇵|日本|川日|东京|大阪|泉日|埼玉|名古屋|\\\\b(?:JP|JPN|Japan)(?:[-_ ]?\\\\d+)?\\\\b"
    url: "https://www.gstatic.com/generate_204"
    interval: 300
    tolerance: 50

  - name: "🇸🇬 新加坡自动"
    type: url-test
    icon: "https://cdn.jsdelivr.net/gh/Koolson/Qure@master/IconSet/Color/Singapore.png"
    include-all: true
    filter: "(?i)🇸🇬|新加坡|狮城|\\\\b(?:SG|SGP|Singapore)(?:[-_ ]?\\\\d+)?\\\\b"
    url: "https://www.gstatic.com/generate_204"
    interval: 300
    tolerance: 50

  - name: "🇭🇰 香港自动"
    type: url-test
    icon: "https://cdn.jsdelivr.net/gh/Koolson/Qure@master/IconSet/Color/Hong_Kong.png"
    include-all: true
    filter: "(?i)🇭🇰|香港|\\\\b(?:HK|HKG|Hong Kong)(?:[-_ ]?\\\\d+)?\\\\b"
    url: "https://www.gstatic.com/generate_204"
    interval: 300
    tolerance: 50

prepend-rules:
  - RULE-SET,netkit-work-direct,DIRECT
  - RULE-SET,netkit-direct,✦ 个人直连
  - RULE-SET,netkit-ai,✦ 个人AI
  - RULE-SET,netkit-us,✦ 个人美区
  - RULE-SET,netkit-jp,✦ 个人日区
  - RULE-SET,netkit-hk,✦ 个人港区

rule-providers:
  netkit-work-direct:
    type: http
    behavior: classical
    format: text
    interval: 3600
    url: "{base_url}/work-direct.list"
    path: ./ruleset/netkit-work-direct.list

  netkit-direct:
    type: http
    behavior: classical
    format: text
    interval: 3600
    url: "{base_url}/direct.list"
    path: ./ruleset/netkit-direct.list

  netkit-ai:
    type: http
    behavior: classical
    format: text
    interval: 3600
    url: "{base_url}/ai.list"
    path: ./ruleset/netkit-ai.list

  netkit-us:
    type: http
    behavior: classical
    format: text
    interval: 3600
    url: "{base_url}/us.list"
    path: ./ruleset/netkit-us.list

  netkit-jp:
    type: http
    behavior: classical
    format: text
    interval: 3600
    url: "{base_url}/jp.list"
    path: ./ruleset/netkit-jp.list

  netkit-hk:
    type: http
    behavior: classical
    format: text
    interval: 3600
    url: "{base_url}/hk.list"
    path: ./ruleset/netkit-hk.list

dns:
  enable: true
  ipv6: false
  prefer-h3: false
  enhanced-mode: fake-ip
  respect-rules: true
  default-nameserver:
    - 223.5.5.5
    - 119.29.29.29
  proxy-server-nameserver:
    - https://dns.alidns.com/dns-query
    - https://doh.pub/dns-query
  direct-nameserver:
    - https://dns.alidns.com/dns-query
    - https://doh.pub/dns-query
  nameserver:
    - "https://dns.cloudflare.com/dns-query#🇭🇰 香港自动"
    - "https://dns.google/dns-query#🇭🇰 香港自动"
  nameserver-policy:
{policy_yaml}
  fake-ip-filter+:
{fake_ip_yaml}
"""


def main() -> int:
    LOON_PLUGIN_DIR.mkdir(parents=True, exist_ok=True)
    MIHOMO_OVERRIDE.parent.mkdir(parents=True, exist_ok=True)

    work_entries: list[RuleEntry] = []

    for spec in PLUGIN_SPECS:
        src = RULESET_DIR / spec["source"]
        entries = parse_list_file(src)
        if spec["source"] == "work-direct.list":
            work_entries = entries

        plugin_text = render_loon_plugin(spec, entries)
        out_path = LOON_PLUGIN_DIR / spec["output"]
        out_path.write_text(plugin_text, encoding="utf-8")
        print(f"[OK] {src.name} ({len(entries)} 条规则) -> loon/plugins/{out_path.name}")

    synced_domains = sync_work_domains_to_substore_js(work_entries)
    print(f"[OK] 已同步 {synced_domains} 条办公内网域名至 substore/mihomo-patch.js")

    MIHOMO_OVERRIDE.write_text(render_standalone_mihomo_override(work_entries), encoding="utf-8")
    print("[OK] 已生成独立覆写文件 mihomo/override.yaml")
    return 0


if __name__ == "__main__":
    sys.exit(main())
