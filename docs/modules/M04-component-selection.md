# M04 - 组件选择与布局模块 (Stage 4)

> **文档编号**: M04  
> **模块名称**: 组件选择与布局  
> **创建时间**: 2026-04-14  
> **状态**: 已完成（Stage Agent 架构）
> **最近更新**: 2026-04-15 — 重构为通用 Stage Agent 调度器（`stage_agent.py`），AI 拥有身份文档、工具链、设计记忆

---

## 功能概述

本模块负责 AIWebGen 项目第四阶段（Stage 4）的组件选择与布局工作。核心目标是**基于 Stage 3 的页面结构，为每个 Section 分配合适的 UI 组件组合和布局模板，并支持用户手动编辑调整**。

主要功能包括：
- AI 自动为每个 Section 推荐组件列表和布局模板
- 左侧页面列表切换当前编辑页面
- 以 Section 卡片形式展示组件配置
- 支持修改 Section 布局模板（layout_template）
- 支持添加、删除、编辑组件的名称、类型、props
- 手动保存编辑后的组件配置

---

## 技术方案

### 1. 后端 API 设计

| 端点 | 方法 | 功能 |
|------|------|------|
| `/api/v1/projects/{id}/stages/4` | GET | 获取 Stage 4 组件配置（无数据时从 Stage 3 初始化） |
| `/api/v1/projects/{id}/stages/4/generate` | POST | 基于 Stage 3 调用 AI 生成组件配置 |
| `/api/v1/projects/{id}/stages/4/save` | POST | 保存用户编辑后的组件配置 |

#### Pydantic Schemas

```python
class ComponentItem(BaseModel):
    id: str
    name: str
    type: str
    props: dict = {}


class SectionComponentItem(BaseModel):
    id: str
    name: str
    type: str
    order: int
    layout_template: str = "default"
    components: List[ComponentItem] = []


class PageComponentItem(BaseModel):
    id: str
    name: str
    route: str
    layout: str
    sections: List[SectionComponentItem]


class Stage4Structure(BaseModel):
    pages: List[PageComponentItem]
```

### 3. AI Prompt 策略

**Stage 4 生成任务**

批量生成所有组件的样式选项 JSON 和预览 HTML文件：

- 输入：Stage 3 选定的页面结构 + Stage 1 的 `business_info`（`site_name`, `slogan` 等）
- 输出：
  - `components/_all_components.json` — 组件样式选项 JSON
  - `preview-{组件名}-opt-{1|2}.html` — 每个组件每个样式的预览 HTML
- 要求：AI 必须使用 `write_file` 工具写入所有文件
- 注入项目信息：在 HTML 中填充真实的 `site_name`、`slogan`，避免占位符

**Prompt 示例**（`stages_generate_async.py`）：
```python
batch_prompt = f"""你是前端组件设计专家。
任务：批量生成所有组件的样式选项，包括 JSON 数据和预览 HTML。

组件列表：{components_json_template}

项目信息：
- 网站名称：{site_name}
- Slogan：{slogan}
- 项目类型：电商

输出要求：
1. 写入 JSON: components/_all_components.json
2. 为每个组件每个样式写入预览 HTML: preview-{组件名}-opt-{1|2}.html
3. HTML 使用 Tailwind CDN，内容基于项目信息填充真实文案
"""
```

### 4. 预览架构

**双层预览策略**（解决硬编码问题）：

| 层级 | 方式 | 说明 |
|------|------|------|
| 第一层 | AI 生成 HTML 文件 | 预览接口优先读取 `preview-{组件名}-{opt-id}.html` |
| 第二层 | 后端动态生成 | 文件不存在时，回退 `_generate_component_preview_html()` 兜底 |

**兜底预览生成**（`stages.py`）：
- 按组件类型分类生成差异化预览：Header/Nav、Hero/Banner、Button、Card 等
- 根据 `style_name` 判断简约版/深色版/强调版
- 填充电商相关文案（首页、分类、购物车等）

**API 端点**（`stages.py`）：
```python
@router.get("/4/component/{component_name}/preview/{option_id}")
async def get_stage4_component_preview(...):
    # 1. 尝试读取 AI 生成的文件
    preview_file = f"preview-{component_name}-{option_id}.html"
    html_content = safe_read(project_id, preview_file)
    
    if html_content:
        return HTMLResponse(content=html_content)
    
    # 2. 回退动态生成
    return _generate_component_preview_html(component_name, style_name, ...)
```

### 5. 数据持久化

Stage 4 区域采用**左右分栏布局**：
- **左侧 `w-56`**：页面列表（与 Stage 3 一致）
- **右侧自适应**：Section 组件编辑区
  - 页面标题栏 + "AI 生成组件配置"按钮
  - 每个 Section 一个卡片：
    - 头部：序号、名称、类型标签、布局模板下拉框
    - 内容：组件列表
      - 每行一个组件：名称输入框（占3）、类型下拉框（占3）、props JSON 输入框（6）
      - 右端删除按钮
    - "添加组件"按钮
- **底部操作栏**：保存组件配置、确认并进入下一阶段

#### 预定义组件类型

| 类型 | 说明 |
|------|------|
| `heading` | 标题 |
| `text` | 文本段落 |
| `button` | 按钮 |
| `image` | 图片 |
| `card` | 卡片 |
| `grid` | 网格容器 |
| `list` | 列表 |
| `form` | 表单 |
| `input` | 输入框 |
| `avatar` | 头像 |
| `badge` | 徽章 |
| `divider` | 分隔线 |
| `icon` | 图标 |
| `hero` | Hero区 |
| `features` | 特性展示 |
| `testimonials` | 客户评价 |
| `pricing` | 价格表 |
| `cta` | 行动号召 |
| `faq` | 常见问题 |
| `contact` | 联系信息 |
| `social-links` | 社交链接 |
| `copyright` | 版权信息 |

#### 布局模板可选值

| 模板 | 说明 |
|------|------|
| `default` | 默认流式布局 |
| `full-width` | 全宽背景 |
| `two-column` | 两列布局 |
| `three-column` | 三列布局 |
| `left-image-right-text` | 左图右文 |
| `centered` | 居中紧凑 |

### 4. 数据持久化

- Stage 4 的 `output_data` 直接存储完整的 `pages` 结构（含 components）
- GET `/4` 时若 Stage 4 无数据，则从 Stage 3 拉取基础结构并初始化 `layout_template` 为 `default`、`components` 为空数组

---

## 实现细节

### 后端核心 (`apps/server/app/api/v1/endpoints/stages.py`)

#### GET /4 初始化逻辑
```python
@router.get("/4", response_model=Stage4Output)
async def get_stage4(project_id: str, db: AsyncSession = Depends(get_db)):
    stage4 = await _get_or_create_stage(db, project_id, 4)
    if stage4.output_data and stage4.output_data.get("components"):
        output_data = stage4.output_data
    else:
        # 从 Stage 3 初始化组件列表
        stage3 = await _get_or_create_stage(db, project_id, 3)
        # 提取组件列表...
        output_data = {"components": [...]}
    return Stage4Output(...)
```

#### 预览接口（双层回退）
```python
@router.get("/4/component/{component_name}/preview/{option_id}")
async def get_stage4_component_preview(project_id, component_name, option_id, db):
    # 层 1：尝试读取 AI 生成的文件
    preview_file = f"preview-{component_name}-{option_id}.html"
    html_content = safe_read(project_id, preview_file)
    if html_content:
        return HTMLResponse(content=html_content)
    
    # 层 2：回退动态生成
    component_preview = _generate_component_preview_html(
        component_name, opt_name, opt_desc, option_id
    )
    return HTMLResponse(content=component_preview)
```

#### AI 生成
```python
@router.post("/4/generate", response_model=Stage4GenerateResponse)
async def stage4_generate(project_id: str, db: AsyncSession = Depends(get_db)):
    stage3 = await _get_or_create_stage(db, project_id, 3)
    if not stage3.output_data or not stage3.output_data.get("pages"):
        raise HTTPException(status_code=400, detail="Stage 3 页面结构为空")
    
    stage3_json = json.dumps(stage3.output_data, ensure_ascii=False, indent=2)
    messages = [
        {"role": "system", "content": STAGE4_COMPONENT_PROMPT},
        {"role": "user", "content": f"页面结构如下，请为每个 Section 生成组件配置：\n\n{stage3_json}"},
    ]
    provider = get_provider()
    content = await provider.chat(messages=messages, stream=False, max_tokens=4096)
    # JSON 清洗与解析 ...
```

### 前端核心 (`apps/web/pages/projects/[id]/editor.vue`)

#### props JSON 编辑与保存转换
```javascript
// 加载时：将后端的 props 对象转为 JSON 字符串供输入框编辑
pages.forEach(page => {
  page.sections?.forEach(sec => {
    sec.components?.forEach(comp => {
      comp.propsJson = JSON.stringify(comp.props || {})
    })
  })
})

// 保存时：将 JSON 字符串转回对象
payload.pages.forEach(page => {
  page.sections?.forEach(sec => {
    sec.components?.forEach(comp => {
      try {
        comp.props = JSON.parse(comp.propsJson || '{}')
      } catch {
        comp.props = {}
      }
      delete comp.propsJson
    })
  })
})
```

---

## 遇到的问题与解决方案

### 问题 1: Stage 4 首次访问时数据为空

**现象**: 用户刚进入 Stage 4，页面列表和 Section 列表都是空的。

**原因**: Stage 4 数据库中尚未写入任何数据。

**解决**: 在 `GET /4` 中增加**回退初始化**逻辑：若 Stage 4 无数据，则从 Stage 3 拉取页面结构，并为每个 section 补充 `layout_template` 和 `components` 的默认值。

### 问题 2: props 对象在前端表单中不易编辑

**现象**: `props` 是嵌套对象，直接用 input 绑定某个字段会导致前端逻辑复杂、可扩展性差。

**解决**: 采用**转换器模式**。前端显示时将 `props` JSON 序列化为字符串绑定到输入框，保存时反序列化回对象。这样既简化了 UI，又保留了灵活性。

---

## 接口定义

### GET /api/v1/projects/{id}/stages/4

**响应**:
```json
{
  "project_id": "...",
  "stage_number": 4,
  "status": "processing",
  "output_data": {
    "pages": [
      {
        "id": "home",
        "name": "首页",
        "route": "/",
        "layout": "default",
        "sections": [
          {
            "id": "hero",
            "name": "Hero区域",
            "type": "hero",
            "order": 1,
            "layout_template": "full-width",
            "components": [
              {"id": "c1", "name": "主标题", "type": "heading", "props": {"level": 1, "align": "center"}},
              {"id": "c2", "name": "副标题", "type": "text", "props": {"align": "center"}}
            ]
          }
        ]
      }
    ]
  }
}
```

### POST /api/v1/projects/{id}/stages/4/generate

**响应**:
```json
{
  "result": {
    "pages": [...]
  }
}
```

### POST /api/v1/projects/{id}/stages/4/save

**请求体**:
```json
{
  "result": {
    "pages": [...]
  }
}
```

**响应**:
```json
{
  "message": "组件配置已保存"
}
```

---

## 使用示例

### 完整联调流程

1. 完成 Stage 3 页面结构设计并保存
2. 进入编辑器，点击左侧"组件选择"
3. 左侧选择要编辑的页面
4. 点击"AI 生成组件配置"按钮
5. 每个 Section 卡片中会自动填充推荐的组件列表和布局模板
6. 调整 Section 的布局模板
7. 修改组件名称、类型、props JSON
8. 增删组件以符合需求
9. 点击"保存组件配置"
10. 点击"确认并进入下一阶段"进入 Stage 5

---

## 注意事项

1. **GET /4 会回退到 Stage 3**：用于确保用户在未生成过 Stage 4 时也能看到页面/结构。
2. **generate API 强依赖 Stage 3**：若 Stage 3 无页面结构则返回 400。
3. **props 在前端以 JSON 字符串形式编辑**：用户需要了解基本 JSON 语法，但大大简化了界面复杂度。
4. **组件类型是预定义的**：目前采用白名单式组件库，后续可扩展为动态组件库或对接第三方 UI 框架。
5. **layout_template 是表意性的**：主要供人类设计师和后续 Stage 参考，不直接生成硬性 CSS 。

---

## 变更历史

| 日期 | 变更内容 | 作者 |
|------|----------|------|
| 2026-04-14 | 实现 Stage 4 后端 API、前端组件配置 UI、联调通过 | AIWebGen Team |
| 2026-04-20 | 重构为组件样式选项模式：AI 生成 preview HTML + 接口优先读取，回退动态生成兜底；注入 Stage 1 business_info | AIWebGen Team |
