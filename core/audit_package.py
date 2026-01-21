# core/audit_package.py
from __future__ import annotations

import json
import zipfile
from io import BytesIO
from datetime import datetime
from typing import Any, Dict, List, Tuple, Optional


def build_audit_package_zip(
    meta: Dict[str, Any],
    pdfs: List[Tuple[str, bytes]],
    evidence_xlsx: Optional[bytes] = None,
    compliance_xlsx: Optional[bytes] = None,
    report_pdf: Optional[bytes] = None,
    project_zip: Optional[bytes] = None,
) -> bytes:
    """
    Egy audit csomag ZIP-et készít:
      - meta/audit.json
      - pdfs/<...>
      - artifacts/evidence_export.xlsx (ha van)
      - artifacts/compliance_filled.xlsx (ha van)
      - artifacts/report.pdf (ha van)
      - artifacts/project.zip (ha van)
    """
    buf = BytesIO()
    ts = datetime.now().strftime("%Y-%m-%d_%H-%M-%S")

    meta_out = dict(meta or {})
    meta_out.setdefault("generated_at", ts)

    with zipfile.ZipFile(buf, "w", compression=zipfile.ZIP_DEFLATED) as z:
        z.writestr("meta/audit.json", json.dumps(meta_out, ensure_ascii=False, indent=2))

        for name, b in pdfs or []:
            z.writestr(f"pdfs/{name}", b)

        if evidence_xlsx:
            z.writestr("artifacts/evidence_export.xlsx", evidence_xlsx)
        if compliance_xlsx:
            z.writestr("artifacts/compliance_filled.xlsx", compliance_xlsx)
        if report_pdf:
            z.writestr("artifacts/report.pdf", report_pdf)
        if project_zip:
            z.writestr("artifacts/project.zip", project_zip)

    return buf.getvalue()
