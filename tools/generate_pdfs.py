"""Generate the anonymised UK retail-banking PDF document set."""

from __future__ import annotations

import json
import re
from datetime import date
from pathlib import Path
from typing import Any

from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER, TA_LEFT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfbase import pdfmetrics
from reportlab.platypus import (
    PageBreak,
    Paragraph,
    SimpleDocTemplate,
    Spacer,
    Table,
    TableStyle,
)

from ivr_resolution.business import estimate_impact
from ivr_resolution.knowledge import load_documents

ROOT = Path(__file__).resolve().parents[1]
OUTPUT = ROOT / "output" / "pdf"
SOP_OUTPUT = OUTPUT / "sops"

NAVY = colors.HexColor("#12304A")
BLUE = colors.HexColor("#176B87")
TEAL = colors.HexColor("#22A699")
PALE_BLUE = colors.HexColor("#EAF4F7")
PALE_AMBER = colors.HexColor("#FFF6DC")
GREY = colors.HexColor("#5F6B76")
LIGHT_GREY = colors.HexColor("#DCE3E8")
WHITE = colors.white


def _register_fonts() -> tuple[str, str]:
    candidates = [
        (
            Path("/System/Library/Fonts/Supplemental/Arial.ttf"),
            Path("/System/Library/Fonts/Supplemental/Arial Bold.ttf"),
        ),
        (
            Path("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"),
            Path("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"),
        ),
    ]
    for regular, bold in candidates:
        if regular.exists() and bold.exists():
            pdfmetrics.registerFont(TTFont("PortfolioSans", str(regular)))
            pdfmetrics.registerFont(TTFont("PortfolioSansBold", str(bold)))
            return "PortfolioSans", "PortfolioSansBold"
    return "Helvetica", "Helvetica-Bold"


FONT, FONT_BOLD = _register_fonts()


def styles() -> dict[str, ParagraphStyle]:
    base = getSampleStyleSheet()
    return {
        "title": ParagraphStyle(
            "Title",
            parent=base["Title"],
            fontName=FONT_BOLD,
            fontSize=26,
            leading=31,
            textColor=NAVY,
            alignment=TA_LEFT,
            spaceAfter=8 * mm,
        ),
        "subtitle": ParagraphStyle(
            "Subtitle",
            parent=base["Normal"],
            fontName=FONT,
            fontSize=12,
            leading=18,
            textColor=GREY,
            spaceAfter=7 * mm,
        ),
        "section": ParagraphStyle(
            "Section",
            parent=base["Heading2"],
            fontName=FONT_BOLD,
            fontSize=16,
            leading=20,
            textColor=NAVY,
            spaceBefore=5 * mm,
            spaceAfter=3 * mm,
        ),
        "sop_title": ParagraphStyle(
            "SopTitle",
            parent=base["Heading1"],
            fontName=FONT_BOLD,
            fontSize=19,
            leading=24,
            textColor=NAVY,
            spaceAfter=4 * mm,
        ),
        "body": ParagraphStyle(
            "Body",
            parent=base["BodyText"],
            fontName=FONT,
            fontSize=10.5,
            leading=16,
            textColor=colors.HexColor("#263746"),
            spaceAfter=3 * mm,
        ),
        "small": ParagraphStyle(
            "Small",
            parent=base["BodyText"],
            fontName=FONT,
            fontSize=8.5,
            leading=12,
            textColor=GREY,
        ),
        "meta": ParagraphStyle(
            "Meta",
            parent=base["BodyText"],
            fontName=FONT_BOLD,
            fontSize=9,
            leading=12,
            textColor=BLUE,
        ),
        "metric": ParagraphStyle(
            "Metric",
            parent=base["BodyText"],
            fontName=FONT_BOLD,
            fontSize=20,
            leading=24,
            textColor=NAVY,
            alignment=TA_CENTER,
        ),
        "metric_label": ParagraphStyle(
            "MetricLabel",
            parent=base["BodyText"],
            fontName=FONT,
            fontSize=8.5,
            leading=11,
            textColor=GREY,
            alignment=TA_CENTER,
        ),
    }


STYLES = styles()


def _safe_filename(value: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", value.lower()).strip("-")


def _header_footer(canvas: Any, doc: Any) -> None:
    canvas.saveState()
    width, height = A4
    canvas.setFillColor(NAVY)
    canvas.rect(0, height - 13 * mm, width, 13 * mm, fill=True, stroke=False)
    canvas.setFillColor(WHITE)
    canvas.setFont(FONT_BOLD, 8.5)
    canvas.drawString(18 * mm, height - 8.5 * mm, "UK RETAIL BANKING - AGENT ASSIST")
    canvas.setStrokeColor(LIGHT_GREY)
    canvas.line(18 * mm, 14 * mm, width - 18 * mm, 14 * mm)
    canvas.setFillColor(GREY)
    canvas.setFont(FONT, 8)
    canvas.drawString(18 * mm, 9 * mm, "Anonymised illustrative material - not approved bank policy")
    canvas.drawRightString(width - 18 * mm, 9 * mm, f"Page {doc.page}")
    canvas.restoreState()


def _doc(path: Path, title: str) -> SimpleDocTemplate:
    path.parent.mkdir(parents=True, exist_ok=True)
    return SimpleDocTemplate(
        str(path),
        pagesize=A4,
        title=title,
        author="Anonymised UK Retail Banking GenAI Demo",
        subject="Illustrative agent-assist knowledge document",
        leftMargin=18 * mm,
        rightMargin=18 * mm,
        topMargin=24 * mm,
        bottomMargin=20 * mm,
    )


def _notice() -> Table:
    message = Paragraph(
        "<b>Document status:</b> Synthetic demonstration content. Validate every step against "
        "current approved policy, regulation, product terms, and customer circumstances before use.",
        STYLES["small"],
    )
    box = Table([[message]], colWidths=[166 * mm], hAlign="LEFT")
    box.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, -1), PALE_AMBER),
                ("BOX", (0, 0), (-1, -1), 0.7, colors.HexColor("#E3BD55")),
                ("LEFTPADDING", (0, 0), (-1, -1), 10),
                ("RIGHTPADDING", (0, 0), (-1, -1), 10),
                ("TOPPADDING", (0, 0), (-1, -1), 8),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 8),
            ]
        )
    )
    return box


def _sop_story(document: Any, include_notice: bool = True) -> list[Any]:
    story: list[Any] = [
        Paragraph(document.id, STYLES["meta"]),
        Spacer(1, 2 * mm),
        Paragraph(document.title, STYLES["sop_title"]),
        Table(
            [
                [Paragraph("PORTFOLIO AREA", STYLES["small"]), Paragraph("STATUS", STYLES["small"])],
                [
                    Paragraph(document.category.title(), STYLES["meta"]),
                    Paragraph("Illustrative / review required", STYLES["meta"]),
                ],
            ],
            colWidths=[83 * mm, 83 * mm],
            hAlign="LEFT",
            style=TableStyle(
                [
                    ("BACKGROUND", (0, 0), (-1, 0), PALE_BLUE),
                    ("BOX", (0, 0), (-1, -1), 0.5, LIGHT_GREY),
                    ("INNERGRID", (0, 0), (-1, -1), 0.35, LIGHT_GREY),
                    ("VALIGN", (0, 0), (-1, -1), "TOP"),
                    ("LEFTPADDING", (0, 0), (-1, -1), 8),
                    ("RIGHTPADDING", (0, 0), (-1, -1), 8),
                    ("TOPPADDING", (0, 0), (-1, -1), 7),
                    ("BOTTOMPADDING", (0, 0), (-1, -1), 7),
                ]
            ),
        ),
        Spacer(1, 6 * mm),
        Paragraph("Agent guidance", STYLES["section"]),
        Paragraph(document.content, STYLES["body"]),
    ]
    if document.source_url:
        story.extend(
            [
                Spacer(1, 3 * mm),
                Paragraph("Public regulatory context", STYLES["section"]),
                Paragraph(
                    f'<link href="{document.source_url}" color="#176B87">Open the supporting public reference</link>',
                    STYLES["body"],
                ),
                Paragraph(
                    "The reference supplies public context only; it does not validate this synthetic operational procedure.",
                    STYLES["small"],
                ),
            ]
        )
    if include_notice:
        story.extend([Spacer(1, 8 * mm), _notice()])
    return story


def generate_handbook(documents: list[Any]) -> Path:
    path = OUTPUT / "uk-retail-banking-sop-handbook.pdf"
    story: list[Any] = [
        Spacer(1, 30 * mm),
        Paragraph("Proactive IVR Call Resolution", STYLES["title"]),
        Paragraph(
            "An anonymised UK retail-banking knowledge portfolio for a retrieval-augmented "
            "agent-assist proof of concept.",
            STYLES["subtitle"],
        ),
        _notice(),
        Spacer(1, 12 * mm),
        Paragraph(
            f"{len(documents)} compact knowledge documents spanning everyday servicing, "
            "payments, lending, fraud, and customer-support journeys.",
            STYLES["body"],
        ),
        PageBreak(),
        Paragraph("Portfolio contents", STYLES["section"]),
    ]
    rows = [[Paragraph("ID", STYLES["meta"]), Paragraph("Document", STYLES["meta"]), Paragraph("Area", STYLES["meta"])]]
    for item in documents:
        rows.append(
            [
                Paragraph(item.id, STYLES["small"]),
                Paragraph(item.title, STYLES["small"]),
                Paragraph(item.category.title(), STYLES["small"]),
            ]
        )
    contents = Table(rows, colWidths=[33 * mm, 84 * mm, 49 * mm], repeatRows=1, hAlign="LEFT")
    contents.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), PALE_BLUE),
                ("GRID", (0, 0), (-1, -1), 0.35, LIGHT_GREY),
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
                ("LEFTPADDING", (0, 0), (-1, -1), 6),
                ("RIGHTPADDING", (0, 0), (-1, -1), 6),
                    ("TOPPADDING", (0, 0), (-1, -1), 4),
                    ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
            ]
        )
    )
    story.extend([contents, PageBreak()])
    for index, item in enumerate(documents):
        story.extend(_sop_story(item))
        if index < len(documents) - 1:
            story.append(PageBreak())
    _doc(path, "UK Retail Banking SOP Handbook").build(
        story, onFirstPage=_header_footer, onLaterPages=_header_footer
    )
    return path


def generate_individual_sops(documents: list[Any]) -> list[Path]:
    paths: list[Path] = []
    for item in documents:
        path = SOP_OUTPUT / f"{_safe_filename(item.id)}-{_safe_filename(item.title)}.pdf"
        _doc(path, item.title).build(
            _sop_story(item), onFirstPage=_header_footer, onLaterPages=_header_footer
        )
        paths.append(path)
    return paths


def generate_business_summary() -> Path:
    impact = estimate_impact()
    path = OUTPUT / "business-impact-summary.pdf"
    metric_data = [
        [
            Paragraph("$8.16M", STYLES["metric"]),
            Paragraph("340,000", STYLES["metric"]),
            Paragraph("11.11%", STYLES["metric"]),
        ],
        [
            Paragraph("Estimated annual benefit", STYLES["metric_label"]),
            Paragraph("Annual hours released", STYLES["metric_label"]),
            Paragraph("Potential capacity gain", STYLES["metric_label"]),
        ],
    ]
    metrics = Table(metric_data, colWidths=[55.3 * mm] * 3, hAlign="LEFT")
    metrics.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, -1), PALE_BLUE),
                ("BOX", (0, 0), (-1, -1), 0.5, LIGHT_GREY),
                ("INNERGRID", (0, 0), (-1, -1), 0.35, LIGHT_GREY),
                ("TOPPADDING", (0, 0), (-1, 0), 12),
                ("BOTTOMPADDING", (0, 0), (-1, 0), 2),
                ("TOPPADDING", (0, 1), (-1, 1), 2),
                ("BOTTOMPADDING", (0, 1), (-1, 1), 12),
            ]
        )
    )
    assumption_rows = [
        ["Annual calls", "24,000,000"],
        ["Average handling time", f"{impact.baseline_aht_minutes:.1f} minutes"],
        ["Projected AHT", f"{impact.projected_aht_minutes:.2f} minutes"],
        ["AHT reduction", "10%"],
        ["Fully loaded agent cost", "$24 per hour"],
        ["Illustrative FCR movement", f"{impact.baseline_fcr_percent:.0f}% to {impact.projected_fcr_percent:.0f}%"],
        ["Additional first-call resolutions", f"{impact.additional_first_call_resolutions:,.0f}"],
    ]
    assumptions = Table(
        [[Paragraph("ASSUMPTION", STYLES["meta"]), Paragraph("VALUE", STYLES["meta"])]]
        + [[Paragraph(a, STYLES["body"]), Paragraph(v, STYLES["body"])] for a, v in assumption_rows],
        colWidths=[105 * mm, 61 * mm],
        hAlign="LEFT",
    )
    assumptions.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), PALE_BLUE),
                ("GRID", (0, 0), (-1, -1), 0.35, LIGHT_GREY),
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
                ("LEFTPADDING", (0, 0), (-1, -1), 8),
                ("RIGHTPADDING", (0, 0), (-1, -1), 8),
                ("TOPPADDING", (0, 0), (-1, -1), 6),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
            ]
        )
    )
    story = [
        Spacer(1, 4 * mm),
        Paragraph("Business Impact Framework", STYLES["title"]),
        Paragraph(
            "Illustrative linkage between lower average handling time, first-call resolution, "
            "and agent productivity.",
            STYLES["subtitle"],
        ),
        metrics,
        Spacer(1, 5 * mm),
        Paragraph("Scenario assumptions", STYLES["section"]),
        assumptions,
        Spacer(1, 3 * mm),
        Paragraph("Calculation", STYLES["section"]),
        Paragraph(
            "Annual benefit = annual calls x handling minutes x AHT reduction x hourly cost / 60. "
            "Using the assumptions above: 24,000,000 x 8.5 x 10% x $24 / 60 = $8,160,000.",
            STYLES["body"],
        ),
        Paragraph("Measurement required before claiming realised value", STYLES["section"]),
        Paragraph(
            "Validate adoption, retrieval quality, groundedness, average handling time, repeat "
            "contacts, first-call resolution, transfers, customer outcomes, and cost per contact "
            "through a controlled pilot. Avoid double-counting benefits across productivity and FCR.",
            STYLES["body"],
        ),
        Spacer(1, 2 * mm),
        _notice(),
    ]
    _doc(path, "Business Impact Framework").build(
        story, onFirstPage=_header_footer, onLaterPages=_header_footer
    )
    return path


def main() -> None:
    documents = load_documents(ROOT / "data" / "sops.json")
    OUTPUT.mkdir(parents=True, exist_ok=True)
    generated = [generate_handbook(documents), generate_business_summary()]
    generated.extend(generate_individual_sops(documents))
    manifest = {
        "generated_on": date.today().isoformat(),
        "document_count": len(generated),
        "files": [str(path.relative_to(ROOT)) for path in generated],
    }
    (OUTPUT / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    print(f"Generated {len(generated)} PDFs in {OUTPUT}")


if __name__ == "__main__":
    main()
