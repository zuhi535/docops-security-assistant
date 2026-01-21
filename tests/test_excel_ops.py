from core.excel_templates import create_template_xlsx
from core.evidence_export import append_evidence_to_excel
from core.compliance_fill import append_evidence_to_requirement
from openpyxl import load_workbook
from io import BytesIO


def test_evidence_sheet_created_and_appended():
    x = create_template_xlsx()
    findings = [{"keyword": "TLS", "page": 1, "snippet": "TLS text"}]
    out = append_evidence_to_excel(x, findings, pdf_name="a.pdf")

    wb = load_workbook(BytesIO(out))
    assert "Evidence" in wb.sheetnames
    ws = wb["Evidence"]
    assert ws.max_row >= 2


def test_compliance_fill_writes_evidence():
    x = create_template_xlsx()
    findings = [{"keyword": "TLS", "page": 2, "snippet": "TLS text"}]
    out = append_evidence_to_requirement(
        excel_bytes=x,
        requirement_id="REQ-001",
        findings=findings,
        pdf_name="a.pdf",
        status_value="PARTIAL",
    )

    wb = load_workbook(BytesIO(out))
    ws = wb["Compliance Matrix"]
    # REQ-001 a 2. sorban van a template-ben
    assert "a.pdf p.2" in (ws["D2"].value or "")
    assert (ws["C2"].value or "").upper() == "PARTIAL"
