# Stage 5/6 修复状态记录

> 记录时间：2026-04-20 晚
> 问题根源：`flag_modified()` 在 SQLAlchemy 异步会话 + SQLite JSON 字段组合下完全失效

## 已完成的修复

### 1. 后端保存逻辑（`stages_generate_async.py`）
- Stage 5/6 异步生成任务：将 `flag_modified()` 替换为 `task_db.add(stage) + commit() + refresh()`
- Stage 5/6 预设方案：添加 `summary` 精简字段，AI prompt 要求生成 `summary`
- Stage 5/6 AI 解析后：自动从 `description` 截取 50 字作为 `summary` 兜底

### 2. 硬编码 Fallback（`stages.py`）
- `stage5_select`：fallback id 同步为 `opt-dark`/`opt-light`/`opt-warm`，与异步生成一致
- `stage6_select`：fallback id 同步为 `opt-effect`/`opt-arch`
- 两处 select 接口：将 `flag_modified()` 替换为 `db.add(stage) + commit() + refresh()`

### 3. 前端显示（`editor.vue`）
- Stage 5/6 卡片描述改为 `{{ opt.summary || opt.description }}`
- 去掉描述文字的 `flex-1`，文字从顶部自然排列

## 仍然存在的问题

### 数据库数据为空
```sql
SELECT stage_number, json_extract(output_data, '$.options') 
FROM stage_states 
WHERE project_id = '07e05d7e-d570-4b69-8b9a-021b56c89307' AND stage_number IN (5, 6);
-- 结果：stage5 options = [], stage6 options = []
```

**原因**：之前的保存逻辑（`flag_modified`）失效，导致所有历史保存都没有真正写入数据库。修复后的代码已部署，但用户尚未用新代码重新生成验证。

### 明天验证步骤
1. 用户重新生成 Stage 5（点击"生成样式方案"）
2. 选择一个方案，确认 `selected_option_id` 写入数据库
3. 进入 Stage 6，重新生成交互方案
4. 选择一个方案，确认 Stage 6 数据完整
5. 进入 Stage 7，验证完整流程

### 如果仍然失败
- 检查后端日志中 `[DEBUG] Stage5: 数据已保存` 之后的实际数据库内容
- 考虑直接使用 `session.execute(update(...))` 原生 SQL 绕过 ORM 对象跟踪问题
- 或检查 `_get_or_create_stage()` 中 `db.commit()` 后对象是否脱离会话跟踪

## 教训

1. **`flag_modified` 不可靠**：在 SQLite + SQLAlchemy async 模式下，JSON 字段变更检测失败，导致看似保存成功实则数据库未更新。
2. **验证不能只看日志**：日志打印了 "数据已保存"，但数据库查询为空，说明验证必须落到实际数据查询。
3. **后台启动必须用 `background=true`**：多次因 30 秒超时导致前端 dev server 被终止，浪费大量时间。
