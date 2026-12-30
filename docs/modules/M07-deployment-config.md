# M07 - 部署配置模块 (Stage 7)

> **文档编号**: M07  
> **模块名称**: 部署配置  
> **创建时间**: 2026-04-14  
> **最后更新**: 2026-04-15  
> **状态**: 已完成（CodeAgent 工具链版本）

---

## 功能概述

本模块是 AIWebGen 项目的最终交付阶段，负责将前面所有阶段的配置和设计转化为**真实可运行的前端项目代码**。核心目标是让 AI 通过工具调用（write_file, read_file, run_terminal）直接操作本地工作区，生成完整的前端项目，并支持本地构建和预览。

本模块采用 **CodeAgent**（轻量版 Hermes Agent）架构，赋予 AI 工具调用能力，彻底取代了之前 `codegen.py` 的模板拼接方式。

---

## 技术方案

### 1. AI 工具链

#### file_tool (`app/tools/file_tool.py`)

| 函数 | 参数 | 返回 |
|------|------|------|
| `write_file(project_id, path, content)` | 项目 ID、相对路径、文件内容 | JSON: `{success, path, message/error}` |
| `read_file(project_id, path)` | 项目 ID、相对路径 | JSON: `{success, path, content/error}` |
| `list_files(project_id)` | 项目 ID | JSON: `{success, files/error}` |

#### terminal_tool (`app/tools/terminal_tool.py`)

| 函数 | 参数 | 返回 |
|------|------|------|
| `run_terminal(project_id, command, timeout)` | 项目 ID、命令、超时(秒) | JSON: `{success, command, returncode, stdout, stderr/error}` |

**命令白名单**: `npm`, `npx`, `nuxt`, `nuxi`, `node`, `git`, `pnpm`, `yarn`, `echo`, `cat`, `ls`, `mkdir`, `cp`, `mv`, `rm`

**安全机制**:
- 命令执行前按白名单校验
- `rm` 命令额外检测，禁止 `rm -rf /` 等危险操作
- 超时保护（默认 300s）
- 工作目录限制在项目工作区内

### 2. CodeAgent (`app/agent/code_agent.py`)

轻量版 Agent 循环，使用 OpenAI 格式 tools API：

```
┌──────────────────────────────────────────┐
│  System Prompt (代码生成专家)             │
│  User Prompt (设计数据 + 用户反馈)         │
├──────────────────────────────────────────┤
│  LLM 调用                                  │
│  ↓                                        │
│  有 tool_calls? ──是──→ 分发执行工具 ──→  │
│  ↓ 否                                     │
│  返回最终回复                              │
└──────────────────────────────────────────┘
```

**工具注册**:
- `write_file`: 写文件到工作区
- `read_file`: 读取工作区文件
- `list_files`: 列出工作区文件
- `run_terminal`: 执行安全命令

**最大迭代次数**: 20 次

### 3. 后端 API 设计

| 端点 | 方法 | 功能 |
|------|------|------|
| `/api/v1/projects/{id}/stages/7` | GET | 获取 Stage 7 状态（代码生成/构建/预览状态 + 聊天记录） |
| `/api/v1/projects/{id}/stages/7/generate` | POST | 调用 CodeAgent 生成项目代码 |
| `/api/v1/projects/{id}/stages/7/chat` | POST | 与 AI 讨论代码生成、构建和部署 |
| `/api/v1/projects/{id}/stages/7/build` | POST | 执行 `npx nuxi generate` 构建 |
| `/api/v1/projects/{id}/stages/7/preview` | POST | 启动本地预览服务器 |
| `/api/v1/projects/{id}/stages/7/stop-preview` | POST | 停止预览服务器 |

#### Pydantic Schemas

```python
class Stage7ChatRequest(BaseModel):
    message: str


class Stage7ChatResponse(BaseModel):
    reply: str
    messages: List[dict]


class Stage7Output(BaseModel):
    project_id: str
    stage_number: int
    status: str
    generated: bool
    built: bool
    preview_url: Optional[str] = None
    generated_files: List[str] = []
    last_build_log: Optional[str] = None
    messages: List[dict] = []


class Stage7GenerateResponse(BaseModel):
    generated_files: List[str]
    message: str
    agent_reply: str
    tool_calls: List[dict] = []


class Stage7BuildResponse(BaseModel):
    success: bool
    stage: str
    stdout: str
    stderr: str


class Stage7PreviewResponse(BaseModel):
    project_id: str
    port: int
    url: str
```

### 4. 前端交互设计

编辑器页面 Stage 7 区域采用**左右分栏布局**：
- **左侧 `w-80`：AI 聊天窗口**
  - 显示阶段内历史消息（user / assistant）
  - 底部输入框 + 发送按钮，支持 Enter 快捷发送
  - 用户可在此提出代码修改需求（如"把首页背景改成暗色"）
- **右侧自适应：操作和预览区**
  - 顶部：状态仪表盘（代码生成/本地构建/预览状态）
  - 中部：操作按钮（生成代码、构建、预览控制）
  - 生成后显示 AI 响应摘要和文件列表
  - 构建后显示日志
  - 预览运行时显示 iframe 实时预览 + 新窗口打开按钮

---

## 实现细节

### 后端核心 (`apps/server/app/api/v1/endpoints/stages.py`)

#### 生成 API
```python
@router.post("/7/generate", response_model=Stage7GenerateResponse)
async def stage7_generate(project_id: str, db: AsyncSession = Depends(get_db)):
    """根据 Stage 3-6 数据，调用 CodeAgent 生成真实可运行的 Nuxt 3 项目代码"""
    # 1. 获取 Stage 1-6 数据作为设计上下文
    merged_data = await _aggregate_stage_data(db, project_id)
    
    # 2. 获取 Stage 7 聊天记录，作为上下文
    stage7 = await _get_or_create_stage(db, project_id, 7)
    chat_messages = stage7.output_data.get("messages", []) if stage7.output_data else []
    
    # 3. 构建 System Prompt（约束 AI 生成真实代码，非占位符）
    system_prompt = (
        "你是一位资深的前端开发专家。你的任务是根据提供的设计数据，"
        "使用 write_file 和 run_terminal 工具在工作区中生成一个完整、可运行的 Nuxt 3 + Vue 3 网站。\n"
        "要求：\n"
        "1. 使用 Tailwind CSS 进行样式编写。\n"
        "2. 不要写占位符内容。必须根据 business_info 填充真实的标题、描述、文字、图片链接等。\n"
        "3. 页面结构必须符合 design_data 中的 pages 和 sections。\n"
        "4. 美观大方，响应式适配。\n"
        "5. 先写入 package.json、nuxt.config.ts、tailwind.config.js、assets/css/main.css、layouts/default.vue。\n"
        "6. 然后为每个页面写入 pages/*.vue 文件。\n"
        "7. 所有文件写完后，调用 run_terminal(\"npm install\") 安装依赖。\n"
    )
    
    # 4. 调用 CodeAgent
    agent_result = await run_code_agent(
        system_prompt=system_prompt,
        messages=[{"role": "user", "content": user_prompt}],
        project_id=project_id,
        max_iterations=20,
    )
    
    # 5. 更新状态并返回
    return Stage7GenerateResponse(
        generated_files=files,
        message="代码生成任务已完成",
        agent_reply=agent_result["reply"],
        tool_calls=agent_result["tool_calls"],
    )
```

#### 聊天 API
```python
@router.post("/7/chat", response_model=Stage7ChatResponse)
async def stage7_chat(project_id: str, request: Stage7ChatRequest, db: AsyncSession = Depends(get_db)):
    """与 AI 讨论代码生成、构建和部署事宜"""
    system_prompt = (
        "你是一位资深的前端开发专家和 DevOps 工程师。用户正在进行网站代码生成、本地构建和部署配置。"
        "请专注于**网站开发、构建、预览和部署**相关的讨论（如代码结构、页面组件、样式调整、Nuxt/Vue/React、Vercel部署等）。"
    )
    # ... 消息持久化、调用 AI、返回结果
```

### 前端核心 (`apps/web/pages/projects/[id]/editor.vue`)

#### Stage 7 状态定义
```javascript
const stage7Status = ref({
  generated: false,
  built: false,
  preview_url: null,
  generated_files: [],
  last_build_log: null
})
const stage7Loading = ref('')
const buildLog = ref('')
const deployTarget = ref('local')

const stage7Messages = ref([])
const stage7ChatInput = ref('')
const stage7ChatLoading = ref(false)
const stage7AgentReply = ref('')
```

#### AI 聊天
```javascript
const sendStage7Chat = async () => {
  const text = stage7ChatInput.value.trim()
  if (!text) return
  stage7ChatLoading.value = true
  const res = await fetch(`/api/v1/projects/${projectId}/stages/7/chat`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ message: text })
  })
  if (!res.ok) throw new Error('发送失败')
  const data = await res.json()
  stage7Messages.value = data.messages || []
  stage7ChatInput.value = ''
  stage7ChatLoading.value = false
}
```

#### 生成代码
```javascript
const generateStage7 = async () => {
  stage7Loading.value = 'generate'
  const res = await fetch(`/api/v1/projects/${projectId}/stages/7/generate`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' }
  })
  if (!res.ok) throw new Error('生成失败')
  const data = await res.json()
  stage7Status.value.generated = true
  stage7Status.value.generated_files = data.generated_files || []
  stage7AgentReply.value = data.agent_reply || ''
  ElMessage.success(data.message || '代码生成完成')
  await loadStage7()
}
```

---

## 架构演进

### 旧方案：codegen.py 模板拼接
- **问题**: 硬编码字符串模板，产出占位符页面（"主标题"/"副标题"/"Card content"）
- **结果**: 用户看到后觉得产品没有用，AI 参与度低

### 新方案：CodeAgent 工具调用
- **优势**: AI 直接调用 write_file 写真实代码，根据设计数据填充内容
- **结果**: 产出真实可用、带样式的页面

---

## 持久化格式

```json
{
  "generated": true,
  "agent_reply": "代码生成完成，已安装所有依赖。",
  "tool_calls": [
    {"name": "write_file", "arguments": {"path": "pages/index.vue", "content": "..."}, "result": "..."},
    {"name": "run_terminal", "arguments": {"command": "npm install"}, "result": "..."}
  ],
  "messages": [
    {"role": "user", "content": "把首页背景改成深色模式"},
    {"role": "assistant", "content": "好的，我会在下一轮生成中更新样式配置。"}
  ]
}
```

---

## 注意事项

1. **CodeAgent 依赖 Stage 1-6 的数据**: 如果前面的阶段没有完成，`_aggregate_stage_data` 返回的数据可能不完整，影响生成质量。
2. **npm install 超时**: 大型项目安装依赖可能超时，默认 300s，如需调整可修改 `run_terminal` 参数。
3. **预览端口冲突**: 后端动态分配端口（自动重试），一般不会冲突。
4. **白名单命令安全**: `terminal_tool.py` 有命令白名单校验，不要绕过它直接调用 subprocess。
5. **工具调用日志**: `tool_calls` 字段记录了每次工具调用的参数和结果，可用于调试 AI 行为。

---

## 变更历史

| 日期 | 变更内容 | 作者 |
|------|----------|------|
| 2026-04-14 | 创建基础版本（基于 codegen.py 模板） | AIWebGen Team |
| 2026-04-15 | 升级为 CodeAgent 工具链架构，取代模板生成 | AIWebGen Team |
