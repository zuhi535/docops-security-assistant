# core/compliance_fill.py
from __future__ import annotations
from io import BytesIO
from typing import List, Dict, Optional

from openpyxl import load_workbook


class ComplianceFillError(Exception):
    pass


def list_requirement_ids(excel_bytes: bytes, sheet_name: str = "Compliance Matrix") -> List[str]:
    wb = load_workbook(BytesIO(excel_bytes), data_only=True)
    if sheet_name not in wb.sheetnames:
        raise ComplianceFillError(f"Hiányzik a '{sheet_name}' sheet.")
    ws = wb[sheet_name]

    reqs = []
    for row in range(2, ws.max_row + 1):
        v = ws.cell(row=row, column=1).value
        if v is not None and str(v).strip():
            reqs.append(str(v).strip())
    return reqs


def append_evidence_to_requirement(
    excel_bytes: bytes,
    requirement_id: str,
    findings: List[Dict],
    pdf_name: str,
    status_value: Optional[str] = None,
    sheet_name: str = "Compliance Matrix",
) -> bytes:
    if not requirement_id:
        raise ComplianceFillError("Requirement ID üres.")
    if not findings:
        raise ComplianceFillError("Nincs kiválasztott találat.")

    wb = load_workbook(BytesIO(excel_bytes))
    if sheet_name not in wb.sheetnames:
        raise ComplianceFillError(f"Hiányzik a '{sheet_name}' sheet.")
    ws = wb[sheet_name]

    target_row = None
    for row in range(2, ws.max_row + 1):
        v = ws.cell(row=row, column=1).value
        if v is not None and str(v).strip() == requirement_id:
            target_row = row
            break

    if target_row is None:
        raise ComplianceFillError(f"Nem található Requirement ID: {requirement_id}")

    evidence_cell = ws.cell(row=target_row, column=4)
    existing = (evidence_cell.value or "").strip()

    pages = []
    for it in findings:
        p = it.get("page", None)
        if p is not None and str(p).strip():
            pages.append(str(p).strip())
    # unique, sorrend megtartva
    pages = list(dict.fromkeys(pages))

    if not pages:
        raise ComplianceFillError("Nincs oldalszám a kiválasztott találatokban.")

    new_part = "; ".join([f"{pdf_name} p.{p}" for p in pages])
    evidence_cell.value = new_part if not existing else (existing + " | " + new_part)

    if status_value:
        ws.cell(row=target_row, column=3).value = status_value

    out = BytesIO()
    wb.save(out)
    return out.getvalue()
