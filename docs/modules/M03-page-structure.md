# M03 - 页面结构设计模块 (Stage 3)

> **文档编号**: M03  
> **模块名称**: 页面结构设计  
> **创建时间**: 2026-04-14  
> **状态**: 已完成（Stage Agent 架构）
> **最近更新**: 2026-04-15 — 重构为通用 Stage Agent 调度器

---

## 功能概述

本模块负责 AIWebGen 项目第三阶段（Stage 3）的页面结构设计工作。核心目标是**基于 Stage 1 的需求分析结果和 Stage 2 已确认的技术栈方案，通过 AI 生成 2-3 个差异化的页面结构方案，并提供阶段内 AI 聊天、方案选择和可视化编辑能力**。

主要功能包括：
- AI 自动生成 **2-3 个差异化页面结构方案**（options）
- 阶段内 **AI 聊天窗口**：用户可随时用自然语言反馈需求
- **方案选择**：点击卡片即可将方案加载到编辑器中
- 左侧页面列表切换、添加、删除页面
- 右侧编辑区修改页面名称、路由、布局
- Section 的添加、删除、上下排序
- 手动保存编辑后的结构

---

## 技术方案

### 1. 后端 API 设计

| 端点 | 方法 | 功能 |
|------|------|------|
| `/api/v1/projects/{id}/stages/3` | GET | 获取 Stage 3 已保存的页面结构、方案列表、聊天记录 |
| `/api/v1/projects/{id}/stages/3/generate` | POST | 基于 Stage 1 + Stage 2 调用 AI 生成 2-3 个页面结构方案 |
| `/api/v1/projects/{id}/stages/3/select` | POST | 用户选择某个方案，自动将其 pages/layouts 写入 output_data |
| `/api/v1/projects/{id}/stages/3/chat` | POST | 与 AI 讨论页面结构，消息持久化到 output_data.messages |
| `/api/v1/projects/{id}/stages/3/save` | POST | 保存用户编辑后的页面结构 |

#### Pydantic Schemas

```python
class SectionItem(BaseModel):
    id: str
    name: str
    type: str
    order: int

class PageItem(BaseModel):
    id: str
    name: str
    route: str
    layout: str
    sections: List[SectionItem]

class LayoutItem(BaseModel):
    id: str
    name: str
    components: List[str]

class Stage3Option(BaseModel):
    id: str
    name: str
    description: str
    pages: List[PageItem]
    layouts: List[LayoutItem]

class Stage3Structure(BaseModel):
    pages: List[PageItem] = []
    layouts: List[LayoutItem] = []
    options: List[Stage3Option] = []
    selected_option_id: Optional[str] = None
    messages: List[dict] = []
```

### 2. AI Prompt 策略

**生成 Prompt (`STAGE3_DESIGN_PROMPT`)**
- 输入上下文：Stage 1 的 `output_data`（需求分析 JSON）+ Stage 2 已选技术栈
- 要求模型输出**纯 JSON**，包含 `options` 字段（2-3 个方案）
- 每个 option 包含 `id`, `name`, `description`, `pages`, `layouts`
- `pages` 内每个 section 有 `id`, `name`, `type`, `order`
- `layouts` 定义全局组件（如 Navbar、Footer）
- 设置 `max_tokens=4096` 避免截断

设计原则约束：
1. 提供 2-3 个风格迥异的方案（如：极简 / 丰富 / 创意）
2. 页面数量和名称与 Stage 1 的 `pages` 对应
3. 根据项目类型选择合理的 layout
4. sections 与页面类型匹配
5. 路由简洁、不要太深
6. 将 `business_info` 中的真实信息填充到对应组件 props 中，避免占位符

**聊天 Prompt (`stage3_chat`)**
- System prompt：前端架构师角色，根据当前项目信息回答用户问题、建议或接受反馈
- 当用户提出改进需求时，简要说明会如何调整，并引导用户点击“AI 重新生成方案”
- 消息历史持久化在 `output_data.messages` 中

### 3. 前端交互设计

编辑器页面 Stage 3 区域采用**三栏布局**：

- **左侧 `w-80`：AI 聊天窗口**
  - 显示阶段内历史消息（user / assistant）
  - 底部输入框 + 发送按钮
  - 支持 Enter 快捷发送

- **中间 `w-64`：页面列表**
  - 显示当前已选方案的所有页面名称和路由
  - 点击切换当前编辑页面
  - 底部"添加页面"按钮

- **右侧自适应：方案选择 + 编辑区**
  - 顶部显示 AI 生成的方案卡片（2-3 个）
  - 点击卡片即可选择方案，已选方案高亮显示
  - 页面基本信息：名称、路由、布局选择
  - Section 列表：带序号、名称输入框、类型输入框
  - 每个 Section 支持上下箭头调整顺序、删除
  - 底部"添加 Section"按钮

- **底部操作栏**
  - "AI 重新生成方案"（调用后端 generate）
  - "保存页面结构"（调用后端 save）
  - "确认并进入下一阶段"

### 4. 数据持久化

- 使用 `StageState` 模型存储 Stage 3 数据
- `output_data` 结构：
  ```json
  {
    "options": [...],
    "selected_option_id": "opt-a",
    "messages": [{"role": "user", "content": "..."}, ...],
    "pages": [...],
    "layouts": [...]
  }
  ```

---

## 实现细节

### 后端核心 (`apps/server/app/api/v1/endpoints/stages.py`)

#### 生成 API（Stage Agent 架构）

```python
@router.post("/3/generate", response_model=Stage3GenerateResponse)
async def stage3_generate(project_id: str, db: AsyncSession = Depends(get_db)):
    # 1. 检查前置条件
    stage1 = await _get_or_create_stage(db, project_id, 1)
    stage2 = await _get_or_create_stage(db, project_id, 2)
    # ...

    # 2. 初始化 design-context.md（项目记忆）
    ensure_project_dir(project_id)
    safe_write(project_id, "design-context.md", f"...")

    # 3. 通过 Stage Agent 调度器调用 AI
    from app.agent.stage_agent import run_stage_agent
    agent_result = await run_stage_agent(
        stage=3, project_id=project_id,
        user_message="请根据以下需求分析和已选技术栈，设计 2-3 个页面结构方案...",
        max_iterations=15, max_tokens=4096,
    )

    # AI 在 Agent 循环中：
    # - read_file("design-context.md") 读取项目记忆
    # - write_file("design-context.md", ...) 更新记忆
    # - write_file("preview-stage3-option-a.html", ...) 写 HTML 预览
    # - write_file("preview-stage3-option-b.html", ...) 写 HTML 预览
    # - 返回 JSON 方案列表

    # 4. 解析 AI 返回的 JSON 并保存
    result_data = json.loads(agent_result.get("reply", ""))
    # ...
```

> **架构变更**（2026-04-15）：从 `provider.chat()` 直接调用改为 `run_stage_agent()` 通用调度器。
> AI 拥有身份文档（`docs/agents/stage3-page-architect.md`）、工具链（read_file/write_file）、
> 和设计记忆（`design-context.md`），自主完成方案生成和 HTML 预览写入。

#### 选择 API
```python
@router.post("/3/select", response_model=Stage3SelectResponse)
async def stage3_select(project_id: str, request: Stage3SelectRequest, db: AsyncSession = Depends(get_db)):
    stage3 = await _get_or_create_stage(db, project_id, 3)
    output = dict(stage3.output_data or {})
    options = output.get("options", [])

    selected = next((o for o in options if o.get("id") == request.option_id), None)
    if not selected:
        raise HTTPException(status_code=400, detail="Invalid option_id")

    output["selected_option_id"] = request.option_id
    output["pages"] = selected.get("pages", [])
    output["layouts"] = selected.get("layouts", [])
    stage3.output_data = output
    await db.commit()

    return Stage3SelectResponse(message="方案已选择")
```

#### 聊天 API
```python
@router.post("/3/chat", response_model=Stage3ChatResponse)
async def stage3_chat(project_id: str, request: Stage3ChatRequest, db: AsyncSession = Depends(get_db)):
    provider = get_ai_provider()
    stage3 = await _get_or_create_stage(db, project_id, 3)
    output = dict(stage3.output_data or {})

    messages = output.get("messages", [])
    messages.append({"role": "user", "content": request.message})

    system_prompt = (
        "你是一位前端架构师。用户正在设计页面结构，"
        "请根据当前项目信息回答他的问题、建议或接受他的反馈。"
        "如果用户提出改进需求，你可以简要说明会如何调整，并在适当时候请他点击 'AI 重新生成方案'。"
    )

    reply = await provider.chat(
        messages=[{"role": "system", "content": system_prompt}] + messages,
        stream=False, max_tokens=1024
    )

    messages.append({"role": "assistant", "content": reply})
    output["messages"] = messages
    stage3.output_data = output
    await db.commit()

    return Stage3ChatResponse(reply=reply, messages=messages)
```

#### 保存 API
```python
@router.post("/3/save", response_model=Stage3SaveResponse)
async def stage3_save(project_id: str, request: Stage3SaveRequest, db: AsyncSession = Depends(get_db)):
    stage3 = await _get_or_create_stage(db, project_id, 3)
    output = dict(stage3.output_data or {})

    if request.result:
        output.update(request.result.model_dump())
    if request.pages is not None:
        output["pages"] = [p.model_dump() for p in request.pages]
    if request.layouts is not None:
        output["layouts"] = [l.model_dump() for l in request.layouts]

    stage3.output_data = output
    stage3.status = "completed"
    await db.commit()

    # 更新项目 current_stage
    project_obj = (await db.execute(select(Project).where(Project.id == project_id))).scalar_one()
    if project_obj.current_stage < 3:
        project_obj.current_stage = 3
        await db.commit()

    return Stage3SaveResponse(message="页面结构已保存")
```

### 前端核心 (`apps/web/pages/projects/[id]/editor.vue`)

#### Stage 3 状态定义
```javascript
const stage3Data = ref({ pages: [], layouts: [] })
const stage3Loading = ref(false)
const currentPageId = ref(null)

const stage3Options = ref([])
const stage3SelectedOptionId = ref(null)
const stage3Messages = ref([])
const stage3ChatInput = ref('')
const stage3ChatLoading = ref(false)
```

#### 加载 Stage 3
```javascript
const loadStage3 = async () => {
  const res = await fetch(`/api/v1/projects/${projectId}/stages/3`)
  if (res.ok) {
    const data = await res.json()
    const output = data.output_data || { pages: [], layouts: [] }
    stage3Data.value = { pages: output.pages || [], layouts: output.layouts || [] }
    stage3Options.value = output.options || []
    stage3SelectedOptionId.value = output.selected_option_id || null
    stage3Messages.value = output.messages || []
    if (stage3Data.value.pages.length && !currentPageId.value) {
      currentPageId.value = stage3Data.value.pages[0].id
    }
    if (data.status === 'completed') {
      stages.value[2].status = 'completed'
    }
  }
}
```

#### 选择方案
```javascript
const selectStage3Option = async (optionId) => {
  const res = await fetch(`/api/v1/projects/${projectId}/stages/3/select`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ option_id: optionId })
  })
  if (!res.ok) throw new Error('选择失败')
  const data = await res.json()
  stage3SelectedOptionId.value = optionId
  const opt = stage3Options.value.find(o => o.id === optionId)
  if (opt) {
    stage3Data.value = {
      pages: JSON.parse(JSON.stringify(opt.pages || [])),
      layouts: JSON.parse(JSON.stringify(opt.layouts || []))
    }
    if (stage3Data.value.pages.length) {
      currentPageId.value = stage3Data.value.pages[0].id
    }
  }
  ElMessage.success(data.message || '方案已选择')
}
```

#### AI 聊天
```javascript
const sendStage3Chat = async () => {
  const text = stage3ChatInput.value.trim()
  if (!text) return
  stage3ChatLoading.value = true
  const res = await fetch(`/api/v1/projects/${projectId}/stages/3/chat`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ message: text })
  })
  if (!res.ok) throw new Error('发送失败')
  const data = await res.json()
  stage3Messages.value = data.messages || []
  stage3ChatInput.value = ''
  stage3ChatLoading.value = false
}
```

---

## 遇到的问题与解决方案

### 问题 1: AI 参与度低、用户缺乏引导

**现象**: 进入 Stage 3 后页面是空白的，用户不知道从何开始；AI 只生成一次固定结构，缺乏持续协作感。

**解决**: 升级为 **AI 协作模式**：
- AI 一次返回 2-3 个差异化方案，降低决策焦虑
- 增加阶段内 AI 聊天窗口，用户可随时用自然语言反馈
- 选中方案后仍可手动微调，兼顾自动化与可控性

### 问题 2: Section 删除后 order 不连续

**现象**: 删除中间某个 section 后，剩余 section 的 order 可能出现 1, 3, 4 的断层。

**解决**: 在 `removeSection` 中删除后重新排序并重置 order：
```javascript
page.sections.sort((a, b) => a.order - b.order)
page.sections.forEach((s, i) => { s.order = i + 1 })
```

---

## 接口定义

### GET /api/v1/projects/{id}/stages/3

**响应**:
```json
{
  "project_id": "935f11b3-441f-4842-b1a4-015d280289a0",
  "stage_number": 3,
  "status": "completed",
  "output_data": {
    "options": [
      {
        "id": "opt-a",
        "name": "极简单页博客",
        "description": "适合内容为王的项目，结构清晰",
        "pages": [...],
        "layouts": [...]
      }
    ],
    "selected_option_id": "opt-a",
    "messages": [{"role": "user", "content": "我想把关于我放在首页"}],
    "pages": [...],
    "layouts": [...]
  }
}
```

### POST /api/v1/projects/{id}/stages/3/generate

**响应**:
```json
{
  "options": [
    { "id": "opt-a", "name": "方案A", "description": "...", "pages": [...], "layouts": [...] },
    { "id": "opt-b", "name": "方案B", "description": "...", "pages": [...], "layouts": [...] }
  ]
}
```

### POST /api/v1/projects/{id}/stages/3/select

**请求体**:
```json
{ "option_id": "opt-a" }
```

**响应**:
```json
{ "message": "方案已选择" }
```

### POST /api/v1/projects/{id}/stages/3/chat

**请求体**:
```json
{ "message": "我想再加一个联系页面" }
```

**响应**:
```json
{
  "reply": "好的，我会在重新生成时为你添加一个联系页面。",
  "messages": [...]
}
```

### POST /api/v1/projects/{id}/stages/3/save

**请求体**:
```json
{
  "pages": [...],
  "layouts": [...]
}
```

**响应**:
```json
{ "message": "页面结构已保存" }
```

---

## 使用示例

### 完整联调流程

1. 完成 Stage 1 需求分析和 Stage 2 技术栈选型
2. 进入编辑器，点击左侧"页面结构"
3. 在左侧面板与 AI 聊天，提出你的结构偏好（可选）
4. 点击"AI 重新生成方案"按钮
5. 在右上方查看 2-3 个方案卡片，点击选择一个
6. 中间页面列表会加载所选方案的页面，点击切换不同页面
7. 右侧编辑页面名称、路由、布局，调整 Section
8. 点击"保存页面结构"
9. 点击"确认并进入下一阶段"进入 Stage 4

---

## 注意事项

1. **generate API 强依赖 Stage 1 和 Stage 2**：两者任一未完成都会返回 400。
2. **max_tokens 建议 4096**：页面结构 JSON 可能较长，需防止截断。
3. **layout 值目前支持 default/empty/sidebar**：后续 Stage 可扩展更多布局。
4. **route 建议保持简洁**：如 `/`、`/about`、`/posts/[slug]`，避免多层嵌套。
5. **messages 持久化在 output_data 中**：刷新页面后聊天记录不会丢失。

---

## 变更历史

| 日期 | 变更内容 | 作者 |
|------|----------|------|
| 2026-04-14 | 实现 Stage 3 后端 API、前端页面结构设计 UI、联调通过 | AIWebGen Team |
| 2026-04-14 | 升级为 AI 协作模式：多方案生成、阶段内聊天、方案选择 | AIWebGen Team |
