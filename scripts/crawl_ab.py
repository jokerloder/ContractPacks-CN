# -*- coding: utf-8 -*-
r"""
A/B 对照爬取器：扫 ContractConfigurator 调试转储，比较两类汉化写法的落盘结果。

  Arm A：第三方 Tinygrox 补丁用  @title = #LOC_xxx      （#LOC 键）
  Arm B：本项目用              title = Format("#cp...",[...]) （表达式）

对每个合同类型，取 Configuration 块里的顶层 title/description/synopsis 值并分类：
  resolved_text   —— 已是中文（说明 # 值在载入阶段被解析）
  format_expr     —— 仍是 Format("...", [...]) 原文（表达式在字段解析时求值，不回写节点）
  loc_key_raw     —— 仍是 #LOC_/#cp 字面量（# 值未被解析，属异常）
  other           —— 英文或其它

用法：
  python scripts/crawl_ab.py --logs "E:\Kerbal Space Program\GameData\ContractConfigurator\log"
"""
import argparse
import os
import re
import sys
from collections import Counter, defaultdict

sys.stdout.reconfigure(encoding="utf-8")

CJK = re.compile(r"[\u4e00-\u9fff]")
FIELDS = ("genericTitle", "genericDescription", "title", "description", "synopsis", "completedMessage")


def classify(v: str) -> str:
    v = v.strip().strip('"')
    if v.startswith("Format("):
        return "format_expr"
    if v.startswith("#LOC_") or v.startswith("#cp.") or v.startswith("#cp_"):
        return "loc_key_raw"
    if CJK.search(v):
        return "resolved_text"
    return "other"


def parse_dump(path):
    text = open(path, encoding="utf-8-sig", errors="replace").read()
    m = re.search(r"Debug information for CONTRACT_TYPE '([^']+)'", text)
    if not m:
        return None
    name = m.group(1)
    # Configuration 段
    ci = text.find("Configuration:")
    di = text.find("Data Nodes:")
    block = text[ci:di] if (ci >= 0 and di > ci) else text
    vals = {}
    for f in FIELDS:
        mm = re.search(r"^\s*" + f + r"\s*=\s*(.+)$", block, re.M)
        if mm:
            vals[f] = mm.group(1).strip()
    return name, vals, text


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--logs", default=r"E:\Kerbal Space Program\GameData\ContractConfigurator\log")
    ap.add_argument("--out", default="")
    args = ap.parse_args()
    root = args.logs
    if not os.path.isdir(root):
        raise SystemExit("找不到日志目录: " + root)

    per_field = defaultdict(Counter)
    pkg_field = defaultdict(Counter)
    samples = defaultdict(list)
    unresolved = []      # 出现未解析 # 键
    total = 0

    for dirpath, _d, files in os.walk(root):
        for f in files:
            if not f.endswith(".log"):
                continue
            p = os.path.join(dirpath, f)
            r = parse_dump(p)
            if not r:
                continue
            name, vals, _ = r
            total += 1
            pkg = os.path.relpath(p, root).split(os.sep)[0]
            for fld in ("title", "description", "synopsis"):
                if fld in vals:
                    c = classify(vals[fld])
                    per_field[fld][c] += 1
                    pkg_field[(pkg, fld)][c] += 1
                    if len(samples[c]) < 6:
                        samples[c].append((pkg, name, fld, vals[fld][:120]))
                    if c == "loc_key_raw":
                        unresolved.append((pkg, name, fld, vals[fld][:120]))

    print("=== 扫描调试转储: %d 个合同类型 ===" % total)
    for fld in ("title", "description", "synopsis"):
        print("\n[%s]" % fld)
        for k, n in per_field[fld].most_common():
            print("  %-14s %d" % (k, n))
    print("\n=== 各包 title 分类 ===")
    for (pkg, fld), c in sorted(pkg_field.items()):
        if fld != "title":
            continue
        print("  %-22s %s" % (pkg, dict(c)))
    print("\n=== 未解析 # 键（应为 0）: %d ===" % len(unresolved))
    for x in unresolved[:20]:
        print("  ", x)
    print("\n=== 样例 ===")
    for c, lst in samples.items():
        print("--", c)
        for s in lst[:4]:
            print("   ", s)

    if args.out:
        with open(args.out, "w", encoding="utf-8") as f:
            f.write("# A/B 对照爬取结果\n\n")
            f.write("扫描合同类型：%d\n\n" % total)
            for fld in ("title", "description", "synopsis"):
                f.write("## %s\n\n" % fld)
                for k, n in per_field[fld].most_common():
                    f.write("- %s: %d\n" % (k, n))
                f.write("\n")
        print("\n已写:", args.out)
    return 0


if __name__ == "__main__":
    sys.exit(main())
