# Plan: AI 协作工作流改造 + CodeAgent 工具链接入

> **计划日期**: 2026-04-14  
> **负责人**: AIWebGen Team  
> **目标**: 将 Stage 2→7 改造为 Hermes Agent 式的 AI 协作工作流，AI 具有工具调用权直接操作本地工作区，每个 Stage 都有聊天窗口和预览能力。

---

## 阶段一：后端 AI 工具链和 CodeAgent

**状态**: 已完成

**任务清单**:
- [x] 创建 `app/tools/file_tool.py`：write_file, read_file, list_files
- [x] 创建 `app/tools/terminal_tool.py`：run_terminal (带命令白名单校验)
- [x] 创建 `app/agent/code_agent.py`：轻量 Agent 循环，支持 OpenAI tools 调用
- [x] 验证语法通过

**文档补充**:
- [ ] 需要新增 `docs/architecture/04-code-agent.md` (延后到整体稳定后)

---

## 阶段二：Stage 2 聊天 + 多方案推荐升级

**状态**: 已完成

**任务清单**:
- [x] 后端 `stages.py` 增加 `POST /2/chat`，聊天记录持久化到 `output_data.messages`
- [x] `重新生成推荐` 时将 `messages` 作为上下文传入 AI
- [x] 前端 `editor.vue` Stage 2 改为左右分栏布局（左聊天右卡片）
- [x] 更新 `M02-tech-stack-selection.md`
- [x] 更新 `progress.md`

---

## 阶段三：Stage 3 聊天 + 多方案页面结构

**状态**: 已完成

**任务清单**:
- [x] 后端 `stages.py` 改造 `/3/generate` 返回 `options`
- [x] 后端新增 `POST /3/select` 和 `POST /3/chat`
- [x] 前端 `editor.vue` Stage 3 改为三栏布局（左聊天中页面右编辑+方案卡片）
- [x] 更新 `M03-page-structure.md`
- [x] 更新 `progress.md`

---

## 阶段四：Stage 7 CodeAgent 代码生成

**状态**: 已完成

**完成后端变更**:
- [x] `Stage7Output` / `Stage7GenerateResponse` 增加 `messages`, `agent_reply`, `tool_calls`
- [x] `GET /7` 返回 `messages`
- [x] `POST /7/generate` 改为调用 `CodeAgent`，不再走 `codegen.py` 模板
- [x] `POST /7/chat` 新增，聊天内容约束在代码/构建/部署范围

**完成前端变更**:
- [x] `editor.vue` Stage 7 改为左右分栏（左聊天右预览/操作）
- [x] 增加 `stage7Messages`, `sendStage7Chat`
- [x] `生成代码`按钮调用后显示 `agent_reply` 和文件列表
- [x] 在右侧增加 iframe 预览窗口
- [x] 保留 `构建`、`启动预览`、`停止预览` 功能

**更新文档**:
- [x] 新增 `M07-deployment-config.md`
- [x] 更新 `progress.md`

---

## 阶段五：倒推改造 Stage 4/5/6

**状态**: 已完成

**每个 Stage 的改造模式统一**:
- 后端: 增加 `/chat`、`/select` 端点，改造 `/generate` 返回 2-3 个方案
- 前端: 左聊天 + 右方案卡片网格，选择后进入编辑器
- 文档: 更新 `progress.md` 对应 Stage 段落

**原则**: 采用与 Stage 3 相同的协作模式，每个 Stage 都有聊天窗口 + 方案选择/编辑

**抽象目标**:
- Stage 4: AI 根据页面结构生成 Section/Component 方案，用户选择后写入 `output_data`
- Stage 5: AI 生成样式方案（主题色、字体、CSS 变量），用户选择/修改后写入
- Stage 6: AI 生成交互方案（事件、动画、状态），用户选择/修改后写入

**具体执行顺序**:
1. Stage 4 后端 API: 增加 chat + generate (返回 options) + select
2. Stage 4 前端面板: 左聊天右组件方案选择
3. Stage 5 后端 API: 同理
4. Stage 5 前端面板: 左聊天右样式方案/预览
5. Stage 6 后端 API: 同理
6. Stage 6 前端面板: 左聊天右交互方案/预览

---

## 阶段六：静态站点预览优化

**状态**: 待评估

**问题**:
- 当前 `builder.py` 调用 `npx nuxi generate` 产出 `dist/` 目录
- `预览` 服务器目前可能指向 `.output/public/`

**验证项**:
- [ ] 确认 `nuxi generate` 后的静态文件位置
- [ ] 确认预览服务器能正确打开这些文件
- [ ] 如果出现 `nuxt.config.ts` 配置问题（如 baseURL、ssr 设置），在 `code_agent.py` 的 prompt 中约束

---

## 风险与应对

| 风险 | 应对措施 |
|------|----------|
| CodeAgent 工具调用失败 | 检查工具返回的 JSON，让 AI 自我修正 |
| LLM 生成的代码无法构建 | 在前端显示 `buildLog`，用户可在 chat 中反馈修改 |
| 上下文压缩导致连贯性丧失 | 每完成一个 Stage 就 commit+push |
| 预览服务器端口冲突 | `预览` 端口由后端动态分配（已存在该逻辑） |

---

## 下一步动作

1. **提交已完成的后端代码**
2. **完成 Stage 7 前端面板改造**
3. **更新文档并提交**
4. 等待用户确认切换到 qwen3.6-plus 后，继续阶段五
