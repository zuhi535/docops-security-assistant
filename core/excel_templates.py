# core/excel_templates.py
from __future__ import annotations
from io import BytesIO

from openpyxl import Workbook
from openpyxl.styles import Font, Alignment, PatternFill
from openpyxl.worksheet.datavalidation import DataValidation


HEADER_FILL = PatternFill("solid", fgColor="1F4E79")  # sötétkék
HEADER_FONT = Font(color="FFFFFF", bold=True)
HEADER_ALIGN = Alignment(horizontal="center", vertical="center", wrap_text=True)


def _style_header(ws, headers):
    ws.append(headers)
    for col, _ in enumerate(headers, start=1):
        cell = ws.cell(row=1, column=col)
        cell.fill = HEADER_FILL
        cell.font = HEADER_FONT
        cell.alignment = HEADER_ALIGN
        ws.column_dimensions[cell.column_letter].width = 22
    ws.freeze_panes = "A2"


def create_template_xlsx() -> bytes:
    wb = Workbook()

    # Sheet 1: Compliance Matrix
    ws1 = wb.active
    ws1.title = "Compliance Matrix"
    headers1 = ["Requirement ID", "Requirement", "Status", "Evidence (PDF+page)", "Notes"]
    _style_header(ws1, headers1)

    # Status dropdown
    dv = DataValidation(type="list", formula1='"OK,NOK,PARTIAL,NA,TODO"', allow_blank=True)
    ws1.add_data_validation(dv)
    dv.add("C2:C500")

    # Example rows
    ws1.append(["REQ-001", "TLS 1.2+ használata", "TODO", "", ""])
    ws1.append(["REQ-002", "Tanúsítvány érvényesség ellenőrzés", "TODO", "", ""])

    # Sheet 2: Risk Register
    ws2 = wb.create_sheet("Risk Register")
    headers2 = ["Asset", "Threat", "Vulnerability", "Likelihood (1-5)", "Impact (1-5)", "Risk", "Mitigation", "Owner", "Due date"]
    _style_header(ws2, headers2)

    # Likelihood/Impact validation (1-5)
    dv_num = DataValidation(type="whole", operator="between", formula1="1", formula2="5", allow_blank=True)
    ws2.add_data_validation(dv_num)
    dv_num.add("D2:D500")
    dv_num.add("E2:E500")

    ws2.append(["IoT Device", "MITM", "Gyenge TLS konfiguráció", 3, 4, "", "mTLS + erős cipher", "Security", ""])

    out = BytesIO()
    wb.save(out)
    return out.getvalue()
