#!/usr/bin/env python3
"""Evaluate reminder thresholds for organize/review/export suggestions."""

from __future__ import annotations

import argparse
import json
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any

DEFAULT_THRESHOLDS = {
    "record_count_min": 10,
    "completion_ratio_max": 60,
    "completion_stale_days": 14,
    "version_change_window_days": 30,
    "version_change_min": 3,
    "time_cycle_days": 30,
}


def now_utc() -> datetime:
    return datetime.now(timezone.utc)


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


def safe_list(value: Any) -> list[Any]:
    return value if isinstance(value, list) else []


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


def load_json(path: Path) -> dict[str, Any]:
    with path.open("r", encoding="utf-8") as f:
        data = json.load(f)
    if not isinstance(data, dict):
        raise ValueError("Input JSON must be an object.")
    return data


def merge_thresholds(raw: Any) -> dict[str, int]:
    merged = dict(DEFAULT_THRESHOLDS)
    if isinstance(raw, dict):
        for key in merged:
            if key in raw:
                try:
                    merged[key] = int(raw[key])
                except (TypeError, ValueError):
                    pass
    return merged


def count_new_entries(entries: list[dict[str, Any]], last_exported_at: datetime | None) -> int:
    if last_exported_at is None:
        return len(entries)
    count = 0
    for entry in entries:
        created = parse_iso8601(entry.get("created_at"))
        if created is None:
            continue
        if created > last_exported_at:
            count += 1
    return count


def has_stale_low_completion(entries: list[dict[str, Any]], now: datetime, completion_ratio_max: int, stale_days: int) -> bool:
    cutoff = now - timedelta(days=stale_days)
    for entry in entries:
        try:
            ratio = int(entry.get("completion_ratio", 0))
        except (TypeError, ValueError):
            ratio = 0
        if ratio >= completion_ratio_max:
            continue
        observed_at = parse_iso8601(entry.get("updated_at")) or parse_iso8601(entry.get("created_at"))
        if observed_at is not None and observed_at <= cutoff:
            return True
    return False


def has_high_version_change(changes: list[dict[str, Any]], now: datetime, window_days: int, min_changes: int) -> bool:
    cutoff = now - timedelta(days=window_days)
    counter: dict[str, int] = {}
    for change in changes:
        changed_at = parse_iso8601(change.get("changed_at"))
        if changed_at is None or changed_at < cutoff:
            continue
        entry_id = str(change.get("entry_id", "")).strip()
        if not entry_id:
            continue
        try:
            from_v = int(change.get("from_version", 1))
            to_v = int(change.get("to_version", 1))
        except (TypeError, ValueError):
            continue
        if to_v <= from_v:
            continue
        counter[entry_id] = counter.get(entry_id, 0) + (to_v - from_v)
        if counter[entry_id] >= min_changes:
            return True
    return False


def cycle_days_since(last_exported_at: datetime | None, last_confirmed_at: datetime | None, now: datetime) -> int | None:
    if last_exported_at is None and last_confirmed_at is None:
        return None
    if last_exported_at is None:
        baseline = last_confirmed_at
    elif last_confirmed_at is None:
        baseline = last_exported_at
    else:
        baseline = max(last_exported_at, last_confirmed_at)
    if baseline is None:
        return None
    return max(0, (now - baseline).days)


def latest_activity_at(entries: list[dict[str, Any]], changes: list[dict[str, Any]]) -> datetime | None:
    latest: datetime | None = None
    for entry in entries:
        candidates = [
            parse_iso8601(entry.get("updated_at")),
            parse_iso8601(entry.get("created_at")),
        ]
        for candidate in candidates:
            if candidate is None:
                continue
            if latest is None or candidate > latest:
                latest = candidate
    for change in changes:
        changed_at = parse_iso8601(change.get("changed_at"))
        if changed_at is None:
            continue
        if latest is None or changed_at > latest:
            latest = changed_at
    return latest


def normalize_export_readiness(raw: Any, fallback_checked_at: datetime) -> dict[str, Any]:
    readiness = safe_dict(raw)
    explicit_ready = as_bool(readiness.get("ready"))
    if explicit_ready is None:
        explicit_ready = as_bool(raw)
    ready = bool(explicit_ready) if explicit_ready is not None else False
    reason = str(readiness.get("reason", "")).strip() or ("ready" if ready else "needs_review")
    checked_at = parse_iso8601(readiness.get("checked_at")) or fallback_checked_at
    user_line = str(readiness.get("user_line", "")).strip()
    return {
        "ready": ready,
        "reason": reason,
        "checked_at": checked_at.isoformat(),
        "user_line": user_line,
    }


def normalize_review_context(
    data: dict[str, Any],
    now: datetime,
    entries: list[dict[str, Any]],
    changes: list[dict[str, Any]],
) -> dict[str, Any]:
    review_snapshot = safe_dict(data.get("review_snapshot"))
    reviewed_at = (
        parse_iso8601(review_snapshot.get("reviewed_at"))
        or parse_iso8601(review_snapshot.get("review_completed_at"))
        or parse_iso8601(data.get("last_reviewed_at"))
    )
    latest_activity = latest_activity_at(entries, changes)
    review_is_current = reviewed_at is not None and (
        latest_activity is None or reviewed_at >= latest_activity
    )
    export_readiness = normalize_export_readiness(
        review_snapshot.get("export_readiness", data.get("export_readiness")),
        fallback_checked_at=reviewed_at or now,
    )
    review_status = str(review_snapshot.get("review_status", "")).strip()
    if not review_status:
        if review_is_current:
            review_status = "reviewed"
        elif reviewed_at is not None:
            review_status = "stale"
        else:
            review_status = "missing"
    return {
        "review_status": review_status,
        "reviewed_at": reviewed_at.isoformat() if reviewed_at is not None else None,
        "review_is_current": review_is_current,
        "latest_activity_at": latest_activity.isoformat() if latest_activity is not None else None,
        "export_readiness": export_readiness,
    }


def legacy_action_for(action: str) -> str:
    if action in {"suggest_organize", "suggest_review"}:
        return "suggest_confirm"
    if action == "suggest_export":
        return "suggest_export"
    return "no_action"


def evaluate(data: dict[str, Any]) -> dict[str, Any]:
    thresholds = merge_thresholds(data.get("thresholds"))
    now = parse_iso8601(data.get("now")) or now_utc()

    entries = [e for e in safe_list(data.get("entries")) if isinstance(e, dict)]
    changes = [c for c in safe_list(data.get("changes")) if isinstance(c, dict)]

    last_exported_at = parse_iso8601(data.get("last_exported_at"))
    last_confirmed_at = parse_iso8601(data.get("last_confirmed_at"))
    review_context = normalize_review_context(data=data, now=now, entries=entries, changes=changes)

    hit_rules: list[dict[str, Any]] = []

    new_entries = count_new_entries(entries, last_exported_at)
    record_hit = new_entries >= thresholds["record_count_min"]
    if record_hit:
        hit_rules.append(
            {
                "rule": "record_count_threshold",
                "metric": new_entries,
                "expected": f">={thresholds['record_count_min']}",
            }
        )

    completion_hit = has_stale_low_completion(
        entries=entries,
        now=now,
        completion_ratio_max=thresholds["completion_ratio_max"],
        stale_days=thresholds["completion_stale_days"],
    )
    if completion_hit:
        hit_rules.append(
            {
                "rule": "completion_ratio_threshold",
                "metric": f"<{thresholds['completion_ratio_max']} stale >= {thresholds['completion_stale_days']}d",
                "expected": "exists",
            }
        )

    version_hit = has_high_version_change(
        changes=changes,
        now=now,
        window_days=thresholds["version_change_window_days"],
        min_changes=thresholds["version_change_min"],
    )
    if version_hit:
        hit_rules.append(
            {
                "rule": "version_change_threshold",
                "metric": f"within {thresholds['version_change_window_days']}d",
                "expected": f">={thresholds['version_change_min']} changes on one entry",
            }
        )

    cycle_days = cycle_days_since(last_exported_at, last_confirmed_at, now)
    time_hit = cycle_days is not None and cycle_days >= thresholds["time_cycle_days"]
    if time_hit:
        hit_rules.append(
            {
                "rule": "time_cycle_threshold",
                "metric": cycle_days,
                "expected": f">={thresholds['time_cycle_days']}",
            }
        )

    export_ready = (
        review_context["review_is_current"]
        and bool(review_context["export_readiness"]["ready"])
    )

    if completion_hit:
        action = "suggest_organize"
    elif record_hit or version_hit:
        action = "suggest_export" if export_ready else "suggest_review"
    elif time_hit:
        action = "suggest_review"
    else:
        action = "no_action"

    should_notify_user = action in {"suggest_organize", "suggest_review", "suggest_export"}
    notification_decision = "notify_user" if should_notify_user else "observe_only"
    observed_rules = hit_rules
    actionable_rules = observed_rules if should_notify_user else []
    suppressed_rules = [] if should_notify_user else observed_rules
    legacy_action = legacy_action_for(action)

    return {
        "triggered": should_notify_user,
        "hit_rules": actionable_rules,
        "observed_rules": observed_rules,
        "suppressed_rules": suppressed_rules,
        "recommended_action": action,
        "legacy_recommended_action": legacy_action,
        "should_notify_user": should_notify_user,
        "notification_decision": notification_decision,
        "action_semantics_version": "review_first_v2",
        "compatibility": {
            "legacy_recommended_action": legacy_action,
            "legacy_mapping": {
                "suggest_organize": "suggest_confirm",
                "suggest_review": "suggest_confirm",
                "suggest_export": "suggest_export",
                "no_action": "no_action",
            },
        },
        "evaluated_at": now.isoformat(),
        "guardrails": [
            "reminder_judgment_only",
            "no_auto_export",
            "no_auto_send",
            "no_death_determination",
        ],
        "review_context": review_context,
        "metrics": {
            "new_entries_since_last_export": new_entries,
            "days_since_last_export_or_confirm": cycle_days,
            "entries_count": len(entries),
            "changes_count": len(changes),
        },
        "thresholds": thresholds,
    }


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Evaluate export reminder thresholds.")
    parser.add_argument("--input", required=True, help="Input JSON path")
    parser.add_argument("--output", required=True, help="Output JSON path")
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    data = load_json(Path(args.input))
    result = evaluate(data)
    output_path = Path(args.output)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    with output_path.open("w", encoding="utf-8") as f:
        json.dump(result, f, ensure_ascii=False, indent=2)
        f.write("\n")


if __name__ == "__main__":
    main()
