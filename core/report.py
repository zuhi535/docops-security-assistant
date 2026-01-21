# core/report.py
from __future__ import annotations
from io import BytesIO
from typing import Dict, List, Tuple

import pandas as pd
from openpyxl import load_workbook
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle
from reportlab.lib import colors


class ReportError(Exception):
    pass


def _read_compliance(excel_bytes: bytes) -> pd.DataFrame:
    wb = load_workbook(BytesIO(excel_bytes), data_only=True)
    if "Compliance Matrix" not in wb.sheetnames:
        raise ReportError("Hiányzik a 'Compliance Matrix' sheet.")

    ws = wb["Compliance Matrix"]
    rows = list(ws.iter_rows(values_only=True))
    if len(rows) < 2:
        return pd.DataFrame(columns=["Requirement ID", "Requirement", "Status", "Evidence (PDF+page)", "Notes"])

    headers = rows[0]
    data = [r for r in rows[1:] if any(x is not None and str(x).strip() != "" for x in r)]
    df = pd.DataFrame(data, columns=headers)
    return df


def _read_risks(excel_bytes: bytes) -> pd.DataFrame:
    wb = load_workbook(BytesIO(excel_bytes), data_only=True)
    if "Risk Register" not in wb.sheetnames:
        return pd.DataFrame(columns=["Asset", "Threat", "Vulnerability", "Likelihood (1-5)", "Impact (1-5)", "Risk"])

    ws = wb["Risk Register"]
    rows = list(ws.iter_rows(values_only=True))
    if len(rows) < 2:
        return pd.DataFrame(columns=rows[0] if rows else [])

    headers = rows[0]
    data = [r for r in rows[1:] if any(x is not None and str(x).strip() != "" for x in r)]
    df = pd.DataFrame(data, columns=headers)

    # Risk számítás, ha üres: Likelihood*Impact
    if "Risk" in df.columns and "Likelihood (1-5)" in df.columns and "Impact (1-5)" in df.columns:
        def calc(row):
            try:
                if row.get("Risk") is not None and str(row.get("Risk")).strip() != "":
                    return row.get("Risk")
                l = int(row.get("Likelihood (1-5)") or 0)
                i = int(row.get("Impact (1-5)") or 0)
                return l * i if l and i else ""
            except Exception:
                return ""
        df["Risk"] = df.apply(calc, axis=1)

    return df


def generate_report_pdf(excel_bytes: bytes, title: str = "Security Compliance Report") -> bytes:
    compliance = _read_compliance(excel_bytes)
    risks = _read_risks(excel_bytes)

    # Summary
    status_counts: Dict[str, int] = {}
    if "Status" in compliance.columns and not compliance.empty:
        status_counts = compliance["Status"].fillna("UNKNOWN").astype(str).str.upper().value_counts().to_dict()

    # Top risks
    top_risks = risks.copy()
    if not top_risks.empty and "Risk" in top_risks.columns:
        def to_num(x):
            try:
                return float(x)
            except Exception:
                return -1
        top_risks["_risk_num"] = top_risks["Risk"].apply(to_num)
        top_risks = top_risks.sort_values("_risk_num", ascending=False).head(5)

    buffer = BytesIO()
    doc = SimpleDocTemplate(buffer, pagesize=A4, title=title)
    styles = getSampleStyleSheet()
    story: List = []

    story.append(Paragraph(title, styles["Title"]))
    story.append(Spacer(1, 12))

    story.append(Paragraph("Összegzés", styles["Heading2"]))
    if status_counts:
        summary_rows = [["Status", "Count"]] + [[k, str(v)] for k, v in status_counts.items()]
        t = Table(summary_rows, hAlign="LEFT")
        t.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, 0), colors.lightgrey),
            ("GRID", (0, 0), (-1, -1), 0.5, colors.grey),
            ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
        ]))
        story.append(t)
    else:
        story.append(Paragraph("Nincs elég adat a compliance összegzéshez.", styles["Normal"]))
    story.append(Spacer(1, 12))

    story.append(Paragraph("Top 5 kockázat", styles["Heading2"]))
    if not top_risks.empty:
        cols = [c for c in ["Asset", "Threat", "Vulnerability", "Risk"] if c in top_risks.columns]
        rows = [[" / ".join(cols)]]  # 1 oszlopba tömörítve, hogy biztosan elférjen
        for _, r in top_risks.iterrows():
            line = " | ".join([f"{c}: {str(r.get(c, '')).strip()}" for c in cols])
            rows.append([line])

        t = Table(rows, colWidths=[520])
        t.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, 0), colors.lightgrey),
            ("GRID", (0, 0), (-1, -1), 0.5, colors.grey),
            ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
        ]))
        story.append(t)
    else:
        story.append(Paragraph("Nincs kockázati adat.", styles["Normal"]))

    doc.build(story)
    return buffer.getvalue()
