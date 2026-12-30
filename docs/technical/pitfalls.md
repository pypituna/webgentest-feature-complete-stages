# AIWebGen 已知陷阱与解决方案

> **文档编号**: TECH-PITFALLS-001  
> **创建时间**: 2026-04-21  
> **最后更新**: 2026-04-21  
> **维护者**: AIWebGen Team

---

## 陷阱 1: HTTP `Content-Disposition` 头非 ASCII 字符编码错误

### 症状

用户点击"项目下载"时，后端抛出：

```
UnicodeEncodeError: 'latin-1' codec can't encode characters in position 22-26: ordinal not in range(256)
```

### 根因

1. **Python HTTP 库限制**: `starlette.responses.StreamingResponse` 在设置 `Content-Disposition` 响应头时，使用 Python 标准库的 `http.client` 编码逻辑，**强制要求 header value 必须为 `latin-1` 编码**（即仅允许 `\x00-\xFF` 范围内的字节）。
2. **中文项目名**: 当项目名包含中文（如"程序员日记"），直接放入 `filename="程序员日记.zip"` 会导致编码失败。
3. **RFC 5987 的误区**: 虽然 HTTP 规范支持 `filename*=UTF-8''%E7%A8%8B...` 来编码非 ASCII 文件名，**但 `filename=` 参数本身仍然必须安全**（只能含 ASCII）。如果 `filename` 参数里有中文字符，整个 header 在 `latin-1` 编码阶段就会崩溃，根本不会走到解析 `filename*` 的分支。

### 解决方案

**核心原则**: `filename=` 参数只放 ASCII 安全字符，`filename*=` 放完整 UTF-8 编码。

```python
import re
from urllib.parse import quote

# 1. 构造 ASCII-only 的安全文件名（用于 filename= 参数）
#    re.ASCII 标志确保 \w 只匹配 [a-zA-Z0-9_]，中文字符会被替换为下划线
safe_name = re.sub(r"[^\w\-_]", "_", project_name, flags=re.ASCII)
if not safe_name.strip("_"):
    safe_name = "project"

# 2. 构造完整文件名（用于 filename*= 参数，RFC 5987 编码）
full_name = f"{safe_name}-{project_id[:8]}.zip"
encoded_name = quote(full_name)

# 3. 组合 Content-Disposition 头
content_disposition = (
    f'attachment; filename="{safe_name}.zip"; '
    f"filename*=UTF-8''{encoded_name}"
)
```

**关键点**:
- `re.ASCII` 标志不可省略！Python 3 默认 `re.UNICODE`，`\w` 会匹配中文，导致替换失效。
- `filename=` 是给旧浏览器/客户端的 fallback，必须纯 ASCII。
- `filename*=` 是给现代浏览器的，使用 `urllib.parse.quote()` 做百分号编码。

### 受影响文件

- `apps/server/app/api/v1/endpoints/stages.py` — `stage7_download()` 函数

### 参考

- [RFC 5987: Character Set and Language Encoding for HTTP Header Field Parameters](https://tools.ietf.org/html/rfc5987)
- [RFC 6266: Use of the Content-Disposition Header Field](https://tools.ietf.org/html/rfc6266)

---

## 陷阱 2: SQLAlchemy Async + SQLite JSON 字段静默更新失败

> **详见**: [sqlalchemy-json-mutation-fix.md](./sqlalchemy-json-mutation-fix.md)

### 症状

代码逻辑看起来正确，`await db.commit()` 也执行了，但数据库中 JSON 字段始终不更新。没有任何报错，只是"静默失败"。

### 根因

SQLAlchemy 的 `MutableDict` 变更追踪机制在 **async + SQLite** 组合下失效：

1. `output_data` 是 JSON 类型列，默认映射为 `MutableDict`
2. 对 `MutableDict` 做**原位修改**（如 `output_data["key"] = value`）不会触发变更事件
3. `flag_modified()` 在 async 模式下是**沉默的 noop**（不产生效果也不报错）
4. 因此 `db.commit()` 时 ORM 认为对象未变更，跳过 UPDATE

### 解决方案

**黄金法则**: 永远不要原位修改 ORM 读取的 JSON 字段。始终做防御性拷贝后重新赋值：

```python
# ❌ 错误：原位修改（静默失败）
stage.output_data["selected_option_id"] = option_id
await db.commit()

# ❌ 错误：flag_modified 在 async 下无效
from sqlalchemy.orm.attributes import flag_modified
flag_modified(stage, "output_data")
await db.commit()

# ✅ 正确：防御性拷贝 + 重新赋值
output = dict(stage.output_data or {})
output["selected_option_id"] = option_id
stage.output_data = output
await db.commit()
```

### 批量修复范围

全库共 36 处 `flag_modified()` 调用已清理，所有 `output_data or {}` 模式已替换为 `dict(...)`。

---

## 陷阱 3: Nuxt 3 全栈项目预览绑定 127.0.0.1 导致局域网无法访问

### 症状

项目在服务器上构建成功，本机浏览器访问 `http://192.168.1.100:3100` 超时，但 `curl http://localhost:3100` 正常。

### 根因

Nuxt 3 的 `nuxi build` 输出服务器默认绑定 `127.0.0.1`（仅本地回环），不接受外部网络连接。

### 解决方案

启动预览服务器时显式传入 `HOST=0.0.0.0`：

```python
env = os.environ.copy()
env["PORT"] = str(port)
env["HOST"] = "0.0.0.0"  # 关键！
# 同时读取项目 .env 文件中的变量并合并
process = await asyncio.create_subprocess_exec(
    "node", str(server_entry),
    env=env,
    ...
)
```

---

## 陷阱 4: Prisma 数据库初始化在构建流程中缺失

### 症状

Nuxt 全栈项目构建成功，但预览时报数据库表不存在的错误（如 `The table `main.User` does not exist`）。

### 根因

AI 生成的代码包含 `prisma/schema.prisma`，但构建流程只执行了 `npm run build`，没有执行 Prisma 的 schema 生成和数据库推送步骤。

### 解决方案

在 `builder.py` 的 `full_build()` 中，构建完成后检测 `prisma/schema.prisma` 是否存在，若存在则自动执行：

```python
if (project_dir / "prisma" / "schema.prisma").exists():
    await run_command("npx", "prisma", "generate", cwd=project_dir)
    await run_command("npx", "prisma", "db", "push", "--accept-data-loss", cwd=project_dir)
    # 可选: seed 数据
    if (project_dir / "prisma" / "seed.ts").exists():
        await run_command("npx", "prisma", "db", "seed", cwd=project_dir)
```

---

## 维护记录

|| 日期 | 新增陷阱 | 修复状态 |
||------|----------|----------||
|| 2026-04-21 | Content-Disposition 中文编码 | ✅ 已修复 |
|| 2026-04-21 | SQLAlchemy JSON 静默更新失败 | ✅ 已修复 |
|| 2026-04-21 | Nuxt 预览绑定 127.0.0.1 | ✅ 已修复 |
|| 2026-04-21 | Prisma 数据库初始化缺失 | ✅ 已修复 |
|| 2026-04-23 | SSE 聊天历史不持久化 — Python 闭包变量陷阱 | ✅ 已修复 |

---

## 陷阱 5: SSE 流式聊天历史不持久化 — Python 闭包变量陷阱

### 症状

前端 SSE 流正常工作，Network 显示 `POST /sse/chat` → 200 OK + 有效数据流。但：
- 后端日志无任何保存输出
- 数据库 `stage_states.input_data` 只有一条 AI 摘要，用户消息完全丢失
- 最终报错：`UnboundLocalError: cannot access local variable 'chat_history' where it is not associated with a value`

### 根因

Python 闭包变量重赋值陷阱：

```python
# ❌ 错误代码
async def event_generator():
    ...
    chat_history = list(chat_history)  # UnboundLocalError!
    chat_history.append({"role": "user", "content": user_content})
    ...
```

Python 的变量作用域规则：当函数内部有 `变量名 = ...` 赋值语句时，Python 会将该变量标记为**局部变量**。但赋值语句右侧引用同名变量时，该局部变量尚未被赋值。

### 解决方案

使用不同的变量名：

```python
# ✅ 正确代码
async def event_generator():
    local_history = list(chat_history)  # 不同变量名
    ...
    local_history.append({"role": "user", "content": user_content})
    ...
```

### 教训

1. **Python 闭包内禁止对同名变量重新赋值**，包括 `x = list(x)` 等防御性拷贝操作。
2. **防御性拷贝应使用不同变量名**，如 `local_x = list(x)`。
3. **异步 generator 函数尤其危险**，错误发生时 yield 已开始，难以捕获。
