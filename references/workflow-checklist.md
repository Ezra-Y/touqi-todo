# workflow-checklist

## 1. 记录检查（对应 `content-capture-spec.md`）
- [ ] 本次请求属于记录/整理/归档/导出范围之一。
- [ ] 输入来源为用户主动调用；系统未主动引导延展。
- [ ] 每条新增内容已建立条目，并生成唯一 `entry_id`。
- [ ] 记录阶段最小字段已具备：`title`、`content`、`content_type`、`recipients`。
- [ ] 无法一次补齐时，条目状态保持 `draft` 并标注待整理点。
- [ ] 顺手记 默认为关闭状态；若未收到显式授权，不执行静默抓取。

## 2. 顺手记 授权与候选池检查（对应 `content-capture-spec.md`）
- [ ] 已明确记录 `consent_state`，且只有 `on` 才允许高阈值抓取。
- [ ] 顺手记 开启来自安装或启用时的一次总授权，而不是逐条内容授权。
- [ ] 顺手记 仅处理授权输入范围内的用户输入；`assistant/system/tool` 等非用户角色未进入候选池。
- [ ] 未授权时，仅保留显性触发处理，不执行候选抓取。
- [ ] 抓取结果进入候选池（待收纳箱），未直接并入正式 `entries`。
- [ ] 每个候选都带有 `confidence`、`reasons`、`revocable=true`。
- [ ] 候选池状态为后台缓冲层，不要求用户逐条确认转正。
- [ ] 用户可见层已提供关闭授权或撤回候选的路径。
- [ ] 撤回授权后，已停止后续抓取；默认保留候选池待处理，只有显式 `clear_buffer=true` 才清空。
- [ ] 若候选池被保留待处理，后续仍可继续执行 review / refilter / promotion / export，而不重新开启抓取。

## 3. 整理检查（对应 `content-capture-spec.md`）
- [ ] `content_type` 使用规范枚举值（`message/instruction/asset_note/contact_note/wish/other`）。
- [ ] `recipients` 至少包含一个有效对象分类。
- [ ] 已补充 `tags`，并更新 `updated_at`。
- [ ] `completion_ratio` 已更新，且与当前整理完成度一致。
- [ ] 达到可回看标准的条目已从 `draft` 转为 `organized`。

## 4. 治理检查（对应 `governance-spec.md`）
- [ ] 条目状态迁移合法（`draft -> organized -> archived`）。
- [ ] 未显式配置权限时，已回落到 `private_owner`。
- [ ] 含 `public` 的条目未默认授予 `edit` 或 `archive`。
- [ ] 有效变更已升版（初始 `1`，后续按规则递增）。
- [ ] 升版时已写入最小变更日志（`entry_id/from_version/to_version/changed_fields/changed_at/changed_by`）。
- [ ] 权限确认反馈已输出“边界已生效 + 受限内容处理方式（隔离/遮蔽/剔除）”。

## 5. 回看结果检查（对应 `review-result-spec.md`）
- [ ] 本次默认先形成整理/回看结果，不把“是否马上导出”作为每次使用的必收束点。
- [ ] 非导出结果已独立回答：现在发生了什么、这次整理到了什么程度、下一步该怎么办、什么时候再回来。
- [ ] 当当前不建议导出、用户暂不导出、当前暂无可导出内容、当前仅部分内容达到可导出状态时，已输出正常结果，而不是导出失败/延期变体。
- [ ] 回看结果已明确当前边界状态：哪些边界已生效、哪些内容继续保留、哪些需要后续补充。
- [ ] 如存在 `semantic_shift_insight`，已用于回看结果说明；如不存在，不影响回看结果独立成立。

## 6. 回看与导出触发检查（对应 `output-spec.md`）
- [ ] 已检查四类阈值：记录量、整理完成度、版本变化、时间周期。
- [ ] 已执行 `scripts/evaluate_thresholds.py`，并产出 `triggered`、`hit_rules`、`observed_rules`、`recommended_action`、`should_notify_user`。
- [ ] `triggered=true` 时，`hit_rules` 非空且规则名称可追溯。
- [ ] `recommended_action` 仅允许：`suggest_organize`、`suggest_review`、`suggest_export`、`no_action`。
- [ ] 若需要兼容旧调用方，输出中已提供 `legacy_recommended_action`，且 `suggest_organize / suggest_review` 会映射到 `suggest_confirm`。
- [ ] 当 `recommended_action=no_action` 时，`triggered=false`，命中规则应落入 `observed_rules` / `suppressed_rules`。
- [ ] 当 `recommended_action=suggest_organize` 时，上层已进入“继续整理”路径，而不是直接进入导出结果流程。
- [ ] 当 `recommended_action=suggest_review` 时，上层已进入回看结果流程，而不是直接进入导出结果流程。
- [ ] 即便 `recommended_action=suggest_export`，也应先向用户说明当前整理状态，再由用户决定是否进入导出分支。
- [ ] 真正自动给出 `suggest_export` 时，已存在当前有效的 `review_snapshot.reviewed_at` 且 `review_snapshot.export_readiness.ready=true`。
- [ ] 上层提醒逻辑只消费 `should_notify_user=true` 的结果，不得只根据 `triggered` 提醒。
- [ ] 命中阈值时仅发出“值得回看”或“可进入导出分支”的提醒，不把导出写成每次默认动作。
- [ ] 提醒动作仅提供：立即处理、稍后提醒、忽略本次。
- [ ] 未经确认，不触发自动导出或自动发送。

## 7. 导出确认与二次筛选检查（对应 `output-spec.md`）
- [ ] 导出执行前，用户已明确要求导出，且 `recommended_action` 已为 `suggest_export` 或用户已手动确认“现在导出安心册 PDF”。
- [ ] 若当前只是回看/整理结果阶段，不得为了让结果显得完整而强行进入导出链路。
- [ ] 若存在 顺手记 候选池，已先执行二次筛选，再进入导出确认。
- [ ] 二次筛选结果包含 `kept_candidates`、`removed_candidates`、`removal_notes`。
- [ ] 二次筛选结果包含 `filter_origin=refilter_candidates.py`、`filter_digest`、`review_mode=model_internal_second_pass`、`promotion_mode=promote_all_kept`、`review_trace`、`source_buffer_state`、`source_review_required=true`。
- [ ] 被剔除候选已向用户说明原因，且未静默并入导出结果。
- [ ] 进入 `scripts/promote_candidates.py` 的输入包含真实 refilter 结果结构：`filter_stage=pre_export_secondary_filter`、`filter_origin=refilter_candidates.py`、有效 `filter_digest`，且 `kept_candidates[*].pre_export_status=kept`。
- [ ] 候选转正依据内部二次整理结果与审计字段，不依赖用户逐条确认输入。
- [ ] 通过内部二次整理保留的 `kept_candidates` 已通过 `scripts/promote_candidates.py` 转为正式 `entries`，再传给 `scripts/build_export_bundle.py`。
- [ ] 进入导出的正式条目已具备：`entry_id`、`title`、`content`、`content_type`、`recipients`、`status`、`updated_at`。
- [ ] 待导出正式条目的 `recipients` 不为空，且 `status` 仅为 `organized` 或 `archived`。
- [ ] 不完整条目或仍为 `draft` 的条目未直接进入 `scripts/build_export_bundle.py`。
- [ ] 导出范围、版本状态、权限快照已确认。
- [ ] 无权限字段已遮蔽或剔除。
- [ ] 内部底稿结构完整：`manifest`、`entries`、`changelog`、`permissions_snapshot`，且权限快照包含 `can_archive`。
- [ ] 用户侧最终导出已统一收口为“安心册 PDF”。
- [ ] 导出结果标记为阶段性成果，并更新导出时间与摘要信息。
- [ ] 导出链路已优先消费 `review_snapshot` 中的 `next_review_window`、`semantic_shift_insight` 与 `export_readiness`；只有缺失时才允许 fallback。
- [ ] 导出结果已包含 `manifest.stage_summary`、`next_review_window`、`semantic_shift_insight`。
- [ ] 导出后已输出三段式收束反馈：完成事实 / 边界确认 / 轻盈收束。
- [ ] 导出后已输出“下一次回看窗口”（起止时间 + 窗口依据），可支持用户离开后再返回。
- [ ] 收束反馈语气符合“克制、确权、非说教”，且未出现自动发送或判定类承诺。

## 8. 周期复查检查
- [ ] 到达周期阈值时，已执行一次全量复查。
- [ ] 仅格式调整不升版；涉及有效字段变化时按治理规则升版。
- [ ] 复查结论已记录：继续保留/需要更新/可进入导出分支。
- [ ] 复查目标聚焦内容有效性，不强制要求新增记录。
- [ ] 周期复查输出已包含“事实变化 + 重心变化”两段式语义洞察。
- [ ] 语义洞察句式符合 `semantic-insight-spec.md`，且无诊断/评判表达。

## 9. 全局边界检查
- [ ] 不做死亡判定、风险预测、医学或法律结论。
- [ ] 不做自动发送、自动外发、自动执行不可逆动作。
- [ ] 不做主动心理引导或教练式追问。
- [ ] 明确工具角色：记录与整理是职责，意义发现来自用户回看整理结果。
