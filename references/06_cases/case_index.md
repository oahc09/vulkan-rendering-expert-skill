# Case Index

从匹配的分类打开单个案例。案例 ID 随原案例保留，标题改名时沿用已有 ID。证据范围以案例正文为准。

需要核对案例适用条件或对应 API 时，查[主题归属](../MODULE_SUMMARY.md#r2-topic-ownership)。

---

## 1. 黑屏类

| 合并文件 | 包含 case 数 | 典型现象关键词 |
|---|---|---|
| `01_black_screen/case_black_screen.md` | 5 | black-screen, image-layout, no-submit, viewport, depth, cull |

- [Black Screen Caused by Depth Test or Cull Mode](01_black_screen/case_black_screen.md#case-black-screen-caused-by-depth-test-or-cull-mode)
- [Black Screen Caused by Missing Image Layout Transition](01_black_screen/case_black_screen.md#case-black-screen-caused-by-missing-image-layout-transition)
- [Black Screen Caused by Missing Queue Submit](01_black_screen/case_black_screen.md#case-black-screen-caused-by-missing-queue-submit)
- [Black Screen Caused by Wrong Viewport or Scissor](01_black_screen/case_black_screen.md#case-black-screen-caused-by-wrong-viewport-or-scissor)
- [Transparent Edge Darkening（设计诊断案例，非真机结果）](01_black_screen/case_black_screen.md#case-transparent-edge-darkening)

---

## 2. Descriptor / Pipeline 类

| 合并文件 | 包含 case 数 | 典型现象关键词 |
|---|---|---|
| `02_descriptor_pipeline/case_descriptor_pipeline.md` | 5 | descriptor, binding, pipeline-layout, uniform, alignment, resize, old-image |

- [Descriptor Binding Mismatch](02_descriptor_pipeline/case_descriptor_pipeline.md#case-descriptor-binding-mismatch)
- [Descriptor References Old Image After Resize](02_descriptor_pipeline/case_descriptor_pipeline.md#case-descriptor-references-old-image-after-resize)
- [Pipeline Layout Mismatch](02_descriptor_pipeline/case_descriptor_pipeline.md#case-pipeline-layout-mismatch)
- [Uniform Alignment Error](02_descriptor_pipeline/case_descriptor_pipeline.md#case-uniform-alignment-error)
- [Descriptor Heap Slot Stride 与写入大小混淆](02_descriptor_pipeline/case_descriptor_pipeline.md#case-descriptor-heap-slot-stride)

---

## 3. 同步 / Layout 类

| 合并文件 | 包含 case 数 | 典型现象关键词 |
|---|---|---|
| `03_sync_layout/case_sync_layout.md` | 6 | compute-barrier, transfer-transition, frame-resource, command-buffer-reset |

- [Command Buffer Reset While In Flight](03_sync_layout/case_sync_layout.md#case-command-buffer-reset-while-in-flight)
- [Compute To Fragment Missing Barrier](03_sync_layout/case_sync_layout.md#case-compute-to-fragment-missing-barrier)
- [Frame Resource Overwrite Causes Flickering](03_sync_layout/case_sync_layout.md#case-frame-resource-overwrite-causes-flickering)
- [Transfer To Shader Missing Transition](03_sync_layout/case_sync_layout.md#case-transfer-to-shader-missing-transition)
- [Android Media Frame Returned Before All Consumers Complete](03_sync_layout/case_sync_layout.md#case-android-media-frame-returned-before-all-consumers-complete)
- [GPU命令正确但独立count未同步](03_sync_layout/case_sync_layout.md#case-gpu-command-count-visibility)

---

## 4. Android / Swapchain 类

| 合并文件 | 包含 case 数 | 典型现象关键词 |
|---|---|---|
| `04_swapchain_android/case_swapchain_android.md` | 5 | android, rotation, surface, pause-resume, extent-zero, present-crash |

- [Android Rotation Uses Old Swapchain ImageView](04_swapchain_android/case_swapchain_android.md#case-android-rotation-uses-old-swapchain-imageview)
- [Extent Zero Swapchain Create](04_swapchain_android/case_swapchain_android.md#case-extent-zero-swapchain-create)
- [Pause Resume Black Screen](04_swapchain_android/case_swapchain_android.md#case-pause-resume-black-screen)
- [Surface Destroyed But Render Thread Still Presents](04_swapchain_android/case_swapchain_android.md#case-surface-destroyed-but-render-thread-still-presents)
- [Preview Closure Invalidates Another Output（设计案例，非真机事故报告）](04_swapchain_android/case_swapchain_android.md#case-preview-closure-invalidates-another-output)

---

## 5. Compute 类

| 合并文件 | 包含 case 数 | 典型现象关键词 |
|---|---|---|
| `05_compute/case_compute.md` | 4 | compute, dispatch-zero, storage-image, storage-buffer, output-overwrite |

- [Compute Dispatch Zero](05_compute/case_compute.md#case-compute-dispatch-zero)
- [Compute Output Overwritten](05_compute/case_compute.md#case-compute-output-overwritten)
- [Storage Buffer Not Visible](05_compute/case_compute.md#case-storage-buffer-not-visible)
- [Storage Image Layout Wrong](05_compute/case_compute.md#case-storage-image-layout-wrong)

---

## 6. 性能类

| 合并文件 | 包含 case 数 | 典型现象关键词 |
|---|---|---|
| `06_performance/case_performance.md` | 6 | fullscreen-pass, descriptor-cpu, pipeline-stutter, barrier-stall, tile-resolve |

- [Barrier Overuse GPU Stall](06_performance/case_performance.md#case-barrier-overuse-gpu-stall)
- [Descriptor Update CPU Overhead](06_performance/case_performance.md#case-descriptor-update-cpu-overhead)
- [Fullscreen Pass Bandwidth High](06_performance/case_performance.md#case-fullscreen-pass-bandwidth-high)
- [Mobile Tile Resolve High](06_performance/case_performance.md#case-mobile-tile-resolve-high)
- [Pipeline Creation Stutter](06_performance/case_performance.md#case-pipeline-creation-stutter)
- [GPU-driven变慢不等于实现无价值](06_performance/case_performance.md#case-gpu-driven-fair-baseline)

---

## 7. 架构类

| 合并文件 | 包含 case 数 | 典型现象关键词 |
|---|---|---|
| `07_engine_architecture/case_engine_architecture.md` | 10 | render-graph, per-frame, swapchain-dependent, pipeline-cache, bindless-migration, render-graph-adoption, lifetime-split, async-compute, Arm-NSS-NFRU, QHWI, Filament-instance-material |

- [Per Frame Resource Design](07_engine_architecture/case_engine_architecture.md#case-per-frame-resource-design)
- [Pipeline Cache Strategy](07_engine_architecture/case_engine_architecture.md#case-pipeline-cache-strategy)
- [Render Graph Resource Lifetime](07_engine_architecture/case_engine_architecture.md#case-render-graph-resource-lifetime)
- [Swapchain Dependent Resource Group](07_engine_architecture/case_engine_architecture.md#case-swapchain-dependent-resource-group)
- [Bindless Migration Judgment](07_engine_architecture/case_engine_architecture.md#case-bindless-migration-judgment)
- [RenderGraph Adoption Inflection](07_engine_architecture/case_engine_architecture.md#case-rendergraph-adoption-inflection)
- [Resource Lifetime Split](07_engine_architecture/case_engine_architecture.md#case-resource-lifetime-split)
- [Async Compute Backlash](07_engine_architecture/case_engine_architecture.md#case-async-compute-backlash)
- [Mobile SDK and Framework Upgrade Contracts](07_engine_architecture/case_engine_architecture.md#case-mobile-sdk-and-framework-upgrade-contracts)
- [热更新与流式取消迟到污染新场景](07_engine_architecture/case_engine_architecture.md#case-shader-streaming-generation)

---

## 8. 标签说明

- `case_tags.md`：案例通用标签与关键词释义。

移动SDK/框架迁移的固定版本案例见 [契约边界](07_engine_architecture/case_engine_architecture.md#mobile-sdk-framework-contracts)，不是本地构建/设备验收。

Android系统渲染设计案例（非真机事故报告）：[多输出代际](04_swapchain_android/case_swapchain_android.md#multi-output-generation-case)、[媒体早归还](03_sync_layout/case_sync_layout.md#android-media-early-return)、[颜色/alpha](01_black_screen/case_black_screen.md#android-alpha-color-case)。

## v1.0.13 规模化设计案例（非事故实测）

- [GPU命令正确但独立count未同步](03_sync_layout/case_sync_layout.md#gpu-command-count-visibility)
- [GPU-driven变慢不等于实现无价值](06_performance/case_performance.md#gpu-driven-fair-baseline)
- [热更新与流式取消迟到污染新场景](07_engine_architecture/case_engine_architecture.md#shader-streaming-generation)


## v1.0.15 定向知识

- [合成覆盖实验（synthetic）](06_performance/case_performance.md#transparent-coverage-synthetic)
- [多集合ID公开案例](02_descriptor_pipeline/case_descriptor_pipeline.md#gaussian-multi-set-id-case)
