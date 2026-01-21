from io import BytesIO
from reportlab.pdfgen import canvas
from pypdf import PdfReader

from core.pdf_ops import parse_page_ranges, merge_pdfs, split_pdf


def make_pdf(pages: int) -> bytes:
    buf = BytesIO()
    c = canvas.Canvas(buf)
    for i in range(pages):
        c.drawString(50, 800, f"Page {i+1}")
        c.showPage()
    c.save()
    return buf.getvalue()


def test_parse_page_ranges():
    assert parse_page_ranges("1-3,5", 10) == [0, 1, 2, 4]
    assert parse_page_ranges("2,1,3-", 5) == [1, 0, 2, 3, 4]


def test_merge_split_counts():
    a = make_pdf(2)
    b = make_pdf(3)
    merged = merge_pdfs([a, b])
    r = PdfReader(BytesIO(merged))
    assert len(r.pages) == 5

    out = split_pdf(merged, [0, 4])
    r2 = PdfReader(BytesIO(out))
    assert len(r2.pages) == 2
