# 开发坑与教训 (Pitfalls & Lessons)

## 2026-04-20: Stage 5 前端渲染崩溃 — Null Safety

### 问题现象
进入项目 Stage 5 页面后，整个前端卡死，F12 DevTools 也无法响应。控制台报错：
```
Uncaught (in promise) TypeError: Cannot read properties of null (reading 'primary_color')
    at editor.vue:1038
```

### 根因
`editor.vue:1038` 在渲染 Stage 5 方案卡片时，直接访问了 `opt.global_styles.primary_color`：
```vue
<div v-for="color in [opt.global_styles.primary_color, opt.global_styles.secondary_color, ...]">
```
当后端返回的 Stage 5 option 数据缺少 `global_styles` 字段（或为 `null`）时，Vue 渲染函数崩溃，造成整个页面假死。

### 修复
将所有访问点改为可选链 + 默认值：
```vue
<div v-for="color in [
  opt.global_styles?.primary_color || '#3B82F6',
  opt.global_styles?.secondary_color || '#10B981',
  opt.global_styles?.background_color || '#FFFFFF',
  opt.global_styles?.text_color || '#1F2937'
]" :key="color">
```

### 教训
1. **模板中凡访问嵌套对象属性，一律用可选链 `?.` + 默认值**。
2. **来自后端的动态数据不可信**，任何字段都可能缺失或为 `null`。
3. 渲染崩溃会导致整个页面假死、DevTools 卡死，极难定位。一个小 bug 可能浪费数小时。

---

## 2026-04-21: SQLAlchemy Async + SQLite JSON 字段静默更新失败

### 问题现象
Stage 5/6 选择方案后，前端提示 "生成失败: Stage 5 样式配色方案尚未确认"。数据库中 `selected_option_id` 字段始终为空，但代码逻辑看起来完全正确。

### 根因
SQLAlchemy 的 JSON 列在 async/SQLite 环境下，**直接对原字典做 in-place 修改会导致变更检测失效**。

**错误写法（反模式）:**
```python
output = stage.output_data or {}      # ❌ 获取的是 ORM 跟踪的同一 dict 对象引用
output["selected_option_id"] = "xxx"  # ❌ 修改的是 ORM 的"原始快照"，session 看不到变更
stage.output_data = output            # ❌ old_val is new_val，SQLAlchemy 认为没有变化
await db.commit()                     # 结果：ZERO UPDATE 语句被生成
```

**正确写法:**
```python
output = dict(stage.output_data or {})  # ✅ 创建新的 dict 实例
output["selected_option_id"] = "xxx"
stage.output_data = output              # ✅ 新对象引用，SQLAlchemy 正确检测到变更
await db.commit()                       # ✅ 生成 UPDATE 语句
```

### 为什么 Stage 1-3 没出问题？
Stages 1-3 主要是**从头构建全新字典并直接赋值**（如 `stage.output_data = {"options": [...]}`），SQLAlchemy 能正确识别为新对象。而 Stage 5/6 的 `select` 端点使用了**读取-修改-写回**模式，触发了引用污染陷阱。

### 修复范围
1. 所有 `stageX.output_data or {}` → `dict(stageX.output_data or {})`
2. 所有 `flag_modified(stageX, "output_data")` → **彻底移除**（在 async/SQLite 下完全无效，且会掩盖真正的问题）
3. 前端 `saveStage5/6` 的 payload 重构：`selected_option_id` 放到请求根级别，避免被 Pydantic 的嵌套 schema 过滤掉

### 教训
1. **SQLAlchemy JSON 列的变更检测比较的是对象身份（identity），不是内容相等性**。in-place 修改一个被跟踪的字典会污染 session 的原始值快照。
2. **永远不要信任 `flag_modified()` 在 async 模式下的行为**。它可能在 sync 模式下有效，但在 async/SQLite 组合下是沉默的 noop。
3. **所有从 ORM 读取的 JSON 字段，在修改前一律用 `dict()` 或 `copy.deepcopy()` 做防御性拷贝**。
4. 这不是 bug，是 SQLAlchemy 的**设计行为**。开发者必须理解 ORM 的变更跟踪机制。

