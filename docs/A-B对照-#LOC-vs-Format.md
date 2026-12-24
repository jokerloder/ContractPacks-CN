# A/B 对照：#LOC 键 vs Format() 表达式

> 目的：验证「ContractConfigurator 任务包文本**不走** `#LOC` 机制、`#LOC_` 完全失效」这一论断是否成立。
> 方法：**不启动游戏**，爬取 `GameData\ContractConfigurator\log` 下已有的 319 份 CC 调试转储（来自 2026-12-25 01:12 的一次真实启动）。
> 脚本：[`scripts/crawl_ab.py`](../scripts/crawl_ab.py)
> 结果：**`#` 值（`#LOC_` / `#cp`）全部被解析为中文，0 条未解析；"完全失效"不成立。**

---

## 一、对照组定义

| 组 | 写法 | 谁在用 |
|---|---|---|
| **A** | `title = #LOC_xxx`（`#` 键） | 第三方 `0000Tinygrox_CNPatches`；ResearchBodies、ScanSatOfficial 等 |
| **B** | `title = Format("#cp....", [...])`（表达式） | 本项目 ContractPacks-CN |

CC 的调试转储记录的是「MM 打完补丁、CC 解析之前的原始 ConfigNode」（`ContractType.cs:508` `config = configNode.ToString()`），因此能如实反映每个字段**落盘到 CC 手里时的样子**。

分类规则：
- `resolved_text`：已是中文 → 说明 `#` 值在**载入阶段被解析**。
- `format_expr`：仍是 `Format("...", [...])` 原文 → 表达式在字段解析时求值、不回写节点（预期）。
- `loc_key_raw`：仍是 `#LOC_`/`#cp` 字面量 → `#` 值未解析（异常，正常应为 0）。

---

## 二、结果

扫描 319 个合同类型：

| 字段 | resolved_text（# 值已解析为中文） | format_expr（保留 Format 表达式） | loc_key_raw（未解析） | other |
|---|---:|---:|---:|---:|
| title | **100** | 212 | **0** | 7 |
| description | 55 | 202 | **0** | 17 |
| synopsis | 100 | 211 | **0** | 8 |

按包看 `title`：

| 包 | 类别 |
|---|---|
| BasesandStations（=KerbinSpaceStation） | resolved_text 27（经 Tinygrox 补丁，`#LOC`） |
| Tourism | resolved_text 16（经 Tinygrox 补丁，`#LOC`） |
| ExplorationPlus | resolved_text 8（经 Tinygrox 补丁，`#LOC`） |
| **ScanSatOfficial** | resolved_text 45（第三方，`#LOC`） |
| **ResearchBodies** | resolved_text 4（第三方，`#LOC`） |
| CareerEvolution（=CEContracts） | format_expr 155（本项目） |
| AnomalySurveyor | format_expr 22（本项目） |
| RemoteTech | format_expr 16（本项目） |
| CCCP-SCANsat | format_expr 12（本项目） |
| RAD | format_expr 7（本项目） |
| ReStrategia | other 7（无文本字段，忽略） |

**未解析 `#` 键：0 条**（`loc_key_raw` 全为 0）。

---

## 三、结论

1. **`#LOC_` / `#` 值是可用的。** 259 处 `title/description/synopsis`（title 100 处）在真实启动中被解析成中文，且**没有任何一处残留 `#LOC_` 字面量**。因此 README/规范里「`#LOC_` 完全失效」的表述**过强、不成立**。
2. **旁证更强**：`ScanSatOfficial`（45）、`ResearchBodies`（4）是**与本项目无关的第三方任务包**，它们用 `#LOC` 写法则同样解析成功——说明这是 CC/KSP 的通用行为，不是本项目特有的。
3. **本项目 `Format()` 方案本身仍有效，但并非唯一解。** 212 处 `Format(...)` 在原始节点里保持原样，是因为表达式在**字段解析时**求值、不回写节点（源码：`ContractType.cs:247` 的 `ParseValue<string>(...,"title",x=>title=x,this)`；`ConfiguredStringExpressionParser` 求值；`ConfiguredContract.GetTitle()=>title`）。这属于预期，不能据此判定失效。
4. **这正好解释了覆盖冲突**：Tinygrox 用 `#LOC` 的 MM 补丁会把本项目的 `Format(...)` 行整个替换掉，替换后的 `#LOC` 值又能被正常解析，所以玩家看到的是 Tinygrox 的译文——本项目在这 3 个包上被"正确地覆盖"了，而非出现乱码。

---

## 四、局限

- 调试转储反映的是**载入后的原始节点**，不能直接观测"运行期 `Format()` 渲染出的最终字符串"；要证明 `Format()` 运行期表现，仍需进游戏看 Mission Control（或加运行时探针）。
- 但本轮 A/B 要回答的核心问题——「`#LOC` 到底解析不解析」——已由 259 处解析成功 + 0 处残留**判定为：解析**。

---

## 五、对文档的修正建议

1. 把 README/《KSP模组汉化规范》路线 E 中的「`#LOC_` 完全失效」改为：**「任务包文本不会走 KSP 的部件本地化流程；`#` 值在载入阶段会被解析，但若键不存在/格式不对则不生效；`Format()` 是官方推荐且可控的写法」**。
2. 保留 `Format()` 作为主方案（键集中、可控、易校验），但不再断言 `#LOC` 不可用——否则会把后来者引向"必须全量改 cfg"的唯一解。
3. 若追求省事，可评估「词典 + MM 补丁（`#LOC`）」路线作为替代，与 `Format()` 二选一或混用。
