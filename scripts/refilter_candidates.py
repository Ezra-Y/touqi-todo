#!/usr/bin/env python3
"""Apply a secondary filter to 顺手记 candidates before export preparation."""

from __future__ import annotations

import argparse
import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

DEFAULT_MIN_EXPORT_CONFIDENCE = 0.88
DEFAULT_TOPIC_KEYWORDS = [
    "账号",
    "密码",
    "联系",
    "联系人",
    "交给",
    "处理",
    "权限",
    "导出",
    "愿望",
    "如果发生",
    "account",
    "password",
    "contact",
    "permission",
]
DEFAULT_DRIFT_KEYWORDS = [
    "天气",
    "吃饭",
    "电影",
    "咖啡",
    "哈哈",
    "晚安",
    "早安",
    "joke",
    "movie",
]


def now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Re-filter 顺手记 candidates before export.")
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


def normalize_candidates(data: dict[str, Any]) -> list[dict[str, Any]]:
    if isinstance(data.get("candidate_buffer"), dict):
        items = data["candidate_buffer"].get("items")
        return [item for item in safe_list(items) if isinstance(item, dict)]
    return [item for item in safe_list(data.get("candidates")) if isinstance(item, dict)]


def candidate_marker(candidate: dict[str, Any]) -> dict[str, Any]:
    return {
        "candidate_id": str(candidate.get("candidate_id", "")).strip(),
        "source_item_id": str(candidate.get("source_item_id", "")).strip(),
        "source_kind": str(candidate.get("source_kind", "")).strip(),
        "pre_export_status": str(candidate.get("pre_export_status", "")).strip(),
        "confidence": round(float(candidate.get("confidence", 0.0) or 0.0), 2),
        "reasons": sorted(str(x) for x in safe_list(candidate.get("reasons"))),
        "removed_reasons": sorted(str(x) for x in safe_list(candidate.get("removed_reasons"))),
    }


def build_filter_digest(
    consent_state: str,
    min_export_confidence: float,
    source_buffer_state: str,
    source_review_required: bool,
    kept_candidates: list[dict[str, Any]],
    removed_candidates: list[dict[str, Any]],
) -> str:
    payload = {
        "filter_stage": "pre_export_secondary_filter",
        "filter_origin": "refilter_candidates.py",
        "consent_state": consent_state,
        "min_export_confidence": round(min_export_confidence, 2),
        "source_buffer_state": source_buffer_state,
        "source_review_required": source_review_required,
        "kept": sorted((candidate_marker(item) for item in kept_candidates), key=lambda x: x["candidate_id"]),
        "removed": sorted((candidate_marker(item) for item in removed_candidates), key=lambda x: x["candidate_id"]),
    }
    serialized = json.dumps(payload, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(serialized.encode("utf-8")).hexdigest()


def build_review_trace(
    consent_state: str,
    source_buffer_state: str,
    kept_count: int,
    removed_count: int,
    allow_retained_buffer_review: bool,
) -> dict[str, Any]:
    return {
        "review_mode": "model_internal_second_pass",
        "promotion_mode": "promote_all_kept",
        "consent_state": consent_state,
        "source_buffer_state": source_buffer_state,
        "kept_count": kept_count,
        "removed_count": removed_count,
        "retained_buffer_review": allow_retained_buffer_review,
    }


def resolve_keywords(data: dict[str, Any], key: str, default: list[str]) -> list[str]:
    raw = safe_list(data.get(key))
    values = [str(item).strip().lower() for item in raw if str(item).strip()]
    return values or [item.lower() for item in default]


def secondary_filter(data: dict[str, Any]) -> dict[str, Any]:
    consent_state = str(data.get("consent_state", "off")).strip().lower() or "off"
    min_export_confidence = float(data.get("min_export_confidence", DEFAULT_MIN_EXPORT_CONFIDENCE))
    topic_keywords = resolve_keywords(data, "topic_keywords", DEFAULT_TOPIC_KEYWORDS)
    drift_keywords = resolve_keywords(data, "drift_keywords", DEFAULT_DRIFT_KEYWORDS)
    candidate_buffer = data.get("candidate_buffer") if isinstance(data.get("candidate_buffer"), dict) else {}
    source_buffer_state = str(candidate_buffer.get("buffer_state", "unknown")).strip() or "unknown"
    source_review_required = bool(candidate_buffer.get("review_required"))
    buffer_candidates = normalize_candidates(data)
    allow_retained_buffer_review = (
        consent_state != "on"
        and source_buffer_state == "retained_after_revoke"
        and source_review_required
        and bool(buffer_candidates)
    )

    if consent_state != "on" and not allow_retained_buffer_review:
        return {
            "consent_state": consent_state,
            "filter_stage": "pre_export_secondary_filter",
            "filter_origin": "refilter_candidates.py",
            "filter_generated_at": now_iso(),
            "review_mode": "model_internal_second_pass",
            "promotion_mode": "promote_all_kept",
            "requires_user_confirmation": False,
            "source_buffer_state": source_buffer_state,
            "source_review_required": source_review_required,
            "kept_candidates": [],
            "removed_candidates": [],
            "removal_notes": [],
            "review_trace": build_review_trace(
                consent_state=consent_state,
                source_buffer_state=source_buffer_state,
                kept_count=0,
                removed_count=0,
                allow_retained_buffer_review=allow_retained_buffer_review,
            ),
            "summary": {
                "kept_count": 0,
                "removed_count": 0,
                "min_export_confidence": min_export_confidence,
            },
            "filter_digest": build_filter_digest(
                consent_state=consent_state,
                min_export_confidence=min_export_confidence,
                source_buffer_state=source_buffer_state,
                source_review_required=source_review_required,
                kept_candidates=[],
                removed_candidates=[],
            ),
            "guardrails": [
                "consent_required",
                "refilter_result_only",
                "no_export_without_confirmation",
                "model_internal_review",
                "no_auto_send",
            ],
        }

    kept: list[dict[str, Any]] = []
    removed: list[dict[str, Any]] = []
    removal_notes: list[str] = []

    for candidate in buffer_candidates:
        confidence = float(candidate.get("confidence", 0.0) or 0.0)
        text = str(candidate.get("source_text") or candidate.get("source_excerpt") or "")
        lowered = text.lower()

        reasons: list[str] = []
        if confidence < min_export_confidence:
            reasons.append("low_confidence")
        if not any(keyword in lowered for keyword in topic_keywords):
            reasons.append("topic_drift")
        if any(keyword in lowered for keyword in drift_keywords):
            reasons.append("weak_evidence")
        explanation = candidate.get("explanation")
        if isinstance(explanation, dict):
            strong_hits = safe_list(explanation.get("strong_topic_hits"))
            if len(strong_hits) < 1:
                reasons.append("weak_evidence")

        if reasons:
            unique_reasons = sorted(set(reasons))
            removed.append(
                {
                    "candidate_id": str(candidate.get("candidate_id", "")),
                    "source_item_id": str(candidate.get("source_item_id", "")),
                    "confidence": round(confidence, 2),
                    "removed_reasons": unique_reasons,
                    "source_excerpt": str(candidate.get("source_excerpt", "")),
                }
            )
            removal_notes.append(
                f"{candidate.get('candidate_id', 'unknown')}: {', '.join(unique_reasons)}"
            )
            continue

        kept_candidate = dict(candidate)
        kept_candidate["pre_export_status"] = "kept"
        kept_candidate["requires_confirmation"] = False
        kept_candidate["promotion_mode"] = "promote_all_kept"
        kept.append(kept_candidate)

    return {
        "consent_state": consent_state,
        "filter_stage": "pre_export_secondary_filter",
        "filter_origin": "refilter_candidates.py",
        "filter_generated_at": now_iso(),
        "review_mode": "model_internal_second_pass",
        "promotion_mode": "promote_all_kept",
        "requires_user_confirmation": False,
        "source_buffer_state": source_buffer_state,
        "source_review_required": source_review_required,
        "kept_candidates": kept,
        "removed_candidates": removed,
        "removal_notes": removal_notes,
        "review_trace": build_review_trace(
            consent_state=consent_state,
            source_buffer_state=source_buffer_state,
            kept_count=len(kept),
            removed_count=len(removed),
            allow_retained_buffer_review=allow_retained_buffer_review,
        ),
        "summary": {
            "kept_count": len(kept),
            "removed_count": len(removed),
            "min_export_confidence": min_export_confidence,
        },
        "filter_digest": build_filter_digest(
            consent_state=consent_state,
            min_export_confidence=min_export_confidence,
            source_buffer_state=source_buffer_state,
            source_review_required=source_review_required,
            kept_candidates=kept,
            removed_candidates=removed,
        ),
        "guardrails": [
            "model_internal_review",
            "buffer_candidates_only",
            "refilter_result_only",
            "retained_buffer_review_allowed" if allow_retained_buffer_review else "consent_active_review",
            "no_auto_export",
            "no_auto_send",
        ],
    }


def main() -> None:
    args = parse_args()
    data = load_json(Path(args.input))
    result = secondary_filter(data)
    output_path = Path(args.output)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    with output_path.open("w", encoding="utf-8") as f:
        json.dump(result, f, ensure_ascii=False, indent=2)
        f.write("\n")


if __name__ == "__main__":
    main()
