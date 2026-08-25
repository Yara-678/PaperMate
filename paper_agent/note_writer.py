"""笔记写入模块。"""
from __future__ import annotations

from datetime import datetime
from pathlib import Path


def write_note(note: str, pdf_path: Path, title: str | None, output_dir: Path) -> Path:
    """把笔记写入 output_dir，返回笔记文件路径。"""
    output_dir.mkdir(parents=True, exist_ok=True)
    title = title or pdf_path.stem
    timestamp = datetime.now().strftime("%Y%m%d-%H%M%S")
    path = output_dir / f"{timestamp}_{title}.md"

    header = (
        f"# {title}\n\n"
        f"> 生成时间：{datetime.now().strftime('%Y-%m-%d %H:%M')}\n"
        f"> 来源 PDF：{pdf_path}\n\n---\n\n"
    )
    path.write_text(header + note, encoding="utf-8")
    return path
