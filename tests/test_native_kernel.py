# coding: utf-8
from multiprocessing import Pool
import PIL.Image
import pytest

from handright import Template, handwrite
from handright import _core
from handright._core import handwrite_with_boxes, is_native_kernel_enabled
from src.backend.core.font_mgr import get_font_instance
from src.backend.core.paper import get_paper_image


def _make_template(mode="RGB", size=(400, 300), color="white", fill=(20, 25, 35),
                   sigma_x=2.0, sigma_y=2.0, sigma_theta=0.06):
    font = get_font_instance("yozai_regular", size=36)
    return Template(
        background=PIL.Image.new(mode=mode, size=size, color=color),
        font=font,
        line_spacing=52,
        fill=fill,
        left_margin=24,
        top_margin=24,
        right_margin=24,
        bottom_margin=24,
        word_spacing=2,
        perturb_x_sigma=sigma_x,
        perturb_y_sigma=sigma_y,
        perturb_theta_sigma=sigma_theta,
    )


def test_native_kernel_is_loaded():
    assert is_native_kernel_enabled() is True


def test_zero_perturbation_matches_python_pixel_for_pixel():
    """With zero sigmas, Rust native kernel and pure Python fallback must match pixel-for-pixel."""
    text = "春风吹过江南古镇，青石板路上泛着微光。\n测试换行与多页排版效果。" * 4
    tpl = _make_template(sigma_x=0.0, sigma_y=0.0, sigma_theta=0.0)

    native_pages = list(handwrite(text, tpl, seed=123))

    saved_kernel = _core._native_kernel
    try:
        _core._native_kernel = None
        py_pages = list(handwrite(text, tpl, seed=123))
    finally:
        _core._native_kernel = saved_kernel

    assert len(native_pages) == len(py_pages) >= 2
    for img_native, img_py in zip(native_pages, py_pages):
        assert img_native.tobytes() == img_py.tobytes()


def test_batch_rayon_matches_single_and_multiprocessing():
    """Multi-page Rayon batch, single-page loop, and multiprocessing Pool.map must produce identical pixels."""
    text = "手写模拟器并发一致性校验，确保不同执行路径在同一种子下完全一致。" * 8
    tpl = _make_template()

    # Multi-page Rayon batch (default map)
    batch_imgs = list(handwrite(text, tpl, seed="batch-seed"))
    assert len(batch_imgs) >= 2

    # Force single-page sequential path via custom mapper
    seq_imgs = list(handwrite(text, tpl, seed="batch-seed", mapper=lambda fn, it: [fn(x) for x in it]))
    assert len(batch_imgs) == len(seq_imgs)
    for a, b in zip(batch_imgs, seq_imgs):
        assert a.tobytes() == b.tobytes()

    # Multiprocessing Pool.map path
    with Pool(2) as pool:
        mp_imgs = list(handwrite(text, tpl, seed="batch-seed", mapper=pool.map))
    for a, b in zip(batch_imgs, mp_imgs):
        assert a.tobytes() == b.tobytes()


def test_handwrite_with_boxes_uses_batch_and_is_deterministic():
    text = "第一段测试文字。\n第二段测试文字，包含足够字符跨越两页。" * 6
    tpl = _make_template()

    res1 = handwrite_with_boxes(text, tpl, seed=777)
    res2 = handwrite_with_boxes(text, tpl, seed=777)
    assert len(res1) == len(res2) >= 2
    for (img1, boxes1), (img2, boxes2) in zip(res1, res2):
        assert img1.tobytes() == img2.tobytes()
        assert boxes1 == boxes2


def test_all_color_modes_native_parity():
    text = "色彩模式测试 RGB RGBA L 1"
    tpl_rgb = _make_template(mode="RGB", color="white", fill=(255, 0, 0))
    tpl_rgba = _make_template(mode="RGBA", color="white", fill=(255, 0, 0, 0))
    tpl_l = _make_template(mode="L", color=255, fill=0)
    tpl_1 = _make_template(mode="1", color=1, fill=0)

    rgb_img = next(handwrite(text, tpl_rgb, seed=99))
    rgba_img = next(handwrite(text, tpl_rgba, seed=99))
    l_img = next(handwrite(text, tpl_l, seed=99))
    one_img = next(handwrite(text, tpl_1, seed=99))

    assert rgb_img.tobytes() == rgba_img.convert("RGB").tobytes()
    assert l_img.convert("1").tobytes() == one_img.tobytes()


def test_python_fallback_still_works():
    text = "验证纯 Python 回退路径正常。"
    tpl = _make_template()
    saved_kernel = _core._native_kernel
    try:
        _core._native_kernel = None
        assert is_native_kernel_enabled() is False
        pages = list(handwrite(text, tpl, seed=1))
        assert len(pages) == 1
    finally:
        _core._native_kernel = saved_kernel
    assert is_native_kernel_enabled() is True


def test_high_res_composition_paper_native():
    bg = get_paper_image("composition_green")
    font = get_font_instance("yozai_regular", size=44)
    tpl = Template(
        background=bg,
        font=font,
        line_spacing=90,
        fill=(28, 32, 42),
        left_margin=138,
        top_margin=216,
        right_margin=120,
        bottom_margin=160,
        word_spacing=26,
    )
    pages = list(handwrite("高分辨率作文纸测试。" * 25, tpl, seed=2026))
    assert len(pages) >= 1
    assert pages[0].size == bg.size
