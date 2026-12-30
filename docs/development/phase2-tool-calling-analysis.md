# Phase 2: 工具调用分析与修复

> 日期: 2026-04-18
> 状态: 进行中

---

## 1. 背景

Phase 1 完成了 7 阶段流程的基础架构，但 Stage 7 的代码生成存在根本性问题：

**问题表现**：
- Stage Agent 不主动调用 `read_file`、`list_files`、`run_terminal` 工具
- 生成的代码是硬编码 HTML 模板，而非 LLM 驱动的 Nuxt 3 项目
- 工具定义存在，但 LLM 仅使用 `write_file`，忽略其他工具

---

## 2. 根因分析

### 2.1 原始 Prompt 设计问题

检查 `stages_generate_async.py` 中 Stage 7 的原始 prompt：

```
你是前端代码生成专家。你可以通过 write_file 写入文件。
完成后使用 list_files 查看状态，run_terminal 执行构建。
```

**问题**：`你可以通过...` 是许可性表述，LLM 理解为"可选操作"，而非"必须执行"。

### 2.2 测试对比

在 `test_tools_phase2.py` 中，相同模型（glm-5/kimi-coding）在以下 prompt 下能正确调用所有工具：

```
步骤 1: 必须调用 list_files 查看当前文件
步骤 2: 必须调用 write_file 写入 package.json
步骤 3: 必须调用 read_file 验证内容
步骤 4: 必须调用 run_terminal 执行 npm install
```

**结论**：问题不在模型能力，而在 Prompt 设计。强制步骤表述才能触发完整工具调用。

---

## 3. 解决方案

### 3.1 强制工作流 Prompt

将 Stage 7 的 System Prompt 重构为明确的 10 步强制工作流：

```python
system_prompt = """你是一位资深的前端开发专家。请严格按以下步骤执行，每个步骤必须调用对应工具：

【强制工作流】

步骤 1: 调用 list_files 查看工作区现有文件
步骤 2-6: 按顺序使用 write_file 写入核心配置文件
  - package.json
  - nuxt.config.ts
  - tailwind.config.js
  - assets/css/main.css
  - layouts/default.vue
步骤 7: 根据 pages 数组，使用 write_file 为每个页面写入 pages/*.vue
步骤 8: 使用 list_files 确认所有文件已写入
步骤 9: 使用 read_file 读取 pages/index.vue 验证内容
步骤 10: 使用 run_terminal 执行 npm install

每完成一个步骤，继续执行下一个步骤。全部完成后回复"代码生成完成"。
"""
```

### 3.2 关键设计点

1. **步骤编号**：明确的 1-10 步，LLM 会顺序执行
2. **工具绑定**：每个步骤指定具体工具调用
3. **验证步骤**：Step 8-9 强制 `list_files` + `read_file` 验证
4. **`max_iterations` 设置**：需要 ≥15 以容纳多步工具循环

---

## 4. 修改范围

### 4.1 已修改文件

| 文件 | 修改内容 |
|------|----------|
| `stages_generate_async.py` | Stage 7 async prompt 重构为强制工作流 |
| `stages.py` | Stage 7 sync prompt 同步重构 |

### 4.2 未修改（无需修改）

| Stage | 原因 |
|-------|------|
| Stage 2/4/5/6 | 只需 `write_file` 写 JSON，单工具足够 |
| Stage 3 | 使用 `stage_agent`，身份文档已包含工具驱动原则 |

---

## 5. 后续测试计划

1. 创建新测试项目
2. 完整走完 7 阶段流程
3. 验证 Stage 7 生成完整的 Nuxt 3 项目结构：
   - `package.json`
   - `nuxt.config.ts`
   - `pages/index.vue`
   - `layouts/default.vue`
   - 等完整文件列表
4. 执行 `npm install` 成功

---

## 6. 设计原则总结

**Prompt 工程核心规则**：

| 表述方式 | LLM 理解 | 效果 |
|----------|----------|------|
| "你可以使用 X" | 可选操作 | 工具调用不稳定 |
| "建议使用 X" | 建议参考 | 工具调用不稳定 |
| "步骤 N: 必须调用 X" | 强制操作 | 工具调用稳定 |

**教训**：LLM Agent 的工具调用需要强制性 Prompt 设计，不能依赖模型"理解意图"。

---

## 7. Phase 2 目标回顾

**最终目标**：AIWebGen 生成可部署的完整前端项目，而非 HTML 预览。

**架构原则**：
- LLM 直接调用工具生成代码（`write_file`）
- LLM 验证生成结果（`read_file`、`list_files`）
- LLM 执行构建命令（`run_terminal`）
- Backend 仅负责调度、上下文注入、状态持久化

**Phase 2 完成标准**：
- Stage 7 生成完整 Nuxt 3 项目（10+ 文件）
- `npm install` 执行成功
- `.output/` 目录生成静态站点
- 可预览完整功能页面