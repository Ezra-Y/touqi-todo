# final-consistency-checklist

## 1. 目的与范围
用于结构返工第 1-4 轮收口：确认主线、结果层、导出分支、语义洞察、运行时动作与验收标准不再回到 export-first。

适用文档：
- `README.md`
- `SKILL.md`
- `interaction-tone-spec.md`
- `review-result-spec.md`
- `semantic-insight-spec.md`
- `post-export-ux-spec.md`
- `content-capture-spec.md`
- `output-spec.md`
- `workflow-checklist.md`

## 2. 最终一致性检查清单
### 2.1 主线定位
- [x] README / SKILL 默认主线已明确为“记录 -> 整理 -> 边界确认 -> 回看结果”。
- [x] 首次使用路径不要求先判断“能不能导出”。
- [x] 导出已被定义为按需分支，而不是默认收束点。

### 2.2 术语一致性
- [x] `隔离/遮蔽/剔除` 三词定义一致，且用于用户可见文案。
- [x] `阶段成果` 与 `阶段节点` 均被定义为“非终局”。
- [x] `回看窗口` 作为统一术语，未与“提醒窗口”混用。

### 2.3 语调一致性
- [x] 用户可见模板符合“克制、确权、非说教”。
- [x] 禁用语边界一致：不做死亡判定、不做自动发送、不做法律效力暗示。

### 2.4 非导出结果独立性
- [x] `review-result-spec.md` 已承接“当前不建议导出 / 用户暂不导出 / 当前暂无可导出内容 / 当前仅部分内容达到可导出状态”等非导出主场。
- [x] 非导出结果被定义为正常完成态，而不是导出失败、导出延期或导出前置工序的变体。
- [x] 非导出结果与导出结果都能独立回答：现在发生了什么、这次整理到了什么程度、下一步该怎么办、什么时候再回来或是否可以先离开。

### 2.5 语义洞察归属
- [x] `semantic_shift_insight` 的规范归属已前移到整理/回看阶段，不再只以导出后生成作为默认定义。
- [x] 导出链路被约束为复用或 fallback 该洞察，而不是重新定义其产品归属。

### 2.6 顺手记 边界收口
- [x] 顺手记 默认为关闭状态，未被描述为常开监听。
- [x] 顺手记 仅在用户显式授权后启用。
- [x] 顺手记 仅处理授权范围内的用户输入，不扩展到未授权内容。
- [x] 顺手记 支持撤回授权，且撤回后停止后续抓取。
- [x] 顺手记 候选内容先进入待收纳缓冲，不直接进入正式库。

### 2.7 导出分层一致性
- [x] `build_export_bundle.py` 被定义为内部底稿构建器，而不是最终用户成品出口。
- [x] `prepare_anxince_pdf.py` 被定义为 PDF 成品层入口或中间渲染层接口。
- [x] 用户侧最终成品只保留“安心册 PDF”。
- [x] `output-spec.md` 与 `post-export-ux-spec.md` 已收缩为导出专项文档，不再代管通用结果层。

### 2.8 基础版 PDF 输出
- [x] 已存在可运行的基础版 PDF 输出链路。
- [x] 基础版 PDF 至少包含标题、阶段摘要、主要内容、权限摘要、回看窗口。
- [x] 当前文档明确：基础版 PDF 已可生成，但内容细节和视觉样式仍可继续迭代。

### 2.9 前台入口与动作词
- [x] README 首屏已优先告诉用户“现在可以做什么”，且默认动作不再以导出为主。
- [x] README 已提供以“记录 / 整理 / 回看”为主的动作型开始句。
- [x] SKILL 入口与 `interaction-tone-spec.md` 已优先使用“记一条 / 整理一下 / 给谁看 / 回看一下 / 需要时再导出”这类动作词。

### 2.10 反导出中心回归检查
- [x] `workflow-checklist.md` 已明确要求“非导出结果也必须独立成立”。
- [x] `output-spec.md` 不再继续代管“当前不建议导出 / 用户暂不导出”等非导出主场。
- [x] `post-export-ux-spec.md` 不再承担通用结果层。

### 2.11 运行时动作语义
- [x] `scripts/evaluate_thresholds.py` 已支持 `suggest_organize`、`suggest_review`、`suggest_export`、`no_action`。
- [x] 记录量 / 版本变化默认先导向 `suggest_review`，不再直接优先导向 `suggest_export`。
- [x] 自动给出 `suggest_export` 时，已受“当前有效回看 + export readiness”约束。
- [x] 已提供 `legacy_recommended_action` 兼容层，避免旧调用方直接断裂。

### 2.12 导出链路下游化
- [x] 导出链路已具备最小 `review_snapshot` 承接结构。
- [x] `build_export_bundle.py` 已优先复用上游 `review_snapshot` 中的 `next_review_window` 与 `semantic_shift_insight`，仅在缺失时 fallback。
- [x] `prepare_anxince_pdf.py` 已作为导出分支消费者，只下传并消费最终 bundle 内容，不再承担通用结果层定义职责。

## 3. 遗留问题表（非本轮）
1. 兼容层仍保留 `legacy_recommended_action=suggest_confirm` 映射，后续如上层全部切到新动作语义，可再移除。
2. `semantic_shift_insight` 虽已支持 review-first 归属与导出复用，但上游独立回看快照的生产链路仍未完全实现自动化。
3. `next_review_window` 的默认计算策略仍为规范位，未形成统一算法说明。
4. 尚未进行多角色实测（PM/Reviewer/Tester）的一次端到端文案抽样验收。

## 4. 后续迭代池（非本期项）
- 清理兼容层，让前后台都只消费 review-first 动作枚举。
- 让上游回看结果快照形成独立产出链路，而不是仅由导出链路做消费/兜底。
- 继续细化 `export_readiness` / `review_readiness` 的统一算法与表达。
- 增加一份跨文档术语与结果卡索引页，便于后续迭代统一检索。
