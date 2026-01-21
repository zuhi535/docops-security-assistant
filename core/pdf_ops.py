# core/pdf_ops.py
from __future__ import annotations
from dataclasses import dataclass
from io import BytesIO
from typing import Iterable, List

from pypdf import PdfReader, PdfWriter


class PDFOpsError(Exception):
    pass


def merge_pdfs(pdf_bytes_list: List[bytes]) -> bytes:
    """
    Összefűz több PDF-et a megadott sorrendben.
    """
    if not pdf_bytes_list:
        raise PDFOpsError("Nincs megadott PDF a merge-hez.")

    writer = PdfWriter()
    for b in pdf_bytes_list:
        reader = PdfReader(BytesIO(b))
        for page in reader.pages:
            writer.add_page(page)

    out = BytesIO()
    writer.write(out)
    return out.getvalue()


def extract_page_count(pdf_bytes: bytes) -> int:
    reader = PdfReader(BytesIO(pdf_bytes))
    return len(reader.pages)


def parse_page_ranges(ranges: str, max_pages: int) -> List[int]:
    """
    Példa bemenet: "1-3,5,7-" (1-indexelt)
    Vissza: 0-indexelt oldalszám lista, duplikáció nélkül, sorrendben.
    """
    if max_pages <= 0:
        raise PDFOpsError("A PDF üres vagy nem olvasható.")

    ranges = (ranges or "").strip()
    if not ranges:
        raise PDFOpsError("Üres oldaltartomány.")

    pages: List[int] = []
    parts = [p.strip() for p in ranges.split(",") if p.strip()]
    for part in parts:
        if "-" in part:
            a, b = part.split("-", 1)
            a = a.strip()
            b = b.strip()

            start = int(a) if a else 1
            end = int(b) if b else max_pages

            if start < 1 or end < 1 or start > max_pages:
                raise PDFOpsError(f"Hibás tartomány: {part}")
            end = min(end, max_pages)
            if end < start:
                raise PDFOpsError(f"Hibás tartomány (end < start): {part}")

            for p in range(start, end + 1):
                idx = p - 1
                if idx not in pages:
                    pages.append(idx)
        else:
            p = int(part)
            if p < 1 or p > max_pages:
                raise PDFOpsError(f"Hibás oldalszám: {p}")
            idx = p - 1
            if idx not in pages:
                pages.append(idx)

    return pages


def split_pdf(pdf_bytes: bytes, pages_zero_indexed: List[int]) -> bytes:
    """
    Új PDF-et készít a kiválasztott oldalakból (0-indexelt oldalszámok).
    """
    reader = PdfReader(BytesIO(pdf_bytes))
    n = len(reader.pages)
    if not pages_zero_indexed:
        raise PDFOpsError("Nincs kiválasztott oldal.")
    if any(p < 0 or p >= n for p in pages_zero_indexed):
        raise PDFOpsError("Oldalszám kívül esik a tartományon.")

    writer = PdfWriter()
    for p in pages_zero_indexed:
        writer.add_page(reader.pages[p])

    out = BytesIO()
    writer.write(out)
    return out.getvalue()


def reorder_pdf(pdf_bytes: bytes, order_zero_indexed: List[int]) -> bytes:
    """
    Új PDF-et készít az oldalak megadott sorrendje alapján.
    """
    return split_pdf(pdf_bytes, order_zero_indexed)
