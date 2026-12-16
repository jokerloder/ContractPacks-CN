# -*- coding: utf-8 -*-
"""扫描 ContractPacks 全部待译文本，生成键表。

输出 analysis/keys.json：
    {包名: [{key, field, file, en, params}, ...]}

字段说明：
    key    - 建议的本地化键（#cp.<Pack>.<Type>.<field>）
    field  - 原字段名
    file   - 来源文件（相对 ContractPacks）
    en     - 英文原文
    params - 原文里的表达式参数（@xxx），翻译时保留
"""
import io
import json
import os
import re
import sys

sys.stdout.reconfigure(encoding='utf-8')

CP = r'D:\Kerbal Space Program\GameData\ContractPacks'
OUT = r'D:\KSPModCN\ContractPacks-CN\analysis'

# 玩家可见字段
VISIBLE = {
    'title', 'description', 'synopsis', 'completedMessage',
    'genericTitle', 'genericDescription', 'agent', 'text',
    'declineMessage', 'failedMessage',
}
# 明确不是文本（内部标识符）
NOT_TEXT = {'name', 'type', 'contractType', 'targetBody', 'group'}


def strip_comments(text):
    out = []
    for line in text.split('\n'):
        i = line.find('//')
        if i >= 0 and line[:i].count('"') % 2 == 0:
            line = line[:i]
        out.append(line)
    return '\n'.join(out)


def is_text(val):
    v = val.strip()
    if not v or v.startswith('#') or v.startswith('@') or v.startswith('$'):
        return False
    if v[0] in '{}[]()':
        return False
    if re.fullmatch(r'[\d.\-+eE]+|true|false|True|False', v):
        return False
    if re.fullmatch(r'[A-Za-z_][A-Za-z0-9_.]*', v):
        return len(v) > 2 and not v.islower()
    return True


def find_params(val):
    """提取表达式参数，翻译时需原样保留。"""
    return re.findall(r'@[\w/.]+(?::[\w]+)?(?:\(\))?', val)


def scan_file(fp, pack):
    """返回该文件的条目列表。"""
    items = []
    try:
        raw = io.open(fp, encoding='utf-8-sig', errors='ignore').read()
    except OSError:
        return items
    text = strip_comments(raw)
    rel = os.path.relpath(fp, CP).replace('\\', '/')

    # 找 CONTRACT_TYPE 的 name 作为键前缀
    cur_type = None
    lines = text.split('\n')
    depth = 0
    type_stack = []       # [(depth, type_name)]
    for line in lines:
        s = line.strip()
        # 进入 CONTRACT_TYPE / PARAMETER / REQUIREMENT / DATA
        if re.match(r'^(CONTRACT_TYPE|PARAMETER|REQUIREMENT|DATA|BEHAVIOUR)\s*$', s):
            type_stack.append([depth, s, None])
            continue
        if s == '{':
            depth += 1
            continue
        if s == '}':
            if type_stack and type_stack[-1][0] == depth - 1:
                type_stack.pop()
            depth -= 1
            continue
        m = re.match(r'^name\s*=\s*(.+)$', s)
        if m and type_stack:
            type_stack[-1][2] = m.group(1).strip()

    # 简化：按块扫描字段
    cur_type = None
    for m in re.finditer(r'^\s*(\w+)\s*=\s*(.*)$', text, re.M):
        field, val = m.group(1), m.group(2)
        if field == 'name' and is_text(val) is False:
            # name 是标识符，作为后续键前缀
            v = val.strip()
            if re.fullmatch(r'[A-Za-z0-9_\-]+', v):
                cur_type = v
            continue
        if field not in VISIBLE:
            continue
        if not is_text(val):
            continue
        items.append({
            'field': field,
            'type': cur_type or pack,
            'file': rel,
            'en': val.strip(),
            'params': find_params(val),
        })
    return items


def main():
    os.makedirs(OUT, exist_ok=True)
    result = {}

    for name in sorted(os.listdir(CP)):
        p = os.path.join(CP, name)
        items = []
        if os.path.isdir(p):
            for root, dirs, files in os.walk(p):
                for f in sorted(files):
                    if f.endswith('.cfg'):
                        items.extend(scan_file(os.path.join(root, f), name))
        elif name.startswith('ExplorationPlus') and name.endswith('.cfg'):
            items.extend(scan_file(p, 'ExplorationPlus'))
        if items:
            result.setdefault(name if os.path.isdir(p) else 'ExplorationPlus', [])
            result[name if os.path.isdir(p) else 'ExplorationPlus'].extend(items)

    # 生成键名 + 去重
    for pack, items in result.items():
        seen = {}
        for it in items:
            t = re.sub(r'[^A-Za-z0-9_]', '', it['type'] or 'Misc')
            k = f"#cp.{pack}.{t}.{it['field']}"
            n = seen.get(k, 0) + 1
            seen[k] = n
            it['key'] = k if n == 1 else f'{k}_{n}'

    # 统计
    print(f'{"包":<22} {"条目":>5} {"唯一键":>6} {"唯一文本":>7}')
    print('-' * 46)
    tot = totk = totu = 0
    for pack in sorted(result):
        items = result[pack]
        keys = len(set(i['key'] for i in items))
        texts = len(set(i['en'] for i in items))
        tot += len(items); totk += keys; totu += texts
        print(f'{pack:<22} {len(items):>5} {keys:>6} {texts:>7}')
    print('-' * 46)
    print(f'{"合计":<22} {tot:>5} {totk:>6} {totu:>7}')

    out = os.path.join(OUT, 'keys.json')
    with io.open(out, 'w', encoding='utf-8', newline='\n') as fh:
        json.dump(result, fh, ensure_ascii=False, indent=1)
    print(f'\n键表: {out}')
    return 0


if __name__ == '__main__':
    sys.exit(main())
