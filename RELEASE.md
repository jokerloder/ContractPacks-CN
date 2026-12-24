# 发布说明（Release Notes）

本文件保存每次发布的正式说明。**每次发版都必须包含下方「发版必带清单」里的全部条目**，尤其是冲突声明——它是本项目的硬性注意事项。

---

## v1.0.0 — 2026-12-25

### 内容

8 个 KSP 任务包的简体中文汉化（ContractConfigurator 路线）：

| 任务包 | `Format()` 调用点 | 词典键 |
|---|---:|---:|
| CEContracts（主线 + GPP） | 4222 | 1149 |
| KerbinSpaceStation | 351 | 347 |
| AnomalySurveyor | 202 | 196 |
| ExplorationPlus | 73 | 73 |
| Tourism | 126 | 126 |
| CC-CP-SCANSat | 112 | 101 |
| RemoteTech | 100 | 55 |
| RAD | 61 | 61 |
| **合计** | **约 5230** | **2186** |

- 词典 22 个，en-us / zh-cn 双语，可随游戏语言切换。
- 附 ContractConfigurator 框架词典 `zh-cn.cfg`（397/401，缺 4 条框架键，见"已知限制"）。

### 安装

见 [`docs/安装说明.md`](docs/安装说明.md)。成品包：`dist/ContractPacks-CN-v1.0.0.zip`，解压覆盖到 `<KSP>/GameData`。

### ⚠️ 冲突声明（必读）

**若同时安装 `0000Tinygrox_CNPatches`（Chinese Mod Patches），其 ModuleManager 补丁会覆盖本补丁对以下任务包的合同文本：**

- `Tourism`：16/16 个合同
- `KerbinSpaceStation`（BasesandStations）：28/28 个合同
- `ExplorationPlus`：8/8 个合同
- `RAD`：仅组名（displayName / tip）

处理方式（二选一）：
- **以本补丁为准**：删除 `0000Tinygrox_CNPatches/ContractPacks` 下的 `Tourism`、`BasesAndStations`、`ExplorationPlus` 三个子目录。
- **以 Tinygrox 为准**：不安装本补丁的 `Tourism` / `KerbinSpaceStation` / `ExplorationPlus` 三个包；其余四个包与之不冲突。

不处理不会崩溃，但这三个包显示的是 Tinygrox 的译文，而非本补丁的。

### 已知限制

1. CC 框架词典缺 4 键（中文界面这几处显示英文键名）：
   `#cc.param.PartValidation.generic.moduleRoot`、`#cc.param.PartValidation.generic.moduleSub`、`#cc.param.TargetDestroyed.target`、`#cc.param.VesselParameterGroup.time`。
2. `genericTitle` / `genericDescription` 有 9 处带 `@` 参数（与项目自订"零参数"矩阵不一致，可能影响通用标题显示）。
3. RemoteTech 有 18 处 `Format()` 嵌套在三元表达式内，未进游戏实测。
4. `Find*` 系列 `DATA.title`（267 处）、`WAYPOINT.name`、`agent` 字段**刻意保留英文**（被选择器/主键引用）。
5. 32 个合同加载失败为 SCANsat 集成问题，**与汉化无关**。

### 校验

- 缺键 0、占位符错配 0、括号/`@` 残留 0。
- 反向还原 98.8% 逐字还原原文。
- 详见 `docs/复查报告-2026-12-25.md` 与 `dist/VERIFY.txt`。

### 回滚

覆盖文件 + 重装原版任务包；不改存档。

---

## 发版必带清单（模板）

> 每次新建 release 时，复制以下小节并逐条填写；缺任一条不得发布。

- [ ] 版本号与日期
- [ ] 覆盖的任务包与版本基线（对照 `docs/安装说明.md` 版本表）
- [ ] 变更内容（新增/修正/翻译调整）
- [ ] **冲突声明**：与 `0000Tinygrox_CNPatches` 的覆盖关系（原文照抄上方"冲突声明"段落，不可省略）
- [ ] 已知限制（缺键、未实测项、刻意保留英文项）
- [ ] 自检结果（`dist/VERIFY.txt`：缺键数 / 占位符错配数）
- [ ] 安装与回滚指引链接（`docs/安装说明.md`）
- [ ] 成品包路径与 sha256（见 `dist/manifest.json`）
