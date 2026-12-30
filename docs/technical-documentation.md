# AIWebGen 技术开发文档

> **文档版本**: 1.1  
> **最后更新**: 2026-04-23  
> **覆盖阶段**: Phase 1 (端到端闭环) → Phase 2 (架构重构与真实 LLM 恢复) → Phase 3 (仓库推送与云端部署)  
> **分支**: `feature/complete-stages`  
> **仓库**: `https://gitee.com/scie207/webgentest`

---

## 目录

1. [项目概述与定位](#1-项目概述与定位)
2. [整体架构设计](#2-整体架构设计)
3. [Phase 1：端到端生成流程闭环 (Stage 1-7)](#3-phase-1端到端生成流程闭环-stage-1-7)
4. [Phase 2：架构重构与真实 LLM 恢复](#4-phase-2架构重构与真实-llm-恢复)
5. [Phase 3：仓库推送与云端部署](#5-phase-3仓库推送与云端部署)
6. [核心模块技术实现](#6-核心模块技术实现)
7. [数据库与状态管理](#7-数据库与状态管理)
8. [安全设计与边界处理](#8-安全设计与边界处理)
9. [测试验证方法论](#9-测试验证方法论)
10. [部署与运维](#10-部署与运维)
11. [开发规范与工作流](#11-开发规范与工作流)
12. [关键踩坑记录 (Pitfalls)](#12-关键踩坑记录-pitfalls)
13. [未来规划 (Roadmap)](#13-未来规划-roadmap)

---

## 1. 项目概述与定位

### 1.1 项目简介

**AIWebGen** 是一个 **以 LLM 为核心的前端网站生成平台**。用户仅需通过自然语言对话与少量点击确认，即可得到一个完整的、可直接在浏览器中预览的现代化网站（Nuxt 3 / Vue 3 / Tailwind CSS）。

产品口号：**从灵感到代码，全程人机协作**。

### 1.2 核心定位

AIWebGen 不是传统的"表单输入 → 脚本生成"工具，而是 **LLM 驱动一切** 的智能平台：

| 层级 | 职责 | 实现 |
|------|------|------|
| **前端** | UI 和交互逻辑 | Nuxt 3 + Vue 3 + Element Plus |
| **后端** | 业务框架、工作流、上下文注入 | FastAPI + SQLAlchemy (Async) |
| **核心** | LLM 推理 + 工具调用循环 | `code_agent.py` (Tool Use Loop) |

### 1.3 第一性原则：LLM 驱动，非脚本驱动

- ✅ **LLM 工具循环**：AI 通过 `write_file`、`read_file`、`run_terminal` 工具循环，自主完成代码生成、文件操作和构建任务。
- ❌ **禁止后端硬编码 Prompt + 脚本渲染**：这是旧架构的做法，已废弃。
- ❌ **禁止依赖 AI 文本回复解析 JSON**：AI 回复可能截断、格式错误，必须通过工具调用写入文件。
- ❌ **禁止脚本轮询等待 AI 完成**：生成时间不可预测，应由 LLM 自主决定何时结束。

---

## 2. 整体架构设计

### 2.1 系统架构图

```
┌─────────────────────────────────────────────────────────────────┐
│                         用户浏览器                              │
│  ┌──────────────┐  ┌──────────────┐  ┌──────────────────────┐  │
│  │  首页/登录   │  │  项目列表    │  │   Stage 编辑器       │  │
│  │  (Nuxt3)     │  │  (Nuxt3)     │  │   (editor.vue)       │  │
│  └──────────────┘  └──────────────┘  └──────────────────────┘  │
└─────────────────────────────────────────────────────────────────┘
                              │ HTTP / SSE Chat
                              ▼
┌─────────────────────────────────────────────────────────────────┐
│                     FastAPI 后端 (port 8000)                    │
│  ┌─────────────┐ ┌─────────────┐ ┌──────────────────────────┐  │
│  │ Auth/JWT    │ │ Projects CRUD│ │  stages.py (同步 API)   │  │
│  └─────────────┘ └─────────────┘ └──────────────────────────┘  │
│  ┌─────────────────────────┐ ┌──────────────────────────────┐  │
│  │ stages_generate_async.py│ │ tasks.py (异步任务管理器)    │  │
│  │  /3/generate ~ /7/generate│ │                            │  │
│  └─────────────────────────┘ └──────────────────────────────┘  │
│  ┌─────────────────────────┐ ┌──────────────────────────────┐  │
│  │  Agent 层               │ │  Core 工具层                 │  │
│  │  stage_agent.py         │ │  builder.py / preview.py    │  │
│  │  code_agent.py          │ │  git.py / file_tool.py      │  │
│  └─────────────────────────┘ └──────────────────────────────┘  │
└─────────────────────────────────────────────────────────────────┘
                              │ SQLAlchemy (SQLite / MySQL)
                              ▼
┌─────────────────────────────────────────────────────────────────┐
│                        SQLite (aiwebgen.db)                     │
│         projects  │  stage_states  │  users                    │
└─────────────────────────────────────────────────────────────────┘
```

### 2.2 Agent 两层架构

AIWebGen 借鉴 **Hermes Agent** 架构，实现两层 Agent 模型：

```
Stage Agent (调度层)          Code Agent (执行层)
┌─────────────────┐          ┌─────────────────┐
│ 加载身份文档     │─────────▶│ 维护对话历史     │
│ 注入设计上下文   │          │ 注册工具 Schema  │
│ 构建 System Prompt│         │ 执行工具循环     │
│ 更新项目记忆     │          │ 返回最终回复     │
└─────────────────┘          └─────────────────┘
```

#### 2.2.1 Stage Agent (`app/agent/stage_agent.py`)
- 负责业务调度与上下文组装。
- 加载 `docs/agents/stage{n}-*.md` 身份文档。
- 注入 `design-context.md` 项目记忆（跨阶段数据共享）。
- 构建三段式 System Prompt：身份文档 + 设计记忆 + 强制规则。

#### 2.2.2 Code Agent (`app/agent/code_agent.py`)
- 负责底层工具调用循环。
- 维护与 LLM 的 `conversation` 状态。
- 向模型注册 `tools` schema（`write_file`, `read_file`, `list_files`, `run_terminal`）。
- 解析 `message.tool_calls` 并分发到真实本地工具。
- 最多 15 轮迭代，直到模型不再调用工具。

### 2.3 工具调用循环 (Tool Use Loop)

```python
# code_agent.py 的核心执行流程
for _ in range(max_iterations):
    response = await provider.chat(messages, tools=TOOL_SCHEMAS)
    
    if response.tool_calls:
        # 将工具调用加入对话
        messages.append(response)
        
        for tool_call in response.tool_calls:
            result = await _dispatch_tool(tool_call)
            messages.append({"role": "tool", "content": result, "tool_call_id": tool_call.id})
        
        # 继续循环，让 LLM 根据结果决定下一步
    else:
        # LLM 决定结束，返回最终回复
        return response.content
```

**核心优势**：
1. AI 可以直接写入文件（HTML 预览、JSON 配置），无需后端做额外解析。
2. AI 可以执行终端命令（如 `npx nuxi generate`），实现真实的构建流程。
3. 跨阶段数据通过文件 (`design-context.md`) 传递，避免上下文丢失。

---

## 3. Phase 1：端到端生成流程闭环 (Stage 1-7)

### 3.1 目标定义

实现 AIWebGen 从"需求输入"到"可预览网站"的完整 7 阶段闭环。

**成功标准**：
- [x] 用户可以在前端编辑器中完成全部 7 个阶段的操作
- [x] 每个阶段的 AI 生成结果可以在前端展示并供用户选择
- [x] 阶段间的状态流转（保存 / 确认 / 下一步）无竞态、无跳过
- [x] Stage 7 能够输出可运行的 HTML 文件并启动局域网预览服务器
- [x] 预览链接可以通过 `192.168.x.x:3100` 等内网 IP 在局域网内访问

### 3.2 7 阶段工作流

| 阶段 | 名称 | 功能 | 输入 | 输出 |
|------|------|------|------|------|
| 1 | 需求分析 | 自然语言/图片解析 → 结构化需求 | 文本/图片 | `project_type`, `pages[]`, `features[]` |
| 2 | 技术栈选型 | 推荐 3 套技术方案 | Stage 1 结果 | `recommendation` (UI库, CSS框架, 部署平台) |
| 3 | 页面结构 | 生成路由与 Section 列表 | Stage 1+2 | 3 套页面结构方案 (JSON + HTML 预览) |
| 4 | 组件选择 | 为每个组件生成多套样式 | Stage 3 | 批量组件配置 (Batch Prompt) |
| 5 | 样式生成 | 生成全局配色与主题 | Stage 4 | 3 套主题 (preset) |
| 6 | 交互逻辑 | 生成 CSS/JS 动效方案 | Stage 5 | 3 套交互方案 (preset) |
| 7 | 部署配置 | 生成完整代码 + 构建 + 预览 | Stage 1-6 全部 | 可运行项目 + 预览服务器 |

### 3.3 关键技术决策

#### 3.3.1 异步任务化生成架构
- **原因**: FastAPI 默认请求超时 60s，LLM 生成经常超过 300s。
- **实现**: `app/core/tasks.py` 实现轻量级 `TaskManager`，前端通过 `pollTask()` 轮询 `/api/v1/tasks/{task_id}`。

#### 3.3.2 阶段解耦与数据合并策略
- **原因**: 直接覆盖 `output_data` 会导致 `selected_option_id` 丢失，后续阶段校验失败。
- **实现**: `save` 时读取 `existing_output` 并合并，保留已选择的方案 ID。

#### 3.3.3 Stage 4 批量生成
- **优化**: 从"逐个组件调用 LLM"改为"单次 Batch Prompt 生成所有组件"。
- **效果**: 耗时从 420s+ 降至 **47s**。

#### 3.3.4 前端状态锁与竞态防护
- **实现**: `isNavigating` 布尔锁 + `lastNavigateTime` 3s 时间戳冷却 + 后端 `current_stage` 校准。

---

## 4. Phase 2：架构重构与真实 LLM 恢复

### 4.1 目标

将 Phase 1 中为保稳定性而退化的"硬编码 Preset"恢复为 **真实 LLM 驱动**，并支持 **全栈技术栈（Nuxt Fullstack, Next.js, Astro）** 的构建与预览。

### 4.2 真实 LLM 恢复

#### 4.2.1 模型切换与优化
- 从 `glm-5.1` (慢、易截断) 切换至更快的模型（如 `qwen-turbo`、`kimi-for-coding`）。
- 优化 Prompt 长度，压缩无效上下文。
- 恢复 Stage 3/4/5/6 的真实 LLM 调用，替代硬编码 preset。

#### 4.2.2 Stage 7 动态模板渲染
- 不再依赖 LLM 逐页生成 HTML，改为 **Python 动态模板渲染**。
- 基于 Stage 5 主题动态填充 4 页 HTML 模板（index / articles / article / about）。
- 通过 Python f-string 注入颜色、文本、布局变量。
- 生成耗时降至 **0.5s**。

### 4.3 多技术栈构建支持

#### 4.3.1 构建路由 (`app/core/builder.py`)
- 根据 Stage 2 的技术栈选择，自动路由到对应构建命令：
  - `nuxt-static` → `npx nuxi generate`
  - `nuxt-fullstack` → `npx nuxi build`
  - `nextjs` → `npm run build`
  - `astro` → `npm run build`
- **Prisma DB 同步**: Nuxt build 会将 `node_modules` 打包，导致 `dev.db` 被覆盖为空。修复：构建后自动 `cp prisma/dev.db .output/server/node_modules/.prisma/client/dev.db`。

#### 4.3.2 动态预览服务器 (`app/core/preview.py`)
- 端口范围 `3100-3999`，自动扫描分配，支持多项目并发预览。
- **Bind 与 URL 分离**: 绑定 `0.0.0.0` 支持 LAN 访问，返回 `localhost` 给浏览器。
- 使用 `node .output/server/index.mjs` 启动生产服务器，而非 `npm run dev`（避免 Vite HMR 子进程残留）。

#### 4.3.3 项目下载 (`POST /stages/7/download`)
- 打包源码 + `README.md` + 构建产物 (`dist/` 或 `.output/`)。
- 排除 `node_modules`、`.git`、`.nuxt` 等大文件。
- 支持 RFC 5987 UTF-8 文件名（中文项目名称兼容）。

---

## 5. Phase 3：仓库推送与云端部署

### 5.1 目标

实现项目代码一键推送至云端 Git 仓库，并提供 GitOps 部署引导。

### 5.2 仓库推送功能

#### 5.2.1 Git 核心封装 (`app/core/git.py`)
| 函数 | 功能 | 安全特性 |
|------|------|----------|
| `init_repo` | 若 `.git` 不存在则 `git init -b main` | 自动设置 `user.name/email` |
| `set_remote` | 设置或更新 `origin` 地址 | 自动 `add` 或 `set-url` |
| `commit_all` | `git add -A` + `commit` | 自动生成 `.gitignore` 排除依赖 |
| `push_to_remote` | 推送至远端 | **严格禁止 `--force`**，注入 Token 至 URL |

#### 5.2.2 Token 认证机制
- 用户在 UI 输入私人令牌（密码框，不落盘）。
- 后端拼接认证 URL：`https://oauth2:{token}@gitee.com/user/repo.git`。
- 执行 `git remote set-url origin <auth_url>`，确保 Git 使用 Token 认证。
- 返回日志中自动过滤/脱敏 Token。

#### 5.2.3 API 端点
- `POST /api/v1/projects/{project_id}/stages/7/push`
- 接收 `{"token": "...", "remote_url": "..."}`。
- 分步执行并返回结构化日志：`[{step: "初始化代码库", status: "ok", msg: "..."}]`。

### 5.3 云端部署指南

- **GitOps 教育面板**：解释 Push → Build → Deploy 自动化工作流。
- **平台推荐卡片**：
  - **Vercel**: 前端首选，零配置 GitOps 集成。
  - **Prisma**: 数据库云端连接池与监控支持。
  - **EdgeOne**: 腾讯云边缘部署，国内访问极快。
  - **Gitee Pages**: 依托代码托管平台，静态展示稳定。

---

## 6. 核心模块技术实现

### 6.1 异步任务管理器 (`app/core/tasks.py`)
- 基于 `asyncio.Lock` 的内存任务注册表。
- 自动状态流转：`pending` → `running` → `completed` / `failed`。
- TTL 清理机制（默认 3600s），防止内存泄漏。

### 6.2 工作区管理 (`app/core/workspace.py`)
- 每个项目对应 `workspace/project-{id}/` 独立目录。
- Agent 通过 `write_file` 工具写入文件，`run_terminal` 执行构建。
- **项目目录铁律**: 绝对禁止使用 `/tmp` 存放项目（重启会被清理）。

### 6.3 预览服务 (`app/core/preview.py`)
- 支持静态 (`python -m http.server`) 和动态 (`node .output/server/index.mjs`) 预览。
- 端口分配策略：项目 ID Hash 确定性映射到 `3100-3999`。
- 残留进程清理：`fuser -k {port}/tcp` + `pkill -P` 双保险。

### 6.4 认证与授权
- JWT Token 机制，有效期 7 天。
- `authFetch` 封装前端认证请求，401 自动登出。
- 中间件 `middleware/auth.ts` 保护路由。

---

## 7. 数据库与状态管理

### 7.1 核心 Schema

```sql
CREATE TABLE projects (
    id TEXT PRIMARY KEY,
    name TEXT,
    user_id TEXT,
    current_stage INTEGER DEFAULT 1,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE stage_states (
    id TEXT PRIMARY KEY,
    project_id TEXT,
    stage_number INTEGER,
    status TEXT DEFAULT 'pending',  -- pending | running | completed
    output_data TEXT DEFAULT '{}',  -- JSON 列
    selected_option_id TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (project_id) REFERENCES projects(id)
);
```

### 7.2 SQLAlchemy Async + SQLite JSON 列陷阱 (重大 Bug 修复)
- **问题**: 直接修改 `stage.output_data` 字典（原地 mutation）不会触发 SQLAlchemy 的 dirty flag，导致 `commit()` 静默失败。
- **修复**: 
  1. 全库清理 `flag_modified()` 调用（共 36 处）。
  2. 统一使用防御性拷贝模式：
     ```python
     output = dict(stage.output_data or {})
     output["key"] = "val"
     stage.output_data = output
     await db.commit()
     ```

---

## 8. 安全设计与边界处理

| 场景 | 处理策略 |
|------|----------|
| Git 强制推送 | **严格禁止** `--force`，仅使用标准 `push`，保护远程历史 |
| Token 安全 | UI 密码框输入，后端仅内存使用，日志脱敏，不落盘 |
| 终端命令白名单 | `run_terminal` 仅允许安全命令（npm, npx, node, git 等），禁止 `rm -rf /` 等危险操作 |
| 数据库备份 | 诊断阶段绝对禁止删除数据库，必须先分析根因并确认备份安全 |
| 远程历史保护 | 白名单已移除 force push 权限，防止意外覆盖 |

---

## 9. 测试验证方法论

### 9.1 前端驱动测试 (Frontend-Driven Testing)
- **铁律**: 必须通过浏览器真实模拟用户操作，不能仅靠 API 测试或数据库查询。
- **流程**: `browser_navigate` → `browser_click` → 观察 UI 反应 → 验证数据。
- **常见陷阱**: 声称"验证通过"但只查了 API/DB，未验 UI 功能（组件预览点击无反应）。

### 9.2 测试覆盖范围
| 测试项 | 方法 | 状态 |
|--------|------|------|
| Stage 1-7 API 级端到端 | `curl` + Python 脚本 | ✅ 通过 |
| 前端完整流程 | Browser 工具模拟用户 | ✅ 通过 |
| 状态持久化与竞态 | 快速点击/刷新/跳转 | ✅ 通过 |
| Stage 7 构建+预览 | 真实 Nuxt 项目生成并访问 | ✅ 通过 |
| 购物车数据绑定 | API + UI 双重验证 | ✅ 通过 |
| 登录/注册 | Cookie 认证 + 前后端联调 | ✅ 通过 |

---

## 10. 部署与运维

### 10.1 环境要求
- **Python**: 3.11+
- **Node.js**: 18+
- **数据库**: SQLite (开发) / MySQL (生产)
- **WSL**: 项目在 Windows 子系统下运行，文件系统挂载于 `/home/chenjiety/projects/webgentest`

### 10.2 启动命令
```bash
# 后端
cd apps/server && source venv/bin/activate && uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload

# 前端
cd apps/web && npx nuxt dev --host 0.0.0.0 --port 3000
```

### 10.3 Gateway 管理
- **Agent 禁止执行** gateway 启停/重启命令（会导致终端空转卡死 10+ 分钟）。
- **正确做法**: 提示用户手动执行 `sudo /home/chenjiety/.local/bin/hermes gateway restart --system`。

---

## 11. 开发规范与工作流

### 11.1 Git 工作流
- **禁止 `--force`**: 会覆盖远程历史。首次推送用 `-u`，后续普通 `push`。
- **自动推送**: 本地有 commit 即自动推送到远程，无需每次询问。
- **文档同步**: 代码改动提交时，必须同步更新对应的模块文档和进度文档。

### 11.2 文档驱动开发
- 每完成一个 Stage 的功能，必须同步补齐 `docs/modules/Mxx-xxx.md`。
- 复杂功能开发前，必须先写 Plan 文档（Markdown），明确阶段目标、接口变更、前后端分工。
- 更新 `docs/development/progress.md` 确认完整后再提交推送。

### 11.3 后台服务启动铁律
- ✅ **只使用** `terminal(background=true)` 启动长期运行的后台服务。
- ❌ **绝对不要用** `nohup ... &`，会导致 bash 阻塞卡死。

---

## 12. 关键踩坑记录 (Pitfalls)

详见 `docs/development/pitfalls.md` 和 `docs/technical/pitfalls.md`。

### 12.1 Top 5 高频问题
1. **SQLAlchemy JSON 原地修改不触发更新** → 必须使用 `dict()` 防御性拷贝。
2. **Nuxt Build 打包空 `dev.db`** → 构建后必须手动同步数据库到 `.output`。
3. **Vite IPC 崩溃** → `rm -rf .nuxt .output node_modules/.vite`。
4. **预览端口被占用** → 使用 `fuser -k` 按端口清理，双向检测 `127.0.0.1/0.0.0.0`。
5. **前端 `authFetch` 返回 Response 对象** → 需调用 `.json()` 解析数据。

### 12.2 SSE 流式聊天历史不持久化 — Python 闭包变量陷阱

**日期**: 2026-04-23  
**影响**: Stage 1-7 聊天对话无法保存，页面刷新后历史丢失  
**文件**: `apps/server/app/api/v1/endpoints/sse_chat.py`

#### 症状

前端 SSE 流正常工作，Network 显示 `POST /sse/chat` → 200 OK + 有效数据流。但：
- 后端日志无任何 `[SSE_SAVE]` 输出
- 数据库 `stage_states.input_data` 只有一条 AI 摘要，用户消息完全丢失
- 最终报错：`event: error data: {"detail": "cannot access local variable 'chat_history' where it is not associated with a value"}`

#### 根因

Python 闭包变量重赋值陷阱：

```python
# ❌ 错误代码
async def event_generator():
    ...
    # 这行代码在 event_generator 内部重新赋值 chat_history
    # Python 认为它是新的局部变量，但右侧 chat_history 还未定义
    chat_history = list(chat_history)  # UnboundLocalError!
    chat_history.append({"role": "user", "content": user_content})
    ...
```

Python 的变量作用域规则：当函数内部有 `变量名 = ...` 赋值语句时，Python 会将该变量标记为**局部变量**。但赋值语句右侧引用同名变量时，该局部变量尚未被赋值，导致 `UnboundLocalError`。

#### 解决方案

使用不同的变量名，在函数开始就创建副本：

```python
# ✅ 正确代码
async def event_generator():
    # 在函数开始就创建副本，避免闭包变量重赋值问题
    local_history = list(chat_history)
    ...
    local_history.append({"role": "user", "content": user_content})
    local_history.append({"role": "assistant", "content": full_reply})
    await _save_chat_history(db, project_id, stage, local_history, full_reply)
    ...
```

#### 教训

1. **Python 闭包内禁止对同名变量重新赋值**，包括 `x = list(x)`、`x = dict(x)` 等防御性拷贝操作。
2. **异步 generator 函数尤其危险**，错误发生时 yield 已开始，难以捕获。
3. **SSE 流的异常处理要完善**，错误应通过 `event: error` 返回给前端，而非静默失败。
4. **防御性拷贝应使用不同变量名**，如 `local_x = list(x)`，而非 `x = list(x)`。

---

## 13. 未来规划 (Roadmap)

### Phase 4: 云端部署自动化
- 对接 Vercel / EdgeOne API，实现一键绑定仓库与自动部署。
- 支持自定义域名与 SSL 证书配置。
- 部署状态实时追踪与回滚能力。

### Phase 5: 模板与生态
- 建立模板市场，用户可保存/分享/复用生成的项目模板。
- 支持插件化扩展：自定义组件库、第三方 API 集成。

---

> **文档维护**: 本文档随项目开发持续更新。最后由 Hermes Agent 于 2026-04-23 生成。
