# AIWebGen 架构原则

> 核心架构决策文档 - 所有开发和文档必须遵循
> 
> **类比 Hermes Agent 架构**：LLM 为核心 + 工具循环 + 用户交互

---

## 项目定位

AIWebGen 是一个 **以 LLM 为核心的前端生成平台**，架构类似于 Hermes Agent：

| 层级 | 职责 | 实现 |
|------|------|------|
| **前端** | UI 和交互逻辑 | Nuxt 3 + Vue 3 |
| **后端** | 业务框架、工作流、上下文注入 | FastAPI + Agent 循环 |
| **核心** | LLM 推理 + 工具调用 | code_agent.py |

**不是**"前端 + 后端 + AI 辅助"的传统架构，而是 **LLM 驱动一切**：

- 用户通过 UI 与 LLM 对话
- LLM 通过工具循环调用完成生成
- 后端只负责调度、上下文注入、状态持久化

---

## 第一原则：LLM 驱动，而非脚本驱动

### 核心决策

AIWebGen 是 **LLM 驱动** 的前端生成平台。所有 Stage 的核心逻辑由 LLM 通过工具循环自主完成，后端只负责：

1. **调度**：创建异步任务，不阻塞 HTTP
2. **解析**：从 `tool_calls` 提取 LLM 写入的数据
3. **存储**：持久化 Stage 状态到数据库

### 禁止的做法

❌ **脚本轮询等待 AI 完成**
- 不要用 curl 循环轮询任务状态
- 不要用 sleep 等待后端返回
- AI 生成时间不可预测，应由 LLM 自主完成

❌ **依赖 AI 文本回复解析 JSON**
- AI 回复可能截断、格式错误
- 必须通过 `write_file` 工具写入完整 JSON

❌ **后端硬编码 Prompt + 脚本渲染**
- 这是旧版 OpenClaw 的做法
- 新架构使用 `stage_agent.py` 加载 Agent 身份文档

### 正确的做法

✅ **LLM 工具循环**

```python
# code_agent.py 的核心循环
for _ in range(max_iterations):  # 最多 15 次
    response = await provider.chat(messages, tools=TOOL_SCHEMAS)
    
    if response.tool_calls:
        # 执行工具（write_file, read_file, run_terminal）
        result = await dispatch_tool(tool_call)
        messages.append(tool_result)
        # 继续循环，让 LLM 根据结果决定下一步
    else:
        # LLM 决定结束，返回最终回复
        return response.content
```

✅ **JSON 数据提取方式**

```python
# 正确：从 tool_calls.arguments.content 提取
for tc in tool_calls:
    if tc["name"] == "write_file":
        path = tc["arguments"]["path"]
        content = tc["arguments"]["content"]  # 这才是 JSON 数据！
        if "stage3_page_structure.json" in path:
            options = json.loads(content)

# 错误：从 tool_calls.result 提取
# result 是工具执行结果 {"success": true}，不是文件内容
```

---

## 后端核心职责

后端不生成内容，只负责 **调度、上下文注入、状态管理**：

### 1. 上下文注入（最关键）

每个 Stage 调用时，后端必须注入前置 Stage 的结果到 System Prompt：

```python
# stage_agent.py 中的上下文注入
def build_system_prompt(stage: int, design_context: str, extra_context: dict = None) -> str:
    agent_doc = _load_agent_doc(stage)  # 加载身份文档
    
    # 注入前置 Stage 数据
    if extra_context:
        prompt_parts.append("## 补充信息\n")
        for key, value in extra_context.items():
            prompt_parts.append(f"### {key}\n{value}\n")
    
    return "".join(prompt_parts)
```

**如果不注入上下文，LLM 会重新询问基础信息，导致流程混乱。**

### 2. 工作流调度

```python
# stages_generate_async.py 中的工作流
async def stage3_generate_async(project_id, ...):
    # 1. 获取前置数据
    stage1 = await _get_or_create_stage(db, project_id, 1)
    stage2 = await _get_or_create_stage(db, project_id, 2)
    
    # 2. 注入到 Prompt
    requirement_json = json.dumps(stage1.output_data)
    tech_stack_json = json.dumps(stage2.output_data)
    
    # 3. 启动 Agent 循环
    result = await run_stage_agent(
        stage=3,
        user_message=f"需求: {requirement_json}\n技术栈: {tech_stack_json}",
        ...
    )
    
    # 4. 提取并存储结果
    options = extract_from_tool_calls(result)
    stage3.output_data = options
    stage3.status = "completed"
```

### 3. 异步任务管理

使用内存 TaskManager，避免 HTTP 超时：

```python
# tasks.py
class TaskManager:
    tasks: dict[str, Task] = {}
    
    async def create_task(self, coro) -> str:
        task_id = f"task-{uuid4().hex[:12]}"
        self.tasks[task_id] = Task(status="pending", ...)
        asyncio.create_task(self._run_wrapper(task_id, coro))
        return task_id
```

---

## Stage Agent 架构

### 文件结构

```
apps/server/app/agent/
├── stage_agent.py      # Stage 调度器，加载身份文档
├── code_agent.py       # 工具循环核心，支持 write/read/terminal
└── tools/
    ├── file_tool.py    # write_file, read_file, list_files
    └── terminal_tool.py # run_terminal
```

### 工作流程

```
用户请求 → API 创建异步任务
                ↓
         TaskManager 启动协程
                ↓
         run_stage_agent(stage=3)
                ↓
         加载 docs/agents/stage3-*.md
                ↓
         run_code_agent(tools=[write, read, terminal])
                ↓
         LLM 自主调用工具循环（最多 15 次）
                ↓
         LLM 决定结束，返回 reply + tool_calls
                ↓
         后端从 tool_calls 提取 JSON 数据
                ↓
         存储到数据库，任务标记完成
```

### Agent 身份文档

每个 Stage 有独立的身份文档（`docs/agents/stage{n}-*.md`），定义：

1. **角色定位**：资深前端架构师、样式设计师等
2. **输入输出**：从哪个 Stage 获取数据，输出什么格式
3. **工作流**：工具调用顺序（read → 设计 → write → 更新记忆）
4. **JSON 格式**：必须与后端解析逻辑一致

---

## 方案 ID 统一规范

### 格式约定

所有 Stage 的方案 ID 统一使用 `opt-{n}` 格式：

| Stage | 方案 ID | JSON 文件名 |
|-------|---------|-------------|
| 3 | opt-1, opt-2, opt-3 | stage3_page_structure.json |
| 4 | opt-1, opt-2, opt-3 | stage4_components.json |
| 5 | opt-1, opt-2, opt-3 | stage5_styles.json |
| 6 | opt-1, opt-2, opt-3 | stage6_interactions.json |

### JSON 结构

```json
{
  "options": [
    {
      "id": "opt-1",
      "name": "方案名称",
      "description": "方案描述",
      "pages": [...]
    },
    {
      "id": "opt-2",
      "name": "方案名称",
      ...
    }
  ]
}
```

**注意**：`options` 是顶层键，数组内每个元素必须有 `id`。

---

## 调试原则

### 不要轮询，直接检查结果

当 AI 生成任务启动后：

1. **等待合理时间**（90-120s），让 LLM 完成工具循环
2. **直接检查 workspace**：看 `write_file` 是否生成了文件
3. **直接检查数据库**：看 Stage 状态和 `output_data`

```bash
# 正确的检查方式
sleep 90
ls workspace/{project_id}/
cat workspace/{project_id}/stage3_page_structure.json

# 错误的检查方式
for i in {1..60}; do
  curl tasks/{id}  # 轮询浪费资源
  sleep 2
done
```

---

## 文档一致性检查清单

每次修改代码或文档时，确认：

- [ ] Agent 身份文档的 JSON 格式与后端解析一致
- [ ] 方案 ID 使用 `opt-{n}` 格式
- [ ] Prompt 明确要求 `write_file` 写入 JSON 文件
- [ ] 工具循环相关修改反映在架构文档
- [ ] 不引入脚本轮询或硬编码 Prompt

---

*Last updated: 2026-04-16*