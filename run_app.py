# run_app.py
from __future__ import annotations
import sys
from streamlit.web.cli import main

if __name__ == "__main__":
    # Streamlit indítás programból
    sys.argv = ["streamlit", "run", "app.py", "--server.headless=true"]
    raise SystemExit(main())
