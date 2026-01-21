[![Python](https://img.shields.io/badge/Python-3.13%2B-blue.svg)](#)
[![Streamlit](https://img.shields.io/badge/Built%20with-Streamlit-FF4B4B.svg)](#)
[![Platform](https://img.shields.io/badge/Platform-Windows%2011-informational.svg)](#)
[![License](https://img.shields.io/badge/License-TBD-lightgrey.svg)](#)
# DocOps Security Assistant

A Streamlit-based **document operations toolkit** for security/compliance workflows:

- 📄 PDF operations (merge / split / reorder)
- 🔎 Keyword search in PDFs (page + snippet extraction)
- 📊 Evidence export to Excel (Evidence sheet)
- ✅ Compliance Matrix auto-fill (Evidence → Requirement ID)
- 🧾 Report generation (Excel → PDF)
- 💾 Project save/load (ZIP)
- 📦 Audit Package export (ZIP deliverable: PDFs + Excel artifacts + report + metadata)
- 🧪 Tests (pytest) + CI-ready workflow
- 🪟 Windows packaging to `.exe` using PyInstaller

Built as a **portfolio-ready** tool for real-world audit/compliance tasks and end-to-end Python engineering (UI, file handling, exports, testing, packaging).

---

## ✨ Features

### 📄 PDF
- **Merge** multiple PDFs (order preserved)
- **Split** by page ranges (e.g. `1-3,5,7-`)
- **Reorder** pages using a range expression (e.g. `2,1,3-`)

### 🔎 Search & Evidence
- Search keywords in PDFs
- Extract **page number** + **snippet**
- Select findings via a UI table (checkbox)
- Export selected findings into an Excel **Evidence** sheet
- Evidence includes a **clickable Link column** (PDF page reference inside ZIP package)

### ✅ Compliance Matrix Auto-Fill
- Choose an Excel file (uploaded / last generated / fresh template)
- Select a **Requirement ID**
- Writes evidence into: `Compliance Matrix → Evidence (PDF+page)`
- Optional Status update (`OK`, `PARTIAL`, `TODO`, etc.)

### 🧾 Reports
- Generate a **PDF report** from a filled Excel.

### 💾 Project & 📦 Audit Packaging
- Save/load state as a **Project ZIP** (PDFs + artifacts + meta)
- Export a single **Audit Package ZIP** containing:
  - `meta/audit.json`
  - `pdfs/*.pdf`
  - `artifacts/evidence_export.xlsx`
  - `artifacts/compliance_filled.xlsx`
  - `artifacts/report.pdf`
  - `artifacts/project.zip` (optional)

---

## 🧰 Tech Stack

- **Python 3.13+**
- **Streamlit** (UI)
- **pypdf** / **pdfplumber** (PDF ops & extraction)
- **openpyxl** (Excel creation + modification)
- **reportlab** (PDF report generation)
- **pytest** (tests)
- **PyInstaller** (Windows executable packaging)

---

## 🗂️ Repository Structure

```text
docops_assistant/
├─ app.py
├─ run_app.py
├─ core/
│  ├─ pdf_ops.py
│  ├─ extract.py
│  ├─ excel_templates.py
│  ├─ evidence_export.py
│  ├─ compliance_fill.py
│  ├─ project.py
│  ├─ audit_package.py
│  ├─ mapping.py
│  └─ logger.py
├─ tests/
│  ├─ conftest.py
│  ├─ test_pdf_ops.py
│  ├─ test_excel_ops.py
│  └─ test_audit_package.py
├─ requirements.txt
├─ requirements-dev.txt
└─ .streamlit/config.toml
```
---
🚀 Getting Started (Windows)
1) Create and activate a virtual environment
```text
cd D:\Programok\phyton\docops_assistant
python -m venv .venv
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
.\.venv\Scripts\Activate.ps1
```
2) Install dependencies
```text
python -m pip install --upgrade pip
pip install -r requirements.txt
pip install -r requirements-dev.txt
```
3) Run the app
```text
python -m streamlit run app.py
```
Open: http://localhost:8501
---
🧪 Running Tests

Always run tests via Python to ensure the correct interpreter/venv is used:
```text
python -m pytest -q
```
---
🗃️ Data Files Location (EXE-friendly)

To avoid write-permission issues after packaging, the app stores logs and mapping data here:

- %LOCALAPPDATA%\DocOpsAssistant\logs\app.log

- %LOCALAPPDATA%\DocOpsAssistant\mappings.json

Optional override via environment variable:

- DOCOPS_DATA_DIR (stores both logs and mappings there)
---
🪟 Packaging to Windows EXE (PyInstaller)

Note: Streamlit apps run as a local server even when packaged.
1) Install PyInstaller
```text
pip install pyinstaller
```
2) Build (recommended: onedir)
```text
pyinstaller --noconsole --onedir --name DocOpsAssistant run_app.py `
  --collect-all streamlit --collect-all altair --collect-all pydeck
```
Output:
- `dist\DocOpsAssistant\DocOpsAssistant.exe`
3) Run
```text
  cd dist\DocOpsAssistant
.\DocOpsAssistant.exe
 ```
Then open: http://localhost:8501
---
🧭 Typical Workflow

1. Upload a PDF and run Keyword Search

2. Select findings (checkbox table)

3. Export Evidence sheet to Excel

4. Auto-fill the Compliance Matrix for a Requirement ID

5. Generate a PDF report

6. Export an Audit Package ZIP (complete deliverable)
---
🔐 Security & Privacy

- Documents are processed locally.

- No external uploads are required for core functionality.

- Streamlit telemetry can be disabled via `.streamlit/config.toml.`
---
Roadmap / Ideas

Smarter requirement auto-mapping (regex + fuzzy match)

Multi-PDF evidence aggregation (per control / per document)

Better PDF page linking for popular viewers

Docker packaging (non-Windows environments)
---
📄 License

Pick one and add a LICENSE file:

- MIT (recommended for portfolio)

- Apache-2.0

- Proprietary / All rights reserved
