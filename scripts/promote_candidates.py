#!/usr/bin/env python3
"""Promote internally reviewed kept candidates into formal entries for export."""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


def now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Promote internally reviewed candidates to entries.")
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


def slugify(text: str) -> str:
    lowered = text.strip().lower()
    lowered = re.sub(r"[^a-z0-9\u4e00-\u9fff]+", "-", lowered)
    lowered = lowered.strip("-")
    return lowered[:32] or "candidate"


def build_title(candidate: dict[str, Any]) -> str:
    excerpt = str(candidate.get("source_excerpt") or candidate.get("source_text") or "").strip()
    compact = " ".join(excerpt.split())
    if len(compact) <= 48:
        return compact or "未命名条目"
    return compact[:45] + "..."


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


def normalize_kept_candidates(data: dict[str, Any]) -> list[dict[str, Any]]:
    if "kept_candidates" not in data:
        raise ValueError("Promotion requires kept_candidates from pre-export secondary filter.")
    kept_candidates = [item for item in safe_list(data.get("kept_candidates")) if isinstance(item, dict)]
    if not kept_candidates:
        raise ValueError("Promotion requires at least one kept candidate.")
    return kept_candidates


def validate_refilter_result(data: dict[str, Any], kept_candidates: list[dict[str, Any]]) -> None:
    if str(data.get("filter_stage", "")).strip() != "pre_export_secondary_filter":
        raise ValueError("Promotion requires candidates that have passed pre-export secondary filter.")
    if str(data.get("filter_origin", "")).strip() != "refilter_candidates.py":
        raise ValueError("Promotion requires refilter_candidates.py output.")
    if str(data.get("review_mode", "")).strip() != "model_internal_second_pass":
        raise ValueError("Promotion requires model-internal secondary review result.")
    if str(data.get("promotion_mode", "")).strip() != "promote_all_kept":
        raise ValueError("Promotion requires promote_all_kept mode from refilter result.")

    summary = data.get("summary")
    if not isinstance(summary, dict):
        raise ValueError("Promotion requires refilter summary.")

    review_trace = data.get("review_trace")
    if not isinstance(review_trace, dict):
        raise ValueError("Promotion requires review_trace from refilter result.")

    removed_candidates = [item for item in safe_list(data.get("removed_candidates")) if isinstance(item, dict)]
    if int(summary.get("kept_count", -1)) != len(kept_candidates):
        raise ValueError("Promotion requires refilter kept_count to match kept_candidates.")
    if int(summary.get("removed_count", -1)) != len(removed_candidates):
        raise ValueError("Promotion requires refilter removed_count to match removed_candidates.")

    guardrails = {str(item) for item in safe_list(data.get("guardrails"))}
    required_guardrails = {
        "model_internal_review",
        "buffer_candidates_only",
        "refilter_result_only",
        "no_auto_export",
        "no_auto_send",
    }
    if not required_guardrails.issubset(guardrails):
        raise ValueError("Promotion requires guardrails from refilter result.")

    source_buffer_state = str(data.get("source_buffer_state", "")).strip()
    if source_buffer_state not in {"active", "retained_after_revoke"}:
        raise ValueError("Promotion requires a valid source_buffer_state from refilter result.")
    if data.get("source_review_required") is not True:
        raise ValueError("Promotion requires source_review_required=true from refilter result.")

    required_candidate_fields = {
        "candidate_id",
        "source_item_id",
        "source_kind",
        "source_excerpt",
        "source_text",
        "inferred_content_type",
        "suggested_recipients",
        "confidence",
        "reasons",
        "explanation",
        "pre_export_status",
    }
    for candidate in kept_candidates:
        missing_fields = sorted(field for field in required_candidate_fields if field not in candidate)
        if missing_fields:
            raise ValueError(
                "Promotion requires full kept candidate structure from refilter result: "
                + ",".join(missing_fields)
            )
        if str(candidate.get("promotion_mode", "")).strip() not in {"", "promote_all_kept"}:
            raise ValueError("Promotion requires candidates marked promote_all_kept.")

    if str(review_trace.get("review_mode", "")).strip() != "model_internal_second_pass":
        raise ValueError("Promotion requires internal review trace.")
    if str(review_trace.get("promotion_mode", "")).strip() != "promote_all_kept":
        raise ValueError("Promotion requires internal promote_all_kept trace.")
    if int(review_trace.get("kept_count", -1)) != len(kept_candidates):
        raise ValueError("Promotion requires review_trace kept_count to match kept_candidates.")
    if int(review_trace.get("removed_count", -1)) != len(removed_candidates):
        raise ValueError("Promotion requires review_trace removed_count to match removed_candidates.")

    expected_digest = build_filter_digest(
        consent_state=str(data.get("consent_state", "off")).strip().lower() or "off",
        min_export_confidence=float(summary.get("min_export_confidence", 0.0) or 0.0),
        source_buffer_state=source_buffer_state,
        source_review_required=bool(data.get("source_review_required")),
        kept_candidates=kept_candidates,
        removed_candidates=removed_candidates,
    )
    if str(data.get("filter_digest", "")).strip() != expected_digest:
        raise ValueError("Promotion requires a valid filter_digest from refilter result.")

def promote(data: dict[str, Any]) -> dict[str, Any]:
    kept_candidates = normalize_kept_candidates(data)
    validate_refilter_result(data, kept_candidates)

    default_permission_profile = str(data.get("default_permission_profile", "private_owner"))
    default_status = str(data.get("default_status", "organized"))
    now = now_iso()

    entries: list[dict[str, Any]] = []
    changes: list[dict[str, Any]] = []
    promoted_candidate_ids: list[str] = []

    for candidate in kept_candidates:
        candidate_id = str(candidate.get("candidate_id", "")).strip()
        if not candidate_id:
            continue
        if str(candidate.get("pre_export_status", "")).strip() != "kept":
            raise ValueError(f"Candidate {candidate_id} is not marked as kept.")

        entry_id = f"entry-{slugify(candidate_id)}-{uuid.uuid4().hex[:8]}"
        entry = {
            "entry_id": entry_id,
            "version": 1,
            "title": build_title(candidate),
            "content": str(candidate.get("source_text") or candidate.get("source_excerpt") or ""),
            "content_type": str(candidate.get("inferred_content_type", "other")),
            "recipients": [str(x) for x in safe_list(candidate.get("suggested_recipients"))] or ["self"],
            "tags": [str(reason).replace("topic:", "") for reason in safe_list(candidate.get("reasons")) if str(reason).startswith("topic:")],
            "status": default_status,
            "completion_ratio": int(data.get("default_completion_ratio", 80)),
            "created_at": now,
            "updated_at": now,
            "permission_profile": default_permission_profile,
            "permissions": {},
            "source_candidate_id": candidate_id,
        }
        entries.append(entry)
        promoted_candidate_ids.append(candidate_id)
        changes.append(
            {
                "entry_id": entry_id,
                "from_version": 0,
                "to_version": 1,
                "changed_fields": ["title", "content", "content_type", "recipients", "tags", "status", "permission_profile"],
                "changed_at": now,
                "changed_by": "candidate_promotion",
            }
        )

    return {
        "promotion_mode": "promote_all_kept",
        "promotion_authority": "model_internal_second_pass",
        "entries": entries,
        "changes": changes,
        "promotion_summary": {
            "promoted_count": len(entries),
            "promoted_candidate_ids": promoted_candidate_ids,
            "skipped_candidate_ids": [],
            "promoted_all_kept": True,
        },
        "guardrails": [
            "internal_reviewed_candidates_only",
            "formal_entries_before_export",
            "no_auto_send",
            "no_death_determination",
        ],
    }


def main() -> None:
    args = parse_args()
    data = load_json(Path(args.input))
    result = promote(data)
    output_path = Path(args.output)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    with output_path.open("w", encoding="utf-8") as f:
        json.dump(result, f, ensure_ascii=False, indent=2)
        f.write("\n")


if __name__ == "__main__":
    main()
