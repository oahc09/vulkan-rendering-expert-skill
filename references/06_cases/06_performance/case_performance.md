# Cases: Performance

> 合并自 5 个原 case 文件。关键词: fullscreen-pass, descriptor-cpu, pipeline-stutter, barrier-stall, tile-resolve

---

<a id="case-barrier-overuse-gpu-stall"></a>
## Case: Barrier Overuse GPU Stall
> **证据类型：设计示例**（合成场景；无固定设备、构建或原始 trace 与本案例绑定，文中量化叙事为合成示例数值）。结论须在目标设备同条件复测后采用，不作真实事故或实测证据。


### 0. Metadata

| 字段 | 内容 |
|---|---|
| 模块 | `06_cases` |
| 类型 | 性能 / Barrier / Synchronization |
| 平台 | 通用 / Android |
| 严重程度 | P1 |
| 证据类型 | 设计示例。无固定设备、构建或原始 trace 与本案例绑定 |
| 来源等级 | `[ENGINE] [SPEC]`。工具检查属于待执行验证 |
| 关联模块 | API Manual / Debug Playbook / Workflow |

---

### 1. 现象

- 帧率整体达标，但帧时间（frame time）抖动明显，偶发几十毫秒的尖峰。
- 可能同时观察到聚合 GPU 利用率较高与局部队列空闲。先核对计数范围和 trace 轨道。
- 同屏对象数、shader 复杂度、分辨率未发生明显变化时，帧时间仍不稳定。
- 关闭部分后处理 pass 后帧时间反而下降得不明显，因为气泡主要集中在 pass 切换处。

---

### 2. 初始上下文

- 平台：Android / Windows / Linux 均可能发生，多 pass 管线下更显著。
- Vulkan 1.1/1.2，使用传统 `vkCmdPipelineBarrier`。
- 每个 render pass 前后都显式插入 image memory barrier。
- 后处理链路拆成 5～8 个 fullscreen pass，每个 pass 读写一张 intermediate image。
- 多 frame-in-flight（2～3），但 barrier 写法是按 pass 同步而非按资源依赖同步。
- 未使用 RenderGraph，barrier 由工程师手写。

---

### 3. 初始误判

最初容易怀疑：

```text
顶点或片段 shader 太复杂；
绘制对象太多，GPU 算力不足；
带宽瓶颈，贴图分辨率过高；
CPU 侧提交不够快，导致 GPU 饿死；
驱动 bug 导致帧时间波动。
```

若同一时间窗内的提交、GPU 队列与资源访问显示 producer 和 consumer 中间存在等待，优先检查 barrier 范围。对照 CPU 供给、其他队列占用、驱动编译和帧率节奏后再判定根因。

---

### 4. 排查路径

1. 用 Tracy / Systrace 对齐 CPU 准备、提交和 GPU 工作。主线程空闲时继续核对其他提交线程与帧率节奏。
2. 用 AGI System Profiler / RenderDoc 查看 GPU 时间线，定位 idle bubble。
3. 在 RenderDoc 中展开每个 pass，统计 `vkCmdPipelineBarrier` 数量和位置。
4. 对单个 resource 做跟踪，确认 barrier 的 src/dst stage 是否覆盖了整个 pipeline。
5. 用 `vkCmdWriteTimestamp` 或已启用 synchronization2 的 `vkCmdWriteTimestamp2` 记录同队列区间，核对有效位、period 和结果可用性。区间中的等待归因还需要队列时间线和依赖证据。
6. 保留必要依赖，只收窄有证据的范围后重跑相同输入，对比相关区间和帧时间分布。
7. 将保守的 `ALL_COMMANDS` / `ALL_GRAPHICS` stage 替换为精确 stage，复测。

---

### 5. 关键证据

### Validation Layer

- 开启 Sync Validation 后检查已执行访问是否报 hazard，覆盖范围由层版本、配置和执行路径限定。
- 依赖合法时，过宽的同步成本仍需要在目标设备测量。

### RenderDoc / AGI

- AGI：若目标工具提供相关轨道，将活动、外部流量、提交和队列等待对齐，记录有效采样窗与缺失项。
- RenderDoc：核对 intermediate image 的实际 layout、barrier、读写顺序和内容。
- 关键 resource：intermediate color images、depth stencil image、各 pass 的 pipeline barrier 调用点。

### Log / Code

- 关键代码模式：

```text
// 过度同步：srcStage 和 dstStage 都使用 ALL_COMMANDS
vkCmdPipelineBarrier(cmd,
    VK_PIPELINE_STAGE_ALL_COMMANDS_BIT,
    VK_PIPELINE_STAGE_ALL_COMMANDS_BIT,
    0, 0, nullptr,
    0, nullptr,
    1, &imageBarrier);
```

- 实测记录应包含设备、驱动、构建、层配置、计时区间和修改前后的原始读数。本设计示例未执行。

---

### 6. 根因

待验证的根因：过宽的执行或访问范围约束了不需要等待的工作。实际影响须按所选队列、命令顺序、stage/access scope 和资源范围核对。

---

### 7. 修复方案

### Minimal Fix（针对根因的最小修复）

- 将 barrier 的 `srcStageMask` / `dstStageMask` 从 `ALL_COMMANDS` 或 `ALL_GRAPHICS` 改为具体 stage（如 `COLOR_ATTACHMENT_OUTPUT` → `FRAGMENT_SHADER`）。
- 将 access 收窄到实际访问。例如颜色写后被 fragment shader 采样，旧接口用 `VK_ACCESS_COLOR_ATTACHMENT_WRITE_BIT` → `VK_ACCESS_SHADER_READ_BIT`；同步2可表达为 `VK_ACCESS_2_COLOR_ATTACHMENT_WRITE_BIT` → `VK_ACCESS_2_SHADER_SAMPLED_READ_BIT`。
- 合并相邻且依赖相同的 barrier：多张 image 合并到一个 `vkCmdPipelineBarrier` 调用中。

### Structural Fix（结构性 / 防复发修复）

- 引入 RenderGraph / FrameGraph，由系统自动推导所需 barrier，避免手写保守 barrier。
- 传统 RenderPass 按 producer 和 consumer 选择 `VkSubpassDependency` 或实例外依赖。Dynamic Rendering 的附件声明须匹配实际 layout；跨实例依赖和需要的布局转换在实例外显式建立。启用 local read 后，实例内 barrier 仍受适用的 layout、stage/access、队列族及 feature 条件限制。[Dynamic Rendering API 卡](../../03_api_manual/07_rendering/dynamic_rendering.md)
- 使用已启用的 synchronization2，在相应核心或 KHR 路径通过 `VkImageMemoryBarrier2` 表达实际范围。[SPEC]
- 区分帧内 transient 与跨帧资源，分别核对代际、访问范围及退役证据。

- 建立 barrier 审计规则：禁止 `ALL_COMMANDS` 作为 stage mask，除非有明确理由。
- CI 中运行 AGI frame capture，检测 GPU idle bubble 比例；超过阈值自动报警。
- 在 debug 构建中记录所有手写 barrier 的 src/dst stage，定期生成报告。
- 提供自动工具：对 RenderDoc capture 中相邻 draw 之间的 idle 时间做聚类，定位过度同步点。

---

### 8. 修复后验证

- [ ] Validation clean。
- [ ] 固定设备、驱动、构建、输入、画质和采样窗，记录修改前后的帧时间分布与尾部变化。
- [ ] 对齐可见 GPU 队列和 pass 区间，核对等待是否如预期缩短，缺测项明确标注。
- [ ] 多帧运行稳定，无异常抖动。
- [ ] resize / rotation 后 barrier 仍然精确。
- [ ] 无稳定收益时保留原方案，记录范围与可复查的反例。

---

### 9. 经验抽象

Barrier 不是越多越好。每多一个 barrier，都是在 GPU pipeline 上增加一道关卡。手写 barrier 时必须同时回答：

```text
谁生产（producer stage/access）？
谁消费（consumer stage/access）？
是否必须全局同步，还是只需这张 image/buffer 同步？
是否可以用 subpass dependency / event / synchronization2 替代 pipeline barrier？
```

过宽依赖可能限制并行，是否增加关键路径成本由目标时间线和 A/B 结果判断。[ENGINE]

---

### 10. 预防规则

1. 禁止无明确理由使用 `ALL_COMMANDS` / `ALL_GRAPHICS` 作为 barrier stage mask。
2. 每个手写 barrier 必须注释说明 producer 和 consumer 的具体 stage 与 access。
3. 相邻依赖的作用域兼容且合并后仍满足所需命令顺序时，可对照合并对提交与 GPU 时间线的影响。
4. 多 pass 后处理链路优先使用 RenderGraph 自动推导 barrier。
5. 对 TBDR 移动 GPU，避免在 tile 内产生不必要的 image layout transition。
6. 定期用 AGI / RenderDoc 检查 GPU idle bubble，设定阈值并持续监控。
7. 引入 `VK_KHR_synchronization2` 后，统一使用 `vkCmdPipelineBarrier2KHR` 提高表达精度。

---

### 11. 关联 API 卡片

- `../../03_api_manual/08_synchronization/pipeline_barrier.md`
- `../../03_api_manual/08_synchronization/image_memory_barrier.md`
- `../../03_api_manual/08_synchronization/synchronization2.md`
- `../../03_api_manual/04_buffer_image_memory/image.md`

---

### 12. 关联 Debug Playbook

- `../../04_debug_playbooks/06_performance_symptoms/barrier_draw_call_stall.md`
- `../../04_debug_playbooks/06_performance_symptoms/gpu_frame_time_high.md`
- `../../04_debug_playbooks/03_validation_errors/layout_sync_hazard_errors.md`

---

### 13. 关联 Workflow

- `../../05_workflows/07_optimization/optimize_barriers.md`
- `../../05_workflows/07_optimization/optimize_frame_time.md`
- `../../05_workflows/08_migration/convert_single_pass_to_render_graph.md`


---

<a id="case-descriptor-update-cpu-overhead"></a>
## Case: Descriptor Update CPU Overhead
> **证据类型：设计示例**（合成场景；无固定设备、构建或原始 trace 与本案例绑定，文中量化叙事为合成示例数值）。结论须在目标设备同条件复测后采用，不作真实事故或实测证据。


### 0. Metadata

| 字段 | 内容 |
|---|---|
| 模块 | `06_cases` |
| 类型 | 性能 / Descriptor / CPU |
| 平台 | 通用 / Android |
| 严重程度 | P1 |
| 来源等级 | `[CASE] [TOOL] [ENGINE] [SPEC]` |
| 关联模块 | API Manual / Debug Playbook / Workflow |

---

### 1. 现象

- CPU 帧时间高，主线程出现明显热点；GPU 反而经常等待 CPU 提交。
- 场景对象数增加时，CPU 帧时间线性增长，而 GPU 时间几乎不变。
- 用 CPU profiler 抓热点，发现 `vkUpdateDescriptorSets` 或 `vkUpdateDescriptorSetWithTemplate` 占用大量时间。
- 低端 Android 设备上，每帧更新几千个 descriptor 会导致掉帧甚至 ANR。

---

### 2. 初始上下文

- 平台：Android / Windows / Linux 均可能发生，Android 低端机更明显。
- Vulkan 1.1/1.2，使用传统 `VkDescriptorSet` + `vkUpdateDescriptorSets`。
- 每个动态物体每帧重新分配并更新一个 descriptor set。
- Uniform buffer / texture 等资源本身已使用 ring buffer 或动态偏移，但 descriptor set 没有复用。
- 未使用 bindless descriptor 或 descriptor indexing 扩展。
- 每帧 draw call 数量在 500～2000 之间。

---

### 3. 初始误判

最初容易怀疑：

```text
Uniform buffer 上传太慢；
Command buffer 录制量太大；
CPU 端 culling / animation 计算成为瓶颈；
Draw call 数量太多，应该合并 instance；
GPU 负载过高导致 CPU 等待 fence。
```

但 CPU profiler 显示 culling 和 command buffer 录制时间正常，而 `vkUpdateDescriptorSets` 独占主线程 5～10 ms。RenderDoc 中 bound resources 显示 descriptor 更新次数远高于 draw call 数量。最终确认是 descriptor update 开销 `[TOOL]`。

---

### 4. 排查路径

1. 使用 Tracy / Perfetto / Android Studio CPU Profiler 捕获主线程热点。
2. 过滤 `vkUpdateDescriptorSets` / `vkUpdateDescriptorSetWithTemplate` 调用次数和耗时。
3. 在 RenderDoc 中查看一帧内 descriptor set 更新次数与 draw call 比例。
4. 统计每帧 `VkWriteDescriptorSet` 数量，确认是否每个 object 都触发一次完整更新。
5. 检查 descriptor pool 是否每帧重新创建，导致额外分配开销。
6. 对比动态 uniform offset vs 每帧更新 buffer info 的开销。
7. 尝试临时禁用部分 descriptor 更新，观察 CPU 帧时间变化。

---

### 5. 关键证据

### Validation Layer

- 通常无 error；若 descriptor pool 耗尽会报 `VUID-vkAllocateDescriptorSets-descriptorPool-*`。
- 大量 `vkUpdateDescriptorSets` 不会直接产生 validation message，但可能伴随 `PERFORMANCE` 类型提示（视 Validation Layer 配置而定）`[TOOL]`。

### RenderDoc / AGI

- RenderDoc：一帧内出现数百到数千次 `vkUpdateDescriptorSets` 调用。
- RenderDoc：每个 draw call 绑定的 descriptor set handle 几乎都不相同，说明没有复用。
- AGI CPU Timeline：`vkUpdateDescriptorSets` 出现在主线程关键路径上，形成长条热点。
- 关键 resource：per-object descriptor set、`VkDescriptorPool`、uniform buffer ring buffer。

### Log / Code

- 关键代码模式：

```text
for (auto& obj : visibleObjects) {
    VkDescriptorSet set = allocateDescriptorSet(pool, layout);
    VkWriteDescriptorSet write = {};
    write.dstSet = set;
    write.dstBinding = 0;
    write.pBufferInfo = &obj.uboInfo;  // 每帧不同
    vkUpdateDescriptorSets(device, 1, &write, 0, nullptr);
    vkCmdBindDescriptorSets(cmd, GRAPHICS, pipelineLayout, 0, 1, &set, ...);
    vkCmdDrawIndexed(cmd, ...);
}
```

- CPU profiler 输出：

```text
Frame CPU: 18 ms
  └─ vkUpdateDescriptorSets: 8 ms (44%)
  └─ Command buffer record: 4 ms
  └─ Culling / animation: 3 ms
```

---

### 6. 根因

根因：每帧为每个可见物体重新分配并更新 descriptor set，把大量 CPU 时间消耗在 descriptor write 上，而不是复用 descriptor set 并通过 dynamic offset 或 bindless 索引区分对象数据 `[ENGINE]`。

---

### 7. 修复方案

### Minimal Fix（针对根因的最小修复）

- 为常用 material 预分配并复用 descriptor set，不再每帧重新 allocate。
- 使用 `vkCmdBindDescriptorSets` 的 `pDynamicOffsets` 参数，配合 `VK_DESCRIPTOR_TYPE_UNIFORM_BUFFER_DYNAMIC` 区分 per-object UBO，而不是更新 buffer info。
- 对只切换贴图的场景，将贴图数组化到 texture array 或 bindless descriptor，减少 descriptor write。

### Structural Fix（结构性 / 防复发修复）

- 建立 material descriptor set cache：按 material + 贴图组合缓存 descriptor set，命中时直接复用。
- 对 per-object 数据统一使用 dynamic uniform buffer / storage buffer + dynamic offset。
- 对 skeletal / instance 数据使用 push constants 或 storage buffer，避免 descriptor 更新。
- 使用 `VkDescriptorUpdateTemplate` 批量生成 descriptor write，降低单次更新开销 `[SPEC]`。

- 引入 bindless descriptor（`VK_EXT_descriptor_indexing`）：所有纹理、buffer 注册到全局 descriptor array，shader 通过 index 访问，几乎零 per-draw descriptor 更新。
- 在材质系统中区分 static descriptor（material）和 dynamic data（object），前者缓存，后者用 dynamic offset / push constant。
- CI 中监控每帧 `vkUpdateDescriptorSets` 调用次数，超过阈值报警。
- 提供工具：自动统计 RenderDoc capture 中 descriptor set 更新/复用比例。

---

### 8. 修复后验证

- [ ] Validation clean。
- [ ] CPU 帧时间下降，`vkUpdateDescriptorSets` 不再出现在主线程热点 Top5。
- [ ] 可见物体数增加时，CPU 帧时间增长明显放缓。
- [ ] RenderDoc 中每帧 descriptor update 次数从 N 降至接近 material 数量。
- [ ] GPU 不再因 CPU 提交慢而空闲等待。
- [ ] Android 低端机不再因 descriptor 更新导致 ANR。
- [ ] resize / rotation 后 descriptor cache 仍能正确失效与重建。

---

### 9. 经验抽象

Descriptor set 是 CPU 侧昂贵资源，不是 draw call 的“一次性包装纸”。设计时应遵循：

```text
Static / per-material 数据：缓存 descriptor set，按组合复用。
Dynamic / per-object 数据：使用 dynamic uniform offset、storage buffer index、push constant。
Per-frame 变化的贴图：使用 texture array 或 bindless。
```

把 descriptor update 从“每 draw”降到“每 material”或“每帧一次全局更新”，是 CPU 优化中最划算的收益之一 `[ENGINE]`。

---

### 10. 预防规则

1. 禁止在 render loop 中频繁 allocate / update descriptor set。
2. 每个 descriptor set 必须明确属于 static、dynamic 还是 transient，并有对应复用策略。
3. Per-object 数据优先使用 `VK_DESCRIPTOR_TYPE_UNIFORM_BUFFER_DYNAMIC` + dynamic offset。
4. 大量贴图切换优先使用 texture array 或 bindless descriptor indexing。
5. 引入 descriptor set cache，命中时直接复用，未命中时批量 allocate 和 update。
6. 定期用 CPU profiler 检查 `vkUpdateDescriptorSets` 耗时，设定阈值。
7. 在 CI 中限制每帧 descriptor write 数量，超过阈值阻断提交。

---

### 11. 关联 API 卡片

- `../../03_api_manual/05_descriptor/descriptor_set.md`
- `../../03_api_manual/05_descriptor/descriptor_update.md`
- `../../03_api_manual/05_descriptor/descriptor_set_layout.md`
- `../../03_api_manual/06_pipeline/pipeline_layout.md`

---

### 12. 关联 Debug Playbook

- `../../04_debug_playbooks/06_performance_symptoms/cpu_overhead_symptoms.md`
- `../../04_debug_playbooks/06_performance_symptoms/gpu_frame_time_high.md`
- `../../04_debug_playbooks/03_validation_errors/descriptor_pipeline_layout_errors.md`

---

### 13. 关联 Workflow

- `../../05_workflows/07_optimization/optimize_descriptor_updates.md`
- `../../05_workflows/06_pipeline_descriptor/add_descriptor_set.md`
- `../../05_workflows/05_resource_management/manage_frame_resources.md`


---

<a id="case-fullscreen-pass-bandwidth-high"></a>
## Case: Fullscreen Pass Bandwidth High
> **证据类型：设计示例**（合成场景；无固定设备、构建或原始 trace 与本案例绑定，文中量化叙事为合成示例数值）。结论须在目标设备同条件复测后采用，不作真实事故或实测证据。


### 0. Metadata

| 字段 | 内容 |
|---|---|
| 模块 | `06_cases` |
| 类型 | 性能 / Fullscreen Pass / 移动端 |
| 平台 | Android / Mobile |
| 严重程度 | P1 |
| 来源等级 | `[CASE] [TOOL] [ENGINE] [HEUR]` |
| 关联模块 | API Manual / Debug Playbook / Workflow |

---

### 1. 现象

开启后处理效果后，GPU frame time 明显升高。
移动端设备发热，帧率下降。
Shader ALU 看起来不复杂，但 AGI 中 bandwidth 或 render target 读写压力明显。

---

### 2. 初始上下文

- Android Vulkan 工程。
- 多个 fullscreen pass。
- 使用 offscreen render target。
- 部分 pass 使用高分辨率中间图。
- 可能包含 blur、bloom、glass、distortion、tone mapping。
- 可能存在 alpha blend 或 MSAA resolve。

---

### 3. 初始误判

最初容易怀疑：

```text
fragment shader 太复杂；
GPU 算力不够；
采样函数太慢。
```

但 AGI 证据显示主要瓶颈不是 ALU，而是 render target 读写、texture sampling、tile resolve 或 bandwidth。

---

### 4. 排查路径

1. 用 AGI 确认 GPU bound。
2. 列出所有 fullscreen pass。
3. 统计每个 pass 的 input/output 分辨率。
4. 统计 render target format。
5. 检查 texture sampling 次数。
6. 检查 load/store。
7. 检查是否存在多次 offscreen write/read。
8. 检查 alpha blend / MSAA resolve。
9. 尝试半分辨率 / quarter 分辨率验证。
10. 比较优化前后 frame time。

---

### 5. 关键证据

### AGI

观察到：

- GPU frame time 增加。
- bandwidth 相关指标偏高。
- 多个 fullscreen render pass。
- render target load/store 频繁。
- 大尺寸 offscreen attachment 读写多。

### RenderDoc

观察到：

- 多 pass 串联。
- 中间 render target 尺寸等于屏幕全分辨率。
- 某些 pass 输出马上被下一 pass 读取。
- 可能存在可合并 pass。

### Code

关键问题：

```text
多个 fullscreen pass 都使用 full resolution RGBA16F offscreen image，并且每 pass 都写回内存后再被下一 pass 采样。
```

---

### 6. 根因

根因：后处理链路中 fullscreen pass 数量多、中间 render target 分辨率和格式偏高，导致移动端 bandwidth 和 tile resolve 成本过高，而不是单纯 shader ALU 过重。

---

### 7. 修复方案

### Minimal Fix（针对根因的最小修复）

- 将部分 blur / bloom 中间 pass 降到 half / quarter resolution。
- 减少采样次数。
- 合并可合并的 fullscreen pass。
- 降低中间 RT format 精度。

### Structural Fix（结构性 / 防复发修复）

- 为后处理链路建立 pass cost 表。
- 对每个 pass 记录：
  - resolution
  - format
  - sample count
  - load/store
  - input/output
- 对移动端默认使用降分辨率中间 RT。

- 引入 render graph。
- 自动标记 transient attachment。
- 优化 load/store。
- 避免不必要的 tile resolve。
- 为效果参数设置性能档位。

---

### 8. 修复后验证

- [ ] AGI 中 GPU frame time 下降。
- [ ] bandwidth 相关指标下降。
- [ ] RenderDoc 中 pass 数量或 RT 尺寸降低。
- [ ] 视觉效果可接受。
- [ ] 长时间运行温度 / 功耗改善。
- [ ] resize / pause / resume 后仍正常。

---

### 9. 经验抽象

移动端后处理性能不能只盯 shader ALU。
Fullscreen pass 的核心成本经常来自：

```text
render target 读写
texture sampling
tile resolve
alpha blending
format 精度
pass 数量
```

---

### 10. 预防规则

1. 新增 fullscreen pass 必须评估 bandwidth。
2. blur / bloom 默认考虑 half / quarter resolution。
3. 中间 RT format 不要盲目使用高精度。
4. 可合并 pass 优先合并。
5. AGI / RenderDoc 结果必须作为性能判断证据。
6. 移动端效果必须设计性能档位。

---

### 11. 关联 API 卡片

- `../../03_api_manual/07_rendering/attachment_load_store.md`
- `../../03_api_manual/04_buffer_image_memory/image.md`
- `../../03_api_manual/06_pipeline/graphics_pipeline.md`
- `../../03_api_manual/08_synchronization/pipeline_barrier.md`

---

### 12. 关联 Debug Playbook

- `../../04_debug_playbooks/06_performance_symptoms/bandwidth_fullscreen_cost.md`
- `../../04_debug_playbooks/06_performance_symptoms/bandwidth_fullscreen_cost.md`
- `../../04_debug_playbooks/06_performance_symptoms/barrier_draw_call_stall.md`

---

### 13. 关联 Workflow

- `../../05_workflows/07_optimization/optimize_fullscreen_pass.md`
- `../../05_workflows/07_optimization/optimize_mobile_bandwidth.md`


---

<a id="case-mobile-tile-resolve-high"></a>
## Case: Mobile Tile Resolve High
> **证据类型：设计示例**（合成场景；无固定设备、构建或原始 trace 与本案例绑定，文中量化叙事为合成示例数值）。结论须在目标设备同条件复测后采用，不作真实事故或实测证据。


证据范围为设计示例。对照同像素输入与输出，确认实际采用的 attachment 路径和采集窗口。缺少可关联的外部流量计数时只报告已测时间；目标设备的物理流量、热稳态和显示需要独立证据。

### 0. Metadata

| 字段 | 内容 |
|---|---|
| 模块 | `06_cases` |
| 类型 | 性能 / Mobile / Bandwidth / Tile |
| 平台 | Android |
| 严重程度 | P1 |
| 来源等级 | `[CASE] [TOOL] [ENGINE] [ANDROID]` |
| 关联模块 | API Manual / Debug Playbook / Workflow |

---

### 1. 现象

- 在 Android 高端机上流畅，在中低端 Mali / Adreno 设备上发热严重、掉帧。
- 相同画面在不同设备上可能呈现不同的 CPU/GPU 等待与散热行为。跨设备帧时间只用于提出排查假设。
- 降低 shader 复杂度、减少 overdraw 后改善有限。
- 设备背面明显发热，长时间运行后出现 thermal throttling，帧率阶梯式下降。

---

### 2. 初始上下文

- 平台：Android。按实际 GPU 型号、代际、驱动和可采集计数器登记设备。品牌本身不决定该场景采用何种 tile 路径。
- 渲染管线包含多个 offscreen pass：shadow map、G-Buffer、SSAO、blur、tonemapping 等。
- 每个 offscreen pass 使用独立的 color / depth attachment，render pass 之间通过 image barrier 衔接。
- 部分 pass 的 `loadOp` / `storeOp` 使用默认值，未针对 TBDR 优化。
- 未使用 subpass dependency 合并多个写入/读取步骤。
- 开启了 MSAA，但没有使用 resolve attachment 或 tile-local resolve。

---

### 3. 初始误判

最初容易怀疑：

```text
Fragment shader ALU 太重；
Overdraw 过高；
贴图采样带宽太大；
CPU 提交太慢导致 GPU 饿死；
驱动对某个 extension 支持不好。
```

如果运行时外部流量偏高且捕获显示多个中间附件需要跨 pass 保留，可把附件搬运列为候选解释。捕获中的 store/resolve 声明只能定位逻辑操作，实际外部搬运需要对齐目标设备计数器与对照运行。

---

### 4. 排查路径

1. 用 AGI 捕获一帧，查看 `External Memory Read Bandwidth` / `External Memory Write Bandwidth` counter。
2. 在同一目标设备固定输入、画质、分辨率和采样窗口，对照两条附件路径。跨设备结果另记。
3. 在 RenderDoc 中检查每个 render pass 的 `loadOp` / `storeOp` / `stencilStoreOp` 设置。
4. 统计附件保留和再次读取的逻辑需求，并按时间窗核对实际流量。
5. 检查是否使用了 `STORE` + `LOAD` 组合，而没有使用 `DONT_CARE` / `CLEAR`。
6. 检查 MSAA color / depth 的 resolve 方式：是 tile-local resolve 还是写入系统内存后再 resolve。
7. Mali Offline Compiler 用于目标 GPU 的离线 shader 估算。运行时流量使用目标设备实际提供的 Streamline、AGI 或等价计数器，记录计数定义和有效采样范围。[Arm Mali Offline Compiler](https://developer.arm.com/Tools%20and%20Software/Mali%20Offline%20Compiler)
8. 临时将部分 offscreen pass 合并为 subpass，复测 bandwidth 变化。

---

### 5. 关键证据

### Validation Layer

- 通常无 error；若 store/load 组合导致 layout mismatch 会报 `SYNC-HAZARD` 或 image layout 错误。
- 过度 store 本身不会触发 validation，需要依赖工具 counter `[TOOL]`。

### RenderDoc / AGI

- 硬件流量计数器存在时，对照同设备相同负载的外部 read/write bytes 或带宽，并标明单位与时间窗。
- RenderDoc 的附件状态、资源使用和 Pixel History 用于确认逻辑写入、读取和内容。物理访存和 tile 驻留由适用的设备测量验证。
- 关键 resource：offscreen color images、depth stencil images、MSAA resolve targets。

### Log / Code

- 关键代码模式：

```text
// 默认 store，导致 tile memory flush
VkAttachmentDescription colorAtt = {};
colorAtt.loadOp  = VK_ATTACHMENT_LOAD_OP_CLEAR;
colorAtt.storeOp = VK_ATTACHMENT_STORE_OP_STORE;  // 核对是否有后续消费者

// 下一 pass 又重新 load
depthAtt.loadOp  = VK_ATTACHMENT_LOAD_OP_LOAD;
depthAtt.storeOp = VK_ATTACHMENT_STORE_OP_STORE;
```

- 仅作报告格式示例（合成数值，计数器实际可用性按目标查询）：

```text
External Memory Read:  4.2 GB/s
External Memory Write: 3.8 GB/s
Tile Read:             0.9 GB/s
Tile Write:            1.1 GB/s
```

---

### 6. 根因

待验证假设：跨 pass 保留和读取 color/depth 增加外部流量。若调整保留策略后外部流量、pass 耗时和画面都符合预期，该解释更可信；若只有 shader 时间变化或缺少硬件轨道，分别保留其他解释和缺测项。

---

### 7. 修复方案

### Minimal Fix（针对根因的最小修复）

- 对不需要 downstream 读取的 render target，将 `storeOp` 改为 `VK_ATTACHMENT_STORE_OP_DONT_CARE`。
- 对临时 depth buffer，在 render pass 结束时不 store depth。
- 避免在相邻 pass 之间对同一张 image 做 `STORE` → `LOAD`。

### Structural Fix（结构性 / 防复发修复）

- framebuffer-local 读写可比较 subpass/input attachment、已启用且附件满足条件的 dynamic rendering local read，以及 sampled-image 路径。实现是否留在片上按目标测量。
- 对 MSAA，比较合法 attachment resolve 与其他适用路径的画面、外部流量和 pass 成本。
- 中间结果生命周期允许时考虑 transient attachment；lazily allocated memory 需有相容的内存类型，收益需实测。[Khronos Subpasses 样例](https://docs.vulkan.org/samples/latest/samples/performance/subpasses/README.html)

- 建立 RenderGraph，自动识别 transient resource 并分配 transient attachment。
- 在 material/postprocess 系统中显式声明 attachment 的 downstream 使用意图，驱动 store/load 决策。
- CI 中集成 AGI bandwidth counter 阈值检查，对每 GB/s 开销做回归测试。
- 针对 Mali / Adreno / PowerVR 分别设定 bandwidth 预算，并定期校准。

---

### 8. 修复后验证

- [ ] Validation clean。
- [ ] AGI 中 `External Memory Read/Write Bandwidth` 显著下降。
- [ ] 中低端 Android 设备发热降低，thermal throttling 出现时间延后。
- [ ] GPU frame time 下降并趋于稳定。
- [ ] 画面正确，没有因 `DONT_CARE` 导致的 artifact。
- [ ] MSAA resolve 结果正确，边缘无抖动。
- [ ] 多分辨率、多 GPU 品牌下 bandwidth 均在预算内。

---

### 9. 经验抽象

先按下游消费者决定附件的保留策略，再分别测量 shader、附件流量和关键路径成本：

```text
这个 render target 是否会被下一 pass 读取？
是否可以把消费它的 pass 合并为 subpass？
是否可以使用 transient attachment？
MSAA resolve 是否发生在 tile 内？
```

每一张 intermediate image 的 store 都可能是一次外部内存写，必须给出明确理由 `[ENGINE]` `[ANDROID]`。

---

### 10. 预防规则

1. 每个 attachment 的 `loadOp` / `storeOp` 必须根据 downstream 使用意图填写，禁止默认 `STORE`。
2. 不会被下游读取的 intermediate attachment 必须使用 `DONT_CARE` 或 transient attachment。
3. 相邻 pass 读写同一张 image 时，优先合并为 subpass 或使用 input attachment。
4. MSAA color / depth 必须使用 resolve attachment 在 tile 内完成 resolve。
5. 移动平台必须使用 `VK_IMAGE_USAGE_TRANSIENT_ATTACHMENT_BIT` 管理短期中间资源。
6. 在 AGI / Mali Streamline 中设定每帧 external bandwidth 预算，并做持续回归。
7. 新增后处理 pass 时必须评估其带来的 tile resolve / store 成本。

---

### 11. 关联 API 卡片

- `../../03_api_manual/04_buffer_image_memory/image.md`
- `../../03_api_manual/08_synchronization/pipeline_barrier.md`
- `../../03_api_manual/08_synchronization/image_memory_barrier.md`
- `../../03_api_manual/03_command_buffer/queue_submit.md`

---

### 12. 关联 Debug Playbook

- `../../04_debug_playbooks/06_performance_symptoms/bandwidth_fullscreen_cost.md`
- `../../04_debug_playbooks/06_performance_symptoms/bandwidth_fullscreen_cost.md`
- `../../04_debug_playbooks/06_performance_symptoms/gpu_frame_time_high.md`

---

### 13. 关联 Workflow

- `../../05_workflows/07_optimization/optimize_mobile_bandwidth.md`
- `../../05_workflows/07_optimization/optimize_fullscreen_pass.md`
- `../../05_workflows/02_render_pass_effects/add_postprocess_pass.md`


---

<a id="case-pipeline-creation-stutter"></a>
## Case: Pipeline Creation Stutter
> **证据类型：设计示例**（合成场景；无固定设备、构建或原始 trace 与本案例绑定，文中量化叙事为合成示例数值）。结论须在目标设备同条件复测后采用，不作真实事故或实测证据。


### 0. Metadata

| 字段 | 内容 |
|---|---|
| 模块 | `06_cases` |
| 类型 | 性能 / Pipeline / Stutter |
| 平台 | 通用 / Android |
| 严重程度 | P0 |
| 来源等级 | `[CASE] [TOOL] [ENGINE] [SPEC]` |
| 关联模块 | API Manual / Debug Playbook / Workflow |

---

### 1. 现象

- 游戏运行时偶发卡顿（hitch），首次进入新场景、首次切换武器、首次开启新特效时尤为明显。
- 卡顿只发生一次，之后同样效果再次使用不再卡顿。
- CPU 帧时间在卡顿时从 8 ms 跳到 80 ms 以上，GPU 帧时间正常。
- 低端 Android 设备上，首次遇到某个 shader variant 时甚至会 ANR。

---

### 2. 初始上下文

- 平台：Android / Windows / Linux 均可能发生，Android 低端机更明显。
- Vulkan 1.1/1.2，使用 `vkCreateGraphicsPipelines` 运行时创建 pipeline。
- Shader 在加载时只编译为 `VkShaderModule`，但 pipeline 按需求懒创建。
- 材质系统支持大量 shader variant（multi_compile / keyword）。
- 未使用 `VK_EXT_graphics_pipeline_library` 或 `VK_KHR_pipeline_executable_properties`。
- Pipeline cache 文件未持久化或持久化策略不完善。

---

### 3. 初始误判

最初容易怀疑：

```text
Shader 实时编译耗时；
贴图首次上传导致 stall；
GC / 内存分配造成卡顿；
CPU culling 或物理计算阻塞；
磁盘 IO 导致阻塞。
```

但 CPU profiler 显示耗时集中在 `vkCreateGraphicsPipelines`；RenderDoc 中卡顿帧正好对应某个新 pipeline 首次绑定。后续确认是 pipeline 运行时创建导致的瞬时 CPU 阻塞 `[TOOL]`。

---

### 4. 排查路径

1. 用 Tracy / Perfetto / Android Studio CPU Profiler 捕获卡顿帧。
2. 定位主线程耗时最长的调用，确认是否为 `vkCreateGraphicsPipelines`。
3. 查看该帧首次出现的 shader / material / keyword 组合。
4. 检查 `VkPipelineCache` 是否启用，以及是否从磁盘加载了缓存数据。
5. 统计一局游戏中首次出现的 pipeline 数量，评估预热缺失范围。
6. 用 `VK_KHR_pipeline_executable_properties`（如可用）查看 driver 内部编译阶段耗时。
7. 临时在启动时预创建所有已知 pipeline，验证卡顿是否消失。

---

### 5. 关键证据

### Validation Layer

- 通常无 error。
- 若 pipeline cache 数据格式不兼容，可能报 `VK_PIPELINE_COMPILE_REQUIRED` 或缓存加载失败（视扩展而定）`[SPEC]`。

### RenderDoc / AGI

- CPU Profiler：卡顿帧中 `vkCreateGraphicsPipelines` 耗时 50～200 ms。
- RenderDoc：卡顿帧首次出现某个 pipeline 的 `vkCmdBindPipeline`，之前的帧不存在该 pipeline。
- AGI CPU Timeline：主线程在 pipeline creation 期间无其他工作，GPU 处于等待状态。
- 关键 resource：`VkPipelineCache`、`VkShaderModule`、pipeline layout、每个 material 对应的 `VkPipeline`。

### Log / Code

- 关键代码模式：

```text
void drawMaterial(Material* mat) {
    if (!mat->pipeline) {
        VkGraphicsPipelineCreateInfo ci = mat->buildCreateInfo();
        vkCreateGraphicsPipelines(device, cache, 1, &ci, nullptr, &mat->pipeline);
    }
    vkCmdBindPipeline(cmd, VK_PIPELINE_BIND_POINT_GRAPHICS, mat->pipeline);
    vkCmdDrawIndexed(cmd, ...);
}
```

- 启动日志：

```text
Pipeline cache loaded: 0 bytes (首次安装无缓存)
First draw of shader "Particles_Additive_Soft": vkCreateGraphicsPipelines = 120 ms
```

---

### 6. 根因

根因：渲染管线在运行时按需创建 `VkPipeline`，而 driver 编译/链接 pipeline 是同步 CPU 操作，首次调用时阻塞主线程，造成帧时间尖峰 `[ENGINE]`。

---

### 7. 修复方案

### Minimal Fix（针对根因的最小修复）

- 确保启用 `VkPipelineCache`，并在启动时从磁盘加载缓存、退出时保存缓存。
- 对已知会在当前关卡使用的 material / shader variant，在加载界面或启动阶段预创建对应 pipeline。
- 避免在 render loop 中首次调用 `vkCreateGraphicsPipelines`。

### Structural Fix（结构性 / 防复发修复）

- 在后台线程异步创建 pipeline，主线程在 pipeline ready 前使用 fallback pipeline 或跳过渲染。
- 使用 `VK_EXT_pipeline_creation_cache_control` 的 `VK_PIPELINE_CREATE_FAIL_ON_PIPELINE_COMPILE_REQUIRED_BIT`，将同步编译失败转换为可异步处理的 `VK_PIPELINE_COMPILE_REQUIRED`。
- 建立 shader variant 预热清单，按关卡/场景预编译。
- 使用 `VK_EXT_graphics_pipeline_library` 将 vertex input、fragment output、pre-rasterization、fragment shader 分阶段缓存，减少完整 pipeline 创建耗时 `[SPEC]`。

- 建立 pipeline 预热系统：根据关卡、角色、特效配置自动生成预热列表，在加载时异步编译。
- CI 中跑全量 shader variant 离线编译，生成稳定的 pipeline cache 文件并随包发布。
- 运行时监控首次出现的 pipeline，记录到 telemetry，用于补充预热列表。
- 对无法预热的动态组合，提供显式异步创建机制并给出视觉 fallback。

---

### 8. 修复后验证

- [ ] Validation clean。
- [ ] 新场景 / 新特效首次出现时无帧时间尖峰。
- [ ] CPU profiler 中 `vkCreateGraphicsPipelines` 不出现在主线程 render loop。
- [ ] Pipeline cache 文件加载成功且命中率高。
- [ ] Android 低端机不再因 pipeline 创建导致 ANR。
- [ ] 异步创建 pipeline 时有合理的 fallback，画面无突兀变化。
- [ ] 应用更新或驱动更新后，pipeline cache 能正确失效并重建。

---

### 9. 经验抽象

Pipeline 创建不是免费的。Shader module 编译只是把 SPIR-V 加载进 driver，真正的开销在 graphics pipeline 创建时的 driver 内部优化/编译。关键规则：

```text
已知 pipeline：离线或加载时预创建。
未知 pipeline：异步创建 + fallback。
Pipeline cache：必须持久化、随包发布、版本化失效。
```

把 pipeline creation 从“首次使用”移到“首次需要之前”，是消除运行时卡顿最有效的手段之一 `[ENGINE]`。

---

### 10. 预防规则

1. 禁止在 render loop 中同步调用 `vkCreateGraphicsPipelines`。
2. 每个 shader variant 必须有明确的创建时机：启动预热、关卡加载、后台异步。
3. `VkPipelineCache` 必须启用，并在应用退出时保存、启动时加载。
4. Pipeline cache 文件必须做版本校验（driver version、app version、shader hash），失效后重新生成。
5. CI 必须离线编译所有已知 shader variant 并生成可发布的 pipeline cache。
6. 对无法预热的动态组合，使用异步创建 + fallback，禁止阻塞主线程。
7. 使用 `VK_EXT_graphics_pipeline_library` 拆分 pipeline 阶段，提高缓存命中率。
8. 运行时 telemetry 记录首次出现的 pipeline，用于补充预热清单。

---

### 11. 关联 API 卡片

- `../../03_api_manual/06_pipeline/graphics_pipeline.md`
- `../../03_api_manual/06_pipeline/shader_module.md`
- `../../03_api_manual/06_pipeline/pipeline_layout.md`
- `../../03_api_manual/09_debug_validation/validation_layer.md`

---

### 12. 关联 Debug Playbook

- `../../04_debug_playbooks/06_performance_symptoms/gpu_frame_time_high.md`
- `../../04_debug_playbooks/02_crash_hang/device_lost.md`
- `../../04_debug_playbooks/03_validation_errors/validation_error_decode.md`

---

### 13. 关联 Workflow

- `../../05_workflows/07_optimization/reduce_pipeline_creation_stutter.md`
- `../../05_workflows/06_pipeline_descriptor/add_graphics_pipeline.md`
- `../../05_workflows/01_renderer_setup/setup_instance_device_queue.md`


---

<a id="gpu-driven-fair-baseline"></a>
<a id="case-gpu-driven-fair-baseline"></a>
## Case: GPU-driven变慢不等于实现无价值
> **证据类型：设计示例**（合成场景；无固定设备、构建或原始 trace 与本案例绑定，文中量化叙事为合成示例数值）。结论须在目标设备同条件复测后采用，不作真实事故或实测证据。


### 0. Metadata

来源等级：[ENGINE] 设计案例；非历史Live答案、非用户事故实测。

### 1. 现象

CPU单物体draw与GPU compact相比很快，但合理CPU instancing反而更快；此为受控设计案例，没有虚构帧率或设备。

### 2. 初始上下文

目标版本/设备features、scene seed、shader/资源generation与queue关系均需实际记录。

### 3. 初始误判

不能把不公平CPU基线当收益，也不能只测cull dispatch不计reset/HiZ/compact/barrier/draw。

### 4. 排查过程

保持材质/LOD/分辨率/可见集，比较CPU合批、固定槽、Count，逐开LOD/HiZ，多规模多可见率。

### 5. 根因候选

只在调用点、数据与时序证据吻合后确认；不凭症状自动判驱动缺陷。

### 6. 关键证据

读取路径/版本/hash、资源范围/owner/completion和原始失败日志；实验fixture与生产代码证据分开。

### 7. 修复方案

保留更快的合法路径与可切换策略；取消通用async百分比阈值，按全帧、热状态与内存实测选择。

### 8. 验证方式

报告CPU/GPU分项与全帧、readback/validation开销、误差；软件GPU只作集成证据，Android性能待真机。

### 9. 可复用经验

能力查询、结果正确性、性能收益是三个不同结论。

### 10. 适用条件

已有Vulkan渲染器的Shader/资源/GPU-driven增量实现。

### 11. 不适用情况

不要求引入完整新RHI，不借设计案例声称Live或移动端验收通过。

### 12. 关联工作流

[权威合同](../../05_workflows/07_optimization/optimize_frame_time.md#scaled-rendering-ab)。

<a id="hybrid-quality-evidence"></a>
## 移动混合画质证据案例边界

本段是公开资料的工程解读与待验证设计，不是本地事故复现或性能实测。[VENDOR][ENGINE]

- Arm 2026-10-22 的 Moku/Mali G2 foliage OMM 文章强调 alpha-masked 内容及匹配负载。它支持设计 OMM A/B，但不能推导所有 RT 手机、query-only 路径或透明混合均加速。
- AMD 2026-09-17 tetrahedral cage 文章讨论动态 BVH 内存/更新成本；桌面负载不外推手机。本版先做 conventional rebuild/update、静态共享和动画 LOD，不移植 cage。
- NVRHI #165 是 query-only 被引入 SBT/RT stage 的公开问题报告，不能当本地复现或已修复事实。合法性由固定 Spec/Registry 判断。

参考：[Arm OMM](https://developer.arm.com/community/arm-community-blogs/b/mobile-graphics-and-gaming-blog/posts/reducing-ray-traced-shadow-costs-for-foliage-with-omm-moku-results-on-arm-mali-g2)、[AMD BVH](https://gpuopen.com/learn/how-tetrahedral-cages-significantly-reduce-bvh-memory-usage/)、[NVRHI #165](https://github.com/NVIDIA-RTX/NVRHI/issues/165)。原始日期/更新日期/本轮核验状态在配对 tests ledger；网页更新不是功能首次发布。

本地 Hybrid Quality Lab 设计：简化庭院、动画物体、alpha-cutout、反射表面、屏外投影者、移动灯光与第二 View；固定静止/平移/cut/曝光/scale/pause/销毁恢复序列。[质量协议](../../05_workflows/07_optimization/optimize_frame_time.md#quality-budget-tiers) 将 CPU 状态、Shader 编译、真实 Vulkan、Live 模型、Android 图像/持续热/功耗分开。缺设备/模型记录 BLOCKED/UNSUPPORTED，不填虚构 PASS。


<a id="transparent-coverage-synthetic"></a>
## Synthetic：点数下降但覆盖与误差上升

这是设计的可复现实验，不是已发生的手机事故或性能结果。[ENGINE]
输入两份同场景合成 GS：A 多个小点，B 点数更少但投影更大；固定 camera/曝光/质量，输出 visible count、clipped quad/ellipse area、layer histogram、projection/sort/raster/resolve 时间和线性颜色/T误差。另设大量低 alpha 层比较 RGBA8/受支持FP16，分别模拟输入量化和逐层存储。

预期判断不是固定加速比例：B 可能排序更便宜而 raster 更贵；FP16 改善某些误差但不是零误差。若合并损伤前景/轮廓/移动视差则拒绝该LOD；远背景低视差可候选但必须多视点验证。能力、同步、退休与回退依 [覆盖预算](../../05_workflows/07_optimization/optimize_mobile_bandwidth.md#coverage-budget)。CPU oracle、shader 编译、Vulkan 与移动设备各自记录实际状态，未运行不称 PASS。

<a id="simulation-measurement-cases"></a>
## 仿真测量反例与来源边界

[Textile-Wave固定README](https://github.com/igor-polev/textile-wave/blob/c9afe32aed360acb6e1c45092ff8b0ab3c096701/README.md) 的报告提交日期2026-10-20，正文标记10-21测量，两日期分别保留；作者报告未独立复现，WebGPU不是Vulkan或Android证据。CPU完成等待可能混入排队延迟，用它自动减少substeps会同时改变数值质量，不能宣称纯GPU优化。[ENGINE]

按 [仿真预算](../../05_workflows/07_optimization/optimize_frame_time.md#simulation-cost-quality-budget) 固定h/算法/误差/热状态，分项测solver、normal/bounds、等待与全帧；没有timestamp或真机则标未验证。社区性能报告是测量假设来源，不是本仓实测成绩。
