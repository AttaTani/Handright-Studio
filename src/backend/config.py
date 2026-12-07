# coding: utf-8
import os
import sys

IS_FROZEN = getattr(sys, "frozen", False)


def _resolve_frozen_data_dir(platform_name: str = sys.platform) -> str:
    """Resolve the per-user writable data directory for frozen desktop builds."""
    if platform_name == "win32":
        base = os.environ.get("LOCALAPPDATA") or os.path.join(
            os.path.expanduser("~"), "AppData", "Local"
        )
        return os.path.join(base, "Handright Studio", "data")
    if platform_name == "darwin":
        return os.path.join(
            os.path.expanduser("~"),
            "Library",
            "Application Support",
            "Handright Studio",
            "data",
        )
    xdg_data = os.environ.get("XDG_DATA_HOME") or os.path.join(
        os.path.expanduser("~"), ".local", "share"
    )
    return os.path.join(xdg_data, "Handright Studio", "data")


if IS_FROZEN and hasattr(sys, "_MEIPASS"):
    BASE_DIR = sys._MEIPASS
    DATA_DIR = _resolve_frozen_data_dir()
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

# 确保必要的可写目录存在（冻结模式下不尝试写入 sys._MEIPASS 只读资源目录）
_dirs_to_create = (
    [UPLOAD_FONTS_DIR, UPLOAD_PAPERS_DIR, EXPORTS_DIR]
    if IS_FROZEN
    else [FONTS_DIR, PAPERS_DIR, UPLOAD_FONTS_DIR, UPLOAD_PAPERS_DIR, EXPORTS_DIR]
)
for d in _dirs_to_create:
    os.makedirs(d, exist_ok=True)

# 渲染与服务器配置
MAX_RENDER_WORKERS = int(os.getenv("MAX_RENDER_WORKERS", "2"))
PREVIEW_QUALITY = int(os.getenv("PREVIEW_QUALITY", "82"))
PREVIEW_MAX_WIDTH = int(os.getenv("PREVIEW_MAX_WIDTH", "1200"))
