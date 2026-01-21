# app.py
from __future__ import annotations
import json
import streamlit as st
import pandas as pd

from core.logger import setup_logger
from core.pdf_ops import (
    merge_pdfs,
    extract_page_count,
    parse_page_ranges,
    split_pdf,
    reorder_pdf,
    PDFOpsError,
)
from core.extract import search_keywords, ExtractError
from core.excel_templates import create_template_xlsx
from core.report import generate_report_pdf, ReportError
from core.evidence_export import append_evidence_to_excel
from core.project import save_project_zip, load_project_zip, ProjectError
from core.compliance_fill import (
    list_requirement_ids,
    append_evidence_to_requirement,
    ComplianceFillError,
)
from core.mapping import load_mapping, save_mapping, suggest_requirement_ids
from core.audit_package import build_audit_package_zip

logger = setup_logger()

st.set_page_config(page_title="DocOps Security Assistant", layout="wide")
st.title("DocOps Security Assistant (PDF ↔ Excel ↔ Report)")

menu = st.sidebar.radio(
    "Menü",
    ["PDF: Merge/Split/Reorder", "PDF: Kulcsszó keresés", "Excel sablon", "Riport (Excel → PDF)"],
)

# ----------------------------
# Session defaults
# ----------------------------
st.session_state.setdefault("uploaded_pdfs", [])            # [(name, bytes)]
st.session_state.setdefault("last_findings", [])            # list[dict]
st.session_state.setdefault("selected_findings", [])        # list[dict]
st.session_state.setdefault("last_pdf_name", "")
st.session_state.setdefault("last_keywords", "")

st.session_state.setdefault("last_excel_bytes", None)       # "current excel"
st.session_state.setdefault("last_evidence_xlsx", None)
st.session_state.setdefault("last_compliance_xlsx", None)
st.session_state.setdefault("last_report_pdf", None)

st.session_state.setdefault("project_zip_bytes", None)
st.session_state.setdefault("audit_zip_bytes", None)

# ----------------------------
# Sidebar: Mapping editor
# ----------------------------
st.sidebar.markdown("---")
st.sidebar.subheader("Auto-mapping (keyword → REQ)")

mapping = load_mapping()
with st.sidebar.expander("Mapping szerkesztése (JSON)"):
    mapping_text = st.text_area(
        "Kulcs: keyword (lowercase), Érték: REQ-XXX",
        value=json.dumps(mapping, ensure_ascii=False, indent=2),
        height=220,
        key="mapping_editor",
    )
    if st.button("Mapping mentése", key="btn_save_mapping"):
        try:
            data = json.loads(mapping_text)
            if not isinstance(data, dict):
                st.sidebar.error("A JSON-nak dict-nek kell lennie.")
            else:
                save_mapping(data)
                st.sidebar.success("Mapping elmentve (mappings.json).")
        except Exception as e:
            st.sidebar.error(f"Mapping hiba: {e}")

# ----------------------------
# Sidebar: Project (Save/Load)
# ----------------------------
st.sidebar.markdown("---")
st.sidebar.subheader("Project")

proj_file = st.sidebar.file_uploader("Projekt betöltése (.zip)", type=["zip"], key="project_zip")
colA, colB = st.sidebar.columns(2)
load_clicked = colA.button("Projekt betöltése", key="btn_load_project")
clear_clicked = colB.button("Törlés", key="btn_clear_session")

if clear_clicked:
    st.session_state["uploaded_pdfs"] = []
    st.session_state["last_findings"] = []
    st.session_state["selected_findings"] = []
    st.session_state["last_pdf_name"] = ""
    st.session_state["last_keywords"] = ""
    st.session_state["last_excel_bytes"] = None
    st.session_state["last_evidence_xlsx"] = None
    st.session_state["last_compliance_xlsx"] = None
    st.session_state["last_report_pdf"] = None
    st.session_state["project_zip_bytes"] = None
    st.session_state["audit_zip_bytes"] = None
    st.sidebar.success("Session állapot törölve.")

if load_clicked:
    if proj_file is None:
        st.sidebar.warning("Előbb tölts fel egy .zip projekt fájlt.")
    else:
        try:
            loaded = load_project_zip(proj_file.read())

            meta = loaded.get("meta", {})
            st.session_state["last_pdf_name"] = meta.get("last_pdf_name", "")
            st.session_state["last_keywords"] = meta.get("last_keywords", "")
            st.session_state["last_findings"] = meta.get("last_findings", [])
            st.session_state["selected_findings"] = st.session_state["last_findings"]

            st.session_state["uploaded_pdfs"] = loaded.get("pdfs", [])

            artifacts = loaded.get("artifacts", {})
            st.session_state["last_excel_bytes"] = artifacts.get("last_excel.xlsx", None) or artifacts.get("last_excel.xlsx", None)
            st.session_state["last_evidence_xlsx"] = artifacts.get("evidence_export.xlsx", None)
            st.session_state["last_compliance_xlsx"] = artifacts.get("compliance_filled.xlsx", None)
            st.session_state["last_report_pdf"] = artifacts.get("last_report.pdf", None)

            st.sidebar.success("Projekt betöltve!")
        except ProjectError as e:
            st.sidebar.error(str(e))
        except Exception as e:
            st.sidebar.error(f"Hiba: {e}")
            logger.exception("Project load error")

pdfs = st.session_state.get("uploaded_pdfs", [])
st.sidebar.caption(f"Mentett PDF-ek: {len(pdfs)} db")
if pdfs:
    with st.sidebar.expander("PDF-ek letöltése"):
        for name, b in pdfs:
            st.download_button(
                label=f"Letöltés: {name}",
                data=b,
                file_name=name,
                mime="application/pdf",
                key=f"dl_pdf_{name}",
            )

if st.sidebar.button("Projekt mentése (ZIP)", key="btn_save_project"):
    try:
        state = {
            "last_pdf_name": st.session_state.get("last_pdf_name", ""),
            "last_keywords": st.session_state.get("last_keywords", ""),
            "last_findings": st.session_state.get("last_findings", []),
            "last_excel_bytes": st.session_state.get("last_excel_bytes", None),
            "last_evidence_xlsx": st.session_state.get("last_evidence_xlsx", None),
            "last_compliance_xlsx": st.session_state.get("last_compliance_xlsx", None),
            "last_report_pdf": st.session_state.get("last_report_pdf", None),
        }
        zip_bytes = save_project_zip(state, st.session_state.get("uploaded_pdfs", []))
        st.session_state["project_zip_bytes"] = zip_bytes
        st.sidebar.success("ZIP elkészült! Lent letölthető.")
    except Exception as e:
        st.sidebar.error(f"Hiba: {e}")
        logger.exception("Project save error")

if st.session_state.get("project_zip_bytes"):
    st.sidebar.download_button(
        "Letöltés: docops_project.zip",
        data=st.session_state["project_zip_bytes"],
        file_name="docops_project.zip",
        mime="application/zip",
        key="dl_project_zip",
    )

# ----------------------------
# Sidebar: Audit package export
# ----------------------------
st.sidebar.markdown("---")
st.sidebar.subheader("Audit Package (ZIP)")

can_audit = bool(st.session_state.get("uploaded_pdfs"))
if st.sidebar.button("Audit Package elkészítése", key="btn_make_audit", disabled=not can_audit):
    try:
        meta = {
            "last_pdf_name": st.session_state.get("last_pdf_name", ""),
            "last_keywords": st.session_state.get("last_keywords", ""),
            "findings_count": len(st.session_state.get("selected_findings", []) or []),
        }
        audit_zip = build_audit_package_zip(
            meta=meta,
            pdfs=st.session_state.get("uploaded_pdfs", []),
            evidence_xlsx=st.session_state.get("last_evidence_xlsx", None),
            compliance_xlsx=st.session_state.get("last_compliance_xlsx", None),
            report_pdf=st.session_state.get("last_report_pdf", None),
            project_zip=st.session_state.get("project_zip_bytes", None),
        )
        st.session_state["audit_zip_bytes"] = audit_zip
        st.sidebar.success("Audit ZIP elkészült!")
    except Exception as e:
        st.sidebar.error(f"Hiba: {e}")
        logger.exception("Audit package error")

if st.session_state.get("audit_zip_bytes"):
    st.sidebar.download_button(
        "Letöltés: audit_package.zip",
        data=st.session_state["audit_zip_bytes"],
        file_name="audit_package.zip",
        realizing_mime="application/zip",
        mime="application/zip",
        key="dl_audit_zip",
    )


# ----------------------------
# 1) PDF Ops
# ----------------------------
if menu == "PDF: Merge/Split/Reorder":
    st.header("PDF műveletek")

    op = st.selectbox(
        "Művelet",
        ["Merge (összefűzés)", "Split (kivágás oldalakból)", "Reorder (új sorrend)"],
        key="pdf_ops_select",
    )

    if op == "Merge (összefűzés)":
        files = st.file_uploader(
            "Tölts fel több PDF-et (a sorrend számít)",
            type=["pdf"],
            accept_multiple_files=True,
            key="merge_uploader",
        )

        if files:
            st.session_state["uploaded_pdfs"] = [(f.name, f.getvalue()) for f in files]

        if files and st.button("Összefűzés", key="btn_merge"):
            try:
                merged = merge_pdfs([f.getvalue() for f in files])
                st.success("Kész!")
                st.download_button(
                    "Letöltés: merged.pdf",
                    data=merged,
                    file_name="merged.pdf",
                    mime="application/pdf",
                    key="dl_merged",
                )
            except Exception as e:
                st.error(f"Hiba: {e}")
                logger.exception("Merge error")

    elif op == "Split (kivágás oldalakból)":
        f = st.file_uploader("Tölts fel 1 PDF-et", type=["pdf"], key="split_uploader")
        if f:
            pdf_bytes = f.getvalue()
            st.session_state["uploaded_pdfs"] = [(f.name, pdf_bytes)]

            n = extract_page_count(pdf_bytes)
            st.caption(f"Oldalak száma: {n}")

            ranges = st.text_input("Oldaltartomány (pl. 1-3,5,7-)", value="1-1", key="split_ranges")
            if st.button("Kivágás", key="btn_split"):
                try:
                    pages = parse_page_ranges(ranges, n)
                    out = split_pdf(pdf_bytes, pages)
                    st.success("Kész!")
                    st.download_button(
                        "Letöltés: split.pdf",
                        data=out,
                        file_name="split.pdf",
                        mime="application/pdf",
                        key="dl_split",
                    )
                except PDFOpsError as e:
                    st.error(str(e))
                except Exception as e:
                    st.error(f"Ismeretlen hiba: {e}")
                    logger.exception("Split error")

    else:  # Reorder
        f = st.file_uploader("Tölts fel 1 PDF-et", type=["pdf"], key="reorder_uploader")
        if f:
            pdf_bytes = f.getvalue()
            st.session_state["uploaded_pdfs"] = [(f.name, pdf_bytes)]

            n = extract_page_count(pdf_bytes)
            st.caption(f"Oldalak száma: {n}")

            st.info("Add meg az új sorrendet oldaltartományként. Pl: '2,1,3-' (ismétlés kiszűrve).")
            order_ranges = st.text_input("Új sorrend (pl. 2,1,3-)", value="1-", key="reorder_ranges")
            if st.button("Átrendezés", key="btn_reorder"):
                try:
                    order = parse_page_ranges(order_ranges, n)
                    out = reorder_pdf(pdf_bytes, order)
                    st.success("Kész!")
                    st.download_button(
                        "Letöltés: reordered.pdf",
                        data=out,
                        file_name="reordered.pdf",
                        mime="application/pdf",
                        key="dl_reordered",
                    )
                except PDFOpsError as e:
                    st.error(str(e))
                except Exception as e:
                    st.error(f"Ismeretlen hiba: {e}")
                    logger.exception("Reorder error")


# ----------------------------
# 2) Keyword search + Evidence export + Compliance fill
# ----------------------------
elif menu == "PDF: Kulcsszó keresés":
    st.header("Kulcsszavas keresés PDF-ben")

    f = st.file_uploader("Tölts fel 1 PDF-et", type=["pdf"], key="search_uploader")

    default_kw = st.session_state.get("last_keywords") or "TLS, certificate, authentication"
    keywords_raw = st.text_input("Kulcsszavak (vesszővel elválasztva)", value=default_kw, key="kw_input")

    if st.button("Keresés", key="btn_search") and f:
        try:
            pdf_bytes = f.getvalue()
            st.session_state["uploaded_pdfs"] = [(f.name, pdf_bytes)]
            st.session_state["last_pdf_name"] = f.name
            st.session_state["last_keywords"] = keywords_raw

            keywords = [k.strip() for k in keywords_raw.split(",") if k.strip()]
            results = search_keywords(pdf_bytes, keywords)

            st.session_state["last_findings"] = results
            st.session_state["selected_findings"] = results

        except ExtractError as e:
            st.error(str(e))
            st.session_state["last_findings"] = []
            st.session_state["selected_findings"] = []
        except Exception as e:
            st.error(f"Hiba: {e}")
            st.session_state["last_findings"] = []
            st.session_state["selected_findings"] = []
            logger.exception("Search error")

    results = st.session_state.get("last_findings", [])
    pdf_name = st.session_state.get("last_pdf_name", "")

    if not results:
        st.info("Nincs találat (vagy még nem futtattál keresést).")
    else:
        st.success(f"Találatok: {len(results)}")

        # --- 2) találatok kiválasztása
        df = pd.DataFrame(results)
        if "include" not in df.columns:
            df.insert(0, "include", True)

        edited = st.data_editor(
            df,
            use_container_width=True,
            hide_index=True,
            key="findings_editor",
        )
        selected = edited[edited["include"] == True].drop(columns=["include"], errors="ignore").to_dict("records")
        st.session_state["selected_findings"] = selected

        st.caption(f"Kijelölt találatok: {len(selected)}")

        # --- 3) auto mapping javaslat
        mp = load_mapping()
        suggestions = suggest_requirement_ids(selected, mp)
        if suggestions:
            st.info("Auto-suggest REQ: " + ", ".join([f"{req} ({cnt})" for req, cnt in suggestions]))
        else:
            st.caption("Auto-suggest: nincs találat a mapping alapján (bővítsd a mappingot a sidebarban).")

        # --- Evidence export
        st.subheader("Exportálás Excelbe (Evidence sheet)")
        xlsx_in = st.file_uploader(
            "Opcionális: meglévő .xlsx feltöltése (ha üresen hagyod, template készül)",
            type=["xlsx"],
            key="evidence_xlsx",
        )

        if st.button("Evidence export", key="btn_evidence_export", disabled=(len(selected) == 0)):
            try:
                base_xlsx = xlsx_in.getvalue() if xlsx_in else create_template_xlsx()
                out_xlsx = append_evidence_to_excel(base_xlsx, selected, pdf_name=pdf_name)
                st.session_state["last_excel_bytes"] = out_xlsx
                st.session_state["last_evidence_xlsx"] = out_xlsx

                st.download_button(
                    "Letöltés: evidence_export.xlsx",
                    data=out_xlsx,
                    file_name="evidence_export.xlsx",
                    mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                    key="dl_evidence_export",
                )
                st.success("Kész! Evidence sheet hozzáadva.")
            except Exception as e:
                st.error(f"Export hiba: {e}")
                logger.exception("Evidence export error")

        # --- Compliance fill
        st.subheader("Compliance Matrix kitöltése (Evidence → Requirement)")

        excel_source = st.radio(
            "Melyik Excel fájlba írjuk?",
            ["Feltöltött Excel", "Utolsó Excel", "Új template"],
            index=1 if st.session_state.get("last_excel_bytes") else 0,
            key="fill_source_radio",
            horizontal=True,
        )

        fill_xlsx = None
        if excel_source == "Feltöltött Excel":
            fill_upload = st.file_uploader("Tölts fel .xlsx-et (Compliance Matrix sheet kell)", type=["xlsx"], key="fill_xlsx")
            if fill_upload:
                fill_xlsx = fill_upload.getvalue()
        elif excel_source == "Utolsó Excel":
            fill_xlsx = st.session_state.get("last_excel_bytes")
            if not fill_xlsx:
                st.warning("Nincs eltárolt Excel.")
        else:
            fill_xlsx = create_template_xlsx()

        if fill_xlsx:
            try:
                req_ids = list_requirement_ids(fill_xlsx)
                if not req_ids:
                    st.warning("Nincs Requirement ID a Compliance Matrix A oszlopában.")
                else:
                    # default req a javaslatból
                    default_req = suggestions[0][0] if suggestions else req_ids[0]
                    default_index = req_ids.index(default_req) if default_req in req_ids else 0

                    req_selected = st.selectbox("Requirement ID", req_ids, index=default_index, key="req_select")
                    status_opt = st.selectbox("Status (opcionális)", ["(ne változtassa)", "OK", "NOK", "PARTIAL", "NA", "TODO"], key="status_select")

                    if st.button("Evidence beírása", key="btn_fill_req", disabled=(len(selected) == 0)):
                        try:
                            status_val = None if status_opt == "(ne változtassa)" else status_opt
                            out_xlsx = append_evidence_to_requirement(
                                excel_bytes=fill_xlsx,
                                requirement_id=req_selected,
                                findings=selected,
                                pdf_name=pdf_name,
                                status_value=status_val,
                            )
                            st.session_state["last_excel_bytes"] = out_xlsx
                            st.session_state["last_compliance_xlsx"] = out_xlsx

                            st.download_button(
                                "Letöltés: compliance_filled.xlsx",
                                data=out_xlsx,
                                file_name="compliance_filled.xlsx",
                                mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                                key="dl_compliance_filled",
                            )
                            st.success("Kész! Compliance Matrix frissítve.")
                        except ComplianceFillError as e:
                            st.error(str(e))
                        except Exception as e:
                            st.error(f"Hiba: {e}")
                            logger.exception("Compliance fill error")

            except ComplianceFillError as e:
                st.error(str(e))
            except Exception as e:
                st.error(f"Hiba: {e}")
                logger.exception("Compliance list error")


# ----------------------------
# 3) Excel template
# ----------------------------
elif menu == "Excel sablon":
    st.header("Excel sablon generálás")
    st.write("Letöltöd az alap compliance + risk register sablont, és kitöltöd.")

    if st.button("Template létrehozása", key="btn_make_template"):
        try:
            xlsx = create_template_xlsx()
            st.session_state["last_excel_bytes"] = xlsx
            st.success("Kész!")
            st.download_button(
                "Letöltés: compliance_risk_template.xlsx",
                data=xlsx,
                file_name="compliance_risk_template.xlsx",
                mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                key="dl_template",
            )
        except Exception as e:
            st.error(f"Hiba: {e}")
            logger.exception("Template error")

# ----------------------------
# 4) Report from Excel
# ----------------------------
else:
    st.header("Riport generálás (Excel → PDF)")
    st.write("Töltsd fel a kitöltött Excel fájlt, és generálunk belőle PDF riportot.")

    f = st.file_uploader("Kitöltött .xlsx", type=["xlsx"], key="report_xlsx_uploader")
    title = st.text_input("Riport címe", value="Security Compliance Report", key="report_title")

    if f and st.button("Riport készítése", key="btn_make_report"):
        try:
            excel_bytes = f.getvalue()
            st.session_state["last_excel_bytes"] = excel_bytes

            pdf = generate_report_pdf(excel_bytes, title=title)
            st.session_state["last_report_pdf"] = pdf

            st.success("Kész!")
            st.download_button(
                "Letöltés: report.pdf",
                data=pdf,
                file_name="report.pdf",
                mime="application/pdf",
                key="dl_report",
            )
        except ReportError as e:
            st.error(str(e))
        except Exception as e:
            st.error(f"Hiba: {e}")
            logger.exception("Report error")
