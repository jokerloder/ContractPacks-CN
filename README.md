# ContractPacks 简体中文汉化

> KSP 1.12.x 自定义任务包汉化
> 目标：ContractConfigurator 任务包系列
> 状态：**汉化完成**（5230 处 `Format()` 调用 / 2186 个词典键 / 22 个词典文件）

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

| 任务包 | `Format()` 调用 | 唯一键 | 状态 |
|---|---:|---:|---|
| CEContracts（主线） | 2190 | — | ✅ 完成 |
| CEContracts（GPP 版） | 2068 | — | ✅ 完成 |
| KerbinSpaceStation | 351 | 347 | ✅ 完成 |
| AnomalySurveyor | 206 | 200 | ✅ 完成 |
| Tourism | 126 | 126 | ✅ 完成 |
| CC-CP-SCANSat | 112 | 101 | ✅ 完成 |
| RemoteTech | 100 | 73 | ✅ 完成 |
| RAD | 61 | 61 | ✅ 完成 |
| ExplorationPlus | 146 | 73 | ✅ 完成 |
| **合计** | **5230** | **2186** | — |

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
| [`docs/术语表.md`](docs/术语表.md) | 统一译法（权威） |
| [`docs/字段支持矩阵.md`](docs/字段支持矩阵.md) | 哪些字段支持 `Format()`，依据源码行号 |
| [`docs/陷阱清单.md`](docs/陷阱清单.md) | 8 类坑位，含后果与规避 |
| [`docs/工作总结.md`](docs/工作总结.md) | 本次完整总结 |

## 工作量

| 指标 | 数值 |
|---|---:|
| `Format()` 调用点 | 5230 |
| **词典键** | **2186** |
| 词典文件 | 22 |
| 备份文件 | 234 |

词典键数少于调用点数，是因为同一文本（如「Network established」）在多个任务里复用同一个键。

### 刻意保留英文的部分

| 项 | 数量 | 原因 |
|---|---:|---|
| `Find` 系列 `DATA.title` | 267 | Kcalbeloh 兼容补丁用 `HAS[#title[Find?Moons]]` 选择器 |
| `WAYPOINT.name` | 54 | 走裸 `GetValue`，`Format()` 不被求值 |
| RAD `hidden=true` 的 `DATA.title` | 15 | 玩家看不到 |
| `agent` 字段 | 124 | 是主键，改中文会导致合约找不到机构 |
| 天体名 | 全部 | Moho/Eve/Duna/Jool 等 |

---

## 许可

- 各任务包许可见其原始目录
- 汉化部分：MIT

## 反馈

汉化问题请到 [Issues](https://github.com/jokerloder/ContractPacks-CN/issues) 反馈，
请附上 `KSP.log` 与截图。
