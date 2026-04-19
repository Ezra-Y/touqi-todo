#!/usr/bin/env python3
"""Render a visually polished 安心册 PDF from prepared PDF payload using reportlab."""

from __future__ import annotations

import argparse
import json
import os
from pathlib import Path
from typing import Any

try:
    from reportlab.lib.pagesizes import A4
    from reportlab.lib.units import mm
    from reportlab.lib.colors import HexColor, white, black
    from reportlab.lib.styles import ParagraphStyle
    from reportlab.lib.enums import TA_CENTER, TA_LEFT
    from reportlab.platypus import (
        SimpleDocTemplate,
        Paragraph,
        Spacer,
        Table,
        TableStyle,
        PageBreak,
        HRFlowable,
    )
    from reportlab.pdfbase import pdfmetrics
    from reportlab.pdfbase.ttfonts import TTFont

    HAS_REPORTLAB = True
except ImportError:
    HAS_REPORTLAB = False


# ---------------------------------------------------------------------------
# Color palette
# ---------------------------------------------------------------------------
C_PRIMARY = HexColor("#1E7C9A") if HAS_REPORTLAB else None
C_ACCENT = HexColor("#E56B24") if HAS_REPORTLAB else None
C_GOLD_LIGHT = HexColor("#F5B945") if HAS_REPORTLAB else None
C_TEXT = HexColor("#29231E") if HAS_REPORTLAB else None
C_TEXT_MUTED = HexColor("#79695C") if HAS_REPORTLAB else None
C_TEXT_LIGHT = HexColor("#B0A296") if HAS_REPORTLAB else None
C_BG_CARD = HexColor("#FBF5E9") if HAS_REPORTLAB else None
C_BG_WARM = HexColor("#F5E3C8") if HAS_REPORTLAB else None
C_DIVIDER = HexColor("#DCCAB8") if HAS_REPORTLAB else None
C_DIVIDER_LIGHT = HexColor("#EFE2CD") if HAS_REPORTLAB else None

CONTENT_TYPE_COLORS = {
    "message": HexColor("#5CB2D4") if HAS_REPORTLAB else None,
    "instruction": HexColor("#E56B24") if HAS_REPORTLAB else None,
    "asset_note": HexColor("#1E7C9A") if HAS_REPORTLAB else None,
    "contact_note": HexColor("#BC4A30") if HAS_REPORTLAB else None,
    "wish": HexColor("#F5B945") if HAS_REPORTLAB else None,
    "other": HexColor("#658C98") if HAS_REPORTLAB else None,
}
CONTENT_TYPE_LABELS = {
    "message": "留言", "instruction": "指令", "asset_note": "资产",
    "contact_note": "联系人", "wish": "愿望", "other": "其他",
}
VISIBILITY_LABELS = {
    "private_owner": "仅自己可见", "shared_readonly": "指定人可看",
    "shared_editable": "指定人可编辑", "export_limited": "限制导出",
    "restricted": "受限可见", "public": "公开",
}
RECIPIENT_LABELS = {
    "self": "自己", "family": "家人", "friend": "朋友",
    "executor": "执行人", "public": "公开", "owner": "自己",
}

PAGE_W, PAGE_H = A4 if HAS_REPORTLAB else (595, 842)
MARGIN_LR = 25 * mm if HAS_REPORTLAB else 71

HEADER_TEXT = "头 七 待 办   ·   T O U Q I - T O D O"
FOOTER_QUOTE = "\u201c提前安顿好\uff0c余生没烦恼\u201d"

# Thin space for refined letter spacing
_TS = "\u2009"


def translate_recipient(r: str) -> str:
    if ":" in r:
        parts = r.split(":", 1)
        prefix = RECIPIENT_LABELS.get(parts[0], parts[0])
        return f"{prefix}（{parts[1]}）"
    return RECIPIENT_LABELS.get(r, r)


# ---------------------------------------------------------------------------
# Font registration: Songti (宋体) + Kaiti (楷体)
# ---------------------------------------------------------------------------
def register_fonts() -> tuple[str, str]:
    """Register Songti (for titles/header) and Kaiti (for body). Returns (title_font, body_font)."""
    if not HAS_REPORTLAB:
        return "Helvetica", "Helvetica"

    title_font = "Helvetica"
    body_font = "Helvetica"

    # --- Songti / Serif (titles, header, footer) ---
    song_candidates = [
        ("/System/Library/Fonts/Supplemental/Songti.ttc", 0),
        ("/System/Library/Fonts/STSong.ttf", None),
        ("C:/Windows/Fonts/simsun.ttc", 0),
        ("C:/Windows/Fonts/SimSun.ttf", None),
        ("/usr/share/fonts/opentype/noto/NotoSerifCJK-Regular.ttc", 0),
        ("/usr/share/fonts/truetype/noto/NotoSerifCJK-Regular.ttc", 0),
    ]
    for fp, fi in song_candidates:
        if os.path.exists(fp):
            try:
                if fi is not None:
                    pdfmetrics.registerFont(TTFont("Songti", fp, subfontIndex=fi))
                else:
                    pdfmetrics.registerFont(TTFont("Songti", fp))
                title_font = "Songti"
                break
            except Exception:
                continue

    # --- Kaiti / 楷体 (body text) ---
    kai_candidates = [
        ("/System/Library/Fonts/Supplemental/STKaiti.ttf", None),
        ("/System/Library/Fonts/STKaiti.ttf", None),
        ("/Library/Fonts/Kaiti.ttc", 0),
        ("C:/Windows/Fonts/simkai.ttf", None),
        ("/usr/share/fonts/truetype/arphic/ukai.ttc", 0),
    ]
    for fp, fi in kai_candidates:
        if os.path.exists(fp):
            try:
                if fi is not None:
                    pdfmetrics.registerFont(TTFont("Kaiti", fp, subfontIndex=fi))
                else:
                    pdfmetrics.registerFont(TTFont("Kaiti", fp))
                body_font = "Kaiti"
                break
            except Exception:
                continue

    # Fallback chain: if either not found, try common CJK fonts
    fallback_candidates = [
        ("/System/Library/Fonts/PingFang.ttc", 0),
        ("C:/Windows/Fonts/msyh.ttc", 0),
        ("C:/Windows/Fonts/simhei.ttf", None),
        ("/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc", 0),
        ("/usr/share/fonts/truetype/noto/NotoSansCJK-Regular.ttc", 0),
        (str(Path(__file__).parent.parent / "assets" / "NotoSansSC-Regular.ttf"), None),
    ]
    if title_font == "Helvetica" or body_font == "Helvetica":
        for fp, fi in fallback_candidates:
            if os.path.exists(fp):
                try:
                    if fi is not None:
                        pdfmetrics.registerFont(TTFont("CJKFallback", fp, subfontIndex=fi))
                    else:
                        pdfmetrics.registerFont(TTFont("CJKFallback", fp))
                    if title_font == "Helvetica":
                        title_font = "CJKFallback"
                    if body_font == "Helvetica":
                        body_font = "CJKFallback"
                    break
                except Exception:
                    continue

    # Last resort: CID font
    if title_font == "Helvetica" or body_font == "Helvetica":
        try:
            from reportlab.pdfbase.cidfonts import UnicodeCIDFont
            pdfmetrics.registerFont(UnicodeCIDFont("STSong-Light"))
            if title_font == "Helvetica":
                title_font = "STSong-Light"
            if body_font == "Helvetica":
                body_font = "STSong-Light"
        except Exception:
            pass

    return title_font, body_font


# ---------------------------------------------------------------------------
# Page callbacks: header + footer
# ---------------------------------------------------------------------------
_TITLE_FONT = "Helvetica"


def _draw_header_footer(canvas, doc):
    canvas.saveState()
    # Header
    canvas.setFont(_TITLE_FONT, 7.5)
    canvas.setFillColor(C_TEXT_LIGHT)
    canvas.drawCentredString(PAGE_W / 2, PAGE_H - 14 * mm, HEADER_TEXT)
    canvas.setStrokeColor(C_DIVIDER)
    canvas.setLineWidth(0.4)
    canvas.line(MARGIN_LR, PAGE_H - 16.5 * mm, PAGE_W - MARGIN_LR, PAGE_H - 16.5 * mm)
    # Footer
    canvas.setFont(_TITLE_FONT, 7.5)
    canvas.setFillColor(C_TEXT_LIGHT)
    canvas.drawCentredString(PAGE_W / 2, 10 * mm, f'{FOOTER_QUOTE}    {doc.page}')
    canvas.setStrokeColor(C_DIVIDER)
    canvas.line(MARGIN_LR, 14 * mm, PAGE_W - MARGIN_LR, 14 * mm)
    canvas.restoreState()


def _draw_cover_footer(canvas, doc):
    pass


# ---------------------------------------------------------------------------
# Styles
# ---------------------------------------------------------------------------
def build_styles(title_font: str, body_font: str) -> dict[str, Any]:
    return {
        "cover_title": ParagraphStyle(
            "cover_title", fontName=title_font, fontSize=56, textColor=C_TEXT,
            alignment=TA_CENTER, spaceAfter=2 * mm, leading=66,
        ),
        "cover_subtitle_en": ParagraphStyle(
            "cover_subtitle_en", fontName=title_font, fontSize=16, textColor=C_TEXT_MUTED,
            alignment=TA_CENTER, spaceAfter=10 * mm, leading=22,
        ),
        "cover_tagline": ParagraphStyle(
            "cover_tagline", fontName=body_font, fontSize=11, textColor=C_TEXT_LIGHT,
            alignment=TA_CENTER, spaceAfter=4 * mm, leading=18,
        ),
        "cover_date": ParagraphStyle(
            "cover_date", fontName=body_font, fontSize=10, textColor=C_TEXT_LIGHT,
            alignment=TA_CENTER, leading=16,
        ),
        "section_heading": ParagraphStyle(
            "section_heading", fontName=title_font, fontSize=16, textColor=C_PRIMARY,
            spaceBefore=10 * mm, spaceAfter=0.5 * mm, leading=22,
        ),
        "body": ParagraphStyle(
            "body", fontName=body_font, fontSize=11, textColor=C_TEXT,
            leading=19, spaceAfter=2 * mm,
        ),
        "body_muted": ParagraphStyle(
            "body_muted", fontName=body_font, fontSize=10, textColor=C_TEXT_MUTED,
            leading=16, spaceAfter=2 * mm,
        ),
        "entry_title": ParagraphStyle(
            "entry_title", fontName=title_font, fontSize=12, textColor=C_TEXT,
            leading=18, spaceBefore=3 * mm, spaceAfter=1 * mm,
        ),
        "badge": ParagraphStyle(
            "badge", fontName=body_font, fontSize=9, textColor=white if HAS_REPORTLAB else None,
            alignment=TA_CENTER, leading=14,
        ),
        "insight": ParagraphStyle(
            "insight", fontName=body_font, fontSize=11, textColor=C_TEXT_MUTED,
            leading=19, spaceAfter=2 * mm, alignment=TA_LEFT,
        ),
        "credential_label": ParagraphStyle(
            "credential_label", fontName=body_font, fontSize=10, textColor=C_TEXT_MUTED,
            leading=16,
        ),
        "credential_value": ParagraphStyle(
            "credential_value", fontName=body_font, fontSize=11, textColor=C_TEXT,
            leading=18,
        ),
        "table_header": ParagraphStyle(
            "table_header", fontName=title_font, fontSize=10,
            textColor=white if HAS_REPORTLAB else None, leading=14,
        ),
        "table_cell": ParagraphStyle(
            "table_cell", fontName=body_font, fontSize=10, textColor=C_TEXT, leading=14,
        ),
    }


# ---------------------------------------------------------------------------
# Cover
# ---------------------------------------------------------------------------
def build_cover(styles: dict, payload: dict[str, Any]) -> list[Any]:
    product_summary = payload.get("product_summary", {})
    exported_at = str(product_summary.get("exported_at", "")).split("T")[0]

    tagline = _TS.join("陪你一起安顿生命的印记") + "，　" + _TS.join("梳理时光的意义")

    elements = [
        Spacer(1, 65 * mm),
        Paragraph("安心册", styles["cover_title"]),
        Paragraph("S E R E N I T Y   F O L I O", styles["cover_subtitle_en"]),
        HRFlowable(width="30%", thickness=0.6, color=C_GOLD_LIGHT, spaceAfter=8 * mm),
        Paragraph(tagline, styles["cover_tagline"]),
        Spacer(1, 55 * mm),
        Paragraph(exported_at, styles["cover_date"]),
        PageBreak(),
    ]
    return elements


# ---------------------------------------------------------------------------
# Stage summary (simple card style)
# ---------------------------------------------------------------------------
def build_stage_summary(styles: dict, payload: dict[str, Any]) -> list[Any]:
    pdf_payload = payload.get("pdf_payload", {})
    stage_summary = pdf_payload.get("stage_summary", {})
    completion = stage_summary.get("stage_completion", {})
    boundary = stage_summary.get("boundary_settlement", {})
    closure = stage_summary.get("leave_and_return", {})

    lines = [
        str(completion.get("completion_fact_line", "")),
        str(boundary.get("boundary_confirmation_line", "")),
        str(closure.get("lightweight_closure_line", "")),
    ]
    lines = [l for l in lines if l.strip()]

    elements = [
        Paragraph("阶段摘要", styles["section_heading"]),
        HRFlowable(width="100%", thickness=0.3, color=C_TEXT_LIGHT, spaceAfter=4 * mm),
    ]

    if lines:
        cell_content = "<br/><br/>".join(lines)
        card = Table([[Paragraph(cell_content, styles["body"])]], colWidths=[155 * mm])
        card.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, -1), C_BG_CARD),
            ("TOPPADDING", (0, 0), (-1, -1), 5 * mm),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 5 * mm),
            ("LEFTPADDING", (0, 0), (-1, -1), 5 * mm),
            ("RIGHTPADDING", (0, 0), (-1, -1), 5 * mm),
            ("ROUNDEDCORNERS", [3 * mm, 3 * mm, 3 * mm, 3 * mm]),
        ]))
        elements.append(card)
    else:
        elements.append(Paragraph("暂无阶段摘要。", styles["body_muted"]))

    elements.append(Spacer(1, 4 * mm))
    return elements


# ---------------------------------------------------------------------------
# Credential block
# ---------------------------------------------------------------------------
def build_credential_block(styles: dict, entry: dict[str, Any]) -> list[Any]:
    credentials = entry.get("credentials", {})
    if not isinstance(credentials, dict):
        credentials = {}
    account_val = str(credentials.get("account", "")).strip()
    password_val = str(credentials.get("password", "")).strip()
    note_val = str(credentials.get("note", "")).strip()
    blank = "＿" * 18

    rows = [
        [Paragraph("账　号：", styles["credential_label"]),
         Paragraph(account_val or blank, styles["credential_value"])],
        [Paragraph("密　码：", styles["credential_label"]),
         Paragraph(password_val or blank, styles["credential_value"])],
    ]
    if note_val:
        rows.append([Paragraph("备　注：", styles["credential_label"]),
                     Paragraph(note_val, styles["credential_value"])])

    cred_table = Table(rows, colWidths=[20 * mm, 120 * mm])
    cred_table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, -1), C_BG_WARM),
        ("TOPPADDING", (0, 0), (-1, -1), 2 * mm),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 2 * mm),
        ("LEFTPADDING", (0, 0), (-1, -1), 3 * mm),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("ROUNDEDCORNERS", [2 * mm, 2 * mm, 2 * mm, 2 * mm]),
    ]))
    return [Spacer(1, 1 * mm), cred_table]


# ---------------------------------------------------------------------------
# Entries
# ---------------------------------------------------------------------------
def build_entries_section(styles: dict, payload: dict[str, Any]) -> list[Any]:
    pdf_payload = payload.get("pdf_payload", {})
    entries = pdf_payload.get("entries", [])

    elements = [
        Paragraph("整理内容", styles["section_heading"]),
        HRFlowable(width="100%", thickness=0.3, color=C_TEXT_LIGHT, spaceAfter=4 * mm),
    ]

    if not entries:
        elements.append(Paragraph("当前没有可纳入安心册的正式内容。", styles["body_muted"]))
        return elements

    for i, entry in enumerate(entries):
        if not isinstance(entry, dict):
            continue
        title = str(entry.get("title", "")).strip() or "未命名条目"
        content_type = str(entry.get("content_type", "other")).strip()
        raw_recipients = entry.get("recipients") or []
        recipients = "、".join(translate_recipient(str(x)) for x in raw_recipients) or "自己"
        content = str(entry.get("content", "")).strip() or "无内容"
        updated_at = str(entry.get("updated_at", "")).strip()

        type_color = CONTENT_TYPE_COLORS.get(content_type, CONTENT_TYPE_COLORS["other"])
        type_label = CONTENT_TYPE_LABELS.get(content_type, content_type)

        badge_table = Table(
            [[Paragraph(type_label, styles["badge"])]],
            colWidths=[16 * mm], rowHeights=[6 * mm],
        )
        badge_table.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (0, 0), type_color),
            ("ALIGN", (0, 0), (0, 0), "CENTER"),
            ("VALIGN", (0, 0), (0, 0), "MIDDLE"),
            ("TOPPADDING", (0, 0), (0, 0), 1),
            ("BOTTOMPADDING", (0, 0), (0, 0), 1),
            ("ROUNDEDCORNERS", [2 * mm, 2 * mm, 2 * mm, 2 * mm]),
        ]))

        title_row = Table(
            [[badge_table, Paragraph(f"<b>{title}</b>", styles["entry_title"])]],
            colWidths=[20 * mm, 135 * mm],
        )
        title_row.setStyle(TableStyle([
            ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
            ("LEFTPADDING", (0, 0), (0, 0), 0),
            ("LEFTPADDING", (1, 0), (1, 0), 2 * mm),
        ]))
        elements.append(title_row)

        meta_parts = [f"给：{recipients}"]
        if updated_at:
            meta_parts.append(f"更新于 {updated_at.split('T')[0]}")
        elements.append(Paragraph("　　".join(meta_parts), styles["body_muted"]))
        elements.append(Paragraph(content.replace("\n", "<br/>"), styles["body"]))

        if content_type in ("asset_note", "instruction") and (
            entry.get("credentials") is not None or content_type == "asset_note"
        ):
            elements.extend(build_credential_block(styles, entry))

        if i < len(entries) - 1:
            elements.append(Spacer(1, 2 * mm))
            elements.append(HRFlowable(width="100%", thickness=0.5, color=C_DIVIDER_LIGHT))

    elements.append(Spacer(1, 4 * mm))
    return elements


# ---------------------------------------------------------------------------
# Permissions table
# ---------------------------------------------------------------------------
def build_permissions_table(styles: dict, payload: dict[str, Any]) -> list[Any]:
    pdf_payload = payload.get("pdf_payload", {})
    permissions = pdf_payload.get("permissions_snapshot", {})
    items = permissions.get("items", [])
    entries = pdf_payload.get("entries", [])
    title_map = {}
    for e in entries:
        if isinstance(e, dict):
            title_map[str(e.get("entry_id", ""))] = str(e.get("title", "")).strip() or "未命名"

    elements = [
        Paragraph("权限与边界", styles["section_heading"]),
        HRFlowable(width="100%", thickness=0.3, color=C_TEXT_LIGHT, spaceAfter=4 * mm),
    ]
    if not items:
        elements.append(Paragraph("当前没有权限配置。", styles["body_muted"]))
        return elements

    header = [
        Paragraph("条目", styles["table_header"]),
        Paragraph("可见范围", styles["table_header"]),
        Paragraph("保护状态", styles["table_header"]),
    ]
    rows = [header]
    for item in items:
        if not isinstance(item, dict):
            continue
        entry_id = str(item.get("entry_id", ""))
        display_title = title_map.get(entry_id, entry_id)[:16]
        visibility_raw = str(item.get("visibility", "private_owner"))
        visibility = VISIBILITY_LABELS.get(visibility_raw, visibility_raw)
        masked = len(item.get("masked_fields", []))
        removed = len(item.get("removed_fields", []))
        parts = []
        if visibility_raw == "private_owner":
            parts.append("已锁定")
        if masked > 0:
            parts.append(f"{masked} 项已遮蔽")
        if removed > 0:
            parts.append(f"{removed} 项已剔除")
        if not parts:
            parts.append("无额外保护")
        rows.append([
            Paragraph(display_title, styles["table_cell"]),
            Paragraph(visibility, styles["table_cell"]),
            Paragraph("；".join(parts), styles["table_cell"]),
        ])

    table = Table(rows, colWidths=[50 * mm, 45 * mm, 60 * mm])
    table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), C_PRIMARY),
        ("TEXTCOLOR", (0, 0), (-1, 0), white),
        ("ALIGN", (0, 0), (-1, 0), "CENTER"),
        ("BACKGROUND", (0, 1), (-1, -1), C_BG_CARD),
        ("GRID", (0, 0), (-1, -1), 0.5, C_DIVIDER),
        ("TOPPADDING", (0, 0), (-1, -1), 2.5 * mm),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 2.5 * mm),
        ("LEFTPADDING", (0, 0), (-1, -1), 3 * mm),
        *[("BACKGROUND", (0, i), (-1, i), white) for i in range(1, len(rows), 2)],
    ]))
    elements.append(table)
    elements.append(Spacer(1, 4 * mm))
    return elements


# ---------------------------------------------------------------------------
# Insight (left-aligned, grey card)
# ---------------------------------------------------------------------------
def build_insight_section(styles: dict, payload: dict[str, Any]) -> list[Any]:
    pdf_payload = payload.get("pdf_payload", {})
    insight = pdf_payload.get("semantic_shift_insight", {})
    summary = str(insight.get("summary", "")).strip()

    elements = [
        Paragraph("阶段观察", styles["section_heading"]),
        HRFlowable(width="100%", thickness=0.3, color=C_TEXT_LIGHT, spaceAfter=4 * mm),
    ]
    if summary:
        card = Table([[Paragraph(summary, styles["insight"])]], colWidths=[155 * mm])
        card.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, -1), C_BG_CARD),
            ("TOPPADDING", (0, 0), (-1, -1), 5 * mm),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 5 * mm),
            ("LEFTPADDING", (0, 0), (-1, -1), 5 * mm),
            ("RIGHTPADDING", (0, 0), (-1, -1), 5 * mm),
            ("ROUNDEDCORNERS", [3 * mm, 3 * mm, 3 * mm, 3 * mm]),
        ]))
        elements.append(card)
    else:
        elements.append(Paragraph("当前未生成足够变化证据。", styles["body_muted"]))
    elements.append(Spacer(1, 4 * mm))
    return elements


# ---------------------------------------------------------------------------
# Fallback renderer
# ---------------------------------------------------------------------------
def build_fallback_pdf_bytes(preview_text: str) -> bytes:
    MAX_C = 40
    TY, BY, LH = 792, 50, 16
    lr: list[str] = []
    for raw in preview_text.splitlines():
        s = raw.rstrip()
        if not s:
            lr.append("")
            continue
        while len(s) > MAX_C:
            lr.append(s[:MAX_C])
            s = s[MAX_C:]
        lr.append(s)
    lr = lr or [""]
    lpp = max(1, (TY - BY) // LH)
    pgs = [lr[i:i+lpp] for i in range(0, len(lr), lpp)] or [[""]]
    def h(t):
        return t.encode("utf-16-be").hex().upper()
    ob, pn, nx = [], [], 5
    ob.append(b"<< /Type /Catalog /Pages 2 0 R >>")
    ob.append(b"<< /Type /Pages /Kids [] /Count 0 >>")
    ob.append(b"<< /Type /Font /Subtype /Type0 /BaseFont /STSong-Light /Encoding /UniGB-UCS2-H /DescendantFonts [4 0 R] >>")
    ob.append(b"<< /Type /Font /Subtype /CIDFontType0 /BaseFont /STSong-Light /CIDSystemInfo << /Registry (Adobe) /Ordering (GB1) /Supplement 4 >> /DW 1000 >>")
    for pl in pgs:
        pn.append(nx)
        cl = ["BT", "/F1 12 Tf", "16 TL", f"50 {TY} Td"]
        f = True
        for ln in pl:
            if f: f = False
            else: cl.append("T*")
            cl.append(f"<{h(ln)}> Tj")
        cl.append("ET")
        cb = "\n".join(cl).encode("ascii")
        ob.append(f"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 595 842] /Resources << /Font << /F1 3 0 R >> >> /Contents {nx+1} 0 R >>".encode("ascii"))
        ob.append(b"<< /Length " + str(len(cb)).encode("ascii") + b" >>\nstream\n" + cb + b"\nendstream")
        nx += 2
    k = " ".join(f"{n} 0 R" for n in pn)
    ob[1] = f"<< /Type /Pages /Kids [{k}] /Count {len(pn)} >>".encode("ascii")
    o = bytearray(b"%PDF-1.4\n%\xe2\xe3\xcf\xd3\n")
    of = [0]
    for i, x in enumerate(ob, 1):
        of.append(len(o))
        o += f"{i} 0 obj\n".encode("ascii") + x + b"\nendobj\n"
    xp = len(o)
    o += f"xref\n0 {len(ob)+1}\n".encode("ascii") + b"0000000000 65535 f \n"
    for ff in of[1:]:
        o += f"{ff:010d} 00000 n \n".encode("ascii")
    o += f"trailer\n<< /Size {len(ob)+1} /Root 1 0 R >>\nstartxref\n{xp}\n%%EOF\n".encode("ascii")
    return bytes(o)


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------
def render_with_reportlab(payload: dict[str, Any], output_path: Path) -> None:
    global _TITLE_FONT
    title_font, body_font = register_fonts()
    _TITLE_FONT = title_font
    styles = build_styles(title_font, body_font)

    doc = SimpleDocTemplate(
        str(output_path), pagesize=A4,
        leftMargin=MARGIN_LR, rightMargin=MARGIN_LR,
        topMargin=22 * mm, bottomMargin=20 * mm,
        title="安心册", author="头七待办",
    )

    elements: list[Any] = []
    elements.extend(build_cover(styles, payload))
    elements.extend(build_stage_summary(styles, payload))
    elements.extend(build_entries_section(styles, payload))
    elements.extend(build_permissions_table(styles, payload))
    elements.extend(build_insight_section(styles, payload))

    output_path.parent.mkdir(parents=True, exist_ok=True)
    doc.build(elements, onFirstPage=_draw_cover_footer, onLaterPages=_draw_header_footer)


def render_with_fallback(payload: dict[str, Any], output_path: Path) -> None:
    preview_text = str(payload["pdf_payload"]["plain_text_preview"])
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_bytes(build_fallback_pdf_bytes(preview_text))


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Render 安心册 PDF from prepared payload.")
    parser.add_argument("--input", required=True, help="Prepared PDF payload JSON path.")
    parser.add_argument("--output", required=True, help="Output PDF path.")
    return parser.parse_args()


def load_json(path: Path) -> dict[str, Any]:
    with path.open("r", encoding="utf-8") as f:
        data = json.load(f)
    if not isinstance(data, dict):
        raise ValueError("Input JSON must be an object.")
    return data


def validate_prepared_payload(payload: dict[str, Any]) -> None:
    if str(payload.get("product_layer", "")).strip() != "pdf_product":
        raise ValueError("render_anxince_pdf.py only accepts product_layer=pdf_product.")
    if str(payload.get("product_name", "")).strip() != "安心册":
        raise ValueError("product_name must be 安心册.")
    if str(payload.get("product_format", "")).strip().lower() != "pdf":
        raise ValueError("product_format must be pdf.")
    if str(payload.get("render_status", "")).strip() != "prepared_for_pdf_renderer":
        raise ValueError("render_status must be prepared_for_pdf_renderer.")
    rc = payload.get("render_contract")
    if not isinstance(rc, dict):
        raise ValueError("render_contract must be an object.")
    if str(rc.get("renderer_status", "")).strip() != "ready_for_pdf_renderer":
        raise ValueError("renderer_status must be ready_for_pdf_renderer.")
    pp = payload.get("pdf_payload")
    if not isinstance(pp, dict):
        raise ValueError("pdf_payload must be an object.")
    if not str(pp.get("document_title", "")).strip():
        raise ValueError("pdf_payload.document_title is required.")


def render_pdf(payload: dict[str, Any], output_path: Path) -> None:
    if HAS_REPORTLAB:
        render_with_reportlab(payload, output_path)
    else:
        render_with_fallback(payload, output_path)


def main() -> None:
    args = parse_args()
    payload = load_json(Path(args.input))
    validate_prepared_payload(payload)
    render_pdf(payload, Path(args.output))


if __name__ == "__main__":
    main()
