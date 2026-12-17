# ContractPacks 简体中文汉化

> KSP 1.12.x 自定义任务包汉化
> 目标：ContractConfigurator 任务包系列
> 状态：摸底完成，待开工

---

## 这是什么

KSP 的自定义任务由 **ContractConfigurator**（CC）驱动。任务包本身是 cfg 文件，
里面的 `title`、`description`、`synopsis` 等字段都是硬编码英文。

本仓库提供这些任务包的简体中文汉化。

---

## 覆盖范围

### 框架

| 组件 | 版本 | 汉化状态 |
|---|---|---|
| ContractConfigurator | 2.14.0 | **397/401**（缺 4 条） |

### 任务包

| 任务包 | 唯一文本 | 状态 |
|---|---:|---|
| RAD | 49 | ❌ 未汉化 |
| RemoteTech | 32 | ❌ 未汉化 |
| ExplorationPlus | 51 | ❌ 未汉化 |
| CC-CP-SCANSat | 75 | ❌ 未汉化 |
| Tourism | 104 | ❌ 未汉化 |
| AnomalySurveyor | 166 | ❌ 未汉化 |
| KerbinSpaceStation | 269 | ❌ 未汉化 |
| CEContracts | 606 | ❌ 未汉化 |
| **合计** | **1352** | — |

---

## 技术路线

ContractConfigurator 的任务包文本**不走 KSP 的 `#LOC` 机制**，这是关键差异。

### 为什么不能用 `#LOC_`

CC 的 `ConfiguredContract.GetTitle()` 直接返回 `title` 字段：

```csharp
protected override string GetTitle()
{
    return title;      // 没有经过 Localizer
}
```

所以 `title = #LOC_xxx` 会原样显示键名。

### 正确做法：`Format()` 表达式

CC 从 1.30.0 起提供 `Format()` 全局函数，它直接调用 `Localizer.Format`：

```csharp
// source/ContractConfigurator/ExpressionParser/Parsers/SimpleTypes/StringExpressionParser.cs
RegisterGlobalFunction(new Function<string, List<string>, string>(
    "Format", (fmt, vals) => Localizer.Format(fmt, vals.ToArray())));
```

所以任务包这样写：

```
CONTRACT_TYPE
{
    name = RAD_Atmo
    title = Format("#cp.RAD.RAD_Atmo.title", [@targetBody])
    description = Format("#cp.RAD.RAD_Atmo.description", [@targetBody])
}
```

词典（`Localization/zh-cn.cfg`）：

```
#cp.RAD.RAD_Atmo.title = 在 @targetBody 调查大气层
#cp.RAD.RAD_Atmo.description = ……
```

### 两种写法对比

| | 直接写英文 | `Format()` 方案 |
|---|---|---|
| 中文生效 | — | ✅ |
| 切回英文 | — | ✅ 改游戏语言即可 |
| 保留表达式 | — | ✅ 参数作 `<<1>>` 传入 |

---

## 仓库结构

```
ContractPacks-CN/
├── analysis/
│   ├── scan.py             扫描器（生成 keys.json）
│   ├── keys.json           键表（5400 条 / 1352 唯一）
│   ├── field_scan.py       按块类型统计
│   └── field_coverage.json 字段覆盖明细
├── backup/                 原文件备份（不入库）
├── patches/                改造后的 cfg
├── Localization/           词典
└── docs/                   文档
```

## 文档

| 文档 | 内容 |
|---|---|
| [`docs/任务包清单.md`](docs/任务包清单.md) | 8 个包的清单、主题、术语、推进顺序 |
| [`docs/字段覆盖范围.md`](docs/字段覆盖范围.md) | 5 种块的 title 语义、字段处理规则、待确认项 |
| [`docs/交接文档.md`](docs/交接文档.md) | 跨会话交接：进度、下一步、坑 |

## 工作量

| 指标 | 数值 |
|---|---:|
| 文本条目（出现次数） | 4939 |
| **唯一文本** | **1352** |
| 重复率 | 73% |

重复来自 `agent`（机构名）、`PARAMETER.title` 等在多个任务里复用。

CEContracts 一个包就占 606 条（45%）。

---

## 许可

- 各任务包许可见其原始目录
- 汉化部分：MIT

## 反馈

汉化问题请到 [Issues](https://github.com/jokerloder/ContractPacks-CN/issues) 反馈，
请附上 `KSP.log` 与截图。
