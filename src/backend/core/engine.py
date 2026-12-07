# coding: utf-8
import io
import time
import base64
import random
from typing import Tuple, List
from PIL import Image

from handright import Template, Feature
from handright._core import handwrite_with_boxes
from src.backend.config import PREVIEW_MAX_WIDTH, PREVIEW_QUALITY
from src.backend.schemas.models import RenderRequest
from src.backend.core.paper import get_paper_image
from src.backend.core.font_mgr import get_font_instance
from src.backend.core.smudge import preprocess_text_for_smudge, apply_smudges_to_page


def hex_to_rgb(hex_str: str) -> Tuple[int, int, int]:
    """将 #RRGGBB 转换为 (R, G, B)"""
    hex_str = hex_str.lstrip("#")
    if len(hex_str) == 3:
        hex_str = "".join([c * 2 for c in hex_str])
    if len(hex_str) != 6:
        return (0, 0, 0)
    return tuple(int(hex_str[i:i+2], 16) for i in (0, 2, 4))


def build_template(req: RenderRequest, for_export: bool = False) -> Template:
    """根据请求构造 Handright Template 对象"""
    bg = get_paper_image(req.paper_id)
    font = get_font_instance(req.font_id, size=req.font_size)
    fill_rgb = hex_to_rgb(req.fill)

    features = frozenset([Feature.GRID_LAYOUT]) if req.is_grid else frozenset()

    return Template(
        background=bg,
        font=font,
        line_spacing=req.line_spacing,
        fill=fill_rgb,
        left_margin=req.margins.left,
        top_margin=req.margins.top,
        right_margin=req.margins.right,
        bottom_margin=req.margins.bottom,
        word_spacing=req.word_spacing,
        line_spacing_sigma=req.jitter.line_spacing_sigma,
        font_size_sigma=req.jitter.font_size_sigma,
        word_spacing_sigma=req.jitter.word_spacing_sigma,
        perturb_x_sigma=req.jitter.perturb_x_sigma,
        perturb_y_sigma=req.jitter.perturb_y_sigma,
        perturb_theta_sigma=req.jitter.perturb_theta_sigma,
        features=features,
    )


def _render_pages(req: RenderRequest, for_export: bool = False) -> Tuple[List[Image.Image], int]:
    """统一执行文本涂改预处理、手写排版渲染与涂改笔迹叠加，返回 (页面列表, 涂改处数)。"""
    if not req.text or not req.text.strip():
        raw_text = " " if for_export else "（请输入或导入文字以开始模拟手写）"
    else:
        # 保留首段全角缩进（如“　　”），仅剔除首尾多余换行
        raw_text = req.text.strip("\r\n")

    prep = preprocess_text_for_smudge(raw_text, req.smudge, seed=req.seed)
    render_text = prep.expanded_text if prep.expanded_text.strip() else " "

    template = build_template(req, for_export=for_export)
    fill_rgb = hex_to_rgb(req.fill)

    pages_with_boxes = handwrite_with_boxes(render_text, template, seed=req.seed)

    if not prep.char_tags:
        return [im for im, _ in pages_with_boxes], 0

    rendered_images: List[Image.Image] = []
    for page_idx, (im, boxes) in enumerate(pages_with_boxes):
        page_rng = random.Random(
            f"handright_smudge_draw_{req.seed}_{page_idx}" if req.seed is not None else None
        )
        smudged = apply_smudges_to_page(
            image=im,
            page_boxes=boxes,
            char_tags=prep.char_tags,
            fill_rgb=fill_rgb,
            cfg=req.smudge,
            font_size=req.font_size,
            rng=page_rng,
            is_grid=req.is_grid,
        )
        rendered_images.append(smudged)

    return rendered_images, prep.smudge_count


def render_preview(req: RenderRequest) -> dict:
    """渲染指定页码的快速 WebP 预览图"""
    start_time = time.time()

    rendered_images, smudge_count = _render_pages(req, for_export=False)

    total_pages = max(1, len(rendered_images))
    page_idx = min(max(0, req.page_index), total_pages - 1)

    target_im = rendered_images[page_idx]

    # 缩放到适合预览的宽度并转为轻量 WebP
    w, h = target_im.size
    if w > PREVIEW_MAX_WIDTH:
        new_h = int(h * (PREVIEW_MAX_WIDTH / w))
        preview_im = target_im.resize((PREVIEW_MAX_WIDTH, new_h), Image.Resampling.BILINEAR)
    else:
        preview_im = target_im

    buf = io.BytesIO()
    preview_im.save(buf, format="WEBP", quality=PREVIEW_QUALITY)
    b64_data = base64.b64encode(buf.getvalue()).decode("utf-8")
    data_uri = f"data:image/webp;base64,{b64_data}"

    duration_ms = round((time.time() - start_time) * 1000, 1)

    return {
        "total_pages": total_pages,
        "page_index": page_idx,
        "image_data": data_uri,
        "render_time_ms": duration_ms,
        "width": w,
        "height": h,
        "smudge_count": smudge_count,
    }


def render_full_document(req: RenderRequest) -> List[Image.Image]:
    """生成整篇文档的全分辨率高质量图像列表（供导出 PDF/ZIP/DOCX）"""
    rendered_images, _ = _render_pages(req, for_export=True)
    return rendered_images
