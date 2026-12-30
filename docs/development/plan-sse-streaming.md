# SSE 流式输出实施计划

> **目标**: 为 Stage 1-6 的 AI 聊天添加 SSE 流式输出，消除"等待感"

## 架构设计

### 后端变更
- 保留原有 `/chat` 端点（向后兼容）
- 新增 `/chat/stream` 端点，返回 `text/event-stream`
- 使用 `StreamingResponse` + `async generator` 逐 chunk 推送

### 前端变更
- 使用 `fetch` + `ReadableStream` 消费 SSE
- 消息实时追加到聊天框
- 失败时降级到非流式 `/chat`

## 实施步骤

### Step 1: 后端 - 通用 SSE 聊天端点
- 修改 `ai_provider.py`，让 `chat()` 方法正确返回 async generator
- 创建通用的 SSE 端点模板

### Step 2: 前端 - SSE 消费组件
- 创建 `useSSEChat` composable
- 在 Stage 1-6 的聊天区域接入

## 文件变更
- `apps/server/app/ai_provider.py` - stream=True 返回 async generator
- `apps/server/app/api/v1/endpoints/stages.py` - 新增 6 个 `/chat/stream` 端点
- `apps/web/pages/projects/[id]/editor.vue` - 前端接入 SSE
