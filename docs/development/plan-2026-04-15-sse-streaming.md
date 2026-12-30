# SSE 流式输出 - 实施计划

> **创建时间**: 2026-04-15
> **目标**: Stage 1-6 AI 聊天支持 SSE 流式输出，消除"一次性dump"的等待体验

---

## 现状分析

### 后端
- `ai_provider.py`: **已支持流式** (`stream=True` → `AsyncGenerator[str, None]`)
- `stages.py`: Stage 1-7 的 `/chat` 端点全部使用 `stream=False`
- `/generate` 端点使用 `run_stage_agent()` → `run_code_agent()`，涉及 tool calls 循环

### 前端
- `editor.vue`: 每个 Stage 有独立的聊天 UI
- 当前模式: `fetch()` → 等待完整响应 → 一次性渲染

---

## 架构设计

### 核心原则
1. **向后兼容**: 现有非流式端点保持不变，新增 `Accept: text/event-stream` 头部触发流式
2. **最小侵入**: 使用统一 SSE 端点，避免为每个 Stage 复制代码
3. **流式范围**: 本阶段仅覆盖 **Chat 端点**（用户等得最久的部分），Generate 端点涉及 agent tool-calls 循环，暂不流式化

### 数据流

```
前端 fetch(/api/v1/sse/chat)
  → SSE Event: token: "你好"
  → SSE Event: token: "，我是"
  → SSE Event: token: "架构师"
  → SSE Event: done: { reply: "...", messages: [...] }
```

### Event 格式
```
event: token
data: {"content": "一段文字"}

event: done
data: {"reply": "完整回复", "messages": [...], "error": null}

event: error
data: {"detail": "错误信息"}
```

---

## 实施步骤

### Step 1: 创建统一 SSE Chat 端点
- 文件: `apps/server/app/api/v1/endpoints/sse_chat.py`
- 端点: `POST /api/v1/sse/chat?project_id={id}&stage={1-7}`
- 逻辑:
  1. 从 DB 获取 stage 数据，加载聊天历史
  2. 构建 system_prompt（复用各 stage 已有的 prompt）
  3. 调用 `provider.chat(stream=True)`
  4. 逐 token yield `EventSourceResponse`
  5. 完成后保存消息到 DB
  6. 发送 `done` 事件包含完整消息列表

### Step 2: 前端 SSE 消费层
- 文件: `apps/web/composables/useSSEChat.ts`（新增 composable）
- 功能:
  - 使用 `fetch` + `ReadableStream` 解析 SSE
  - 打字机效果渲染 token
  - 自动滚动到底部
  - 错误处理 + 重连

### Step 3: 集成到各 Stage 聊天 UI
- 文件: `apps/web/pages/projects/[id]/editor.vue`
- 改动:
  - Stage 1-6 的 `sendChatMessage` / `sendStageXChat` 改用 `useSSEChat`
  - 保留非流式 fallback（`/chat` 端点不变）

### Step 4: 文档更新 + 测试

---

## 风险与缓解

| 风险 | 缓解 |
|------|------|
| Provider 不支持流式 | aiping.cn 兼容 OpenAI API，`stream=True` 已验证可用 |
| SSE 连接断开 | 前端设置 60s timeout，失败后 fallback 到非流式 |
| 消息保存时机 | 流式过程中不保存，done 事件后一次性保存（与当前行为一致） |

---

## 预计工作量
- Step 1: 后端 SSE 端点 ~150 行
- Step 2: 前端 composable ~80 行
- Step 3: 集成到 6 个 Stage ~200 行
- Step 4: 测试 + 文档 ~30 行
