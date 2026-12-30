# P1 任务实施计划

**日期**: 2026-04-18
**目标**: 解决 Stage 7 复杂项目生成超限 + Stage 3-5 数据丢失问题

---

## P1-1: Stage 7 分批生成

### 问题背景

当前 Stage 7 单次生成所有文件：
- 页面文件（6+ 个）
- 配置文件（package.json, tsconfig, next.config 等）
- 数据层（prisma schema, lib/prisma.ts）
- API 路由（products, cart, auth 等）

复杂项目（10+ 页面）可能超过 `max_iterations=25` 限制。

### 解决方案

将 Stage 7 拆分为 3 个子阶段：

| 子阶段 | 任务 | 预估迭代 |
|--------|------|---------|
| Stage 7.1 | 页面骨架生成 | 8-10 |
| Stage 7.2 | 数据层生成（Prisma + Client） | 4-6 |
| Stage 7.3 | API 路由生成 | 6-8 |

### 实施步骤

1. **修改 stages_generate_async.py**
   - 新增 `stage_7_1_generate()`、`stage_7_2_generate()`、`stage_7_3_generate()` 函数
   - 每个子阶段独立执行，状态存入 DB

2. **修改数据库 schema**
   - `stage_states` 表增加 `sub_stage` 字段或新增 `stage_7_sub_tasks` 表

3. **修改前端 UI**
   - Stage 7 进度条显示子阶段进度（7.1 → 7.2 → 7.3）
   - 每个子阶段完成后更新状态

4. **修改 API 接口**
   - `/stages/7/generate` 改为依次调用 7.1 → 7.2 → 7.3
   - 或新增 `/stages/7/{sub_stage}/generate` 接口

### 文件改动清单

| 文件 | 改动内容 |
|------|---------|
| `stages_generate_async.py` | 分拆 Stage 7 生成逻辑 |
| `stages.py` | 新增子阶段状态 API |
| `models.py` | 数据模型增加子阶段字段 |
| `editor.vue` | UI 显示子阶段进度 |

### 验证标准

- 10+ 页面项目能完整生成
- 每个子阶段独立可重试
- 失败时能从断点继续

---

## P1-2: Stage 3-5 数据丢失

### 问题背景

测试中发现：
```
Stage 3: {"options": [], "selected_option_id": null}
Stage 4: {"components": [], "options": []}
Stage 5: {"options": []}
```

Stage 4 生成后没有 `options`，导致 Stage 5 验证失败。

### 诊断步骤

1. **检查 Stage 3 生成逻辑**
   - 查看 `stage_3_generate()` Prompt 是否要求生成 options
   - 确认保存逻辑是否正确写入 `output_data`

2. **检查 Stage 4 生成逻辑**
   - 查看 `stage_4_generate()` Prompt
   - 确认 `options` 字段是否被正确生成和保存

3. **检查 Stage 5 验证逻辑**
   - 查看 Stage 5 触发条件
   - 确认是否过度依赖前序 Stage 的 `selected_option_id`

### 实施步骤

1. **排查 Stage 3/4 Prompt**
   - 确认 Prompt 是否明确要求生成 options
   - 确认输出格式是否匹配 Pydantic 模型

2. **检查保存逻辑**
   - 确认 `output_data` 是否正确序列化 options
   - 确认 DB 写入是否完整

3. **修复 Prompt 或保存逻辑**
   - 若 Prompt 缺失：补充 options 生成指令
   - 若保存问题：修复序列化/写入逻辑

4. **弱化 Stage 5 依赖**
   - Stage 5 应能从 Stage 1 pages 数据推断页面结构
   - 不应强依赖 Stage 4 的 `selected_option_id`

### 文件改动清单

| 文件 | 改动内容 |
|------|---------|
| `stages_generate_async.py` | Stage 3/4 Prompt 补充 options |
| `stages.py` | Stage 5 验证逻辑弱化 |
| `models.py` | 确认 Pydantic 模型字段 |

### 验证标准

- Stage 3/4 生成后 `output_data.options` 有内容
- Stage 5 能正常触发，无需手动修复 DB
- 端到端流程顺畅

---

## 执行顺序

**建议先做 P1-2**，因为：
1. P1-2 影响 Stage 5 能否正常执行，是流程阻塞点
2. P1-2 改动较小（主要是 Prompt 修复）
3. P1-2 解决后，端到端流程更稳定，便于后续 P1-1 测试

**执行顺序**：
1. P1-2-1: 排查 Stage 3 Prompt → 修复
2. P1-2-2: 排查 Stage 4 Prompt → 修复
3. P1-2-3: 弱化 Stage 5 验证依赖
4. P1-2-4: 全流程测试验证
5. P1-1-1: 设计分批架构
6. P1-1-2: 实现子阶段生成
7. P1-1-3: 前端 UI 支持
8. P1-1-4: 复杂项目测试

---

## 预估时间

| 任务 | 预估 |
|------|------|
| P1-2 排查+修复 | 30-45 min |
| P1-2 验证 | 15 min |
| P1-1 设计 | 15 min |
| P1-1 实现 | 45-60 min |
| P1-1 测试 | 20 min |

**总计**: 约 2-2.5 小时