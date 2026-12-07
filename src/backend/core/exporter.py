# coding: utf-8
import io
import zipfile
from typing import List
from PIL import Image

from src.backend.schemas.models import RenderRequest
from src.backend.core.engine import render_full_document


def export_as_pdf(req: RenderRequest) -> bytes:
    """将整篇手写文档渲染并导出为 300 DPI 高清多页 PDF 二进制字节流"""
    images = render_full_document(req)
    if not images:
        raise ValueError("没有可渲染的内容")

    # Pillow 导出 PDF 必须确保是 RGB 模式
    rgb_images = [im.convert("RGB") for im in images]

    buf = io.BytesIO()
    rgb_images[0].save(
        buf,
        format="PDF",
        save_all=True,
        append_images=rgb_images[1:],
        resolution=300.0
    )
    return buf.getvalue()


def export_as_zip(req: RenderRequest, img_format: str = "PNG") -> bytes:
    """将整篇手写文档渲染并打包为 ZIP 压缩包"""
    images = render_full_document(req)
    if not images:
        raise ValueError("没有可渲染的内容")

    zip_buf = io.BytesIO()
    with zipfile.ZipFile(zip_buf, "w", zipfile.ZIP_DEFLATED) as z:
        for i, im in enumerate(images):
            page_buf = io.BytesIO()
            im.save(page_buf, format=img_format)
            ext = img_format.lower()
            z.writestr(f"handright_page_{i+1:03d}.{ext}", page_buf.getvalue())

    return zip_buf.getvalue()


def export_as_docx(req: RenderRequest) -> bytes:
    """将整篇手写文档渲染并导出为 1:1 页面级嵌入的 Word (.docx) 字节流"""
    images = render_full_document(req)
    if not images:
        raise ValueError("没有可渲染的内容")

    import docx
    from docx.shared import Mm, Pt
    from docx.enum.section import WD_SECTION_START

    doc = docx.Document()
    for i, im in enumerate(images):
        if i > 0:
            section = doc.add_section(WD_SECTION_START.NEW_PAGE)
        else:
            section = doc.sections[0]

        # 设置页面为标准 A4 (210mm x 297mm) 并将页边距设为 0
        section.page_width = Mm(210)
        section.page_height = Mm(297)
        section.top_margin = Mm(0)
        section.bottom_margin = Mm(0)
        section.left_margin = Mm(0)
        section.right_margin = Mm(0)

        page_buf = io.BytesIO()
        im.save(page_buf, format="PNG")
        page_buf.seek(0)

        p = doc.add_paragraph()
        p.paragraph_format.space_before = Pt(0)
        p.paragraph_format.space_after = Pt(0)
        p.paragraph_format.line_spacing = 1.0
        r = p.add_run()
        r.add_picture(page_buf, width=Mm(210), height=Mm(297))

    docx_buf = io.BytesIO()
    doc.save(docx_buf)
    return docx_buf.getvalue()
