#!/usr/bin/env python3
"""Prepare the life manual PDF product payload from an internal draft bundle."""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any


REQUIRED_TOP_LEVEL_FIELDS = {
    "bundle_layer",
    "target_product",
    "render_contract",
    "manifest",
    "entries",
    "changelog",
    "next_review_window",
    "semantic_shift_insight",
    "permissions_snapshot",
}


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Prepare life manual PDF render payload.")
    parser.add_argument("--input", required=True, help="Internal draft JSON path.")
    parser.add_argument("--output", required=True, help="Prepared PDF payload JSON path.")
    return parser.parse_args()


def load_json(path: Path) -> dict[str, Any]:
    with path.open("r", encoding="utf-8") as f:
        data = json.load(f)
    if not isinstance(data, dict):
        raise ValueError("Input JSON must be an object.")
    return data


def safe_list(value: Any) -> list[Any]:
    return value if isinstance(value, list) else []


def summarize_permissions(items: list[dict[str, Any]]) -> list[str]:
    lines: list[str] = []
    for item in items:
        if not isinstance(item, dict):
            continue
        entry_id = str(item.get("entry_id", "")).strip() or "unknown"
        visibility = str(item.get("visibility", "private_owner")).strip() or "private_owner"
        masked = len(safe_list(item.get("masked_fields")))
        removed = len(safe_list(item.get("removed_fields")))
        lines.append(
            f"- {entry_id}: 可见范围={visibility}；遮蔽字段 {masked} 项；剔除字段 {removed} 项。"
        )
    return lines or ["- 当前没有可写入的权限摘要。"]


def summarize_changes(changelog: list[dict[str, Any]]) -> list[str]:
    lines: list[str] = []
    for change in changelog:
        if not isinstance(change, dict):
            continue
        entry_id = str(change.get("entry_id", "")).strip() or "unknown"
        from_version = change.get("from_version", 0)
        to_version = change.get("to_version", 0)
        changed_fields = ", ".join(str(x) for x in safe_list(change.get("changed_fields")))
        lines.append(f"- {entry_id}: v{from_version} -> v{to_version}，变化字段：{changed_fields or '无' }。")
    return lines or ["- 当前没有可写入的版本变化摘要。"]


def map_stage_summary_to_pdf_product(stage_summary: dict[str, Any]) -> dict[str, Any]:
    stage_completion = stage_summary.get("stage_completion", {}) if isinstance(stage_summary, dict) else {}
    boundary_settlement = stage_summary.get("boundary_settlement", {}) if isinstance(stage_summary, dict) else {}
    leave_and_return = stage_summary.get("leave_and_return", {}) if isinstance(stage_summary, dict) else {}

    completion_fact_line = str(stage_completion.get("completion_fact_line", "")).strip()
    boundary_confirmation_line = str(boundary_settlement.get("boundary_confirmation_line", "")).strip()
    lightweight_closure_line = str(leave_and_return.get("lightweight_closure_line", "")).strip()
    next_review_window_line = str(leave_and_return.get("next_review_window_line", "")).strip()

    if completion_fact_line:
        completion_fact_line = completion_fact_line.replace(
            "本次安心册底稿已准备完成",
            "本次安心册 PDF 已生成",
        ).replace(
            "本次未形成可导出的安心册底稿",
            "本次未形成可生成的安心册 PDF",
        )

    if boundary_confirmation_line:
        boundary_confirmation_line = boundary_confirmation_line.replace("本次底稿中", "本次安心册中")

    return {
        "stage_completion": {
            "completion_fact_line": completion_fact_line,
        },
        "boundary_settlement": {
            "boundary_confirmation_line": boundary_confirmation_line,
        },
        "leave_and_return": {
            "lightweight_closure_line": lightweight_closure_line,
            "next_review_window_line": next_review_window_line,
        },
    }


def build_document_sections(bundle: dict[str, Any]) -> list[dict[str, Any]]:
    manifest = bundle["manifest"]
    product_stage_summary = map_stage_summary_to_pdf_product(manifest.get("stage_summary", {}))
    stage_completion = product_stage_summary.get("stage_completion", {})
    boundary_settlement = product_stage_summary.get("boundary_settlement", {})
    leave_and_return = product_stage_summary.get("leave_and_return", {})
    next_review_window = bundle.get("next_review_window", {})
    semantic_shift_insight = bundle.get("semantic_shift_insight", {})
    permissions_snapshot = bundle.get("permissions_snapshot", {})
    permission_items = safe_list(permissions_snapshot.get("items"))

    entries = safe_list(bundle.get("entries"))
    entry_lines: list[str] = []
    for index, entry in enumerate(entries, start=1):
        if not isinstance(entry, dict):
            continue
        title = str(entry.get("title", "")).strip() or "未命名条目"
        content_type = str(entry.get("content_type", "")).strip() or "other"
        recipients = ", ".join(str(x) for x in safe_list(entry.get("recipients"))) or "self"
        updated_at = str(entry.get("updated_at", "")).strip() or "unknown"
        content = str(entry.get("content", "")).strip() or "无内容"
        entry_lines.extend(
            [
                f"{index}. {title}",
                f"   类型：{content_type}",
                f"   接收对象：{recipients}",
                f"   更新时间：{updated_at}",
                f"   内容：{content}",
                "",
            ]
        )
    if not entry_lines:
        entry_lines = ["当前没有可纳入安心册的正式内容。"]

    return [
        {
            "section_id": "basic_info",
            "heading": "基本说明",
            "lines": [
                "这是一份当前阶段的安心册基础版 PDF。",
                "它用于留存、回看和后续迭代，不等同于法律文件，也不构成自动外发承诺。",
                f"导出时间：{manifest.get('exported_at', '')}",
            ],
        },
        {
            "section_id": "stage_summary",
            "heading": "阶段摘要",
            "lines": [
                str(stage_completion.get("completion_fact_line", "")),
                str(boundary_settlement.get("boundary_confirmation_line", "")),
                str(leave_and_return.get("lightweight_closure_line", "")),
            ],
        },
        {
            "section_id": "entries",
            "heading": "主要内容条目",
            "lines": entry_lines,
        },
        {
            "section_id": "permissions",
            "heading": "权限与边界摘要",
            "lines": summarize_permissions(permission_items),
        },
        {
            "section_id": "changes",
            "heading": "阶段变化摘要",
            "lines": summarize_changes(safe_list(bundle.get("changelog"))),
        },
        {
            "section_id": "meaning_shift",
            "heading": "阶段重心观察",
            "lines": [str(semantic_shift_insight.get("summary", "当前未生成足够变化证据。"))],
        },
        {
            "section_id": "next_review",
            "heading": "下一次回看窗口",
            "lines": [
                str(next_review_window.get("user_line", "")),
                f"窗口依据：{next_review_window.get('reason', 'time_cycle')}",
            ],
        },
    ]


def build_plain_text_preview(product_name: str, sections: list[dict[str, Any]]) -> str:
    lines: list[str] = [product_name, "=" * len(product_name), ""]
    for section in sections:
        heading = str(section.get("heading", "")).strip()
        if heading:
            lines.append(heading)
            lines.append("-" * len(heading))
        for line in safe_list(section.get("lines")):
            text = str(line).rstrip()
            lines.append(text)
        lines.append("")
    return "\n".join(lines).strip() + "\n"


def validate_internal_draft(bundle: dict[str, Any]) -> None:
    missing = sorted(field for field in REQUIRED_TOP_LEVEL_FIELDS if field not in bundle)
    if missing:
        raise ValueError("Internal draft bundle is missing required fields: " + ",".join(missing))

    if str(bundle.get("bundle_layer", "")).strip() != "internal_draft":
        raise ValueError("prepare_anxince_pdf.py only accepts bundle_layer=internal_draft.")

    target_product = bundle.get("target_product")
    if not isinstance(target_product, dict):
        raise ValueError("target_product must be an object.")
    if str(target_product.get("name", "")).strip() != "安心册":
        raise ValueError("target_product.name must be 安心册.")
    if str(target_product.get("format", "")).strip().lower() != "pdf":
        raise ValueError("target_product.format must be pdf.")

    manifest = bundle.get("manifest")
    if not isinstance(manifest, dict):
        raise ValueError("manifest must be an object.")
    if not str(manifest.get("export_id", "")).strip():
        raise ValueError("manifest.export_id is required.")

    render_contract = bundle.get("render_contract")
    if not isinstance(render_contract, dict):
        raise ValueError("render_contract must be an object.")

    if not isinstance(bundle.get("entries"), list):
        raise ValueError("entries must be a list.")
    if not isinstance(bundle.get("changelog"), list):
        raise ValueError("changelog must be a list.")
    if not isinstance(bundle.get("permissions_snapshot"), dict):
        raise ValueError("permissions_snapshot must be an object.")


def prepare_pdf_payload(bundle: dict[str, Any]) -> dict[str, Any]:
    manifest = bundle["manifest"]
    target_product = bundle["target_product"]
    render_contract = bundle["render_contract"]
    entries = safe_list(bundle.get("entries"))
    changelog = safe_list(bundle.get("changelog"))
    review_snapshot = bundle.get("review_snapshot", {}) if isinstance(bundle.get("review_snapshot"), dict) else {}
    semantic_shift_insight = bundle.get("semantic_shift_insight", {}) if isinstance(bundle.get("semantic_shift_insight"), dict) else {}
    product_stage_summary = map_stage_summary_to_pdf_product(manifest.get("stage_summary", {}))
    sections = build_document_sections(bundle)
    plain_text_preview = build_plain_text_preview(
        product_name=str(target_product.get("name", "安心册")),
        sections=sections,
    )

    return {
        "product_layer": "pdf_product",
        "product_name": str(target_product.get("name", "安心册")),
        "product_format": "pdf",
        "source_bundle_layer": "internal_draft",
        "source_export_id": str(manifest.get("export_id", "")),
        "render_status": "prepared_for_pdf_renderer",
        "render_contract": {
            "content_spec_status": str(render_contract.get("content_spec_status", "pending_user_details")),
            "layout_spec_status": str(render_contract.get("layout_spec_status", "pending_user_details")),
            "renderer_status": "ready_for_pdf_renderer",
            "next_step": "render_anxince_pdf.py",
        },
        "product_summary": {
            "entries_count": len(entries),
            "changes_count": len(changelog),
            "exported_at": str(manifest.get("exported_at", "")),
            "stage_label": str(manifest.get("stage_label", "")),
            "review_snapshot_source": str(review_snapshot.get("snapshot_source", "")),
            "semantic_shift_source": str(semantic_shift_insight.get("source", "")),
        },
        "pdf_payload": {
            "document_title": "安心册",
            "product_format": "pdf",
            "document_sections": sections,
            "plain_text_preview": plain_text_preview,
            "stage_summary": product_stage_summary,
            "entries": entries,
            "changelog": changelog,
            "review_snapshot": review_snapshot,
            "next_review_window": bundle.get("next_review_window", {}),
            "semantic_shift_insight": semantic_shift_insight,
            "permissions_snapshot": bundle.get("permissions_snapshot", {}),
        },
    }


def main() -> None:
    args = parse_args()
    bundle = load_json(Path(args.input))
    validate_internal_draft(bundle)
    prepared = prepare_pdf_payload(bundle)
    output_path = Path(args.output)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    with output_path.open("w", encoding="utf-8") as f:
        json.dump(prepared, f, ensure_ascii=False, indent=2)
        f.write("\n")


if __name__ == "__main__":
    main()
