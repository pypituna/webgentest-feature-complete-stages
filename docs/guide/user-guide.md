# AIWebGen 用户使用指南

> AIWebGen 是一个 AI 驱动的网站生成器，将开发过程拆解为 7 个核心阶段，全程人机协作，交付真正可维护的前端源码。

---

## 目录

- [0. 系统架构](#0-系统架构)
- [1. 注册与登录](#1-注册与登录)
- [2. AI 模型配置](#2-ai-模型配置)
- [3. 项目列表](#3-项目列表)
- [4. 示例项目一：程序员日记（Astro 静态博客）](#4-示例项目一程序员日记astro-静态博客)
- [5. 示例项目二：电商网站测试（Nuxt 全栈动态）](#5-示例项目二电商网站测试nuxt-全栈动态)
- [6. 示例项目三：上海大学通信学院（Nuxt 静态）](#6-示例项目三上海大学通信学院nuxt-静态)
- [7. Stage 7 部署配置详解](#7-stage-7-部署配置详解)

---

## 0. 系统架构

AIWebGen 采用前后端分离架构，前端基于 Nuxt 3，后端基于 FastAPI，数据库使用 SQLite。

![系统架构](images/architecture.png)

### 架构说明

- **用户浏览器**：Nuxt 3 前端，包含首页/登录（`index.vue`）、项目列表（`projects/index.vue`）、Stage 编辑器（`editor.vue`，核心页面）
- **通信协议**：HTTP / SSE Chat，前后端实时流式通信
- **FastAPI 后端（port 8000）**：
  - API 路由层 — Auth/JWT、Projects CRUD、`stages.py`、`stages_generate_async`
  - 异步任务层 — `tasks.py` 任务管理器、Agent 层（stage_agent + code_agent）、Core 工具层（builder · preview · git）
  - 核心工具 — `builder.py`（构建路由）、`preview.py`（预览服务器）、`file_tool.py`（文件操作/工作区）、`workspace.py`（目录隔离/build_dir）
- **数据层**：SQLAlchemy async ORM → SQLite（`aiwebgen.db`），包含 projects、stage_states、users、tasks 四张表

---

## 1. 注册与登录

### 首页

AIWebGen 首页展示了产品的核心理念和 7 阶段工作流介绍。右侧为登录卡片。

![首页](images/01-homepage.png)

### 注册

点击"注册新账号"进入注册页面，填写用户名、密码、邮箱等信息即可创建账号。

![注册页面](images/02-register.png)

### 登录

使用已注册的账号登录。支持"30天免登录"选项。

![登录页面](images/01-homepage.png)

---

## 2. AI 模型配置

登录后进入设置页面，配置 AI 模型相关参数：

- **API 供应商**：选择 OpenAI、Kimi、DashScope 等
- **API Key**：输入对应的 API 密钥
- **模型选择**：选择合适的模型版本
- **测试连接**：验证配置是否正确

![AI 模型配置](images/03-ai-settings.png)

---

## 3. 项目列表

登录成功后进入项目列表页面，展示用户创建的所有项目。可创建新项目或删除已有项目。底部提供热门模板快速开始。

![项目列表](images/13-projects-list.png)

---

## 4. 示例项目一：程序员日记（Astro 静态博客）

这是一个基于 **Astro 4** 的纯静态个人技术博客项目。

### Stage 1：需求分析

通过聊天与 AI 对话明确网站需求，右侧面板自动提取业务信息并生成结构化分析结果。

![需求分析](images/04-programmer-s1.png)

### Stage 2：技术栈选型

AI 根据需求推荐技术方案，用户可在多个方案中选择。

![技术栈选型](images/05-programmer-s2.png)

### Stage 3：页面结构

设计页面路由和布局，AI 生成站点地图和页面层级结构。

![页面结构](images/06-programmer-s3.png)

### Stage 4：组件选择

为每个页面选择合适的组件和布局模板。

![组件选择](images/07-programmer-s4.png)

### Stage 5：样式生成

AI 自动生成配色方案和 Tailwind 配置。

![样式生成](images/08-programmer-s5.png)

### Stage 6：交互逻辑

设计动画效果和交互事件（Astro 静态站点可设计交互效果，无需状态管理）。

![交互逻辑](images/09-programmer-s6.png)

### Stage 7：部署配置

生成完整代码工程，支持本地预览与云端部署。

![部署配置](images/10-programmer-s7.png)

#### 推送仓库

![推送仓库](images/11-programmer-s7-push.png)

#### 云端部署

![云端部署](images/12-programmer-s7-deploy.png)

---

## 5. 示例项目二：电商网站测试（Nuxt 全栈动态）

这是一个基于 **Nuxt 3 + Prisma + SQLite** 的全栈电商项目，包含后端 API 和数据库。

### Stage 1：需求分析

![需求分析](images/14-ecshop-s1.png)

### Stage 2：技术栈选型

AI 推荐了 Nuxt + Prisma + SQLite 全栈方案（已选）、Nuxt 纯前端静态方案、Astro 静态站点方案。

![技术栈选型](images/15-ecshop-s2.png)

### Stage 3：页面结构

经典电商布局方案，包含首页、商品列表页、商品详情页、购物车页、订单列表页等。

![页面结构](images/16-ecshop-s3.png)

### Stage 4：组件选择

为电商场景选择合适的组件，如 AddToCart、AuthForm、CartItemCard 等。

![组件选择](images/17-ecshop-s4.png)

### Stage 5：样式生成

AI 推荐活力橙（#FF6A00）作为主色，适合电商高转化场景。

![样式生成](images/18-ecshop-s5.png)

### Stage 6：交互逻辑

采用标准架构：Pinia 状态管理、API 请求封装、路由守卫、表单验证等。

![交互逻辑](images/19-ecshop-s6.png)

### Stage 7：部署配置

代码已生成，支持构建、预览、本地修改。

![部署配置](images/20-ecshop-s7.png)

#### 推送仓库

![推送仓库](images/21-ecshop-s7-push.png)

#### 云端部署

![云端部署](images/22-ecshop-s7-deploy.png)

---

## 6. 示例项目三：上海大学通信学院（Nuxt 静态）

这是一个基于 **Nuxt 3 纯前端静态方案**的高校官网复刻项目。

### Stage 1：需求分析

复刻上海大学通信与信息工程学院官方网站，包含学院概览、新闻动态、学术讲座、师资队伍等模块。

![需求分析](images/23-shu-s1.png)

### Stage 2：技术栈选型

选择 Nuxt 纯前端静态方案（SSG），无需后端服务。

![技术栈选型](images/24-shu-s2.png)

### Stage 3：页面结构

传统学术门户型布局，包含 9 个核心页面：首页、学院概况、师资队伍、本科生教育、研究生教育、科学研究、学生工作、新闻通知、联系我们。

![页面结构](images/25-shu-s3.png)

### Stage 4：组件选择

学术场景组件：ActivityCards（活动卡片）、ArticleCardGrid（文章卡片网格）等。

![组件选择](images/26-shu-s4.png)

### Stage 5：样式生成

AI 推荐深海青（#0E4D64）为主色，沉稳权威，暗合通信科技意象。

![样式生成](images/27-shu-s5.png)

### Stage 6：交互逻辑

轻量效果方案，包含滚动导航高亮、平滑滚动、响应式布局、图片懒加载等。

![交互逻辑](images/28-shu-s6.png)

### Stage 7：部署配置

![部署配置](images/29-shu-s7.png)

#### 推送仓库

![推送仓库](images/30-shu-s7-push.png)

#### 云端部署

![云端部署](images/31-shu-s7-deploy.png)

---

## 7. Stage 7 部署配置详解

Stage 7 是整个流程的最后一步，负责将前面所有阶段的配置转换为可部署的代码工程。

### 功能模块

1. **AI 重新生成代码**：基于当前所有阶段的配置，重新生成完整的项目代码
2. **构建项目**：执行技术栈对应的构建命令（`nuxi generate` 静态 / `nuxi build` 全栈）
3. **启动预览**：在本地启动预览服务器，查看生成效果
4. **本地修改**：通过聊天与 AI 对话，对生成的代码进行增量修改

### 状态指示

- **代码生成**：绿色"已生成"表示 AI 已完成代码编写
- **本地构建**：绿色"已构建"表示项目已成功编译
- **预览状态**：绿色"运行中"或灰色"未启动"表示预览服务器状态

### 推送与部署

- **推送仓库**：将生成的代码推送到 Gitee/GitHub 远程仓库
- **云端部署**：支持 Vercel、EdgeOne Pages、Gitee Pages 等多种部署方式
- **项目下载**：打包下载完整项目（不含 node_modules）

---

*文档版本：v1.0 | 更新日期：2026-04-23*
