# Stage 7 重构测试报告

**测试日期**: 2026-04-21  
**测试分支**: `feature/complete-stages`  
**测试人员**: 陈先生 + AIWebGen Agent

---

## 1. 测试目标

验证 Stage 7 重构后的以下功能：
1. 代码生成不再触发服务退出（SIGTERM）
2. 构建流程支持 Prisma 数据库初始化
3. 预览服务器支持局域网访问
4. 预览服务器正确加载 .env 环境变量
5. 前端超时时间充足

---

## 2. 测试环境

| 组件 | 版本/配置 |
|------|-----------|
| 后端 | FastAPI + Uvicorn (port 8000) |
| 前端 | Nuxt 3 (port 3000) |
| 数据库 | SQLite (aiwebgen.db) |
| LLM | kimi-for-coding |
| 测试项目 | BlueShop (电商网站) |
| 技术栈 | Nuxt 3 + Prisma + SQLite |

---

## 3. 测试过程

### 3.1 第一次测试 — 服务退出问题排查

**时间**: 15:06 - 15:11

**操作**: 前端点击 Stage 7 "AI 生成代码"

**现象**:
- 后端进程（uvicorn）收到 SIGTERM，exit code 143
- 前端进程（nuxt dev）同时退出，exit code 143
- 退出发生在 CodeAgent iteration 3/25
- 日志显示 graceful shutdown：`INFO: Shutting down`

**分析**:
- 不是代码崩溃（无错误日志）
- 不是 OOM（无 SIGKILL/exit 137）
- 不是用户手动停止
- 疑似 Hermes Gateway 层面的进程管理行为

---

### 3.2 修复测试 — 清理逻辑加强

**修复内容**:

| 文件 | 修复 |
|------|------|
| `main.py` | `_cleanup_stale_previews()` 添加 3100-3999 端口检测，无占用则跳过 `pkill` |
| `preview.py` | `stop_preview()` 添加进程存活性验证，`pkill -P` 前检查 PID 是否存在 |
| `builder.py` | `full_build()` 添加 Prisma 初始化：`generate` + `db push` + `db seed` |
| `preview.py` | `_get_preview_host()` 默认值改为 `0.0.0.0` |
| `preview.py` | 动态预览启动时读取项目 `.env` 文件并传递给子进程 |
| `editor.vue` | `pollTask` 超时从 10 分钟延长至 30 分钟 |

---

### 3.3 第二次测试 — 代码生成

**时间**: 15:37 - 16:04

**结果**:
- ✅ 服务稳定，未触发退出
- ✅ CodeAgent 顺利执行至 iteration 5/25
- ✅ 生成 20 个文件
- ✅ 耗时 1726.9 秒（约 29 分钟）
- ⚠️ 前端超时（原配置 10 分钟不足）

**生成文件列表**:
```
.env
assets/css/main.css
layouts/default.vue
lib/prisma.ts
nuxt.config.ts
package.json
pages/about.vue
pages/cart.vue
pages/contact.vue
pages/index.vue
pages/products/[id].vue
pages/products/index.vue
prisma/dev.db
prisma/schema.prisma
prisma/seed.js
server/api/cart/index.ts
server/api/products/[id].ts
server/api/products/index.ts
tailwind.config.js
```

---

### 3.4 构建测试

**结果**:
- ✅ `npm install` 成功
- ✅ `npx prisma generate` 执行
- ✅ `npx prisma db push --accept-data-loss` 执行
- ✅ `npx prisma db seed` 执行
- ✅ `npx nuxi build` 成功
- ✅ `.output` 目录生成

---

### 3.5 预览测试

**第一次预览（未修复 host）**:
- ❌ 本机 `127.0.0.1:3100` 正常
- ❌ 局域网 `192.168.1.100:3100` 无法访问
- ❌ API 返回 500，错误：`Environment variable not found: DATABASE_URL`

**第二次预览（修复后）**:
- ✅ 局域网 `192.168.1.100:3100` 正常访问
- ✅ API 调用正常，数据库连接成功
- ✅ 页面渲染正常

---

### 3.6 其他修复

**「程序员日记」项目状态修复**:
- 原因：`current_stage` 被重置为 0，所有 stage 状态变为 processing
- 数据：未丢失，output_data 完整
- 修复：手动更新数据库状态标记

---

## 4. 发现的问题

### 4.1 已修复

| 问题 | 严重程度 | 状态 |
|------|----------|------|
| 服务退出 (SIGTERM) | 高 | ✅ 修复 |
| 清理逻辑误杀进程 | 中 | ✅ 修复 |
| 局域网无法访问预览 | 中 | ✅ 修复 |
| 预览缺少 DATABASE_URL | 高 | ✅ 修复 |
| 构建缺少 Prisma 初始化 | 高 | ✅ 修复 |
| 前端超时时间不足 | 中 | ✅ 修复 |

### 4.2 待优化

| 问题 | 说明 |
|------|------|
| 生成时间过长 | Stage 7 全栈生成需 29 分钟，可考虑增加进度反馈（如步骤进度） |
| 前端超时后状态同步 | 超时刷新后需重新拉取 task 状态，用户体验可改善 |

---

## 5. 修改文件清单

```
apps/server/app/core/preview.py       # host 修复 + .env 加载 + stop_preview 安全检查
apps/server/app/core/builder.py       # Prisma 初始化
apps/server/app/main.py               # 清理前端口检测
apps/web/pages/projects/[id]/editor.vue  # 超时延长
```

---

## 6. 结论

Stage 7 重构的核心问题已解决：
1. 服务稳定性验证通过
2. 全栈项目构建 + 预览流程跑通
3. 局域网访问 + 数据库连接正常

可进入下一阶段测试或功能优化。
