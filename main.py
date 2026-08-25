"""论文阅读 Agent 入口。

用法：
    python main.py <论文.pdf> [--title "论文标题"] [--output notes]
"""
from __future__ import annotations

import argparse
from pathlib import Path

from paper_agent.llm_client import summarize_paper
from paper_agent.note_writer import write_note
from paper_agent.pdf_reader import extract_text


def main() -> None:
    parser = argparse.ArgumentParser(description="论文阅读 Agent：提取 PDF 并生成中文阅读笔记")
    parser.add_argument("pdf", help="论文 PDF 路径")
    parser.add_argument("--title", default=None, help="论文标题（可选，默认用文件名）")
    parser.add_argument("--output", default="notes", help="笔记输出目录（默认 notes/）")
    args = parser.parse_args()

    pdf_path = Path(args.pdf)
    if not pdf_path.exists():
        raise SystemExit(f"文件不存在：{pdf_path}")

    print(f"[1/3] 正在提取 PDF 文本：{pdf_path}")
    text, page_count = extract_text(str(pdf_path))
    if not text.strip():
        raise SystemExit("PDF 中没有提取到文本，可能是扫描版，需要 OCR 支持。")

    print(f"[2/3] 正在调用 LLM 生成阅读笔记（共 {page_count} 页）...")
    note = summarize_paper(text)

    output_path = write_note(note, pdf_path, args.title, Path(args.output))
    print(f"[3/3] 完成！笔记已保存：{output_path}")


if __name__ == "__main__":
    main()
