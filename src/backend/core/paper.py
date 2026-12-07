# coding: utf-8
from functools import lru_cache
import os
import random
import uuid
from typing import List, Dict, Any, Optional, Tuple
from PIL import Image, ImageDraw, ImageFont
from src.backend.config import FONTS_DIR, PAPERS_DIR, UPLOAD_PAPERS_DIR


PRESET_PAPERS: Dict[str, Dict[str, Any]] = {
    "composition_green": {
        "id": "composition_green",
        "name": "国标 400 字绿格作文纸 (20×20)",
        "desc": "高清 20×20 绿色标准原稿纸，带双线框、字数刻度与一字一格精准对齐",
        "width": 1654,
        "height": 2339,
        "type": "preset",
        "category": "composition",
        "recommended_margins": {"top": 235, "bottom": 200, "left": 134, "right": 120},
        "recommended_line_spacing": 94,
        "recommended_font_size": 56,
        "recommended_word_spacing": 14,
        "recommended_is_grid": True,
    },
    "composition_red": {
        "id": "composition_red",
        "name": "国标 400 字红格作文纸 (20×20)",
        "desc": "高清 20×20 经典红色方格作文稿纸，带双线框、字数刻度与一字一格对齐",
        "width": 1654,
        "height": 2339,
        "type": "preset",
        "category": "composition",
        "recommended_margins": {"top": 235, "bottom": 200, "left": 134, "right": 120},
        "recommended_line_spacing": 94,
        "recommended_font_size": 56,
        "recommended_word_spacing": 14,
        "recommended_is_grid": True,
    },
    "letter_vintage": {
        "id": "letter_vintage",
        "name": "复古米黄横线信笺",
        "desc": "暖黄细纹书信纸，带天头双装饰线、19 行横线与日期落款栏",
        "width": 1654,
        "height": 2339,
        "type": "preset",
        "category": "letter",
        "recommended_margins": {"top": 256, "bottom": 230, "left": 165, "right": 165},
        "recommended_line_spacing": 96,
        "recommended_font_size": 64,
        "recommended_word_spacing": 2,
        "recommended_is_grid": False,
    },
    "official_letter": {
        "id": "official_letter",
        "name": "经典红星红线信纸",
        "desc": "经典红星双红线信笺（带“第 页”与“年 月 日”），24 行精准对线",
        "width": 1670,
        "height": 2361,
        "type": "preset",
        "category": "letter",
        "recommended_margins": {"top": 284, "bottom": 220, "left": 162, "right": 162},
        "recommended_line_spacing": 76,
        "recommended_font_size": 56,
        "recommended_word_spacing": 2,
        "recommended_is_grid": False,
    },
    "official_grid": {
        "id": "official_grid",
        "name": "官方演示方格纸 (原图同款)",
        "desc": "Handright 官方文档演示的经典方格作文稿纸",
        "width": 818,
        "height": 1180,
        "type": "preset",
        "category": "composition",
        "recommended_margins": {"top": 78, "bottom": 78, "left": 64, "right": 64},
        "recommended_line_spacing": 88,
        "recommended_font_size": 78,
        "recommended_word_spacing": 6,
        "recommended_is_grid": False,
    },
    "a4_lined": {
        "id": "a4_lined",
        "name": "经典横线笔记本纸",
        "desc": "带顶部红色天头线与淡蓝水平横线",
        "width": 1654,
        "height": 2339,
        "type": "preset",
        "category": "notebook",
        "recommended_margins": {"top": 240, "bottom": 140, "left": 140, "right": 140},
        "recommended_line_spacing": 95,
        "recommended_font_size": 64,
        "recommended_word_spacing": 2,
        "recommended_is_grid": False,
    },
    "a4_grid": {
        "id": "a4_grid",
        "name": "简约绿色方格纸",
        "desc": "简约无边框 20×22 淡绿方格稿纸，支持一字一格精准对齐",
        "width": 1654,
        "height": 2339,
        "type": "preset",
        "category": "composition",
        "recommended_margins": {"top": 149, "bottom": 170, "left": 134, "right": 120},
        "recommended_line_spacing": 90,
        "recommended_font_size": 56,
        "recommended_word_spacing": 14,
        "recommended_is_grid": True,
    },
    "a4_white": {
        "id": "a4_white",
        "name": "标准 A4 纯白纸",
        "desc": "标准高清打印纯白背景",
        "width": 1654,
        "height": 2339,
        "type": "preset",
        "category": "plain",
        "recommended_margins": {"top": 120, "bottom": 120, "left": 120, "right": 120},
        "recommended_line_spacing": 110,
        "recommended_font_size": 74,
        "recommended_word_spacing": 2,
        "recommended_is_grid": False,
    },
    "a4_warm": {
        "id": "a4_warm",
        "name": "淡黄护眼白纸",
        "desc": "温润米黄色无格护眼纸底色",
        "width": 1654,
        "height": 2339,
        "type": "preset",
        "category": "plain",
        "recommended_margins": {"top": 120, "bottom": 120, "left": 120, "right": 120},
        "recommended_line_spacing": 110,
        "recommended_font_size": 74,
        "recommended_word_spacing": 2,
        "recommended_is_grid": False,
    },
    "kraft": {
        "id": "kraft",
        "name": "复古牛皮做旧纸",
        "desc": "复古纹理质感色调",
        "width": 1654,
        "height": 2339,
        "type": "preset",
        "category": "plain",
        "recommended_margins": {"top": 130, "bottom": 130, "left": 130, "right": 130},
        "recommended_line_spacing": 110,
        "recommended_font_size": 74,
        "recommended_word_spacing": 2,
        "recommended_is_grid": False,
    },
}


def _load_label_font(size: int) -> ImageFont.ImageFont:
    """加载用于纸张印刷标注（如 100字、年 月 日）的清晰中文字体。"""
    candidates = [
        # macOS 系统印刷体
        "/System/Library/Fonts/Supplemental/Songti.ttc",
        "/System/Library/Fonts/PingFang.ttc",
        "/System/Library/Fonts/STHeiti Light.ttc",
        # Windows 系统印刷体
        r"C:\Windows\Fonts\simsun.ttc",
        r"C:\Windows\Fonts\simkai.ttf",
        # Linux 常见中文字体
        "/usr/share/fonts/truetype/wqy/wqy-zenhei.ttc",
        "/usr/share/fonts/truetype/wqy/wqy-microhei.ttc",
        # 兜底使用内置字体，确保跨平台永不缺字
        os.path.join(FONTS_DIR, "yozai_regular.ttf"),
        os.path.join(FONTS_DIR, "bole_huai.ttf"),
    ]
    for path in candidates:
        if path and os.path.exists(path):
            try:
                return ImageFont.truetype(path, size=size)
            except Exception:
                continue
    return ImageFont.load_default()


def _create_paper_base(
    width: int,
    height: int,
    base_rgb: Tuple[int, int, int],
    grain_seed: int,
    grain_delta: int = 5,
) -> Image.Image:
    """生成带轻微纸张纤维颗粒感的底纸（使用 256x256 无缝噪点块平铺，兼顾真实感与速度）。"""
    tile_size = 256
    rng = random.Random(grain_seed)
    br, bg, bb = base_rgb
    buf = bytearray(tile_size * tile_size * 3)
    idx = 0
    for _ in range(tile_size * tile_size):
        d = rng.randint(-grain_delta, grain_delta)
        # 偶发极淡暖色纤维点
        if rng.random() < 0.015:
            d -= rng.randint(2, 5)
        buf[idx] = max(0, min(255, br + d))
        buf[idx + 1] = max(0, min(255, bg + d))
        buf[idx + 2] = max(0, min(255, bb + d))
        idx += 3
    tile = Image.frombytes("RGB", (tile_size, tile_size), bytes(buf))
    img = Image.new("RGB", (width, height), base_rgb)
    for y in range(0, height, tile_size):
        for x in range(0, width, tile_size):
            img.paste(tile, (x, y))
    return img


@lru_cache(maxsize=16)
def _get_cached_preset_paper(paper_id: str, width: int, height: int) -> Image.Image:
    """生成并缓存预设纸张原图（调用方必须 copy 后再绘制）。"""
    cfg = PRESET_PAPERS[paper_id]

    if paper_id == "a4_white":
        return Image.new("RGB", (width, height), (255, 255, 255))
    if paper_id == "a4_warm":
        return Image.new("RGB", (width, height), (252, 248, 238))
    if paper_id == "kraft":
        return _create_paper_base(width, height, (235, 218, 190), grain_seed=4201, grain_delta=7)
    if paper_id == "official_grid":
        p = os.path.join(PAPERS_DIR, "official_grid.jpeg")
        if os.path.exists(p):
            img = Image.open(p).convert("RGB")
            if img.size != (width, height):
                img = img.resize((width, height), Image.Resampling.LANCZOS)
            return img
    if paper_id == "official_letter":
        p = os.path.join(PAPERS_DIR, "official_letter.png")
        if os.path.exists(p):
            img = Image.open(p).convert("RGB")
            if img.size != (width, height):
                img = img.resize((width, height), Image.Resampling.LANCZOS)
            return img
        return _create_vintage_letter_paper(width, height)
    if paper_id == "composition_green":
        return _create_composition_paper(width, height, theme="green")
    if paper_id == "composition_red":
        return _create_composition_paper(width, height, theme="red")
    if paper_id == "letter_vintage":
        return _create_vintage_letter_paper(width, height)
    if paper_id == "a4_lined":
        return _create_lined_paper(
            width,
            height,
            line_spacing=cfg["recommended_line_spacing"],
            top_margin=cfg["recommended_margins"]["top"],
            bottom_margin=cfg["recommended_margins"]["bottom"],
        )
    if paper_id == "a4_grid":
        return _create_grid_paper(
            width,
            height,
            cell_size=70,
            row_gap=20,
            cols=20,
            rows=22,
            grid_top=180,
        )
    return Image.new("RGB", (width, height), (255, 255, 255))


def get_paper_image(paper_id: str, width: Optional[int] = None, height: Optional[int] = None) -> Image.Image:
    """获取或生成指定纸张背景图（始终返回可独立修改的新副本）。"""
    if paper_id in PRESET_PAPERS:
        cfg = PRESET_PAPERS[paper_id]
        w = width or cfg["width"]
        h = height or cfg["height"]
        return _get_cached_preset_paper(paper_id, w, h).copy()

    # 检查是否是用户上传的自定义底图
    for ext in (".png", ".jpg", ".jpeg", ".webp"):
        custom_path = os.path.join(UPLOAD_PAPERS_DIR, f"{paper_id}{ext}")
        if os.path.exists(custom_path):
            img = Image.open(custom_path).convert("RGB")
            if width and height and (img.size != (width, height)):
                img = img.resize((width, height), Image.Resampling.LANCZOS)
            return img

    # 默认返回纯白
    return Image.new("RGB", (1654, 2339), (255, 255, 255))


def _create_composition_paper(width: int = 1654, height: int = 2339, theme: str = "green") -> Image.Image:
    """生成高清国标 400 字（20×20）作文稿纸（支持绿格 / 红格两款）。

    精确几何约定（与 PRESET_PAPERS 推荐参数一一锁定，全页 400 格零漂移）：
    - 20 列 × 20 行，单元格 70×70 px，行间隙 24 px（行步距 = 94 px）
    - 网格区 X: [127, 1527] (宽 1400 px)，Y: [270, 2126] (高 1856 px)
    """
    if theme == "red":
        base_rgb = (254, 251, 249)
        border_color = (196, 76, 72)
        grid_color = (214, 114, 110)
        label_color = (190, 82, 78)
        grain_seed = 202602
    else:
        base_rgb = (252, 254, 251)
        border_color = (72, 152, 98)
        grid_color = (118, 184, 138)
        label_color = (78, 150, 102)
        grain_seed = 202601

    img = _create_paper_base(width, height, base_rgb, grain_seed=grain_seed, grain_delta=3)
    draw = ImageDraw.Draw(img)

    cols = 20
    rows = 20
    cell_w = 70
    cell_h = 70
    row_gap = 24
    row_pitch = cell_h + row_gap  # 94 px

    grid_w = cols * cell_w  # 1400 px
    grid_left = (width - grid_w) // 2  # 127 px
    grid_right = grid_left + grid_w  # 1527 px
    grid_top = 270
    grid_bottom = grid_top + (rows - 1) * row_pitch + cell_h  # 2126 px

    # 顶部印刷页眉装饰线与轻盈元信息
    header_font = _load_label_font(26)
    small_font = _load_label_font(18)
    title_font = _load_label_font(36)

    # 顶部“作文稿纸”标题居中
    header_title = "作  文  稿  纸"
    tb = draw.textbbox((0, 0), header_title, font=title_font)
    tw = tb[2] - tb[0]
    draw.text(((width - tw) // 2, 130), header_title, fill=border_color, font=title_font)

    # 顶部左右淡雅横线栏（姓名 / 日期 氛围感但不侵入书写区）
    draw.text((grid_left, 206), "姓名：____________", fill=label_color, font=header_font)
    date_label = "日期：____年__月__日"
    db = draw.textbbox((0, 0), date_label, font=header_font)
    draw.text((grid_right - (db[2] - db[0]), 206), date_label, fill=label_color, font=header_font)

    # 网格外侧双线框（外粗 3px + 内细 1px）
    outer_pad = 10
    draw.rectangle(
        [grid_left - outer_pad, grid_top - outer_pad, grid_right + outer_pad, grid_bottom + outer_pad],
        outline=border_color,
        width=3,
    )
    draw.rectangle(
        [grid_left - 3, grid_top - 3, grid_right + 3, grid_bottom + 3],
        outline=grid_color,
        width=1,
    )

    # 逐行绘制 20×20 方格与行间字数刻度
    for r in range(rows):
        y1 = grid_top + r * row_pitch
        y2 = y1 + cell_h

        # 本行上下边线
        draw.line([(grid_left, y1), (grid_right, y1)], fill=grid_color, width=2)
        draw.line([(grid_left, y2), (grid_right, y2)], fill=grid_color, width=2)

        # 本行 21 条竖线形成 20 个方格
        for c in range(cols + 1):
            x = grid_left + c * cell_w
            w_line = 2 if (c == 0 or c == cols) else 1
            draw.line([(x, y1), (x, y2)], fill=grid_color, width=w_line)

        # 中线双折标记（经典稿纸第 10 行下方的居中装饰小菱形）
        if r == 9:
            mid_x = (grid_left + grid_right) // 2
            mid_y = y2 + row_gap // 2
            draw.polygon(
                [(mid_x, mid_y - 6), (mid_x + 8, mid_y), (mid_x, mid_y + 6), (mid_x - 8, mid_y)],
                outline=border_color,
                fill=base_rgb,
            )

        # 每 5 行（100/200/300/400 字）在行间标注字数刻度
        if (r + 1) % 5 == 0:
            count_text = f"{(r + 1) * cols}字"
            cb = draw.textbbox((0, 0), count_text, font=small_font)
            cw = cb[2] - cb[0]
            ch = cb[3] - cb[1]
            if r < rows - 1:
                label_y = y2 + (row_gap - ch) // 2 - 2
                draw.text((grid_right - cw - 6, label_y), count_text, fill=label_color, font=small_font)
            else:
                # 第 20 行（400字）印在底框外右下角附近
                draw.text((grid_right - cw, grid_bottom + 20), f"20×20 = {count_text}", fill=label_color, font=small_font)

    # 页脚左侧页码占位
    draw.text((grid_left, grid_bottom + 20), "第      页", fill=label_color, font=small_font)

    return img


def _create_vintage_letter_paper(width: int = 1654, height: int = 2339) -> Image.Image:
    """生成高清复古米黄横线信笺（19 条精确 96px 行距横线 + 天头双装饰线 + 日期落款栏）。"""
    base_rgb = (251, 246, 234)
    img = _create_paper_base(width, height, base_rgb, grain_seed=202603, grain_delta=4)
    draw = ImageDraw.Draw(img)

    accent_dark = (176, 128, 92)
    accent_light = (205, 168, 134)
    line_color = (212, 193, 166)
    sub_line_color = (232, 220, 200)

    margin_x = 148
    x_left = margin_x
    x_right = width - margin_x
    mid_x = width // 2

    # 顶部优雅双线天头 + 居中菱形装饰
    header_y = 248
    draw.line([(x_left, header_y), (mid_x - 36, header_y)], fill=accent_dark, width=3)
    draw.line([(mid_x + 36, header_y), (x_right, header_y)], fill=accent_dark, width=3)
    draw.line([(x_left, header_y + 8), (x_right, header_y + 8)], fill=accent_light, width=1)

    # 居中精致小菱形与左右圆点
    draw.polygon(
        [(mid_x, header_y - 9), (mid_x + 11, header_y), (mid_x, header_y + 9), (mid_x - 11, header_y)],
        outline=accent_dark,
        fill=base_rgb,
    )
    draw.ellipse([mid_x - 24, header_y - 2, mid_x - 20, header_y + 2], fill=accent_dark)
    draw.ellipse([mid_x + 20, header_y - 2, mid_x + 24, header_y + 2], fill=accent_dark)

    # 顶部极淡细字标
    header_font = _load_label_font(22)
    mark_text = "信   笺"
    mb = draw.textbbox((0, 0), mark_text, font=header_font)
    draw.text(((width - (mb[2] - mb[0])) // 2, 182), mark_text, fill=accent_light, font=header_font)

    # 19 条水平书写横线（与 recommended_line_spacing=96, top_margin=256, font_size=64 精确锁定）
    first_line_y = 356
    line_spacing = 96
    for i in range(19):
        y = first_line_y + i * line_spacing
        draw.line([(x_left, y), (x_right, y)], fill=line_color, width=2)
        # 线下方 4px 处的极淡细衬线，提升纸质印刷层次感
        draw.line([(x_left, y + 4), (x_right, y + 4)], fill=sub_line_color, width=1)

    # 底部双饰线与日期落款区
    footer_y = 2168
    draw.line([(x_left, footer_y), (x_right, footer_y)], fill=accent_light, width=1)
    draw.line([(x_left, footer_y + 6), (x_right, footer_y + 6)], fill=accent_dark, width=2)

    footer_font = _load_label_font(24)
    draw.text((x_left + 8, footer_y + 22), "第      页", fill=accent_dark, font=footer_font)
    date_str = "年        月        日"
    db = draw.textbbox((0, 0), date_str, font=footer_font)
    draw.text((x_right - (db[2] - db[0]) - 8, footer_y + 22), date_str, fill=accent_dark, font=footer_font)

    return img


def _create_lined_paper(width: int, height: int, line_spacing: int = 95, top_margin: int = 240, bottom_margin: int = 140) -> Image.Image:
    """生成精致的笔记本横线纸"""
    img = Image.new("RGB", (width, height), (253, 253, 250))
    draw = ImageDraw.Draw(img)

    # 顶部双红线 (Header margin)
    draw.line([(80, top_margin - 30), (width - 80, top_margin - 30)], fill=(220, 100, 100), width=2)
    draw.line([(80, top_margin - 24), (width - 80, top_margin - 24)], fill=(220, 100, 100), width=1)

    # 左侧垂直红色装订线
    draw.line([(120, 60), (120, height - 60)], fill=(230, 120, 120), width=2)

    # 水平淡蓝线
    y = top_margin
    while y <= height - bottom_margin:
        draw.line([(120, y), (width - 80, y)], fill=(185, 205, 225), width=2)
        y += line_spacing

    return img


def _create_grid_paper(
    width: int,
    height: int,
    cell_size: int = 70,
    row_gap: int = 20,
    cols: int = 20,
    rows: int = 22,
    grid_top: int = 180,
) -> Image.Image:
    """生成简约绿色方格纸（精确 20×22 网格，与 recommended_margins 零漂移对齐）。"""
    img = Image.new("RGB", (width, height), (252, 254, 252))
    draw = ImageDraw.Draw(img)
    grid_color = (165, 208, 178)

    actual_left = (width - cols * cell_size) // 2  # (1654 - 1400) // 2 = 127
    row_pitch = cell_size + row_gap  # 90 px

    for r in range(rows):
        y1 = grid_top + r * row_pitch
        y2 = y1 + cell_size
        for c in range(cols):
            x1 = actual_left + c * cell_size
            x2 = x1 + cell_size
            draw.rectangle([x1, y1, x2, y2], outline=grid_color, width=1)

    return img


def list_papers() -> List[Dict[str, Any]]:
    """列出所有预设纸张和用户上传纸张"""
    result = list(PRESET_PAPERS.values())

    if os.path.exists(UPLOAD_PAPERS_DIR):
        for f in sorted(os.listdir(UPLOAD_PAPERS_DIR)):
            if f.lower().endswith((".png", ".jpg", ".jpeg", ".webp")):
                file_id = os.path.splitext(f)[0]
                p_path = os.path.join(UPLOAD_PAPERS_DIR, f)
                try:
                    with Image.open(p_path) as im:
                        w, h = im.size
                    result.append({
                        "id": file_id,
                        "name": f"自定义纸张 ({file_id[:8]})",
                        "desc": f"用户上传实拍底图 ({w}x{h})",
                        "width": w,
                        "height": h,
                        "type": "custom",
                        "recommended_margins": {"top": 120, "bottom": 120, "left": 120, "right": 120},
                        "recommended_line_spacing": 100,
                        "recommended_font_size": 70,
                        "recommended_word_spacing": 2,
                        "recommended_is_grid": False,
                    })
                except Exception:
                    continue

    return result


def save_custom_paper(file_bytes: bytes, ext: str = ".png") -> Dict[str, Any]:
    """保存用户上传的纸张底图"""
    file_id = str(uuid.uuid4())
    filename = f"{file_id}{ext}"
    save_path = os.path.join(UPLOAD_PAPERS_DIR, filename)

    with open(save_path, "wb") as f:
        f.write(file_bytes)

    with Image.open(save_path) as im:
        w, h = im.size

    return {
        "id": file_id,
        "name": f"自定义底图 ({file_id[:8]})",
        "width": w,
        "height": h,
        "type": "custom"
    }
