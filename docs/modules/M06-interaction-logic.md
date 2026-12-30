# M06 - 交互逻辑模块 (Stage 6)

> **文档编号**: M06  
> **模块名称**: 交互逻辑  
> **创建时间**: 2026-04-14  
> **状态**: 已完成（Stage Agent 架构）
> **最近更新**: 2026-04-15 — 重构为通用 Stage Agent 调度器

---

## 功能概述

本模块负责 AIWebGen 项目第六阶段（Stage 6）的交互逻辑配置。核心目标是**基于 Stage 4 的组件配置和 Stage 5 的样式数据，通过 AI 为每个组件分配合适的交互行为，并提供可视化编辑能力**。

主要功能包括：
- AI 自动为组件生成交互行为（滚动显示、悬停效果、点击事件、表单提交等）
- 支持 10 种预定义交互类型
- 左侧页面列表切换、右侧交互编辑区
- 每个组件可配置多个交互，每个交互包含类型和 JSON 配置
- 手动保存编辑后的交互配置
- 确认后进入 Stage 7 部署配置

---

## 技术方案

### 1. 后端 API 设计

| 端点 | 方法 | 功能 |
|------|------|------|
| `/api/v1/projects/{id}/stages/6` | GET | 获取 Stage 6 交互配置（无数据时从 Stage 4 初始化） |
| `/api/v1/projects/{id}/stages/6/generate` | POST | 基于 Stage 4 组件结构调用 AI 生成交互配置 |
| `/api/v1/projects/{id}/stages/6/save` | POST | 保存用户编辑后的交互配置 |

#### Pydantic Schemas

```python
class InteractionItem(BaseModel):
    type: str
    config: dict = {}

class ComponentInteractionItem(BaseModel):
    id: str
    interactions: List[InteractionItem] = []

class SectionInteractionItem(BaseModel):
    id: str
    components: List[ComponentInteractionItem] = []

class PageInteractionItem(BaseModel):
    id: str
    sections: List[SectionInteractionItem]

class Stage6Structure(BaseModel):
    pages: List[PageInteractionItem]
```

### 2. AI Prompt 策略

**Stage 6 生成任务**

AI 根据项目类型、已选样式方案动态生成交互方案：

- 输入：Stage 1 的 `project_type` + `business_info.site_name` + Stage 5 已选方案名称
- 输出：`stage6_interactions.json` — 包含 `options` 列表，每个 option 包含 `features` 数组
- 每个方案生成预览 HTML：`preview-stage6-opt-{1|2|3}.html`
- AI 必须使用 `write_file` 工具写入 JSON 和 HTML 文件
- 交互要符合项目类型的用户场景

**Prompt 示例**（`stages_generate_async.py`）：
```python
system_prompt = f"""你是前端交互设计专家。
任务：为{project_type}项目「{site_name}」生成 3 种差异化的交互逻辑方案。

已选样式方案：{selected_style_name}

输出要求：
1. 写入 stage6_interactions.json，每个方案包含 features 列表
2. 生成预览 HTML：preview-stage6-opt-1/2/3.html
3. 交互符合{project_type}项目用户场景
"""
```

### 3. 预览架构

- AI 生成的 `preview-stage6-opt-*.html` 保存在 workspace 目录
- 每个方案的 `preview_file` 字段指向对应的 HTML 文件
- 回退逻辑：若 AI 未生成预览文件，使用硬编码 fallback

### 4. 前端交互设计

Stage 6 区域采用**左右分栏布局**（与 Stage 4/5 一致）：
- **左侧 `w-56`**：页面列表切换
- **右侧自适应**：交互编辑区
  - 页面标题栏 + "AI 生成交互配置" 按钮
  - **Section 卡片**：
    - Section ID 标题
    - 组件交互子列表
      - 组件 ID + "添加交互" 按钮
      - 交互类型下拉选择器（10 种类型）
      - config JSON 输入框
      - 删除按钮
  - 无交互时显示 "暂无交互" 提示
- **底部操作栏**：保存交互配置、确认并进入下一阶段

### 5. 数据持久化

- 使用 `StageState` 模型存储 Stage 6 数据
- `output_data` 存储 `pages`（含 sections → components → interactions）
- GET `/6` 若 Stage 6 无数据，则从 Stage 4 回退初始化，为每个 component 填充空的 `interactions: []`

### 关键技术决策

| 决策 | 选择 | 理由 |
|------|------|------|
| 数据初始化 | 回退 Stage 4 | 避免阶段间数据断层，用户体验更流畅 |
| config 编辑 | JSON 字符串输入框 | 简化 UI，同时保留任意属性的灵活性 |
| 一组件多交互 | 支持数组 | 可叠加 `scroll_reveal` + `hover_scale` 等效果 |
| **AI 生成方式** | **AI 通过 `write_file` 工具写入 JSON，后端从 `tool_calls` 中提取** | **继承 Stage 3/4/5 的核心改进** |
| **交互场景** | **注入 `project_type` + 已选样式** | **交互方案与项目类型/样式调性一致** |

---

## 实现细节

### 后端核心 (`apps/server/app/api/v1/endpoints/stages.py`)

#### 初始化转换函数
```python
def _init_stage6_from_stage4(stage4_data: dict) -> dict:
    pages = []
    for page in stage4_data.get("pages", []):
        sections = []
        for sec in page.get("sections", []):
            components = []
            for comp in sec.get("components", []):
                components.append({
                    "id": comp.get("id"),
                    "interactions": [],
                })
            sections.append({
                "id": sec.get("id"),
                "components": components,
            })
        pages.append({"id": page.get("id"), "sections": sections})
    return {"pages": pages}
```

#### GET /6 回退逻辑
```python
@router.get("/6", response_model=Stage6Output)
async def get_stage6(project_id: str, db: AsyncSession = Depends(get_db)):
    stage6 = await _get_or_create_stage(db, project_id, 6)
    if stage6.output_data and stage6.output_data.get("pages"):
        output_data = stage6.output_data
    else:
        stage4 = await _get_or_create_stage(db, project_id, 4)
        output_data = _init_stage6_from_stage4(stage4.output_data or {})
    return Stage6Output(...)
```

### 前端核心 (`apps/web/pages/projects/[id]/editor.vue`)

#### interactions JSON 编辑转换
```javascript
// 加载时：对象 -> JSON 字符串
pages.forEach(page => {
  page.sections?.forEach(sec => {
    sec.components?.forEach(comp => {
      comp.interactions?.forEach(interaction => {
        interaction.configJson = JSON.stringify(interaction.config || '{}')
        delete interaction.config
      })
    })
  })
})

// 保存时：JSON 字符串 -> 对象
payload.pages.forEach(page => {
  page.sections?.forEach(sec => {
    sec.components?.forEach(comp => {
      comp.interactions = (comp.interactions || []).map(interaction => {
        try {
          return {
            type: interaction.type,
            config: JSON.parse(interaction.configJson || '{}')
          }
        } catch {
          return { type: interaction.type, config: {} }
        }
      })
    })
  })
})
```

#### 交互类型选择器
```html
<el-select v-model="interaction.type" size="small" class="w-full" placeholder="交互类型">
  <el-option
    v-for="it in interactionTypes"
    :key="it.value"
    :label="it.label"
    :value="it.value"
  />
</el-select>
```

---

## 遇到的问题与解决方案

### 问题 1: Stage 6 首次访问时 interactions 为空

**现象**: 用户刚进入 Stage 6，每个组件下都显示 "暂无交互"。

**原因**: Stage 6 数据库中尚未写入任何数据。

**解决**: 在 `GET /6` 中增加**回退初始化**逻辑：若 Stage 6 无数据，则从 Stage 4 拉取组件结构，并为每个 component 补充空的 `interactions: []` 默认值。

### 问题 2: config 嵌套对象在前端表单中不易编辑

**现象**: `config` 是嵌套对象，直接绑定多个 input 会导致前端逻辑复杂。

**解决**: 采用**转换器模式**。前端显示时将 `config` JSON 序列化为字符串绑定到输入框，保存时反序列化回对象。这与 Stage 4 的 `propsJson` 和 Stage 5 的 `stylesJson` 方案保持一致。

---

## 接口定义

### GET /api/v1/projects/{id}/stages/6

**响应**:
```json
{
  "project_id": "...",
  "stage_number": 6,
  "status": "processing",
  "output_data": {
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
                  {
                    "type": "scroll_reveal",
                    "config": {"duration": 600, "delay": 0, "direction": "up"}
                  }
                ]
              }
            ]
          }
        ]
      }
    ]
  }
}
```

### POST /api/v1/projects/{id}/stages/6/generate

**响应**:
```json
{
  "result": {
    "pages": [...]
  }
}
```

### POST /api/v1/projects/{id}/stages/6/save

**请求体**:
```json
{
  "result": {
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
                  {"type": "scroll_reveal", "config": {"duration": 600}}
                ]
              }
            ]
          }
        ]
      }
    ]
  }
}
```

**响应**:
```json
{
  "message": "交互配置已保存"
}
```

---

## 使用示例

### 完整联调流程

1. 完成 Stage 5 样式配置并保存
2. 进入编辑器，点击左侧"交互逻辑"
3. 左侧选择要编辑的页面
4. 点击"AI 生成交互配置"按钮
5. 在每个 Section 的组件列表中查看生成的交互
6. 通过下拉框切换交互类型
7. 在 JSON 输入框中调整 config 参数
8. 点击"保存交互配置"
9. 点击"确认并进入下一阶段"进入 Stage 7

---

## 注意事项

1. **GET /6 会回退到 Stage 4**：用于确保用户在未生成过 Stage 6 时也能看到页面结构。
2. **generate API 强依赖 Stage 4**：若 Stage 4 无组件配置则返回 400。
3. **config 在前端以 JSON 字符串形式编辑**：用户需要了解基本 JSON 语法，但大大简化了界面复杂度。
4. **一个组件支持多个交互**：可叠加 `scroll_reveal` + `hover_scale` 等效果。
5. **交互类型是预定义白名单**：共 10 种，便于后续代码生成阶段直接映射到事件处理函数。

---

## 变更历史

| 日期 | 变更内容 | 作者 |
|------|----------|------|
| 2026-04-14 | 实现 Stage 6 后端 API、前端交互逻辑 UI、联调通过 | AIWebGen Team |
| 2026-04-20 | 去除硬编码 prompt：注入 project_type + site_name + 已选样式，AI 真正生成交互方案 + 预览 HTML | AIWebGen Team |
