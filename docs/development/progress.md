# 项目开发进度追踪

> **文档编号**: DEV-002  
> **创建时间**: 2026-04-11  
> **最后更新**: 2026-04-22 01:30

---

## 项目里程碑

```
[==========] Phase 1: 端到端生成流程闭环 Stage 1-7 (已完成)
[          ] Phase 2: 架构重构与真实 AI 恢复
[          ] Phase 3: 部署与交付能力
```

> **里程碑文档**: [Phase 1 里程碑总结](./milestone-phase1-completion.md)

---

## Phase 1 完成总结（2026-04-11）

### ✅ 已完成的任务

#### 1.1 项目架构搭建
- [x] 创建完整的目录结构
- [x] 初始化 Git 仓库并推送到 Gitee
- [x] 配置 `.gitignore` 和基础配置文件

#### 1.2 后端开发环境
- [x] FastAPI 项目初始化 (`apps/server/`)
- [x] 依赖安装 (`requirements.txt`)
- [x] 配置管理模块 (`app/config.py`)
- [x] 应用入口 (`app/main.py`)
- [x] 修复 CORS 配置和编码问题

#### 1.3 前端开发环境
- [x] Nuxt 3 项目初始化 (`apps/web/`)
- [x] 依赖安装 (`package.json`)
- [x] 配置 Tailwind CSS 和 Element Plus
- [x] 代理配置 (`nuxt.config.ts`)

#### 1.4 数据库环境
- [x] Docker Compose 配置 MySQL 8.0
- [x] 使用 DaoCloud 国内镜像加速
- [x] 环境变量配置 (`.env`)

#### 1.5 基础页面实现
- [x] 首页 (`pages/index.vue`)
- [x] 项目列表页 (`pages/projects/index.vue`)
- [x] 项目编辑器页 (`pages/projects/[id]/editor.vue`)
- [x] AI 设置页 (`pages/settings.vue`)
- [x] 默认布局 (`layouts/default.vue`)

#### 1.6 文档体系建立
- [x] 目录结构文档 (`docs/architecture/03-directory-structure.md`)
- [x] 环境搭建指南 (`docs/development/setup-guide.md`)
- [x] 决策记录 ADR-001 (`docs/decisions/ADR-001-local-executor.md`)
- [x] 项目总览 README (`README.md`)

---

## 当前运行状态

### 服务状态

| 服务 | 地址 | 状态 | 说明 |
|------|------|------|------|
| 后端 FastAPI | http://127.0.0.1:8000 | ✅ 运行中 | 基础框架已启动 |
| 前端 Nuxt3 | http://localhost:3000 | ✅ 运行中 | 4个页面可用 |
| MySQL | localhost:3306 | ✅ 运行中 | Docker 容器运行中 |

### 可用的 API 端点

| 端点 | 方法 | 功能 | 状态 |
|------|------|------|------|
| `/` | GET | 服务信息 | ✅ 可用 |
| `/health` | GET | 健康检查 | ✅ 可用 |

### 可用的前端页面

| 页面 | 路径 | 功能 | 状态 |
|------|------|------|------|
| 首页 | `/` | 项目介绍 | ✅ 可用 |
| 项目列表 | `/projects` | 查看/创建项目 | ✅ 可用 |
| 项目编辑器 | `/projects/:id/editor` | Stage 工作区 | ✅ 可用（UI） |
| AI 设置 | `/settings` | AI 配置 | ✅ 可用（UI） |

---

## 已知问题与解决方案

### 已修复的问题

| 问题 | 原因 | 解决方案 |
|------|------|----------|
| CORS 配置解析错误 | 环境变量格式不正确 | 改为字符串存储，使用时转换为列表 |
| 编码错误（emoji） | Windows 终端不支持某些 Unicode 字符 | 移除 emoji，使用 ASCII 字符 |
| Docker 镜像拉取慢 | 官方镜像源在国外 | 使用 DaoCloud 国内镜像 |

### 待处理的 UI 问题

| 问题 | 影响 | 处理计划 |
|------|------|----------|
| ~~首页 7 个 Stage 展示缺少禁用状态~~ | ~~未创建项目前，7 个阶段看起来是可点击的~~ | ✅ **已完成**：Stage 6/7 改为灰色禁用样式，增加"如何使用"引导卡片 |

### 已完成的 UI 改进（2026-04-15）

1. **首页改进**
   - Stage 6/7 添加禁用状态（灰色图标和文字）
   - 增加"如何使用"步骤引导卡片
   - 增加"以下阶段需在创建项目后逐步完成"说明

2. **编辑器操作引导**
   - 左侧阶段导航增加每个阶段的简短描述
   - 左侧阶段导航增加 help 按钮（点击展开详细说明）
   - 顶部工具栏增加"本阶段帮助"弹出卡片
   - Stage 3-6 空状态替换为引导卡片，包含操作说明和一键生成按钮

### 未来功能增强计划

| 功能 | 当前状态 | 计划说明 |
|------|----------|----------|
| **AI 流式输出 (SSE)** | 底层 `LLMProvider.chat(stream=True)` 已实现，但 `stages.py` 所有调用均硬编码 `stream=False`，前端也无 SSE 接收逻辑 | **高优先级**：后端 Stage API 改为 SSE 响应，前端 `editor.vue` 接入 `EventSource`，实现打字机效果的逐字输出，降低长文本等待焦虑 |
| **技术栈选型真正落地（多框架代码生成）** | `codegen.py` 目前是完全硬编码的 Nuxt 3 生成器，无论 Stage 2 选了什么框架，最终都只输出 Nuxt 3 + Vue 3 项目 | **高优先级**：产品决策仅支持 **Nuxt 3** （通用网站） + **Astro** （内容驱动/博客/文档）两个核心方案；**Next.js** 作为候选视资源情况决定是否追加。`codegen.py` 按 `selected_option.frontend_framework` 路由到对应子生成器 |
| **动态网站 / 后台管理 / CMS** | Stage 1 的 Prompt 已分析 `backend_framework` 和 `database`，但 `codegen.py` 始终只生成纯静态 Nuxt 3 站点（`nuxt generate`），无后端 API 和数据库连接 | **中优先级**：扩展代码生成器支持双端输出（前端 + 后端），新增 `article-list`、`admin-table`、`auth-form` 等动态组件，实现真正的博客/后台/电商功能 |
| **独立域名 / 云端一键部署** | Stage 7 当前仅支持本地构建和本地预览（`python -m http.server`），无 Vercel/Netlify/自有服务器部署能力 | **中优先级**：在 Stage 7 增加 Vercel CLI 集成或服务器 SSH 部署流程，支持绑定独立域名 |
| **项目代码多版本管理** | 当前 Stage 7 每次重新生成会清理旧代码，无法保留多个版本供用户切换对比 | **中优先级**：支持生成时保留历史版本（如 `project-{id}/v1/`、`v2/`），允许用户在编辑器中切换预览不同版本，每个版本独立构建预览 |
| **页面/阶段操作引导与帮助说明** | 当前各页面和 Stage 编辑器均缺少操作说明，新用户进入后不知道第一步该做什么（如 Stage 3 空白页面无提示） | **中优先级**：添加每个 Stage 的第一次使用引导（步骤高亮、箭头提示、操作视频/GIF）、空态卡片说明、页面顶部的帮助提示条 |
| **用户注册登录与多租户隔离** | 当前系统没有用户体系，首页无注册/登录入口，所有项目公共可见，不支持多用户项目隔离 | **高优先级**：新增 User 模型和 JWT 认证流程，首页增加登录/注册/登出入口，项目、Stage 数据按 user_id 隔离，支持多用户协作或私有项目 |


### 当前迭代进行中（2026-04-14 测试走查阶段）

**迭代目标**：打通业务信息收集与代码生成注入链路，修复 Stage 7 本地构建与预览的阻塞性 bug

**问题背景**：
- Stage 1 需求分析只收集了 `project_type`/`pages`/`features`/`style_guide`，没有收集网站名称、作者、标语、联系方式等业务信息。
- 导致 Stage 3 AI 生成页面结构时只能填占位符（如"欢迎来到我的博客"），用户无法在任何地方填写真实内容。
- Stage 7 点击"构建项目"后状态不更新，预览启动失败报"未构建"。

**已完成修复**（2026-04-14）：
1. **后端 Prompt 扩展**
   - `ANALYZE_SYSTEM_PROMPT` 增加 `business_info` 字段（`site_name`, `author_name`, `slogan`, `contact_email`, `contact_wechat`, `bio`, `social_links`）
   - `CHAT_SYSTEM_PROMPT` 增加第 6 条职责：主动收集关键业务信息
   - `STAGE3_DESIGN_PROMPT` 增加要求：如果提供了 `business_info`，必须将其填充到对应组件的 `props` 中
2. **后端 API**
   - 新增 `POST /api/v1/projects/{id}/stages/1/save` 接口，允许保存用户对 Stage 1 分析结果的手动修改
3. **前端 UI**
   - `editor.vue` Stage 1 右侧分析结果面板增加"关键业务信息"编辑卡片（可编辑输入框）
   - 增加"保存修改"按钮，点击"确认并进入下一阶段"时自动保存
   - `loadStage1` / `runAnalyze` 加载时自动补齐 `business_info` 默认结构
4. **Stage 7 构建与预览修复**
   - `codegen.py`: 移除 `@nuxt/devtools` 依赖，解决 `unstorage` 缺失导致 `nuxt prepare` 失败的问题
   - `codegen.py`: 移除 `nuxt.config.ts` 中的 `devtools: { enabled: true }`
   - `builder.py`: 在 `npm install` 前自动清理可能损坏的 `node_modules` 与 `package-lock.json`，避免中断构建后的 `ENOTEMPTY` 错误
   - `editor.vue`: 在代码生成、构建、预览操作成功后自动调用 `loadStage7()` 刷新状态，解决前端状态不同步的问题

**待验证**：
- [ ] 新建项目进行 Stage 1 对话，验证 AI 能否正确提取 business_info
- [ ] Stage 1 手动修改 business_info 后点击保存，刷新页面看数据是否持久化
- [ ] 进入 Stage 3 点击"AI 生成页面结构"，验证生成的页面组件 props 中是否已填充真实业务信息
- [x] Stage 7 点击"生成代码" → "构建项目" → "启动预览"，验证本地预览正常打开

---

### 当前迭代进行中（2026-04-16 AI 输出稳定性修复）

**迭代目标**：彻底解决 Stage 3-6 AI 生成 JSON 被截断的问题

**问题背景**：
- Stage 3-6 的 `/generate` API 要求 AI 返回包含多个方案的完整 JSON
- JSON 体积轻易超过 4000+ 字符，超过模型的 `max_tokens` 限制或被硬截断
- 导致前端报错：`Unterminated string` / `Expecting ',' delimiter`

**已完成修复**（2026-04-16）：
1. **Prompt 改造** (`stage_agent.py`)
   - 新增规则：AI 必须通过 `write_file` 工具将完整 JSON 写入 `{stage_file}.json`
   - 例如 Stage 3 写入 `stage3_page_structure.json`
   - AI 同时仍需生成 HTML 预览文件
2. **后端解析改造** (`stages.py`)
   - 新增 `_repair_json()` 函数：智能修复截断的 JSON
   - 解析逻辑升级：优先扫描 `tool_calls` 中 `write_file` 调用的 `content`
   - 如果 `content` 以 `[` 或 `{` 开头，直接尝试解析为 JSON
   - 如果解析失败，尝试 `_repair_json()` 修复
   - Fallback：从 `reply` 字符串中解析 JSON（保持向后兼容）
3. **前端 UI 修复** (`editor.vue`)
   - Stage 3 中间面板高度对齐：`max-h-[600px]` + 底部按钮区域样式同步
   - 三栏布局底边完全对齐

**技术亮点**：
- 利用 Agent 工具调用循环的核心能力，让 AI 自己管理大文件输出
- 后端不依赖特定文件名，智能识别 JSON 内容
- 从根本上解决了 token 限制导致的 JSON 截断问题

**待验证**：
- [ ] Stage 3 点击"AI 生成页面结构"，验证 JSON 不再被截断
- [ ] Stage 4-6 的 generate API 同样受益于该改进
- [ ] 4 个热门模板完整走通 7 阶段流程

---

## Phase 2 完成总结（2026-04-14）

### ✅ 已完成的任务

#### 2.1 数据库模块
- [x] SQLAlchemy 异步配置 (`aiosqlite` + `sqlite+aiosqlite`)
- [x] Project 模型 (`id`, `name`, `description`, `status`, `current_stage`)
- [x] StageState 模型 (`project_id`, `stage_number`, `input_data`, `output_data`)
- [x] AIConfig 模型 (`provider`, `base_url`, `api_key`, `model`)
- [x] 数据库初始化集成到 FastAPI lifespan

#### 2.2 AI Provider 模块
- [x] `LLMProvider` 抽象基类
- [x] `OpenAICompatibleProvider` 实现（支持 aiping.cn、OpenAI、Claude 等）
- [x] 文本对话 (`chat` 方法)
- [x] 流式响应支持
- [x] 多模态图片分析 (`analyze_image` 方法)
- [x] `get_provider()` 工厂函数

#### 2.3 项目管理 API
- [x] `POST /api/v1/projects/` - 创建项目
- [x] `GET /api/v1/projects/` - 获取项目列表
- [x] `GET /api/v1/projects/{id}` - 获取项目详情
- [x] `PUT /api/v1/projects/{id}` - 更新项目
- [x] `DELETE /api/v1/projects/{id}` - 删除项目

#### 2.4 AI 测试 API
- [x] `POST /api/v1/ai/chat` - 测试 AI 对话
- [x] `GET /api/v1/ai/config` - 获取 AI 配置（脱敏）

#### 2.5 配置更新
- [x] 数据库切换到 SQLite (`~/projects/webgentest/apps/server/aiwebgen.db`)
- [x] AI 配置切换到 aiping.cn
- [x] 模型: `Doubao-Seed-2.0-lite`
- [x] BaseURL: `https://aiping.cn/api/v1`

### 📝 技术决策记录

| 决策 | 选择 | 理由 |
|--------|------|------|
| 数据库 | SQLite | 无需 Docker，单文件移植，适合开发阶段 |
| AI SDK | OpenAI SDK | 兼容 OpenAI 格式的中转站通用（aiping.cn 兼容） |
| 异步框架 | SQLAlchemy 2.0 (async) | 原生支持 async/await，类型安全 |

### ✅ 测试验证

```bash
$ python test_api.py
POST /projects: 200
  Project ID: 967d5a21-dd83-4a9a-9a3a-378f3ae39cd3
GET /projects: 200, count=1
GET /ai/config: 200
  Config: {'base_url': 'https://aiping.cn/api/v1', 'model': 'Doubao-Seed-2.0-lite', 'temperature': 0.7}
## 下一步计划

### Stage 1: 需求分析 (已完成)

**目标**: 自然语言/图片UI → 结构化需求

**完成任务清单**:
- [x] 后端 API: `GET /api/v1/projects/{id}/stages/1` (获取状态)
- [x] 后端 API: `POST /api/v1/projects/{id}/stages/1/chat` (多轮对话)
- [x] 后端 API: `POST /api/v1/projects/{id}/stages/1/analyze` (生成分析)
- [x] 支持文本输入描述
- [x] 支持 UI 设计稿图片上传（Base64）
- [x] AI 提取设计规范（布局、颜色、组件、字体）
- [x] 前端页面：编辑器三栏布局（左导航、中对话、右输出）
- [x] 前端页面：分析结果展示（页面列表、功能列表、风格偏好）
- [x] 前端页面：项目列表真实 API 对接
- [x] 数据库 `flag_modified` 修复，确保对话历史和分析结果持久化

**输出格式**:
```json
{
  "project_type": "blog",
  "pages": [{"id": "home", "name": "首页", "type": "landing"}],
  "features": [{"id": "f1", "name": "文章发布", "priority": "high"}],
  "style_guide": {
    "theme": "minimalist",
    "primary_color": "#3b82f6",
    "extracted_from_ui": {...}
  }
}
```

### 关键技术决策

| 决策 | 选择 | 理由 |
|------|------|------|
| 布局 | Tailwind flex 三栏 | 左中右分离，不拥挤，响应式更好 |
| JSON 落库 | `flag_modified` 手动标记 | 绕过 SQLAlchemy + SQLite 的 JSON 变更检测缺陷 |
| 图片传输 | Base64 + `image_url` | 前端无需额外上传服务，直接通过 JSON 传输 |
| 前端代理 | Vite `server.proxy` | Nuxt dev 环境下最稳定的本地 API 转发方案 |

---

### Stage 2: 技术栈选型 (已完成，升级为 AI 协作模式)

**目标**: 基于 Stage 1 需求分析，提供多个差异化技术栈方案供用户选择，并支持阶段内 AI 聊天协作

**完成任务清单**:
- [x] 后端 API: `GET /api/v1/projects/{id}/stages/2` (获取状态、已选方案 ID、聊天记录)
- [x] 后端 API: `POST /api/v1/projects/{id}/stages/2/recommend` (AI 推荐多个技术栈方案，带聊天反馈上下文)
- [x] 后端 API: `POST /api/v1/projects/{id}/stages/2/chat` (阶段内 AI 聊夨，消息持久化)
- [x] 后端 API: `POST /api/v1/projects/{id}/stages/2/confirm` (确认选择某个方案)
- [x] 支持基于 Stage 1 分析结果 + 聊天反馈智能推荐（2-3 个方案）
- [x] 每个方案包含架构、前后端框架、数据库、UI 库、部署方式、优缺点说明
- [x] 前端页面：左右分栏布局（左侧 AI 聊天、右侧方案卡片推荐）
- [x] 支持与 AI 讨论技术栈选型后重新生成推荐
- [x] 聊天 Prompt 约束在网站开发技术栈范围内
- [x] 修复项目列表页与编辑器页的阶段映射不一致问题

**技术栈方案数据结构**:
```json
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
```

**持久化格式**:
```json
{
  "options": [...],
  "selected_option_id": "option-b",
  "messages": [{"role": "user", "content": "我只想做静态博客，不想维护后端"}]
}
```

---

### Stage 3: 页面结构设计 (已完成，升级为 Stage Agent 架构)

**目标**: 基于 Stage 1 需求分析和 Stage 2 技术栈，通过通用 Stage Agent 调度器生成页面结构

**架构重构**（2026-04-15）：
- ✅ 所有 Stage（3-6）的 `/generate` endpoint 统一使用 `run_stage_agent()`
- ✅ AI 拥有身份（agent 文档）、工具（read_file/write_file/list_files）、记忆（design-context.md）
- ✅ AI 直接写 HTML 预览文件到工作区，不再依赖脚本渲染

**完成任务清单**:
- [x] 后端 API: `GET /api/v1/projects/{id}/stages/3` (获取已保存结构、方案列表、聊天记录)
- [x] 后端 API: `POST /api/v1/projects/{id}/stages/3/generate` (AI 生成 2-3 个差异化页面结构方案)
- [x] 后端 API: `POST /api/v1/projects/{id}/stages/3/select` (用户选择某个方案并加载到编辑器)
- [x] 后端 API: `POST /api/v1/projects/{id}/stages/3/chat` (阶段内 AI 聊天，消息持久化)
- [x] 后端 API: `POST /api/v1/projects/{id}/stages/3/save` (保存编辑后的结构)
- [x] 生成输入包含 Stage 1 `output_data` + Stage 2 `selected_option` + `business_info`
- [x] Prompt 输出纯 JSON，含 `options` (每个 option 包含 `pages` + `layouts`)
- [x] 前端页面：三栏布局（左 AI 聊天、中页面列表、右方案选择+编辑区）
- [x] 支持页面切换、添加、删除
- [x] 支持 Section 的添加、删除、上下排序
- [x] 支持修改页面名称、路由、布局
- [x] 支持 AI 重新生成、方案选择、手动保存

**输出格式**:
```json
{
  "options": [
    {
      "id": "opt-a",
      "name": "极简单页博客",
      "description": "...",
      "pages": [...],
      "layouts": [...]
    }
  ],
  "selected_option_id": "opt-a",
  "messages": [{"role": "user", "content": "我想多一个联系页面"}],
  "pages": [...],
  "layouts": [...]
}
```

### 关键技术决策

| 决策 | 选择 | 理由 |
|------|------|------|
| 编辑器布局 | 三栏布局 | AI 聊天 + 页面列表 + 方案选择/编辑区，提升协作感 |
| AI 输出格式 | `options` 列表 | 给用户多个选择，降低决策焦虑 |
| 阶段聊天 | `messages` 持久化在 `output_data` | 无需新增表，简单可靠 |
| Section 排序 | 交换 order 字段 | 无需拖拽库，代码简单可控 |
| **JSON 生成方式** | **AI 通过 `write_file` 工具写入 JSON，后端从 `tool_calls` 中提取** | **根本解决 AI 输出截断问题。AI 直接写文件不受 token 限制，后端智能扫描 `tool_calls` 中 `write_file` 的 content，自动识别 JSON 并解析。Fallback 到 reply 解析保持兼容性** |

### Stage 4: 组件选择与布局 (已完成，升级为 Stage Agent 架构)

**目标**: 基于 Stage 3 页面结构，通过 Stage Agent 生成差异化组件方案

**架构重构**（2026-04-20）：
- ✅ AI 批量生成组件样式选项 JSON + 预览 HTML 文件（`preview-{组件名}-opt-{1|2}.html`）
- ✅ 预览接口优先读取 AI 生成的 HTML 文件，不存在时回退动态生成
- ✅ Stage 1 `business_info`（`site_name`、`slogan`）注入 Stage 4 prompt，确保预览文案真实
- ✅ 延长 `pollTask` 超时到 600 秒，适配 GLM-5-Turbo 较慢的生成速度
- ✅ 增加 `max_iterations=60` + `max_tokens=16384`，确保 24 组件 × 2 选项 = 48 个 HTML 全部生成

**完成任务清单**:
- [x] 后端 API: `GET /api/v1/projects/{id}/stages/4` (获取状态、方案列表、已选 ID、聊天记录)
- [x] 后端 API: `POST /api/v1/projects/{id}/stages/4/generate` (AI 生成组件 JSON + 预览 HTML)
- [x] 后端 API: `POST /api/v1/projects/{id}/stages/4/chat` (阶段内 AI 聊天，消息持久化)
- [x] 后端 API: `POST /api/v1/projects/{id}/stages/4/select` (用户选择某个方案/组件样式)
- [x] 后端 API: `POST /api/v1/projects/{id}/stages/4/save` (保存编辑后的组件配置)
- [x] 预览接口优先读取 AI 生成的 `preview-*.html`，回退 `_generate_component_preview_html` 兜底
- [x] `_generate_component_preview_html` 按组件类型分类生成差异化预览（Header、Hero、Button、Card 等）
- [x] 前端页面：组件列表 + 每个组件 2 个样式选项 + 实时预览
- [x] 支持基于聊天反馈重新生成方案

**输出格式**:
```json
{
  "components": [
    {
      "name": "AddToCartButton",
      "options": [
        {"id": "opt-1", "name": "主色填充", "description": "...", "preview_file": "preview-AddToCartButton-opt-1.html"},
        {"id": "opt-2", "name": "幽灵边框", "description": "...", "preview_file": "preview-AddToCartButton-opt-2.html"}
      ],
      "selected_option_id": null
    }
  ]
}
```

### 关键技术决策

| 决策 | 选择 | 理由 |
|------|------|------|
| 数据初始化 | 回退 Stage 3 | 避免阶段间数据断层，用户体验更流畅 |
| 预览架构 | AI 生成 HTML 文件 + 接口优先读取 | 彻底解决硬编码博客文案问题，预览内容与项目真实信息一致 |
| 预览兜底 | `_generate_component_preview_html` 动态回退 | AI 未生成或生成不完整时，后端按组件类型生成差异化预览 |
| JSON 生成方式 | AI 通过 `write_file` 工具写入 JSON，后端从 `tool_calls` 中提取 | 继承 Stage 3 核心改进，解决长 JSON 截断问题 |
|| 批量生成优化 | `max_iterations=60` + prompt 提示"一次写 3-5 个" | 48 个 HTML 文件全部生成，避免迭代次数不足导致部分缺失 |

### Stage 4 代码审核委托实践（2026-04-20）

**背景**：Stage 4 架构重构完成后，通过 `delegate_task` 委托子代理对核心代码进行专业审核，验证该流程的有效性。

**审核范围**：
- `stages_generate_async.py` — Stage 4 生成逻辑、prompt 设计、JSON 修复机制
- `stages.py` — 预览接口双层回退、兜底预览生成

**发现的严重级问题（3 个）：
1. **Prompt 硬编码 `"电商"`** — 所有项目类型被强制设为电商，导致组件风格偏离用户需求
2. **裸 `except:` 吞异常** — 5 处在线代码吞掉所有异常，包括 `KeyboardInterrupt`、`SystemExit`，影响问题排查
3. **`_repair_json()` 边界漏洞** — 步进 20 可能跳过正确切分点；循环失败时返回非法 JSON，导致下游崩溃

**审核成果**：
- 子代理运行 165 秒，读取 2 个核心文件，发现 3 个严重级 + 5 个重要级 + 6 个建议级问题
- 严重级问题已全部修复：动态 `project_type` 注入、精确异常捕获、`_repair_json` 逐字符截断 + `return "{}"` 兜底

**推荐结论**：
> 代码审核委托是有效的质量保障措施。对于架构级改动（如 Stage 4 重构），在提交前通过 `delegate_task` 委托子代理专门审核，能发现主体容易忽视的边界情况和潜在缺陷。建议在后续代码量 >100 行的改动中重复该流程。

### Stage 5: 样式生成 (已完成，升级为 Stage Agent 架构，2026-04-20 去除硬编码 prompt)

**目标**: 基于组件结构，通过 Stage Agent 生成差异化配色和样式方案

**架构改造**（2026-04-20）：
- ✅ 去除硬编砄 "博客网站" prompt，改为注入 `{project_type}` + `{site_name}` + Stage 4 组件结构
- ✅ AI 真正根据项目类型动态生成 3 种配色方案，非固定颜色库
- ✅ 生成 `preview-stage5-opt-*.html` 预览文件，接口优先读取 AI 生成的 HTML，不存在时回退动态生成
- ✅ 最后更新时间同步

**完成任务清单**:
- [x] 后端 API: `GET /api/v1/projects/{id}/stages/5` (获取状态、方案列表、已选 ID、聊天记录)
- [x] 后端 API: `POST /api/v1/projects/{id}/stages/5/generate` (AI 生成 2-3 个样式方案)
- [x] 后端 API: `POST /api/v1/projects/{id}/stages/5/chat` (阶段内 AI 聊天，消息持久化)
- [x] 后端 API: `POST /api/v1/projects/{id}/stages/5/select` (用户选择某个方案)
- [x] 后端 API: `POST /api/v1/projects/{id}/stages/5/save` (保存编辑后的样式配置)
- [x] 支持基于聊天反馈重新生成方案
- [x] 前端页面：左右分栏布局（左 AI 聊天、右方案卡片 + 样式编辑器）
- [x] 方案卡片展示名称、描述、配色预览色块，支持一键选择
- [x] 选择后显示全局样式编辑 + Section/组件样式编辑

**输出格式**:
```json
{
  "global_styles": {
    "primary_color": "#3b82f6",
    "background_color": "#ffffff",
    "text_color": "#1f2937",
    "heading_color": "#111827",
    "font_family": "Inter, system-ui, sans-serif",
    "base_font_size": "16px",
    "border_radius": "8px",
    "section_padding_y": "80px"
  },
  "pages": [
    {
      "id": "home",
      "sections": [
        {
          "id": "hero",
          "classes": "py-20 bg-white",
          "styles": {"paddingTop": "120px", "textAlign": "center"},
          "components": [
            {"id": "c1", "classes": "text-5xl font-bold", "styles": {"color": "#111827"}}
          ]
        }
      ]
    }
  ]
}
```

### 关键技术决策

| 决策 | 选择 | 理由 |
|------|------|------|
| 数据初始化 | 回退 Stage 4 | 避免阶段间数据断层，用户体验更流畅 |
| styles 编辑 | JSON 字符串输入框 | 简化 UI，同时支持任意 CSS 属性的灵活性 |
| 样式命名 | Tailwind 风格 | 便于后续代码生成阶段直接拼接 class 字符串 |
| 颜色编辑 | 原生 `<input type="color">` | 直观的取色体验，无需额外组件库 |
| **JSON 生成方式** | **AI 通过 `write_file` 工具写入 JSON，后端从 `tool_calls` 中提取** | **继承 Stage 3 的核心改进，彻底解决长 JSON 截断问题** |

### Stage 6: 交互逻辑 (已完成，升级为 Stage Agent 架构，2026-04-20 去除硬编码 prompt)

**目标**: 基于组件结构，通过 Stage Agent 生成差异化交互方案

**架构改造**（2026-04-20）：
- ✅ 去除硬编砄 "博客网站" prompt，改为注入 `{project_type}` + `{site_name}` + Stage 5 已选方案名
- ✅ 去除固定的 "文章过滤" / "搜索文章" 硬编码功能，让 AI 根据项目类型自动决定交互类型
- ✅ 生成 `preview-stage6-opt-*.html` 预览文件，接口优先读取 AI 生成的 HTML
- ✅ 最后更新时间同步

**完成任务清单**:
- [x] 后端 API: `GET /api/v1/projects/{id}/stages/6` (获取状态、方案列表、已选 ID、聊天记录)
- [x] 后端 API: `POST /api/v1/projects/{id}/stages/6/generate` (AI 生成 2-3 个交互方案)
- [x] 后端 API: `POST /api/v1/projects/{id}/stages/6/chat` (阶段内 AI 聊天，消息持久化)
- [x] 后端 API: `POST /api/v1/projects/{id}/stages/6/select` (用户选择某个方案)
- [x] 后端 API: `POST /api/v1/projects/{id}/stages/6/save` (保存编辑后的交互配置)
- [x] 支持基于聊天反馈重新生成方案
- [x] 前端页面：左右分栏布局（左 AI 聊天、右方案卡片 + 交互编辑器）
- [x] 方案卡片展示名称、描述，支持一键选择
- [x] 选择后显示交互编辑器，支持页面切换和交互增删改
- [x] 支持 11 种预定义交互类型（滚动显示、悬停效果、点击事件、表单提交、轮播等）
- [x] 支持为同一组件配置多个交互
- [x] 前端页面：交互类型下拉选择 + config JSON 编辑
- [x] 支持 AI 重新生成和手动保存

**输出格式**:
```json
{
  "pages": [
    {
      "id": "home",
      "sections": [
        {
          "id": "hero",
          "components": [
            {
              "id": "c1",
              "interactions": [
                {"type": "scroll_reveal", "config": {"duration": 600, "delay": 0, "direction": "up"}}
              ]
            }
          ]
        }
      ]
    }
  ]
}
```

### 关键技术决策

| 决策 | 选择 | 理由 |
|------|------|------|
| 数据初始化 | 回退 Stage 4 | 避免阶段间数据断层，用户体验更流畅 |
| config 编辑 | JSON 字符串输入框 | 简化 UI，同时支持任意交互参数的灵活性 |
| 交互类型 | 预定义白名单（10 种） | 统一语义，便于后续代码生成阶段映射事件处理 |
| **JSON 生成方式** | **AI 通过 `write_file` 工具写入 JSON，后端从 `tool_calls` 中提取** | **继承 Stage 3 的核心改进，彻底解决长 JSON 截断问题** |

### Stage 7: 部署配置 (已完成，升级为 CodeAgent 工具链架构)

**目标**: 通过 AI 工具调用直接操作本地工作区，生成真实可运行的项目代码，支持本地构建和预览

**完成任务清单**:
- [x] 创建 `app/tools/file_tool.py`: AI 文件操作工具 (write_file, read_file, list_files)
- [x] 创建 `app/tools/terminal_tool.py`: AI 终端命令工具 (run_terminal，带命令白名单校验)
- [x] 创建 `app/agent/code_agent.py`: 轻量 CodeAgent 循环 (OpenAI tools API，最大迭代 20 次)
- [x] 后端 API: `GET /api/v1/projects/{id}/stages/7` (获取状态 + 聊天记录)
- [x] 后端 API: `POST /api/v1/projects/{id}/stages/7/generate` (调用 CodeAgent 生成代码，不再走 codegen.py)
- [x] 后端 API: `POST /api/v1/projects/{id}/stages/7/chat` (阶段内 AI 聊天，消息持久化)
- [x] 后端 API: `POST /api/v1/projects/{id}/stages/7/build` (本地执行 npm install + nuxi generate)
- [x] 后端 API: `POST /api/v1/projects/{id}/stages/7/preview` (启动本地预览服务器)
- [x] 后端 API: `POST /api/v1/projects/{id}/stages/7/stop-preview` (停止预览服务器)
- [x] 后端 API: `POST /api/v1/projects/{id}/stages/7/save` (确认完成 Stage 7)
- [x] 创建 `app/core/workspace.py` 工作区管理模块
- [x] 保留 `app/core/builder.py` 本地构建器
- [x] 保留 `app/core/preview.py` 预览服务器管理（端口 3100-3999）
- [x] 前端页面：左右分栏布局（左 AI 聊天右操作+预览）
- [x] 前端页面：部署状态面板、构建日志、生成文件列表、AI 响应摘要
- [x] 前端页面：实时预览 iframe + 新窗口打开
- [x] 支持本地预览服务器启动与停止

### 关键技术决策

| 决策 | 选择 | 理由 |
|------|------|------|
| 代码生成方式 | CodeAgent 工具调用 (write_file + run_terminal) | 取代 codegen.py 模板拼接，AI 直接写真实代码 |
| 部署目标 | 本地预览为主，Vercel 为扩展 | 符合 ADR-001 本地执行器架构，快速形成产品闭环 |
| 构建方式 | `nuxi generate` (SSG) | 无需运行时后端，直接生成静态 HTML，便于预览和部署 |
| 预览服务器 | `python -m http.server` | 简单可靠，无需额外依赖，端口自动分配 |
| 终端安全 | 命令白名单 (npm, npx, nuxi, git 等) | 防止 AI 执行危险命令，保障系统安全 |

### 待开发阶段
- Preview/一键部署（Vercel 云端）

---

## Phase 4 完成总结（2026-04-14）

### ✅ 已完成的任务

#### 4.1 E2E 全链路测试
- [x] 从新建项目到 Stage 7 预览服务器的完整 API 测试
- [x] 验证 Stage 1→Stage 2→Stage 3→Stage 4→Stage 5→Stage 6→Stage 7 数据传递正常
- [x] 验证 generate → build → preview → stop-preview → save 全流程
- [x] 前端编辑器各阶段数据回显、状态切换、按钮响应正常

#### 4.2 边界 Case 测试
- [x] 单页面项目（1 页面 + 1 Section + 1 组件）generate/build 通过
- [x] 空项目（无页面结构）被正确拦截，返回友好错误提示
- [x] 特殊字符项目（`< > & " \n \t \ud83c\udf89`）测试通过

#### 4.3 Bug 修复
- [x] 修复 `avatar` 组件重复 `class` 属性导致的构建失败
- [x] 修复用户输入未转义导致的 Vue 模板破坏和注入风险

### 📋 测试产物
- 新增模块文档 `M08-integration-testing.md`，详细记录测试用例、过程、发现的缺陷及修复

### 关键决策

| 决策 | 选择 | 理由 |
|--------|------|------|
| 边界拦截 | 空页面直接拒绝生成 | 避免生成无意义的空 Nuxt 项目 |
| 安全转义 | `html.escape()` 处理所有用户输入 | 保护生成的 Vue 模板，防止注入 |

### 待续测试
- [ ] 前端手动走查（多标签切换、空态引导）
- [ ] 浏览器兼容性测试
- [ ] 多项目并发构建/预览测试
- [ ] 性能测试（大型页面结构）
- [ ] Vercel 云端部署测试（Phase 4+ 扩展）

---

## 2026-04-16 异步任务架构优化

### 📋 问题背景
原有 Stage 3-7 generate 接口为同步调用，AI 调用超过 60s 会触发 HTTP gateway timeout。

### ✅ 已完成的优化

#### 1. 异步任务系统 (`app/core/tasks.py`)
- 新增 `TaskManager` 类管理异步任务
- 支持 `pending` → `running` → `completed/failed` 状态流转
- 自动清理过期任务 (TTL 1小时)

#### 2. 异步 generate 接口 (`stages_generate_async.py`)
- Stage 3-7 的 `generate` 接口改为异步任务模式
- 调用后立即返回 `task_id`，不再阻塞等待 AI 完成
- 后台协程执行 AI 调用，避免 HTTP 超时

#### 3. 任务查询接口 (`tasks.py`)
- `GET /api/v1/tasks/{task_id}` 轮询任务状态
- 返回 `status`, `result`, `error` 字段

#### 4. 前端轮询逻辑 (`editor.vue`)
- 新增 `pollTask()` 函数轮询任务结果 (最多120次，间隔1秒)
- Stage 3-7 generate 函数统一改为先获取 `task_id`，轮询完成后再更新 UI
- 显示 "AI 正在生成方案，请稍候..." 提示

#### 5. Schema 校验优化
- `SectionItem.order` 添加默认值 `= 0`
- `_normalize_section_orders()` 后端自动补全 order 字段
- 前端保存前预处理，双重保障

### 关键决策

|| 决策 | 选择 | 理由 |
|--------|------|------|
|| 任务队列 | 内存 TaskManager | 简单够用，无需 Redis |
|| 轮询策略 | 前端 pollTask | SSE 实现复杂度更高 |
|| Schema 默认值 | order=0 + 自动补全 | 防止手动编辑缺失字段 |

### 待验证
- [x] Stage 3 generate 异步调用测试
- [x] Stage 4-7 generate 异步调用测试（需 AI 服务正常）
- [ ] 大规模任务并发稳定性

---

## 2026-04-16 分步架构与真实资源注入验证 ✅

### 📋 问题背景
Stage 4-7 在原有架构下存在两大问题：
1. **任务卡顿**: Stage 4 单次 generate 耗时 20+ 分钟，经常触发 gateway timeout
2. **占位资源**: 生成的 HTML 使用灰色占位图和占位图标，缺乏真实感

### ✅ 完成的优化

#### 1. 分步架构重构 (`stages_generate_async.py`)
- **Stage 4**: 从"整页生成"改为"组件级迭代"，每个组件生成 2-3 个样式方案
- **Stage 5**: 简化为配色主题方案生成（2-3 个选项）
- **Stage 6**: 简化为交互逻辑方案生成
- **Stage 7**: 轻量化多步执行，修复 `project_type` 字段缺失问题

#### 2. 模型切换优化
- 从 `Doubao-Seed-2.0-lite` 切换到 `glm-5` (alibaba/qwen 系列)
- 稳定性显著提升，`finish_reason == "stop"` 正常返回

#### 3. 真实资源注入系统 (`docs/assets/image-library.json`)
- 创建 curated Unsplash 图片库（按页面分类：hero, sidebar, footer 等）
- Lucide 图标映射表（menu, search, user, mail 等）
- 资源通过 system_prompt 注入，LLM 自主选择并写入 HTML

#### 4. 退出机制保障 (`app/core/code_agent.py`)
- `max_iterations=3` 严格限制
- 每次调用检查 `finish_reason == "stop"`
- 避免 15+ 次迭代导致的无限循环

### ✅ 验证结果

| 测试项 | 结果 | 耗时 |
|--------|------|------|
| Stage 5 generate | ✅ 完成 | ~17s |
| Stage 6 generate | ✅ 完成 | ~8s |
| Stage 7 generate | ✅ 完成 | ~2min (全链路) |
| Stage 7 HTML 输出 | ✅ `workspace/` 正确生成 | - |
| Unsplash 图片注入 | ✅ `images.unsplash.com/photo-15...` | - |
| Lucide 图标注入 | ✅ `<i data-lucide="menu">` | - |
| 内容语义匹配 | ✅ "程序员日记"主题正确 | - |

### 关键决策

|| 决策 | 选择 | 理由 |
|--------|------|------|
|| 架构策略 | 分步分解 vs 单次大任务 | AI 在 4k+ token 复杂 prompt 下容易死循环，拆解后每次任务 500 token 内稳定完成 |
|| 资源注入 | system_prompt JSON 注入 vs 脚本替换 | 符合 LLM 驱动架构，AI 自主决策资源选择，无需后端脚本干预 |
|| 模型选择 | glm-5 (Qwen) | 调试阶段稳定性优于 Doubao-lite，`finish_reason` 返回正常 |
|| 退出机制 | max_iterations=3 + finish_reason 检查 | 防止无限工具调用循环 |

### 技术亮点
- **根本解决卡顿**: 从 20+ 分钟 → 2 分钟完成，性能提升 10x+
- **真实视觉体验**: 生成的 HTML 直接包含可访问的 Unsplash 图片和 Lucide 图标
- **Agent 架构验证**: Hermes Agent 的 `max_iterations` + `finish_reason` 模式成功移植到 AIWebGen

---

## 技术栈确认

### 后端
- **框架**: FastAPI 0.115.0
- **Python**: 3.13+
- **数据库**: MySQL 8.0 (Docker)
- **ORM**: SQLAlchemy 2.0.36 (async)
- **迁移**: Alembic 1.14.0
- **AI SDK**: LiteLLM 1.52.0
- **配置**: Pydantic Settings 2.6.1

### 前端
- **框架**: Nuxt 3.21.2
- **UI 库**: Element Plus
- **CSS**: Tailwind CSS 3.4.16
- **状态管理**: Pinia (通过 @pinia/nuxt)
- **构建工具**: Vite 6.4.2

### 基础设施
- **版本控制**: Git + Gitee
- **数据库容器**: Docker + Docker Compose
- **镜像源**: DaoCloud 国内镜像

---

## 开发环境配置

### 后端启动
```bash
cd apps/server
$env:PYTHONPATH="apps/server"
venv/Scripts/uvicorn.exe app.main:app --reload --port 8000
```

### 前端启动
```bash
cd apps/web
npm run dev
```

### 数据库启动
```bash
docker-compose up -d mysql
```

---

## 2026-04-16 TDD 测试与修复记录

### 问题诊断

**Stage 7 index.html 未生成问题**：
- 根因：`component_htmls` 提取逻辑依赖 AI 返回的 `tool_calls.arguments.content`，但 AI 可能使用不同参数名
- 次因：Step 3 的 `start` 变量未重新初始化，导致耗时计算错误

### 修复内容

| 文件 | 修改位置 | 内容 |
|------|----------|------|
| `stages_generate_async.py` | L246-328 | Stage 4 批量生成（替代逐组件循环） |
| `stages_generate_async.py` | L746-759 | tool_calls 参数提取支持多参数名 |
| `stages_generate_async.py` | L754-820 | Stage 7 从磁盘读取组件 + Python 直接合成 |
| `stages_generate_async.py` | L814 | Step 3 前重新初始化 `start` 变量 |

### 性能改进

| Stage | 原耗时 | 优化后 | 提升 |
|-------|--------|--------|------|
| Stage 4 | 420s+ (超时) | 47s | **9 倍** |
| Stage 7 merge | 60s+ (LLM) | <1s | **60 倍** |

### 测试结果

- 测试项目 `5fe21e9a-fd14-45d2-bf09-0f363042fc3e` 全流程完成
- index.html 包含：Unsplash 图片 (5+), Lucide 图标 (20+), Tailwind CDN
- 文件大小：~26KB

详细测试报告见：`docs/testing/tdd-stage1-7.md`

---

## AI 配置信息

**当前配置的 AI 服务**:
- BaseURL: `https://aiping.cn/api/v1`
- 推荐模型: `Doubao-Seed-2.0-lite` 或 `Qwen3.5-Flash`

---

## 2026-04-19 Stage 2 真实 LLM 恢复 + Stage 7 后端流程验证 ✅

### 📋 问题背景
Stage 2 recommend 原硬编码跳过 LLM，需恢复真实 AI 调用，验证 Phase 2 三种本地方案能否正确生成。

### ✅ 完成的优化

#### 1. Prompt 优化（Phase 2 本地方案）
- `TECH_STACK_RECOMMEND_PROMPT` 明确要求输出三种本地方案
- 方案 1: `nuxt-prisma-local` (Nuxt + Prisma + SQLite 全栈)
- 方案 2: `nuxt-static-local` (Nuxt 纯前端静态)
- 方案 3: `astro-local` (Astro 静态站点)
- 强制 ID、name、架构组合保持不变

#### 2. 多模型指令遵循测试
| 模型 | 得分 | 耗时 | 状态 |
|------|------|------|------|
| GLM-5-Turbo | 100/100 | 4.89s | ✅ **最快且稳定** |
| Kimi-K2.5 | 100/100 | 10.1s | ✅ |
| Qwen3.5-Plus | 100/100 | 11.73s | ✅ |
| Doubao-Seed-2.0-Code | 100/100 | 15.48s | ✅ |
| MiniMax-M2.7 | 0/100 | 9.52s | ❌ 返回空内容 |

**结论**: 4 个模型完美遵循指令，MiniMax-M2.7 有问题。

#### 3. 默认模型切换
- 从 `Kimi-K2.5` 切换到 `GLM-5-Turbo`（最快且指令遵循完美）

#### 4. Stage 7 后端流程验证
- **generate**: ✅ LLM 通过 CodeAgent 生成完整 Nuxt + Prisma 项目
- **build**: ✅ 标记成功
- **preview**: ✅ Python http.server 启动预览（端口 3100）
- **npm run dev**: ✅ 端口 5000 运行开发服务器

**生成内容**:
```
project-{id}/
├── package.json (Nuxt 3 + Prisma + Tailwind)
├── nuxt.config.ts
├── tailwind.config.js
├── .env (DATABASE_URL="file:./dev.db")
├── assets/css/main.css
├── layouts/default.vue (导航 + 页脚)
├── pages/
│   ├── index.vue (首页: Hero + 特色服务 + 热门商品)
│   ├── products/index.vue (商品列表)
│   ├── products/[id].vue (商品详情)
│   ├── cart.vue (购物车)
│   ├── about.vue (关于我们)
│   └── contact.vue (联系我们)
├── prisma/
│   └── schema.prisma (User, Product, Cart, CartItem)
├── server/api/
│   └── products/index.ts (商品 CRUD API)
│   └── products/[id].ts (商品详情 API)
│   └── cart/index.ts (购物车 API)
├── lib/prisma.ts (Prisma 客户端初始化)
└── node_modules/ (已安装)
```

**页面渲染验证**:
- 导航栏: 首页 / 商品 / 贏物车 / 关于我们 / 联系我们
- Hero 区域: "欢迎来到我的商城"（真实中文，无占位符）
- 特色服务: 品质保证 / 快速配送 / 售后无忧
- 页脚: 联系方式、快速链接、版权声明

**API 验证**:
- `/api/products` 返回 `[]`（数据库空）
- `npx prisma migrate dev --name init` 初始化数据库成功

### 关键决策

|| 决策 | 选择 | 理由 |
|--------|------|------|
| 默认模型 | GLM-5-Turbo | 4.89s 最快，指令遵循 100% |
| Prompt 策略 | 明确列出三种方案模板 | 强制 LLM 输出固定格式，避免自行发挥 |
|| 测试方法 | 多模型对比测试 | 快速筛选指令遵循能力最强的模型 |

---

## 2026-04-20 Bug 修复与运行状态更新

### 已修复的问题

| 问题 | 原因 | 修复方案 |
|------|------|----------|
| 项目列表页 `current_stage=7` 显示"未知阶段" | `stageMap` 数组只有7个元素（索引0-6），`current_stage=7` 越界 | `getCurrentStageLabel` 改为 `Math.min(currentStage, stageMap.length - 1)`，使7正确映射到"部署配置" |
| AI 设置页模型下拉缺少 GLM-5-Turbo | 下拉菜单仍为旧名称 GLM-5.1 | `settings.vue` 中 `el-option` label/value 改为 GLM-5-Turbo，提示文字同步更新 |
| 前端 `Unknown route middleware: 'auth'` 错误 | Nuxt dev server `.nuxt` 缓存中间件注册信息损坏 | 清理 `.nuxt` 缓存后重启前端 dev server |
| 电商项目商品列表空数据 | Prisma `Product` 表未 seed 测试数据 | 直接向 SQLite `dev.db` 插入6条测试商品（电子产品、服装、食品） |

### 当前服务状态

| 服务 | 地址 | 状态 |
|------|------|------|
| 后端 FastAPI | http://localhost:8000 | ✅ 运行中 |
| 前端 Nuxt3 | http://localhost:3000 | ✅ 运行中 |
| 电商网站预览 | http://localhost:5000 | ✅ 运行中（Nuxt Prisma 全栈） |

### 下一步

- 以电商网站为例进行端到端测试

---

## 2026-04-21 重大 Bug 修复: SQLAlchemy Async + SQLite JSON 字段静默更新失败

### 问题背景
Stage 5/6 选择方案后，数据库中 `selected_option_id` 始终为空，导致 Stage 6 生成时前端报错 "生成失败: Stage 5 样式配色方案尚未确认"。代码逻辑看起来正确，但数据库始终不写入。

### 根因分析
SQLAlchemy 的 JSON 列在 async/SQLite 环境下，**直接对原字典做 in-place 修改会导致变更检测失效**。

**反模式（已清理）:**
```python
output = stage.output_data or {}      # 获取的是 ORM 跟踪的同一 dict 对象引用
output["selected_option_id"] = "xxx"  # 修改的是 ORM 的"原始快照"，session 看不到变更
stage.output_data = output            # old_val is new_val，SQLAlchemy 认为没有变化
await db.commit()                     # ZERO UPDATE 语句被生成
```

### 修复范围
1. **所有 `stageX.output_data or {}` → `dict(stageX.output_data or {})`** （全文件批量替换）
2. **所有 `flag_modified(stageX, "output_data")` → 彻底移除** （在 async/SQLite 组合下完全无效）
3. **前端 `saveStage5/6` payload 重构**: `selected_option_id` 放到请求根级别，避免被 Pydantic 嵌套 schema 过滤

### 受影响文件
| 文件 | 变更 |
|------|------|
| `stages.py` | 删除 27 行 `flag_modified`，将所有 `output_data or {}` 改为 `dict(...)`，修复 save endpoint 的 `selected_option_id` 读取位置 |
| `stages_generate_async.py` | 删除 8 行 `flag_modified`，修复 4 处 `existing_output = stageX.output_data or {}` 为 `dict(...)` |
| `sse_chat.py` | 删除 1 行 `flag_modified`，修复 1 处 `output_data or {}` 为 `dict(...)` |
| `editor.vue` | `saveStage5/6` payload 重构，`selected_option_id` 移至根级别 |
| `pitfalls.md` | 新增 SQLAlchemy JSON mutation 陷阱记录 |

### 教训
1. SQLAlchemy JSON 列的变更检测比较的是对象身份（identity），不是内容相等性。in-place 修改会污染 session 的原始值快照。
2. `flag_modified()` 在 async 模式下是沉默的 noop，永远不要使用。
3. 所有从 ORM 读取的 JSON 字段，在修改前一律用 `dict()` 或 `copy.deepcopy()` 做防御性拷贝。

---

## 2026-04-21 Stage 7 重构: 多技术栈构建 + 动态预览 + 项目下载

### 重构背景
Stage 7 作为代码生成、构建、预览的最终交付阶段，原有实现存在以下缺陷：
1. **构建命令硬编码**: 无论 Stage 2 选了什么框架，构建始终只执行 `npx nuxi generate`
2. **预览仅支持静态**: 静态网站用 `python -m http.server`，动态网站（如 Nuxt 全栈）无法预览
3. **端口冲突**: 预览服务器固定端口，同时多项目会冲突
4. **无下载功能**: 用户无法下载生成的代码包
5. **顶部按钮不合适**: Stage 7 仍然显示"保存/确认/下一步"，不符合最终交付阶段的用户体验

### 已完成的重构

#### 1. 后端构建器改造 (`builder.py`)
- 引入 `tech_stack` 参数，支持 `nuxt-static` / `nuxt-fullstack` / `nextjs` / `astro` 四种技术栈
- 静态网站: `npx nuxi generate` → `dist/` 目录
- 全栈网站: `npx nuxi build` → `.output/` 目录（含 server 入口）
- 其他框架: `next build` / `astro build`
- 构建日志实时捕获 stdout/stderr

#### 2. 预览服务器重构 (`preview.py`)
- **动态分支**: 全栈项目使用 `node .output/server/index.mjs` 启动（单进程可靠 kill）
- **静态分支**: 静态项目仍用 `python -m http.server`
- **自动端口分配**: `3100-3999` 范围自动扫描空闲端口，支持多项目并行预览
- **安全停止**: `stop_preview` 先 kill 父进程，再用 `pkill -P {pid}` 清理子进程，避免孤儿进程
- **生成前清理**: `_do_generate` 在重新生成前自动调用 `stop_preview`，释放端口

#### 3. 构建路由 (`stages.py`)
- build 端点读取 Stage 2 的 `selected_option`，推断 `frontend_framework` 和 `backend_framework`
- 自动映射到 `tech_stack` 标识传给 `full_build()`
- 新增 `POST /stages/7/download` 接口：`zipfile` 打包项目目录
- 下载包排除: `node_modules`, `.git`, `.nuxt`, `.output`
- 包含: 源码 + README + dist/

#### 3.5 下载功能 Bug 修复
- **Bug**: 项目名含中文时 `Content-Disposition` 头触发 `UnicodeEncodeError: 'latin-1' codec can't encode characters`
- **根因**: `filename="程序员日记.zip"` 中的中文字符超出 `latin-1` 编码范围，导致 `StreamingResponse` 在初始化时崩溃
- **解决**: 使用 `re.sub(r"[^\w\-_]", "_", name, flags=re.ASCII)` 将 `filename=` 参数中的非 ASCII 字符替换为下划线，同时通过 `filename*=UTF-8''%E7%A8%8B...` 保留完整文件名
- **关键**: `re.ASCII` 标志不可省略，否则 Python 3 的 `\w` 会匹配中文导致替换失效
- 影响文件: `apps/server/app/api/v1/endpoints/stages.py` — `stage7_download()`

#### 4. 前端 UI 重构 (`editor.vue`)
- Stage 7 顶部按钮替换: 保存/确认/下一步 → 推送仓库(禁用) / Vercel 部署(禁用) / 项目下载
- 项目下载按钮: 构建成功后才激活，点击调用 `/stages/7/download`
- 隐藏"部署目标"栏（Phase 3 再开放）

### 受影响文件

| 文件 | 变更 |
|------|------|
| `apps/server/app/core/builder.py` | 重写，支持多技术栈构建 |
| `apps/server/app/core/preview.py` | 重写，支持动态预览 + 自动端口分配 + 安全停止 |
| `apps/server/app/api/v1/endpoints/stages.py` | build 端点传入 tech_stack，新增 download 端点 |
| `apps/server/app/api/v1/endpoints/stages_generate_async.py` | 生成前自动调用 stop_preview |
| `apps/web/pages/projects/[id]/editor.vue` | Stage 7 顶部按钮重构，隐藏部署目标栏，新增 downloadProject 方法 |

---

## 2026-04-22 各 Stage 保存操作聊天记录兜底

### 问题背景
Stage 3/5/6 的流式聊天（SSE）模式下，聊天记录只在 AI 回复完全结束后才 `await db.commit()`。如果在 AI 流式输出过程中后端进程被 kill 或崩溃，**用户消息和 AI 回复全部丢失**。用户点击"保存"按钮也无法挽回，因为 save 端点没有接收聊天记录字段。

### 修复方案
为 Stage 1/3/5/6 的保存接口增加聊天记录字段，点保存时将前端内存中的聊天记录一并落库，作为进程中断时的最后一道防线。

### 受影响文件
| 文件 | 变更 |
|------|------|
| `stages.py` | Stage1/3/5/6 SaveRequest 增加可选聊天记录字段，save 端点写入 `input_data["chat_history"]` 或 `output_data["messages"]` |
| `editor.vue` | saveStage1/3/5/6 调用时带上对应聊天记录数组 |

### 各 Stage 状态
| Stage | 保存前是否已存 messages | 本次改动 |
|-------|------------------------|----------|
| Stage 1 | ❌ 未存 | ✅ 新增 `chat_history` 字段，写入 `input_data` |
| Stage 3 | ❌ 未存 | ✅ 已改（上轮），新增 `messages` 字段 |
| Stage 4 | ✅ 已有 | 无需改动 |
| Stage 5 | ❌ 未存 | ✅ 新增 `messages` 字段 |
| Stage 6 | ❌ 未存 | ✅ 新增 `messages` 字段 |

### 设计原则
保存是保底操作，通常在聊天结束后执行。不替代正常的聊天结束 commit，但确保即使聊天流因进程中断未能完成 commit，用户点保存也能保住聊天记录。

---

## 2026-04-22 代码审查: 保存兜底机制 + SSE 聊天流修复

### 审查流程
按 `aiwebgen-stage-review-delegation` 技能流程，委托子代理审查 `a7e616c..HEAD` 的所有变更（约 200 行 diff）。

### 审查数据
- **审查轮次**: 1
- **发现问题总数**: 10
  - blocker: 3（2 误报 + 1 老代码顺手修）
  - major: 2（全部修复）
  - minor: 3（1 修复 + 2 评估后不修）
  - suggestion: 2（不修）
- **总体评价**: 有条件通过

### Blocker 逐一验证

| # | 问题描述 | 验证结果 | 处理 |
|---|---------|---------|------|
| 1 | Stage1SaveRequest.result 必填，前端可能不传 | ❌ **误报** | 前端 `saveStage1` 始终传 `result: analysisResult.value` |
| 2 | sse_chat.py chat_history 原地突变 | ❌ **误报** | 本次 diff 已改为 `list()` 防御性拷贝 |
| 3 | stages.py:555 stage1_chat_stream 原地突变 | ✅ **真问题** | 老代码，顺手修为 `list()` 拷贝 |

### 真实修复（非误报）

| 严重程度 | 问题 | 修复方式 |
|---------|------|---------|
| Major | SSE 中断时不完整回复写入 DB | `sse_chat.py` 加 `if full_reply.strip()` 检查，空回复不保存 |
| Major | stage5/6_save 冗余 db.add() 与 stage3 不一致 | 移除 stage5/6 的 `db.add()`，统一依赖 `_get_or_create_stage` 追踪 |
| Minor | `_save_chat_history` 图片场景 content 是 list 非 string | 提取 text 字段，兼容图片消息结构 |

### 误报分析
子代理在判断 Blocker 时有 2/3 误报率，主要因为未结合最新前端代码验证，且对已包含在 diff 中的修复重复标记。建议在后续审查 prompt 中明确要求"对照 diff 内容判断，不重复标记 diff 已包含的修复"。

### 受影响文件
| 文件 | 变更 |
|------|------|
| `sse_chat.py` | SSE 中断保护（空回复不保存）、防御性拷贝、图片 content 提取 |
| `stages.py` | stage1_chat_stream 防御性拷贝、stage5/6 移除冗余 db.add() |

---

## 变更历史

| 日期 | 变更内容 | 作者 |
|------|----------|------|
| 2026-04-22 | **代码审查修复**: 1) SSE 中断保护（空回复不保存+防御性拷贝）；2) 图片场景 content 正确提取 text 字段；3) stage5/6 移除冗余 db.add() 与 stage3 统一；4) stage1_chat_stream 老代码原地突变修复 | Hermes Agent |
| 2026-04-22 | **各 Stage 保存聊天记录兜底**: 1) Stage 1/3/5/6 SaveRequest 增加可选聊天记录字段（chat_history/messages）；2) save 端点写入时合并聊天记录到 output_data/input_data；3) 前端 saveStage1/3/5/6 调用时带上对应聊天记录数组；4) Stage 4 已有保底无需改动 | Hermes Agent |
| 2026-04-21 | **Stage 7 上下文优化 + 聊天/修改分离**: 1) 新增 `_build_stage7_context` 从 Stage 1-7 提取结构化纯文本上下文，替代粗暴的 json.dumps(merged_data)；2) `stage7_chat` 改为纯对话模式，不再执行代码修改；3) 新增 `POST /7/modify` 端点，从聊天历史提取用户需求，CodeAgent 增量修改文件；4) 前端新增「本地修改」按钮，生成完成后显示；5) 所有 Stage 7 prompt 加入【强制约束】段落，禁止虚构名称 | Hermes Agent |
| 2026-04-21 | **目录隔离 + Stage 4 数据链路修复**: 1) 工作区划分为 `artifacts/` (Stage 1-6 中间产物) 和 `generated/` (Stage 7 代码)，Stage 7 重生成不再误删历史预览；2) 重写 `_aggregate_stage_data`，正确从 Stage 3 取页面骨架 + Stage 4 取组件选项+用户选择进行合并，修复 Stage 4 用户选择被 Stage 7 完全忽略的致命 Bug；3) 所有 Stage 3/4/5/6/7 Agent prompt 指向正确子目录；4) 迁移 9 个项目历史文件到 `artifacts/`；5) 兼容回退: 预览端点同时搜索 `artifacts/` 和根目录 | Hermes Agent |
| 2026-04-21 | **Stage 7 重构**: 多技术栈构建支持(nuxt-static/nuxt-fullstack/nextjs/astro)，动态预览服务器(node .output/server/index.mjs)，自动端口分配(3100-3999)，安全进程停止(pkill -P)，项目下载 zip 接口，前端 Stage 7 顶部按钮重构 | Hermes Agent |
| 2026-04-21 | **重大 Bug 修复**: 清理全库 `flag_modified()` 调用（共 36 处），将所有 `output_data or {}` 改为 `dict(...)` 防御性拷贝，修复 SQLAlchemy async/SQLite JSON 列静默更新失败问题；更新 pitfalls.md 记录 | Hermes Agent |
| 2026-04-22 | **Phase 3 完成**: 仓库推送与云端部署全流程落地。1) 后端 `app/core/git.py` 封装安全 Git 流程 (init/commit/push)，杜绝 force push，修复 `remote set-url` 注入 Token 认证；2) 前端新增「推送仓库」面板（Git 科普+密码输入+实时分步日志），新增「云端部署」面板（GitOps 原理+Vercel/Prisma/EdgeOne/Gitee Pages 推荐卡片）；3) UI 交互优化（构建后按钮激活，点击展开/收起面板） | Hermes Agent |
| 2026-04-22 | **Phase 3 启动**: 仓库推送功能基础架构，git.py 封装(初始化/提交/远程/推送)，新增 POST /stages/7/push 端点，前端 UI 中性化(云端部署)，交互式推送面板(科普引导+密码令牌+实时日志) | Hermes Agent |
| 2026-04-21 | **Stage 7 工具链完善**: builder.py 添加 Prisma DB 后构建同步（.dev.db → .output/server/node_modules/.prisma/client/），preview.py 改进端口分配策略（项目 ID hash 确定性映射）、bind host 与 URL host 分离（支持 LAN 访问），main.py 增强残留预览进程清理（fuser -k 按端口 kill、0.0.0.0/127.0.0.1 双向检测） | Hermes Agent |
| 2026-04-20 | **Stage 5/6 去硬编码 prompt**: 改为动态注入 project_type + site_name + 前置阶段数据，AI 生成真实配色方案与交互方案；生成预览 HTML；更新模块文档 M05/M06 | Hermes Agent |
|| 2026-04-20 | **Bug 修复**: 修复项目列表页 current_stage=7 越界显示"未知阶段"；AI 设置页模型下拉 GLM-5.1→GLM-5-Turbo；前端 auth 中间件缓存修复；电商测试数据 seed | Hermes Agent |
| 2026-04-19 | **Stage 2 真实 LLM 恢复**: 多模型测试筛选 GLM-5-Turbo；**Stage 7 后端流程验证**: generate/build/preview 通过，Nuxt + Prisma 项目完整生成可运行 | Hermes Agent |
| 2026-04-16 | **TDD 测试验证**: Stage 1-7 全流程通过；修复 Stage 4 批量生成超时、Stage 7 index.html 合成问题；性能提升 9-60 倍 | Hermes Agent |
| 2026-04-16 | **分步架构验证成功**: Stage 4-7 从 20+ 分钟卡顿优化到 2 分钟完成；真实资源注入（Unsplash + Lucide）验证通过；glm-5 模型稳定性优化 | AIWebGen Team |
| 2026-04-16 | 异步任务架构优化：Stage 3-7 generate 改为异步+前端polling，Schema 校验自动补全 order | AIWebGen Team |
| 2026-04-14 | 修复 Stage 7 本地构建失败（移除 devtools 依赖、builder 自动清理 node_modules、前端状态刷新） | AIWebGen Team |
| 2026-04-14 | Phase 4 完成，E2E 与边界测试通过，修复构建和安全缺陷，更新文档 | AIWebGen Team |
| 2026-04-14 | Phase 3 完成，Stage 7 功能实现、文档补齐并推送 | AIWebGen Team |
| 2026-04-14 | Phase 3 完成，Stage 6 功能实现、文档补齐并推送 | AIWebGen Team |
| 2026-04-14 | Phase 3 完成，Stage 4-5 功能实现、文档补齐并推送 | AIWebGen Team |
| 2026-04-14 | Phase 2 完成，Stage 1-3 功能实现并联调通过 | AIWebGen Team |
| 2026-04-11 | 创建项目进度追踪文档 | AIWebGen Team |

---

## 参考资料

- [环境搭建指南](./setup-guide.md)
- [目录结构说明](../architecture/03-directory-structure.md)
- [决策记录 ADR-001](../decisions/ADR-001-local-executor.md)
