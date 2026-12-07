# coding: utf-8
import io
import os
import pytest
from PIL import Image
from fastapi.testclient import TestClient

from src.backend.main import app
from src.backend.schemas.models import RenderRequest, SmudgeConfig, MarginConfig
from src.backend.core.paper import PRESET_PAPERS, get_paper_image, list_papers
from src.backend.core.font_mgr import list_fonts, get_font_instance
from src.backend.core.smudge import preprocess_text_for_smudge
from src.backend.core.engine import render_preview, render_full_document


SAMPLE_ESSAY = (
    "　　从明天起，做一个幸福的人。喂马、劈柴，周游世界。"
    "从明天起，关心粮食和蔬菜。我有一所房子，面朝大海，春暖花开。\n"
    "　　从明天起，和每一个亲人通信。告诉他们我的幸福，那幸福的闪电告诉我的。"
    "我将告诉每一个人，给每一条河每一座山取一个温暖的名字。"
)


def test_new_papers_present_and_renderable():
    papers = {p["id"]: p for p in list_papers()}
    for pid in ("composition_green", "composition_red", "letter_vintage", "official_letter"):
        assert pid in papers, f"Missing paper preset: {pid}"
        p = papers[pid]
        assert "recommended_margins" in p
        assert "recommended_line_spacing" in p
        assert "recommended_font_size" in p
        assert "recommended_word_spacing" in p
        assert "recommended_is_grid" in p

        img = get_paper_image(pid)
        assert isinstance(img, Image.Image)
        assert img.mode == "RGB"
        assert img.size == (p["width"], p["height"])

    assert papers["composition_green"]["recommended_is_grid"] is True
    assert papers["composition_red"]["recommended_is_grid"] is True
    assert papers["letter_vintage"]["recommended_is_grid"] is False
    assert papers["official_letter"]["recommended_is_grid"] is False


def test_all_bundled_fonts_registered_and_cover_chinese():
    fonts = list_fonts()
    ids = [f["id"] for f in fonts]
    expected_ids = [
        "bundled_yozai_regular",
        "bundled_chill_zhuo",
        "bundled_lxgw_wenkai_gb",
        "bundled_xiaolai_regular",
        "bundled_jason_handwriting_1",
        "bundled_yanshi_xiaxingkai",
        "bundled_yangrendong_zhushi",
        "bundled_muyao_suixin",
        "bundled_muyao_softbrush",
        "bundled_bole_huai",
    ]
    for fid in expected_ids:
        assert fid in ids, f"Missing bundled font: {fid}"

    test_chars = "春夏秋冬作文信笺手写模拟涂改测试面朝大海春暖花开愿你有一个灿烂的前程，。！？0123456789"
    for fid in expected_ids:
        font = get_font_instance(fid, size=56)
        notdef = bytes(font.getmask("\ufffe"))
        for ch in test_chars:
            mask = font.getmask(ch)
            assert mask.getbbox() is not None, f"Font {fid} missing bbox for char: {ch}"
            assert bytes(mask) != notdef, f"Font {fid} rendered .notdef box for char: {ch}"


def test_smudge_preprocess_manual_and_auto_preserves_original_text():
    raw = "我有一所~~房子~~小屋，面朝大海，春暖花开。愿你在尘世获得幸福，愿你有情人终成眷属。"
    cfg = SmudgeConfig(enabled=True, rate=0.12, style="mixed", manual_enabled=True)

    res1 = preprocess_text_for_smudge(raw, cfg, seed=12345)
    res2 = preprocess_text_for_smudge(raw, cfg, seed=12345)

    # 固定 seed 完全可复现
    assert res1.expanded_text == res2.expanded_text
    assert res1.smudge_count == res2.smudge_count
    assert "~~" not in res1.expanded_text

    # 手动标记的“房子”两字均带有 is_manual=True
    manual_chars = "".join(
        res1.expanded_text[i]
        for i, tag in sorted(res1.char_tags.items())
        if tag.is_manual
    )
    assert manual_chars == "房子"

    # 剔除自动插入的错字后，剩余文本与去掉 ~~ 的原文完全一致（正文一字不丢）
    kept_chars = "".join(
        ch
        for i, ch in enumerate(res1.expanded_text)
        if not (i in res1.char_tags and not res1.char_tags[i].is_manual)
    )
    assert kept_chars == raw.replace("~~", "")


@pytest.mark.parametrize("style", ["mixed", "slash", "scribble", "strikethrough", "whiteout"])
def test_all_smudge_styles_render_cleanly_on_grid_and_letter(style):
    for paper_id in ("composition_green", "letter_vintage"):
        cfg = PRESET_PAPERS[paper_id]
        req = RenderRequest(
            text="　　春暖花开，~~面朝大海~~心向远方。愿你有一个灿烂的前程，愿你在尘世获得幸福。",
            font_id="bundled_yozai_regular",
            font_size=cfg["recommended_font_size"],
            paper_id=paper_id,
            line_spacing=cfg["recommended_line_spacing"],
            word_spacing=cfg["recommended_word_spacing"],
            margins=MarginConfig(**cfg["recommended_margins"]),
            is_grid=cfg["recommended_is_grid"],
            smudge=SmudgeConfig(enabled=True, rate=0.08, style=style, manual_enabled=True, intensity=1.1),
            seed=42,
        )
        pages = render_full_document(req)
        assert len(pages) >= 1
        assert pages[0].size == (cfg["width"], cfg["height"])


def test_seed_reproducibility_between_preview_and_export():
    cfg = PRESET_PAPERS["composition_red"]
    req = RenderRequest(
        text=SAMPLE_ESSAY,
        font_id="bundled_yozai_regular",
        font_size=cfg["recommended_font_size"],
        paper_id="composition_red",
        line_spacing=cfg["recommended_line_spacing"],
        word_spacing=cfg["recommended_word_spacing"],
        margins=MarginConfig(**cfg["recommended_margins"]),
        is_grid=True,
        smudge=SmudgeConfig(enabled=True, rate=0.05, style="mixed"),
        seed=999,
    )
    pages_a = render_full_document(req)
    pages_b = render_full_document(req)
    assert len(pages_a) == len(pages_b)
    assert pages_a[0].tobytes() == pages_b[0].tobytes()


def test_fastapi_endpoints_end_to_end():
    client = TestClient(app)

    r_fonts = client.get("/api/fonts")
    assert r_fonts.status_code == 200
    assert any(f["id"] == "bundled_yozai_regular" for f in r_fonts.json())

    r_papers = client.get("/api/papers")
    assert r_papers.status_code == 200
    paper_ids = {p["id"] for p in r_papers.json()}
    assert {"composition_green", "composition_red", "letter_vintage", "official_letter"}.issubset(paper_ids)

    cfg = PRESET_PAPERS["official_letter"]
    payload = {
        "text": "　　亲爱的朋友：\n　　见字如晤，展信舒颜。这几天春风~~吹过~~拂过，一切安好。",
        "font_id": "bundled_yozai_regular",
        "font_size": cfg["recommended_font_size"],
        "paper_id": "official_letter",
        "fill": "#1a365d",
        "line_spacing": cfg["recommended_line_spacing"],
        "word_spacing": cfg["recommended_word_spacing"],
        "margins": cfg["recommended_margins"],
        "is_grid": False,
        "smudge": {
            "enabled": True,
            "rate": 0.05,
            "style": "mixed",
            "manual_enabled": True,
            "intensity": 1.0,
        },
        "seed": 2026,
        "page_index": 0,
    }

    r_prev = client.post("/api/render/preview", json=payload)
    assert r_prev.status_code == 200
    data = r_prev.json()
    assert data["image_data"].startswith("data:image/webp;base64,")
    assert data["smudge_count"] >= 1

    r_pdf = client.post("/api/export/pdf", json=payload)
    assert r_pdf.status_code == 200
    assert r_pdf.content.startswith(b"%PDF")


def test_frozen_data_dir_resolution_across_platforms(monkeypatch):
    from src.backend.config import _resolve_frozen_data_dir

    monkeypatch.setenv("LOCALAPPDATA", r"C:\Users\Tester\AppData\Local")
    win_dir = _resolve_frozen_data_dir("win32")
    assert win_dir.endswith(os.path.join("Handright Studio", "data"))
    assert "Tester" in win_dir

    mac_dir = _resolve_frozen_data_dir("darwin")
    assert os.path.join("Library", "Application Support", "Handright Studio", "data") in mac_dir

    monkeypatch.setenv("XDG_DATA_HOME", "/tmp/xdg_test")
    linux_dir = _resolve_frozen_data_dir("linux")
    assert linux_dir == os.path.join("/tmp/xdg_test", "Handright Studio", "data")
