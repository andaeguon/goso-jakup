"""A4 작업계획서 PDF 생성 (한글 폰트)."""
from __future__ import annotations

import os
from pathlib import Path

from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER, TA_LEFT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import (
    Image,
    PageBreak,
    Paragraph,
    SimpleDocTemplate,
    Spacer,
    Table,
    TableStyle,
)

NAVY = colors.HexColor("#1B365D")
RED = colors.HexColor("#C62828")


def _find_font() -> str:
    candidates = [
        r"C:\Windows\Fonts\malgun.ttf",
        r"C:\Windows\Fonts\malgunbd.ttf",
        "/usr/share/fonts/truetype/nanum/NanumGothic.ttf",
        "/System/Library/Fonts/AppleSDGothicNeo.ttc",
    ]
    for p in candidates:
        if os.path.exists(p):
            return p
    return ""


FONT_PATH = _find_font()
if FONT_PATH:
    pdfmetrics.registerFont(TTFont("Ko", FONT_PATH))
    FONT = "Ko"
else:
    FONT = "Helvetica"


def _styles() -> dict:
    ss = getSampleStyleSheet()
    ss.add(ParagraphStyle(name="KoTitle", fontName=FONT, fontSize=16, leading=22, alignment=TA_CENTER, textColor=NAVY, spaceAfter=8))
    ss.add(ParagraphStyle(name="KoH", fontName=FONT, fontSize=12, leading=18, textColor=NAVY, spaceBefore=10, spaceAfter=6))
    ss.add(ParagraphStyle(name="Ko", fontName=FONT, fontSize=9, leading=14, alignment=TA_LEFT))
    ss.add(ParagraphStyle(name="KoSmall", fontName=FONT, fontSize=8, leading=12))
    ss.add(ParagraphStyle(name="KoCenter", fontName=FONT, fontSize=9, leading=13, alignment=TA_CENTER))
    ss.add(ParagraphStyle(name="KoRed", fontName=FONT, fontSize=9, leading=14, textColor=RED))
    return ss


def _p(text, style) -> Paragraph:
    return Paragraph(str(text or "-").replace("\n", "<br/>"), style)


def _kv_table(rows: list[tuple[str, str]], styles, col1=42 * mm) -> Table:
    data = [[_p(k, styles["Ko"]), _p(v, styles["Ko"])] for k, v in rows]
    t = Table(data, colWidths=[col1, 140 * mm])
    t.setStyle(
        TableStyle(
            [
                ("FONTNAME", (0, 0), (-1, -1), FONT),
                ("BACKGROUND", (0, 0), (0, -1), colors.HexColor("#EEF2F7")),
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
                ("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#C5D0DE")),
                ("LEFTPADDING", (0, 0), (-1, -1), 4),
                ("RIGHTPADDING", (0, 0), (-1, -1), 4),
                ("TOPPADDING", (0, 0), (-1, -1), 4),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
            ]
        )
    )
    return t


def _safe_name(s: str) -> str:
    keep = []
    for ch in s:
        if ch.isalnum() or ch in ("_", "-", ".", " "):
            keep.append(ch)
        else:
            keep.append("_")
    return "".join(keep).strip() or "file"


def pdf_filename(payload: dict) -> str:
    b = payload["basic"]
    return _safe_name(f"{b['work_date']}_{b['site_name']}_{b['contractor']}_고소작업계획서.pdf")


def build_pdf(payload: dict, out_path: Path, checklist_cfg: dict) -> Path:
    out_path.parent.mkdir(parents=True, exist_ok=True)
    styles = _styles()
    doc = SimpleDocTemplate(
        str(out_path),
        pagesize=A4,
        leftMargin=14 * mm,
        rightMargin=14 * mm,
        topMargin=14 * mm,
        bottomMargin=14 * mm,
        title="고소작업차량 작업계획서",
    )
    story = []
    b = payload["basic"]
    e = payload["equip"]
    story.append(_p("고소작업차량 작업계획서", styles["KoTitle"]))
    story.append(
        _p(
            f"문서번호: {payload.get('doc_no','')} &nbsp;&nbsp; 작성일자: {payload.get('created_at','')} &nbsp;&nbsp; 상태: 검토대기(작업허가 아님)",
            styles["KoCenter"],
        )
    )
    story.append(Spacer(1, 6))
    story.append(_p("1. 기본정보", styles["KoH"]))
    story.append(
        _kv_table(
            [
                ("사업장명", b.get("site_name")),
                ("업체명", b.get("contractor")),
                ("현장책임자", b.get("site_manager")),
                ("연락처", b.get("phone")),
                ("작업일자", b.get("work_date")),
                ("작업시간", f"{b.get('start_time')} ~ {b.get('end_time')}"),
                ("작업장소", b.get("location")),
                ("작업내용", b.get("work_desc")),
                ("작업높이", b.get("height")),
            ],
            styles,
        )
    )
    story.append(_p("2. 장비 및 작업자 정보", styles["KoH"]))
    story.append(
        _kv_table(
            [
                ("장비 유형", e.get("type")),
                ("제조사 및 모델명", e.get("model")),
                ("차량/장비번호", e.get("serial")),
                ("정격하중", e.get("load")),
                ("최대작업높이", e.get("max_height")),
            ],
            styles,
        )
    )
    wrows = [["역할", "성명", "연락처"]]
    for w in payload.get("workers") or []:
        wrows.append([w.get("role", ""), w.get("name", ""), w.get("phone", "")])
    wt = Table(
        [[_p(c, styles["Ko"]) for c in row] for row in wrows],
        colWidths=[50 * mm, 60 * mm, 72 * mm],
    )
    wt.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), NAVY),
                ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                ("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#C5D0DE")),
                ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                ("TOPPADDING", (0, 0), (-1, -1), 4),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
            ]
        )
    )
    story.append(Spacer(1, 4))
    story.append(wt)

    d = payload.get("detail") or {}
    story.append(_p("3. 세부 작업계획", styles["KoH"]))
    steps = d.get("steps") or []
    step_txt = "\n".join(f"{i+1}. {s}" for i, s in enumerate(steps) if str(s).strip())
    story.append(
        _kv_table(
            [
                ("작업방법 및 작업순서", d.get("method")),
                ("작업순서", step_txt),
                ("장비 설치 위치", d.get("install_pos")),
                ("장비 이동경로", d.get("move_path")),
                ("출입통제 방법", d.get("access_control")),
                ("주변 장애물 및 위험시설", d.get("hazards")),
                ("비상하강 및 구조계획", d.get("rescue")),
                ("비상연락망", d.get("emergency")),
            ],
            styles,
        )
    )

    story.append(PageBreak())
    story.append(_p("4. 작업 전 안전점검표", styles["KoH"]))
    story.append(_p("본 점검표는 현장 적용을 위한 기본안이며, 법정·제조사 기준은 관리자 검토 후 확정합니다.", styles["KoSmall"]))
    checks = payload.get("checks") or {}
    from validate import checklist_items

    items = checklist_items(checklist_cfg, e.get("type") or "")
    crows = [["항목", "결과", "비고"]]
    for it in items:
        rec = checks.get(it["id"]) or {}
        note = rec.get("improvement") or rec.get("na_reason") or ""
        if rec.get("recheck"):
            note = f"{note} / 재점검:{rec.get('recheck')}"
        crows.append([it["label"], rec.get("result", ""), note])
    ct = Table(
        [[_p(c, styles["KoSmall"]) for c in row] for row in crows],
        colWidths=[95 * mm, 28 * mm, 59 * mm],
    )
    style_cmds = [
        ("BACKGROUND", (0, 0), (-1, 0), NAVY),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#C5D0DE")),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("TOPPADDING", (0, 0), (-1, -1), 3),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 3),
    ]
    for i, row in enumerate(crows[1:], start=1):
        if row[1] == "부적합":
            style_cmds.append(("BACKGROUND", (0, i), (-1, i), colors.HexColor("#FFCDD2")))
    ct.setStyle(TableStyle(style_cmds))
    story.append(ct)

    story.append(_p("5. 위험요인 및 예방대책", styles["KoH"]))
    risks = payload.get("risks") or {}
    selected = risks.get("selected") or []
    measures = risks.get("measures") or {}
    labels = {x["id"]: x["label"] for x in (payload.get("risk_meta") or [])}
    rrows = [["위험요인", "예방대책"]]
    for rid in selected:
        rrows.append([labels.get(rid, rid), measures.get(rid, "")])
    rt = Table(
        [[_p(c, styles["Ko"]) for c in row] for row in rrows],
        colWidths=[45 * mm, 137 * mm],
    )
    rt.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), NAVY),
                ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                ("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#C5D0DE")),
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
            ]
        )
    )
    story.append(rt)

    story.append(_p("6. 첨부사진", styles["KoH"]))
    photos = payload.get("photo_paths") or []
    if not photos:
        story.append(_p("첨부 없음", styles["Ko"]))
    else:
        row_imgs = []
        for p in photos:
            if p and os.path.exists(p):
                try:
                    im = Image(p, width=80 * mm, height=55 * mm)
                    row_imgs.append(im)
                except Exception:
                    continue
            if len(row_imgs) == 2:
                story.append(Table([row_imgs], colWidths=[90 * mm, 90 * mm]))
                row_imgs = []
        if row_imgs:
            story.append(Table([row_imgs]))

    story.append(_p("7. 작성자 및 작업자 서명", styles["KoH"]))
    conf = payload.get("confirm") or {}
    story.append(
        _p(
            f"작성자: {conf.get('author_name','')} / 현장책임자: {conf.get('manager_name','')} / 안전수칙 확인: {'예' if conf.get('rules_ok') else '아니오'}",
            styles["Ko"],
        )
    )
    sigs = conf.get("signatures") or {}
    sig_cells = []
    for title, path in sigs.items():
        inner = [_p(title, styles["KoCenter"])]
        if path and os.path.exists(path):
            try:
                inner.append(Image(path, width=50 * mm, height=22 * mm))
            except Exception:
                inner.append(_p("(서명 이미지 오류)", styles["KoSmall"]))
        sig_cells.append(inner)
    if sig_cells:
        story.append(Table([sig_cells], colWidths=[182 * mm / max(1, len(sig_cells))] * len(sig_cells)))

    story.append(Spacer(1, 8))
    story.append(
        _p(
            "본 문서는 작업계획서 제출용이며, 관리자 검토 완료 전까지 작업허가로 간주하지 않습니다.",
            styles["KoSmall"],
        )
    )

    def _footer(canvas, doc_):
        canvas.saveState()
        canvas.setFont(FONT, 8)
        canvas.setFillColor(NAVY)
        canvas.drawString(14 * mm, 8 * mm, "고소작업차량 작업계획서")
        canvas.drawRightString(A4[0] - 14 * mm, 8 * mm, f"{doc_.page}")
        canvas.restoreState()

    doc.build(story, onFirstPage=_footer, onLaterPages=_footer)
    return out_path
