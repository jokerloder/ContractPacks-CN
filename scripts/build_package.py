# -*- coding: utf-8 -*-
r"""
ContractPacks-CN 成品打包脚本（只读 GameData，产物写入本仓库）

用法:
    python scripts/build_package.py                 # 默认源 E:\Kerbal Space Program\GameData
    python scripts/build_package.py --gamedata "X:\\KSP\\GameData"
    python scripts/build_package.py --version 1.0.1

产物:
    patches/GameData/...                     # 覆盖式汉化文件（可入库、可 diff）
    dist/ContractPacks-CN-v<ver>.zip         # 成品压缩包（解压覆盖到 KSP/GameData）
    dist/manifest.json                       # 每个文件的 sha256 清单
    dist/VERIFY.txt                          # 自检结果

设计原则:
    * 只挑选“汉化相关”文件（.cfg），不搬原模组的贴图/图标。
    * 排除备份 .orig*、禁用文件 *.cfg-disabled / *.disabled。
    * 不修改 GameData，不删除任何东西。
"""
import argparse
import hashlib
import json
import os
import re
import shutil
import sys
import zipfile
from datetime import datetime

sys.stdout.reconfigure(encoding="utf-8")

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DEFAULT_GD = r"E:\Kerbal Space Program\GameData"

# 参与汉化的任务包目录（相对 GameData\ContractPacks）
PACK_DIRS = [
    "AnomalySurveyor",
    "CC-CP-SCANSat",
    "CEContracts",
    "KerbinSpaceStation",
    "RAD",
    "RemoteTech",
    "Tourism",
]
# 根目录散落的 ExplorationPlus*.cfg + 共享 Localization 目录
ROOT_PREFIXES = ("ExplorationPlus",)
ROOT_DIRS = ["Localization"]


def is_excluded(name: str) -> bool:
    if ".orig" in name:
        return True
    if name.endswith(".disabled") or name.endswith("-disabled"):
        return True
    if name.endswith(".bak") or name.endswith(".bak_" ):
        return True
    return False


def collect(gd: str):
    """返回 [(abs_src, rel_to_GameData)]"""
    cp = os.path.join(gd, "ContractPacks")
    out = []
    for d in PACK_DIRS:
        base = os.path.join(cp, d)
        if not os.path.isdir(base):
            raise SystemExit("缺少任务包目录: " + base)
        for dirpath, _dirs, files in os.walk(base):
            for f in files:
                if not f.endswith(".cfg") or is_excluded(f):
                    continue
                ap = os.path.join(dirpath, f)
                out.append((ap, os.path.join("ContractPacks", d,
                                             os.path.relpath(ap, base))))
    # 根目录散落 cfg
    for f in os.listdir(cp):
        ap = os.path.join(cp, f)
        if os.path.isfile(ap) and f.endswith(".cfg") and not is_excluded(f):
            if any(f.startswith(p) for p in ROOT_PREFIXES):
                out.append((ap, os.path.join("ContractPacks", f)))
    # 根 Localization 目录
    for d in ROOT_DIRS:
        base = os.path.join(cp, d)
        if not os.path.isdir(base):
            continue
        for dirpath, _dirs, files in os.walk(base):
            for f in files:
                if not f.endswith(".cfg") or is_excluded(f):
                    continue
                ap = os.path.join(dirpath, f)
                out.append((ap, os.path.join("ContractPacks", d,
                                             os.path.relpath(ap, base))))
    # ContractConfigurator 词典
    cc = os.path.join(gd, "ContractConfigurator", "Localization", "zh-cn.cfg")
    if os.path.isfile(cc):
        out.append((cc, os.path.join("ContractConfigurator", "Localization", "zh-cn.cfg")))
    return out


def sha256(path: str) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def strip_comment(line: str) -> str:
    inq = False
    esc = False
    for i, ch in enumerate(line):
        if inq:
            if esc:
                esc = False
            elif ch == "\\":
                esc = True
            elif ch == '"':
                inq = False
        else:
            if ch == '"':
                inq = True
            elif ch == "/" and i + 1 < len(line) and line[i + 1] == "/":
                return line[:i]
    return line


def parse_dict_keys(text: str):
    """极简词典解析：返回 (en_keys, zh_keys)"""
    en, zh = set(), set()
    lang = None
    for raw in text.splitlines():
        line = strip_comment(raw).strip()
        if not line or line.startswith("//"):
            continue
        if line in ("en-us", "en-us {", "en-us{"):
            lang = "en"; continue
        if line in ("zh-cn", "zh-cn {", "zh-cn{"):
            lang = "zh"; continue
        if line.startswith("Localization") or line in ("{", "}"):
            continue
        if line.startswith("#") and "=" in line:
            k = line.split("=", 1)[0].strip()
            if lang == "en":
                en.add(k)
            elif lang == "zh":
                zh.add(k)
    return en, zh


FMT = re.compile(r'Format\(\s*"([^"]+)"')


def verify(patch_root: str, files):
    """对生成的 patches/GameData 做自检"""
    problems = []
    en_all, zh_all = set(), set()
    for ap, rel in files:
        dst = os.path.join(patch_root, rel)
        with open(dst, "rb") as f:
            raw = f.read()
        try:
            text = raw.decode("utf-8-sig")
        except UnicodeDecodeError as e:
            problems.append("非 UTF-8: %s (%s)" % (rel, e))
            continue
        if os.path.basename(rel) and "Localization" in rel:
            en, zh = parse_dict_keys(text)
            en_all |= en; zh_all |= zh
    used = set()
    fmt_calls = 0
    for ap, rel in files:
        dst = os.path.join(patch_root, rel)
        with open(dst, encoding="utf-8-sig") as fh:
            for raw in fh:
                line = strip_comment(raw)
                for m in FMT.finditer(line):
                    fmt_calls += 1
                    used.add(m.group(1))
        if ".orig" in rel or rel.endswith("-disabled"):
            problems.append("混入备份/禁用文件: " + rel)
    all_keys = en_all | zh_all
    missing = sorted(k for k in used if k not in all_keys)
    if missing:
        problems.append("引用但词典缺失的键 %d 个，例：%s" % (len(missing), missing[:10]))
    return dict(
        files=len(files),
        fmt_calls=fmt_calls,
        keys_used=len(used),
        dict_en=len(en_all),
        dict_zh=len(zh_all),
        dict_total=len(all_keys),
        missing_keys=missing,
        problems=problems,
    )


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--gamedata", default=DEFAULT_GD)
    ap.add_argument("--version", default="1.0.0")
    args = ap.parse_args()
    gd = args.gamedata
    if not os.path.isdir(gd):
        raise SystemExit("找不到 GameData: " + gd)

    files = collect(gd)
    print("收集到汉化文件 %d 个" % len(files))

    patch_root = os.path.join(REPO, "patches", "GameData")
    if os.path.isdir(os.path.join(REPO, "patches")):
        shutil.rmtree(os.path.join(REPO, "patches"))
    os.makedirs(patch_root, exist_ok=True)

    manifest = {"version": args.version, "built_at": datetime.now().isoformat(timespec="seconds"),
                "gamedata_source": gd, "files": []}
    for ap_src, rel in files:
        dst = os.path.join(patch_root, rel)
        os.makedirs(os.path.dirname(dst), exist_ok=True)
        shutil.copy2(ap_src, dst)
        manifest["files"].append({"path": rel, "bytes": os.path.getsize(dst), "sha256": sha256(dst)})

    v = verify(patch_root, files)
    print("自检:", json.dumps(v, ensure_ascii=False, indent=1))

    # 安装说明（放进 zip 根目录）
    install_txt = build_install_text(args.version)
    dist = os.path.join(REPO, "dist")
    os.makedirs(dist, exist_ok=True)
    zip_path = os.path.join(dist, "ContractPacks-CN-v%s.zip" % args.version)
    if os.path.exists(zip_path):
        os.remove(zip_path)
    with zipfile.ZipFile(zip_path, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("安装说明.txt", install_txt)
        for ap_src, rel in files:
            z.write(os.path.join(patch_root, rel), arcname=os.path.join("GameData", rel))
    with open(os.path.join(dist, "manifest.json"), "w", encoding="utf-8") as f:
        json.dump(manifest, f, ensure_ascii=False, indent=1)
    with open(os.path.join(dist, "VERIFY.txt"), "w", encoding="utf-8") as f:
        f.write("ContractPacks-CN v%s 自检\n" % args.version)
        f.write("生成时间: %s\n" % manifest["built_at"])
        f.write(json.dumps(v, ensure_ascii=False, indent=1))
    print("已生成:", zip_path, "(%d bytes)" % os.path.getsize(zip_path))
    return 0 if not v["problems"] else 1


def build_install_text(ver):
    return """ContractPacks-CN 简体中文汉化补丁 v%s
========================================
适用: KSP 1.12.x + ContractConfigurator 2.14.0

一、前置
  1) 先装好原版任务包（版本对应本补丁的基线）:
       AnomalySurveyor 2.1.0 / CC-CP-SCANSat 0.6.0.1 / CEContracts(CareerEvolution) 1.3.3
       KerbinSpaceStation(BasesandStations) 3.7.3.3 / RAD 1.3.0 / RemoteTech 2.1.4
       Tourism(Tourism Plus) 1.5.2 / ExplorationPlus 2.0.1
  2) 装好 ContractConfigurator 2.14.0

二、安装
  把本压缩包里的 GameData 文件夹内容，覆盖到  <KSP>/GameData
  （会替换上述任务包内的 .cfg，并写入各 Localization/zh-cn.cfg 与
    ContractConfigurator/Localization/zh-cn.cfg）

三、游戏语言
  Settings -> General -> Language 选“简体中文 (zh-cn)”。
  词典同时带 en-us 与 zh-cn 两段，切回 English 即为英文。

四、!!! 与 0000Tinygrox_CNPatches 的冲突（务必阅读）!!!
  若你还装了 0000Tinygrox_CNPatches（Chinese Mod Patches），它的 ModuleManager
  补丁会覆盖本补丁对以下三个任务包的合同文本，导致本补丁在这三个包上“无效”：
      Tourism（16/16 个合同）
      KerbinSpaceStation / BasesandStations（28/28）
      ExplorationPlus（8/8）
      RAD（仅组名 displayName/tip）
  两种处理，二选一：
    A. 保留本补丁为准：删除 0000Tinygrox_CNPatches/ContractPacks 下
       Tourism、BasesAndStations、ExplorationPlus 三个子目录
       （若同时想保留其 RAD 组名以外的内容，可只删这三个子目录）。
    B. 以 Tinygrox 为准：不要安装本补丁的 Tourism / KerbinSpaceStation /
       ExplorationPlus 三个包（其余四个包不冲突）。
  不处理冲突不会导致崩游戏，但你看到的这三个包将是 Tinygrox 的译文，不是本补丁的。

五、排错
  - 合同标题若显示 Format("#cp...", [...]) 或 #LOC_... 字面量:
    说明该字段没有被求值，请确认 ContractConfigurator 版本为 2.14.0，
    并检查 KSP.log 是否有 ContractConfigurator 报错。
  - 查看汉化是否生效: 任一任务包合同标题应为中文。

六、回滚
  删除覆盖进去的文件并重装原版任务包即可；本补丁不修改存档。
  （仓库/安装目录里保留了 *.orig 备份，可对照还原单个文件。）
""" % ver


if __name__ == "__main__":
    sys.exit(main())
