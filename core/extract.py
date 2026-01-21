# core/extract.py
from __future__ import annotations
from io import BytesIO
from typing import List, Dict

import pdfplumber


class ExtractError(Exception):
    pass


def search_keywords(pdf_bytes: bytes, keywords: List[str], snippet_len: int = 100) -> List[Dict]:
    """
    Kulcsszavak keresése a PDF szövegében.
    Visszaad: [{"keyword":..., "page": 3, "snippet": "..."}]
    """
    keywords = [k.strip() for k in keywords if k and k.strip()]
    if not keywords:
        raise ExtractError("Adj meg legalább 1 kulcsszót.")

    results: List[Dict] = []

    with pdfplumber.open(BytesIO(pdf_bytes)) as pdf:
        for i, page in enumerate(pdf.pages, start=1):
            text = page.extract_text() or ""
            lower = text.lower()
            for kw in keywords:
                pos = lower.find(kw.lower())
                if pos != -1:
                    start = max(0, pos - snippet_len // 2)
                    end = min(len(text), pos + snippet_len // 2)
                    snippet = text[start:end].replace("\n", " ").strip()
                    results.append({
                        "keyword": kw,
                        "page": i,
                        "snippet": snippet
                    })

    return results
