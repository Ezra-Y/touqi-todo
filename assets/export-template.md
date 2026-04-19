# export_bundle_template

## manifest
```yaml
export_id: "<uuid>"
exported_at: "<ISO-8601>"
export_scope: "<all|by_recipient|by_topic>"
export_reason: "<threshold_trigger|manual_confirm>"
confirmed_export: true
stage_label: "<phase_checkpoint>"
is_final: false
last_confirmed_at: "<ISO-8601|null>"
summary:
  total_entries: 0
  included_entry_ids: []
  excluded_entry_ids: []
  excluded_reason: "<permission_filtered|scope_filtered|empty>"
stage_summary:
  stage_completion:
    completion_fact_line: "<本次已完成什么：记录数/版本/导出时间>"
  boundary_settlement:
    boundary_confirmation_line: "<权限快照已生成；哪些内容已遮蔽/剔除/未纳入>"
  leave_and_return:
    lightweight_closure_line: "<阶段已安置，现在可以离开>"
    next_review_window_line: "<下一次建议回看窗口>"
guardrails:
  - "no_death_determination"
  - "no_auto_send"
  - "no_legal_effect_claim"
```

## next_review_window
```yaml
start_at: "<ISO-8601>"
end_at: "<ISO-8601>"
reason: "<time_cycle|pending_updates|manual_preference>"
user_line: "<建议在下一次窗口进行复查>"
```

## semantic_shift_insight
```yaml
summary: "<1-2句：先写发生了什么变化，再写这说明什么；无有效变化时输出保守摘要>"
evidence_sources: ["<version_change|tag_shift|recipient_shift>"]
generated_when: "<review_checkpoint|periodic_review|export_fallback>"
tone_guardrail: "<restrained_rights_based_non_preachy>"
source: "<review_snapshot|export_fallback>"
```

## review_snapshot
```yaml
snapshot_source: "<input_review_snapshot|export_fallback_snapshot>"
review_status: "<reviewed|stale|missing|export_fallback>"
reviewed_at: "<ISO-8601>"
progress:
  status: "<organizing|reviewed|ready_for_export|not_ready_for_export>"
  summary_line: "<这次整理到了什么程度>"
boundary:
  status: "<confirmed|needs_confirmation>"
  summary_line: "<当前边界状态>"
next_step:
  action: "<continue_organize|revisit_boundary|optional_export|post_export_revisit>"
  user_line: "<下一步更适合做什么>"
next_review_window:
  start_at: "<ISO-8601>"
  end_at: "<ISO-8601>"
  reason: "<time_cycle|pending_updates|manual_preference>"
  user_line: "<建议在下一次窗口进行复查>"
export_readiness:
  ready: true
  reason: "<ready|needs_review|boundary_pending|manual_export_confirmed_without_review_snapshot>"
  checked_at: "<ISO-8601>"
  user_line: "<当前是否适合导出>"
semantic_shift_insight:
  summary: "<优先来自回看阶段的阶段洞察>"
  evidence_sources: ["<version_change|tag_shift|recipient_shift>"]
  generated_when: "<review_checkpoint|periodic_review|export_fallback>"
  tone_guardrail: "<restrained_rights_based_non_preachy>"
  source: "<review_snapshot|export_fallback>"
```

## entries
```yaml
- entry_id: "<entry_id>"
  version: 1
  title: "<title>"
  content: "<content>"
  content_type: "<message|instruction|asset_note|contact_note|wish|other>"
  recipients: ["<self|family|friend|executor|public>"]
  tags: []
  status: "<organized|archived>"
  completion_ratio: 0
  updated_at: "<ISO-8601>"
```

## changelog
```yaml
- entry_id: "<entry_id>"
  from_version: 1
  to_version: 2
  changed_fields: ["<field_name>"]
  changed_at: "<ISO-8601>"
  changed_by: "<user_id|system_process>"
```

## permissions_snapshot
```yaml
default_policy: "private_owner"
items:
  - entry_id: "<entry_id>"
    visibility: "<private_owner|restricted|public>"
    can_read: ["<role_or_recipient_group>"]
    can_edit: ["<owner_only_or_roles>"]
    can_export: ["<owner_only_or_roles>"]
    can_archive: ["<owner_only_or_roles>"]
    masked_fields: ["<field_name>"]
    removed_fields: ["<field_name>"]
```
