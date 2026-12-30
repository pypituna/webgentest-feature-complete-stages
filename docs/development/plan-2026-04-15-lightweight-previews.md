# Plan: Stage 轻量级预览方案

> **计划日期**: 2026-04-15  
> **负责人**: AIWebGen Team  
> **目标**: 每个 Stage（3-6）的 AI 方案都附带轻量级 HTML 预览，用户无需懂技术即可"所见即所得"地选择方案。Stage 7 生成完整 Nuxt 3 代码。

---

## 核心思路

**方案 A（轻量 HTML 预览）**：
- AI 生成方案时，同步生成纯 HTML + Tailwind CDN 的预览文件
- 每个方案一个独立 HTML 文件（如 `preview-stage3-option-a.html`）
- 用户在方案卡片上点"预览"→ iframe 展示
- 不依赖 Nuxt 3 构建，即时可见
- Stage 6/7 再让 AI 生成完整 Nuxt 3 代码

---

## Stage 3: 页面骨架预览

**预览内容**: 线框图风格的页面骨架（灰色占位块 + 区块标注）

**HTML 结构**:
```html
<!-- Tailwind CDN + 骨架图 -->
<script src="https://cdn.tailwindcss.com"></script>
<div class="max-w-4xl mx-auto">
  <!-- Navbar 占位 -->
  <div class="h-16 bg-gray-200 rounded mb-4 flex items-center px-4">
    <span class="text-gray-400 text-sm">导航栏</span>
  </div>
  <!-- Hero Section 占位 -->
  <div class="h-64 bg-gray-100 rounded mb-4 flex items-center justify-center">
    <span class="text-gray-400">Hero 区域</span>
  </div>
  <!-- Features Section 占位 -->
  <div class="h-48 bg-gray-100 rounded mb-4 flex items-center justify-center">
    <span class="text-gray-400">特性展示</span>
  </div>
  <!-- Footer 占位 -->
  <div class="h-12 bg-gray-200 rounded flex items-center px-4">
    <span class="text-gray-400 text-sm">页脚</span>
  </div>
</div>
```

**AI Prompt 约束**:
- 输出 JSON 方案时，额外生成 `preview_html` 字段
- HTML 使用 Tailwind CDN 的 `h-*`, `bg-gray-*`, `rounded`, `flex` 等类
- 每个 Section 用不同灰度区分，标注 Section 名称

**后端变更**:
- `POST /3/generate`: 返回 `options[].preview_url`
- 在 workspace 写入 `preview-stage3-{option-id}.html`
- 新增 `GET /3/preview/{option-id}` 返回预览 URL

**前端变更**:
- 方案卡片增加 "预览" 按钮
- 点击后右侧 iframe 展示骨架预览
- 用户对比 2-3 个方案的布局差异

---

## Stage 4: 组件预览

**预览内容**: 带真实组件的页面（按钮/卡片/图片/文字，带占位内容）

**HTML 结构**:
```html
<script src="https://cdn.tailwindcss.com"></script>
<!-- Navbar -->
<nav class="h-16 bg-white shadow flex items-center px-8">
  <span class="font-bold text-lg">站点名称</span>
  <div class="ml-auto space-x-4">
    <a href="#" class="text-gray-600">首页</a>
    <a href="#" class="text-gray-600">关于</a>
  </div>
</nav>
<!-- Hero Section -->
<section class="py-16 text-center bg-blue-50">
  <h1 class="text-4xl font-bold mb-4">主标题占位</h1>
  <p class="text-gray-600 mb-6">副标题描述文字占位</p>
  <button class="bg-blue-600 text-white px-6 py-2 rounded">CTA按钮</button>
</section>
<!-- Features Section -->
<section class="py-12 px-8">
  <h2 class="text-2xl font-bold mb-8 text-center">特性标题</h2>
  <div class="grid grid-cols-3 gap-6">
    <div class="p-6 border rounded text-center">
      <div class="text-3xl mb-2">🚀</div>
      <h3 class="font-bold mb-1">特性1</h3>
      <p class="text-gray-500 text-sm">描述文字</p>
    </div>
    ...
  </div>
</section>
```

**AI Prompt 约束**:
- 根据方案中的组件类型（heading, text, button, card, image 等），生成对应的 HTML 元素
- 每个 Section 的 layout_template 对应不同的 HTML 结构（full-width, two-column, centered 等）
- 使用 Tailwind CDN 的实用类

**后端变更**:
- `POST /4/generate`: 返回 `options[].preview_html` 或写入文件返回 URL
- 在 workspace 写入 `preview-stage4-{option-id}.html`

**前端变更**:
- 方案卡片增加 "预览" 按钮
- 右侧 iframe 展示带组件的页面
- 用户看到真实组件效果（按钮、卡片、图标等）

---

## Stage 5: 样式预览

**预览内容**: 完整配色 + 字体 + 间距的页面

**HTML 结构**:
- 基于 Stage 4 的 HTML，注入全局样式
- 添加 CSS 变量定义：`--primary-color`, `--bg-color`, `--text-color` 等
- 字体通过 Google Fonts CDN 加载
- 所有颜色、圆角、间距使用方案中的值

**AI Prompt 约束**:
- 根据 `global_styles` 生成 `<style>` 标签
- 定义 CSS 变量，所有 HTML 元素通过变量引用颜色
- 字体通过 `@import url(...)` 加载

**后端变更**:
- `POST /5/generate`: 返回 `options[].preview_html`
- 在 workspace 写入 `preview-stage5-{option-id}.html`

**前端变更**:
- 方案卡片增加配色预览色块 + "预览" 按钮
- iframe 展示完整视觉效果的页面
- 用户直观对比 2-3 个配色方案

---

## Stage 6: 交互预览

**预览内容**: 带 CSS 动画和基础交互的页面

**HTML 结构**:
- 基于 Stage 5 的 HTML，注入交互效果
- `scroll_reveal`: 使用 IntersectionObserver + CSS `@keyframes fadeInUp`
- `hover_scale`: CSS `:hover { transform: scale(1.05) }`
- `hover_color`: CSS `:hover { color: var(--primary) }`
- `click_scroll_to`: JS `document.querySelector().scrollIntoView({behavior: 'smooth'})`

**AI Prompt 约束**:
- 根据交互类型生成对应的 CSS `@keyframes` 和 JS 逻辑
- 使用 Tailwind CDN + 自定义 CSS
- 所有动画使用 CSS transitions/animations，不依赖第三方库

**后端变更**:
- `POST /6/generate`: 返回 `options[].preview_html`
- 在 workspace 写入 `preview-stage6-{option-id}.html`

**前端变更**:
- 方案卡片增加 "预览" 按钮
- iframe 展示带交互动画的页面
- 用户可以直接体验悬停、滚动、点击效果

---

## Stage 7: 完整 Nuxt 3 代码

**预览内容**: 真实 Nuxt 3 项目（通过 CodeAgent 生成）

**实现**:
- 已完成的 CodeAgent 工具链
- AI 调用 `write_file` 直接写 `.vue` 文件
- 调用 `run_terminal` 执行 `npm install` + `npx nuxi generate`
- 本地预览服务器 serve `dist/` 目录
- iframe 展示完整网站

---

## 后端统一变更

### 1. 预览文件写入

```python
# app/core/preview_html.py
def generate_preview_html(stage: int, option_data: dict) -> str:
    """根据 Stage 类型和方案数据生成轻量 HTML 预览"""
    if stage == 3:
        return _gen_stage3_skeleton(option_data)
    elif stage == 4:
        return _gen_stage4_components(option_data)
    elif stage == 5:
        return _gen_stage5_styled(option_data)
    elif stage == 6:
        return _gen_stage6_interactive(option_data)
    else:
        return ""

def save_preview_file(project_id: str, filename: str, html: str) -> str:
    """保存预览 HTML 到 workspace，返回 URL"""
    ...
```

### 2. 新增预览端点

```python
@router.get("/{stage_num}/preview/{option_id}")
async def get_preview(project_id: str, stage_num: int, option_id: str):
    """返回预览文件的 URL"""
    ...
```

### 3. 修改生成端点

每个 Stage 的 `/generate` 返回时，附加 `preview_url` 到每个 option。

---

## 前端统一变更

### 方案卡片模板

```html
<div v-for="opt in options" :key="opt.id" class="card">
  <h4>{{ opt.name }}</h4>
  <p>{{ opt.description }}</p>
  <div class="flex gap-2">
    <el-button @click="previewOption(opt.id)">预览</el-button>
    <el-button type="primary" @click="selectOption(opt.id)">选择此方案</el-button>
  </div>
</div>
```

### 预览 iframe

```html
<iframe v-if="previewUrl" :src="previewUrl" class="w-full h-[500px] border rounded" />
```

---

## 实施顺序

1. **后端基础**: 创建 `app/core/preview_html.py`，实现 4 个 HTML 生成函数
2. **Stage 3**: 骨架预览（最快验证架构）
3. **Stage 4**: 组件预览
4. **Stage 5**: 样式预览
5. **Stage 6**: 交互预览
6. **Stage 7**: 已有 CodeAgent，无需改动

---

## 风险与应对

| 风险 | 应对 |
|------|------|
| Tailwind CDN 加载失败 | 降级到内联 CSS 样式 |
| HTML 生成过长 | 限制 preview_html 在 8KB 以内 |
| iframe 跨域问题 | 同域 serve（后端直接返回 HTML） |
| 预览与最终代码不一致 | 预览只是示意，最终代码由 Stage 7 生成 |

---

## 下一步动作

1. 创建 `app/core/preview_html.py`
2. 改造 Stage 3 后端，生成骨架 HTML 预览
3. 改造 Stage 3 前端，方案卡片增加预览按钮
4. 提交推送
5. 依次改造 Stage 4/5/6
