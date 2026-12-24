# ContractPacks 简体中文汉化

> KSP 1.12.x 自定义任务包汉化
> 目标：ContractConfigurator 任务包系列
> 状态：**汉化完成**（5230 处 `Format()` 调用 / 2186 个词典键 / 22 个词典文件）

---

## ⚠️ 重要：与第三方汉化包的覆盖冲突

若你同时安装了 **Chinese Mod Patches（`0000Tinygrox_CNPatches`）**，它的 ModuleManager 补丁会在载入时**覆盖**本汉化对以下任务包的合同文本，导致这些包显示的不是本项目的译文：

| 任务包 | 被覆盖合同 |
|---|---:|
| Tourism | 16 / 16 |
| KerbinSpaceStation（BasesandStations） | 28 / 28 |
| ExplorationPlus | 8 / 8 |
| RAD | 仅组名（displayName / tip） |

**处理（二选一）**：

- **以本汉化为准** → 删除 `0000Tinygrox_CNPatches/ContractPacks/` 下的 `Tourism`、`BasesAndStations`、`ExplorationPlus` 三个子目录；
- **以 Tinygrox 为准** → 不安装本汉化的 `Tourism` / `KerbinSpaceStation` / `ExplorationPlus`，其余四个包与之不冲突，可共存。

不处理不会导致崩溃，但这三个包会是 Tinygrox 的译文。详见 [安装说明](docs/安装说明.md) 与 [发布说明](RELEASE.md)。

---

## 安装（三步）

1. 先装原版任务包（版本基线见 [安装说明](docs/安装说明.md)）+ ContractConfigurator **2.14.0**。
2. 解压 `dist/ContractPacks-CN-v1.0.0.zip`，把其中 `GameData` 覆盖到 `<KSP>/GameData`。
3. 游戏语言设为 **简体中文（zh-cn）**；切回 English 即英文。

> 也可直接从仓库的 [`patches/GameData`](patches/GameData) 取覆盖文件（内容与成品包一致）。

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

> 注：各包数字为编写时统计，复查实测略有出入；总计 **5230 调用点 / 2186 键** 已复核一致（见 [复查报告](docs/复查报告-2026-12-25.md)）。

---

## 技术路线

ContractConfigurator 的任务包文本**不走 KSP 的部件本地化流程**，需要用 `Format()` 表达式或 `#` 词典键。

> ✅ 已复核（2026-12-25）：A/B 爬取 319 个合同类型的 CC 调试转储，**`#LOC_` / `#cp` 值全部被解析为中文、0 条未解析**（含 ScanSatOfficial、ResearchBodies 等第三方包旁证）。因此「`#LOC_` 完全失效」表述不成立；`Format()` 是可控主方案，但并非唯一解。详见 [A/B 对照](docs/A-B对照-#LOC-vs-Format.md)。

### 为什么 `Format()` 是主方案

CC 的 `ConfiguredContract.GetTitle()` 直接返回 `title` 字段（不再二次 `Localizer`）：

```csharp
protected override string GetTitle()
{
    return title;      // 没有经过 Localizer
}
```

所以 `title` 里放的**必须已经是可显示的文本**。`Format()` 在字段解析阶段就把词典值取出来填好，因此可靠、可控（键集中、易校验）。

> 注：`#` 值（`#LOC_` / `#cp`）在载入阶段也会被解析（见上方 A/B 复核），所以 `title = #LOC_xxx` 在键存在时同样能显示中文；「完全失效」的旧说法不成立。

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
├── patches/
│   └── GameData/           覆盖式汉化文件（171 个：任务包 cfg + 词典 + CC zh-cn.cfg）
├── dist/
│   ├── ContractPacks-CN-v1.0.0.zip   成品包（解压覆盖 GameData）
│   ├── manifest.json                 逐文件 sha256 清单
│   └── VERIFY.txt                    打包自检结果
├── scripts/
│   └── build_package.py    从 GameData 生成 patches/ 与 dist/ 成品
├── analysis/               扫描与统计脚本（keys.json / field_*.py）
├── backup/                 原文件备份（不入库）
├── docs/                   文档（含安装说明、复查报告、路线E 等）
├── RELEASE.md              发布说明（每次发版必带冲突声明）
└── README.md
```

> 生成成品：`python scripts/build_package.py`（只读 `<KSP>/GameData`，产物写入 `patches/` 与 `dist/`）。

## 文档

| 文档 | 内容 |
|---|---|
| [`docs/安装说明.md`](docs/安装说明.md) | 前置版本、安装/冲突/排错/回滚 |
| [`docs/复查报告-2026-12-25.md`](docs/复查报告-2026-12-25.md) | 只读复查：完整性核验、覆盖冲突、缺陷清单 |
| [`docs/A-B对照-#LOC-vs-Format.md`](docs/A-B对照-#LOC-vs-Format.md) | `#LOC` 与 `Format()` 的 A/B 爬取结论 |
| [`docs/任务包清单.md`](docs/任务包清单.md) | 8 个包的清单、主题、术语、推进顺序 |
| [`docs/字段覆盖范围.md`](docs/字段覆盖范围.md) | 5 种块的 title 语义、字段处理规则、待确认项 |
| [`docs/术语表.md`](docs/术语表.md) | 统一译法（权威） |
| [`docs/路线E-ContractConfigurator.md`](docs/路线E-ContractConfigurator.md) | 路线 E 补充章节（字段矩阵、陷阱、示例） |
| [`docs/工作总结.md`](docs/工作总结.md) | 本次完整总结（含字段支持矩阵、八类陷阱） |
| [`RELEASE.md`](RELEASE.md) | 发布说明与发版必带清单 |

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
