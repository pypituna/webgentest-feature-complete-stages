# M02 - 技术栈选型模块 (Stage 2)

> **文档编号**: M02  
> **模块名称**: 技术栈选型  
> **创建时间**: 2026-04-14  
> **状态**: 已完成（AI 协作模式改造完成）

---

## 功能概述

本模块负责 AIWebGen 项目第二阶段（Stage 2）的技术栈选型工作。核心目标是**基于 Stage 1 的需求分析结果，通过 AI 生成 2-3 个差异化的技术栈方案，并以卡片形式呈现给用户；同时提供阶段内 AI 聊天窗口，让用户就技术栈与 AI 持续讨论、反馈约束，最终由用户自主选择确认**。

与单一推荐不同，本模块采用**多方案对比 + 人机协作**的设计思路：
- 方案 A：极简低成本（纯静态、无后端）
- 方案 B：主流平衡型（前后端分离或 SSR）
- 方案 C（可选）：全栈可扩展型（适合复杂业务需求）

每个方案均包含完整的技术说明、推荐理由、优缺点分析，帮助用户做出知情决策。

---

## 技术方案

### 1. 后端 API 设计

| 端点 | 方法 | 功能 |
|------|------|------|
| `/api/v1/projects/{id}/stages/2` | GET | 获取 Stage 2 状态（已生成选项 + 已选方案 ID + 聊天记录） |
| `/api/v1/projects/{id}/stages/2/recommend` | POST | 基于 Stage 1 输出 + 阶段内聊天记录调用 AI 生成多个技术栈方案 |
| `/api/v1/projects/{id}/stages/2/chat` | POST | 与 AI 讨论技术栈选型，消息持久化到 output_data.messages |
| `/api/v1/projects/{id}/stages/2/confirm` | POST | 用户确认选择某个方案 |

#### Pydantic Schemas

```python
class TechStackOption(BaseModel):
    id: str
    name: str
    architecture: str
    frontend_framework: str
    backend_framework: Optional[str] = None
    database: Optional[str] = None
    ui_library: str
    deployment: str
    reasoning: str
    pros: List[str]
    cons: List[str]


class Stage2RecommendResponse(BaseModel):
    options: List[TechStackOption]


class Stage2ChatRequest(BaseModel):
    message: str


class Stage2ChatResponse(BaseModel):
    reply: str
    messages: List[dict]


class Stage2ConfirmRequest(BaseModel):
    option_id: str


class Stage2ConfirmResponse(BaseModel):
    message: str
    selected: TechStackOption


class Stage2Output(BaseModel):
    project_id: str
    stage_number: int
    status: str
    options: List[TechStackOption]
    selected_option_id: Optional[str] = None
    messages: List[dict] = []
```

### 2. AI Prompt 策略

**推荐 Prompt (`TECH_STACK_RECOMMEND_PROMPT`)**
- 将 Stage 1 的 `output_data`（JSON 格式）作为输入上下文
- 若用户在 Stage 2 已有聊天记录，则将 `messages` 一并传入，让 AI 结合用户反馈优化推荐
- 要求模型输出**纯 JSON 数组**，每个元素为一个技术栈方案对象
- 强制要求内容简短（20 字以内），避免输出被截断
- 调用时设置 `max_tokens=4096`，确保完整输出

方案设计原则由 Prompt 直接约束：
1. 第一方案：最简单、成本最低
2. 第二方案：主流平衡
3. 第三方案（按需）：全栈/重型方案（仅当需求复杂时）

**聊天 Prompt (`stage2_chat`)**
- System prompt：资深全栈架构师角色，**讨论范围严格约束在网站开发技术栈内**（前端框架、全栈方案、静态/动态网站、部署方式等）
- 若用户提出与网站开发无直接关系的问题，温和引导回主题
- 当用户提出具体偏好或约束（如"我只想做静态博客"、"我要前端全栈"），简要说明会如何体现在下一轮推荐中，并引导点击 "AI 重新生成推荐"
- 消息历史持久化在 `output_data.messages` 中

### 3. 前端交互设计

编辑器页面 Stage 2 区域采用**左右分栏布局**：
- **左侧 `w-80`：AI 聊天窗口**
  - 显示阶段内历史消息（user / assistant）
  - 底部输入框 + 发送按钮，支持 Enter 快捷发送
  - 用户可在此提出约束、对比方案、询问技术细节
- **右侧自适应：方案推荐区**
  - 未生成时：显示空状态 + "生成技术栈推荐" 按钮
  - 生成后：以 3 列网格展示方案卡片
  - 顶部增加 "AI 重新生成推荐" 按钮，方便用户根据聊天反馈快速刷新方案
  - 选中后：卡片边框高亮、右上角显示 "已选择" 标签、底部按钮禁用
  - 确认后：底部出现绿色提示条 + "进入下一阶段" 按钮

### 4. 数据持久化

使用 `StageState` 模型存储 Stage 2 数据：
- `output_data.options`：AI 生成的方案列表
- `output_data.selected_option_id`：用户最终选择的方案 ID
- `output_data.messages`：阶段内 AI 聊天消息历史

---

## 实现细节

### 后端核心 (`apps/server/app/api/v1/endpoints/stages.py`)

#### 推荐 API
```python
@router.post("/2/recommend", response_model=Stage2RecommendResponse)
async def stage2_recommend(project_id: str, db: AsyncSession = Depends(get_db)):
    # 1. 获取 Stage 1 分析结果
    stage1 = await _get_or_create_stage(db, project_id, 1)
    if not stage1.output_data:
        raise HTTPException(status_code=400, detail="Stage 1 分析结果为空")

    # 2. 构建 AI Prompt（带上聊天记录作为上下文）
    requirement_json = json.dumps(stage1.output_data, ensure_ascii=False, indent=2)
    stage2 = await _get_or_create_stage(db, project_id, 2)
    chat_messages = stage2.output_data.get("messages", []) if stage2.output_data else []

    ai_messages = [
        {"role": "system", "content": TECH_STACK_RECOMMEND_PROMPT},
        {"role": "user", "content": f"请根据以下需求分析结果推荐技术栈方案：\n\n{requirement_json}"},
    ]
    if chat_messages:
        ai_messages.append({
            "role": "user",
            "content": f"此外，用户在讨论过程中提出了以下反馈，请结合这些反馈优化方案：\n{json.dumps(chat_messages, ensure_ascii=False, indent=2)}"
        })

    # 3. 调用 AI
    provider = get_provider()
    content = await provider.chat(messages=ai_messages, stream=False, max_tokens=4096)

    # 4. 清洗并解析 JSON
    content = content.strip()
    if content.startswith("```"):
        content = content.split("\n", 1)[1]
    if content.endswith("```"):
        content = content.rsplit("\n", 1)[0]
    options_data = json.loads(content)

    # 5. 保存到数据库（保留聊天记录）
    output = dict(stage2.output_data or {})
    output["options"] = options_data
    output["selected_option_id"] = output.get("selected_option_id")
    stage2.output_data = output
    stage2.status = "processing"
    await db.commit()

    return Stage2RecommendResponse(options=[TechStackOption(**opt) for opt in options_data])
```

#### 聊天 API
```python
@router.post("/2/chat", response_model=Stage2ChatResponse)
async def stage2_chat(project_id: str, request: Stage2ChatRequest, db: AsyncSession = Depends(get_db)):
    provider = get_provider()
    stage2 = await _get_or_create_stage(db, project_id, 2)
    output = dict(stage2.output_data or {})

    messages = output.get("messages", [])
    messages.append({"role": "user", "content": request.message})

    system_prompt = (
        "你是一位资深的全栈架构师。用户正在进行技术栈选型，"
        "请专注于**网站开发**相关的技术栈讨论（如前端框架、全栈方案、静态/动态网站、部署方式等）。"
        "如果用户提出与网站开发无直接关系的问题，请温和地引导他回到技术栈讨论主题。"
        "如果用户提出了具体偏好或约束（如'我只想做静态博客'、'我要前端全栈'），"
        "请简要说明会如何在下一轮推荐中体现，并引导他点击 'AI 重新生成推荐' 获取更符合需求的方案。"
    )

    reply = await provider.chat(
        messages=[{"role": "system", "content": system_prompt}] + messages,
        stream=False, max_tokens=1024
    )

    messages.append({"role": "assistant", "content": reply})
    output["messages"] = messages
    stage2.output_data = output
    await db.commit()

    return Stage2ChatResponse(reply=reply, messages=messages)
```

#### 确认 API
```python
@router.post("/2/confirm", response_model=Stage2ConfirmResponse)
async def stage2_confirm(project_id: str, request: Stage2ConfirmRequest, db: AsyncSession = Depends(get_db)):
    stage2 = await _get_or_create_stage(db, project_id, 2)
    options = stage2.output_data.get("options", [])
    selected = next((opt for opt in options if opt.get("id") == request.option_id), None)
    if not selected:
        raise HTTPException(status_code=400, detail="无效的方案 ID")

    stage2.output_data["selected_option_id"] = request.option_id
    stage2.status = "completed"
    await db.commit()

    # 更新项目 current_stage
    project_obj = (await db.execute(select(Project).where(Project.id == project_id))).scalar_one()
    if project_obj.current_stage < 2:
        project_obj.current_stage = 2
        await db.commit()

    return Stage2ConfirmResponse(message="技术栈选型已确认", selected=TechStackOption(**selected))
```

### 前端核心 (`apps/web/pages/projects/[id]/editor.vue`)

#### Stage 2 状态定义
```javascript
const stage2Options = ref([])
const stage2SelectedId = ref(null)
const stage2Loading = ref(false)

const stage2Messages = ref([])
const stage2ChatInput = ref('')
const stage2ChatLoading = ref(false)
```

#### 加载 Stage 2
```javascript
const loadStage2 = async () => {
  const res = await fetch(`/api/v1/projects/${projectId}/stages/2`)
  if (res.ok) {
    const data = await res.json()
    stage2Options.value = data.options || []
    stage2SelectedId.value = data.selected_option_id || null
    stage2Messages.value = data.messages || []
    if (data.status === 'completed' && stage2SelectedId.value) {
      stages.value[1].status = 'completed'
    }
  }
}
```

#### AI 聊天
```javascript
const sendStage2Chat = async () => {
  const text = stage2ChatInput.value.trim()
  if (!text) return
  stage2ChatLoading.value = true
  const res = await fetch(`/api/v1/projects/${projectId}/stages/2/chat`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ message: text })
  })
  if (!res.ok) throw new Error('发送失败')
  const data = await res.json()
  stage2Messages.value = data.messages || []
  stage2ChatInput.value = ''
  stage2ChatLoading.value = false
}
```

#### 生成推荐
```javascript
const generateStage2Recommend = async () => {
  stage2Loading.value = true
  try {
    const res = await fetch(`/api/v1/projects/${projectId}/stages/2/recommend`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' }
    })
    if (!res.ok) {
      const err = await res.json()
      throw new Error(err.detail || '推荐失败')
    }
    const data = await res.json()
    stage2Options.value = data.options || []
    ElMessage.success('技术栈推荐已更新，请查看方案卡片')
  } catch (error) {
    ElMessage.error('生成失败: ' + error.message)
  } finally {
    stage2Loading.value = false
  }
}
```

#### 选择方案
```javascript
const selectStage2Option = async (optionId) => {
  try {
    const res = await fetch(`/api/v1/projects/${projectId}/stages/2/confirm`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ option_id: optionId })
    })
    if (!res.ok) throw new Error('确认失败')
    stage2SelectedId.value = optionId
    ElMessage.success('技术栈方案已确认')
  } catch (error) {
    ElMessage.error('选择失败: ' + error.message)
  }
}
```

### 项目列表阶段映射修复 (`apps/web/pages/projects/index.vue`)

**问题**：编辑器页与列表页对 `current_stage` 的语义理解不一致，导致同一项目在两处显示的阶段名称不同。

**修复**：统一映射逻辑
```javascript
const stageMap = ['需求分析', '技术栈选型', '页面结构', '组件选择', '样式生成', '交互逻辑', '部署配置']

const getCurrentStageLabel = (currentStage) => {
  if (currentStage === 0) return '需求分析'
  return stageMap[currentStage] || '未知阶段'
}
```

---

## 遇到的问题与解决方案

### 问题 1: AI 返回的 JSON 被截断

**现象**: `AI returned invalid JSON: Expecting property name enclosed in double quotes`

**原因**: 模型输出长度超出默认 `max_tokens` 限制，导致 JSON 在 pros/cons 数组处被截断。

**解决**:
1. 在 `provider.chat()` 调用中显式传入 `max_tokens=4096`
2. 优化 Prompt，强制要求每个字段控制在 20 字以内，缩短整体输出

### 问题 2: 项目列表与编辑器的阶段显示不一致

**现象**: `current_stage=2` 的项目在列表页显示"技术栈选型"，在编辑器显示"页面结构"。

**原因**: 列表页 `stageMap` 以 0 为"未开始"，而编辑器 `stages` 数组以 0 为"需求分析"，两者偏移 1 位。

**解决**: 统一映射语义，`current_stage` 作为 `stages` 数组的 0-based 索引（0=需求分析，1=技术栈选型，2=页面结构...）。列表页新建项目默认显示"需求分析"。

### 问题 3: 用户在技术栈阶段缺乏与 AI 的讨论渠道

**现象**: 用户看到 3 个方案后，无法表达自己的偏好或约束（如"我不想要后端"、"我想用 React"），只能被动接受。

**解决**: 在 Stage 2 增加 AI 聊天侧边栏：
- 用户随时提出反馈
- 聊天消息作为上下文传入 `recommend` API
- 点击 "AI 重新生成推荐" 即可基于反馈获得更新的方案
- System Prompt 约束讨论范围在网站开发技术栈内，避免话题发散

---

## 接口定义

### GET /api/v1/projects/{id}/stages/2

**响应**:
```json
{
  "project_id": "9585d26c-9b18-4f54-8454-5ba6a3803f29",
  "stage_number": 2,
  "status": "completed",
  "options": [
    {
      "id": "option-a",
      "name": "极简静态博客方案",
      "architecture": "static",
      "frontend_framework": "astro",
      "backend_framework": "none",
      "database": "none",
      "ui_library": "tailwind",
      "deployment": "vercel",
      "reasoning": "纯静态生成，零后端成本，适配博客需求",
      "pros": ["开发部署简单", "访问速度快", "维护成本低"],
      "cons": ["搜索需第三方实现", "评论依赖第三方服务"]
    }
  ],
  "selected_option_id": "option-b",
  "messages": [{"role": "user", "content": "我只想要静态博客，不想维护后端"}]
}
```

### POST /api/v1/projects/{id}/stages/2/recommend

**响应**:
```json
{
  "options": [
    { "id": "option-a", "name": "...", ... },
    { "id": "option-b", "name": "...", ... },
    { "id": "option-c", "name": "...", ... }
  ]
}
```

### POST /api/v1/projects/{id}/stages/2/chat

**请求体**:
```json
{ "message": "我想用 React 而不是 Vue" }
```

**响应**:
```json
{
  "reply": "好的，我会在下一轮推荐中优先给出 React 相关的技术栈方案。",
  "messages": [...]
}
```

### POST /api/v1/projects/{id}/stages/2/confirm

**请求体**:
```json
{
  "option_id": "option-b"
}
```

**响应**:
```json
{
  "message": "技术栈选型已确认",
  "selected": {
    "id": "option-b",
    "name": "SSR内容博客方案",
    ...
  }
}
```

---

## 使用示例

### 完整联调流程

1. 完成 Stage 1 需求分析
2. 进入编辑器，点击左侧"技术栈选型"
3. 在左侧 AI 聊天面板提出你的偏好或约束（可选）
4. 点击"生成技术栈推荐"按钮
5. 查看 2-3 个方案卡片，对比架构、技术栈、优缺点
6. 如有不满意，继续与 AI 聊天反馈，然后点击"AI 重新生成推荐"
7. 点击"选择此方案"确认
8. 点击"进入下一阶段"进入 Stage 3

---

## 注意事项

1. **recommend API 依赖 Stage 1 分析结果**：若 Stage 1 未完成，调用 recommend 会返回 400 错误。
2. **max_tokens 必须设置**：Doubao-Seed-2.0-lite 等模型默认输出长度可能不足，建议 4096 tokens。
3. **Prompt 简洁化很重要**：pro/cons 和 reasoning 越短，解析失败率越低。
4. **方案 ID 必须唯一**：前后端通过 `option_id` 确认选择。
5. **聊天记录会作为 recommend 的上下文**：用户的反馈会直接影响下一轮方案生成，鼓励多轮迭代。

---

## 变更历史

| 日期 | 变更内容 | 作者 |
|------|----------|------|
| 2026-04-14 | 实现 Stage 2 后端 API、前端多方案卡片 UI、修复阶段映射 | AIWebGen Team |
| 2026-04-14 | 升级为 AI 协作模式：增加阶段内聊天、聊天上下文影响推荐生成、左右分栏布局 | AIWebGen Team |
