# API Card: vkCmdPipelineBarrier

## 0. Metadata

| 字段 | 内容 |
|---|---|
| 模块 | `03_api_manual` |
| 分类 | 同步链 |
| Vulkan 对象 | `VkMemoryBarrier` / `VkBufferMemoryBarrier` |
| 常用 API | `vkCmdPipelineBarrier` |
| 适用平台 | 通用 |
| 来源等级 | `[SPEC] [TOOL] [ENGINE]` |
| 适用 Vulkan 版本 | Vulkan 1.0 |

---

## 1. 一句话定位

`vkCmdPipelineBarrier` 是同一条 queue 内建立执行依赖与 memory dependency 的命令，通过 source/destination stage mask 和 access mask 控制前后命令的可见性，是资源状态转换和读写顺序的核心工具。[SPEC]

---

## 2. 所属对象链路

```text
上游 GPU 命令（producer）
→ vkCmdPipelineBarrier (srcStage / srcAccess → dstStage / dstAccess)
→ 下游 GPU 命令（consumer）
```

### 上游依赖

- 已处于 recording 状态的 command buffer。[SPEC]
- Producer 命令已录制到同一 command buffer 或同一 queue 的先前提交中。[SPEC]
- 要同步的资源（buffer / image）已创建并绑定内存。[SPEC]

### 下游影响

- Consumer 命令在 barrier 定义的 stage 才能开始执行，并能看到 producer 写入的 memory。[SPEC]
- 影响同一条 queue 内后续命令的执行时序和缓存一致性。[SPEC]

---

## 3. 核心对象与 API

### 核心 Vulkan 对象

- `VkMemoryBarrier`
- `VkBufferMemoryBarrier`
- `VkPipelineStageFlags`
- `VkAccessFlags`

### 常用 API

| API | 作用 |
|---|---|
| `vkCmdPipelineBarrier` | 在 command buffer 中插入 execution + memory dependency。[SPEC] |

### 相关扩展 / 版本

- Vulkan 1.0 核心。
- `VK_KHR_synchronization2` / Vulkan 1.3 提供更细粒度的 `vkCmdPipelineBarrier2` 与 `VkPipelineStageFlags2` / `VkAccessFlags2`。[SPEC]

---

## 4. 标准使用流程

```text
确定 producer 阶段（如 COLOR_ATTACHMENT_OUTPUT）和 access（如 COLOR_ATTACHMENT_WRITE）
→ 确定 consumer 阶段（如 FRAGMENT_SHADER）和 access（如 SHADER_READ）
→ 确定是否需要 global memory barrier、buffer barrier 或 image barrier
→ 在 producer 与 consumer 命令之间调用 vkCmdPipelineBarrier
→ 继续录制 consumer 命令
```

---

## 5. 关键字段

| 字段 | 专家关注点 | 常见错误 |
|---|---|---|
| `srcStageMask` | Producer 完成其工作的 pipeline stage；barrier 只保证该 stage 之前的命令顺序。[SPEC] | 使用 `ALL_COMMANDS_BIT` 作为通用 src stage 导致过度同步。[HEUR] |
| `dstStageMask` | Consumer 开始其工作的 pipeline stage；barrier 只阻塞到该 stage。[SPEC] | Stage 过早导致性能下降，或过晚导致 consumer 看到旧数据。[TOOL] |
| `srcAccessMask` | Producer 对 memory 的写入类型；决定哪些写入需要 flush。[SPEC] | srcAccess 为空或遗漏 `MEMORY_WRITE_BIT`，导致写入对 consumer 不可见。[TOOL] |
| `dstAccessMask` | Consumer 对 memory 的读取/写入类型；决定哪些读取需要 invalidate。[SPEC] | dstAccess 与 consumer 实际 access 不一致，导致缓存未失效。[TOOL] |
| `dependencyFlags` | `VK_DEPENDENCY_BY_REGION_BIT` 允许 per-region 依赖，常用于 subpass/attachment 同步。[SPEC] | 在 buffer / 全局 barrier 中误用 `BY_REGION_BIT`，该 bit 对 non-attachment 资源无效。[TOOL] |
| `bufferMemoryBarrierCount` / `pBufferMemoryBarriers` | 针对特定 buffer range 的同步；包含 `srcQueueFamilyIndex` / `dstQueueFamilyIndex` 用于 queue family ownership transfer。[SPEC] | offset/size 越界或 queue family index 填写错误；VK_WHOLE_SIZE 不引入通用 offset 对齐要求。[TOOL] |
| `memoryBarrierCount` / `pMemoryBarriers` | 全局 memory barrier，作用于所有受 src/dst access mask 影响的资源。[SPEC] | 滥用全局 barrier 导致不必要的缓存刷新，移动端性能下降。[ENGINE] |

---

## 6. 正确性检查点

### 创建阶段

- [ ] 是否明确 producer / consumer 的 pipeline stage？
- [ ] srcAccess / dstAccess 是否与实际读写匹配？
- [ ] 是否需要 image barrier（见 image_memory_barrier.md）？

### 使用阶段

- [ ] Barrier 是否放在 producer 命令之后、consumer 命令之前？
- [ ] 是否在 render pass 内部错误使用了 `vkCmdPipelineBarrier`？（render pass 内通常使用 subpass dependency）[SPEC]
- [ ] Queue family ownership transfer 是否成对出现？

### 销毁阶段

- 该命令本身无独立销毁阶段；依赖 command buffer 完成与 fence 保证资源生命周期。[SPEC]

---

## 7. 高频错误

1. `srcAccessMask` 不包含 producer 实际使用的 access flag，导致 consumer 读脏数据。[TOOL]
2. `dstStageMask` 设为 `TOP_OF_PIPE_BIT`，通常过度阻塞执行，且不能为 consumer 的具体读取提供正确访问作用域；不是天然漏掉执行等待。[TOOL]
3. 过度使用 `VK_PIPELINE_STAGE_ALL_COMMANDS_BIT` 和 `VK_ACCESS_MEMORY_READ_BIT | VK_ACCESS_MEMORY_WRITE_BIT` 作为通用配对，造成性能严重下降。[HEUR]
4. 在 render pass 内部用 pipeline barrier 替代 subpass dependency 处理 attachment 同步。[TOOL]
5. Buffer barrier 的 offset/size 未按 `minMemoryMapAlignment` / `nonCoherentAtomSize` 对齐。[TOOL]
6. 跨 queue family transfer 只发了 release barrier 未发 acquire barrier，或 family index 填错。[TOOL]

---

## 8. Debug 检查路径

### Validation Layer

- stage/access 组合必须匹配，stage 必须满足设备 feature 和 command pool queue family 能力；逐条检查官方 Valid Usage。 [官方 vkCmdPipelineBarrier 参考页](https://docs.vulkan.org/refpages/latest/refpages/source/vkCmdPipelineBarrier.html)。[SPEC]
- BY_REGION_BIT 表示 framebuffer-local dependency；render pass 内的 barrier 还必须满足 self-dependency、stage/access 和 framebuffer-space 限制。 [官方 vkCmdPipelineBarrier 参考页](https://docs.vulkan.org/refpages/latest/refpages/source/vkCmdPipelineBarrier.html)。[SPEC]
- `VUID-vkCmdPipelineBarrier-bufferMemoryBarrierCount-01178`：在使用 VkRenderPass 对象的 render pass instance 内调用时，不能包含 buffer memory barriers。 [官方 vkCmdPipelineBarrier 参考页](https://docs.vulkan.org/refpages/latest/refpages/source/vkCmdPipelineBarrier.html)。[SPEC]
- offset 必须小于 buffer 大小；size 为 VK_WHOLE_SIZE 或大于 0 且不超过 buffer 大小减去 offset。这里不是一条通用 offset/size 对齐规则。 [官方 VkBufferMemoryBarrier 参考页](https://docs.vulkan.org/refpages/latest/refpages/source/VkBufferMemoryBarrier.html)。[SPEC]

### RenderDoc / AGI

- RenderDoc 可展示 barrier 在 command buffer 中的位置及 stage/access mask。[TOOL]
- AGI 可分析 barrier 是否造成 GPU 空闲气泡（bubble）。[TOOL]

### 日志 / 代码检查

- 检查 producer 与 consumer 的 stage / access 是否一一对应。
- 检查 barrier 是否被重复插入（如每 draw call 一次）。
- 检查 buffer barrier 的 offset/size 计算。

---

## 9. 生命周期风险

### 创建时机

- 该命令在 command buffer 录制时动态插入；无独立创建开销。[SPEC]

### 使用时机

- 在需要同步两个 GPU 命令之间使用；通常是 resource producer→consumer 的边界。[SPEC]

### 销毁时机

- 随 command buffer reset / free 而失效；barrier 本身不持有对象引用。[SPEC]

### in-flight 风险

- Barrier 只作用于录制它的 command buffer 内部及同一 queue 的提交顺序；不改变其他 queue 的行为。[SPEC]

---

## 10. 同步风险

### CPU-GPU 同步

- `vkCmdPipelineBarrier` 不涉及 CPU 同步；CPU 侧等待应使用 fence 或 timeline semaphore。[SPEC]

### GPU-GPU 同步

- 同 queue 内建立 execution dependency。[SPEC]
- 跨 queue 同步需配合 semaphore，pipeline barrier 无法跨越 queue。[SPEC]

### 资源访问同步

- Global memory barrier：影响所有 memory 访问。[SPEC]
- Buffer memory barrier：针对特定 buffer range。[SPEC]
- Image memory barrier：见 `image_memory_barrier.md`。[SPEC]
- Access mask 必须成对正确：`srcAccess` 描述 producer 写入，`dstAccess` 描述 consumer 读取/写入。[SPEC]

---

## 11. Android 注意点

- 移动端 Tile-based GPU 对 barrier 和 attachment layout transition 敏感；尽量减少每帧全屏 image 的 barrier 次数。[ANDROID][ENGINE]
- 全局 memory barrier 会触发广泛的缓存刷新，在带宽受限的移动设备上代价高；优先使用 buffer/image barrier 精确限定范围。[ENGINE][ANDROID]

---

## 12. 性能注意点

### CPU 侧

- `vkCmdPipelineBarrier` 录制本身开销较低，但设计不良的 barrier 会显著限制 GPU 并行度。[ENGINE]

### GPU 侧

- 过宽的 stage mask（如 `ALL_COMMANDS_BIT`）会让 GPU 流水线排空，形成气泡。[HEUR]
- 不必要的 `MEMORY_READ/WRITE` access mask 会增加 cache flush/invalidate 开销。[ENGINE]

### 移动端

- Tile-based GPU 上，render pass 外的 image layout transition 会触发 resolve/store，代价高；应尽量在 subpass dependency 中完成 attachment 同步。[ENGINE][ANDROID]
- 避免每帧对大量 buffer 做 barrier；合并同类 barrier 或改用 event 降低提交复杂度。[ENGINE]

---

## 13. 专家经验

**经验**：
写 barrier 时先回答四个问题：谁写（producer stage/access）、写什么资源、谁读（consumer stage/access）、读什么资源。不要把 `ALL_COMMANDS_BIT` 和 `MEMORY_READ/WRITE` 当作默认安全值；在性能敏感路径上，精确的 stage/access 是 GPU 并行度的关键。

**适用条件**：
同 queue 内 producer-consumer 资源依赖、buffer 读写切换、compute dispatch 之间的数据传递。

**不适用情况**：
跨 queue 同步（用 semaphore）；CPU 需要知道完成时机（用 fence/timeline semaphore）；只需要事件点同步且希望减少 command buffer 膨胀（用 event）。

**来源**：`[ENGINE][SPEC]`

---

## 14. 相关 API 卡片

- `image_memory_barrier.md`
- `event.md`
- `synchronization2.md`
- `semaphore.md`
- `fence.md`
- `../04_buffer_image_memory/buffer.md`
- `../04_buffer_image_memory/image.md`

---

## 14.5 Vulkan 1.4 变更

Vulkan 1.4 对 Pipeline Barrier 的主要变更：

### Synchronization2 promote 为 mandatory feature

1.4 设备保证支持 `vkCmdPipelineBarrier2` / `VkDependencyInfo`；但 mandatory feature 仍需通过 `VkPhysicalDeviceVulkan13Features.synchronization2 = VK_TRUE`（1.3 promote，**不在 Vulkan14Features**）显式启用后才能使用 sync2 API，启用后无需 fallback 到 `vkCmdPipelineBarrier`。[SPEC]

### maintenance6 简化

`VK_KHR_maintenance6` 在 1.4 中提升，涉及内存绑定状态、bind/push 命令与 descriptor 等能力。Barrier 的 stage/access、队列及资源范围继续按 Synchronization2 及实际启用的功能判断。[SPEC]

使用 cooperative-vector matrix conversion 时，1.4.370 的 Sync2 transfer access 组合列出 EXT 转换 stage 名称。按目标规范和启用路径查合法组合，旧版本的 NV 名称与检查继续按原版本解释。[SPEC]

### 推荐 barrier 策略

- 1.4 设备统一使用 `vkCmdPipelineBarrier2`。[ENGINE]
- `VkMemoryBarrier2` 的 stage/access flag 比 1.0 版本更精确。[SPEC]
- 与 timeline semaphore 配合可实现跨帧依赖。[ENGINE]

---

## 15. 需要回查官方文档的情况

1. 具体 pipeline stage 与 access flag 的合法组合表。
2. `VK_DEPENDENCY_BY_REGION_BIT` 在 attachment 同步中的精确语义。
3. Queue family ownership transfer 的 release/acquire barrier 顺序及 family index 规则。
4. `VK_ACCESS_MEMORY_READ_BIT` / `VK_ACCESS_MEMORY_WRITE_BIT` 与具体 access flag 的等价关系。
5. Vulkan 1.3 / synchronization2 中 `VkMemoryBarrier2` / `VkBufferMemoryBarrier2` 的扩展 access flag 语义。

<a id="as-build-query-dependencies"></a>
## AS build 与 Query 的真实依赖

下表为 Sync2 的 stage/access 简写；完整枚举分别加 `VK_PIPELINE_STAGE_2_` / `VK_ACCESS_2_` 及对应 `_BIT`/`_BIT_KHR`。仅在支持并启用的路径使用；legacy 做等价映射。[SPEC]

| Producer | Consumer | src stage / access | dst stage / access |
|---|---|---|---|
| copy geometry/instances | build 读取输入 | COPY / TRANSFER_WRITE | ACCELERATION_STRUCTURE_BUILD_KHR / SHADER_READ |
| compute 蒙皮 | BLAS 读取顶点 | COMPUTE_SHADER / SHADER_WRITE | ACCELERATION_STRUCTURE_BUILD_KHR / SHADER_READ |
| BLAS build | TLAS 读取 BLAS | ACCELERATION_STRUCTURE_BUILD_KHR / ACCELERATION_STRUCTURE_WRITE_KHR | ACCELERATION_STRUCTURE_BUILD_KHR / ACCELERATION_STRUCTURE_READ_KHR |
| build/compact copy | compute query | ACCELERATION_STRUCTURE_BUILD_KHR / ACCELERATION_STRUCTURE_WRITE_KHR | COMPUTE_SHADER / ACCELERATION_STRUCTURE_READ_KHR |
| build/compact copy | fragment query | ACCELERATION_STRUCTURE_BUILD_KHR / ACCELERATION_STRUCTURE_WRITE_KHR | FRAGMENT_SHADER / ACCELERATION_STRUCTURE_READ_KHR |
| compute/fragment query 读取旧 AS | 原地 UPDATE / rebuild | 实际 COMPUTE_SHADER / FRAGMENT_SHADER 与 ACCELERATION_STRUCTURE_READ_KHR | ACCELERATION_STRUCTURE_BUILD_KHR / ACCELERATION_STRUCTURE_READ_KHR + ACCELERATION_STRUCTURE_WRITE_KHR |
| AS build 写入 | compact-size property query | ACCELERATION_STRUCTURE_BUILD_KHR / ACCELERATION_STRUCTURE_WRITE_KHR | ACCELERATION_STRUCTURE_BUILD_KHR / ACCELERATION_STRUCTURE_READ_KHR |
| compact copy 新 BLAS | TLAS build 引用新地址 | ACCELERATION_STRUCTURE_BUILD_KHR / ACCELERATION_STRUCTURE_WRITE_KHR | ACCELERATION_STRUCTURE_BUILD_KHR / ACCELERATION_STRUCTURE_READ_KHR |
| scratch build 读写 | 后继 build 复用 | ACCELERATION_STRUCTURE_BUILD_KHR / ACCELERATION_STRUCTURE_READ_KHR + ACCELERATION_STRUCTURE_WRITE_KHR | ACCELERATION_STRUCTURE_BUILD_KHR / ACCELERATION_STRUCTURE_READ_KHR + ACCELERATION_STRUCTURE_WRITE_KHR |
| compute query 结果写入 | 时域 / 合成采样 | COMPUTE_SHADER / SHADER_WRITE | 实际 COMPUTE_SHADER / FRAGMENT_SHADER 与 SHADER_SAMPLED_READ |

上表 compact copy 使用基础 AS 扩展的阶段归属；若启用 ray tracing maintenance1 等改变可用专用 copy stage 的路径，须按实际规范配置，不编造通用 COPY 归属。build-input buffer 读取是 SHADER_READ；不是 AS 对象读取的 AS_READ。query 不统一使用 RT pipeline 的 RAY_TRACING_SHADER stage。[SPEC]

旧 query→原地 AS 修改需要 WAR 执行顺序（表中给保守访问范围），仅有下一次 build→query 的前向 barrier 不足；跨 queue 用 semaphore，或使用新代 AS 并退休旧代。[SPEC][ENGINE]

buffer 无 image layout；结果图和 history 要另填 old/new layout、subresource、descriptor layout。ping-pong 的两张图不自动保证跨帧 RAW/WAR 安全。不同 queue 即使同 family 也要 semaphore；exclusive sharing 跨 family 另作 release/acquire ownership。完成点同时覆盖 scratch、TLAS 和 hit-shading 数据，不能用全局 waitIdle 掩盖每帧错误依赖。[SPEC][ENGINE]

依据：[同步范围](https://github.com/KhronosGroup/Vulkan-Docs/blob/fa30d4e312e843193601be7cb926c7e25d9ec885/chapters/synchronization.adoc)、[AS 命令](https://github.com/KhronosGroup/Vulkan-Docs/blob/fa30d4e312e843193601be7cb926c7e25d9ec885/chapters/accelstructures.adoc)。


<a id="barrier-scope-contract"></a>

## 18. Stage/access 与同步作用域合同

**条件**：为每个hazard记录producer/consumer、range、queue、stage/access及image layout。stage顺序影响执行作用域，access mask另限制内存作用域；不能用“所有更早stage”推断其访问都被选中。[SPEC]

**正常路径**：RAW/WAW建立memory dependency；WAR常只需execution dependency，access可0。barrier作用域沿同queue submission order，可跨command buffer边界，不限本CB。跨queue用semaphore连接，layout与必要的ownership由对应barrier满足。ALL_COMMANDS/宽access可作为调试正确性起点，不是性能推荐。[SPEC]

**TOP/BOTTOM迁移**：TOP_OF_PIPE作为第二作用域相当ALL_COMMANDS且access=0，作为第一作用域相当NONE；BOTTOM_OF_PIPE相反。故dst=TOP不是天然“消费者过早执行”，而通常过度阻塞且不能表达真实内存访问。Sync2优先明确NONE/ALL_COMMANDS与正确access。旧mask前31位与Sync2共享，高位新增flags不能截断至32位。[SPEC]

**失败/回退**：同queue提交顺序不消除hazard；仅设置正确layout不等于写→读可见。stage/access不匹配、queue不支持某stage、renderpass内缺少所需self-dependency均应在录制前拒绝。缺少Sync2使用语义等价legacy路径，不能机械替换NONE为空mask而忽略legacy条件。

**验证**：测RAW/WAR/WAW、同queue跨CB、跨queue同family、不同family、TOP/BOTTOM正反作用域及64位高bit保留；使用validation查组合，实际内容校验补充其盲区。

固定依据：Vulkan 1.4.368，commit fa30d4e312e843193601be7cb926c7e25d9ec885；[synchronization#synchronization-pipeline-stages](https://github.com/KhronosGroup/Vulkan-Docs/blob/fa30d4e312e843193601be7cb926c7e25d9ec885/chapters/synchronization.adoc#synchronization-pipeline-stages)；[synchronization#synchronization-dependencies-access-scopes](https://github.com/KhronosGroup/Vulkan-Docs/blob/fa30d4e312e843193601be7cb926c7e25d9ec885/chapters/synchronization.adoc#synchronization-dependencies-access-scopes)；[synchronization#synchronization-pipeline-barriers](https://github.com/KhronosGroup/Vulkan-Docs/blob/fa30d4e312e843193601be7cb926c7e25d9ec885/chapters/synchronization.adoc#synchronization-pipeline-barriers)。[SPEC]

范围与 host/family 的精确来源边界见
[buffer barrier 来源合同](buffer_memory_barrier.md#delivery19-buffer-barrier-source-boundaries)：
309 的 01187–01189 是范围规则，368 固定正文描述 host submission 和 ownership；
不把 flush/invalidate 的 atom 对齐误套到普通 buffer barrier。
