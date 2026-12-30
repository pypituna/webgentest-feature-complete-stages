# Plan: Stage Agent 架构重构

> **计划日期**: 2026-04-15  
> **目标**: 将 AIWebGen 从"脚本渲染预览"改造为"LLM 直接操作工作区"，每个 Stage 有独立 Agent 身份和工作流。

---

## 架构映射（Hermes → AIWebGen）

| Hermes 组件 | AIWebGen 对应 |
|-------------|---------------|
| `run_conversation()` Agent 循环 | `stage_agent.py`（调度器） |
| 工具注册（registry） | `tools/file_tool.py`, `tools/terminal_tool.py` |
| Memory 系统 | `design-context.md`（AI 维护的项目记忆） |
| Agent 身份文档 | `docs/agents/stageX-xxx.md` |
| Skill 系统 | Stage 专属 Prompt + 工具集 |

---

## 核心组件

### 1. `stage_agent.py` — 通用 Stage Agent 调度器

```python
async def run_stage_agent(
    stage: int,           # 3-7
    project_id: str,
    system_prompt: str,   # 从 agent 文档构建
    messages: list,       # 用户消息
    max_iterations: int = 15,
) -> dict:
    """通用 Stage Agent 循环"""
    return await run_code_agent(
        system_prompt=system_prompt,
        messages=messages,
        project_id=project_id,
        max_iterations=max_iterations,
    )
```

### 2. Agent 身份文档

| 文件 | Stage | 职责 |
|------|-------|------|
| `stage3-page-architect.md` | 3 | 页面结构设计，写 HTML 骨架预览 |
| `stage4-component-architect.md` | 4 | 组件布局，写 HTML 组件预览 |
| `stage5-style-architect.md` | 5 | 样式配色，写 HTML 样式预览 |
| `stage6-interaction-architect.md` | 6 | 交互动画，写 HTML 交互预览 |
| `stage7-code-architect.md` | 7 | 完整代码生成，写 `.vue` 文件 |

### 3. 设计记忆文件

`workspace/project-{id}/design-context.md`：
- 项目基本信息（Stage 1 输出）
- 技术栈选型（Stage 2 输出）
- 每个 Stage 的设计决策
- 用户反馈历史
- AI 自行维护

---

## 实施步骤

1. **创建 `stage_agent.py`**: 通用调度器，加载 agent 文档 + 工具链 ✅
2. **创建 Stage 5/6/7 agent 文档**: 补全所有身份文档 ✅
3. **改造 Stage 3 `/generate`**: 使用 `stage_agent.py`，AI 自己写 HTML ✅
4. **改造 Stage 4 `/generate`**: 使用 `stage_agent.py`，AI 写组件预览 ✅
5. **改造 Stage 5 `/generate`**: 使用 `stage_agent.py`，AI 写样式预览 ✅
6. **改造 Stage 6 `/generate`**: 使用 `stage_agent.py`，AI 写交互预览 ✅
7. **Stage 7 已有 CodeAgent**: 无需改造（已有独立架构）✅
8. ~~删除 `preview_html.py`~~: 保留作为 Stage 3 回退方案

---

## 预期效果

- AI 有身份、有工具、有记忆
- 用户看到真实的 HTML 预览（AI 写的，不是脚本生成的）
- 每个 Stage 的设计决策被 AI 记录在 `design-context.md`
- 用户反馈直接影响下一轮方案生成

---

## 风险

| 风险 | 应对 |
|------|------|
| AI 生成的 HTML 格式错误 | system prompt 中给出示例，让 AI 自我修正 |
| 工具调用失败 | `stage_agent.py` 捕获异常，重试或返回错误 |
| `design-context.md` 不存在 | 首次调用时自动创建 |
| LLM 响应过长 | 限制 max_tokens，prompt 中约束输出长度 |
