# Stage 1-7 文件系统与数据链路修复计划

> 日期: 2026-04-21
> 分支: `feature/complete-stages`
> 状态: 待执行

## 问题清单

| # | 问题 | 严重度 | 根因 |
|---|------|--------|------|
| P1 | Stage 7 生成时误删 Stage 3/4 预览文件 | 🔴 致命 | `_do_generate` 无差别清空工作区根目录 |
| P2 | Stage 4 用户选择被 Stage 7 完全忽略 | 🔴 致命 | `_aggregate_stage_data` 读的是旧数据结构，不读 `selected_option_id` |
| P3 | Stage 4 两种数据结构并存 | 🟡 严重 | 异步生成存 `components[]`，旧同步生成存 `pages.sections.components[]` |
| P4 | 前端预览路径无隔离 | 🟡 严重 | AI Agent 写入预览文件的根目录与 Stage 7 代码目录重叠 |

---

## 方案：目录隔离 + 数据标准化

### 一、新目录结构

```
workspace/project-{id}/
├── artifacts/              ← Stage 1-6 中间产物（Stage 7 不清理）
│   ├── design-context.md
│   ├── stage2_tech_stack.json
│   ├── preview-stage3-opt-1.html
│   ├── preview-stage3-opt-2.html
│   ├── preview-stage3-opt-3.html
│   ├── stage3_page_structure.json
│   ├── stage4_components.json
│   ├── stage5_styles.json
│   ├── stage6_interactions.json
│   └── preview-{ComponentName}-{optionId}.html   ← Stage 4 组件预览
├── generated/              ← Stage 7 生成代码（Stage 7 只清理这个目录）
│   ├── package.json
│   ├── nuxt.config.ts
│   ├── tailwind.config.js
│   ├── assets/css/main.css
│   ├── layouts/default.vue
│   ├── pages/index.vue
│   ├── components/
│   └── node_modules/       ← 保留
└── .build_output/          ← 构建产物（动态预览用，可选）
    ├── .output/            ← Nuxt build 输出
    └── dist/               ← Nuxt generate 输出
```

### 二、后端改动清单

#### 1. `workspace.py` — 新增子目录常量
- 新增 `ARTIFACTS_DIR = "artifacts"` 和 `GENERATED_DIR = "generated"` 常量
- `safe_write` / `safe_read` 保持通用，不硬编码路径
- `list_project_files` 排除 `artifacts/`（AI Agent 不需要看到历史产物）

#### 2. `stages_generate_async.py` — 改 AI Agent 写入路径
- Stage 3: AI 写入 `artifacts/preview-stage3-opt-N.html`（修改 prompt 中的文件路径指引）
- Stage 4: AI 写入 `artifacts/preview-{ComponentName}-opt-N.html` 和 `artifacts/components/_all_components.json`
- Stage 5/6: AI 写入 `artifacts/stage5_styles.json`、`artifacts/stage6_interactions.json`

#### 3. `stages_generate_async.py` — Stage 7 `_do_generate` 清理逻辑
```python
# 旧（误杀）:
for item in project_dir.iterdir():
    if item.name == "node_modules": continue
    ...

# 新（只清 generated/）:
generated_dir = project_dir / "generated"
if generated_dir.exists():
    for item in generated_dir.iterdir():
        if item.name == "node_modules": continue
        if item.is_dir(): shutil.rmtree(item)
        else: item.unlink()
else:
    generated_dir.mkdir(exist_ok=True)
```

#### 4. `stages.py` — 预览端点适配新路径
- `_find_workspace_preview`: 搜索路径从 `project_dir` → `project_dir / "artifacts"`
- `get_stage4_component_preview`: `safe_read(project_id, f"artifacts/preview-{component_name}-{option_id}.html")`

#### 5. `stages.py` — `_aggregate_stage_data` 重写（P2 核心修复）

当前逻辑（错误）:
```python
base_data = stage4.output_data or stage3.output_data or {"pages": []}
pages = base_data.get("pages", [])  # 异步版本没有 pages → 空数组
```

修复后逻辑:
```python
# 以 Stage 4 的 components 为骨架
stage4_data = stage4.output_data or {}
components_list = stage4_data.get("components", [])  # [{name, options, selected_option_id}]

# 从 Stage 3 拿 pages/sections 结构
stage3_data = stage3.output_data or {}
pages = stage3_data.get("pages", [])

# 合并：遍历 pages.sections，从 components_list 找到对应组件的 selected_option_id
merged_pages = []
for page in pages:
    merged_page = {...}
    for sec in page.get("sections", []):
        merged_sec = {...}
        for comp_name in sec.get("components", []):  # 现在是字符串数组 ["Header", "Hero"]
            # 从 Stage 4 找到该组件的选项和选择
            comp_data = next((c for c in components_list if c["name"] == comp_name), None)
            if comp_data:
                selected_opt = next(
                    (o for o in comp_data.get("options", []) 
                     if o["id"] == comp_data.get("selected_option_id")),
                    None
                )
                merged_comp = {
                    "name": comp_name,
                    "selected_option": selected_opt,  # 包含 preview_file
                    "all_options": comp_data.get("options", []),
                }
            merged_sec["components"].append(merged_comp)
    merged_pages.append(merged_page)
```

#### 6. `stages.py` — Stage 7 prompt 更新
- 在 system prompt 中明确工作区路径：`生成代码写入 generated/ 目录，不要写 artifacts/`
- 在 `list_files` 工具返回中过滤掉 `artifacts/`（可选，通过 file_tool.py 修改）

#### 7. `file_tool.py` — list_files 过滤
```python
filtered = [
    f for f in files
    if not f.startswith("node_modules/")
    and not f.startswith(".git/")
    and not f.startswith("dist/")
    and not f.startswith("artifacts/")  # 新增
    and not f.startswith(".build_output/")
]
```

### 三、前端改动

#### `editor.vue` — 无需改动（API 路径不变）
- 前端通过 `/api/v1/projects/{id}/stages/3/preview/{option_id}` 获取预览
- 后端 `_find_workspace_preview` 内部搜索 `artifacts/` 目录，前端无感知
- Stage 4 组件预览同理

### 四、数据迁移

现有项目的 workspace 文件需要迁移到新目录结构：
```python
# 一次性迁移脚本（执行一次）
for project_dir in workspace_root.glob("project-*"):
    artifacts = project_dir / "artifacts"
    artifacts.mkdir(exist_ok=True)
    
    # 迁移 Stage 3/4 预览 HTML
    for f in project_dir.glob("preview-stage*.html"):
        shutil.move(str(f), str(artifacts / f.name))
    
    # 迁移 stage*_*.json
    for f in project_dir.glob("stage*.json"):
        shutil.move(str(f), str(artifacts / f.name))
    
    # 迁移 design-context.md
    if (project_dir / "design-context.md").exists():
        shutil.move(str(project_dir / "design-context.md"), str(artifacts / "design-context.md"))
    
    # 迁移组件预览
    for f in project_dir.glob("preview-*.html"):
        if f.parent == project_dir:
            shutil.move(str(f), str(artifacts / f.name))
    
    # 创建 generated/ 目录
    (project_dir / "generated").mkdir(exist_ok=True)
```

---

## 执行顺序

1. **[T1]** 修改 `workspace.py` — 新增目录常量
2. **[T2]** 修改 `file_tool.py` — list_files 过滤 artifacts/
3. **[T3]** 修改 `stages_generate_async.py` — Stage 3/4/5/6 Agent prompt 中路径改为 artifacts/
4. **[T4]** 修改 `stages_generate_async.py` — Stage 7 `_do_generate` 只清理 generated/
5. **[T5]** 修改 `stages.py` — 预览端点搜索 artifacts/
6. **[T6]** 重写 `stages.py` `_aggregate_stage_data` — 修复 Stage 4 数据读取
7. **[T7]** 数据迁移脚本 — 迁移已有项目的文件
8. **[T8]** 测试验证 — Stage 3 生成→预览→确认→Stage 4→Stage 7→不丢失
9. **[T9]** 文档更新 — 更新 progress.md 和模块文档

---

## 风险与回退

- **风险**: 迁移脚本可能遗漏文件
- **缓解**: 先备份 workspace 目录，迁移后对比文件总数
- **回退**: 保留旧路径兼容 `_find_workspace_preview` 同时搜索根目录和 artifacts/

## 兼容性策略

`_find_workspace_preview` 同时搜索 `project_dir` 和 `project_dir/artifacts`，确保：
- 新项目走 artifacts/ 路径
- 已迁移的项目走 artifacts/ 路径
- 未迁移的项目仍然能从根目录读到文件（回退兼容）
