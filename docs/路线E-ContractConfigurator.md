# 路线 E：ContractConfigurator 任务包

> 本文是 `KSP模组汉化规范.md` 的补充章节，对应「一、四条汉化路线与选型」中的**第五条路线**。
> 适用对象：由 ContractConfigurator（CC）驱动的自定义任务包。
> 验证版本：CC 2.14.0 / KSP 1.12.5

---

## E.1 路线定位

| 路线 | 改动对象 | 是否需要编译 | 是否需要覆盖上游 | 语言可逆 | 风险 |
|---|---|---|---|---|---|
| **E CC 任务包** | 任务包 cfg 的文本字段 + 词典 | 否 | **是**（cfg） | 是 | 中 |

与已有路线的关系：

- **不是路线 B**：B 是部件 cfg，字段由 KSP 的 `#LOC` 机制解析；CC 任务包的字段**完全不经过 `#LOC`**。
- **不是路线 A**：A 只需新增词典；E 必须改 cfg（把英文字面量换成 `Format()` 表达式）。
- **不需要路线 C/D**：CC 是现成框架，任务包是纯数据，无需碰 DLL。

---

## E.2 为什么 `#LOC_` 完全失效

这是本路线最关键的认知。**五段链路全无本地化。**

### 证据 1：`ConfiguredContract`

```csharp
// ConfiguredContract.cs:12921
public string Title => title;
```

裸返回字段，没有 `Localizer.Format`。

### 证据 2：字段从 cfg 读入后直接赋值

```csharp
// ContractType.cs:13009-13012  Parse
flag &= ConfigNodeUtil.ParseValue(configNode, "title", (Action<string>)((string x) =>
{
    title = x;
}), (IContractConfiguratorFactory)this, (string)null);
```

注意：这里走 `ParseValue`，所以 `Format()` 表达式**会被求值**——这正是本路线可行的基础。
但求值结果直接赋给 `title` 字段，`Title` 属性再裸返回它，全程不经过 `Localizer`。

### 证据 3：界面直接使用

```csharp
// ContractType.cs:17468  MissionControlText
text3 = string.IsNullOrEmpty(dataValue.Value.title)
    ? Localizer.Format("#cc.mcui.req.keyValue", new string[1] { key })
    : dataValue.Value.title;
```

### 结论

`title = #LOC_xxx` 会让玩家看到字面量 `#LOC_xxx`。

**必须改用 `Format()` 表达式。**

---

## E.3 唯一入口：`Format()` 全局函数

```csharp
// StringExpressionParser.cs:49
RegisterGlobalFunction(new Function<string, List<string>, string>(
    "Format", (fmt, vals) => Localizer.Format(fmt, vals.ToArray())));
```

### 硬性要求：必须双参数

```cfg
# ✅ 有参数
title = Format("#cp.RAD.RAD_Atmo.title", [@targetBody])

# ✅ 无参数（必须带空数组）
title = Format("#cp.RAD.RAD_Atmo.genericTitle", [])

# ❌ 单参数 → 解析失败
title = Format("#cp.RAD.RAD_Atmo.genericTitle")
```

`Format` 注册为 `Function<string, List<string>, string>`，两个输入一个输出，少一个参数表达式解析器直接报错。

---

## E.4 字段支持矩阵

全部经反编译源码 + 游戏实测确认。

| 字段 | 支持 | 参数 | 依据 |
|---|---|---|---|
| `CONTRACT_TYPE.title` | ✅ | 可带 | 实测 |
| `CONTRACT_TYPE.description` | ✅ | 可带 | 实测 |
| `CONTRACT_TYPE.synopsis` | ✅ | 可带 | 实测 |
| `CONTRACT_TYPE.completedMessage` | ✅ | 可带 | 实测 |
| `genericTitle` | ✅ | **零参数** | 实测，需确定性 |
| `genericDescription` | ✅ | **零参数** | 实测，需确定性 |
| `REQUIREMENT.title` | ✅ | 可带 | 实测 |
| `PARAMETER.title` | ✅ | 可带 | `ParameterFactory.cs:8872` |
| `CONTRACT_TYPE.notes` | ✅ | 可带 | `ContractType.cs:13013` |
| `Duration.preWaitText` | ✅ | 可带 | `DurationFactory.cs:7411` |
| `Duration.waitingText` | ✅ | 可带 | `DurationFactory.cs:7414` |
| `Duration.completionText` | ✅ | 可带 | `DurationFactory.cs:7417` |
| `DATA.title` | ✅ | **只能零参数** | `ContractType.cs:17468` |
| `CONTRACT_GROUP.displayName` | ✅ | 可带 | 实测 |
| `DIALOG_BOX.title` | ✅ | 可带 | `DialogBox.cs:840` |
| `DIALOG_BOX.TEXT.text` | ✅ | 可带 | `parser.ExecuteExpression` |
| `AGENT.title` / `description` | ❌ | — | KSP 原生类，CC 的 Harmony patch 不覆盖 |
| `WAYPOINT.name` | ❌ | — | `WaypointGenerator.cs:39969` 裸 `GetValue` |
| `CONTRACT_GROUP.tip` | ❌ | — | 死字段，从未被读取 |
| `agent` | ❌ | — | 主键，改中文会导致合约找不到机构 |

### `AGENT` 必须直接写中文

```cfg
AGENT
{
    name = Research Advancement Division     // 主键，保持英文
    title = 研究发展部                        // 直接写中文，不要 Format()
    description = 研究发展部负责……
}
```

`Agent` 是 KSP 原生 `Agent` 类，CC 无法拦截其显示路径。写 `Format(...)` 会显示字面量。

### `WAYPOINT.name` 绝对不能改

```csharp
// WaypointGenerator.cs:39969  OnLoad
wpData.waypoint.name = val.GetValue("name");    // ← 裸 GetValue
```

对比同一方法里的其他字段：

```csharp
wpData.parameter = ConfigNodeUtil.ParseValue(val, "parameter", new List<string>());  // 走 ParseValue
wpData.count     = ConfigNodeUtil.ParseValue(val, "count", 1);
wpData.waypoint.name = val.GetValue("name");    // ← 只有它走裸 GetValue
```

**`Format()` 不会被求值**，玩家会看到 `Format("#cp...", [])` 这串字符。

---

## E.5 五类陷阱

### 陷阱 1：译文含半角花括号

CC 的词典用 Lingoona 语法，`{` `}` 是特殊字符。

```cfg
# ❌ 会导致解析异常
#cp.xxx.title = 进入 {轨道}

# ✅ 用全角
#cp.xxx.title = 进入 ｢轨道｣
```

### 陷阱 2：`DATA.title` 带 `@变量`

```csharp
// DataNode.cs:358  ParseDataNodes
ConfigNodeUtil.SetCurrentDataNode(null);       // ← 关键：解析 title 前置 null
flag &= ConfigNodeUtil.ParseValue(val, "title", (string x) => { title = x; }, obj, "");
```

`ParseValue` 内部走 `allowExpression: true`，所以 `Format()` **有效**；但 `currentDataNode = null` 导致 `@变量` **无法解析**，抛 `Cannot get value for @xxx`。

```cfg
# ❌ 抛异常
DATA { title = Format("#cp.xxx", [@targetBody]) }

# ✅ 只能零参数
DATA { title = Format("#cp.xxx", []) }
```

### 陷阱 3：`REQUIREMENT` 引用上层变量写 `@var`

`REQUIREMENT` 有独立的 data 作用域。引用 `CONTRACT_TYPE` 层的变量必须加 `/`。

```cfg
# ❌ 找不到
REQUIREMENT { title = Format("#cp.xxx", [@targetBody]) }

# ✅ 跨层级
REQUIREMENT { title = Format("#cp.xxx", [@/targetBody]) }
```

### 陷阱 4：空参数键的词典含占位符

```cfg
title = Format("#cp.xxx.genericTitle", [])
```

若词典写 `#cp.xxx.genericTitle = 前往 <<1>>`，玩家会看到字面量 `<<1>>`。

**规则**：`Format("#key", [])` 的词典值**禁止**含 `<<n>>`。

### 陷阱 5：`genericTitle` 必须是确定性的

`genericTitle` 用于「未生成时的合约列表预览」，此时没有具体变量值。

```cfg
# ❌ 含 @，违反确定性检查
genericTitle = Bring tourists to low @targetBody orbit

# ✅ 走 Format，参数用字面量
genericTitle = Format("#cp.Tourism.LowOrbit.genericTitle", [@targetBody])
```

---

## E.6 与 ModuleManager 的冲突（最隐蔽的坑）

### 现象

把 `DATA.title` 从英文改成 `Format()` 后，某个 MM 补丁**永久失效**，且没有任何报错。

### 机制

MM 的 `HAS[#title[...]]` 选择器读的是**文件原始字符串**，不是求值结果。

```cfg
// Patches/CareerEvolution-Fixes.cfg:56
@DATA:HAS[#title[Find?Moons]]
{
    @Moons ^= :$:.Where(cb => cb.Name() != "WH3141A")
}
```

`?` 是 MM 的通配符（匹配任意单字符）。

改造前：`title = Find Moons` → 选择器命中 → 补丁生效
改造后：`title = Format("#cp.CE.data.findMoons", [])` → 选择器**永不命中** → 补丁失效

### 后果

Kcalbeloh 星系装了两个天体都叫 "Moons" 的情况时，虫洞天体 `WH3141A` 会留在目标列表里，着陆合约无法完成——**玩家卡死，且日志无任何线索**。

### 处置规则

**凡是值含 `Find` 字样的 `DATA.title`，必须保持英文原文。**

排查命令：

```bash
# 找出所有依赖 title 的选择器
grep -rn "HAS\[#title" --include="*.cfg" GameData/
```

本项目实际情况：

| 补丁 | 选择器 | 涉及包 |
|---|---|---|
| `CareerEvolution-Fixes.cfg:56` | `HAS[#title[Find?Moons]]` | 06、08、12、GPP |
| `CareerEvolution-Fixes.cfg:64` | `HAS[#title[Find?Moons]]` | 同上 |
| `CareerEvolution-MPE-compatibility.cfg:10` | `HAS[#title[Planets]]` | MPE |
| `CareerEvolution-MPE-compatibility.cfg`（18 处） | `-DATA:HAS[#title[*]]` | 删除操作，不依赖具体值 |

**结论**：267 处 `Find` 系列 title 保留英文。

---

## E.7 `DATA.title` 的可见性判断

**多数 `DATA.title` 玩家根本看不到。** 改造前先判断是否值得做。

### 显示条件（四个必须同时满足）

```csharp
// ContractType.cs:17468  MissionControlText
if (dataValue.Value.required && !contractType.dataNode.IsDeterministic(key)
    && !dataValue.Value.hidden && !dataValue.Value.IsIgnoredType())
```

| 条件 | 含义 |
|---|---|
| `requiredValue = true` | 该变量是必需的 |
| `!IsDeterministic(key)` | **非确定性**（值含 `@` 引用、`Random()` 等） |
| `hidden != true` | 未标记隐藏 |
| `!IsIgnoredType()` | 非值类型 |

### `IsIgnoredType()`

```csharp
// 10951 行
return type.IsValueType;
```

即 `int` / `float` / `bool` / `string` 等**不显示**，只有 `CelestialBody`、`Vessel`、`List<CelestialBody>` 等引用类型才显示。

### 判断脚本

```python
VT = {'int','double','float','bool','long','short','byte','decimal'}
# 满足显示条件 =
#   requiredValue != false
#   and hidden != true
#   and type not in VT
#   and (块内含 '@' 或 'Random(' 或 'NextUnreached')
```

本项目实测：495 个 `DATA.title`，仅 215 个满足条件。

---

## E.8 词典组织

### 位置

放在包自己的 `Localization/` 下：

```
GameData/ContractPacks/RAD/
├── RAD_Atmo.cfg
└── Localization/
    └── zh-cn.cfg
```

### 格式：必须双语

```cfg
Localization
{
    en-us
    {
        #cp.RAD.RAD_Atmo.title = Investigate <<1>>
    }
    zh-cn
    {
        #cp.RAD.RAD_Atmo.title = 调查 <<1>>
    }
}
```

**必须双语的原因**：玩家切换游戏语言时，`en-us` 块是英文回退。只写 `zh-cn` 会让英文玩家看到键名。

### 占位符

统一用 `<<n>>`（Lingoona 语法），从 `<<1>>` 开始。

```cfg
#cp.CE.common.param.apoapsis1500 = Enter an orbit with an apoapsis of at least <<1>> km
#cp.CE.common.param.apoapsis1500 = 进入远拱点至少 <<1>> 千米的轨道
```

`<<1>>` 可以重复引用：

```cfg
#cp.xxx.title = <<1>> 和 <<1>> 都到达 <<2>>
```

### 键名规范

```
#cp.<包名>.<合约名>.<字段>
#cp.<包名>.<合约名>.param.<参数名>
#cp.<包名>.<合约名>.req.<要求名>
#cp.<包名>.common.<通用项>
```

### 陷阱：重复键会静默覆盖

`GameData` 按**目录名字母序**加载，同名键**后者覆盖前者**。

**实际踩过的坑**：`zh-cn-gpp.cfg` 定义了 8 个 `#cp.CE.common.*` 键，与 `zh-cn-common.cfg` 同名。

GPP 词典在字母序上靠后（`CEContracts/Localization/` 内按文件名排序，`g` > `c`），加载时覆盖了通用词典 → **所有 CEContracts 合约的通用参数文案变成 GPP 专用措辞**。

**预防**：所有 `zh-cn-*.cfg` 两两求交集，确认无重复键。

---

## E.9 改造流程

### 第 1 步：摸底

```bash
# 统计所有文本字段
grep -rn "^[[:space:]]*\(title\|description\|synopsis\|completedMessage\|genericTitle\|genericDescription\|notes\|preWaitText\|waitingText\|completionText\)[[:space:]]*=" \
  --include="*.cfg" GameData/ContractPacks/ | wc -l
```

### 第 2 步：查 MM 依赖

**改造前必做**，否则会做出「改了反而坏」的汉化。

```bash
grep -rn "HAS\[#title\|HAS\[#name\|HAS\[#description" --include="*.cfg" GameData/
```

命中的字段一律保持英文。

### 第 3 步：分类改造

| 字段 | 改法 |
|---|---|
| `title` / `description` / `synopsis` / `completedMessage` | `Format("#key", [@args])` |
| `genericTitle` / `genericDescription` | `Format("#key", [])`，去掉所有 `@` |
| `REQUIREMENT.title` | `Format("#key", [@/args])` |
| `DATA.title` | `Format("#key", [])`，零参数；含 `Find` 的保留英文 |
| `notes` / `Duration.*` | `Format("#key", [@args])` |
| `AGENT.title` | **直接写中文** |
| `WAYPOINT.name` | **不动** |
| `agent` | **不动** |

### 第 4 步：写词典

每个包一个 `Localization/zh-cn.cfg`，双语。

### 第 5 步：校验

见 E.10。

---

## E.10 校验清单

| 检查 | 方法 | 通过标准 |
|---|---|---|
| 漏译 | 扫文本字段，判断是否 `Format()` 或含中文 | 0 |
| 键完整性 | 所有 `Format("#key")` 是否在词典定义 | 0 缺失 |
| 词典对称 | 每文件 en-us / zh-cn 键集相同 | 全部通过 |
| 占位符匹配 | `<<n>>` 数量 = 参数个数 | 全部匹配 |
| 空参数陷阱 | `Format("#key", [])` 的词典值无 `<<n>>` | 0 违规 |
| 花括号 | 每个文件 `{` 与 `}` 配平 | 0 差额 |
| BOM | 无 UTF-8 BOM | 全部通过 |
| 行数 | 与 `.orig` 对比 | 不变 |
| 重复键 | 所有 `zh-cn-*.cfg` 两两求交集 | 无交集 |

### 反向还原验证（最有效）

把 `Format("#key", [args])` 的 en-us 值还原回英文，与 `.orig` 逐字符比对。

能抓出正向检查抓不到的问题：

- 键名张冠李戴（A 的译文给了 B）
- 参数顺序错位
- 英文原文抄错

```python
# 伪代码
for 每处 Format("#key", [a1, a2]):
    en = dict[key]                       # 取 en-us 值
    restored = en.replace('<<1>>', a1).replace('<<2>>', a2)
    assert restored == orig_line, "不一致"
```

### 必须区分的三类假阳性

否则会大量误报：

1. `@/x` vs `@x` —— 作用域写法，语义等价
2. `.Print()` / `.ToLower()` 方法链 —— 格式差异
3. 单复数变量被译文省略（`@Tourism:tourists`）—— 中文无单复数，正确本地化

---

## E.11 游戏内验证

### 改 cfg 后必须重启游戏

KSP 只在启动时扫描 `GameData` 构建 `ConfigCache`。

`Alt+F10` 的 `Reload Contracts` **只重载合约，不重载词典**。

### 看求值结果

```
GameData/ContractConfigurator/log/<组>/<合约名>.log
```

看 `Data Nodes:` 段。

**`Configuration:` 段是原始 cfg 序列化，永远逐字保留 `@var`，不能作为求值依据。**

### 调试快捷键

| 键 | 作用 |
|---|---|
| `Alt+F10` | CC 调试窗口（`Reload Contracts`、`Force Contract Generation`、`Config Details After Expressions`） |
| `Alt+F12` | KSP 原生调试 → Contracts → Clear Current Contracts |

### 失败不会崩游戏

`Format()` 语法错误时，CC 会打日志并回退到原文字段。**可以先跑起来再逐个修。**

---

## E.12 改不了的部分

| 项 | 原因 | 处置 |
|---|---|---|
| `agent` 字段 | 是主键 | 保留英文 |
| `AGENT.title` 的 `Format()` | KSP 原生类 | 直接写中文 |
| `WAYPOINT.name` | 裸 `GetValue` | 保留英文 |
| `(TBD)` | `ContractConfigurator.cs:14597` 硬编码 | 接受 |
| 天体名 | 跨模组共享标识符 | 保留英文 |
| `CONTRACT_GROUP.tip` | 死字段 | 忽略 |

---

## E.13 工作量参考

本项目 8 个包，`Format()` 调用点与词典键：

| 包 | `Format()` | 唯一键 |
|---|---:|---:|
| CEContracts（主线） | 2190 | — |
| CEContracts（GPP 版） | 2068 | — |
| KerbinSpaceStation | 351 | 347 |
| AnomalySurveyor | 206 | 200 |
| Tourism | 126 | 126 |
| CC-CP-SCANSat | 112 | 101 |
| RemoteTech | 100 | 73 |
| RAD | 61 | 61 |
| ExplorationPlus | 146 | 73 |
| **合计** | **5230** | **2186** |

词典键数远少于调用点数，因为同一文本（如 "Network established"）在多个合约里复用同一键。

---

## E.14 术语

| 英文 | 译法 | 禁用 |
|---|---|---|
| Apoapsis | **远拱点** | 最远点、远地点 |
| Periapsis | 近拱点 | 近地点 |
| Eccentricity | 离心率 | 偏心率 |
| Contract | **合同** | 合约 |
| Vessel | **载具** | 飞行器 |
| **craft** | **飞行器** | — |
| **spacecraft / ship** | **飞船** | — |
| Rover | **漫游车** | 巡视器、探测车 |
| biome | **生态群系** | 生态群落 |
| flyby | 飞掠 | 飞越、掠过 |
| rendezvous | 交会 | 会合 |
| science | 科学点数 | 科学值 |

### `vessel` / `craft` / `spacecraft` 必须区分

| 英文 | 译法 | 说明 |
|---|---|---|
| vessel | 载具 | 泛指一切飞行中的物体 |
| craft | 飞行器 | 玩家造的 |
| spacecraft / ship | 飞船 | 特指航天器 |

**这是最容易出错的地方**——本项目曾把 119 处统一成「飞船」，后全部改回。

### Apoapsis 的取舍

KSP 官方 `#autoLOC_8003538` 作「最远点」，但本项目统一用「**远拱点**」，与「近拱点」构词对称。

官方在散文（`#autoLOC_6011135`）里也用「远拱点」，说明两个词都合法。

**取舍原则**：UI 术语应在**同一项目内**保持一致。官方「最远点 / 近拱点」本身不对称，跟着官方走会让玩家觉得别扭。

---

## E.15 最小可复用模板

### cfg 改造

```cfg
CONTRACT_TYPE
{
    name = MY_Pack_Contract01

    title = Format("#cp.MY.Pack_Contract01.title", [@targetBody])
    description = Format("#cp.MY.Pack_Contract01.description", [@targetBody])
    synopsis = Format("#cp.MY.Pack_Contract01.synopsis", [])
    completedMessage = Format("#cp.MY.Pack_Contract01.completedMessage", [])
    genericTitle = Format("#cp.MY.Pack_Contract01.genericTitle", [])
    genericDescription = Format("#cp.MY.Pack_Contract01.genericDescription", [])

    notes = Format("#cp.MY.Pack_Contract01.notes", [@targetBody])

    PARAMETER
    {
        name = Duration
        type = Duration
        duration = 2d
        preWaitText = Format("#cp.MY.common.duration.preWait", [])
        waitingText = Format("#cp.MY.common.duration.waiting", [])
        completionText = Format("#cp.MY.common.duration.done", [])
    }

    DATA
    {
        type = CelestialBody
        targetBody = @/targetBody
        title = Format("#cp.MY.Pack_Contract01.data.target", [])   # 零参数
    }
}

AGENT
{
    name = My Agency           # 主键，英文
    title = 我的机构            # 直接中文
}
```

### 词典

```cfg
Localization
{
    en-us
    {
        #cp.MY.Pack_Contract01.title = Investigate <<1>>
        #cp.MY.Pack_Contract01.description = Travel to <<1>> and conduct science.
        #cp.MY.Pack_Contract01.synopsis = We need data from <<1>>.
        #cp.MY.Pack_Contract01.completedMessage = Data received.
        #cp.MY.Pack_Contract01.genericTitle = Investigate a celestial body
        #cp.MY.Pack_Contract01.genericDescription = Travel to a body and conduct science.
        #cp.MY.Pack_Contract01.notes = Remember to bring a scientist.
        #cp.MY.Pack_Contract01.data.target = Target Body
        #cp.MY.common.duration.preWait = Testing time
        #cp.MY.common.duration.waiting = Performing tests
        #cp.MY.common.duration.done = Tests complete
    }
    zh-cn
    {
        #cp.MY.Pack_Contract01.title = 调查 <<1>>
        #cp.MY.Pack_Contract01.description = 前往 <<1>> 进行科学观测。
        #cp.MY.Pack_Contract01.synopsis = 我们需要来自 <<1>> 的数据。
        #cp.MY.Pack_Contract01.completedMessage = 数据已收到。
        #cp.MY.Pack_Contract01.genericTitle = 调查一个天体
        #cp.MY.Pack_Contract01.genericDescription = 前往某个天体进行科学观测。
        #cp.MY.Pack_Contract01.notes = 记得带上科学家。
        #cp.MY.Pack_Contract01.data.target = 目标天体
        #cp.MY.common.duration.preWait = 测试时间
        #cp.MY.common.duration.waiting = 正在进行测试
        #cp.MY.common.duration.done = 测试完成
    }
}
```
