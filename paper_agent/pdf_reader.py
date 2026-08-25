"""PDF 文本提取模块。"""
from __future__ import annotations


def extract_text(pdf_path: str) -> tuple[str, int]:
    """提取 PDF 全文文本。

    返回 (全文文本, 页数)。扫描版 PDF 无法提取文本时返回空字符串。
    """
    import fitz  # PyMuPDF

    pdf = fitz.open(pdf_path)
    try:
        pages = [page.get_text() for page in pdf]
        text = "\n\n".join(pages)
    finally:
        pdf.close()
    return text, len(pages)
