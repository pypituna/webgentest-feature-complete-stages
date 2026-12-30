# AIWebGen 开发协议与工作流程

> 本文档记录智能体 (Agent) 协作开发 AIWebGen 项目的约定与防护机制。  
> 创建时间：2026-04-14  
> 分支：`feature/complete-stages`

---

## 1. 分支策略

- **主分支**：`master` — 保持稳定、可运行的代码
- **开发分支**：`feature/complete-stages` — 完成后续 Stage 开发
- **推送规则**：每完成一个 Stage，必须提交并推送到远程分支

---

## 2. 开发节奏

按照原计划顺序开发（非时间约束）：

```
Foundation → Stage 1 → Stage 2 → Stage 3 → Stage 4 → Stage 5 → Stage 6 → Stage 7 → Preview/Deploy
```

**每个 Stage 的标准节奏**：
1. 代码实现
2. 更新 `docs/development/progress.md`
3. 一个 commit（代码 + 文档一起）
4. 推送到 `feature/complete-stages`
5. 显式汇报进度并暂停

---

## 3. 打断与恢复机制

### 3.1 如何打断

用户随时可以发消息询问进度、提出问题、修改需求。

### 3.2 打断后如何恢复

每个 Stage 结束时都会落地为一个 commit，包含：
- 完整的代码变更
- 更新的进度文档

因此无论何时打断，新的 Agent 调用都可以通过以下方式恢复：
1. 读取 `docs/development/progress.md` 确定当前进度
2. 读取 git log 确定已完成的 Stage
3. 从下一个未完成的 Stage 继续

---

## 4. Agent 死循环防护

### 4.1 Hermes 平台层面

| 机制 | 说明 |
|------|------|
| `max_iterations=90` | 单次调用最多 90 个 tool call，超过强制终止 |
| Token 预算 | 耗尽时强制收敛 |
| 审批白名单 | 危险命令需人工确认 |
| 超时控制 | 每个 tool 默认 180s 超时 |

### 4.2 开发层面自我约束

1. **Stage 边界硬切割**  
   每个 Stage 完成后必须 commit + push + 汇报，不能连续无限滚进。

2. **三次原则**  
   同一个文件连续修改 3 次仍未通过测试：
   - 立即停止修改
   - 向用户汇报当前状态和错误
   - 请求人工介入

3. **增量验证**  
   每写完一个 API 或模块，立即用 `TestClient` 或简单测试验证，不堆积到后面一次调试。

4. **显性进度报告**  
   每完成一个子任务，在回复中显式列出：
   ```
   ✅ Database models created
   ⏳ AI Provider implementing...
   ⏳ API routes pending...
   ```

5. **优先使用 execute_code**  
   文件操作、代码生成、测试验证优先用 `execute_code`，减少因 `terminal` 审批导致的上下文堆积。

### 4.3 紧急打断指令

用户发送以下内容时，Agent 立即执行：
```
停！现在什么状态？保存进度，commit 推送。
```

响应动作：
1. 保存当前已完成的代码
2. 更新 `docs/development/progress.md`
3. commit + push
4. 汇报确切状态（完成了什么、卡在哪里、下一步计划）

---

## 5. Commit 规范

- **频率**：每完成一个 Stage 一个 commit
- **范围**：代码 + 相关文档一起提交
- **格式**：`feat(stageX): 简短描述`
  - 例如：`feat(foundation): 实现 AI Provider 模块和数据库模型`
  - 例如：`feat(stage1): 实现需求分析 API，支持文本和 UI 图片输入`

---

## 6. 文档更新要求

每个 Stage 必须更新 `docs/development/progress.md`，记录以下内容：
- 当前完成的 Stage
- 实现的关键 API/模块
- 遇到的问题和解决方案
- 下一个 Stage 计划

---

## 7. 当前任务状态

| Stage | 状态 | 说明 |
|-------|------|------|
| Phase 1 | ✅ 完成 | 基础环境搭建，项目可运行 |
| Phase 2 | ✅ 完成 | Foundation 层：AI Provider + DB Models |
| Phase 3 | ✅ 完成 | Stage 1-7 逐层开发全部实现并推送 |
| Phase 4 | ✅ 完成 | E2E 全链路测试与边界 case 测试通过 |
| Phase 5 | ⬜ 待开发 | 部署与交付：Vercel 扩展、文档完善、README 更新 |
