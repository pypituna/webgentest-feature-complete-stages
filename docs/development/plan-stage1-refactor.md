# Stage 1 重构：业务信息预填 + AI 专注结构分析

## 问题
当前 Stage 1 流程是"AI 全猜，猜完再让你改"。AI 的 prompt 大量用博客举例，导致即使用户说的是大学官网，输出的 JSON 仍然偏向 blog。

## 新设计思路
**业务信息（business_info）由用户预先填写，AI 不再猜测，专注分析页面结构。**

### 前端改动 (`editor.vue`)
1. **提取 business_info 表单** — 从"分析结果"区域移出，放在右侧面板顶部，始终可见可编辑
2. **独立 state** — `business_info` 用独立 ref 存储（不依赖 `analysisResult`），用户随时可改
3. **分析按钮逻辑不变** — 点击时把当前 business_info 传给后端
4. **分析结果区域** — 移除 business_info 展示，只保留项目类型、页面结构、功能需求、风格指南

### 后端改动 (`stages.py`)
1. **简化 `ANALYZE_SYSTEM_PROMPT`** — 移除 business_info 输出要求，告诉 AI 不需要生成这些字段
2. **移除博客偏向示例** — 所有 prompt 示例改为中性描述
3. **合并逻辑不变** — 后端已有逻辑会保留用户填写的 business_info，AI 只补充空字段（现在 AI 不会输出这些字段了）

## 具体变更清单

### `editor.vue`
| 行 | 改动 |
|----|------|
| ~226 | 右侧面板新增"业务信息"区块（始终可见，在"分析结果"上方） |
| ~256-293 | 从分析结果区移除"关键业务信息"卡片 |
| 1846 | `businessInfo` 新增独立 ref |
| 1990 | `runAnalyze` 发送 `businessInfo.value` 而非 `analysisResult.value?.business_info` |

### `stages.py`
| 行 | 改动 |
|----|------|
| 320-332 | 从 ANALYZE_SYSTEM_PROMPT 的 JSON schema 中移除 `business_info` 字段 |
| 345-351 | 移除关于 site_name/author_name 的 prompt 说明（不再有） |
| 313 | project_type 示例改为中性 |
| 640-648 | 合并逻辑保留（用户传来的 business_info 直接使用） |

## 新的 Stage 1 用户体验
1. 用户在左侧与 AI 聊天描述需求
2. 用户随时可在右侧填写业务信息（网站名、作者、标语等）
3. 点击"生成分析"→ AI 基于聊天记录分析页面结构/功能/风格
4. 分析结果展示：项目类型 + 页面列表 + 功能列表 + 风格指南
5. 业务信息始终是用户填写的，AI 不碰
