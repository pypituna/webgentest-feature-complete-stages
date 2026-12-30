# 上海大学通信与信息工程学院官网复刻 - AIWebGen 各阶段提示词指南

> **项目名称**: 上海大学通信与信息工程学院官网 (SCIE Website)  
> **案例定位**: AIWebGen 中间复杂度演示项目 (Nuxt 3 静态网站)  
> **目标**: 复刻学院官网核心功能，展示 AIWebGen 处理多栏目内容管理型网站的能力  
> **最后更新**: 2026-04-22

---

## 📖 使用说明

1. 本文档包含 Stage 1 到 Stage 7 的完整提示词。
2. 每个 Stage 的提示词已针对 AIWebGen 的 LLM 工具调用循环优化。
3. **操作方式**: 在 AIWebGen 编辑器对应阶段，将提示词粘贴到输入框，点击"生成"。
4. **预期行为**: AI 会通过 `write_file` 工具将结构化数据写入工作区，后端自动解析并存储到数据库。

---

## Stage 1: 需求分析

**目标**: 将学院官网的结构和功能转化为 AIWebGen 可理解的结构化需求 JSON。

### 📝 提示词

```
请分析上海大学通信与信息工程学院官网（https://scie.shu.edu.cn/）的结构和功能，输出符合以下格式的 JSON 需求文档，并写入文件 stage1_requirement.json。

该网站是一个典型的高校学院内容管理型网站，主要特点如下：

【核心导航结构】
- 学院概况：学院简介、历史沿革、组织架构、联系方式
- 机构设置：行政机构、科研机构、教学机构
- 师资队伍：教授、副教授、讲师、博士后、人才计划
- 人才培养：本科生教育、研究生教育、继续教育、教学成果
- 科学研究：科研平台、科研项目、科研成果、学术交流
- 学生工作：党团建设、奖助贷勤、心理健康、就业指导
- 招生就业：本科生招生、研究生招生、就业信息、校企合作
- 党建工作：党建动态、理论学习、组织建设、党风廉政

【首页内容模块】
1. 顶部轮播图：展示学院重要活动、校园风景（3-5 张）
2. 新闻动态区：分"学院新闻"、"通知公告"、"学术活动"三个 Tab，每个 Tab 显示 5 条最新列表
3. 专题入口区：图文链接展示重点专题（如党建工作、招生信息、科研动态等）
4. 快速链接区：常用入口（教务系统、图书馆、校友之家等）

【典型页面类型】
1. 新闻列表页：左侧分类导航树，右侧文章列表（标题+日期+摘要），带分页
2. 新闻详情页：面包屑导航、标题、发布时间/来源、富文本正文、上一篇/下一篇
3. 师资列表页：教师卡片网格（照片+姓名+职称+研究方向），支持按系所筛选
4. 下载中心：文件列表（文件名、发布日期、文件大小、下载按钮）

【设计风格要求】
- 高校官网标准风格，严谨、大气、学术感
- 主色调：深蓝色（代表科技与学术）+ 白色背景 + 灰色辅助
- 字体：清晰易读的无衬线字体，标题可适当加粗
- 布局：响应式设计，适配桌面端和移动端

请输出 JSON 并写入文件，确保包含 project_type, pages[], features[], style_guide 字段。
```

### ✅ 预期输出
文件: `stage1_requirement.json`
```json
{
  "project_type": "academic_cms",
  "pages": [
    {"id": "home", "name": "首页", "type": "landing"},
    {"id": "news_list", "name": "新闻列表", "type": "list"},
    {"id": "news_detail", "name": "新闻详情", "type": "detail"},
    {"id": "faculty_list", "name": "师资队伍", "type": "grid"},
    {"id": "download_center", "name": "下载中心", "type": "list"}
  ],
  "features": [
    {"id": "f1", "name": "轮播图展示", "priority": "high"},
    {"id": "f2", "name": "新闻 Tab 切换", "priority": "high"},
    {"id": "f3", "name": "树形分类导航", "priority": "medium"},
    {"id": "f4", "name": "响应式布局", "priority": "high"}
  ],
  "style_guide": {
    "theme": "academic_professional",
    "primary_color": "#1e3a8a",
    "typography": "modern_sans",
    "layout": "multi_column"
  }
}
```

---

## Stage 2: 技术栈选型

**目标**: 为学院官网推荐最合适的技术栈方案。

### 📝 提示词

```
基于 Stage 1 的需求分析（高校学院内容管理型网站），请推荐 3 套技术栈方案，并写入文件 stage2_techstack.json。

该网站特点：
- 内容以文章、通知、师资介绍为主，更新频率中等（每周几次）
- 不需要复杂的用户交互或实时数据（无购物车、无支付）
- 需要良好的 SEO（搜索引擎收录学院新闻和师资信息）
- 静态生成即可满足性能需求，无需服务端渲染

请为每套方案提供：
1. 前端框架（固定 Vue 3 + Nuxt 3）
2. UI 组件库
3. CSS 框架
4. 内容管理方式
5. 部署平台
6. 推荐理由和适用场景

JSON 格式：
{
  "recommendations": [
    {
      "id": "opt-1",
      "name": "方案名称",
      "frontend": { "framework": "vue3", "ui_library": "...", "css_framework": "..." },
      "content_management": "...",
      "deployment": { "platform": "...", "type": "ssg" },
      "reasoning": "..."
    }
  ]
}
```

### ✅ 预期输出
文件: `stage2_techstack.json`
- **opt-1**: Nuxt 3 + Element Plus + Tailwind + Nuxt Content (推荐，适合内容管理)
- **opt-2**: Nuxt 3 + Naive UI + UnoCSS + JSON 数据 (轻量，快速开发)
- **opt-3**: Nuxt 3 + PrimeVue + Tailwind + Markdown (灵活，易扩展)

---

## Stage 3: 页面结构

**目标**: 生成网站的页面路由结构和每个页面的 Section 布局方案。

### 📝 提示词

```
基于前面的需求和选定的技术栈，请为上海大学通信与信息工程学院官网设计页面结构和路由方案。请生成 3 套不同的页面布局方案，每套方案包含所有页面的路由和 Section 列表。

核心页面必须包含：
1. 首页 (home)：轮播图、新闻 Tabs、专题入口、快速链接
2. 新闻列表页 (news)：左侧分类树、右侧文章列表、分页
3. 新闻详情页 (news/[id])：面包屑、正文、上下篇导航
4. 师资列表页 (faculty)：筛选栏、教师卡片网格
5. 通用内容页 (page/[slug])：适用于学院概况、机构设置等静态页面

每套方案应在以下方面有所区别：
- 首页布局风格（宽幅/分栏/杂志式）
- 导航展示方式（顶部水平/左侧垂直/混合）
- 内容密度（宽松留白/紧凑信息）

请读取前面的 stage1_requirement.json 和 stage2_techstack.json，输出 JSON 并写入 stage3_page_structure.json。

JSON 格式：
{
  "options": [
    {
      "id": "opt-1",
      "name": "方案名称",
      "description": "方案描述",
      "pages": [
        {
          "route": "/",
          "name": "首页",
          "sections": [
            {"id": "hero", "type": "carousel", "title": "学院风采"},
            {"id": "news_tabs", "type": "tabs", "title": "新闻动态"},
            ...
          ]
        }
      ]
    }
  ]
}

注意：必须生成 3 套方案 (opt-1, opt-2, opt-3)，每套至少包含 4 个页面。
```

---

## Stage 4: 组件选择与布局

**目标**: 为每个页面的每个 Section 生成具体的组件配置和样式选项。

### 📝 提示词

```
现在需要为学院官网的每个 Section 生成具体的组件配置。请读取 stage3_page_structure.json，为每个页面中的每个 Section 生成 3 套不同的组件实现方案。

重点 Section 包括：
1. 轮播图组件 (carousel)：图片切换、指示器、自动播放
2. 新闻 Tab 组件 (news_tabs)：Tab 切换、列表项（标题+日期）、加载状态
3. 分类树组件 (category_tree)：展开/折叠、选中高亮、层级缩进
4. 文章列表组件 (article_list)：卡片式/列表式切换、分页器
5. 教师卡片组件 (faculty_card)：头像、姓名、职称、研究方向、链接
6. 面包屑组件 (breadcrumb)：层级导航、分隔符、当前页高亮

每套方案应在以下方面有所区别：
- 组件尺寸（大/中/小）
- 视觉风格（扁平/微立体/线框）
- 交互细节（悬停效果、过渡动画）

请输出 JSON 并写入 stage4_components.json。

JSON 格式：
{
  "sections": [
    {
      "section_id": "hero",
      "page": "home",
      "options": [
        {
          "id": "opt-1",
          "name": "宽幅全屏轮播",
          "config": { "height": "600px", "autoplay": true, "show_indicators": true },
          "style_preview": "..."
        }
      ]
    }
  ]
}

注意：必须为每个 Section 生成 3 套选项 (opt-1, opt-2, opt-3)。
```

---

## Stage 5: 样式生成

**目标**: 生成全局配色方案和组件样式配置。

### 📝 提示词

```
基于前面选定的页面结构和组件方案，请为学院官网生成 3 套全局配色和样式方案。

网站基调：高校学院官网，需要体现严谨、学术、专业的形象，同时不失现代感。

每套方案需包含：
1. 主色调（Primary Color）：建议深蓝色系
2. 辅助色（Secondary Color）：用于按钮、链接、强调
3. 背景色（Background）：页面背景、卡片背景
4. 文字色（Text Colors）：标题、正文、次要文字
5. 边框与分割线
6. 阴影与圆角
7. 字体家族与大小层级

请读取 stage4_components.json，输出 JSON 并写入 stage5_styles.json。

JSON 格式：
{
  "options": [
    {
      "id": "opt-1",
      "name": "深邃学术蓝",
      "theme": "academic_blue",
      "colors": {
        "primary": "#1e3a8a",
        "secondary": "#3b82f6",
        "background": "#ffffff",
        "surface": "#f8fafc",
        "text_primary": "#0f172a",
        "text_secondary": "#64748b"
      },
      "typography": {
        "font_family": "Inter, system-ui, sans-serif",
        "h1": "2.5rem / 700",
        "h2": "2rem / 600",
        "body": "1rem / 400"
      },
      "spacing": { "container_max": "1280px", "gap": "24px" },
      "border_radius": { "sm": "4px", "md": "8px", "lg": "12px" }
    }
  ]
}

注意：必须生成 3 套方案 (opt-1, opt-2, opt-3)。
```

---

## Stage 6: 交互逻辑

**目标**: 生成网站的交互行为和动效方案。

### 📝 提示词

```
基于前面的设计，请为学院官网生成 3 套交互逻辑和动效方案。

该网站是内容展示型网站，交互应以清晰、流畅、不干扰阅读为原则。

需要覆盖的交互场景：
1. 轮播图：自动播放、手动切换、指示器点击、悬停暂停
2. 新闻 Tabs：点击切换、内容淡入、加载状态
3. 分类树：展开/折叠动画、选中高亮、平滑滚动
4. 文章列表：悬停卡片上浮效果、分页切换平滑过渡
5. 导航菜单：移动端汉堡菜单展开/收起、子菜单下拉
6. 页面跳转：路由切换过渡动画（可选）

每套方案应在以下方面有所区别：
- 动画时长（快速 200ms / 标准 300ms / 舒缓 500ms）
- 缓动函数（ease-out / ease-in-out / spring）
- 交互反馈强度（微妙 / 明显 / 丰富）

请读取 stage5_styles.json，输出 JSON 并写入 stage6_interactions.json。

JSON 格式：
{
  "options": [
    {
      "id": "opt-1",
      "name": "简洁高效",
      "description": "快速响应、微妙反馈、适合学术阅读",
      "interactions": [
        {
          "component": "carousel",
          "behavior": "auto_play",
          "config": { "interval": 5000, "transition": "fade", "duration": 300 }
        }
      ],
      "global": {
        "hover_effect": "subtle_lift",
        "page_transition": "none",
        "loading_indicator": "spinner"
      }
    }
  ]
}

注意：必须生成 3 套方案 (opt-1, opt-2, opt-3)。
```

---

## Stage 7: 代码生成与部署

**目标**: 汇总前面所有阶段的配置，生成完整的 Nuxt 3 项目代码，并进行构建和预览。

### 📝 提示词

```
现在进入最后阶段：将前面所有阶段的配置转换为可运行的 Nuxt 3 静态网站项目。

项目要求：
1. 基于 Nuxt 3 + Vue 3 + Tailwind CSS
2. 使用静态生成模式 (nuxt generate)
3. 实现首页、新闻列表、新闻详情、师资列表、通用内容页
4. 模拟数据使用 JSON 文件放在 `data/` 目录
5. 路由结构：
   - `/` → 首页
   - `/news` → 新闻列表（支持分类筛选、分页）
   - `/news/[id]` → 新闻详情
   - `/faculty` → 师资列表（支持按系所筛选）
   - `/about` → 学院概况（示例通用内容页）
6. 组件复用：Header (含导航)、Footer、新闻卡片、教师卡片、轮播图
7. 响应式设计：桌面端和移动端适配

请执行以下步骤：
1. 读取前面的 stage1-stage6 JSON 配置
2. 创建 Nuxt 3 项目结构
3. 编写所有页面和组件代码
4. 创建模拟数据 (data/news.json, data/faculty.json 等)
5. 配置 tailwind.config.js 使用选定的样式方案
6. 添加交互逻辑（轮播、Tab 切换、筛选等）
7. 写入 design-context.md 记录项目配置
8. 更新 package.json 和 nuxt.config.ts

注意：这是一个完整的项目，请确保所有文件都正确写入工作区。
```

### 后续操作（用户手动点击）
1. **构建项目**: 点击"构建项目"按钮 → 执行 `npx nuxi generate`
2. **启动预览**: 点击"启动预览" → 访问生成的静态站点
3. **推送仓库**: 点击"推送仓库" → 输入 Gitee/GitHub Token 和仓库地址 → 推送
4. **云端部署**: 点击"云端部署" → 查看 GitOps 指南和平台推荐

---

## ⚠️ 重要注意事项

### 1. 提示词输入顺序
必须按照 Stage 1 → Stage 2 → ... → Stage 7 的顺序执行，每个阶段依赖前置阶段的输出。

### 2. 数据文件格式
AI 必须将 JSON 输出**写入文件**（通过 `write_file` 工具），而不是直接在聊天框返回文本。这是 AIWebGen 解析数据的唯一方式。

### 3. 方案 ID 规范
所有阶段必须使用 `opt-1`, `opt-2`, `opt-3` 作为方案 ID，前端据此渲染选择卡片。

### 4. 如果 AI 生成失败
- **JSON 解析错误**: 提示 AI "请将 JSON 写入文件，不要使用 markdown fence 包裹"
- **缺少字段**: 提示 AI "JSON 必须包含 id 字段，格式为 opt-{n}"
- **工具调用循环卡住**: 检查 Agent 日志，可能需要调整 `max_iterations`

### 5. 阶段确认与下一步
- 每个阶段生成完成后，点击"确认"标记完成
- 点击"下一步"进入后续阶段
- 可在任意阶段点击"AI 重新生成"获取新方案

---

## 📊 项目预期效果

完成所有 7 个阶段后，你将得到一个：
- ✅ 完整可运行的 Nuxt 3 静态网站
- ✅ 包含轮播、Tab 切换、分类导航、分页等核心功能
- ✅ 响应式设计，支持桌面和移动端
- ✅ 可通过局域网 IP 访问预览
- ✅ 可一键推送至 Gitee/GitHub 仓库
- ✅ 支持 Vercel/EdgeOne 等云端部署

这个案例将完美展示 AIWebGen 处理**多栏目内容管理型网站**的能力，填补博客（简单）和电商（复杂）之间的案例空白。
