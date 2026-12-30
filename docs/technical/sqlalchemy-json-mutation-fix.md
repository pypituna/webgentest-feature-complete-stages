# SQLAlchemy Async + SQLite JSON 字段静默更新失败修复报告

> **文档编号**: TECH-001  
> **相关 Stage**: 全库 (Stage 1-7)  
> **修复日期**: 2026-04-21  
> **严重级别**: Critical (Blocker)  
> **影响范围**: 所有涉及 `output_data` / `input_data` 读取-修改-写回模式的端点

---

## 1. 问题背景

Stage 5/6 选择方案后，数据库中 `selected_option_id` 始终为空。前端报错：

```
生成失败: Stage 5 样式配色方案尚未确认
```

代码逻辑看起来正确，但数据库始终不写入。这是一个**静默失败** — 没有异常抛出，也没有日志警告，只是 `commit()` 后数据库未更新。

---

## 2. 根因分析

### 2.1 SQLAlchemy JSON 列的变更检测机制

SQLAlchemy 的 JSON 列类型通过 `MutableDict` / `MutableList` 实现可变性跟踪。当从 ORM 对象读取 JSON 字段时，返回的是 session identity map 中缓存的**原始字典对象**。

```python
# ❌ 错误写法（反模式）
output = stage.output_data or {}      # 获取的是 ORM 跟踪的同一 dict 对象引用
output["selected_option_id"] = "xxx"  # 修改的是 ORM 的"原始快照"
stage.output_data = output            # ❌ old_val is new_val，对象身份没变
await db.commit()                     # 结果：ZERO UPDATE 语句被生成
```

关键机制：SQLAlchemy 的 `AttributeImpl.get_history()` 在检测变更时，先比较 `old_val is new_val`（对象身份）。如果是同一对象，再比较 `old_val == new_val`。由于 `output` 和 `stage.output_data` 是同一个 dict 对象，`is` 比较返回 `True`，变更检测被跳过，**不生成任何 UPDATE 语句**。

### 2.2 为什么 `flag_modified()` 不能解决

项目之前尝试用 `flag_modified(stage, "output_data")` 强制标记字段变更，但在 **async/SQLite 组合下完全无效**：

1. `flag_modified` 是 SQLAlchemy sync 模式的 API，在 async session 下行为未定义
2. SQLite 的 JSON 类型存储方式与 PostgreSQL/MySQL 不同，`flag_modified` 的强制标记不能触发 SQLite 的正确更新路径
3. `更危险的是，`flag_modified` 会给开发者“数据已更新”的错误安全感，掩盖真正的问题**

### 2.3 为什么 Stage 1-3 没出问题

| Stage | 赋值模式 | 是否受影响 |
|-------|------------|------------|
| 1-3 | `从头构建新字典并直接赋值` | ❌ 不受影响 |
| 5/6 select | `读取-修改-写回` | ✅ 触发漏洞 |
| 5/6 save | `读取-修改-写回` | ✅ 触发漏洞 |
| 3/4 save | `读取-修改-写回` | ✅ 潜在风险（已预防） |

Stages 1-3 主要是 `stage.output_data = {"options": [...]}` 这种**全新字典赋值**，SQLAlchemy 能正确识别为新对象。

---

## 3. 修复方案

### 3.1 核心原则

**所有从 ORM 读取的 JSON 字段，在修改前一律创建新的 dict 实例**。

```python
# ✅ 正确写法（必须遵循）
output = dict(stage.output_data or {})  # 创建新的 dict 实例
output["selected_option_id"] = "xxx"
stage.output_data = output              # 新对象引用，SQLAlchemy 正确检测
await db.commit()                       # ✅ 生成 UPDATE 语句
```

### 3.2 移除 `flag_modified()`

`flag_modified()` 在 async 模式下是**沉默的 noop**，必须彻底移除，避免掩盖真正问题。

### 3.3 前端 Payload 校准

Pydantic 的嵌套 schema 会过滤掉未定义字段。前端 `saveStage5/6` 必须将 `selected_option_id` 放在请求根级别，而不是嵌套在 `result` 对象中。

```typescript
// ✅ 正确的前端 payload
const payload = {
  selected_option_id: selectedOptionId,  // 在根级别
  global_styles: { ... },
  pages: [ ... ]
}
```

---

## 4. 代码变更清单

### 4.1 后端文件

| 文件 | 变更类型 | 变更说明 |
|------|----------|----------|
| `stages.py` | 删除 27 行 + 批量替换 | 删除所有 `flag_modified()` 调用，将所有 `stageX.output_data or {}` 改为 `dict(stageX.output_data or {})` |
| `stages_generate_async.py` | 删除 8 行 + 修复 4 处 | 删除所有 `flag_modified()` 调用，将 `existing_output = stageX.output_data or {}` 改为 `dict(...)` |
| `sse_chat.py` | 删除 1 行 + 修复 1 处 | 删除 `flag_modified()` 调用，修复 `output_data or {}` 为 `dict(...)` |

### 4.2 前端文件

| 文件 | 变更类型 | 变更说明 |
|------|----------|----------|
| `editor.vue` | Payload 重构 | `saveStage5()` 和 `saveStage6()` 中将 `selected_option_id` 从 `result` 嵌套对象移至请求根级别 |

### 4.3 文档文件

| 文件 | 变更类型 | 变更说明 |
|------|----------|----------|
| `pitfalls.md` | 新增记录 | 新增 "SQLAlchemy Async + SQLite JSON 字段静默更新失败" 章节 |
| `progress.md` | 更新 | 新增 2026-04-21 修复条目 |
| `sqlalchemy-json-mutation-fix.md` | 新增 | 本文档 |

---

## 5. 防御性编程指南

### 5.1 必须遵循的规范

```python
# 规范 1: 从 ORM 读取 JSON 字段时必须拷贝
output = dict(stage.output_data or {})        # ✅ 正确
# output = stage.output_data or {}            # ❌ 错误（直接引用）
# output = stage.output_data.copy() if stage.output_data else {}  # ✅ 也可行

# 规范 2: 不要使用 flag_modified
# flag_modified(stage, "output_data")           # ❌ 永远禁用（async 模式下无效）

# 规范 3: 确保赋值时是新对象
stage.output_data = output                    # ✅ output 必须是新 dict 实例
await db.commit()                             # ✅ 这样才会生成 UPDATE
```

### 5.2 Code Review 检查单

在审查涉及 JSON 字段操作的代码时，必须检查：

- [ ] 是否有 `stageX.output_data or {}` 的使用？是 → 改为 `dict(stageX.output_data or {})`
- [ ] 是否有 `flag_modified()` 的使用？是 → 删除，确保用 `dict()` 拷贝新对象
- [ ] 是否有 `.copy()` 但没有处理 `None` 的情况？是 → 使用 `dict(stageX.output_data or {})`
- [ ] 是否有嵌套 JSON 字段的 in-place 修改？是 → 先拷贝外层 dict，再拷贝内层 dict

### 5.3 测试验证

```python
# 验证脚本示例
async def test_json_persistence():
    stage = await _get_or_create_stage(db, project_id, 5)
    
    # 模拟 select 操作
    output = dict(stage.output_data or {})
    output["selected_option_id"] = "test-opt-1"
    stage.output_data = output
    await db.commit()
    await db.refresh(stage)
    
    # 验证
    assert stage.output_data.get("selected_option_id") == "test-opt-1"
```

---

## 6. 验证状态

| 验证项 | 状态 | 备注 |
|--------|------|------|
| 后端语法检查 | ✅ 通过 | `stages.py`, `stages_generate_async.py`, `sse_chat.py` 全部通过 |
| 后端服务启动 | ✅ 运行中 | http://localhost:8000 健康 |
| 数据库持久化测试 | 待验证 | 需要实际走一遍 Stage 5 → Stage 6 流程 |
| 前端驱动测试 | 待验证 | 需要用 browser 打开 UI 点击验证 |

---

## 7. 相关资料

- [SQLAlchemy Mutable Objects 官方文档](https://docs.sqlalchemy.org/en/20/orm/extensions/mutable.html)
- [SQLAlchemy JSON 类型指南](https://docs.sqlalchemy.org/en/20/core/type_basics.html#sqlalchemy.types.JSON)
- `docs/development/pitfalls.md` — 同类问题的简化版记录
