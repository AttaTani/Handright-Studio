# coding: utf-8
import os
import uuid
import platform
from typing import List, Dict, Any, Optional, Tuple
from PIL import ImageFont
from src.backend.config import FONTS_DIR, UPLOAD_FONTS_DIR


# 内置高仿手写字体展示顺序与中文名称映射：(排序权重, 显示名称)
BUNDLED_FONT_CATALOG: Dict[str, Tuple[int, str]] = {
    "yozai_regular.ttf": (0, "悠哉自然手写体 (日常中性笔)"),
    "chill_zhuo.ttf": (1, "寒蝉手拙体 (朴实随手笔记)"),
    "lxgw_wenkai_gb.ttf": (2, "霞鹜文楷 GB (清秀硬笔楷书)"),
    "xiaolai_regular.ttf": (3, "小赖手写体 (温润圆珠笔)"),
    "jason_handwriting_1.ttf": (4, "清松手写体 1 号 (圆润日常)"),
    "yanshi_xiaxingkai.ttf": (5, "演示夏行楷 (潇洒钢笔行楷)"),
    "yangrendong_zhushi.ttf": (6, "杨任东竹石体 (干练硬笔行书)"),
    "muyao_suixin.ttf": (7, "沐瑶随心手写体 (灵动随笔)"),
    "muyao_softbrush.ttf": (8, "沐瑶软笔手写体 (文艺软笔)"),
    "bole_huai.ttf": (9, "伯乐国槐手写体 (官方原图同款)"),
}

DEFAULT_WINDOWS_FONTS = [
    {"id": "sys_simkai", "name": "楷体 (Kaiti)", "filename": "simkai.ttf", "path": r"C:\Windows\Fonts\simkai.ttf"},
    {"id": "sys_msyh", "name": "微软雅黑 (YaHei)", "filename": "msyh.ttc", "path": r"C:\Windows\Fonts\msyh.ttc"},
    {"id": "sys_simfang", "name": "仿宋 (FangSong)", "filename": "simfang.ttf", "path": r"C:\Windows\Fonts\simfang.ttf"},
    {"id": "sys_simsun", "name": "宋体 (SimSun)", "filename": "simsun.ttc", "path": r"C:\Windows\Fonts\simsun.ttc"},
]

DEFAULT_LINUX_FONTS = [
    {"id": "sys_wqy_microhei", "name": "文泉驿微米黑", "filename": "wqy-microhei.ttc", "path": "/usr/share/fonts/truetype/wqy/wqy-microhei.ttc"},
    {"id": "sys_wqy_zenhei", "name": "文泉驿正黑", "filename": "wqy-zenhei.ttc", "path": "/usr/share/fonts/truetype/wqy/wqy-zenhei.ttc"},
]


def list_fonts() -> List[Dict[str, Any]]:
    """列出当前所有可用字体"""
    fonts = []

    # 1. 扫描内嵌字体 assets/fonts
    if os.path.exists(FONTS_DIR):
        bundled_files = sorted(
            [f for f in os.listdir(FONTS_DIR) if f.lower().endswith((".ttf", ".otf", ".ttc"))],
            key=lambda name: (
                BUNDLED_FONT_CATALOG.get(name.lower(), (99, ""))[0],
                name.lower(),
            ),
        )
        for f in bundled_files:
            fid = f"bundled_{os.path.splitext(f)[0]}"
            if f.lower() in BUNDLED_FONT_CATALOG:
                display_name = BUNDLED_FONT_CATALOG[f.lower()][1]
            elif "simkai" in f.lower():
                display_name = "标准硬笔楷体 (Kaiti)"
            else:
                display_name = os.path.splitext(f)[0]
            fonts.append({
                "id": fid,
                "name": f"内置手写: {display_name}",
                "type": "bundled",
                "path": os.path.join(FONTS_DIR, f),
                "filename": f
            })

    # 2. 扫描用户自定义上传字体 data/fonts
    if os.path.exists(UPLOAD_FONTS_DIR):
        for f in sorted(os.listdir(UPLOAD_FONTS_DIR)):
            if f.lower().endswith((".ttf", ".otf", ".ttc")):
                fid = f"custom_{os.path.splitext(f)[0]}"
                fonts.append({
                    "id": fid,
                    "name": f"用户字体: {f}",
                    "type": "custom",
                    "path": os.path.join(UPLOAD_FONTS_DIR, f),
                    "filename": f
                })

    # 3. 扫描系统字体
    if platform.system() == "Windows":
        for sf in DEFAULT_WINDOWS_FONTS:
            if os.path.exists(sf["path"]):
                fonts.append({
                    "id": sf["id"],
                    "name": f"系统: {sf['name']}",
                    "type": "system",
                    "path": sf["path"],
                    "filename": sf["filename"]
                })
    else:
        for sf in DEFAULT_LINUX_FONTS:
            if os.path.exists(sf["path"]):
                fonts.append({
                    "id": sf["id"],
                    "name": f"系统: {sf['name']}",
                    "type": "system",
                    "path": sf["path"],
                    "filename": sf["filename"]
                })

    # 如果没有任何字体，尝试使用默认备用
    if not fonts:
        fonts.append({
            "id": "default",
            "name": "默认字体",
            "type": "default",
            "path": None,
            "filename": "default"
        })

    return fonts


def get_font_instance(font_id: str, size: int) -> ImageFont.FreeTypeFont:
    """根据 ID 获取 PIL ImageFont 实例"""
    fonts = list_fonts()
    target_path = None

    for item in fonts:
        if item["id"] == font_id:
            target_path = item.get("path")
            break

    # 找不到指定 ID 时，优先使用第一个可用路径
    if not target_path or not os.path.exists(target_path):
        for item in fonts:
            if item.get("path") and os.path.exists(item["path"]):
                target_path = item["path"]
                break

    if target_path and os.path.exists(target_path):
        try:
            return ImageFont.truetype(target_path, size=size)
        except Exception:
            pass

    # 极端 fallback
    return ImageFont.load_default()


def save_custom_font(file_bytes: bytes, filename: str) -> Dict[str, Any]:
    """保存用户上传的字体文件"""
    ext = os.path.splitext(filename)[1].lower()
    if ext not in [".ttf", ".otf", ".ttc"]:
        ext = ".ttf"

    file_id = f"font_{uuid.uuid4().hex[:8]}"
    save_filename = f"{file_id}_{filename}"
    save_path = os.path.join(UPLOAD_FONTS_DIR, save_filename)

    with open(save_path, "wb") as f:
        f.write(file_bytes)

    return {
        "id": f"custom_{os.path.splitext(save_filename)[0]}",
        "name": f"用户字体: {filename}",
        "type": "custom",
        "path": save_path,
        "filename": save_filename
    }
