/*!
 * Netkit — Mihomo / Sub-Store 自适应个人分流叠加脚本
 * 仓库: https://github.com/gaohongkui/netkit
 *
 * 适用环境（一套脚本双端通用）：
 * 1. Sub-Store「文件管理 / 组合覆写」→「脚本操作」：排在 powerfullz / ACL4SSR 等任意底包脚本之后
 * 2. Clash Verge Rev / Mihomo Party / FlClash / OpenClash：直接作为全局 JavaScript 覆写（Override）运行
 *
 * 可选链接参数（Sub-Store 脚本 URL 后追加 #key=value，日常切节点直接在客户端面板点选即可，无需传参）：
 * - repo:   GitHub 仓库路径，默认 "gaohongkui/netkit"
 * - branch: 分支名，默认 "main"
 * - cdn:    规则拉取源，"raw"（默认，更新最快）| "jsdelivr"（国内免代理加速，有缓存延迟）| 自定义前缀如 "https://gh-proxy.com/"
 * - ai:     「✦ 个人AI」默认指向的策略组（不传则自动嗅探美国组）
 * - us:     「✦ 个人美区」默认指向的策略组（不传则自动嗅探美国组）
 * - jp:     「✦ 个人日区」默认指向的策略组（不传则自动嗅探日本组）
 * - hk:     「✦ 个人港区」默认指向的策略组（不传则自动嗅探香港组）
 * - dns:    DNS 覆写策略，默认开启现代原生分流 DNS（传 "keep" 或 "off" 则保留底包原有上游 DNS）
 */

"use strict";

// AUTO-GENERATED WORK-DIRECT-DOMAINS START
const WORK_DIRECT_DOMAINS = [
  "mt",
  "sankuai.com",
  "sankuai.info",
  "meituan.com",
  "meituan.net",
  "neixin.cn",
  "dianping.com",
  "dpfile.com",
  "byted.org",
  "bytedance.net",
  "bytedance.com",
  "feishu.cn",
  "feishucdn.com",
  "larkoffice.com",
  "oa.com",
  "woa.com",
  "tencent.com",
  "wecom.work",
  "work.weixin.qq.com",
  "alibaba-inc.com",
  "antfin-inc.com",
  "aliyun-inc.com",
  "alibabacorp.com",
  "dingtalk.com",
];
// AUTO-GENERATED WORK-DIRECT-DOMAINS END

const REGION_PATTERNS = {
  US: /美国|🇺🇸|\b(?:US|USA)\b|United\s*States|洛杉矶|硅谷|圣何塞|西雅图|波特兰|达拉斯|芝加哥|纽约/i,
  JP: /日本|🇯🇵|\b(?:JP|JPN)\b|Japan|东京|大阪|埼玉|川日|泉日/i,
  SG: /新加坡|🇸🇬|狮城|\b(?:SG|SGP)\b|Singapore/i,
  TW: /台湾|🇹🇼|台北|新北|彰化|\b(?:TW|TWN)\b|Taiwan/i,
  HK: /香港|🇭🇰|\b(?:HK|HKG)\b|Hong\s*Kong/i,
  KR: /韩国|🇰🇷|首尔|\b(?:KR|KOR)\b|Korea/i,
};

const ANY_REGION_GROUP_RE =
  /香港|台湾|澳门|新加坡|狮城|日本|韩国|美国|加拿大|英国|德国|法国|荷兰|俄罗斯|土耳其|阿根廷|印度|澳大利亚|澳洲|乌克兰|马来西亚|泰国|越南|菲律宾|巴西|智利|欧洲|亚太|🇭🇰|🇹🇼|🇲🇴|🇸🇬|🇯🇵|🇰🇷|🇺🇸|🇬🇧|🇩🇪|🇫🇷|🇷🇺|🇹🇷|🇦🇷|🇮🇳|🇦🇺|\b(?:HK|TW|SG|JP|KR|US|UK|DE|FR|RU|TR|AR|IN|AU)\b/i;

const GENERAL_ENTRY_GROUP_RE =
  /^(?:选择代理|节点选择|手动选择|手动切换|自动选择|自动测速|故障转移|低倍率.*|省流.*|全球节点|Proxy|PROXY|Auto|Fallback)$/i;

const PRIMARY_PROXY_GROUP_RE =
  /^(?:选择代理|节点选择|🚀\s*节点选择|代理模式|默认代理|全球节点|Proxy|PROXY)$/i;

const DOMESTIC_BOOTSTRAP_DNS = ["223.5.5.5", "119.29.29.29"];

const DOMESTIC_DOH_DNS = [
  "https://dns.alidns.com/dns-query",
  "https://doh.pub/dns-query",
];

const REMOTE_DOH_ENDPOINTS = [
  "https://dns.cloudflare.com/dns-query",
  "https://dns.google/dns-query",
];

const AI_GROUP_RE = /(?:^AI|AI\s*服务|OpenAI|ChatGPT|Claude)/i;

const NODE_FILTERS = {
  US: "(?i)🇺🇸|美国|波特兰|达拉斯|俄勒冈|凤凰城|费利蒙|硅谷|拉斯维加斯|洛杉矶|圣何塞|圣克拉拉|西雅图|芝加哥|纽约|\\b(?:US|USA|United States)(?:[-_ ]?\\d+)?\\b",
  JP: "(?i)🇯🇵|日本|川日|东京|大阪|泉日|埼玉|名古屋|\\b(?:JP|JPN|Japan)(?:[-_ ]?\\d+)?\\b",
  HK: "(?i)🇭🇰|香港|\\b(?:HK|HKG|Hong Kong)(?:[-_ ]?\\d+)?\\b",
};

const ICONS = {
  AI: "https://cdn.jsdelivr.net/gh/Koolson/Qure@master/IconSet/Color/AI.png",
  US: "https://cdn.jsdelivr.net/gh/Koolson/Qure@master/IconSet/Color/United_States.png",
  JP: "https://cdn.jsdelivr.net/gh/Koolson/Qure@master/IconSet/Color/Japan.png",
  SG: "https://cdn.jsdelivr.net/gh/Koolson/Qure@master/IconSet/Color/Singapore.png",
  HK: "https://cdn.jsdelivr.net/gh/Koolson/Qure@master/IconSet/Color/Hong_Kong.png",
  DIRECT: "https://cdn.jsdelivr.net/gh/Koolson/Qure@master/IconSet/Color/Direct.png",
};

function readArgs() {
  try {
    return typeof $arguments === "object" && $arguments !== null ? $arguments : {};
  } catch {
    return {};
  }
}

function uniqueList(items) {
  const seen = new Set();
  const out = [];
  for (const item of items) {
    if (item && !seen.has(item)) {
      seen.add(item);
      out.push(item);
    }
  }
  return out;
}

function buildRulesetUrl(fileName, args) {
  const repo = args.repo || "gaohongkui/netkit";
  const branch = args.branch || "main";
  const cdn = (args.cdn || "raw").trim();

  if (cdn === "jsdelivr") {
    return `https://cdn.jsdelivr.net/gh/${repo}@${branch}/ruleset/${fileName}`;
  }
  if (cdn.startsWith("http://") || cdn.startsWith("https://")) {
    const prefix = cdn.endsWith("/") ? cdn : `${cdn}/`;
    return `${prefix}https://raw.githubusercontent.com/${repo}/${branch}/ruleset/${fileName}`;
  }
  return `https://raw.githubusercontent.com/${repo}/${branch}/ruleset/${fileName}`;
}

/**
 * 三级自适应查找地区策略组：
 * 1. 用户通过参数显式指定（若存在于当前配置）
 * 2. 自动嗅探当前底包（兼容 powerfullz / ACL4SSR / Repcz 等）已有的对应地区策略组
 * 3. 若底包没有任何地区策略组（例如裸机场订阅），利用 Mihomo include-all 自动合成一个
 */
function ensureRegionGroup(proxyGroups, regionKey, explicitName, fallbackAutoName, synthesizedGroups) {
  const names = new Set(proxyGroups.map((g) => g && g.name).filter(Boolean));

  if (explicitName && names.has(explicitName)) {
    return explicitName;
  }

  const pattern = REGION_PATTERNS[regionKey];
  if (pattern) {
    // 优先匹配非业务命名的纯地区组（如「美国节点」「🇺🇸 美国节点」「US」）
    const matched = proxyGroups.find(
      (g) => g && g.name && !g.name.startsWith("✦ ") && pattern.test(g.name)
    );
    if (matched) {
      return matched.name;
    }
  }

  // 第三级兜底：裸订阅自动创建 url-test 地区组
  if (!names.has(fallbackAutoName)) {
    const created = {
      name: fallbackAutoName,
      type: "url-test",
      "include-all": true,
      filter: NODE_FILTERS[regionKey],
      url: "https://www.gstatic.com/generate_204",
      interval: 300,
      tolerance: 50,
      icon: ICONS[regionKey],
    };
    synthesizedGroups.push(created);
  }
  return fallbackAutoName;
}

function collectSwitchableCandidates(proxyGroups, synthesizedGroups) {
  const allGroups = [...proxyGroups, ...synthesizedGroups].filter(
    (g) => g && g.name && g.name !== "GLOBAL" && !g.name.startsWith("✦ ")
  );

  const entryGroups = allGroups
    .filter((g) => GENERAL_ENTRY_GROUP_RE.test(g.name))
    .map((g) => g.name);

  const regionGroups = allGroups
    .filter((g) => ANY_REGION_GROUP_RE.test(g.name))
    .map((g) => g.name);

  const aiGroups = allGroups
    .filter((g) => AI_GROUP_RE.test(g.name))
    .map((g) => g.name);

  const curated = uniqueList([...regionGroups, ...entryGroups]);
  if (curated.length >= 2) {
    return { curated, aiGroups };
  }

  // 极端自定义模板兜底：保留全部非 GLOBAL 策略组
  return {
    curated: uniqueList(allGroups.map((g) => g.name)),
    aiGroups,
  };
}

function resolvePrimaryProxyGroup(baseGroups, fallbackGroup) {
  const exact = baseGroups.find((g) => g && g.name && PRIMARY_PROXY_GROUP_RE.test(g.name.trim()));
  if (exact) {
    return exact.name;
  }

  const genericSelect = baseGroups.find(
    (g) =>
      g &&
      g.name &&
      g.type === "select" &&
      !/^(?:GLOBAL|DIRECT|REJECT|Final)$/i.test(g.name) &&
      !/直连|广告|拦截|兜底|漏网/i.test(g.name)
  );
  if (genericSelect) {
    return genericSelect.name;
  }

  return fallbackGroup || "";
}

function injectWorkDirectDnsProtection(config) {
  if (!WORK_DIRECT_DOMAINS.length) return;

  config.dns = config.dns && typeof config.dns === "object" ? config.dns : {};

  // 1. 注入 dns.fake-ip-filter，防止 Fake-IP 劫持公司内网与办公域名
  const existingFilter = Array.isArray(config.dns["fake-ip-filter"])
    ? config.dns["fake-ip-filter"]
    : [];
  const workWildcards = [];
  for (const domain of WORK_DIRECT_DOMAINS) {
    workWildcards.push(`+.${domain}`);
  }
  config.dns["fake-ip-filter"] = uniqueList([...workWildcards, ...existingFilter]);

  // 2. 注入 sniffer.skip-domain，避免嗅探干扰企业内网长连接/专有协议
  if (config.sniffer && typeof config.sniffer === "object") {
    const existingSkip = Array.isArray(config.sniffer["skip-domain"])
      ? config.sniffer["skip-domain"]
      : [];
    const skipEntries = WORK_DIRECT_DOMAINS.map((domain) => `+.${domain}`);
    config.sniffer["skip-domain"] = uniqueList([...existingSkip, ...skipEntries]);
  }
}

/**
 * 现代 Mihomo 解耦原生分流 DNS（同时兼容 Fake-IP 与 Redir-Host 真实 IP 模式）：
 * - default-nameserver:      纯 IP 引导解析加密 DoH 域名自身
 * - proxy-server-nameserver: 机场节点入口域名专用国内 DoH，避免节点解析死锁
 * - direct-nameserver:       DIRECT 直连出口专用国内 DoH，保证同省 CDN
 * - nameserver-policy:       geosite:cn,private 与办公内网域名直走国内 DoH（兼顾非 Fake-IP 模式）
 * - nameserver:              其余未知/海外域名经主代理组加密查询海外 DoH（零污染、零撞墙超时）
 * - 移除旧时代 fallback 盲发陪跑与软路由易回环的裸 system
 */
function configureModernDecoupledDns(config, args, proxyGroupForDns) {
  const dnsMode = String(args.dns || "modern").trim().toLowerCase();
  if (dnsMode === "keep" || dnsMode === "off") {
    return;
  }

  config.dns = config.dns && typeof config.dns === "object" ? config.dns : {};
  const dns = config.dns;

  dns.enable = dns.enable !== false;
  dns.ipv6 = Boolean(dns.ipv6);
  dns["prefer-h3"] = false;
  dns["enhanced-mode"] = dns["enhanced-mode"] || "fake-ip";
  dns["respect-rules"] = true;

  dns["default-nameserver"] = [...DOMESTIC_BOOTSTRAP_DNS];
  dns["proxy-server-nameserver"] = [...DOMESTIC_DOH_DNS];
  dns["direct-nameserver"] = [...DOMESTIC_DOH_DNS];
  dns.nameserver = REMOTE_DOH_ENDPOINTS.map((url) =>
    proxyGroupForDns ? `${url}#${proxyGroupForDns}` : url
  );

  delete dns.fallback;
  delete dns["fallback-filter"];

  const existingPolicy =
    dns["nameserver-policy"] && typeof dns["nameserver-policy"] === "object" && !Array.isArray(dns["nameserver-policy"])
      ? { ...dns["nameserver-policy"] }
      : {};

  const policy = {
    ...existingPolicy,
    "geosite:cn,private": [...DOMESTIC_DOH_DNS],
  };
  for (const domain of WORK_DIRECT_DOMAINS) {
    policy[`+.${domain}`] = [...DOMESTIC_DOH_DNS];
  }
  dns["nameserver-policy"] = policy;
}

function main(config) {
  if (!config || typeof config !== "object") {
    return config;
  }

  const args = readArgs();
  const proxyGroups = Array.isArray(config["proxy-groups"]) ? config["proxy-groups"] : [];
  const synthesizedGroups = [];

  // 幂等清理：若重复执行脚本，先移除旧的同名注入项
  const netkitGroupNames = new Set(["✦ 个人AI", "✦ 个人美区", "✦ 个人日区", "✦ 个人港区", "✦ 个人直连"]);
  const baseGroups = proxyGroups.filter((g) => g && !netkitGroupNames.has(g.name));

  // 自适应探测默认地区组
  const defaultUS = ensureRegionGroup(baseGroups, "US", args.us, "🇺🇸 美国自动", synthesizedGroups);
  const defaultJP = ensureRegionGroup(baseGroups, "JP", args.jp, "🇯🇵 日本自动", synthesizedGroups);
  const defaultHK = ensureRegionGroup(baseGroups, "HK", args.hk, "🇭🇰 香港自动", synthesizedGroups);
  const defaultAI =
    args.ai && baseGroups.some((g) => g && g.name === args.ai) ? args.ai : defaultUS;

  const { curated, aiGroups } = collectSwitchableCandidates(baseGroups, synthesizedGroups);

  // 构建 5 个面板可一键切换的个人策略组（第一位即为默认生效策略）
  const personalGroups = [
    {
      name: "✦ 个人AI",
      type: "select",
      icon: ICONS.AI,
      proxies: uniqueList([defaultAI, ...aiGroups, ...curated, "DIRECT"]),
    },
    {
      name: "✦ 个人美区",
      type: "select",
      icon: ICONS.US,
      proxies: uniqueList([defaultUS, ...curated, "DIRECT"]),
    },
    {
      name: "✦ 个人日区",
      type: "select",
      icon: ICONS.JP,
      proxies: uniqueList([defaultJP, ...curated, "DIRECT"]),
    },
    {
      name: "✦ 个人港区",
      type: "select",
      icon: ICONS.HK,
      proxies: uniqueList([defaultHK, ...curated, "DIRECT"]),
    },
    {
      name: "✦ 个人直连",
      type: "select",
      icon: ICONS.DIRECT,
      proxies: uniqueList(["DIRECT", ...curated]),
    },
  ];

  // 插入位置：紧跟在主入口组（如「选择代理」/「手动选择」）之后，打开 OpenClash / Mihomo 面板首屏即可点选
  let insertGroupIdx = 0;
  for (let i = 0; i < Math.min(baseGroups.length, 3); i++) {
    if (/选择代理|节点选择|手动选择|Proxy/i.test(baseGroups[i].name || "")) {
      insertGroupIdx = i + 1;
    }
  }

  const mergedGroups = [
    ...baseGroups.slice(0, insertGroupIdx),
    ...personalGroups,
    ...baseGroups.slice(insertGroupIdx),
    ...synthesizedGroups,
  ];

  // 若存在 GLOBAL 组，同步把个人分组挂进去
  const globalGroup = mergedGroups.find((g) => g && g.name === "GLOBAL" && Array.isArray(g.proxies));
  if (globalGroup) {
    globalGroup.proxies = uniqueList([
      ...personalGroups.map((g) => g.name),
      ...globalGroup.proxies,
      ...synthesizedGroups.map((g) => g.name),
    ]);
  }

  config["proxy-groups"] = mergedGroups;

  // 注入 rule-providers（Mihomo 原生支持 format: text 直接读取无策略 .list）
  config["rule-providers"] = config["rule-providers"] || {};
  const providerDefs = [
    { key: "netkit-work-direct", file: "work-direct.list" },
    { key: "netkit-direct", file: "direct.list" },
    { key: "netkit-ai", file: "ai.list" },
    { key: "netkit-us", file: "us.list" },
    { key: "netkit-jp", file: "jp.list" },
    { key: "netkit-hk", file: "hk.list" },
  ];

  for (const { key, file } of providerDefs) {
    config["rule-providers"][key] = {
      type: "http",
      behavior: "classical",
      format: "text",
      interval: 3600,
      url: buildRulesetUrl(file, args),
      path: `./ruleset/${key}.list`,
    };
  }

  // 注入置顶分流规则（排在私有网络与去广告之后、所有公共 GEOSITE/GFWList 之前）
  const rawRules = Array.isArray(config.rules) ? config.rules : [];
  const cleanedRules = rawRules.filter(
    (r) => typeof r === "string" && !r.includes(",netkit-")
  );

  const injectedRules = [
    "RULE-SET,netkit-work-direct,DIRECT",
    "RULE-SET,netkit-direct,✦ 个人直连",
    "RULE-SET,netkit-ai,✦ 个人AI",
    "RULE-SET,netkit-us,✦ 个人美区",
    "RULE-SET,netkit-jp,✦ 个人日区",
    "RULE-SET,netkit-hk,✦ 个人港区",
  ];

  let insertRuleIdx = 0;
  for (let i = 0; i < Math.min(cleanedRules.length, 8); i++) {
    const line = cleanedRules[i];
    if (
      line.includes("GEOIP,private") ||
      line.includes("REJECT") ||
      line.includes("广告") ||
      line.includes("ADBlock")
    ) {
      insertRuleIdx = i + 1;
    }
  }

  config.rules = [
    ...cleanedRules.slice(0, insertRuleIdx),
    ...injectedRules,
    ...cleanedRules.slice(insertRuleIdx),
  ];

  // 同步办公内网域名的 Fake-IP 豁免、嗅探跳过与现代原生分流 DNS
  injectWorkDirectDnsProtection(config);
  const primaryProxyGroup = resolvePrimaryProxyGroup(baseGroups, defaultHK || defaultUS);
  configureModernDecoupledDns(config, args, primaryProxyGroup);

  return config;
}

globalThis.main = main;
if (typeof module !== "undefined" && module.exports) {
  module.exports = { main };
}
