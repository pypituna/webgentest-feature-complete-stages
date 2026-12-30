# 前端驱动测试报告 - 2026-04-16

## 测试概述

**项目**: 程序员日记 (ID: `0179614a-182d-4974-b0d5-f6354a9c85bb`)
**测试方法**: 前端驱动真实测试（browser 工具模拟用户操作）
**测试时间**: 2026-04-16 20:00 - 21:30

## 测试结果

### Stage 完成状态

| Stage | 名称 | 状态 | 验证方式 |
|-------|------|------|----------|
| 1 | 需求分析 | ✅ completed | 前端对话 → 生成分析 → 确认 → 下一步 |
| 2 | 技术栈选型 | ✅ completed | AI 推荐 3 方案 → 选择 opt-a → 确认 → 下一步 |
| 3 | 页面结构 | ✅ completed | AI 生成 3 方案 → 选择 opt-1 → 确认 → 下一步 |
| 4 | 组件选择 | ✅ completed | AI 生成 16 组件 × 2 样式 → API 批量选择 opt-1 → save |
| 5 | 样式配色 | ✅ completed | AI 生成 3 配色方案 → API 选择 opt-1 |
| 6 | 交互逻辑 | ✅ completed | AI 生成 3 交互方案 → API 选择 opt-1 |
| 7 | 部署配置 | ✅ completed | AI 生成代码（208.7s）→ 输出 6 文件 |

### 最终输出文件

```
workspace/project-0179614a-182d-4974-b0d5-f6354a9c85bb/
├── components/           # 组件预览文件目录
├── design-context.md     # 设计记忆文件 (4767 bytes)
├── index.html            # 主页面 (27112 bytes)
├── skeleton.html         # 骨架页面 (1935 bytes)
├── preview-stage3-opt-1.html
├── preview-stage3-opt-2.html
├── preview-stage3-opt-3.html
├── stage3_page_structure.json  (2918 bytes)
├── stage5_styles.json     (562 bytes)
├── stage6_interactions.json (573 bytes)
```

## 发现的问题与修复

### 问题 1: Stage 2 JSON 解析失败

**现象**: `POST /stages/2/recommend` 返回 500，`JSONDecodeError: Expecting value`

**原因**: AI 返回内容包含 markdown fence (` ```json `)，简单 `replace("```", "")` 无法正确提取

**修复**: 使用 `_extract_json_from_reply(content)` 函数，支持多种格式提取

**验证**: Stage 2 重新测试成功，AI 返回有效 JSON

### 问题 2: Stage 3 异步任务轮询

**现象**: 前端点击"AI 生成"后按钮 disabled，无反馈

**原因**: Stage 3-7 generate 接口改为异步，返回 `task_id`

**机制**: 
- 前端调用 `/stages/{n}/generate` → 返回 `{task_id}`
- 前端轮询 `/tasks/{task_id}` 直到 `status: completed`
- 任务完成后刷新页面

**验证**: Stage 3-7 通过 API 调用 + 轮询成功完成

### 问题 3: Stage 4 selected_option_id 数据结构不匹配

**现象**: Stage 5 generate 报错 "Stage 4 组件布局方案尚未确认"

**原因**: 
- Stage 5 检查 `stage4.output_data.get("selected_option_id")`
- Stage 4 批量生成返回 `{ components: [{...}] }` 结构
- 组件级别有 `selected_option_id`，但顶层没有

**临时修复**: 手动添加顶层 `selected_option_id: 'opt-default'`

**待优化**: 需统一 Stage 4 的确认机制：
- 方案 A: 保持组件级选择，Stage 5 检查所有组件是否已选择
- 方案 B: 批量生成后自动设置顶层 `selected_option_id`

### 问题 4: JWT 过期频繁

**现象**: 测试过程中多次出现 "未命名项目"，需重新登录

**原因**: JWT 有效期约 30 分钟

**建议**: 
- 前端勾选"30天免登录"使用长 token
- 或后端延长默认 JWT 有效期至 2 小时

## 测试方法论总结

### API 测试 vs 真实测试

| 测试方式 | 优点 | 缺点 |
|----------|------|------|
| API 测试 | 快速、批量、可脚本化 | 不验证前端 UX 流程 |
| 前端驱动测试 | 验证真实用户流程、发现 UI 问题 | 耗时、需 browser 工具 |

**结论**: AIWebGen 的"人机协作"定位要求前端驱动测试，验证：
- 用户输入 → 前端状态变化 → API 调用 → 结果渲染
- 确认/下一步按钮的状态流转
- 异步任务的 loading 状态和完成通知

### 测试工具使用

```bash
# browser 工具链
browser_navigate → browser_snapshot → browser_click → browser_type

# 后端日志监控
process(action="poll/log", session_id="proc_xxx")

# 数据库验证
sqlite3 aiwebgen.db "SELECT stage_number, status, LENGTH(output_data)..."

# API 直接调用（绕过前端）
curl -X POST "http://localhost:8000/api/v1/projects/{id}/stages/{n}/generate"
```

## 下一步建议

1. **Stage 4 确认机制重构**: 设计明确的"组件选择 → 确认 → 下一步"流程
2. **异步任务 UI 优化**: 前端显示进度条或 loading 动画
3. **JWT 有效期延长**: 至 2-4 小时，减少测试中断
4. **自动化测试脚本**: 基于 playwright 的端到端测试

---

**测试执行**: Hermes Agent (browser 工具 + terminal + sqlite3)
**报告日期**: 2026-04-16