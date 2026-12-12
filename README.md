# Vulkan 渲染专家技能

[English](README_EN.md) | 中文

![Vulkan 渲染专家技能介绍图](assets/vulkan-rendering-expert-banner.png)

这是一个 Vulkan 渲染工程专家技能包。它不是 Vulkan 入门教程，而是为真实渲染工程任务准备的运行时知识库：用于在处理 Vulkan 设计、实现、调试、优化和验证问题时，按工程链路组织判断、引用规则、API 细节、调试路径和回归验证。

## v1.0.22 开发候选

本版为 v1.0.22 R2 最终整改的开发候选，状态为 `candidate-blocked`：知识一致性、测量证据判据与案例证据标注已收敛，但发布门槛尚未满足——物理 Android 真机验证、Live 专家行为验收与可移交证据归档仍未关闭，不得宣称正式发布。见[开发候选入口](references/07_integration_pack/README.md#v22-current-candidate)；任务结算与证据状态在配对 Tests 仓库维护。

## v1.0.21 历史开发候选

该版推进项目档案复用、运行事件关联和定向重验，状态为 `candidate-blocked`，其固定候选与回执保留原身份。见[历史候选入口](references/07_integration_pack/README.md#v21-current-candidate)。

## v1.0.20 固定候选

首批修订对齐 acquire/submit、普通 descriptor 更新与旧命令状态，以及旧 swapchain 代际的提交与呈现退休。当前仍为 `candidate-blocked`；没有新的 Live、Android 或第二驱动通过证据。见[版本入口与范围](references/07_integration_pack/README.md#v20-current-candidate)。

## v1.0.17 候选历史

本轮完成范围冻结、可重现 Registry 审计工具和一批高风险合同修正。**尚未达到全域覆盖目标**：稳定扩展逐项 L1/L2 语义审查、最终真实 Live 与实际宿主验收仍未关闭。导航和门禁见 [覆盖边界](references/07_integration_pack/README.md#vulkan-coverage-scope)；执行证据与精确配对版本在 tests 仓库。1.4.368 清单登记、静态通过或软件 Vulkan 结果都不能单独证明全能力完成。

## 适用场景

- 设计 Vulkan 渲染管线、Render Pass、Dynamic Rendering、Render Graph 或 RHI 抽象。
- 实现或修改 Descriptor、Pipeline、Command Buffer、Buffer/Image、Swapchain、同步和资源生命周期代码。
- 排查黑屏、闪烁、崩溃、GPU hang、device lost、Validation Error、image layout、descriptor binding 等问题。
- 分析移动端 Vulkan 性能瓶颈，包括 bandwidth、fullscreen pass、barrier、descriptor 更新和 pipeline 创建卡顿。
- 处理 Android Vulkan 的 `ANativeWindow`、Surface 生命周期、pause/resume、横竖屏和 swapchain recreate。
- 在不确定 API 细节时，区分规范来源、经验判断和需要回查的内容。
- 分析真实 Vulkan / 图形引擎仓库，建立 `[CODE]` 源码证据、Architecture Map、源码级影响面和 coding-agent 实施计划。

## 技能结构

```text
.
├── SKILL.md                 # 技能入口，定义触发、加载顺序和输出规则
├── agents/                  # 可选的工具或平台集成配置
├── assets/                  # README 和发布页使用的图片资产
└── references/              # Vulkan 专家知识库，按任务渐进加载
```

`references/` 按职责拆分为 8 个模块：

| 模块 | 作用 |
|---|---|
| `00_expert_entry` | 角色、硬规则、任务分类、输出格式、调试/性能优先级 |
| `01_source_map_and_api_manual_strategy` | 来源等级、引用规则、API 卡片写作策略 |
| `02_core_mental_model` | Vulkan 对象链路、帧生命周期、资源生命周期、同步模型、引擎子系统架构与架构决策 |
| `03_api_manual` | API 卡片、生命周期索引、错误索引和 Vulkan API 细节 |
| `04_debug_playbooks` | 黑屏、闪烁、崩溃、Validation Error、同步和性能排查手册 |
| `05_workflows` | Renderer、Pass、Compute、Android 集成、资源管理和优化工作流 |
| `06_cases` | 工程案例（复盘与设计示例，证据范围见正文）、误判分析、根因、修复和经验抽象 |
| `07_integration_pack` | 模块依赖、任务路由、检索策略和 token 使用规则 |

## 核心能力

这个技能要求输出始终给出可执行的 Vulkan 路径，而不是停留在概念解释：

1. 先给结论和最高优先级判断。
2. 给出 Vulkan 对象链路、关键 API、资源状态、layout 或同步关系。
3. 标出 descriptor、pipeline、command buffer、image layout、lifetime、Android lifecycle 等高风险点。
4. 给出最小验证方式，例如 Validation Layer、RenderDoc、AGI、logcat、trace、counter 或 targeted assert。
5. 对不确定 API 细节明确要求回查 Vulkan Spec、Registry、官方示例或平台文档。

## v1.0.11：移动端能力扩展（2026-11-01）

增加移动端采集与持续性能、GPU fault资源取证、tile-aware和外部资源互操作、可选神经超分/插帧决策。新能力均按实际设备/driver/feature查询，保留标准回退与八模块最小启动；不强制迁移框架或提高旧设备最低版本。

新增12个移动验收题与旧16题分别保留，原12题token目标不变。文档/静态检查不代表Live模型、真实宿主或Adreno/Mali/神经原生设备验收；未执行项明确未验证。

## v1.0.10：一致性与发布验证（2026-11-01）

修正帧循环摘要、异常分支与同步 API 卡片的一致性；保留 8 模块、最小启动规则与按需读取。历史行为回答已迁移到 tests 仓并以哈希校验。发布按实际白名单包与显式候选 SHA 校验，不再把 Git 全树数量作为包预算。

本候选仅声明文档/静态正确性修订；真实 16 场景 Live、宿主发现/加载及 token 降幅仍待实测，不以历史 PASS 或 mock 代替。

## v1.0.9：轻量入口（2026-10-17）

启动只加载全部 19 条硬规则、唯一路由入口段落及命中类型，再按需读取模板、准确性规则与检索协议。保留全部 8 模块、触发词、宿主配置、Evidence Map / Architecture Map，以及结论前必做的 G1-G6 验证。

稳定锚点与全文读取回退见[检索协议](references/07_integration_pack/retrieval_policy.md#section-read-contract)，旧规则去向见[规则迁移映射](references/00_expert_entry/README.md#rule-migration-map)。实际模型 token 降低 30% 是待测目标；静态体积变化不能证明 live 行为或质量不回退，未取得对应证据前不宣称达标。

## 安装与调用

本技能遵循 Agent Skills 规范：仓库根目录即技能目录，`SKILL.md` 是入口，`references/` 按需加载。

**Claude Code**

下面命令复现一个已经通过离线回执的**历史固定候选**。当前开发分支与最近已验的两仓配对可分别从 [Tests 状态页](https://github.com/oahc09/vulkan-rendering-expert-skill-tests/blob/main/docs/v1.0.22-status.md) 和相应 CI 回执查询。

```bash
git clone https://github.com/oahc09/vulkan-rendering-expert-skill ~/.claude/skills/vulkan-rendering-expert-skill
git -C ~/.claude/skills/vulkan-rendering-expert-skill checkout --detach 79147e3e669527fec587d5b61713c3bdbbbeec03
```

放入技能目录后，描述 Vulkan 问题即可自动触发；也可显式说"使用 vulkan-rendering-expert-skill"。

**安装后验证**

确认宿主可读取技能根目录下的 `SKILL.md`、`references/` 及其中的命中段落。可复制提问：

> 使用 vulkan-rendering-expert-skill。帧 fence 已 signal 时，能否立即复用 vkQueuePresentKHR 等待的 semaphore？请列出实际读取的技能参考文件和最小验证方法。

合格回答应区分提交完成与呈现等待的资源回收，并指出相关 WSI 或同步参考。宿主提供读取记录时，检查实际加载路径。没有读取记录时只记录回答行为，宿主加载轨迹保留未验证。

**TraeCode / Trae**

在技能管理中添加本仓库目录作为本地技能，或从技能市场搜索安装。

**其他支持 Agent Skills 的宿主**（Cursor、VS Code 插件等）

凡能读取 `SKILL.md` frontmatter 并按其指令加载 `references/` 文件的宿主均可使用。宿主不支持技能机制时，可把 `SKILL.md` 全文粘贴为系统提示词，技能以降级模式工作；仍需按入口要求提供硬规则与命中参考段落（自动加载失效，不能仅凭入口全文声称完整执行）。

## 提问示例库

以下提问可直接复制使用，括号内为会触发的模块：

1. `Android Vulkan 前后台切换后黑屏，给出对象链路、最可能原因和验证步骤。`（debug playbook + Android case）
2. `vkCreateGraphicsPipelines 报 VUID 错误，帮我解码这条 Validation 消息：<贴原文>`（validation 解码 playbook）
3. `小米 13 上 GPU 帧耗时 22ms，全屏后处理占大头，怎么优化？`（性能 playbook + 优化 workflow）
4. `从零搭建一个最小 Vulkan renderer，要求 Validation clean、能 resize。`（renderer workflow + 架构决策）
5. `材质数量上千，descriptor set 创建很慢，要不要上 bindless？给我决策分析。`（架构决策框架 + bindless 案例）
6. `现有 8 个 pass 的手写 barrier 维护不动了，评估是否引入 RenderGraph。`（架构决策 + RenderGraph 案例）
7. `vkCmdPipelineBarrier2 的 srcStageMask 怎么选？`（API 卡片）
8. `有没有 swapchain recreate 导致崩溃的真实案例？`（case 索引）
9. `先诊断现有仓库的 Vulkan 架构，再评估升级 Vulkan 1.3 的源码影响面，不要给通用建议。`（project diagnosis + regression reasoning）

提问时附带关键信息可获得最准回答，各类任务的信息清单见 `references/00_expert_entry/progressive_retrieval.md` R2 节的分任务类型提问模板。

## 上手路径

- **直接提问（推荐）**：无需先读任何文件，技能按症状/意图自动路由到对应 playbook、workflow 或案例。
- **看知识地图**：读 `references/README.md` 和 `references/MODULE_SUMMARY.md`，了解 8 个模块的分工与规模。
- **深入学习**：按模块编号 `00` → `07` 顺序阅读；调试优先读 `04_debug_playbooks/`，实现优先读 `05_workflows/`，架构优先读 `02_core_mental_model/engine_architecture.md`；真实仓库分析优先读 `05_workflows/01_renderer_setup/project_diagnosis.md`。


## v1.0.12 — Android System Rendering

v1.0.12 增量覆盖Android多Engine/多Surface、Camera/MediaCodec→AHB帧lease与同步、颜色/HDR/透明合成。运行时知识净增0，保留200文件预算与原启动。配对tests仓新增12系统题，总40；隔离状态/数学fixture只证明Static契约，真实Live、宿主和Device需另验。

## v1.0.13：Shader / 资源 / GPU-driven规模化（2026-11-01）

五轴同版：Shader产物/接口/热重载，pipeline缓存与有界编译调度，资源流式/驻留/预算，GPU-driven固定槽/Count，以及LOD/当前帧Hi-Z/粒子/多视图。运行时知识文件净增0，八模块、启动/触发规则、MIT与200文件包上限不变。

配对tests仓保存精确计划、来源/要求追踪、24个新增ENG13正反条件题（共64，原40冻结）及原创C++/GLSL Engine Scale Lab。源码/编译、软件Vulkan运行、Live模型/宿主、Android MobileScale分别报告；不把软件GPU结果冒充移动性能。本版本为提交审查的候选，不自动发布或合main。


## v1.0.14: Mobile Hybrid Lighting & Temporal Quality

Baseline shadows and reflection fallback; optional query-only AS engineering; temporal input/history contracts and non-neural filtering; evidence-based quality tiers. Keeps eight modules, zero new runtime knowledge files and the 200-file package ceiling. Paired tests register the frozen previous64 plus VIS14-01..20. Static, shader, software Vulkan, Live, host and Android evidence are independent; no unmeasured performance or power claim. See [conditional topic routing](references/07_integration_pack/task_routing_rules.md#hybrid-quality-topics).


## v1.0.15：移动端透明、体积与 3DGS 渲染

新增透明alpha/精度合同、条件WBOIT与溢出回退、单层水玻璃折射、有界局部雾/软粒子、Gaussian数据/保守投影/排序缓存/多集合ID，以及屏幕覆盖和同质量持续A/B。原有资源、光照与history路径保持复用，八模块和最小启动不变，运行时知识文件净增0，白名单包上限200。

[按需主题路由](references/07_integration_pack/task_routing_rules.md#transparency-gaussian-topics)。TRAN15新增20题和实验源码/原始运行记录位于配对tests仓；Static、host/shader、Vulkan、Live/Host、移动画质/性能分别报告，文档不代表设备通过或功耗改善。

## v1.0.16：GPU仿真与动态几何增量（未发布）

本分支增加C1固定tick/输入/共享世界、C2轻量XPBD绳索与规则布料、C3受限高度场/单向粒子事件、C4kernel能力/同步/快照退休/移动预算知识。八个权威锚点见 [按需索引](references/05_workflows/workflow_index.md)；保持八模块、197个知识文件与最小启动，不新增运行时路径。

前置 Skill v1.0.15 已合入 main；配套测试最终成果在本地保留，其发布同步状态独立记录。本增量复用v15合同，不宣称移动仿真完整验收。原GPU-driven、混合光照与时域路径继续保留。文档、数值host、Shader编译、Vulkan执行、Live/宿主与Android持续质量必须分层报告，实际结果由配对tests证据确定。

变更记录（2026-11-07）：在既有八处知识文件追加C1–C4合同并增加短导航；纠正同主题旧段中把workgroup barrier当全局同步、dynamic indexing当atomic能力、Surface销毁等同compute queue失效及强制采样layout transition的说法。原段落位置保留并就地修正，无硬规则迁移。本候选不自动合并或发布。

## v1.0.18 文字专题候选

已接入文字 provider、字形质量、有界矢量/3D文字与动态图集合同，详见 [按需入口](references/07_integration_pack/task_routing_rules.md#text-vector-topics)。这是知识/测试候选，不是完整平台或视觉验收。v1.0.17 已合入；其未关闭的全域、Live、设备与精确测试配对缺口继续保留。


## v1.0.19 开发候选（未封板）

新增按需读取的决策、取证、因果实验、最小修复、联合A/B和可撤销经验合同，保留八模块及原启动集合。配套可执行验证在测试仓，当前不是完整全域知识/实战/设备验收证书。规范L1/L2逐项审查、真实工具采集、模型盲测、目标设备和宿主尚未完成；此前TEXT18的质量与集成限制仍继承。详见测试仓 `docs/v1.0.19-status.md`，不自动合并或发布。
