# core/project.py
from __future__ import annotations

import json
import zipfile
from io import BytesIO
from datetime import datetime
from typing import Dict, Any, List, Tuple


class ProjectError(Exception):
    pass


def save_project_zip(state: Dict[str, Any], uploaded_pdfs: List[Tuple[str, bytes]]) -> bytes:
    buf = BytesIO()
    ts = datetime.now().strftime("%Y-%m-%d_%H-%M-%S")

    meta = {
        "version": 2,
        "saved_at": ts,
        "last_pdf_name": state.get("last_pdf_name", ""),
        "last_keywords": state.get("last_keywords", ""),
        "last_findings": state.get("last_findings", []),
    }

    with zipfile.ZipFile(buf, "w", compression=zipfile.ZIP_DEFLATED) as z:
        z.writestr("meta/project.json", json.dumps(meta, ensure_ascii=False, indent=2))

        for name, b in uploaded_pdfs or []:
            z.writestr(f"pdfs/{name}", b)

        # artifacts
        if state.get("last_excel_bytes"):
            z.writestr("artifacts/last_excel.xlsx", state["last_excel_bytes"])
        if state.get("last_evidence_xlsx"):
            z.writestr("artifacts/evidence_export.xlsx", state["last_evidence_xlsx"])
        if state.get("last_compliance_xlsx"):
            z.writestr("artifacts/compliance_filled.xlsx", state["last_compliance_xlsx"])
        if state.get("last_report_pdf"):
            z.writestr("artifacts/last_report.pdf", state["last_report_pdf"])

    return buf.getvalue()


def load_project_zip(zip_bytes: bytes) -> Dict[str, Any]:
    out: Dict[str, Any] = {"meta": {}, "pdfs": [], "artifacts": {}}

    try:
        with zipfile.ZipFile(BytesIO(zip_bytes), "r") as z:
            meta_raw = z.read("meta/project.json").decode("utf-8")
            out["meta"] = json.loads(meta_raw)

            for name in z.namelist():
                if name.startswith("pdfs/") and not name.endswith("/"):
                    filename = name.split("/", 1)[1]
                    out["pdfs"].append((filename, z.read(name)))

            for name in z.namelist():
                if name.startswith("artifacts/") and not name.endswith("/"):
                    filename = name.split("/", 1)[1]
                    out["artifacts"][filename] = z.read(name)

        return out
    except Exception as e:
        raise ProjectError(f"Nem sikerült betölteni a projektet: {e}")
