#!/usr/bin/env python3
"""Detect high-threshold capture candidates for the 顺手记 buffer."""

from __future__ import annotations

import argparse
import json
import re
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

DEFAULT_MIN_CONFIDENCE = 0.82

STRONG_TOPIC_RULES = {
    "account_handoff": {
        "keywords": ["账号", "密码", "登录", "网盘", "邮箱", "设备", "数字遗产", "wallet", "account", "password"],
        "content_type": "asset_note",
        "recipients": ["executor"],
    },
    "contact_handoff": {
        "keywords": ["联系人", "电话", "微信", "通知", "告诉", "联系", "contact", "notify"],
        "content_type": "contact_note",
        "recipients": ["family", "executor"],
    },
    "instruction_handoff": {
        "keywords": ["交给", "处理", "步骤", "先做", "然后", "请帮", "如果发生", "todo", "step"],
        "content_type": "instruction",
        "recipients": ["executor"],
    },
    "boundary_scope": {
        "keywords": ["仅自己", "给家人", "给朋友", "谁能看", "权限", "可见", "导出", "only me", "family", "permission"],
        "content_type": "message",
        "recipients": ["self", "family", "friend"],
    },
    "wish_expression": {
        "keywords": ["希望", "愿望", "想让", "请记得", "我在意", "wish", "remember", "value"],
        "content_type": "wish",
        "recipients": ["family", "friend"],
    },
}

STRUCTURAL_RULES = {
    "list_marker": re.compile(r"(^|\n)\s*(?:\d+[.)]|[-*])\s+\S"),
    "object_pointer": re.compile(r"(给家人|给朋友|给执行人|仅自己|for family|for friends|executor|only me)", re.IGNORECASE),
    "action_connector": re.compile(r"(如果.*?(请|就)|先.*再|然后|需要做|交给|处理|步骤)", re.IGNORECASE),
    "kv_style": re.compile(r"[:：]\s*\S"),
}

NEGATIVE_HINTS = [
    "哈哈",
    "天气",
    "吃饭",
    "晚安",
    "早安",
    "在吗",
    "ok",
    "okay",
    "lol",
    "movie",
    "coffee",
]

AUTHORIZED_USER_ROLES = {"user"}
DEFAULT_AUTHORIZED_SOURCE_KINDS = {"items"}


def now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Sniff high-threshold 顺手记 candidates.")
    parser.add_argument("--input", required=True, help="Input JSON path.")
    parser.add_argument("--output", required=True, help="Output JSON path.")
    return parser.parse_args()


def load_json(path: Path) -> dict[str, Any]:
    with path.open("r", encoding="utf-8") as f:
        data = json.load(f)
    if not isinstance(data, dict):
        raise ValueError("Input JSON must be an object.")
    return data


def safe_list(value: Any) -> list[Any]:
    return value if isinstance(value, list) else []


def truncate(text: str, limit: int = 160) -> str:
    compact = " ".join(text.split())
    if len(compact) <= limit:
        return compact
    return compact[: limit - 3] + "..."


def normalize_source_items(data: dict[str, Any]) -> list[dict[str, Any]]:
    normalized: list[dict[str, Any]] = []
    raw_items = safe_list(data.get("items"))
    raw_conversation = safe_list(data.get("conversation"))

    for index, item in enumerate(raw_items):
        if not isinstance(item, dict):
            continue
        text = str(item.get("text") or item.get("content") or item.get("message") or "").strip()
        if not text:
            continue
        normalized.append(
            {
                "source_kind": "items",
                "source_item_id": str(item.get("id") or f"item-{index}"),
                "role": str(item.get("role") or "unknown"),
                "text": text,
            }
        )

    for index, item in enumerate(raw_conversation):
        if not isinstance(item, dict):
            continue
        text = str(item.get("text") or item.get("content") or item.get("message") or "").strip()
        if not text:
            continue
        normalized.append(
            {
                "source_kind": "conversation",
                "source_item_id": str(item.get("id") or f"conversation-{index}"),
                "role": str(item.get("role") or "unknown"),
                "text": text,
            }
        )

    return normalized


def normalize_existing_buffer_items(data: dict[str, Any]) -> list[dict[str, Any]]:
    candidate_buffer = data.get("candidate_buffer")
    if not isinstance(candidate_buffer, dict):
        return []
    return [item for item in safe_list(candidate_buffer.get("items")) if isinstance(item, dict)]


def resolve_authorized_source_ids(data: dict[str, Any]) -> set[str]:
    values: set[str] = set()
    for key in ("authorized_source_item_ids", "authorized_item_ids"):
        for item in safe_list(data.get(key)):
            text = str(item).strip()
            if text:
                values.add(text)
    return values


def resolve_authorized_source_kinds(data: dict[str, Any], authorized_source_ids: set[str]) -> set[str]:
    values: set[str] = set()
    for item in safe_list(data.get("authorized_source_kinds")):
        text = str(item).strip().lower()
        if text in {"items", "conversation"}:
            values.add(text)
    if values:
        return values
    if authorized_source_ids:
        return {"items", "conversation"}
    return set(DEFAULT_AUTHORIZED_SOURCE_KINDS)


def filter_authorized_user_items(
    items: list[dict[str, Any]],
    authorized_source_ids: set[str],
    authorized_source_kinds: set[str],
) -> tuple[list[dict[str, Any]], dict[str, int]]:
    eligible: list[dict[str, Any]] = []
    filtered_non_user = 0
    filtered_out_of_scope = 0

    for item in items:
        role = str(item.get("role", "")).strip().lower()
        if role not in AUTHORIZED_USER_ROLES:
            filtered_non_user += 1
            continue

        if str(item.get("source_kind", "")).strip() not in authorized_source_kinds:
            filtered_out_of_scope += 1
            continue

        source_item_id = str(item.get("source_item_id", "")).strip()
        if authorized_source_ids and source_item_id not in authorized_source_ids:
            filtered_out_of_scope += 1
            continue

        eligible.append(item)

    return eligible, {
        "filtered_non_user_count": filtered_non_user,
        "filtered_out_of_scope_count": filtered_out_of_scope,
        "eligible_user_item_count": len(eligible),
    }


def match_topics(text: str) -> tuple[list[str], str, list[str]]:
    lowered = text.lower()
    hits: list[str] = []
    type_counter: dict[str, int] = {}
    recipient_counter: dict[str, int] = {}

    for name, rule in STRONG_TOPIC_RULES.items():
        matched = False
        for keyword in rule["keywords"]:
            if keyword.lower() in lowered:
                matched = True
                break
        if not matched:
            continue
        hits.append(name)
        content_type = str(rule["content_type"])
        type_counter[content_type] = type_counter.get(content_type, 0) + 1
        for recipient in rule["recipients"]:
            recipient_counter[recipient] = recipient_counter.get(recipient, 0) + 1

    inferred_type = max(type_counter, key=type_counter.get) if type_counter else "other"
    suggested_recipients = sorted(recipient_counter, key=recipient_counter.get, reverse=True)
    return hits, inferred_type, suggested_recipients


def match_structures(text: str) -> list[str]:
    hits: list[str] = []
    for name, pattern in STRUCTURAL_RULES.items():
        if pattern.search(text):
            hits.append(name)
    return hits


def has_negative_hint(text: str) -> bool:
    lowered = text.lower()
    return any(token in lowered for token in NEGATIVE_HINTS)


def score_candidate(topic_hits: list[str], structural_hits: list[str], text: str) -> float:
    score = 0.42 + 0.17 * len(topic_hits) + 0.09 * len(structural_hits)
    if len(text) >= 40:
        score += 0.04
    if len(text) >= 100:
        score += 0.03
    return min(score, 0.98)


def should_keep_candidate(topic_hits: list[str], structural_hits: list[str], confidence: float, text: str) -> bool:
    if has_negative_hint(text):
        return False
    if len(topic_hits) >= 2 and len(structural_hits) >= 1 and confidence >= DEFAULT_MIN_CONFIDENCE:
        return True
    if len(topic_hits) >= 1 and len(structural_hits) >= 2 and confidence >= DEFAULT_MIN_CONFIDENCE + 0.03:
        return True
    return False


def build_candidate(item: dict[str, Any]) -> dict[str, Any] | None:
    text = item["text"]
    if len(text.strip()) < 12:
        return None

    topic_hits, inferred_type, suggested_recipients = match_topics(text)
    structural_hits = match_structures(text)
    confidence = round(score_candidate(topic_hits, structural_hits, text), 2)

    if not should_keep_candidate(topic_hits, structural_hits, confidence, text):
        return None

    reasons = [f"topic:{name}" for name in topic_hits] + [f"struct:{name}" for name in structural_hits]
    return {
        "candidate_id": f"cand-{uuid.uuid4()}",
        "source_kind": item["source_kind"],
        "source_item_id": item["source_item_id"],
        "source_role": item["role"],
        "source_excerpt": truncate(text),
        "source_text": text,
        "inferred_content_type": inferred_type,
        "suggested_recipients": suggested_recipients or ["self"],
        "confidence": confidence,
        "reasons": reasons,
        "explanation": {
            "strong_topic_hits": topic_hits,
            "structural_hits": structural_hits,
        },
        "buffer_status": "pending_review",
        "revocable": True,
        "promoted_to_entry": False,
        "captured_at": now_iso(),
    }


def sniff(data: dict[str, Any]) -> dict[str, Any]:
    consent_state = str(data.get("consent_state", "off")).strip().lower() or "off"
    source_items = normalize_source_items(data)
    authorized_source_ids = resolve_authorized_source_ids(data)
    authorized_source_kinds = resolve_authorized_source_kinds(data, authorized_source_ids)
    items, scope_stats = filter_authorized_user_items(
        source_items,
        authorized_source_ids,
        authorized_source_kinds,
    )

    authorization_scope = {
        "authorized_roles": sorted(AUTHORIZED_USER_ROLES),
        "authorized_source_kinds": sorted(authorized_source_kinds),
        "authorized_source_item_ids": sorted(authorized_source_ids),
        "eligible_user_item_count": scope_stats["eligible_user_item_count"],
        "filtered_non_user_count": scope_stats["filtered_non_user_count"],
        "filtered_out_of_scope_count": scope_stats["filtered_out_of_scope_count"],
    }
    existing_buffer_items = normalize_existing_buffer_items(data)

    if consent_state != "on":
        clear_buffer = data.get("clear_buffer") is True
        if clear_buffer:
            buffer_state = "cleared"
            review_required = False
            buffer_items: list[dict[str, Any]] = []
            retention_policy = "cleared_by_explicit_request"
        elif existing_buffer_items:
            buffer_state = "retained_after_revoke"
            review_required = True
            buffer_items = existing_buffer_items
            retention_policy = "retain_until_manual_clear"
        else:
            buffer_state = "disabled"
            review_required = False
            buffer_items = []
            retention_policy = "no_existing_buffer"
        return {
            "consent_state": consent_state,
            "capture_enabled": False,
            "mode": "explicit_only",
            "authorization_scope": authorization_scope,
            "buffer_retention_policy": retention_policy,
            "candidate_buffer": {
                "buffer_state": buffer_state,
                "review_required": review_required,
                "items": buffer_items,
                "skipped_count": len(items),
                "retained_count": len(buffer_items),
                "cleared_count": len(existing_buffer_items) if clear_buffer else 0,
            },
            "guardrails": [
                "default_off",
                "no_capture_without_consent",
                "authorized_user_input_only",
                "retain_buffer_until_manual_clear",
                "buffer_only_not_formal_entries",
                "no_death_determination",
                "no_auto_send",
            ],
        }

    candidates: list[dict[str, Any]] = []
    skipped_count = 0
    for item in items:
        candidate = build_candidate(item)
        if candidate is None:
            skipped_count += 1
            continue
        candidates.append(candidate)

    return {
        "consent_state": consent_state,
        "capture_enabled": True,
        "mode": "high_threshold_capture",
        "authorization_scope": authorization_scope,
        "candidate_buffer": {
            "buffer_state": "active",
            "review_required": True,
            "items": candidates,
            "skipped_count": skipped_count,
        },
        "guardrails": [
            "high_threshold_capture_only",
            "authorized_user_input_only",
            "buffer_only_not_formal_entries",
            "human_review_required",
            "no_death_determination",
            "no_auto_send",
        ],
    }


def main() -> None:
    args = parse_args()
    data = load_json(Path(args.input))
    result = sniff(data)
    output_path = Path(args.output)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    with output_path.open("w", encoding="utf-8") as f:
        json.dump(result, f, ensure_ascii=False, indent=2)
        f.write("\n")


if __name__ == "__main__":
    main()
