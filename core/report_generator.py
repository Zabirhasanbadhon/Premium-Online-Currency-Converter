"""CSV, Excel and PDF exports."""
from __future__ import annotations

import csv
import io
from collections import Counter
from datetime import datetime
from pathlib import Path
from typing import Sequence

from openpyxl import Workbook
from openpyxl.styles import Alignment, Font, PatternFill

import config

HISTORY_HEADERS = ["ID", "Date & Time", "From", "To", "Amount", "Converted", "Rate"]


def history_rows(records: Sequence[dict]) -> list[list]:
    return [[r["id"], r["created_at"], r["from_currency"], r["to_currency"],
             r["amount"], r["converted"], r["rate"]] for r in records]


def export_csv(path: Path | str, headers: Sequence[str], rows: Sequence[Sequence]) -> Path:
    path = Path(path)
    with open(path, "w", newline="", encoding="utf-8-sig") as fh:   # utf-8-sig opens cleanly in Excel
        w = csv.writer(fh)
        w.writerow(headers)
        w.writerows(rows)
    return path


def export_excel(path: Path | str, headers: Sequence[str], rows: Sequence[Sequence],
                 title: str = "GlassFX Export") -> Path:
    path = Path(path)
    wb = Workbook()
    ws = wb.active
    ws.title = "Data"
    ws.append([f"{config.APP_NAME} — {title}"])
    ws["A1"].font = Font(bold=True, size=14, color="5B21B6")
    ws.append([f"Generated {datetime.now():%Y-%m-%d %H:%M}"])
    ws.append([])
    ws.append(list(headers))
    for c in ws[4]:
        c.font = Font(bold=True, color="FFFFFF")
        c.fill = PatternFill("solid", fgColor="5B21B6")
        c.alignment = Alignment(horizontal="center")
    for row in rows:
        out = []
        for v in row:   # store numeric-looking strings as numbers so Excel can sort/sum them
            try:
                out.append(float(v) if isinstance(v, str) and v.replace(".", "", 1).replace("-", "", 1).isdigit() else v)
            except ValueError:
                out.append(v)
        ws.append(out)
    for i, col in enumerate(ws.iter_cols(min_row=4), 1):
        width = max(len(str(c.value)) if c.value is not None else 0 for c in col)
        ws.column_dimensions[col[0].column_letter].width = min(40, max(12, width + 3))
    ws.freeze_panes = "A5"
    wb.save(path)
    return path


def _rate_chart_png(records: Sequence[dict]) -> bytes | None:
    """Chart of the applied rate over time for the most-used pair (real stored data)."""
    from matplotlib.backends.backend_agg import FigureCanvasAgg
    from matplotlib.figure import Figure
    pairs = Counter((r["from_currency"], r["to_currency"]) for r in records)
    if not pairs:
        return None
    (a, b), _ = pairs.most_common(1)[0]
    pts = sorted((r["created_at"], float(r["rate"])) for r in records
                 if r["from_currency"] == a and r["to_currency"] == b)
    if len(pts) < 2:
        return None
    fig = Figure(figsize=(7, 2.6), dpi=150)
    FigureCanvasAgg(fig)
    ax = fig.add_subplot(111)
    ax.plot(range(len(pts)), [p[1] for p in pts], color="#7c3aed", marker="o", ms=3)
    ax.set_title(f"Applied {a}/{b} rate across your conversions", fontsize=9)
    ax.set_xticks([0, len(pts) - 1])
    ax.set_xticklabels([pts[0][0][:10], pts[-1][0][:10]], fontsize=7)
    ax.tick_params(axis="y", labelsize=7)
    ax.grid(alpha=0.25)
    fig.tight_layout()
    buf = io.BytesIO()
    fig.savefig(buf, format="png")
    return buf.getvalue()


def export_pdf(path: Path | str, records: Sequence[dict]) -> Path:
    from reportlab.lib import colors
    from reportlab.lib.pagesizes import A4, landscape
    from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
    from reportlab.lib.units import mm
    from reportlab.platypus import Image, Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

    path = Path(path)
    styles = getSampleStyleSheet()
    brand = ParagraphStyle("brand", parent=styles["Title"], textColor=colors.HexColor("#5b21b6"), fontSize=24)
    small = ParagraphStyle("small", parent=styles["Normal"], fontSize=8, textColor=colors.grey)
    doc = SimpleDocTemplate(str(path), pagesize=landscape(A4), leftMargin=15 * mm, rightMargin=15 * mm,
                            topMargin=14 * mm, bottomMargin=14 * mm, title="GlassFX Conversion Report")
    story = [Paragraph("GlassFX", brand), Paragraph("Conversion Report", styles["Heading2"]),
             Paragraph(f"Generated {datetime.now():%Y-%m-%d %H:%M:%S}", small), Spacer(1, 6)]
    pairs = Counter(f"{r['from_currency']}/{r['to_currency']}" for r in records)
    summary = [["Total conversions", str(len(records))],
               ["Distinct pairs", str(len(pairs))],
               ["Most used pair", pairs.most_common(1)[0][0] if pairs else "-"],
               ["Period", f"{min(r['created_at'] for r in records)[:10]} to {max(r['created_at'] for r in records)[:10]}"
                if records else "-"]]
    st = Table(summary, colWidths=[45 * mm, 60 * mm])
    st.setStyle(TableStyle([("FONTSIZE", (0, 0), (-1, -1), 9), ("TEXTCOLOR", (0, 0), (0, -1), colors.HexColor("#5b21b6")),
                            ("FONTNAME", (0, 0), (0, -1), "Helvetica-Bold"),
                            ("LINEBELOW", (0, 0), (-1, -1), 0.25, colors.lightgrey)]))
    story += [st, Spacer(1, 8)]
    png = _rate_chart_png(records)
    if png:
        story += [Image(io.BytesIO(png), width=170 * mm, height=63 * mm), Spacer(1, 6)]
    data = [HISTORY_HEADERS] + history_rows(records)
    t = Table(data, repeatRows=1, colWidths=[14 * mm, 40 * mm, 20 * mm, 20 * mm, 38 * mm, 42 * mm, 36 * mm])
    t.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#5b21b6")), ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"), ("FONTSIZE", (0, 0), (-1, -1), 8),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#f3effd")]),
        ("GRID", (0, 0), (-1, -1), 0.25, colors.lightgrey), ("ALIGN", (4, 1), (-1, -1), "RIGHT")]))
    story += [t, Spacer(1, 8), Paragraph(config.RATE_DISCLAIMER, small)]

    def footer(canvas, d):
        canvas.saveState()
        canvas.setFont("Helvetica", 7)
        canvas.setFillColor(colors.grey)
        canvas.drawString(15 * mm, 8 * mm, f"GlassFX v{config.VERSION}")
        canvas.drawRightString(landscape(A4)[0] - 15 * mm, 8 * mm, f"Page {d.page}")
        canvas.restoreState()
    doc.build(story, onFirstPage=footer, onLaterPages=footer)
    return path
