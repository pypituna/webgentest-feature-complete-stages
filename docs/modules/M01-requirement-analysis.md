# M01 - 需求分析模块 (Stage 1)

> **文档编号**: M01  
> **模块名称**: 需求分析  
> **创建时间**: 2026-04-14  
> **状态**: 已完成

---

## 功能概述

本模块负责 AIWebGen 项目第一阶段（Stage 1）的需求分析工作，核心目标是通过**人机多轮对话**将用户的自然语言描述（及可选的 UI 设计稿图片）转化为结构化的需求文档。

主要功能包括：
- 多轮需求讨论对话（文本 + 图片）
- 基于对话历史生成结构化需求分析结果
- 分析结果的可视化展示与确认
- 阶段状态持久化与恢复

---

## 技术方案

### 1. 交互设计

编辑器页面采用**三栏布局**：
- **左侧**：阶段导航（固定宽度 `w-64`）
- **中间**：需求对话区（自适应宽度）
- **右侧**：分析结果输出区（固定宽度 `w-[420px]`）

对话区与输出区物理分离，避免信息拥挤。

### 2. 后端 API 设计

| 端点 | 方法 | 功能 |
|------|------|------|
| `/api/v1/projects/{id}/stages/1` | GET | 获取 Stage 1 状态（对话历史 + 分析结果） |
| `/api/v1/projects/{id}/stages/1/chat` | POST | 多轮需求讨论对话 |
| `/api/v1/projects/{id}/stages/1/analyze` | POST | 基于对话历史生成结构化需求分析 |

### 3. AI Prompt 策略

- **对话 Prompt (`CHAT_SYSTEM_PROMPT`)**：引导用户补充关键信息（目标用户、核心功能、页面数量、风格偏好），保持友好且聚焦下一个问题。
- **分析 Prompt (`ANALYZE_SYSTEM_PROMPT`)**：要求模型根据完整对话记录输出纯 JSON，包含 `project_type`、`pages`、`features`、`style_guide`。

### 4. 数据持久化

- 使用 `StageState` 模型存储 `input_data`（对话历史）和 `output_data`（分析结果）。

---

## 实现细节

### 后端核心 (`apps/server/app/api/v1/endpoints/stages.py`)

#### 获取或创建 Stage 1
```python
async def _get_or_create_stage1(db: AsyncSession, project_id: str) -> StageState:
    result = await db.execute(
        select(StageState).where(
            StageState.project_id == project_id,
            StageState.stage_number == 1,
        )
    )
    stage = result.scalar_one_or_none()
    if not stage:
        stage = StageState(
            id=str(uuid.uuid4()),
            project_id=project_id,
            stage_number=1,
            status="pending",
            input_data={"chat_history": []},
            output_data={},
        )
        db.add(stage)
        await db.commit()
        await db.refresh(stage)
    return stage
```

#### 多轮对话
```python
messages = [{"role": "system", "content": CHAT_SYSTEM_PROMPT}]
messages.extend(chat_history)

if request.image_base64:
    messages.append({
        "role": "user",
        "content": [
            {"type": "text", "text": request.message},
            {
                "type": "image_url",
                "image_url": {"url": f"data:image/png;base64,{request.image_base64}"},
            },
        ],
    })
else:
    messages.append({"role": "user", "content": request.message})

reply = await provider.chat(messages=messages, stream=False)
```

#### 保存对话历史（关键修复）
```python
stage.input_data = {"chat_history": chat_history}
stage.status = "processing"
await db.commit()
```

#### 分析结果生成
```python
conversation_summary = "\n".join(
    f"{'用户' if m['role'] == 'user' else 'AI'}: {m['content']}"
    for m in chat_history
)

messages = [
    {"role": "system", "content": ANALYZE_SYSTEM_PROMPT},
    {"role": "user", "content": analyze_user_prompt},
]
content = await provider.chat(messages=messages, stream=False)

# 清洗 JSON 包裹的 markdown 代码块
if content.startswith("```"):
    content = content.split("\n", 1)[1]
if content.endswith("```"):
    content = content.rsplit("\n", 1)[0]

result_data = json.loads(content)
```

### 前端核心 (`apps/web/pages/projects/[id]/editor.vue`)

#### 三栏布局
```html
<div class="flex-1 flex overflow-hidden">
  <!-- 左侧阶段导航 -->
  <div class="w-64 bg-white border-r border-gray-200 overflow-y-auto">...</div>

  <!-- 中间工作区 -->
  <div class="flex-1 flex flex-col min-w-0 bg-gray-50 overflow-hidden">
    <!-- Stage 1 分栏：左侧对话 + 右侧结果 -->
    <div class="flex-1 flex overflow-hidden">
      <div class="flex-1 flex flex-col min-w-0 bg-white border-r border-gray-200">
        <!-- 对话区 -->
      </div>
      <div class="w-[420px] bg-gray-50 flex flex-col overflow-hidden">
        <!-- 分析结果区 -->
      </div>
    </div>
  </div>
</div>
```

#### 项目列表真实 API 对接 (`pages/projects/index.vue`)
- 加载项目列表：`GET /api/v1/projects/`
- 创建新项目：`POST /api/v1/projects/`

### 代理配置 (`apps/web/nuxt.config.ts`)

```typescript
export default defineNuxtConfig({
  devtools: { enabled: true },
  modules: ['@nuxtjs/tailwindcss', '@element-plus/nuxt'],
  css: ['~/assets/css/main.css'],
  vite: {
    server: {
      proxy: {
        '/api/v1': {
          target: 'http://127.0.0.1:8000',
          changeOrigin: true,
        },
      },
    },
  },
})
```

---

## 遇到的问题与解决方案

### 问题 1: 前端 flex 三栏布局未生效

**现象**: 对话区和分析结果区没有左右并排，而是上下堆叠。

**原因**: Nuxt 项目中未安装 `@nuxtjs/tailwindcss` 模块，导致 Tailwind 的 `flex` 相关类名未生效。

**解决**: 安装 `@nuxtjs/tailwindcss` 并在 `nuxt.config.ts` 中注册。

### 问题 2: SQLite JSON 字段变更不保存

**现象**: 对话历史和分析结果明明已经 `db.commit()`，但刷新页面后丢失。

**原因**: SQLAlchemy 对 SQLite 的 JSON 类型字段变更追踪存在缺陷，直接修改字典内容不会触发 `UPDATE`。


### 问题 3: 前端代理未正确转发 `/api/v1`

**现象**: 前端请求 API 返回 404。

**原因**: 最初的 `nuxt.config.ts` 使用 `nitro.devProxy` 或配置路径错误。

**解决**: 改用 `vite.server.proxy`，精确匹配 `/api/v1` 转发到 `http://127.0.0.1:8000`。

### 问题 4: Base64 图片前缀处理

**现象**: 上传图片后 AI 返回图片解析失败。

**原因**: `FileReader.readAsDataURL()` 返回的字符串包含 `data:image/png;base64,` 前缀，后端需要的是纯 Base64 内容。

**解决**: 前端发送前通过 `split(',')[1]` 去掉前缀，后端拼接完整 URI。

---

## 接口定义

### GET /api/v1/projects/{id}/stages/1

**响应**：
```json
{
  "project_id": "967d5a21-dd83-4a9a-9a3a-378f3ae39cd3",
  "stage_number": 1,
  "status": "completed",
  "chat_history": [
    {"role": "user", "content": "我想做一个个人博客"},
    {"role": "assistant", "content": "好的，请告诉我目标读者是谁？"}
  ],
  "output_data": {
    "project_type": "blog",
    "pages": [{"id": "home", "name": "首页", "type": "landing"}],
    "features": [{"id": "f1", "name": "文章发布", "priority": "high"}],
    "style_guide": {
      "theme": "minimalist",
      "primary_color": "#3b82f6",
      "typography": "modern",
      "extracted_from_ui": {}
    }
  }
}
```

### POST /api/v1/projects/{id}/stages/1/chat

**请求体**：
```json
{
  "message": "目标读者是程序员",
  "image_base64": "iVBORw0KGgo..."
}
```

**响应**：
```json
{
  "reply": "了解了，程序员群体更关注技术深度和代码可读性。",
  "chat_history": [...]
}
```

### POST /api/v1/projects/{id}/stages/1/analyze

**请求体**：
```json
{
  "image_base64": "iVBORw0KGgo..."
}
```

**响应**：
```json
{
  "result": {
    "project_type": "blog",
    "pages": [...],
    "features": [...],
    "style_guide": {...}
  }
}
```

---

## 使用示例

### 完整联调流程

1. 进入项目编辑器 `/projects/:id/editor`
2. 在左侧对话区输入需求描述，点击发送
3. 与 AI 进行多轮对话，逐步明确需求
4. 对话结束后，点击右侧"生成分析"
5. 查看结构化结果（项目类型、页面结构、功能需求、风格指南）
6. 点击"确认并进入下一阶段"进入 Stage 2

---

## 注意事项

1. **SQLite JSON 变更必须加 `flag_modified`**：否则刷新后数据丢失。
2. **图片 Base64 要去前缀**：前后端需统一处理 `data:image/...;base64,` 前缀。
3. **Tailwind 必须正确安装**：Nuxt 下需使用 `@nuxtjs/tailwindcss` 模块。
4. **Vite 代理优先于 Nitro devProxy**：开发阶段 API 转发建议配置在 `vite.server.proxy` 中。

---

## 变更历史

| 日期 | 变更内容 | 作者 |
|------|----------|------|
| 2026-04-14 | 实现 Stage 1 后端 API、前端三栏布局、项目列表真实 API 对接 | AIWebGen Team |
