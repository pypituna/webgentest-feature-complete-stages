# Phase 3 设计文档：仓库推送与云端部署

> **目标**：实现项目代码一键推送至云端 Git 仓库（GitHub/Gitee/GitCode），并提供友好的用户引导和实时反馈。
> **架构**：纯脚本驱动，非 LLM 参与。
> **最后更新**：2026-04-22

---

## 1. 核心逻辑流程

1. **用户操作**：在 Stage 7 编辑器顶部，点击已激活的「推送仓库」按钮。
2. **UI 响应**：在编辑器下方展开「推送仓库」面板，展示：
   - Git 与云端仓库科普
   - Token 录入指引（含示例 `.env` 字段）
   - 仓库地址输入框 + 推送按钮
   - 实时操作日志流
3. **后端执行**：接收请求 -> 验证配置 -> 执行 Git 流程 -> 返回结果日志。
4. **状态反馈**：UI 展示 `[1/3] 初始化` -> `[2/3] 提交` -> `[3/3] 推送` -> ✅/❌。

---

## 2. 前端设计 (`editor.vue`)

### 2.1 顶部按钮
- Stage 7 顶部导航的「推送仓库」按钮从 `disabled` 改为 `active`（构建后激活）。
- 点击后切换下方面板的显隐状态 `showPushPanel = true`。

### 2.2 推送面板组件 (`<PushRepositoryPanel />`)
- **科普区**：简述 Git 原理、主流平台（Gitee/GitHub/GitCode）。
- **配置区**：
  - `私人令牌 (Token)` 输入框（`type="password"`），支持 Gitee/GitHub Token。
  - `仓库地址 (URL)` 输入框（如 `https://gitee.com/user/repo.git`）。
  - `平台选择` 下拉（自动补全对应 API 规则，可选）。
- **操作区**：「执行推送」按钮，点击触发 API。
- **日志区**：实时滚动显示操作日志。

---

## 3. 后端设计 (`apps/server/`)

### 3.1 Git 核心封装 (`app/core/git.py`)
- `init_repo(project_id: str)`: 若 `.git` 不存在则 `git init`，设置默认分支 `main`。
- `set_remote(project_id: str, url: str)`: 若 remote 不存在则 `add`，存在则 `set-url`。
- `commit_all(project_id: str)`: `git add -A` -> `git commit -m "AIWebGen: Auto-generated project"`。
- `push_to_remote(project_id: str, url: str, token: str)`: 
  - 使用环境变量 `GIT_ASKPASS` 或 URL 嵌入 `https://oauth2:{token}@host` 注入凭证。
  - 检查分支追踪状态，首次使用 `git push -u origin main`，后续 `git push`。
  - 捕获 stdout/stderr 返回给前端。

### 3.2 API 端点 (`stages.py`)
- `POST /api/v1/projects/{project_id}/stages/7/push`
- 接收 `{"token": "...", "remote_url": "..."}`。
- 异步执行 git 流程，返回结构化日志列表 `[{step: "init", status: "ok", msg: "..."}]`。
- 超时设置：60s（推送大项目可能需要时间）。

---

## 4. 安全与边界处理

| 场景 | 处理策略 |
|------|----------|
| 用户无 Token | 提示“请先在平台设置中生成私人令牌” |
| 仓库已存在 `.git` | 跳过 `init`，直接检查 remote 和 commit |
| Remote 地址变更 | 自动执行 `git remote set-url origin <new_url>` |
| 强制推送风险 | **严格禁止** `--force`，仅使用标准 `push` |
| Token 泄露 | 仅内存中使用，不落盘，返回日志中自动过滤/脱敏 |
