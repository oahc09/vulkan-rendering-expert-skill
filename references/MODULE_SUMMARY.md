# Module Summary

清单覆盖 197 份参考 Markdown，其中 195 份属于以下八个模块，另有根级 `README.md` 和本页。运行时还包含[技能入口](../SKILL.md)、[许可证](../LICENSE)和[英文说明](../README_EN.md)，合计 200 文件。

- `00_expert_entry`: 11 files
- `01_source_map_and_api_manual_strategy`: 8 files
- `02_core_mental_model`: 16 files
- `03_api_manual`: 71 files
- `04_debug_playbooks`: 22 files
- `05_workflows`: 48 files
- `06_cases`: 11 files
- `07_integration_pack`: 8 files


v1.0.12仅按章节扩展既有Android Surface、媒体采样与颜色输出内容，API/Workflow文件数不变；新主题按唯一任务路由中的显式锚点读取，未命中不预载。


## v1.0.15 定向知识

- [C1合成](02_core_mental_model/render_target_model.md#transparent-composition-contract)
- [C2折射与体积](05_workflows/02_render_pass_effects/add_postprocess_pass.md#local-volume-composite)
- [C3 Gaussian](05_workflows/03_compute_workflows/add_compute_pass.md#gaussian-preproject-sort)
- [C4覆盖预算](05_workflows/07_optimization/optimize_mobile_bandwidth.md#coverage-budget)

<a id="r2-topic-ownership"></a>
## 主题归属

先按[任务路由](07_integration_pack/task_routing_rules.md#routing-entry)进入。本表用于定位主规则、实施步骤与案例。版本扩展仍保留在各自原有分节。

| 主题 | 主规则和适用条件 | 实施或回退 | 案例与验证 |
|---|---|---|---|
| 来源强度 | [来源优先级](01_source_map_and_api_manual_strategy/source_priority.md#source-priority-official-facts)，先对应规范、SDK、平台和项目版本 | [引用规则](01_source_map_and_api_manual_strategy/citation_rules.md)，先匹配来源与主张，再选验证手段 | [Barrier 设计案例](06_cases/06_performance/case_performance.md#case-barrier-overuse-gpu-stall) · [核对证据输入](00_expert_entry/verification_gate.md#gate-input) |
| WSI 退休 | [Present 退休](03_api_manual/02_surface_swapchain/swapchain_recreate.md#present-retirement-contract)，先确认退休对象与可用完成信号 | [重建与旋转验证](05_workflows/04_android_integration/handle_swapchain_recreate.md#verify-swapchain-recreate)，同时查 acquire 返回分支与代际 | [旋转后旧 ImageView](06_cases/04_swapchain_android/case_swapchain_android.md#case-android-rotation-uses-old-swapchain-imageview) · [校验生命周期](00_expert_entry/verification_gate.md#g2) |
| Dynamic Rendering 同步 | [颜色附件生命周期](03_api_manual/07_rendering/dynamic_rendering.md#delivery19-color-attachment-family)，先确定 feature 与真实访问边界 | [同步和 Layout](05_workflows/02_render_pass_effects/add_dynamic_rendering_pass.md#dynamic-rendering-sync-workflow)，按 producer、consumer 和 subresource 验证依赖 | [黑屏与 Layout](06_cases/01_black_screen/case_black_screen.md#case-black-screen-caused-by-missing-image-layout-transition) · [校验同步](00_expert_entry/verification_gate.md#g3) |
| Descriptor 更新 | [更新与命令有效性](03_api_manual/05_descriptor/descriptor_update.md#v20-descriptor-command-validity)，先区分 binding flags、命令状态和在途访问 | [验证 Descriptor Set](05_workflows/06_pipeline_descriptor/add_descriptor_set.md#verify-descriptor-set)，核对布局、绑定和有效命令录制 | [重建后仍引用旧 Image](06_cases/02_descriptor_pipeline/case_descriptor_pipeline.md#case-descriptor-references-old-image-after-resize) · [验证层](00_expert_entry/verification_gate.md#g4) |
| GPU 测量 | [Query Pool](03_api_manual/04_buffer_image_memory/query_pool.md)，核对队列能力、availability、有效位和单位 | [规模渲染 A/B](05_workflows/07_optimization/optimize_frame_time.md#scaled-rendering-ab)，能力缺失时记录缺口，分别报告 CPU 与 GPU 时间 | [GPU-driven 公平基线](06_cases/06_performance/case_performance.md#case-gpu-driven-fair-baseline) · [工具复核](00_expert_entry/verification_gate.md#g5) |
| 移动 Tile | [Tile 能力矩阵](03_api_manual/07_rendering/mobile_tile_rendering.md#tile-capability-matrix)，按设备能力、数据依赖和访问模式选路径 | [标准回退](05_workflows/07_optimization/optimize_mobile_bandwidth.md#mobile-tile-choice)，核对 load/store、resolve 与带宽 | [Tile Resolve](06_cases/06_performance/case_performance.md#case-mobile-tile-resolve-high) · [平台回归](00_expert_entry/verification_gate.md#g6) |

[案例索引](06_cases/case_index.md)按集合提供单个案例入口。
