# coding: utf-8
import os
import sys

IS_FROZEN = getattr(sys, "frozen", False)
if IS_FROZEN and hasattr(sys, "_MEIPASS"):
    BASE_DIR = sys._MEIPASS
    DATA_DIR = os.path.join(
        os.path.expanduser("~"),
        "Library",
        "Application Support",
        "Handright Studio",
        "data",
    )
else:
    BASE_DIR = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    DATA_DIR = os.path.join(BASE_DIR, "data")

ASSETS_DIR = os.path.join(BASE_DIR, "assets")
FONTS_DIR = os.path.join(ASSETS_DIR, "fonts")
PAPERS_DIR = os.path.join(ASSETS_DIR, "papers")

UPLOAD_FONTS_DIR = os.path.join(DATA_DIR, "fonts")
UPLOAD_PAPERS_DIR = os.path.join(DATA_DIR, "papers")
if IS_FROZEN:
    EXPORTS_DIR = os.path.join(os.path.expanduser("~"), "Downloads", "Handright Studio")
else:
    EXPORTS_DIR = os.path.join(DATA_DIR, "exports")

# 确保必要目录存在
for d in [FONTS_DIR, PAPERS_DIR, UPLOAD_FONTS_DIR, UPLOAD_PAPERS_DIR, EXPORTS_DIR]:
    os.makedirs(d, exist_ok=True)

# 渲染与服务器配置
MAX_RENDER_WORKERS = int(os.getenv("MAX_RENDER_WORKERS", "2"))
PREVIEW_QUALITY = int(os.getenv("PREVIEW_QUALITY", "82"))
PREVIEW_MAX_WIDTH = int(os.getenv("PREVIEW_MAX_WIDTH", "1200"))
