# AIWebGen - 4-5周开发计划（Vibe Coding版）

> **技术栈**: Nuxt 3 + Vue 3 + FastAPI + TypeScript  
> **开发模式**: Vibe Coding  
> **AI接入**: 支持切换 BaseURL + API Key

---

## 📅 时间线概览

```
Week 1        Week 2        Week 3        Week 4        Week 5
├─────────────┼─────────────┼─────────────┼─────────────┼─────────────┤
│  基础架构    │  Stage 1-2  │  Stage 3-4  │  Stage 5-7  │  优化交付   │
│  + AI接入   │  需求+技术栈 │  结构+组件  │  样式+交互  │  + 文档    │
│             │             │             │  +部署预览   │            │
└─────────────┴─────────────┴─────────────┴─────────────┴─────────────┘
     │             │             │             │             │
     ▼             ▼             ▼             ▼             ▼
  里程碑M1      里程碑M2      里程碑M3      里程碑M4      里程碑M5
  项目可运行    能解析需求     能生成组件    能一键部署     核心流程跑通
```

---

## 🎯 模块划分与依赖

### 模块架构图

```
┌─────────────────────────────────────────────────────────────────────────┐
│                         AIWebGen 模块架构                                │
├─────────────────────────────────────────────────────────────────────────┤
│                                                                          │
│  ┌─────────────────────────────────────────────────────────────────┐   │
│  │                      基础层 (Foundation)                         │   │
│  │  ┌──────────┐  ┌──────────┐  ┌──────────┐  ┌──────────┐        │   │
│  │  │ Project  │  │  AI      │  │  Config  │  │  Utils   │        │   │
│  │  │ 项目     │  │ 接入层   │  │ 配置管理 │  │ 工具函数 │        │   │
│  │  └──────────┘  └──────────┘  └──────────┘  └──────────┘        │   │
│  └─────────────────────────────────────────────────────────────────┘   │
│                              │                                           │
│                              ▼                                           │
│  ┌─────────────────────────────────────────────────────────────────┐   │
│  │                      阶段层 (Stages) - 可独立运行                 │   │
│  │                                                                  │   │
│  │   Stage 1 ──► Stage 2 ──► Stage 3 ──► Stage 4 ──► Stage 5      │   │
│  │  需求分析    技术栈选型   页面结构    组件布局    样式生成        │   │
│  │      │           │           │           │           │          │   │
│  │      └───────────┴───────────┴───────────┴───────────┘          │   │
│  │                              │                                   │   │
│  │                              ▼                                   │   │
│  │   Stage 6 ──► Stage 7                                          │   │
│  │  交互逻辑    部署配置                                            │   │
│  │      │           │                                              │   │
│  │      └───────────┴──► 代码导出                                   │   │
│  │                                                                          │
│  └─────────────────────────────────────────────────────────────────┘   │
│                              │                                           │
│                              ▼                                           │
│  ┌─────────────────────────────────────────────────────────────────┐   │
│  │                      服务层 (Services)                           │   │
│  │  ┌──────────┐  ┌──────────┐  ┌──────────┐  ┌──────────┐        │   │
│  │  │ Preview  │  │ Deploy   │  │ Template │  │ Export   │        │   │
│  │  │ 预览服务 │  │ 部署服务 │  │ 模板系统 │  │ 导出服务 │        │   │
│  │  └──────────┘  └──────────┘  └──────────┘  └──────────┘        │   │
│  └─────────────────────────────────────────────────────────────────┘   │
│                                                                          │
└─────────────────────────────────────────────────────────────────────────┘
```

### 模块说明

| 模块 | 职责 | 依赖 | 预计工期 |
|------|------|------|----------|
| **Foundation** | 项目基础、AI接入（含多模态）、配置 | 无 | 3天 |
| **Stage 1** | 需求分析（文本/图片UI→结构化） | Foundation | 2天 |
| **Stage 2** | 技术栈选型（推荐+双向匹配） | Foundation | 2天 |
| **Stage 3** | 页面结构设计（路由+布局） | Stage 1-2 | 2天 |
| **Stage 4** | 组件选择与布局 | Stage 3 | 2天 |
| **Stage 5** | 样式生成（设计系统） | Stage 4 | 2天 |
| **Stage 6** | 交互逻辑实现 | Stage 5 | 1天 |
| **Stage 7** | 部署配置 | Stage 6 | 1天 |
| **Preview** | 实时预览服务 | Stage 4+ | 并行 |
| **Deploy** | 一键部署（Vercel） | Stage 7 | 并行 |
| **Template** | 模板系统 | Foundation | 并行 |

---

## 📋 详细开发计划

### Week 1: 基础架构 + AI接入

#### Day 1-2: 项目初始化

**目标**: 搭建可运行的项目框架

**任务清单**:
- [ ] 创建Nuxt 3项目（含TypeScript、Pinia、Tailwind）
- [ ] 创建FastAPI项目结构
- [ ] 配置开发环境（热更新、代理）
- [ ] 创建基础目录结构

**Vibe Coding Prompt**:
```
创建一个Nuxt 3 + FastAPI项目，要求：
1. 前端：Nuxt 3 + TypeScript + Pinia + Tailwind CSS + Element Plus
2. 后端：FastAPI + Pydantic + SQLAlchemy(async)
3. 目录结构：apps/web(前端) + apps/server(后端)
4. 配置开发代理，前端/api请求转发到后端8000端口
5. 创建基础配置文件
```

#### Day 2-3: AI接入层

**目标**: 实现可切换的AI Provider，支持多模态（文本+图片）

**任务清单**:
- [ ] 设计AI Provider接口
- [ ] 实现OpenAI/Claude/自定义Provider
- [ ] **实现多模态AI支持（GPT-4o Vision图片分析）**（新增）
- [ ] 配置管理（BaseURL、API Key、Model）
- [ ] 前端设置界面

**Vibe Coding Prompt**:
```
实现AI接入层，要求：
1. 后端：抽象LLMProvider接口，支持OpenAI、Claude、Custom
2. 配置项：base_url, api_key, model, temperature
3. 前端：设置页面，可配置AI参数并测试连接
4. 实现/chat/completions兼容接口
5. 支持流式响应
6. 【新增】实现图片分析接口 analyze_image(image_base64, prompt)
   - 使用GPT-4o Vision或Claude 3等多模态模型
   - 支持上传Base64编码的图片
   - 返回图片分析结果
```

#### Day 3-5: 基础模块

**目标**: 项目管理和状态管理

**任务清单**:
- [ ] 项目CRUD API
- [ ] 项目状态管理（Pinia）
- [ ] 阶段状态管理
- [ ] 基础UI布局

**Vibe Coding Prompt**:
```
实现项目管理基础模块：
1. 后端API：POST/GET/PUT/DELETE /api/v1/projects
2. 数据模型：Project(id, name, description, status, current_stage, created_at)
3. 前端：项目列表页、创建项目弹窗
4. Pinia Store：useProjectStore
5. 布局：左侧导航 + 右侧内容区
```

**Week 1 完成标准**:
- ✅ `npm run dev` 和 `uvicorn main:app --reload` 正常运行
- ✅ 能创建/查看项目
- ✅ 能配置AI参数并测试连接
- ✅ **能调用多模态AI分析图片**（新增）

---

### Week 2: Stage 1-2（需求分析 + 技术栈选型）

#### Day 1-2: Stage 1 - 需求分析模块（支持文本+图片UI）

**目标**: 自然语言/图片UI → 结构化需求

**新增功能**: UI设计稿图片分析（快速方案）

**Vibe Coding Prompt**:
```
实现Stage 1 需求分析模块，支持两种输入方式：

后端：
1. POST /api/v1/stages/1/analyze
   Input: { 
     project_id: string,
     description?: string,           // 文本描述（可选）
     ui_image_base64?: string        // UI图片Base64（可选，新增）
   }
   Output: { 
     requirements: {
       project_type: "blog",
       pages: [{id: "home", name: "首页", type: "landing"}, ...],
       features: [{id: "f1", name: "文章发布", priority: "high"}, ...],
       style_guide: { 
         theme: "minimalist", 
         primary_color: "#3b82f6",
         // 如果上传了UI图片，包含以下提取的设计规范
         extracted_from_ui: {
           layout: { type: "single-column", sections: [...] },
           colors: { primary: "#xxx", background: "#xxx", text: "#xxx" },
           typography: { heading_size: "2rem", body_size: "1rem" },
           components: ["hero", "navbar", "card-grid"]
         }
       }
     }
   }

2. 新增图片分析功能（使用多模态AI）：
   - 如果提供了ui_image_base64，调用GPT-4o Vision分析
   - 提取：布局结构、颜色方案、字体样式、组件类型
   - 与文本描述合并（如有）

3. AI解析用户需求，提取关键信息
4. 保存阶段状态到数据库

前端：
1. 需求输入页面：
   - Tab切换：文本输入 / 图片上传
   - 文本输入：大文本框
   - 图片上传：拖拽上传区域，支持jpg/png

2. 图片分析结果展示（新增）：
   - 识别到的布局类型
   - 提取的颜色方案（色板展示）
   - 识别的组件列表
   - 可编辑/覆盖

3. 点击"分析"按钮，显示Loading状态
4. 分析结果用卡片展示：页面列表、功能列表、风格偏好
5. 支持编辑分析结果
6. "确认"后进入下一阶段
```

**图片分析AI提示词**:
```
分析这张UI设计稿图片，提取以下信息并以JSON格式返回：

1. 页面布局结构
   - 整体布局类型（单列/双列/网格）
   - 主要区域划分（Header/Main/Footer等）

2. 组件识别
   - 每个组件的类型（Button/Card/Input/Nav等）
   - 组件层级关系

3. 颜色方案
   - 主色调、背景色、文字颜色、强调色

4. 字体样式
   - 标题字体大小、正文字体大小

5. 间距系统
   - 页面边距、组件间距

输出JSON格式：
{
  "layout": { "type": "single-column", "sections": [...] },
  "components": ["hero", "navbar", "card-grid"],
  "colors": { "primary": "#xxx", "background": "#xxx" },
  "typography": { "heading_size": "2rem", "body_size": "1rem" }
}
```

#### Day 2-3: Stage 2 - 技术栈选型模块

**目标**: 智能推荐 + 双向匹配

**Vibe Coding Prompt**:
```
实现Stage 2 技术栈选型模块：

后端：
1. POST /api/v1/stages/2/recommend
   Input: { project_id, requirements }
   Output: {
     recommendation: {
       frontend: { framework: "vue", ui_library: "element-plus", css: "tailwind" },
       backend: { type: "serverless" },
       deployment: { platform: "vercel" }
     },
     alternatives: [...],
     reasoning: "推荐理由..."
   }
2. 根据项目类型推荐技术栈
3. 支持用户偏好覆盖

前端：
1. 技术栈推荐页面：
   - 顶部显示推荐方案（带⭐标记）
   - 显示推荐理由
   - 显示其他选项
2. 技术栈对比表格：
   - 维度：学习曲线、生态、性能、维护成本
3. 支持手动调整选择
4. "确认"后保存配置
```

#### Day 3-5: 阶段流程整合

**目标**: 阶段间流转 + 状态管理

**Vibe Coding Prompt**:
```
实现阶段流程整合：

1. 阶段导航组件：
   - 显示7个阶段进度条
   - 当前阶段高亮
   - 已完成阶段可点击回顾

2. 阶段状态管理：
   - Pinia Store: useStageStore
   - 每个阶段的状态：pending, processing, completed
   - 阶段数据持久化

3. 阶段间流转：
   - 当前阶段完成 → 自动进入下一阶段
   - 支持返回上一阶段修改
   - 支持跳转到任意已完成阶段

4. 页面布局：
   - 顶部：阶段进度条
   - 左侧：对话/输入区
   - 中间：代码/配置区
   - 右侧：预览区（后续阶段）
```

**Week 2 完成标准**:
- ✅ 输入"创建一个博客网站"能输出结构化需求
- ✅ **上传UI设计稿图片能提取设计规范**（新增）
- ✅ 能推荐技术栈并让用户选择确认
- ✅ 阶段间能正常流转

---

### Week 3: Stage 3-4（页面结构 + 组件布局）

#### Day 1-2: Stage 3 - 页面结构设计

**目标**: 生成页面路由和布局框架

**Vibe Coding Prompt**:
```
实现Stage 3 页面结构设计模块：

后端：
1. POST /api/v1/stages/3/design-structure
   Input: { project_id, requirements, tech_stack }
   Output: {
     pages: [
       {
         id: "home",
         route: "/",
         layout: "default",
         sections: [
           {id: "hero", type: "hero", order: 1},
           {id: "features", type: "features", order: 2}
         ]
       }
     ],
     layouts: [
       {id: "default", components: ["AppHeader", "AppFooter"]}
     ]
   }
2. 生成页面结构JSON
3. 生成路由配置

前端：
1. 页面结构可视化：
   - 树形结构展示页面层级
   - 每个页面显示包含的sections
2. 路由预览表格
3. 支持拖拽调整section顺序
4. 支持添加/删除页面
```

#### Day 2-4: Stage 4 - 组件选择与布局

**目标**: 为每个section选择合适的组件

**Vibe Coding Prompt**:
```
实现Stage 4 组件选择与布局模块：

后端：
1. POST /api/v1/stages/4/select-components
   Input: { project_id, page_structure }
   Output: {
     components: [
       {
         id: "hero-1",
         type: "HeroSection",
         page: "home",
         section: "hero",
         props: { title: "...", description: "..." },
         style: { padding: "4rem", textAlign: "center" }
       }
     ]
   }
2. 组件库定义（Vue组件映射）
3. AI推荐合适的组件

前端：
1. 组件选择界面：
   - 左侧：section列表
   - 中间：组件预览
   - 右侧：组件属性配置
2. 组件库面板：
   - 按类别分组：Layout、Content、Form、Data
   - 拖拽选择组件
3. 实时预览：
   - iframe渲染当前页面
   - 组件变更实时更新
```

**Week 3 完成标准**:
- ✅ 能生成页面结构树
- ✅ 能为每个section选择组件
- ✅ 能实时预览页面布局

---

### Week 4: Stage 5-7 + 预览部署

#### Day 1-2: Stage 5 - 样式生成

**目标**: 生成设计系统和组件样式

**Vibe Coding Prompt**:
```
实现Stage 5 样式生成模块：

后端：
1. POST /api/v1/stages/5/generate-styles
   Input: { project_id, components, style_guide }
   Output: {
     design_system: {
       colors: { primary: "#3b82f6", secondary: "#8b5cf6", ... },
       typography: { fontFamily: "Inter", fontSize: {...} },
       spacing: { xs: "0.25rem", sm: "0.5rem", ... }
     },
     component_styles: {
       "HeroSection": { background: "...", padding: "..." }
     }
   }
2. 生成Tailwind配置
3. 生成CSS变量

前端：
1. 设计系统预览：
   - 颜色板展示
   - 字体大小展示
   - 间距展示
2. 组件样式编辑器：
   - 可视化编辑样式属性
   - 实时预览效果
3. 导出Tailwind配置
```

#### Day 2-3: Stage 6-7 - 交互逻辑 + 部署配置

**目标**: 生成交互代码和部署配置

**Vibe Coding Prompt**:
```
实现Stage 6-7 交互逻辑和部署配置：

Stage 6 交互逻辑：
1. 生成组件交互代码：
   - state管理（ref/reactive）
   - 事件处理函数
   - 动画效果
2. 生成composables
3. 生成store（Pinia）

Stage 7 部署配置：
1. 生成nuxt.config.ts
2. 生成package.json
3. 生成vercel.json
4. 生成部署脚本

前端：
1. 代码编辑器（Monaco Editor）
2. 文件树展示生成的代码
3. 支持在线编辑代码
```

#### Day 3-5: 预览服务 + 一键部署

**目标**: 实时预览和一键部署

**Vibe Coding Prompt**:
```
实现预览服务和一键部署：

预览服务：
1. POST /api/v1/preview/generate
   - 根据当前阶段生成预览HTML
   - 返回预览URL
2. WebSocket实时推送代码变更
3. iframe预览渲染

一键部署：
1. POST /api/v1/deploy/vercel
   Input: { project_id, stage_id }
   Output: { deployment_url, status }
2. 调用Vercel API
3. 显示部署进度
4. 返回部署URL

前端：
1. 预览面板：
   - 设备切换（Desktop/Tablet/Mobile）
   - 刷新按钮
   - 在新窗口打开
2. 部署按钮：
   - 显示部署进度
   - 部署成功后显示URL
   - 一键复制URL
```

**Week 4 完成标准**:
- ✅ 能生成完整Vue组件代码
- ✅ 能实时预览页面效果
- ✅ 能一键部署到Vercel

---

### Week 5: 优化 + 模板 + 文档

#### Day 1-2: 人机协作优化

**目标**: 智能暂停、对话流程

**Vibe Coding Prompt**:
```
实现人机协作优化：

1. 智能暂停机制：
   - 技术栈选择时暂停，让用户决策
   - 检测到需求矛盾时暂停
   - 高风险操作时暂停

2. 对话流程：
   - AI建议 → 用户决策 → 确认执行
   - 显示AI思考过程
   - 支持追问"为什么"

3. 决策记录：
   - 记录每个关键决策
   - 支持撤销和重做
   - 决策历史时间线
```

#### Day 2-4: 模板系统

**目标**: 模板库和AI实例

**Vibe Coding Prompt**:
```
实现模板系统：

1. 模板分类：
   - 按用途：Landing、Blog、Dashboard、Ecommerce
   - 按风格：Minimalist、Modern、Creative

2. 模板数据结构：
   - template.json（元数据+参数定义）
   - 源码文件
   - 预览图

3. 模板应用：
   - 选择模板 → 填充参数 → 生成项目
   - 支持从模板开始创建

4. AI实例库：
   - 保存优秀生成案例
   - 基于标签检索
```

#### Day 4-5: 文档与测试

**目标**: 完善文档，修复Bug

**任务清单**:
- [ ] 编写使用文档
- [ ] 编写API文档
- [ ] 核心流程测试
- [ ] Bug修复
- [ ] 性能优化

**Week 5 完成标准**:
- ✅ 核心流程完整跑通
- ✅ 有3-5个可用模板
- ✅ 文档完整

---

## 🎭 Vibe Coding 工作流详解

### 什么是 Vibe Coding？

> Vibe Coding = 自然语言驱动 + AI生成 + 快速迭代 + 直觉验证

### 核心原则

1. **描述即代码** - 用自然语言描述需求，AI生成代码
2. **快速验证** - 立即看到效果，截图或录屏
3. **渐进细化** - 从粗糙到精细，逐步完善
4. **保持流畅** - 不纠结细节，保持开发节奏

### Vibe Coding 循环

```
┌─────────────────────────────────────────────────────────────┐
│                     Vibe Coding Loop                         │
├─────────────────────────────────────────────────────────────┤
│                                                              │
│   1. 描述 (Describe)                                         │
│      "创建一个需求分析页面，左侧输入框，右侧显示解析结果"      │
│                          │                                   │
│                          ▼                                   │
│   2. 生成 (Generate)                                         │
│      AI生成Vue组件 + API接口                                  │
│                          │                                   │
│                          ▼                                   │
│   3. 验证 (Validate)                                         │
│      立即预览效果，截图记录                                    │
│                          │                                   │
│                          ▼                                   │
│   4. 调整 (Adjust)                                           │
│      "输入框再宽一点，解析结果用卡片展示"                      │
│                          │                                   │
│                          ▼                                   │
│   5. 迭代 (Iterate)                                          │
│      重复2-4步，直到满意                                      │
│                          │                                   │
│                          ▼                                   │
│   6. 提交 (Commit)                                           │
│      保存到对应模块，写提交信息                                │
│                                                              │
└─────────────────────────────────────────────────────────────┘
```

### 每日节奏

| 时间 | 活动 | 说明 |
|------|------|------|
| 09:00-09:30 | 站会 | 回顾昨日，明确今日3个目标 |
| 09:30-12:00 | Vibe Session 1 | 专注开发，AI辅助编码 |
| 12:00-13:30 | 午休 | - |
| 13:30-17:30 | Vibe Session 2 | 专注开发，模块集成 |
| 17:30-18:00 | 复盘 | 今日成果，明日计划 |

### Vibe Coding 提示词模板

#### 模板1: 创建新模块

```
实现【模块名称】模块：

后端API：
1. POST /api/v1/xxx - 描述
   Input: { ... }
   Output: { ... }
2. GET /api/v1/xxx - 描述

前端页面：
1. 页面路径：/xxx
2. 布局描述：...
3. 交互逻辑：...

数据模型：
- XXX: { id, name, ... }

其他要求：
- 使用TypeScript
- 使用Composition API
- 添加错误处理
```

#### 模板2: 修改现有功能

```
修改【功能名称】：

当前问题：...
期望效果：...

修改范围：
1. 后端：...
2. 前端：...

参考示例：...
```

#### 模板3: Bug修复

```
修复Bug：【Bug描述】

复现步骤：
1. ...
2. ...

期望行为：...
实际行为：...

相关代码：...
```

---

## 📁 项目目录结构

```
ai-webgen/
├── apps/
│   ├── web/                          # Nuxt 3 前端
│   │   ├── components/               # Vue组件
│   │   │   ├── ui/                  # 基础UI（Button, Card等）
│   │   │   ├── layout/              # 布局组件
│   │   │   ├── stages/              # 各阶段组件
│   │   │   │   ├── Stage1Requirement.vue
│   │   │   │   ├── Stage2TechStack.vue
│   │   │   │   ├── Stage3Structure.vue
│   │   │   │   ├── Stage4Component.vue
│   │   │   │   ├── Stage5Style.vue
│   │   │   │   ├── Stage6Interaction.vue
│   │   │   │   └── Stage7Deploy.vue
│   │   │   ├── editor/              # 编辑器组件
│   │   │   ├── preview/             # 预览组件
│   │   │   └── common/              # 通用组件
│   │   ├── pages/                    # 页面路由
│   │   │   ├── index.vue            # 首页
│   │   │   ├── projects/
│   │   │   │   ├── index.vue        # 项目列表
│   │   │   │   └── [id]/
│   │   │   │       └── editor.vue   # 编辑器
│   │   │   └── settings.vue         # 设置
│   │   ├── layouts/                  # 布局
│   │   │   ├── default.vue          # 默认布局
│   │   │   └── editor.vue           # 编辑器布局
│   │   ├── composables/              # 组合式函数
│   │   │   ├── useAI.ts             # AI调用
│   │   │   ├── useProject.ts        # 项目管理
│   │   │   ├── useStage.ts          # 阶段管理
│   │   │   ├── usePreview.ts        # 预览管理
│   │   │   └── useDeploy.ts         # 部署管理
│   │   ├── stores/                   # Pinia状态
│   │   │   ├── project.ts           # 项目状态
│   │   │   ├── stage.ts             # 阶段状态
│   │   │   ├── settings.ts          # 设置状态
│   │   │   └── auth.ts              # 认证状态
│   │   ├── types/                    # TypeScript类型
│   │   │   ├── project.ts
│   │   │   ├── stage.ts
│   │   │   └── ai.ts
│   │   ├── utils/                    # 工具函数
│   │   └── nuxt.config.ts
│   │
│   └── server/                       # FastAPI 后端
│       ├── app/
│       │   ├── main.py              # 入口
│       │   ├── config.py            # 配置
│       │   ├── dependencies.py      # 依赖
│       │   └── middleware.py        # 中间件
│       ├── api/
│       │   └── v1/
│       │       ├── __init__.py
│       │       ├── projects.py      # 项目API
│       │       ├── stages.py        # 阶段API
│       │       │   ├── stage1.py    # 需求分析
│       │       │   ├── stage2.py    # 技术栈选型
│       │       │   ├── stage3.py    # 页面结构
│       │       │   ├── stage4.py    # 组件布局
│       │       │   ├── stage5.py    # 样式生成
│       │       │   ├── stage6.py    # 交互逻辑
│       │       │   └── stage7.py    # 部署配置
│       │       ├── ai.py            # AI Agent API
│       │       ├── templates.py     # 模板API
│       │       ├── deploy.py        # 部署API
│       │       └── preview.py       # 预览API
│       ├── core/
│       │   ├── ai_agent/            # AI Agent
│       │   │   ├── __init__.py
│       │   │   ├── llm.py           # LLM Provider
│       │   │   ├── agent.py         # Agent核心
│       │   │   ├── tools.py         # 工具调用
│       │   │   └── prompts.py       # 提示词
│       │   ├── stages/              # 阶段实现
│       │   ├── codegen/             # 代码生成
│       │   ├── templates/           # 模板系统
│       │   ├── preview/             # 预览服务
│       │   └── deploy/              # 部署服务
│       ├── models/                   # 数据模型
│       │   ├── project.py
│       │   ├── stage.py
│       │   └── user.py
│       ├── services/                 # 业务服务
│       └── utils/                    # 工具函数
│
├── templates/                        # 模板仓库
│   ├── vue/
│   │   ├── landing/
│   │   ├── blog/
│   │   └── dashboard/
│   └── ai-examples/                  # AI生成实例
│
├── docs/                             # 文档
│   ├── api.md
│   ├── architecture.md
│   └── user-guide.md
│
├── scripts/                          # 脚本
│   ├── setup.sh
│   └── dev.sh
│
├── docker-compose.yml
└── README.md
```

---

## 🚀 快速开始

### 环境要求

- Node.js 20+
- Python 3.11+
- Git

### 初始化命令

```bash
# 1. 克隆项目
git clone <repo-url>
cd ai-webgen

# 2. 安装前端依赖
cd apps/web
npm install

# 3. 安装后端依赖
cd ../server
python -m venv venv
source venv/bin/activate
pip install -r requirements.txt

# 4. 配置环境变量
cp .env.example .env
# 编辑 .env 文件

# 5. 启动开发服务器
# Terminal 1 - 后端
cd apps/server
uvicorn app.main:app --reload --port 8000

# Terminal 2 - 前端
cd apps/web
npm run dev

# 6. 访问 http://localhost:3000
```

---

## 📊 进度追踪

### 每日检查清单

- [ ] 今日3个目标明确
- [ ] 代码已提交（至少3次）
- [ ] 文档已更新
- [ ] 测试已通过
- [ ] 明日计划已制定

### 里程碑检查点

| 里程碑 | 检查项 | 状态 |
|--------|--------|------|
| M1 | 项目可运行（前后端正常启动） | ⬜ |
| M1 | 能配置AI参数 | ⬜ |
| M2 | 能创建项目 | ⬜ |
| M2 | 能解析需求（Stage 1） | ⬜ |
| M2 | 能选择技术栈（Stage 2） | ⬜ |
| M3 | 能生成页面结构（Stage 3） | ⬜ |
| M3 | 能选择组件（Stage 4） | ⬜ |
| M3 | 能实时预览 | ⬜ |
| M4 | 能生成样式（Stage 5） | ⬜ |
| M4 | 能生成交互（Stage 6） | ⬜ |
| M4 | 能配置部署（Stage 7） | ⬜ |
| M4 | 能一键部署 | ⬜ |
| M5 | 核心流程完整跑通 | ⬜ |
| M5 | 有3-5个可用模板 | ⬜ |
| M5 | 文档完整 | ⬜ |

---

*计划版本: v1.0*  
*制定日期: 2025年1月*
