#!/usr/bin/env python3
"""
Netkit 规则增删查 CLI 辅助工具（零第三方依赖）

用法示例：
  python3 scripts/netkit_ctl.py list
  python3 scripts/netkit_ctl.py search notion
  python3 scripts/netkit_ctl.py add ai https://www.perplexity.ai/search?q=1 pplx.ai --comment "Perplexity"
  python3 scripts/netkit_ctl.py add us DOMAIN-KEYWORD, netflix
  python3 scripts/netkit_ctl.py add us IP-CIDR,160.79.104.0/23,no-resolve
  python3 scripts/netkit_ctl.py move arc.net ai
  python3 scripts/netkit_ctl.py remove muse.ai
"""

from __future__ import annotations

import argparse
import ipaddress
import subprocess
import sys
from pathlib import Path
from urllib.parse import urlparse

ROOT = Path(__file__).resolve().parent.parent
RULESET_DIR = ROOT / "ruleset"
BUILD_SCRIPT = ROOT / "scripts" / "build.py"

BUCKET_ALIASES = {
    "work": "work-direct.list",
    "work-direct": "work-direct.list",
    "direct": "direct.list",
    "ai": "ai.list",
    "us": "us.list",
    "usa": "us.list",
    "美": "us.list",
    "美区": "us.list",
    "美国": "us.list",
    "jp": "jp.list",
    "japan": "jp.list",
    "日": "jp.list",
    "日区": "jp.list",
    "日本": "jp.list",
    "hk": "hk.list",
    "hkg": "hk.list",
    "hongkong": "hk.list",
    "hong-kong": "hk.list",
    "港": "hk.list",
    "港区": "hk.list",
    "香港": "hk.list",
}

ALLOWED_TYPES = {"DOMAIN", "DOMAIN-SUFFIX", "DOMAIN-KEYWORD", "IP-CIDR", "IP-CIDR6"}
MULTI_PART_TLDS = {
    "co.jp",
    "ne.jp",
    "or.jp",
    "ac.jp",
    "co.uk",
    "org.uk",
    "com.hk",
    "com.tw",
    "com.cn",
    "net.cn",
    "org.cn",
    "com.au",
    "com.sg",
}


def resolve_bucket(name: str) -> Path:
    key = name.strip().lower().removesuffix(".list")
    filename = BUCKET_ALIASES.get(key, f"{key}.list")
    path = RULESET_DIR / filename
    if not path.exists():
        valid = ", ".join(sorted(p.stem for p in RULESET_DIR.glob("*.list")))
        raise SystemExit(f"[ERR] 未知分流桶 '{name}'（当前可用: {valid}）")
    return path


def normalize_target(raw: str) -> str:
    """将 URL、域名或显式规则规范化为标准无策略规则行。"""
    text = raw.strip()
    if not text:
        raise ValueError("空输入")

    # 已经是显式规则格式：TYPE,VALUE[,no-resolve]
    if "," in text and "://" not in text:
        parts = [p.strip() for p in text.split(",") if p.strip()]
        rtype = parts[0].upper()
        if rtype not in ALLOWED_TYPES:
            raise ValueError(f"不支持的规则类型 '{rtype}'，仅允许 {sorted(ALLOWED_TYPES)}")
        if len(parts) == 2:
            if rtype in {"IP-CIDR", "IP-CIDR6"}:
                return f"{rtype},{parts[1]},no-resolve"
            return f"{rtype},{parts[1].lower()}"
        if len(parts) == 3 and rtype in {"IP-CIDR", "IP-CIDR6"} and parts[2].lower() == "no-resolve":
            return f"{rtype},{parts[1]},no-resolve"
        raise ValueError(f"请勿包含策略组名称或多余字段: {text}")

    # 判断是否为 IP 或 CIDR
    try:
        net = ipaddress.ip_network(text, strict=False)
        rtype = "IP-CIDR6" if net.version == 6 else "IP-CIDR"
        return f"{rtype},{net.with_prefixlen},no-resolve"
    except ValueError:
        pass

    # 提取 URL 中的 host
    host = text
    if "://" in host:
        parsed = urlparse(host)
        host = parsed.hostname or ""
    else:
        host = host.split("/")[0].split(":")[0]

    host = host.strip().lower().lstrip(".")
    if host.startswith("www.") and host.count(".") >= 2:
        # 若用户输入 https://www.notion.com，默认提取主域名 notion.com
        parts = host.split(".")
        tail2 = ".".join(parts[-2:])
        if tail2 in MULTI_PART_TLDS and len(parts) >= 3:
            host = ".".join(parts[-3:])
        else:
            host = tail2

    if not host:
        raise ValueError(f"无法解析域名: {raw}")

    return f"DOMAIN-SUFFIX,{host}"


def scan_all_rules() -> dict[str, list[tuple[int, str, str]]]:
    """返回 {value_lower: [(lineno, canonical_rule, filename), ...]}"""
    index: dict[str, list[tuple[int, str, str]]] = {}
    for path in sorted(RULESET_DIR.glob("*.list")):
        for lineno, raw in enumerate(path.read_text(encoding="utf-8").splitlines(), start=1):
            line = raw.strip()
            if not line or line.startswith("#") or line.startswith("//") or line.startswith(";"):
                continue
            parts = [p.strip() for p in line.split(",")]
            if len(parts) >= 2:
                key = f"{parts[0].upper()},{parts[1].lower()}"
                index.setdefault(key, []).append((lineno, line, path.name))
    return index


def run_build() -> None:
    res = subprocess.run([sys.executable, str(BUILD_SCRIPT)], cwd=ROOT)
    if res.returncode != 0:
        raise SystemExit(res.returncode)


def cmd_list(_args: argparse.Namespace) -> int:
    for path in sorted(RULESET_DIR.glob("*.list")):
        rules = [
            ln.strip()
            for ln in path.read_text(encoding="utf-8").splitlines()
            if ln.strip() and not ln.strip().startswith(("#", "//", ";"))
        ]
        print(f"=== {path.name} ({len(rules)} 条) ===")
        for r in rules:
            print(f"  {r}")
        print()
    return 0


def cmd_search(args: argparse.Namespace) -> int:
    kw = args.keyword.lower()
    hits = 0
    for path in sorted(RULESET_DIR.glob("*.list")):
        for lineno, raw in enumerate(path.read_text(encoding="utf-8").splitlines(), start=1):
            line = raw.strip()
            if not line or line.startswith(("#", "//", ";")):
                continue
            if kw in line.lower():
                print(f"{path.name}:{lineno}  {line}")
                hits += 1
    if hits == 0:
        print(f"未找到包含 '{args.keyword}' 的规则。")
    return 0


def remove_value_from_files(target_val: str, exclude_file: Path | None = None) -> list[str]:
    removed_info: list[str] = []
    needle = target_val.strip().lower()
    if "," in needle:
        parts = [p.strip() for p in needle.split(",")]
        needle_key = f"{parts[0].upper()},{parts[1].lower()}"
        needle_host = None
    else:
        needle_key = None
        needle_host = needle.lstrip(".")

    for path in sorted(RULESET_DIR.glob("*.list")):
        if exclude_file and path.resolve() == exclude_file.resolve():
            continue
        lines = path.read_text(encoding="utf-8").splitlines()
        kept: list[str] = []
        changed = False
        for lineno, raw in enumerate(lines, start=1):
            stripped = raw.strip()
            if not stripped or stripped.startswith(("#", "//", ";")):
                kept.append(raw)
                continue
            parts = [p.strip() for p in stripped.split(",")]
            key = f"{parts[0].upper()},{parts[1].lower()}" if len(parts) >= 2 else ""
            val = parts[1].lower() if len(parts) >= 2 else ""
            if (needle_key and key == needle_key) or (needle_host and val == needle_host):
                removed_info.append(f"{path.name}:{lineno} ({stripped})")
                changed = True
            else:
                kept.append(raw)
        if changed:
            path.write_text("\n".join(kept).rstrip() + "\n", encoding="utf-8")
    return removed_info


def cmd_add(args: argparse.Namespace) -> int:
    bucket_path = resolve_bucket(args.bucket)
    normalized_rules = [normalize_target(t) for t in args.targets]
    index = scan_all_rules()

    to_append: list[str] = []
    for rule in normalized_rules:
        parts = [p.strip() for p in rule.split(",")]
        key = f"{parts[0].upper()},{parts[1].lower()}"

        if key in index:
            existing_files = [fname for _, _, fname in index[key]]
            if bucket_path.name in existing_files:
                print(f"[SKIP] 已存在于 {bucket_path.name}: {rule}")
                continue
            if args.move_if_exists:
                removed = remove_value_from_files(key, exclude_file=bucket_path)
                for item in removed:
                    print(f"[MOVE] 已从旧分流桶移除: {item}")
            else:
                raise SystemExit(
                    f"[CONFLICT] 规则 {rule} 已存在于 {existing_files}！"
                    f" 如需迁移到 {bucket_path.name}，请加 --move 参数或使用 move 子命令。"
                )

        if rule not in to_append:
            to_append.append(rule)

    if not to_append:
        print("无需新增规则。")
        return 0

    existing_text = bucket_path.read_text(encoding="utf-8").rstrip()
    block_lines = [existing_text, ""]
    if args.comment:
        block_lines.append(f"# === {args.comment.strip()} ===")
    block_lines.extend(to_append)
    bucket_path.write_text("\n".join(block_lines) + "\n", encoding="utf-8")

    for r in to_append:
        print(f"[ADD] {bucket_path.name} <- {r}")

    if not args.no_build:
        run_build()
    return 0


def cmd_remove(args: argparse.Namespace) -> int:
    total_removed: list[str] = []
    for target in args.targets:
        total_removed.extend(remove_value_from_files(target))

    if not total_removed:
        print("未找到匹配的规则，未做修改。")
        return 0

    for item in total_removed:
        print(f"[DEL] {item}")

    if not args.no_build:
        run_build()
    return 0


def cmd_move(args: argparse.Namespace) -> int:
    args.move_if_exists = True
    args.comment = None
    return cmd_add(args)


def main() -> int:
    parser = argparse.ArgumentParser(description="Netkit 规则增删查与自动构建工具")
    sub = parser.add_subparsers(dest="cmd", required=True)

    sub.add_parser("list", help="列出所有分流桶及规则数量")

    p_search = sub.add_parser("search", help="按关键字搜索现有规则")
    p_search.add_argument("keyword", help="域名或关键字")

    p_add = sub.add_parser("add", help="向指定分流桶新增一条或多条规则（支持直接传 URL/域名）")
    p_add.add_argument("bucket", help="目标桶名称: work / direct / ai / us / jp / hk")
    p_add.add_argument("targets", nargs="+", help="URL、域名、CIDR 或显式 TYPE,VALUE")
    p_add.add_argument("-c", "--comment", help="可选分组注释标题（如 'Gemini'）")
    p_add.add_argument("--move", dest="move_if_exists", action="store_true", help="若已在其他桶存在则自动迁移")
    p_add.add_argument("--no-build", action="store_true", help="仅改 .list，暂不运行 build.py")

    p_move = sub.add_parser("move", help="将规则从其他桶迁移到目标桶")
    p_move.add_argument("targets", nargs="+", help="要迁移的域名或规则")
    p_move.add_argument("--to", dest="bucket", required=True, help="目标桶名称: work / direct / ai / us / jp / hk")
    p_move.add_argument("--no-build", action="store_true", help="仅改 .list，暂不运行 build.py")

    p_rm = sub.add_parser("remove", help="从所有分流桶中删除匹配规则")
    p_rm.add_argument("targets", nargs="+", help="要删除的域名或 TYPE,VALUE")
    p_rm.add_argument("--no-build", action="store_true", help="仅改 .list，暂不运行 build.py")

    args = parser.parse_args()
    dispatch = {
        "list": cmd_list,
        "search": cmd_search,
        "add": cmd_add,
        "remove": cmd_remove,
        "move": cmd_move,
    }
    return dispatch[args.cmd](args)


if __name__ == "__main__":
    sys.exit(main())
