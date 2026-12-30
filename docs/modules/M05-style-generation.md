# M05 - 样式生成模块 (Stage 5)

> **文档编号**: M05  
> **模块名称**: 样式生成  
> **创建时间**: 2026-04-14  
> **状态**: 已完成（Stage Agent 架构）
> **最近更新**: 2026-04-15 — 重构为通用 Stage Agent 调度器

---

## 功能概述

本模块负责 AIWebGen 项目第五阶段（Stage 5）的样式生成工作。核心目标是**基于 Stage 1 的风格偏好和 Stage 4 的组件配置，通过 AI 生成全局主题样式和每个 Section/组件的具体样式，并提供可视化编辑能力**。

主要功能包括：
- AI 自动生成全局样式（颜色、字体、间距、圆角）
- AI 自动生成每个 Section 的 Tailwind classes 和 inline styles
- AI 自动生成每个组件的 Tailwind classes 和 inline styles
- 左侧页面列表切换、右侧样式编辑区
- 全局样式颜色选择器 + 字体/字号/圆角输入
- Section 和组件级别的 classes/styles JSON 编辑
- 手动保存编辑后的样式配置

---

## 技术方案

### 1. 后端 API 设计

| 端点 | 方法 | 功能 |
|------|------|------|
| `/api/v1/projects/{id}/stages/5` | GET | 获取 Stage 5 样式配置（无数据时从 Stage 4 初始化） |
| `/api/v1/projects/{id}/stages/5/generate` | POST | 基于 Stage 1 style_guide + Stage 4 调用 AI 生成样式 |
| `/api/v1/projects/{id}/stages/5/save` | POST | 保存用户编辑后的样式配置 |

#### Pydantic Schemas

```python
class GlobalStyles(BaseModel):
    primary_color: str = "#3b82f6"
    secondary_color: str = "#64748b"
    background_color: str = "#ffffff"
    text_color: str = "#1f2937"
    heading_color: str = "#111827"
    font_family: str = "Inter, system-ui, sans-serif"
    heading_font_family: str = "Inter, system-ui, sans-serif"
    base_font_size: str = "16px"
    border_radius: str = "8px"
    section_padding_y: str = "80px"


class ComponentStyleItem(BaseModel):
    id: str
    classes: str = ""
    styles: dict = {}


class SectionStyleItem(BaseModel):
    id: str
    classes: str = ""
    styles: dict = {}
    components: List[ComponentStyleItem] = []


class PageStyleItem(BaseModel):
    id: str
    sections: List[SectionStyleItem]


class Stage5Structure(BaseModel):
    global_styles: GlobalStyles
    pages: List[PageStyleItem]
```

### 2. AI Prompt 策略

**Stage 5 生成任务**

AI 根据项目类型和组件结构动态生成配色方案：

- 输入：Stage 1 的 `project_type` + `business_info.site_name` + Stage 4 组件结构
- 输出：`stage5_styles.json` — 包含 `options` 列表，每个 option 包含 `global_styles`
- 每个方案生成预览 HTML：`preview-stage5-opt-{1|2|3}.html`
- AI 必须使用 `write_file` 工具写入 JSON 和 HTML 文件
- 配色要符合项目类型调性（电商/博客/企业站等）

**Prompt 示例**（`stages_generate_async.py`）：
```python
system_prompt = f"""你是前端样式设计专家。
任务：为{project_type}项目「{site_name}」生成 3 种差异化的配色方案。

项目组件结构：{components_json}

输出要求：
1. 写入 stage5_styles.json，每个方案包含 global_styles
2. 生成预览 HTML：preview-stage5-opt-1/2/3.html
3. 配色符合{project_type}项目调性
"""
```

### 3. 预览架构

- AI 生成的 `preview-stage5-opt-*.html` 保存在 workspace 目录
- 每个方案的 `preview_file` 字段指向对应的 HTML 文件
- 回退逻辑：若 AI 未生成预览文件，使用硬编码 fallback（中性配色）

### 4. 前端交互设计

Stage 5 区域采用**左右分栏布局**：
- **左侧 `w-56`**：页面列表（与 Stage 4 一致）
- **右侧自适应**：样式编辑区
  - 页面标题栏 + "AI 生成样式" 按钮
  - **全局样式卡片**：
    - 颜色选择器（主色、背景色、文字色、标题色）
    - 字体输入框
    - 基础字号、圆角输入框
  - **Section 样式卡片**：
    - Section ID 标题
    - `classes` 输入框（Tailwind classes）
    - `styles` JSON 输入框
    - 组件样式子列表（每个组件一行：id + classes + styles JSON）
- **底部操作栏**：保存样式配置、确认并进入下一阶段

### 5. 数据持久化

- 使用 `StageState` 模型存储 Stage 5 数据
- `output_data` 存储 `global_styles` 和 `pages`
- GET `/5` 若 Stage 5 无数据，则从 Stage 4 回退初始化，自动填充空的 `classes`/`styles`

### 关键技术决策

| 决策 | 选择 | 理由 |
|------|------|------|
| 数据初始化 | 回退 Stage 4 | 避免阶段间数据断层，用户体验更流畅 |
| 样式命名 | Tailwind 风格 | 便于后续代码生成阶段直接拼接 class 字符串 |
| 颜色编辑 | 原生 `<input type="color">` | 直观的取色体验，无需额外组件库 |
| **AI 生成方式** | **AI 通过 `write_file` 工具写入 JSON，后端从 `tool_calls` 中提取** | **继承 Stage 3/4 的核心改进，解决长 JSON 截断问题** |
| **配色调性** | **注入 `project_type` + `site_name`** | **根除了"博客"硬编码偏见，配色方案与项目类型一致** |

---

## 实现细节

### 后端核心 (`apps/server/app/api/v1/endpoints/stages.py`)

#### 初始化转换函数
```python
def _init_stage5_from_stage4(stage4_data: dict) -> dict:
    pages = []
    for page in stage4_data.get("pages", []):
        sections = []
        for sec in page.get("sections", []):
            components = []
            for comp in sec.get("components", []):
                components.append({
                    "id": comp.get("id"),
                    "classes": "",
                    "styles": {},
                })
            sections.append({
                "id": sec.get("id"),
                "classes": "",
                "styles": {},
                "components": components,
            })
        pages.append({"id": page.get("id"), "sections": sections})
    return {
        "global_styles": {
            "primary_color": "#3b82f6",
            "secondary_color": "#64748b",
            "background_color": "#ffffff",
            "text_color": "#1f2937",
            "heading_color": "#111827",
            "font_family": "Inter, system-ui, sans-serif",
            "heading_font_family": "Inter, system-ui, sans-serif",
            "base_font_size": "16px",
            "border_radius": "8px",
            "section_padding_y": "80px",
        },
        "pages": pages,
    }
```

#### GET /5 回退逻辑
```python
@router.get("/5", response_model=Stage5Output)
async def get_stage5(project_id: str, db: AsyncSession = Depends(get_db)):
    stage5 = await _get_or_create_stage(db, project_id, 5)
    if stage5.output_data and stage5.output_data.get("pages"):
        output_data = stage5.output_data
    else:
        stage4 = await _get_or_create_stage(db, project_id, 4)
        output_data = _init_stage5_from_stage4(stage4.output_data or {})
    return Stage5Output(...)
```

### 前端核心 (`apps/web/pages/projects/[id]/editor.vue`)

#### styles JSON 编辑转换
```javascript
// 加载时：对象 -> JSON 字符串
pages.forEach(page => {
  page.sections?.forEach(sec => {
    sec.stylesJson = JSON.stringify(sec.styles || {})
    sec.components?.forEach(comp => {
      comp.stylesJson = JSON.stringify(comp.styles || {})
    })
  })
})

// 保存时：JSON 字符串 -> 对象
payload.pages.forEach(page => {
  page.sections?.forEach(sec => {
    try {
      sec.styles = JSON.parse(sec.stylesJson || '{}')
    } catch {
      sec.styles = {}
    }
    delete sec.stylesJson
    sec.components?.forEach(comp => {
      try {
        comp.styles = JSON.parse(comp.stylesJson || '{}')
      } catch {
        comp.styles = {}
      }
      delete comp.stylesJson
    })
  })
})
```

#### 全局样式颜色选择器
```html
<div class="flex items-center gap-2">
  <input v-model="stage5Data.global_styles.primary_color" type="color" class="h-8 w-8 rounded border" />
  <el-input v-model="stage5Data.global_styles.primary_color" size="small" />
</div>
```

---

## 遇到的问题与解决方案

### 问题 1: Stage 5 首次访问时数据为空

**现象**: 用户刚进入 Stage 5，页面列表是空的。

**原因**: Stage 5 数据库中尚未写入任何数据。

**解决**: 在 `GET /5` 中增加**回退初始化**逻辑：若 Stage 5 无数据，则从 Stage 4 拉取组件结构，并为每个 section/component 补充空的 `classes` 和 `styles` 默认值。

### 问题 2: styles 嵌套对象在前端表单中不易编辑

**现象**: `styles` 是嵌套对象，直接绑定多个 input 会导致前端逻辑复杂。

**解决**: 采用**转换器模式**。前端显示时将 `styles` JSON 序列化为字符串绑定到输入框，保存时反序列化回对象。这与 Stage 4 的 `propsJson` 方案保持一致。

---

## 接口定义

### GET /api/v1/projects/{id}/stages/5

**响应**:
```json
{
  "project_id": "...",
  "stage_number": 5,
  "status": "processing",
  "output_data": {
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
}
```

### POST /api/v1/projects/{id}/stages/5/generate

**响应**:
```json
{
  "result": {
    "global_styles": {...},
    "pages": [...]
  }
}
```

### POST /api/v1/projects/{id}/stages/5/save

**请求体**:
```json
{
  "result": {
    "global_styles": {...},
    "pages": [...]
  }
}
```

**响应**:
```json
{
  "message": "样式配置已保存"
}
```

---

## 使用示例

### 完整联调流程

1. 完成 Stage 4 组件配置并保存
2. 进入编辑器，点击左侧"样式生成"
3. 左侧选择要编辑的页面
4. 点击"AI 生成样式"按钮
5. 在全局样式卡片中调整主题色、字体、圆角
6. 在每个 Section 卡片中调整 classes 和 styles JSON
7. 在组件样式子列表中微调各组件样式
8. 点击"保存样式配置"
9. 点击"确认并进入下一阶段"进入 Stage 6

---

## 注意事项

1. **GET /5 会回退到 Stage 4**：用于确保用户在未生成过 Stage 5 时也能看到页面结构。
2. **generate API 强依赖 Stage 4**：若 Stage 4 无组件配置则返回 400。
3. **styles 在前端以 JSON 字符串形式编辑**：用户需要了解基本 JSON 语法，但大大简化了界面复杂度。
4. **classes 采用 Tailwind 命名风格**：便于后续代码生成阶段直接拼接 class 字符串。
5. **全局样式的颜色字段使用原生 `<input type="color">`**：提供直观的取色体验。

---

## 变更历史

| 日期 | 变更内容 | 作者 |
|------|----------|------|
| 2026-04-14 | 实现 Stage 5 后端 API、前端样式生成 UI、联调通过 | AIWebGen Team |
| 2026-04-20 | 去除硬编码 prompt：注入 project_type + site_name + 组件数据，AI 真正生成配色方案 + 预览 HTML | AIWebGen Team |
