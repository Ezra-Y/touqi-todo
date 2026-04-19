# output-spec

## 目录
1. [负责范围](#1-负责范围)
2. [阈值规则](#2-阈值规则)
3. [动作建议规则](#3-动作建议规则)
4. [触发后行为（导出分支专用）](#4-触发后行为导出分支专用)
5. [内部底稿层](#5-内部底稿层)
6. [PDF 成品层接口](#6-pdf-成品层接口)
7. [导出规则](#7-导出规则)
8. [导出后置反馈标准](#8-导出后置反馈标准post-export-ux)
9. [evaluate_thresholds 示例](#9-evaluate_thresholds-最小输入输出示例)
10. [边界声明](#10-边界声明)

## 1. 负责范围
- 导出分支触发信号：在达到阈值时提示“可以进入导出分支”。
- 导出确认：由用户决定是否立即导出安心册 PDF。
- 导出前二次筛选：对候选池内容做保留/剔除判断并生成说明。
- 导出规范：定义内部底稿结构与用户成品出口的关系。
- 导出后的阶段结果：定义 PDF 生成后的反馈结构。

边界说明：
- 本规范只负责“用户已进入或准备进入导出分支”的规则。
- 通用回看结果、当前不建议导出、用户暂不导出、当前暂无可导出内容、当前仅部分内容达到可导出状态，统一由 `review-result-spec.md` 承担。

## 2. 阈值规则
默认建议值：
- 记录量阈值：自上次导出后新增条目 `>= 10`。
- 整理完成度阈值：存在条目 `completion_ratio < 60` 且持续 `>= 14` 天。
- 版本变化阈值：`30` 天内同一条目升版 `>= 3` 次。
- 时间周期阈值：距离上次导出或确认 `>= 30` 天。

## 3. 动作建议规则
- `recommended_action` 当前主枚举为：`suggest_organize` / `suggest_review` / `suggest_export` / `no_action`。
- 命中 `completion_ratio_threshold` 时，推荐动作：`suggest_organize`。
- 命中 `record_count_threshold` 或 `version_change_threshold` 任一规则时，默认推荐动作：`suggest_review`。
- 仅命中 `time_cycle_threshold` 时，推荐动作：`suggest_review`。
- 真正自动推荐 `suggest_export`，必须同时满足：
  - 已存在一次当前有效的 `review_snapshot.reviewed_at`
  - `review_snapshot.export_readiness.ready=true`
  - 且本次命中了 `record_count_threshold` 或 `version_change_threshold`
- 未命中任何规则时，推荐动作：`no_action`。
- 上层消费必须以 `should_notify_user` 为准；`triggered=true` 只表示“已达到可提醒条件”。
- 若仅命中过规则但不应提醒，结果应写入 `observed_rules` / `suppressed_rules`，而不是把 `triggered` 置为 `true`。

兼容性说明：
- 当前实现新增 `legacy_recommended_action` 用于兼容旧调用方。
- 映射规则：
  - `suggest_organize` -> `suggest_confirm`
  - `suggest_review` -> `suggest_confirm`
  - `suggest_export` -> `suggest_export`
  - `no_action` -> `no_action`
- 兼容期内，前台若仍只认旧动作语义，必须把 `legacy_recommended_action=suggest_confirm` 解释为“先进入回看结果”，而不是“导出结果的弱变体”。

## 4. 触发后行为（导出分支专用）
- 仅提醒“建议先整理”“建议先回看当前状态”或“可以进入导出分支”。
- 提供：立即处理、稍后提醒、忽略本次。
- 当结果为 `suggest_organize`、`suggest_review` 或 `no_action` 时，上层应转入 `review-result-spec.md` 的非导出结果流程，而不是继续在本规范内兜底。
- 当结果为 `suggest_export` 时，上层也应先向用户说明当前整理状态，再由用户决定是否进入导出分支。
- 未经用户确认，不自动导出，不自动发送。
- 执行导出打包时，输入中必须显式包含 `confirmed_export=true`；该确认代表“现在导出安心册 PDF”。
- 当 `should_notify_user=false` 时，应仅记录 `observed_rules` / `suppressed_rules`，不向用户发提醒。

## 4.1 顺手记 导出前二次筛选
- 当存在 顺手记 候选池且用户进入导出前确认时，必须先做二次筛选。
- 若 `candidate_buffer.buffer_state=retained_after_revoke` 且候选池被用户选择“保留待处理”，可继续对该候选池执行二次筛选；这不等于恢复抓取授权。
- 二次筛选目标：剔除与当前主题无关、置信度不足或线索解释不充分的候选。
- 二次筛选属于模型内部整理，不作为用户逐条确认流程暴露。
- 二次筛选输入最小结构：
  - `consent_state`
  - `candidate_buffer.items`
  - `topic_keywords`
  - `min_export_confidence`
- 二次筛选输出最小结构：
  - `consent_state`
  - `filter_origin`
  - `filter_digest`
  - `kept_candidates`
  - `removed_candidates`
  - `removal_notes`
  - `review_mode`
  - `promotion_mode`
  - `review_trace`
  - `source_buffer_state`
  - `source_review_required`
- `removed_candidates` 必须给出剔除原因，例如：`low_confidence`、`topic_drift`、`weak_evidence`。
- 二次筛选只做净化与归并，不直接触发最终导出。

## 4.2 候选转正式条目（最小闭环）
- `kept_candidates` 本身仍不是正式导出输入。
- 导出进入准备阶段后，必须先调用 `scripts/promote_candidates.py` 将通过内部二次整理的候选转为正式 `entries`。
- `scripts/promote_candidates.py` 最小输入：
  - `filter_stage=pre_export_secondary_filter`
  - `filter_origin=refilter_candidates.py`
  - `filter_digest`
  - `kept_candidates`
  - `review_mode=model_internal_second_pass`
  - `promotion_mode=promote_all_kept`
  - `review_trace`
- `source_buffer_state`
- `source_review_required=true`
- `kept_candidates` 中每个候选都必须带 `pre_export_status=kept`；未通过二次筛选的普通 `candidates` 不得直接转正。
- `scripts/promote_candidates.py` 最小输出：
  - `entries`
  - `changes`
  - `promotion_summary`
- 只有正式 `entries` 才能进入 `scripts/build_export_bundle.py`。
- 这一阶段仍保留结构化治理与审计痕迹，但不要求用户逐条确认候选转正。
- 转正依据来自内部二次整理结果与审计字段，而不是用户逐条确认。

## 4.3 正式条目导出前校验
- `scripts/build_export_bundle.py` 只接受正式 `entries`，不接受缺失核心字段或状态不合格的条目。
- 进入导出前，正式 `entry` 至少应具备：`entry_id`、`title`、`content`、`content_type`、`recipients`、`status`、`updated_at`。
- `recipients` 不能为空。
- `status` 仅允许为 `organized` 或 `archived`；缺失状态不得被默认为 `organized`。
- 任一待导出条目未通过校验时，导出脚本应拒绝打包并返回错误。

## 5. 内部底稿层
### 5.1 内部底稿最小结构
- `manifest`：导出时间、范围、版本摘要。
- `entries`：导出条目内容。
- `changelog`：变更摘要。
- `review_snapshot`：导出分支消费的上游回看结果快照。
- `next_review_window`：导出后的下一次回看窗口。
- `semantic_shift_insight`：优先来自回看阶段、必要时允许导出 fallback 的语义洞察位。
- `permissions_snapshot`：权限快照（含 `can_archive`）。
- `bundle_layer`：固定为 `internal_draft`。
- `target_product`：声明后续成品目标为 `安心册 PDF`。
- `render_contract`：声明下一步进入 PDF 成品层准备。

说明：
- 上述结构是系统内部底稿层，不是用户默认直接面对的最终成品。
- 用户侧最终成品统一为：`安心册 PDF`。
- 本轮仅统一职责，不展开 PDF 版式或章节内容设计。
- `review_snapshot` 用于承接上游回看结果，使导出链路成为下游消费者，而不是重新定义通用结果层。

### 5.1.1 `review_snapshot` 最小结构
- `review_status`
- `reviewed_at`
- `progress.status`
- `progress.summary_line`
- `boundary.status`
- `boundary.summary_line`
- `next_step.action`
- `next_step.user_line`
- `next_review_window`
- `semantic_shift_insight`
- `export_readiness.ready`
- `export_readiness.reason`
- `export_readiness.checked_at`

### 5.2 阶段节点结果呈现结构（固定）
导出完成后，用户可见结果应按以下固定顺序输出：
1. `stage_completion`：这次已完成什么（记录数/版本/时间）。
2. `boundary_settlement`：哪些内容已被保护或安置（遮蔽/剔除/未纳入）。
3. `leave_and_return`：现在可以离开，并给出下一次回看窗口。

该结构用于“安心册 PDF 已生成”的阶段确认，不用于终局表述。

## 6. PDF 成品层接口
- PDF 成品层是用户最终看到的唯一成品层，名称固定为：`安心册`，格式固定为：`PDF`。
- `scripts/build_export_bundle.py` 只负责构建内部底稿，不直接承担最终 PDF 成品输出职责。
- `scripts/prepare_anxince_pdf.py` 负责接收内部底稿，并生成 PDF 成品层所需的渲染载荷。
- `scripts/prepare_anxince_pdf.py` 当前只立接口，不负责最终视觉实现，不展开版式或章节细节。

### 6.1 `prepare_anxince_pdf.py` 最小输入
- `bundle_layer=internal_draft`
- `target_product.name=安心册`
- `target_product.format=pdf`
- `manifest`
- `entries`
- `changelog`
- `review_snapshot`（可选但推荐；存在时应原样下传）
- `next_review_window`
- `semantic_shift_insight`
- `permissions_snapshot`

### 6.2 `prepare_anxince_pdf.py` 最小输出
- `product_layer=pdf_product`
- `product_name=安心册`
- `product_format=pdf`
- `source_export_id`
- `render_status=prepared_for_pdf_renderer`
- `render_contract`
- `product_summary`
- `pdf_payload`

说明：
- `pdf_payload` 是给未来 PDF 渲染器的统一输入，不等于最终视觉成品。
- 用户侧仍只感知一个结果：安心册 PDF。

### 6.3 `render_anxince_pdf.py` 最小输入
- `product_layer=pdf_product`
- `product_name=安心册`
- `product_format=pdf`
- `render_status=prepared_for_pdf_renderer`
- `render_contract.renderer_status=ready_for_pdf_renderer`
- `pdf_payload.document_sections`
- `pdf_payload.plain_text_preview`

### 6.4 `render_anxince_pdf.py` 最小输出
- 一个真实可保存、排版精美的 PDF 文件。
- 使用 reportlab 进行渲染，支持中文字体、封面、页眉页脚与动态颜色标记。
- PDF 页面骨架包含：
  - 封面页（主标题、英文副标题、标语、日期，带有高级装饰元素）
  - 阶段摘要与观察卡片
  - 带有彩色徽章区分的主要内容条目（含对账号密码填写区的适配）
  - 权限与边界表格

## 7. 导出规则
- 时间格式统一为 ISO-8601。
- 无权限字段必须遮蔽或剔除。
- 导出结果默认为阶段性成果，不视为终局版本。
- 导出脚本仅在显式确认信号存在时运行，缺少确认信号应拒绝打包。
- 若使用 顺手记 候选池，导出前必须输出“剔除说明”，明确哪些候选未纳入本次导出及原因。
- `build_export_bundle.py` 当前负责产出 `manifest.stage_summary`、`next_review_window` 与 `generated_when=export_fallback` 的 `semantic_shift_insight` 兜底结果，作为后续安心册 PDF 的内部底稿输入；当上游已存在回看阶段洞察时，导出分支应优先复用该洞察。
- `build_export_bundle.py` 应优先消费 `review_snapshot` 中的 `next_review_window`、`semantic_shift_insight` 与 `export_readiness`；只有缺失时才允许导出 fallback。
- `prepare_anxince_pdf.py` 负责把内部底稿整理成 PDF 成品层载荷；它不做最终视觉渲染，但固定了 PDF 成品层入口。
- `prepare_anxince_pdf.py` 在进入 PDF 成品层时，应只消费导出分支传下来的最终内容；它可以转换导出链路里的内部文案，但不负责重新定义通用结果层。
- `render_anxince_pdf.py` 负责把 PDF 成品层载荷落成最终版 PDF 文件；当前版本使用 reportlab 生成精美排版，若未安装报告插件，则回落到内置纯文本 PDF 渲染器。
- `next_review_window` 与 `semantic_shift_insight` 位于导出结果顶层，不属于 `manifest` 内层字段。

## 8. 导出后置反馈标准（Post-Export UX）
目标：让“安心册 PDF 已生成”被用户感知为“阶段成果已安置”，而不只是内部底稿构建成功。

边界说明：
- 本节只负责“用户已经进入导出分支，并且已经发生导出执行”的结果。
- 通用回看结果与未进入导出分支的状态，见 `review-result-spec.md`。

固定三段结构（按顺序输出）：
1. 完成事实：本次导出已完成，给出记录数、版本状态、导出时间。
2. 边界确认：明确受限内容已按规则遮蔽或剔除，边界已锁定。
3. 轻盈收束：提示“本阶段已完成，可在下一回看窗口再回看”。

标准句式（可直接套用）：
- 完成事实：`本次安心册已生成，共收纳 {count} 条内容，版本快照已生成，导出时间为 {exported_at}。`
- 边界确认：`权限快照已生成；受限内容已按权限规则处理（遮蔽/剔除），当前边界已生效。`
- 轻盈收束：`这一阶段先到这里；你可以在下一次回看窗口再决定是否更新。`

约束：
- 必须克制、确权、非说教。
- 不得出现自动发送承诺、死亡判定、法律效力暗示。

### 8.1 用户可见输出位（导出完成）
用于直接组装“安心册 PDF 生成完成反馈”，字段按顺序出现在用户可见文本中：
- `completion_fact_line`：完成事实句（必填）
- `boundary_confirmation_line`：边界确认句（必填）
- `lightweight_closure_line`：轻盈收束句（必填）
- `next_review_window_line`：下一次回看窗口句（必填）

最小模板（可直接套用）：
- `completion_fact_line`: `本次安心册已生成，共收纳 {count} 条内容，版本 {version_label} 已固化，导出时间为 {exported_at}。`
- `boundary_confirmation_line`: `权限快照已生成；受限内容已按边界规则完成遮蔽/剔除，未授权内容未纳入本次导出。`
- `lightweight_closure_line`: `这一阶段可以先到这里，你随时可以在下一窗口继续更新。`
- `next_review_window_line`: `建议在 {next_window} 再进行一次复查或补充。`

### 8.1.1 已确认导出，但本次未纳入任何正式内容
- 模板：`你已确认本次导出，但当前没有正式内容被纳入安心册 PDF；现有边界设置已保留。`
- 模板：`建议先回到整理与回看主线，补齐内容后再决定是否导出。`

### 8.1.2 已确认导出，但仅纳入部分内容
- 模板：`本次安心册已生成，但仅纳入当前适合导出的部分内容。`
- 模板：`未纳入部分因权限边界、整理完成度或范围限制继续保留。`
- 模板：`如果这一阶段已经够用，你可以先离开；否则建议在下一窗口继续补齐。`

### 8.2 下一次回看窗口规范位
用于稳定表达“何时再回来”，减少终局压迫感。

输出位：
- `next_review_window.start_at`：建议回看窗口起始时间（ISO-8601）。
- `next_review_window.end_at`：建议回看窗口结束时间（ISO-8601）。
- `next_review_window.reason`：窗口依据（`time_cycle` / `pending_updates` / `manual_preference`）。
- `next_review_window.user_line`：用户可见一句话（如：`建议在 2026-05-10 至 2026-05-17 之间进行下一次复查。`）。

约束：
- 必须给出“可返回时间段”，不只给抽象“稍后再看”。
- 仅作回看窗口，不构成自动任务或外部动作承诺。

## 9. evaluate_thresholds 最小输入/输出示例
最小输入示例（`evaluate_thresholds.py --input in.json --output out.json`）：
```json
{
  "now": "2026-04-11T12:00:00+00:00",
  "last_exported_at": "2026-04-01T00:00:00+00:00",
  "review_snapshot": {
    "reviewed_at": "2026-04-10T12:00:00+00:00",
    "export_readiness": {
      "ready": false,
      "reason": "needs_more_review"
    }
  },
  "entries": [
    { "entry_id": "e01", "created_at": "2026-04-02T00:00:00+00:00", "updated_at": "2026-04-02T00:00:00+00:00", "completion_ratio": 80 },
    { "entry_id": "e02", "created_at": "2026-04-02T00:00:00+00:00", "updated_at": "2026-04-02T00:00:00+00:00", "completion_ratio": 80 },
    { "entry_id": "e03", "created_at": "2026-04-02T00:00:00+00:00", "updated_at": "2026-04-02T00:00:00+00:00", "completion_ratio": 80 },
    { "entry_id": "e04", "created_at": "2026-04-02T00:00:00+00:00", "updated_at": "2026-04-02T00:00:00+00:00", "completion_ratio": 80 },
    { "entry_id": "e05", "created_at": "2026-04-02T00:00:00+00:00", "updated_at": "2026-04-02T00:00:00+00:00", "completion_ratio": 80 },
    { "entry_id": "e06", "created_at": "2026-04-02T00:00:00+00:00", "updated_at": "2026-04-02T00:00:00+00:00", "completion_ratio": 80 },
    { "entry_id": "e07", "created_at": "2026-04-02T00:00:00+00:00", "updated_at": "2026-04-02T00:00:00+00:00", "completion_ratio": 80 },
    { "entry_id": "e08", "created_at": "2026-04-02T00:00:00+00:00", "updated_at": "2026-04-02T00:00:00+00:00", "completion_ratio": 80 },
    { "entry_id": "e09", "created_at": "2026-04-02T00:00:00+00:00", "updated_at": "2026-04-02T00:00:00+00:00", "completion_ratio": 80 },
    { "entry_id": "e10", "created_at": "2026-04-02T00:00:00+00:00", "updated_at": "2026-04-02T00:00:00+00:00", "completion_ratio": 80 }
  ],
  "changes": []
}
```

最小输出示例：
```json
{
  "triggered": true,
  "hit_rules": [
    {
      "rule": "record_count_threshold",
      "metric": 10,
      "expected": ">=10"
    }
  ],
  "observed_rules": [
    {
      "rule": "record_count_threshold",
      "metric": 10,
      "expected": ">=10"
    }
  ],
  "suppressed_rules": [],
  "recommended_action": "suggest_review",
  "legacy_recommended_action": "suggest_confirm",
  "should_notify_user": true,
  "notification_decision": "notify_user",
  "action_semantics_version": "review_first_v2",
  "review_context": {
    "review_status": "reviewed",
    "reviewed_at": "2026-04-10T12:00:00+00:00",
    "review_is_current": true,
    "latest_activity_at": "2026-04-02T00:00:00+00:00",
    "export_readiness": {
      "ready": false,
      "reason": "needs_more_review",
      "checked_at": "2026-04-10T12:00:00+00:00",
      "user_line": ""
    }
  },
  "guardrails": [
    "reminder_judgment_only",
    "no_auto_export",
    "no_auto_send",
    "no_death_determination"
  ]
}
```

## 10. 边界声明
- 只做提醒判断，不自动导出。
- 不自动发送到任何外部对象。
- 不做死亡判定或类似结论。
