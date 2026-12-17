# -*- coding: utf-8 -*-
"""统计所有字段的覆盖范围，按块类型分类。

输出：
    各类块的 title 数量
    哪些玩家可见、哪些不显示
"""
import io
import json
import os
import re
import sys

sys.stdout.reconfigure(encoding='utf-8')

CP = r'D:\Kerbal Space Program\GameData\ContractPacks'
OUT = r'D:\KSPModCN\ContractPacks-CN\analysis\field_coverage.json'

BLOCKS = ('CONTRACT_TYPE', 'PARAMETER', 'REQUIREMENT', 'DATA', 'BEHAVIOUR')


def strip_comments(text):
    out = []
    for line in text.split('\n'):
        i = line.find('//')
        if i >= 0 and line[:i].count('"') % 2 == 0:
            line = line[:i]
        out.append(line)
    return '\n'.join(out)


def iter_blocks(raw, kind):
    """产出 (block_text, start_pos) 对。"""
    for m in re.finditer(r'\b' + kind + r'\s*\{', raw):
        i = m.end()
        d = 1
        while i < len(raw) and d > 0:
            if raw[i] == '{':
                d += 1
            elif raw[i] == '}':
                d -= 1
            i += 1
        yield raw[m.end():i - 1]


def get_field(blk, name):
    m = re.search(r'^\s*' + name + r'\s*=\s*(.+)$', blk, re.M)
    return m.group(1).strip() if m else None


def main():
    # 每类块的字段统计
    stats = {}
    # 明细：按包统计
    by_pack = {}

    for name in sorted(os.listdir(CP)):
        p = os.path.join(CP, name)
        files = []
        if os.path.isdir(p):
            for root, dirs, fs in os.walk(p):
                for f in sorted(fs):
                    if f.endswith('.cfg'):
                        files.append(os.path.join(root, f))
            pack = name
        elif name.startswith('ExplorationPlus') and name.endswith('.cfg'):
            files.append(p)
            pack = 'ExplorationPlus'
        else:
            continue

        pk = by_pack.setdefault(pack, {
            'CONTRACT_TYPE.title': 0, 'PARAMETER.title': 0,
            'REQUIREMENT.title': 0,
            'DATA.title_visible': 0, 'DATA.title_hidden': 0,
            'other': 0,
        })

        for fp in files:
            try:
                raw = io.open(fp, encoding='utf-8-sig', errors='ignore').read()
            except OSError:
                continue
            raw = strip_comments(raw)

            for kind in BLOCKS:
                for blk in iter_blocks(raw, kind):
                    t = get_field(blk, 'title')
                    if not t:
                        continue
                    key = f'{kind}.title'
                    stats[key] = stats.get(key, 0) + 1
                    if kind == 'DATA':
                        h = get_field(blk, 'hidden')
                        if h and h.lower() == 'true':
                            pk['DATA.title_hidden'] += 1
                        else:
                            pk['DATA.title_visible'] += 1
                    elif kind in ('CONTRACT_TYPE', 'PARAMETER', 'REQUIREMENT'):
                        pk[f'{kind}.title'] += 1
                    else:
                        pk['other'] += 1

            # 其他字段
            for fld in ('description', 'synopsis', 'completedMessage',
                        'genericTitle', 'genericDescription', 'agent', 'text'):
                n = len(re.findall(r'^\s*' + fld + r'\s*=', raw, re.M))
                if n:
                    stats[fld] = stats.get(fld, 0) + n

    print('=== 按块类型统计 title ===')
    for k in sorted(stats):
        print(f'  {k:<24} {stats[k]:>5}')

    print()
    print('=== 按任务包统计 ===')
    hdr = f'{"包":<20} {"CT":>5} {"PARAM":>6} {"REQ":>5} {"DATA可见":>9} {"DATA隐藏":>9}'
    print(hdr)
    print('-' * 60)
    tot = {'CONTRACT_TYPE.title': 0, 'PARAMETER.title': 0, 'REQUIREMENT.title': 0,
           'DATA.title_visible': 0, 'DATA.title_hidden': 0}
    for pack in sorted(by_pack):
        v = by_pack[pack]
        for k in tot:
            tot[k] += v[k]
        print(f'{pack:<20} {v["CONTRACT_TYPE.title"]:>5} {v["PARAMETER.title"]:>6} '
              f'{v["REQUIREMENT.title"]:>5} {v["DATA.title_visible"]:>9} '
              f'{v["DATA.title_hidden"]:>9}')
    print('-' * 60)
    print(f'{"合计":<20} {tot["CONTRACT_TYPE.title"]:>5} {tot["PARAMETER.title"]:>6} '
          f'{tot["REQUIREMENT.title"]:>5} {tot["DATA.title_visible"]:>9} '
          f'{tot["DATA.title_hidden"]:>9}')

    data = {'stats': stats, 'by_pack': by_pack, 'totals': tot}
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    with io.open(OUT, 'w', encoding='utf-8', newline='\n') as fh:
        json.dump(data, fh, ensure_ascii=False, indent=1)
    print(f'\n明细: {OUT}')
    return 0


if __name__ == '__main__':
    sys.exit(main())
