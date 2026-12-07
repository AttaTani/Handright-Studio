# coding: utf-8
from typing import Optional, List, Dict, Any, Union
from pydantic import BaseModel, Field


class MarginConfig(BaseModel):
    top: int = 120
    bottom: int = 120
    left: int = 120
    right: int = 120


class PerturbationConfig(BaseModel):
    font_size_sigma: float = Field(default=2.0, description="字号随机抖动")
    line_spacing_sigma: float = Field(default=2.0, description="行距随机抖动")
    word_spacing_sigma: float = Field(default=2.5, description="字间距随机抖动")
    perturb_x_sigma: float = Field(default=1.5, description="笔画横向扰动")
    perturb_y_sigma: float = Field(default=1.5, description="笔画纵向扰动")
    perturb_theta_sigma: float = Field(default=0.05, description="笔画旋转角度扰动")


class SmudgeConfig(BaseModel):
    enabled: bool = Field(default=False, description="是否开启自动随机模仿涂改")
    rate: float = Field(default=0.02, ge=0.0, le=0.15, description="自动随机涂改概率(每字)")
    style: str = Field(
        default="mixed",
        description="涂改样式: mixed | slash | scribble | strikethrough | whiteout",
    )
    manual_enabled: bool = Field(default=True, description="是否解析手动 ~~错字~~ 涂改标记")
    intensity: float = Field(default=1.0, ge=0.5, le=1.8, description="涂改笔迹粗细与力度系数")


class RenderRequest(BaseModel):
    text: str = Field(default="从明天起，做一个幸福的人。\n喂马、劈柴，周游世界。", description="待书写的原始文本")
    font_id: str = Field(default="bundled_yozai_regular", description="字体ID")
    font_size: int = Field(default=56, description="字体基准大小(px)")
    paper_id: str = Field(default="composition_green", description="纸张背景ID")
    fill: str = Field(default="#111111", description="墨水颜色 Hex (如 #000000)")
    line_spacing: int = Field(default=94, description="行间距(px)")
    word_spacing: int = Field(default=14, description="字间距(px)")
    margins: MarginConfig = Field(default_factory=MarginConfig)
    jitter: PerturbationConfig = Field(default_factory=PerturbationConfig)
    smudge: SmudgeConfig = Field(default_factory=SmudgeConfig)
    seed: Optional[int] = Field(default=None, description="随机种子(固定可复现)")
    page_index: int = Field(default=0, description="当前预览的页码(从0开始)")
    is_grid: bool = Field(default=False, description="是否开启作文稿纸方格模式")


class FormatTextRequest(BaseModel):
    text: str
    auto_indent: bool = True
    remove_extra_blank_lines: bool = True
    clean_spaces: bool = False
