#!/usr/bin/env python3
"""Build an internal export draft bundle from normalized JSON input."""

from __future__ import annotations

import argparse
import json
import uuid
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any

MASK_TOKEN = "***MASKED***"
CAN_EXPORT_ALLOWLIST = {"owner", "self", "family", "friend", "executor"}
CAN_ARCHIVE_ALLOWLIST = {"owner", "self", "family", "friend", "executor"}
NO_READ_MASK_FIELDS = {"title", "content"}
NO_READ_REMOVE_FIELDS = {"content_type", "recipients", "tags", "status", "completion_ratio", "updated_at"}
MANDATORY_EXPORT_FIELDS = {"entry_id", "version"}
VALID_ENTRY_STATUSES = {"organized", "archived"}
VALID_RECIPIENTS = {"self", "family", "friend", "executor", "public"}


def now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def parse_iso8601(value: Any) -> datetime | None:
    if not isinstance(value, str) or not value.strip():
        return None
    text = value.strip()
    if text.endswith("Z"):
        text = text[:-1] + "+00:00"
    try:
        dt = datetime.fromisoformat(text)
    except ValueError:
        return None
    if dt.tzinfo is None:
        return dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(timezone.utc)


def safe_dict(value: Any) -> dict[str, Any]:
    return value if isinstance(value, dict) else {}


def as_bool(value: Any) -> bool | None:
    if isinstance(value, bool):
        return value
    if isinstance(value, (int, float)):
        return bool(value)
    if isinstance(value, str):
        lowered = value.strip().lower()
        if lowered in {"true", "1", "yes", "y", "on", "ready"}:
            return True
        if lowered in {"false", "0", "no", "n", "off", "not_ready"}:
            return False
    return None


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Build internal export draft JSON.")
    parser.add_argument("--input", required=True, help="Input JSON path.")
    parser.add_argument("--output", required=True, help="Output JSON path.")
    parser.add_argument(
        "--actor",
        default="owner",
        help="Actor id that performs export. Default: owner.",
    )
    parser.add_argument(
        "--scope-value",
        default=None,
        help="Required when export_scope is by_recipient or by_topic.",
    )
    return parser.parse_args()


def load_json(path: Path) -> dict[str, Any]:
    with path.open("r", encoding="utf-8") as f:
        data = json.load(f)
    if not isinstance(data, dict):
        raise ValueError("Input JSON must be an object.")
    return data


def safe_list(value: Any) -> list[Any]:
    if isinstance(value, list):
        return value
    return []


def normalize_entry(entry: dict[str, Any]) -> dict[str, Any]:
    recipients = [str(x).strip() for x in safe_list(entry.get("recipients")) if str(x).strip()]
    content_type_raw = entry.get("content_type")
    updated_at_raw = entry.get("updated_at")
    return {
        "entry_id": entry.get("entry_id", ""),
        "version": int(entry.get("version", 1) or 1),
        "title": str(entry.get("title", "")),
        "content": str(entry.get("content", "")),
        "content_type": str(content_type_raw).strip() if content_type_raw is not None else "",
        "recipients": recipients,
        "tags": [str(x) for x in safe_list(entry.get("tags"))],
        "status": str(entry.get("status", "draft")).strip() or "draft",
        "completion_ratio": int(entry.get("completion_ratio", 0) or 0),
        "updated_at": str(updated_at_raw).strip() if updated_at_raw is not None else "",
        "permission_profile": str(entry.get("permission_profile", "private_owner")),
        "permissions": entry.get("permissions", {}) if isinstance(entry.get("permissions"), dict) else {},
    }


def validate_entry_for_export(entry: dict[str, Any]) -> list[str]:
    errors: list[str] = []
    if not str(entry.get("entry_id", "")).strip():
        errors.append("missing_entry_id")
    if not str(entry.get("title", "")).strip():
        errors.append("missing_title")
    if not str(entry.get("content", "")).strip():
        errors.append("missing_content")
    if not str(entry.get("content_type", "")).strip():
        errors.append("missing_content_type")
    recipients = safe_list(entry.get("recipients"))
    if not recipients:
        errors.append("missing_recipients")
    else:
        invalid_recipients = [str(x) for x in recipients if str(x) not in VALID_RECIPIENTS]
        if invalid_recipients:
            errors.append("invalid_recipients:" + ",".join(sorted(set(invalid_recipients))))
    status = str(entry.get("status", "")).strip()
    if status not in VALID_ENTRY_STATUSES:
        errors.append(f"invalid_status:{status or 'empty'}")
    if not str(entry.get("updated_at", "")).strip():
        errors.append("missing_updated_at")
    return errors


def build_next_review_window(exported_at: datetime) -> dict[str, Any]:
    start_at = exported_at + timedelta(days=30)
    end_at = start_at + timedelta(days=7)
    user_line = (
        f"建议在 {start_at.date().isoformat()} 至 {end_at.date().isoformat()} 之间进行下一次复查。"
    )
    return {
        "start_at": start_at.isoformat(),
        "end_at": end_at.isoformat(),
        "reason": "time_cycle",
        "user_line": user_line,
    }


def normalize_next_review_window(raw: Any, fallback: dict[str, Any]) -> dict[str, Any]:
    candidate = safe_dict(raw)
    if not candidate:
        return fallback
    start_at = parse_iso8601(candidate.get("start_at"))
    end_at = parse_iso8601(candidate.get("end_at"))
    return {
        "start_at": start_at.isoformat() if start_at is not None else str(fallback["start_at"]),
        "end_at": end_at.isoformat() if end_at is not None else str(fallback["end_at"]),
        "reason": str(candidate.get("reason", "")).strip() or str(fallback["reason"]),
        "user_line": str(candidate.get("user_line", "")).strip() or str(fallback["user_line"]),
    }


def build_stage_summary(
    total_entries: int,
    stage_label: str,
    exported_at: str,
    masked_count: int,
    removed_count: int,
    excluded_count: int,
    next_review_window_line: str,
) -> dict[str, Any]:
    if total_entries > 0:
        completion_fact_line = (
            f"本次安心册底稿已准备完成，共收纳 {total_entries} 条内容，阶段 {stage_label} 已固化，导出时间为 {exported_at}。"
        )
    else:
        completion_fact_line = f"本次未形成可导出的安心册底稿；当前阶段边界已保留，导出时间为 {exported_at}。"

    if masked_count or removed_count or excluded_count:
        boundary_confirmation_line = (
            f"权限快照已生成；本次底稿中，{masked_count} 项字段已遮蔽，{removed_count} 项字段已剔除，"
            f"{excluded_count} 条内容未纳入。"
        )
    else:
        boundary_confirmation_line = "权限快照已生成；当前边界已生效，本次导出未发现需要额外遮蔽或剔除的内容。"

    return {
        "stage_completion": {
            "completion_fact_line": completion_fact_line,
        },
        "boundary_settlement": {
            "boundary_confirmation_line": boundary_confirmation_line,
        },
        "leave_and_return": {
            "lightweight_closure_line": "这一阶段可以先到这里，你随时可以在下一窗口继续更新。",
            "next_review_window_line": next_review_window_line,
        },
    }


def build_semantic_shift_insight(
    entries: list[dict[str, Any]],
    changelog: list[dict[str, Any]],
) -> dict[str, Any]:
    evidence_sources_set: set[str] = set()
    version_change_count = 0
    recipient_shift_count = 0
    tag_shift_count = 0
    for change in changelog:
        changed_fields = {str(x) for x in safe_list(change.get("changed_fields"))}
        if changed_fields:
            evidence_sources_set.add("version_change")
            version_change_count += 1
        if "tags" in changed_fields:
            evidence_sources_set.add("tag_shift")
            tag_shift_count += 1
        if "recipients" in changed_fields:
            evidence_sources_set.add("recipient_shift")
            recipient_shift_count += 1
    evidence_sources = sorted(evidence_sources_set)

    if evidence_sources:
        fact_parts: list[str] = []
        meaning_parts: list[str] = []
        if version_change_count:
            fact_parts.append(f"{version_change_count} 条内容发生了有效版本变化")
            meaning_parts.append("这一阶段仍在持续校准与补充")
        if recipient_shift_count:
            fact_parts.append(f"{recipient_shift_count} 条内容调整了接收对象")
            meaning_parts.append("你在重新明确信息边界与交付对象")
        if tag_shift_count:
            fact_parts.append(f"{tag_shift_count} 条内容调整了主题标签")
            meaning_parts.append("整理重心正在发生转移")

        fact_line = "；".join(dict.fromkeys(fact_parts)) or "本次导出记录到了可追溯变化"
        meaning_line = "；".join(dict.fromkeys(meaning_parts)) or "说明这一阶段仍在继续收束整理方向"
        summary = f"本次导出中，{fact_line}。这说明{meaning_line}。"
    else:
        summary = "本次导出以阶段收纳为主，当前未生成足够的变化证据来判断重心迁移。"

    return {
        "summary": summary,
        "evidence_sources": evidence_sources,
        "generated_when": "export_fallback",
        "tone_guardrail": "restrained_rights_based_non_preachy",
        "source": "export_fallback",
    }


def normalize_semantic_shift_insight(raw: Any) -> dict[str, Any] | None:
    candidate = safe_dict(raw)
    summary = str(candidate.get("summary", "")).strip()
    if not summary:
        return None
    return {
        "summary": summary,
        "evidence_sources": [
            str(x).strip()
            for x in safe_list(candidate.get("evidence_sources"))
            if str(x).strip()
        ],
        "generated_when": str(candidate.get("generated_when", "")).strip() or "review_checkpoint",
        "tone_guardrail": str(candidate.get("tone_guardrail", "")).strip()
        or "restrained_rights_based_non_preachy",
        "source": str(candidate.get("source", "")).strip() or "review_snapshot",
    }


def build_review_snapshot(
    raw_snapshot: Any,
    total_entries: int,
    masked_count: int,
    removed_count: int,
    excluded_count: int,
    exported_at: str,
    next_review_window: dict[str, Any],
    semantic_shift_insight: dict[str, Any],
) -> dict[str, Any]:
    snapshot = safe_dict(raw_snapshot)
    progress = safe_dict(snapshot.get("progress"))
    boundary = safe_dict(snapshot.get("boundary"))
    next_step = safe_dict(snapshot.get("next_step"))
    export_readiness = safe_dict(snapshot.get("export_readiness"))
    ready_value = as_bool(export_readiness.get("ready"))
    ready = ready_value if ready_value is not None else total_entries > 0
    if snapshot:
        fallback_ready_reason = "ready" if ready else "needs_review"
        fallback_ready_user_line = (
            "当前内容已达到可导出阶段。" if ready else "当前内容仍建议先回看或继续整理。"
        )
    else:
        fallback_ready_reason = (
            "manual_export_confirmed_without_review_snapshot" if ready else "needs_review"
        )
        fallback_ready_user_line = (
            "本次导出由显式确认触发，当前未附带上游回看快照。"
            if ready
            else "当前内容仍建议先回看或继续整理。"
        )
    if total_entries > 0:
        fallback_progress_status = "ready_for_export"
        fallback_progress_line = f"当前已有 {total_entries} 条正式内容可作为阶段版本留存。"
    else:
        fallback_progress_status = "not_ready_for_export"
        fallback_progress_line = "当前还没有正式内容进入可留版本状态。"
    if masked_count or removed_count or excluded_count:
        fallback_boundary_line = (
            f"当前边界已生效：{masked_count} 项字段已遮蔽，{removed_count} 项字段已剔除，"
            f"{excluded_count} 条内容未纳入本次导出分支。"
        )
    else:
        fallback_boundary_line = "当前边界已生效，本次没有额外需要遮蔽或剔除的内容。"

    return {
        "snapshot_source": str(snapshot.get("snapshot_source", "")).strip()
        or ("input_review_snapshot" if snapshot else "export_fallback_snapshot"),
        "review_status": str(snapshot.get("review_status", "")).strip()
        or ("reviewed" if snapshot else "export_fallback"),
        "reviewed_at": str(snapshot.get("reviewed_at", "")).strip() or exported_at,
        "progress": {
            "status": str(progress.get("status", "")).strip() or fallback_progress_status,
            "summary_line": str(progress.get("summary_line", "")).strip() or fallback_progress_line,
        },
        "boundary": {
            "status": str(boundary.get("status", "")).strip() or "confirmed",
            "summary_line": str(boundary.get("summary_line", "")).strip() or fallback_boundary_line,
        },
        "next_step": {
            "action": str(next_step.get("action", "")).strip() or "post_export_revisit",
            "user_line": str(next_step.get("user_line", "")).strip()
            or "这一阶段可以先到这里；建议按下一次回看窗口再回来复查或补充。",
        },
        "next_review_window": next_review_window,
        "semantic_shift_insight": semantic_shift_insight,
        "export_readiness": {
            "ready": ready,
            "reason": str(export_readiness.get("reason", "")).strip()
            or fallback_ready_reason,
            "checked_at": str(export_readiness.get("checked_at", "")).strip() or exported_at,
            "user_line": str(export_readiness.get("user_line", "")).strip()
            or fallback_ready_user_line,
        },
    }


def match_scope(entry: dict[str, Any], export_scope: str, scope_value: str | None) -> bool:
    if export_scope == "all":
        return True
    if export_scope == "by_recipient":
        return bool(scope_value) and scope_value in entry["recipients"]
    if export_scope == "by_topic":
        return bool(scope_value) and scope_value in entry["tags"]
    return False


def derive_permissions(entry: dict[str, Any]) -> dict[str, Any]:
    profile = entry["permission_profile"] or "private_owner"
    override = entry["permissions"]
    recipients = entry["recipients"]

    can_read = {"owner"}
    can_edit = {"owner"}
    can_export = {"owner"}
    can_archive = {"owner"}
    visibility = "private_owner"

    if profile == "shared_readonly":
        can_read.update(recipients)
        visibility = "restricted"
    elif profile == "shared_editable":
        can_read.update(recipients)
        can_edit.update(r for r in recipients if r != "public")
        visibility = "restricted"
    elif profile == "export_limited":
        if "executor" in recipients:
            can_export.add("executor")
        visibility = "restricted"

    can_read.update(str(x) for x in safe_list(override.get("can_read")))
    can_edit.update(str(x) for x in safe_list(override.get("can_edit")) if str(x) != "public")
    can_export.update(str(x) for x in safe_list(override.get("can_export")) if str(x) in CAN_EXPORT_ALLOWLIST)
    can_archive.update(str(x) for x in safe_list(override.get("can_archive")) if str(x) in CAN_ARCHIVE_ALLOWLIST)
    if isinstance(override.get("visibility"), str):
        visibility = str(override.get("visibility"))

    return {
        "visibility": visibility,
        "can_read": sorted(can_read),
        "can_edit": sorted(can_edit),
        "can_export": sorted(can_export),
        "can_archive": sorted(can_archive),
    }


def apply_field_controls(entry: dict[str, Any], actor: str, can_read: list[str], raw_permissions: dict[str, Any]) -> tuple[dict[str, Any], list[str], list[str]]:
    masked_fields = set(str(x) for x in safe_list(raw_permissions.get("masked_fields")))
    removed_fields = set(str(x) for x in safe_list(raw_permissions.get("removed_fields")))

    if actor != "owner" and actor not in can_read:
        masked_fields.update(NO_READ_MASK_FIELDS)
        removed_fields.update(NO_READ_REMOVE_FIELDS)

    # Required identifiers must remain exportable for traceability.
    removed_fields.difference_update(MANDATORY_EXPORT_FIELDS)
    masked_fields.difference_update(removed_fields)

    exported = {
        "entry_id": entry["entry_id"],
        "version": entry["version"],
        "title": entry["title"],
        "content": entry["content"],
        "content_type": entry["content_type"],
        "recipients": entry["recipients"],
        "tags": entry["tags"],
        "status": entry["status"],
        "completion_ratio": entry["completion_ratio"],
        "updated_at": entry["updated_at"],
    }

    for field in sorted(masked_fields):
        if field in exported:
            exported[field] = MASK_TOKEN
    for field in sorted(removed_fields):
        exported.pop(field, None)

    return exported, sorted(masked_fields), sorted(removed_fields)


def build_bundle(data: dict[str, Any], actor: str, scope_value: str | None) -> dict[str, Any]:
    if data.get("confirmed_export") is not True:
        raise ValueError("Export requires explicit confirmation: set confirmed_export=true.")

    export_scope = str(data.get("export_scope", "all"))
    if export_scope in {"by_recipient", "by_topic"} and not (isinstance(scope_value, str) and scope_value.strip()):
        raise ValueError("scope-value is required when export_scope is by_recipient or by_topic.")
    export_reason = str(data.get("export_reason", "manual_confirm"))
    stage_label = str(data.get("stage_label", "phase_checkpoint"))
    last_confirmed_at = data.get("last_confirmed_at")
    raw_review_snapshot = data.get("review_snapshot")
    entries_raw = safe_list(data.get("entries"))
    changes_raw = safe_list(data.get("changes"))
    exported_at_dt = datetime.now(timezone.utc)
    exported_at = exported_at_dt.isoformat()

    included_entries: list[dict[str, Any]] = []
    permissions_items: list[dict[str, Any]] = []
    included_entry_ids: list[str] = []
    excluded_permission: list[str] = []
    excluded_scope: list[str] = []
    invalid_entries: list[dict[str, Any]] = []
    total_masked_fields = 0
    total_removed_fields = 0

    for index, raw in enumerate(entries_raw):
        if not isinstance(raw, dict):
            continue
        entry = normalize_entry(raw)
        entry_id = entry["entry_id"]
        entry_ref = entry_id or f"entry_index_{index}"

        if not match_scope(entry, export_scope, scope_value):
            if entry_id:
                excluded_scope.append(entry_id)
            continue

        perms = derive_permissions(entry)
        can_export = perms["can_export"]
        if actor != "owner" and actor not in can_export:
            excluded_permission.append(entry_ref)
            continue

        entry_errors = validate_entry_for_export(entry)
        if entry_errors:
            invalid_entries.append(
                {
                    "entry_ref": entry_ref,
                    "errors": entry_errors,
                }
            )
            continue

        exported_entry, masked_fields, removed_fields = apply_field_controls(
            entry=entry,
            actor=actor,
            can_read=perms["can_read"],
            raw_permissions=entry["permissions"],
        )
        included_entries.append(exported_entry)
        included_entry_ids.append(entry_id)
        total_masked_fields += len(masked_fields)
        total_removed_fields += len(removed_fields)
        permissions_items.append(
            {
                "entry_id": entry_id,
                "visibility": perms["visibility"],
                "can_read": perms["can_read"],
                "can_edit": perms["can_edit"],
                "can_export": perms["can_export"],
                "can_archive": perms["can_archive"],
                "masked_fields": masked_fields,
                "removed_fields": removed_fields,
            }
        )

    changelog: list[dict[str, Any]] = []
    included_set = set(included_entry_ids)
    for change in changes_raw:
        if not isinstance(change, dict):
            continue
        if str(change.get("entry_id", "")) not in included_set:
            continue
        changelog.append(
            {
                "entry_id": str(change.get("entry_id", "")),
                "from_version": int(change.get("from_version", 1) or 1),
                "to_version": int(change.get("to_version", 1) or 1),
                "changed_fields": [str(x) for x in safe_list(change.get("changed_fields"))],
                "changed_at": str(change.get("changed_at", now_iso())),
                "changed_by": str(change.get("changed_by", "system_process")),
            }
        )

    excluded_entry_ids = excluded_permission + excluded_scope
    if excluded_permission:
        excluded_reason = "permission_filtered"
    elif excluded_scope:
        excluded_reason = "scope_filtered"
    else:
        excluded_reason = "empty"

    if invalid_entries:
        raise ValueError(
            "Export blocked because formal entries are not ready: "
            + json.dumps(invalid_entries, ensure_ascii=False)
        )

    fallback_next_review_window = build_next_review_window(exported_at_dt)
    review_snapshot_input = safe_dict(raw_review_snapshot)
    next_review_window = normalize_next_review_window(
        review_snapshot_input.get("next_review_window", data.get("next_review_window")),
        fallback=fallback_next_review_window,
    )
    stage_summary = build_stage_summary(
        total_entries=len(included_entries),
        stage_label=stage_label,
        exported_at=exported_at,
        masked_count=total_masked_fields,
        removed_count=total_removed_fields,
        excluded_count=len(excluded_entry_ids),
        next_review_window_line=next_review_window["user_line"],
    )
    semantic_shift_insight = normalize_semantic_shift_insight(
        review_snapshot_input.get("semantic_shift_insight", data.get("semantic_shift_insight"))
    )
    if semantic_shift_insight is None:
        semantic_shift_insight = build_semantic_shift_insight(
            entries=included_entries,
            changelog=changelog,
        )
    review_snapshot = build_review_snapshot(
        raw_snapshot=raw_review_snapshot,
        total_entries=len(included_entries),
        masked_count=total_masked_fields,
        removed_count=total_removed_fields,
        excluded_count=len(excluded_entry_ids),
        exported_at=exported_at,
        next_review_window=next_review_window,
        semantic_shift_insight=semantic_shift_insight,
    )

    return {
        "bundle_layer": "internal_draft",
        "target_product": {
            "name": "安心册",
            "format": "pdf",
            "product_layer": "pdf_product",
        },
        "render_contract": {
            "next_step": "prepare_anxince_pdf.py",
            "renderer_status": "pending_pdf_renderer",
            "content_spec_status": "pending_user_details",
            "layout_spec_status": "pending_user_details",
        },
        "manifest": {
            "export_id": str(uuid.uuid4()),
            "exported_at": exported_at,
            "export_scope": export_scope,
            "export_reason": export_reason,
            "confirmed_export": True,
            "stage_label": stage_label,
            "is_final": False,
            "last_confirmed_at": last_confirmed_at,
            "summary": {
                "total_entries": len(included_entries),
                "included_entry_ids": included_entry_ids,
                "excluded_entry_ids": excluded_entry_ids,
                "excluded_reason": excluded_reason,
            },
            "stage_summary": stage_summary,
            "guardrails": [
                "no_death_determination",
                "no_auto_send",
                "no_legal_effect_claim",
            ],
        },
        "entries": included_entries,
        "changelog": changelog,
        "review_snapshot": review_snapshot,
        "next_review_window": next_review_window,
        "semantic_shift_insight": semantic_shift_insight,
        "permissions_snapshot": {
            "default_policy": "private_owner",
            "items": permissions_items,
        },
    }


def main() -> None:
    args = parse_args()
    data = load_json(Path(args.input))
    bundle = build_bundle(data, actor=args.actor, scope_value=args.scope_value)
    output_path = Path(args.output)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    with output_path.open("w", encoding="utf-8") as f:
        json.dump(bundle, f, ensure_ascii=False, indent=2)
        f.write("\n")


if __name__ == "__main__":
    main()
