# core/evidence_export.py
from __future__ import annotations

from io import BytesIO
from datetime import datetime
from typing import List, Dict, Optional

from openpyxl import load_workbook
from openpyxl.styles import Font, Alignment, PatternFill
from openpyxl.utils import get_column_letter


HEADER_FILL = PatternFill("solid", fgColor="1F4E79")
HEADER_FONT = Font(color="FFFFFF", bold=True)
HEADER_ALIGN = Alignment(horizontal="center", vertical="center", wrap_text=True)

HYPERLINK_FONT = Font(color="0563C1", underline="single")


def _ensure_evidence_sheet(wb):
    headers = ["Timestamp", "PDF", "Page", "Keyword", "Snippet", "Link"]
    if "Evidence" not in wb.sheetnames:
        ws = wb.create_sheet("Evidence")
        ws.append(headers)
        for col in range(1, len(headers) + 1):
            cell = ws.cell(row=1, column=col)
            cell.fill = HEADER_FILL
            cell.font = HEADER_FONT
            cell.alignment = HEADER_ALIGN
            ws.column_dimensions[get_column_letter(col)].width = 22
        ws.column_dimensions["E"].width = 80
        ws.column_dimensions["F"].width = 26
        ws.freeze_panes = "A2"
        return ws

    ws = wb["Evidence"]
    # ha régi header volt (Link nélkül), egészítsük ki
    first_row = [ws.cell(row=1, column=c).value for c in range(1, ws.max_column + 1)]
    if "Link" not in [str(x).strip() for x in first_row if x is not None]:
        ws.cell(row=1, column=ws.max_column + 1).value = "Link"
        cell = ws.cell(row=1, column=ws.max_column)
        cell.fill = HEADER_FILL
        cell.font = HEADER_FONT
        cell.alignment = HEADER_ALIGN
        ws.column_dimensions[get_column_letter(ws.max_column)].width = 26

    return ws


def append_evidence_to_excel(excel_bytes: bytes, findings: List[Dict], pdf_name: Optional[str] = None) -> bytes:
    """
    Evidence sheet append.
    Link oszlop: relatív útvonal a ZIP-hez igazítva: pdfs/<pdf>#page=<n>
    """
    wb = load_workbook(BytesIO(excel_bytes))
    ws = _ensure_evidence_sheet(wb)

    ts = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    pdf_name = pdf_name or ""

    for item in findings:
        page = item.get("page", "")
        kw = item.get("keyword", "")
        snip = item.get("snippet", "")

        ws.append([ts, pdf_name, page, kw, snip, "Open"])

        # Link cell (utolsó oszlop)
        link_cell = ws.cell(row=ws.max_row, column=6)
        try:
            # ZIP-en belül: pdfs/<filename>#page=<page>
            if pdf_name and page:
                link_cell.hyperlink = f"pdfs/{pdf_name}#page={page}"
                link_cell.font = HYPERLINK_FONT
        except Exception:
            pass

    out = BytesIO()
    wb.save(out)
    return out.getvalue()
