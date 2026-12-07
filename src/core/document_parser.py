# coding: utf-8
import os
from typing import Optional


def parse_document(file_path: str) -> str:
    """Parse text from .txt, .md, .docx, and .pdf files."""
    if not os.path.exists(file_path):
        raise FileNotFoundError(f"文件不存在: {file_path}")

    ext = os.path.splitext(file_path)[1].lower()

    if ext in [".txt", ".md"]:
        return _parse_txt(file_path)
    elif ext == ".docx":
        return _parse_docx(file_path)
    elif ext == ".pdf":
        return _parse_pdf(file_path)
    else:
        # 尝试按文本读取
        return _parse_txt(file_path)


def _parse_txt(file_path: str) -> str:
    encodings = ["utf-8", "gbk", "gb18030", "utf-16", "ansi"]
    for enc in encodings:
        try:
            with open(file_path, "r", encoding=enc) as f:
                return f.read()
        except UnicodeDecodeError:
            continue
    with open(file_path, "r", encoding="utf-8", errors="ignore") as f:
        return f.read()


def _parse_docx(file_path: str) -> str:
    try:
        import docx
        doc = docx.Document(file_path)
        paragraphs = [p.text for p in doc.paragraphs]
        return "\n".join(paragraphs)
    except Exception as e:
        raise RuntimeError(f"解析 Word (.docx) 文件失败: {e}")


def _parse_pdf(file_path: str) -> str:
    try:
        import pypdf
        reader = pypdf.PdfReader(file_path)
        pages_text = []
        for page in reader.pages:
            t = page.extract_text()
            if t:
                pages_text.append(t)
        return "\n".join(pages_text)
    except Exception as e:
        raise RuntimeError(f"解析 PDF 文件失败: {e}")


def format_chinese_text(
    text: str,
    auto_indent: bool = True,
    remove_extra_blank_lines: bool = True,
    clean_spaces: bool = False
) -> str:
    """对中文文本进行标准化排版与清洗"""
    lines = text.splitlines()
    cleaned_lines = []

    for line in lines:
        stripped = line.strip()
        if not stripped:
            if not remove_extra_blank_lines or (cleaned_lines and cleaned_lines[-1] != ""):
                cleaned_lines.append("")
            continue

        if clean_spaces:
            # 清理中文字符间多余的英文空格
            import re
            stripped = re.sub(r'(?<=[\u4e00-\u9fa5])\s+(?=[\u4e00-\u9fa5])', '', stripped)

        if auto_indent:
            # 缩进两个中文字符宽
            if not stripped.startswith("\u3000\u3000") and not stripped.startswith("    "):
                stripped = "\u3000\u3000" + stripped

        cleaned_lines.append(stripped)

    return "\n".join(cleaned_lines)
