# 项目目录结构

> **文档编号**: ARCH-003  
> **创建时间**: 2026-04-11  
> **作者**: AIWebGen Team

---

## 目录总览

```
AIWebGen/
├── apps/                           # 应用程序代码
│   ├── web/                        # Nuxt 3 前端（生成器界面）
│   └── server/                     # FastAPI 后端
├── workspace/                      # 生成的项目存放目录（Git忽略）
├── templates/                      # 内置模板
├── docs/                           # 项目文档
├── scripts/                        # 脚本工具
├── docker-compose.yml              # 开发环境配置
├── requirements.txt                # Python依赖
└── README.md                       # 项目总览
```

---

## 详细说明

### 1. apps/ - 应用程序

#### apps/web/ - 前端（Nuxt 3）

生成器自身的管理界面，使用 Nuxt 3 + Vue 3 + TypeScript 开发。

```
apps/web/
├── components/               # Vue组件
│   ├── ui/                   # 基础UI组件（Button, Card等）
│   ├── stages/               # 7个Stage的界面组件
│   │   ├── Stage1Requirement.vue
│   │   ├── Stage2TechStack.vue
│   │   ├── Stage3Structure.vue
│   │   ├── Stage4Component.vue
│   │   ├── Stage5Style.vue
│   │   ├── Stage6Interaction.vue
│   │   └── Stage7Deploy.vue
│   ├── editor/               # 代码编辑器组件
│   ├── preview/              # 预览相关组件
│   └── common/               # 通用组件
├── pages/                    # 页面路由（Nuxt文件系统路由）
│   ├── index.vue             # 首页/项目列表
│   ├── projects/
│   │   ├── index.vue         # 项目列表页
│   │   └── [id]/
│   │       └── editor.vue    # 项目编辑器（主工作区）
│   └── settings.vue          # AI配置页面
├── layouts/                  # 布局
│   ├── default.vue           # 默认布局
│   └── editor.vue            # 编辑器布局
├── composables/              # 组合式函数
│   ├── useAI.ts              # AI调用相关
│   ├── useProject.ts         # 项目管理
│   ├── useStage.ts           # 阶段管理
│   └── usePreview.ts         # 预览管理
├── stores/                   # Pinia状态管理
│   ├── project.ts
│   ├── stage.ts
│   ├── settings.ts
│   └── auth.ts
├── types/                    # TypeScript类型定义
│   ├── project.ts
│   ├── stage.ts
│   └── ai.ts
├── utils/                    # 工具函数
└── nuxt.config.ts            # Nuxt配置
```

#### apps/server/ - 后端（FastAPI）

生成器的API服务，使用 FastAPI + Python 3.11+ 开发。

```
apps/server/
├── app/                      # 应用核心
│   ├── main.py               # FastAPI入口
│   ├── config.py             # 配置管理（Pydantic Settings）
│   ├── dependencies.py       # 依赖注入
│   └── middleware.py         # 中间件（CORS、日志等）
│
├── api/                      # API路由
│   └── v1/                   # API版本1
│       ├── __init__.py
│       ├── projects.py       # 项目CRUD API
│       ├── stages.py         # 阶段流转API
│       ├── ai.py             # AI配置与调用API
│       ├── executor.py       # 本地执行器API
│       └── templates.py      # 模板API
│
├── core/                     # 核心业务逻辑
│   ├── ai_agent/             # AI接入模块
│   │   ├── __init__.py
│   │   ├── llm.py            # LiteLLM封装
│   │   ├── prompts.py        # 提示词模板
│   │   └── agent.py          # Agent核心逻辑
│   │
│   ├── executor/             # 本地执行模块（关键）
│   │   ├── __init__.py
│   │   ├── workspace.py      # 工作目录管理
│   │   ├── command.py        # 命令执行（安全沙箱）
│   │   ├── file_manager.py   # 文件读写操作
│   │   └── preview_server.py # 预览服务管理
│   │
│   ├── stages/               # 7个Stage的实现
│   │   ├── __init__.py
│   │   ├── stage1_requirement.py
│   │   ├── stage2_techstack.py
│   │   ├── stage3_structure.py
│   │   ├── stage4_component.py
│   │   ├── stage5_style.py
│   │   ├── stage6_interaction.py
│   │   └── stage7_deploy.py
│   │
│   ├── codegen/              # 代码生成
│   ├── templates/            # 模板系统
│   └── deploy/               # 部署服务
│
├── models/                   # SQLAlchemy模型
│   ├── base.py               # 基础模型（Base, TimeStampMixin）
│   ├── project.py            # 项目表
│   ├── stage.py              # 阶段状态表
│   └── ai_config.py          # AI配置表
│
├── schemas/                  # Pydantic模型（DTO）
│   ├── project.py
│   ├── stage.py
│   └── ai.py
│
├── services/                 # 业务服务层
│   └── project_service.py
│
├── migrations/               # Alembic迁移文件
│   └── versions/
│
└── tests/                    # 测试
    ├── unit/
    └── integration/
```

---

### 2. workspace/ - 生成项目存放目录

**重要：此目录被Git忽略，不提交到版本控制**

存放AI生成的网站项目，每个项目一个独立目录。

```
workspace/
├── project-{uuid}/           # 项目1
│   ├── src/                  # 生成的Nuxt3源码
│   │   ├── pages/
│   │   ├── components/
│   │   ├── layouts/
│   │   └── nuxt.config.ts
│   ├── node_modules/         # npm依赖
│   ├── .nuxt/                # Nuxt构建缓存
│   ├── dist/                 # 构建输出
│   └── .webgen/              # 生成器元数据
│       └── metadata.json     # 项目配置、阶段状态等
│
└── project-{uuid}/           # 项目2
    └── ...
```

---

### 3. templates/ - 内置模板

```
templates/
├── base/                     # 基础Nuxt3模板
│   ├── package.json          # 基础依赖
│   ├── nuxt.config.ts        # 基础配置
│   ├── app.vue
│   └── assets/               # 基础样式
│
└── presets/                  # 预设配置
    ├── minimal.json          # 最小化配置
    ├── blog.json             # 博客预设
    ├── landing.json          # 落地页预设
    └── dashboard.json        # 仪表板预设
```

---

### 4. docs/ - 项目文档

```
docs/
├── README.md                       # 文档总览
├── architecture/                   # 架构文档
│   ├── 01-overview.md              # 系统架构总览
│   ├── 02-tech-stack.md            # 技术栈详解
│   ├── 03-directory-structure.md   # 本文件
│   └── 04-security-model.md        # 安全模型设计
│
├── modules/                        # 模块文档
│   ├── M00-project-init.md
│   ├── M01-local-executor.md
│   ├── M02-ai-agent.md
│   ├── M03-database.md
│   ├── M10-stage1-requirement.md
│   ├── M11-stage2-techstack.md
│   ├── M12-stage3-structure.md
│   ├── M13-stage4-component.md
│   ├── M14-stage5-style.md
│   ├── M15-stage6-interaction.md
│   ├── M16-stage7-deploy.md
│   ├── M20-preview-service.md
│   ├── M21-deploy-service.md
│   └── M22-template-system.md
│
├── api/                            # API文档
│   ├── api-reference.md
│   └── websocket-protocol.md
│
├── development/                    # 开发文档
│   ├── setup-guide.md
│   ├── coding-standards.md
│   └── testing-guide.md
│
├── agents/                         # Agent提示词
│   └── prompts/
│       ├── architect.md
│       ├── frontend.md
│       ├── backend.md
│       └── ...
│
└── decisions/                      # 决策记录（ADR）
    ├── ADR-001-local-executor.md
    └── ...
```

---

### 5. scripts/ - 脚本工具

```
scripts/
├── setup.sh                # 项目初始化脚本
├── dev.py                  # 开发环境启动脚本
└── test.sh                 # 测试脚本
```

---

## 关键设计决策

### 1. 前后端分离
- 前端（Nuxt3）和后端（FastAPI）完全分离
- 通过HTTP API和WebSocket通信
- 便于独立部署和扩展

### 2. workspace目录隔离
- 所有生成的项目严格限制在 `workspace/` 目录
- 每个项目独立目录，避免冲突
- Git忽略，防止生成代码污染仓库

### 3. 模块化架构
- 7个Stage独立实现，可单独开发和测试
- 核心模块（AI、执行器）可复用
- 清晰的依赖关系，降低耦合

---

## 变更历史

| 日期 | 变更内容 | 作者 |
|------|----------|------|
| 2026-04-11 | 初始创建 | AIWebGen Team |
