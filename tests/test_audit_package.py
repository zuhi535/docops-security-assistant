from core.audit_package import build_audit_package_zip
import zipfile
from io import BytesIO


def test_audit_zip_contains_expected_files():
    z = build_audit_package_zip(
        meta={"k": "v"},
        pdfs=[("a.pdf", b"%PDF-1.4\n%...")],
        evidence_xlsx=b"XLSX",
        compliance_xlsx=b"XLSX2",
        report_pdf=b"PDF",
        project_zip=b"ZIP",
    )

    with zipfile.ZipFile(BytesIO(z), "r") as zz:
        names = set(zz.namelist())
        assert "meta/audit.json" in names
        assert "pdfs/a.pdf" in names
        assert "artifacts/evidence_export.xlsx" in names
        assert "artifacts/compliance_filled.xlsx" in names
        assert "artifacts/report.pdf" in names
        assert "artifacts/project.zip" in names
