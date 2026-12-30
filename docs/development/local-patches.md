# Hermes 本地 Patches

> **说明**: 本文档记录对 `~/.hermes/hermes-agent/` 的本地修改。这些修改只在本地生效，不会推送到 NousResearch 上游。
> 
> **重启后自动加载**: Hermes gateway 重启时会自动加载 `~/.hermes/hermes-agent/` 下的代码。

---

## Patch 清单

### 2026-04-21: Terminal 卡死防范与进程清理优化

**背景**: 近期发生 10+ 次 `Agent idle for 1800s` terminal 卡死，根因是 `bash -c` 中 `&` 启动后台进程导致 bash 永久阻塞。

**修改文件**:

| 文件 | 修改内容 |
|------|---------|
| `tools/terminal_tool.py` | `FOREGROUND_MAX_TIMEOUT` 600→300，新增 `_has_background_operator()` 检测 `&` ，前台命令含 `&` 时拒绝并提示用 `background=true` |
| `tools/process_registry.py` | `_terminate_host_pid()` 和 `kill_process()` 添加 `pkill -P {pid}` 清理子进程保险 |

**详细说明**:

#### 1. `terminal_tool.py` - 前台超时与 `&` 检测

```python
# 修改前
FOREGROUND_MAX_TIMEOUT = int(os.getenv("TERMINAL_MAX_FOREGROUND_TIMEOUT", "600"))

# 修改后
FOREGROUND_MAX_TIMEOUT = int(os.getenv("TERMINAL_MAX_FOREGROUND_TIMEOUT", "300"))
```

新增函数 `_has_background_operator(command)`:
- 精确检测单个 `&` 作为后台操作符
- 排除 `&&`（逻辑与）、引号内的 `&`、`&>` 重定向

在 `terminal_tool()` 函数中，前台命令执行前检查：
```python
if not background and _has_background_operator(command):
    return json.dumps({
        "error": "Command contains background operator '&'. Use terminal(background=True)..."
    })
```

#### 2. `process_registry.py` - 子进程清理

在 `_terminate_host_pid()` 中，killpg 后添加：
```python
subprocess.run(["pkill", "-P", str(pid)], capture_output=True, timeout=3)
```

在 `kill_process()` 中，local process kill 后同样添加 `pkill -P` 保险。

**验证方法**:
```bash
# 测试 1: 前台命令含 & 应被拒绝
terminal(command="sleep 10 &")
# 预期输出: "Command contains background operator '&'..."

# 测试 2: process kill 后子进程应被清理
process(action="kill", session_id="proc_xxx")
# 然后检查: ps aux | grep -E "node|uvicorn" | grep -v grep
```

---

## 应用方法

这些 patches 存放于 `~/.hermes/hermes-agent/` 目录，重启 gateway 后自动生效：

```bash
sudo /home/chenjiety/.local/bin/hermes gateway restart --system
```

如需恢复原始代码，可以直接编辑对应文件删除修改部分，重启后恢复。

---

## Stage 7 重构与代码审核修复 (2026-04-21)

**背景**: 子代理审核 Stage 7 重构代码，发现 3 个严重级 + 5 个重要级问题，已全部修复。

### 修复清单

| 问题 | 等级 | 文件 | 修复内容 |
|------|------|------|---------|
| C1: `_find_free_port` 端口竞争条件 | 严重 | `preview.py` | `connect_ex` 改为 `bind`直接占用端口，消除 TOCTOU 窗口 |
| C2: `stop_preview` 进程清理顺序 | 严重 | `preview.py` | 先 `proc.kill()` 父进程，再 `pkill -P` 子进程，避免误杀 uvicorn 进程组 |
| C3: download 文件名未消毒 | 严重 | `stages.py` | `re.sub(r"[^\w\-_]", "_", project.name)` 消毒文件名 |
| I1: install 失败无日志 | 重要 | `builder.py` | install 失败时返回 `stdout`/`stderr` 字段 |
| I2: tech_stack 默认值不一致 | 重要 | `builder.py` | 统一默认值为 `"nuxt-static"` |
| I3: 未构建暴露源码 | 重要 | `preview.py` | 不存在构建输出时抛出 `RuntimeError` |
| I4: 重启进程泄漏 | 重要 | `main.py` | 启动/关闭时清理残留预览进程 |
| I5: 重复导入 get_db | 重要 | `stages.py` | 只保留一处导入 |

### 关键代码变更

**preview.py - 端口分配**:
```python
def _find_free_port(start: int = _PORT_START, end: int = _PORT_END) -> int:
    for port in range(start, end + 1):
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
            s.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
            try:
                s.bind(("127.0.0.1", port))  # 直接占用，而不是探测
                return port
            except OSError:
                continue
```

**preview.py - 进程停止**:
```python
async def stop_preview(project_id: str) -> dict:
    # 1. 先 kill 父进程
    proc.kill()
    await asyncio.wait_for(proc.wait(), timeout=3)
    
    # 2. 再清理子进程
    await asyncio.create_subprocess_shell(f"pkill -P {pid}")
```

**stages.py - 文件名消毒**:
```python
import re
safe_name = re.sub(r"[^\w\-_]", "_", (project.name or "project"))
filename = f"{safe_name}-{project_id[:8]}.zip"
```

**main.py - 进程泄漏保护**:
```python
@asynccontextmanager
async def lifespan(app: FastAPI):
    await _cleanup_stale_previews()  # 启动时清理
    yield
    await _cleanup_all_previews()     # 关闭时清理
```

