# AIWebGen - AI驱动的网站生成器

> 🚀 通过自然语言描述或UI设计稿，AI自动生成可部署的网站

## 核心特性

- 🤖 **AI驱动** - 使用大模型理解需求、生成代码、设计页面
- 🎨 **多模态支持** - 支持文本描述或上传UI设计稿图片
- ⚡ **7阶段流程** - 从需求分析到一键部署的完整工作流
- 🔧 **完整本地权限** - 本地构建、实时预览、无需依赖外部服务
- 🌐 **多Provider支持** - 支持 OpenAI、Claude、自定义兼容API
- 🧠 **Stage Agent架构** - 每个阶段有独立AI身份、工具链、设计记忆

## 技术栈

| 层级 | 技术 |
|------|------|
| 前端（生成器） | Nuxt 3 + Vue 3 + TypeScript + Element Plus |
| 后端 | FastAPI + Python 3.11+ |
| 数据库 | SQLite (开发阶段) / MySQL 8.0 (可选) |
| AI SDK | OpenAI Compatible API |
| 生成的产物 | Vue 3 + Nuxt 3 + Tailwind CSS |

## 项目状态

**当前状态**: ✅ Phase 3 完成 - 全部 7 个 Stage 已实现，Stage Agent 架构已就位

| 模块 | 状态 | 说明 |
|------|------|------|
| Stage 1 需求分析 | ✅ 完成 | 多轮对话 + 图片分析 + 结构化需求提取 |
| Stage 2 技术栈选型 | ✅ 完成 | AI推荐2-3个方案 + 聊天协作 |
| Stage 3 页面结构 | ✅ 完成 | Stage Agent架构，AI直接写HTML预览 |
| Stage 4 组件选择 | ✅ 完成 | Stage Agent架构，AI推荐组件方案 |
| Stage 5 样式生成 | ✅ 完成 | Stage Agent架构，AI推荐配色方案 |
| Stage 6 交互逻辑 | ✅ 完成 | Stage Agent架构，AI生成交互方案 |
| Stage 7 部署配置 | ✅ 完成 | CodeAgent生成Nuxt 3项目代码 |

## 7阶段工作流

```
用户描述需求 / 上传UI图
         ↓
  Stage 1: 需求分析 ←── 多轮对话，提取结构化需求（含业务信息）
         ↓
  Stage 2: 技术栈选型 ←── AI推荐2-3个差异化技术方案
         ↓
  Stage 3: 页面结构   ←── AI生成2-3个页面方案 + HTML预览
         ↓
  Stage 4: 组件选择   ←── AI为每个Section推荐组件组合
         ↓
  Stage 5: 样式生成   ←── AI生成配色方案和样式配置
         ↓
  Stage 6: 交互逻辑   ←── AI生成滚动/悬停/点击等交互效果
         ↓
  Stage 7: 部署配置   ←── CodeAgent生成完整Nuxt 3项目
         ↓
    本地构建 + 预览 + 部署
```

## 快速开始

### 环境要求

- Python 3.11+
- Node.js 20+
- npm / pnpm

### 1. 克隆项目

```bash
git clone https://gitee.com/scie207/webgentest.git
cd webgentest
```

### 2. 启动后端

```bash
cd apps/server
python -m venv venv
source venv/bin/activate
pip install -r requirements.txt

# 配置 .env（复制 .env.example 并填入 API Key）
cp .env.example .env

# 启动
python -m uvicorn app.main:app --reload --port 8000
```

### 3. 启动前端

```bash
cd apps/web
npm install
npm run dev
```

### 4. 访问

- 前端: http://localhost:3000
- 后端 API: http://127.0.0.1:8000
- API 文档: http://127.0.0.1:8000/docs

## 项目结构

```
webgentest/
├── apps/
│   ├── server/          # 后端 FastAPI 服务
│   │   ├── app/
│   │   │   ├── agent/       # AI Agent 层
│   │   │   │   ├── stage_agent.py    # Stage Agent 调度器
│   │   │   │   └── code_agent.py     # Code Agent（代码生成）
│   │   │   ├── api/v1/endpoints/
│   │   │   │   ├── stages.py         # 所有 Stage API
│   │   │   │   ├── projects.py       # 项目管理 API
│   │   │   │   └── ai.py             # AI 测试 API
│   │   │   ├── core/            # 核心模块
│   │   │   │   ├── workspace.py   # 工作区管理
│   │   │   │   ├── builder.py     # 项目构建
│   │   │   │   ├── codegen.py     # 代码生成器
│   │   │   │   └── preview.py     # 预览服务器
│   │   │   ├── tools/            # Agent 工具链
│   │   │   │   ├── file_tool.py   # 文件读写
│   │   │   │   └── terminal_tool.py # 终端执行
│   │   │   ├── ai_provider.py     # AI Provider 抽象
│   │   │   ├── database.py        # 数据库连接
│   │   │   ├── models.py          # SQLAlchemy 模型
│   │   │   ├── config.py          # 配置管理
│   │   │   └── main.py            # FastAPI 入口
│   │   └── requirements.txt
│   └── web/               # 前端 Nuxt 3 应用
│       ├── pages/
│       │   ├── index.vue                # 首页
│       │   ├── projects/index.vue       # 项目列表
│       │   ├── projects/[id]/editor.vue # 项目编辑器（7阶段）
│       │   └── settings.vue             # AI 设置
│       └── nuxt.config.ts
├── docs/
│   ├── agents/              # Agent 身份文档（Stage 3-7）
│   ├── modules/             # 模块开发文档（M00-M08）
│   ├── architecture/        # 架构设计文档
│   ├── decisions/           # 架构决策记录（ADR）
│   └── development/         # 开发计划、进度、协议
└── README.md
```

## 架构亮点

### Stage Agent 架构

每个 Stage（3-7）通过 `stage_agent.py` 统一调度：
1. 加载对应 Agent 身份文档（`docs/agents/stageX-xxx.md`）
2. 加载项目设计记忆（`design-context.md`）
3. AI 拥有工具链（`read_file` / `write_file` / `list_files`）
4. AI 自主决策，直接写入工作区文件

详见 [Stage Agent 架构文档](docs/development/plan-2026-04-15-stage-agent-arch.md)

## 文档索引

| 类别 | 文档 | 说明 |
|------|------|------|
| 开发 | [进度追踪](docs/development/progress.md) | 所有开发阶段的状态和问题 |
| 开发 | [开发协议](docs/development/dev-protocol.md) | 代码规范、提交规范 |
| 架构 | [目录结构](docs/architecture/03-directory-structure.md) | 项目目录说明 |
| 决策 | [本地执行器](docs/decisions/ADR-001-local-executor.md) | 为什么选本地执行 |
| 决策 | [AI协作工作流](docs/decisions/ADR-002-ai-collaboration-workflow.md) | 多阶段AI协作设计 |
| 模块 | [M00-M08](docs/modules/) | 每个模块的详细文档 |
| Agent | [Stage 3-7 Agent 文档](docs/agents/) | 各阶段AI身份和工作流 |

## License

MIT
