# coding: utf-8
from dataclasses import dataclass
import math
import random
import re
from typing import Dict, List, Optional, Tuple
from PIL import Image, ImageDraw

from src.backend.schemas.models import SmudgeConfig


# 高频简体中文形近/同音易错字对照表（用于模拟真实手写“提笔写错→涂掉→重写”）
CONFUSABLE_CHARS: Dict[str, str] = {
    "的": "得地",
    "得": "的地",
    "地": "的得",
    "在": "再",
    "再": "在",
    "做": "作坐",
    "作": "做坐",
    "坐": "座做",
    "座": "坐",
    "像": "象向",
    "象": "像",
    "已": "己以",
    "己": "已",
    "以": "已",
    "未": "末",
    "末": "未",
    "买": "卖",
    "卖": "买",
    "辨": "辩瓣",
    "辩": "辨",
    "蓝": "篮",
    "篮": "蓝",
    "练": "炼",
    "炼": "练",
    "候": "侯",
    "晴": "睛清",
    "睛": "晴",
    "清": "情青晴",
    "情": "清请",
    "请": "情清",
    "拔": "拨",
    "拨": "拔",
    "历": "厉",
    "厉": "历",
    "即": "既",
    "既": "即",
    "竟": "竞",
    "竞": "竟",
    "须": "需",
    "需": "须",
    "带": "戴代",
    "戴": "带",
    "代": "带待",
    "待": "代",
    "那": "哪",
    "哪": "那",
    "度": "渡",
    "渡": "度",
    "刻": "克",
    "克": "刻",
    "密": "蜜",
    "蜜": "密",
    "记": "纪计",
    "纪": "记",
    "计": "记",
    "形": "型行",
    "型": "形",
    "行": "形",
    "采": "彩",
    "彩": "采",
    "幅": "副",
    "副": "幅",
    "常": "长",
    "长": "常",
    "进": "近尽",
    "近": "进",
    "尽": "进",
    "因": "应",
    "应": "因",
    "生": "声升",
    "声": "生",
    "明": "名",
    "名": "明",
    "想": "向相",
    "向": "想相",
    "相": "想向",
    "看": "着",
    "着": "看",
    "大": "太天",
    "太": "大",
    "天": "夫大",
    "人": "入八",
    "入": "人",
    "日": "目白",
    "目": "日",
    "王": "玉主",
    "玉": "王",
    "主": "王住",
    "住": "注主",
    "注": "住",
    "土": "士",
    "士": "土",
    "木": "本禾",
    "本": "木",
    "水": "永",
    "永": "水",
    "今": "令",
    "令": "今",
    "问": "间门",
    "间": "问门",
    "门": "问间",
    "开": "升并",
    "关": "美天",
    "心": "必",
    "必": "心",
    "爱": "受",
    "受": "爱",
    "和": "合何",
    "合": "和",
    "何": "和",
    "有": "友又",
    "友": "有",
    "又": "有",
    "没": "设",
    "设": "没",
    "说": "话脱",
    "话": "说活",
    "活": "话",
    "道": "到",
    "到": "道倒",
    "倒": "到",
    "时": "对村",
    "对": "时",
    "会": "全",
    "全": "会金",
    "年": "午牛",
    "风": "凤",
    "花": "华化",
    "华": "花",
    "春": "看",
    "海": "每梅",
    "每": "海",
    "幸": "辛",
    "辛": "幸",
    "福": "幅副",
    "世": "甘",
    "界": "介",
    "粮": "良浪",
    "食": "良",
    "房": "防放",
    "放": "房",
    "子": "了字",
    "了": "子",
    "字": "子",
    "温": "湿",
    "暖": "缓",
    "河": "何可",
    "山": "出",
    "出": "山",
    "祝": "视",
    "愿": "原",
    "原": "愿",
    "前": "剪",
    "程": "称成",
    "成": "城诚",
    "城": "成",
    "终": "冬",
    "亲": "新",
    "新": "亲",
    "信": "言",
    "言": "信",
    "告": "靠",
    "诉": "折拆",
    "闪": "间",
    "电": "由田",
    "由": "电田",
    "田": "由电",
    "给": "经结",
    "经": "给轻",
    "结": "给洁",
    "一": "二",
    "二": "三",
    "三": "二",
    "不": "下木",
    "下": "不",
    "上": "止正",
    "正": "止上",
    "中": "申冲",
    "国": "园圆",
    "家": "象",
    "学": "觉字",
    "觉": "学",
    "发": "友",
    "现": "观",
    "观": "现",
    "实": "买头",
    "头": "实买",
    "意": "音童",
    "思": "恩",
    "情": "请清",
    "感": "盛",
    "快": "决块",
    "决": "快",
    "慢": "漫",
    "高": "亮",
    "亮": "高",
    "真": "直具",
    "直": "真",
    "好": "如",
    "如": "好知",
    "知": "如和",
    "多": "夕",
    "少": "小",
    "小": "少",
    "来": "米夹",
    "去": "云丢",
    "走": "足",
    "跑": "抱泡",
    "写": "与",
    "与": "写",
    "读": "续卖",
    "书": "画",
    "画": "书",
    "画": "田",
    "听": "近所",
    "所": "听",
    "但": "担",
    "而": "面",
    "面": "而",
    "自": "目白",
    "白": "自百",
    "百": "白",
    "然": "燃",
    "后": "石",
    "从": "众丛",
    "过": "寸",
    "还": "环怀",
    "要": "耍",
    "能": "熊",
    "可": "何司",
    "以": "似已",
    "为": "办",
    "办": "为",
    "无": "天元",
    "气": "汽",
    "光": "先",
    "先": "光失",
    "失": "先夫",
    "月": "用目",
    "用": "月甩",
    "星": "量",
    "夜": "液",
    "梦": "林",
    "路": "露",
    "远": "运近",
    "运": "远",
    "方": "万放",
    "万": "方",
    "力": "刀办",
    "动": "运助",
    "体": "休",
    "休": "体",
    "理": "里埋",
    "里": "理重",
    "重": "里童",
    "特": "持待",
    "别": "另",
    "样": "洋详",
    "种": "钟冲",
    "分": "份公",
    "公": "分",
    "定": "走宝",
    "安": "按",
    "静": "净",
    "净": "静",
    "美": "养",
    "丽": "历",
    "希": "布",
    "望": "忘",
    "忘": "望忙",
    "忙": "忘",
    "记": "纪",
    "忆": "亿艺",
    "回": "因困",
    "因": "回困",
    "始": "抬",
    "末": "未",
    "最": "取",
    "初": "补",
    "步": "少",
    "变": "弯恋",
    "化": "花华",
    "话": "活说",
    "语": "悟",
    "文": "丈义",
    "章": "草",
    "段": "假",
    "句": "旬包",
    "题": "提",
    "提": "题",
    "问": "间",
    "答": "合",
    "试": "式",
    "式": "试",
    "考": "老",
    "老": "考者",
    "师": "帅",
    "同": "向司",
    "班": "斑",
    "级": "极及",
    "极": "级及",
    "及": "极级",
}

_MANUAL_PATTERN = re.compile(r"~~([^~\n]+)~~")


@dataclass
class CharSmudgeTag:
    group_id: int
    is_manual: bool


@dataclass
class SmudgePrepResult:
    expanded_text: str
    char_tags: Dict[int, CharSmudgeTag]
    smudge_count: int


def _is_cjk(ch: str) -> bool:
    return "\u4e00" <= ch <= "\u9fff"


def _normalize_newlines(text: str) -> str:
    return text.replace("\r\n", "\n").replace("\r", "\n")


def _pick_auto_wrong_char(
    segment: str,
    local_idx: int,
    rng: random.Random,
) -> str:
    """为自动涂改挑选一个逼真的“错字”（抢写后续字 / 形近同音字 / 写歪重写同字）。"""
    ch = segment[local_idx]
    roll = rng.random()

    # 策略 1 (40%): 抢写了后面 1~2 位的不同汉字（模拟抄写串行/跳字）
    if roll < 0.40:
        lookahead_candidates: List[str] = []
        for offset in (1, 2, 3):
            j = local_idx + offset
            if j < len(segment):
                cand = segment[j]
                if _is_cjk(cand) and cand != ch:
                    lookahead_candidates.append(cand)
        if lookahead_candidates:
            return lookahead_candidates[0] if rng.random() < 0.72 else rng.choice(lookahead_candidates)

    # 策略 2 (35%): 高频形近/同音错别字替换
    if roll < 0.75:
        confusables = CONFUSABLE_CHARS.get(ch)
        if confusables:
            return rng.choice(confusables)

    # 策略 3 (25% 或兜底): 写歪后涂掉重写同一个字
    return ch


def preprocess_text_for_smudge(
    text: str,
    cfg: SmudgeConfig,
    seed: Optional[int] = None,
) -> SmudgePrepResult:
    """解析手动 ~~错字~~ 标记并按配置自动插入模拟错字。

    返回的 expanded_text 已规范化为 `\\n` 换行，char_tags 的 key 与
    handright._core._draw_page 中的字符索引严格 1:1 对应。
    """
    norm_text = _normalize_newlines(text)

    has_manual = cfg.manual_enabled and ("~~" in norm_text)
    has_auto = cfg.enabled and (cfg.rate > 0.0)

    if not has_manual and not has_auto:
        return SmudgePrepResult(expanded_text=norm_text, char_tags={}, smudge_count=0)

    # 1. 将文本切分为 (content, is_manual_span) 片段
    segments: List[Tuple[str, bool]] = []
    if has_manual:
        last_end = 0
        for m in _MANUAL_PATTERN.finditer(norm_text):
            if m.start() > last_end:
                segments.append((norm_text[last_end:m.start()], False))
            segments.append((m.group(1), True))
            last_end = m.end()
        if last_end < len(norm_text):
            segments.append((norm_text[last_end:], False))
    else:
        segments.append((norm_text, False))

    # 2. 构建扩展文本与字符涂改标注
    rng = random.Random(f"handright_smudge_prep_{seed}" if seed is not None else None)
    out_chars: List[str] = []
    char_tags: Dict[int, CharSmudgeTag] = {}
    group_id = 0
    cooldown = 0  # 防止自动涂改连续扎堆出现

    for seg_text, is_manual in segments:
        if is_manual:
            group_id += 1
            for ch in seg_text:
                idx = len(out_chars)
                out_chars.append(ch)
                if not ch.isspace():
                    char_tags[idx] = CharSmudgeTag(group_id=group_id, is_manual=True)
            cooldown = max(cooldown, 5)
        else:
            for i, ch in enumerate(seg_text):
                if has_auto and _is_cjk(ch):
                    if cooldown > 0:
                        cooldown -= 1
                    elif rng.random() < cfg.rate:
                        wrong_ch = _pick_auto_wrong_char(seg_text, i, rng)
                        group_id += 1
                        wrong_idx = len(out_chars)
                        out_chars.append(wrong_ch)
                        char_tags[wrong_idx] = CharSmudgeTag(group_id=group_id, is_manual=False)
                        cooldown = rng.randint(5, 9)
                out_chars.append(ch)

    return SmudgePrepResult(
        expanded_text="".join(out_chars),
        char_tags=char_tags,
        smudge_count=group_id,
    )


def _sample_quad_bezier(
    p0: Tuple[float, float],
    p1: Tuple[float, float],
    p2: Tuple[float, float],
    steps: int,
    rng: random.Random,
    jitter: float = 0.0,
) -> List[Tuple[float, float]]:
    pts: List[Tuple[float, float]] = []
    for s in range(steps + 1):
        t = s / steps
        inv = 1.0 - t
        x = inv * inv * p0[0] + 2 * inv * t * p1[0] + t * t * p2[0]
        y = inv * inv * p0[1] + 2 * inv * t * p1[1] + t * t * p2[1]
        if jitter > 0.0 and 0 < s < steps:
            x += rng.gauss(0.0, jitter)
            y += rng.gauss(0.0, jitter)
        pts.append((x, y))
    return pts


def _draw_hand_stroke(
    draw: ImageDraw.ImageDraw,
    points: List[Tuple[float, float]],
    rgba: Tuple[int, int, int, int],
    width: float,
) -> None:
    """绘制带圆润笔端与自然接头的连续手写线条（用于 2x 超采样图层）。"""
    if len(points) < 2:
        return
    w_int = max(2, int(round(width)))
    r = w_int / 2.0
    draw.line(points, fill=rgba, width=w_int, joint="curve")
    # 起笔与收笔微圆端，避免生硬方头
    for px, py in (points[0], points[-1]):
        draw.ellipse([px - r, py - r, px + r, py + r], fill=rgba)


def _draw_slash_smudge(
    draw: ImageDraw.ImageDraw,
    bx1: float,
    by1: float,
    bx2: float,
    by2: float,
    fill_rgb: Tuple[int, int, int],
    stroke_w: float,
    rng: random.Random,
) -> None:
    """样式 1：随手斜划 / 双斜杠（模拟中性笔干脆划掉错字）。"""
    bw = bx2 - bx1
    bh = by2 - by1
    is_single_like = bw <= bh * 1.45

    if is_single_like:
        # 单字：75% 平行双斜线（右上→左下），25% 轻交叉斜划
        num_strokes = 2 if rng.random() < 0.78 else 3
        cross_second = (num_strokes == 2 and rng.random() < 0.25)
        for k in range(num_strokes):
            alpha = rng.randint(212, 244)
            rgba = (*fill_rgb, alpha)
            ext_x = bw * rng.uniform(0.08, 0.20)
            ext_y = bh * rng.uniform(0.08, 0.20)
            if cross_second and k == 1:
                p0 = (bx1 - ext_x * 0.6, by1 - ext_y * 0.5)
                p2 = (bx2 + ext_x * 0.6, by2 + ext_y * 0.5)
            else:
                shift = (k - (num_strokes - 1) / 2.0) * (bw * rng.uniform(0.22, 0.30))
                p0 = (bx2 + ext_x * 0.5 + shift * 0.5, by1 - ext_y + rng.uniform(-bh * 0.06, bh * 0.06))
                p2 = (bx1 - ext_x * 0.5 + shift * 0.5, by2 + ext_y + rng.uniform(-bh * 0.06, bh * 0.06))
            mid = (
                (p0[0] + p2[0]) * 0.5 + rng.uniform(-bw * 0.10, bw * 0.10),
                (p0[1] + p2[1]) * 0.5 + rng.uniform(-bh * 0.10, bh * 0.10),
            )
            pts = _sample_quad_bezier(p0, mid, p2, steps=14, rng=rng, jitter=stroke_w * 0.18)
            _draw_hand_stroke(draw, pts, rgba, stroke_w * rng.uniform(0.92, 1.12))
    else:
        # 多字词组：连续斜划覆盖整个词宽
        count = max(3, min(10, int(round(bw / (bh * 0.55))) + 1))
        step_x = bw / count
        for k in range(count):
            cx = bx1 + (k + 0.5) * step_x
            alpha = rng.randint(208, 240)
            rgba = (*fill_rgb, alpha)
            p0 = (cx + bh * rng.uniform(0.22, 0.36), by1 - bh * rng.uniform(0.08, 0.18))
            p2 = (cx - bh * rng.uniform(0.22, 0.36), by2 + bh * rng.uniform(0.08, 0.18))
            mid = (
                (p0[0] + p2[0]) * 0.5 + rng.uniform(-bh * 0.08, bh * 0.08),
                (p0[1] + p2[1]) * 0.5 + rng.uniform(-bh * 0.06, bh * 0.06),
            )
            pts = _sample_quad_bezier(p0, mid, p2, steps=12, rng=rng, jitter=stroke_w * 0.16)
            _draw_hand_stroke(draw, pts, rgba, stroke_w * rng.uniform(0.9, 1.1))


def _draw_scribble_smudge(
    draw: ImageDraw.ImageDraw,
    bx1: float,
    by1: float,
    bx2: float,
    by2: float,
    fill_rgb: Tuple[int, int, int],
    stroke_w: float,
    rng: random.Random,
) -> None:
    """样式 2：来回乱线涂抹（连续斜向往返涂抹笔迹，高拟真手写急涂感）。"""
    bw = bx2 - bx1
    bh = by2 - by1
    pad_x = bh * rng.uniform(0.06, 0.14)
    pad_y = bh * rng.uniform(0.02, 0.08)
    x_min, x_max = bx1 - pad_x, bx2 + pad_x
    y_min, y_max = by1 + pad_y, by2 - pad_y
    if y_max <= y_min + bh * 0.35:
        y_min, y_max = by1, by2
    span_w = x_max - x_min
    span_h = y_max - y_min

    # 统一采用贴近真人手腕动作的斜向往返连环涂抹，避免生硬的纵向尖角锯齿
    if bw <= bh * 1.45:
        sweeps = rng.randint(6, 8)
        anchors: List[Tuple[float, float]] = []
        for i in range(sweeps):
            t = i / max(1, sweeps - 1)
            px = (x_min if i % 2 == 0 else x_max) + rng.uniform(-bh * 0.10, bh * 0.10)
            # 略带斜向推进：左右端点高度错开，更像手腕斜着快速划掉
            slant_y = -bh * 0.10 if i % 2 == 0 else bh * 0.10
            py = y_min + t * span_h + slant_y + rng.uniform(-bh * 0.07, bh * 0.07)
            anchors.append((px, py))
    else:
        # 多字词组：横向往返 3~4 趟斜向波浪涂抹，柔和自然覆盖整词
        passes = rng.randint(3, 4)
        anchors = []
        for p in range(passes):
            y_base = y_min + (p + 0.5) / passes * span_h
            going_right = (p % 2 == 0)
            sub_steps = max(4, min(12, int(round(span_w / (bh * 0.55))) + 1))
            for s in range(sub_steps):
                u = s / max(1, sub_steps - 1)
                if not going_right:
                    u = 1.0 - u
                px = x_min + u * span_w + rng.uniform(-bh * 0.06, bh * 0.06)
                wave = (1 if (s % 2 == 0) else -1) * span_h * rng.uniform(0.18, 0.28)
                py = y_base + wave + rng.uniform(-bh * 0.05, bh * 0.05)
                anchors.append((px, py))

    # 用分段二次贝塞尔把折点柔化为自然的手腕折返弧线
    full_path: List[Tuple[float, float]] = []
    for i in range(len(anchors) - 1):
        a = anchors[i]
        b = anchors[i + 1]
        ctrl = (
            (a[0] + b[0]) * 0.5 + rng.uniform(-bh * 0.08, bh * 0.08),
            (a[1] + b[1]) * 0.5 + rng.uniform(-bh * 0.09, bh * 0.09),
        )
        seg_pts = _sample_quad_bezier(a, ctrl, b, steps=10, rng=rng, jitter=stroke_w * 0.15)
        if full_path:
            full_path.extend(seg_pts[1:])
        else:
            full_path.extend(seg_pts)

    alpha = rng.randint(208, 238)
    _draw_hand_stroke(draw, full_path, (*fill_rgb, alpha), stroke_w * rng.uniform(0.95, 1.15))

    # 45% 概率补一笔轻斜回勾，增强涂抹叠墨层次
    if rng.random() < 0.45:
        p0 = (x_min + span_w * rng.uniform(0.05, 0.18), y_max - span_h * rng.uniform(0.15, 0.30))
        p2 = (x_max - span_w * rng.uniform(0.05, 0.18), y_min + span_h * rng.uniform(0.15, 0.30))
        mid = ((p0[0] + p2[0]) * 0.5, (p0[1] + p2[1]) * 0.5 + rng.uniform(-bh * 0.10, bh * 0.10))
        extra = _sample_quad_bezier(p0, mid, p2, steps=12, rng=rng, jitter=stroke_w * 0.14)
        _draw_hand_stroke(draw, extra, (*fill_rgb, rng.randint(185, 218)), stroke_w * 0.88)


def _draw_strikethrough_smudge(
    draw: ImageDraw.ImageDraw,
    bx1: float,
    by1: float,
    bx2: float,
    by2: float,
    fill_rgb: Tuple[int, int, int],
    stroke_w: float,
    rng: random.Random,
) -> None:
    """样式 3：手写双横删除线（工整作业/考试常见规范删改风格）。"""
    bw = bx2 - bx1
    bh = by2 - by1
    mid_y = (by1 + by2) * 0.5
    ext = max(bh * 0.14, min(bh * 0.28, bw * 0.14))

    offsets = (-bh * rng.uniform(0.11, 0.18), bh * rng.uniform(0.10, 0.17))
    for dy in offsets:
        tilt = rng.uniform(-bh * 0.08, bh * 0.06)
        p0 = (bx1 - ext * rng.uniform(0.85, 1.15), mid_y + dy - tilt)
        p2 = (bx2 + ext * rng.uniform(0.85, 1.15), mid_y + dy + tilt)
        ctrl = (
            (p0[0] + p2[0]) * 0.5 + rng.uniform(-bh * 0.08, bh * 0.08),
            (p0[1] + p2[1]) * 0.5 + rng.uniform(-bh * 0.07, bh * 0.07),
        )
        steps = max(12, min(28, int(bw / (bh * 0.25)) + 10))
        pts = _sample_quad_bezier(p0, ctrl, p2, steps=steps, rng=rng, jitter=stroke_w * 0.15)
        alpha = rng.randint(215, 245)
        _draw_hand_stroke(draw, pts, (*fill_rgb, alpha), stroke_w * rng.uniform(0.9, 1.08))


def _draw_whiteout_smudge(
    draw: ImageDraw.ImageDraw,
    bx1: float,
    by1: float,
    bx2: float,
    by2: float,
    rng: random.Random,
    scale: int = 2,
) -> None:
    """样式 4：修正带 / 涂改液白条遮盖（微倾斜不规则边缘 + 立体厚度浅影）。"""
    bh = by2 - by1
    # 偶发让错字顶部/底部露出极细一点笔画边缘，大幅提高真实感
    peek_top = bh * rng.uniform(0.02, 0.08) if rng.random() < 0.35 else -bh * rng.uniform(0.06, 0.12)
    peek_bot = -bh * rng.uniform(0.05, 0.12)
    pad_l = bh * rng.uniform(0.08, 0.16)
    pad_r = bh * rng.uniform(0.08, 0.16)

    x1 = bx1 - pad_l
    x2 = bx2 + pad_r
    y1 = by1 + peek_top
    y2 = by2 - peek_bot
    cx = (x1 + x2) * 0.5
    cy = (y1 + y2) * 0.5

    angle = math.radians(rng.uniform(-2.0, 2.0))
    cos_a, sin_a = math.cos(angle), math.sin(angle)

    def rot(px: float, py: float) -> Tuple[float, float]:
        dx, dy = px - cx, py - cy
        return (cx + dx * cos_a - dy * sin_a, cy + dx * sin_a + dy * cos_a)

    # 沿上下边缘采样轻微不规则点，模拟真实修正带撕断/拉带轮廓
    segs = max(6, int((x2 - x1) / (bh * 0.35)))
    top_pts: List[Tuple[float, float]] = []
    bot_pts: List[Tuple[float, float]] = []
    for i in range(segs + 1):
        t = i / segs
        px = x1 + t * (x2 - x1)
        top_pts.append(rot(px, y1 + rng.uniform(-1.4 * scale, 1.4 * scale)))
        bot_pts.append(rot(px, y2 + rng.uniform(-1.4 * scale, 1.4 * scale)))
    poly = top_pts + list(reversed(bot_pts))

    # 极浅底边厚度阴影（体现修正带覆膜厚度）
    shadow_offset = 1.6 * scale
    shadow_poly = [(x + shadow_offset * 0.6, y + shadow_offset) for x, y in poly]
    draw.polygon(shadow_poly, fill=(170, 174, 180, 90))

    # 修正带本体（冷白高遮盖度，与暖纸/白纸形成逼真材质反差）
    tape_rgb = (rng.randint(246, 251), rng.randint(247, 252), rng.randint(249, 254))
    draw.polygon(poly, fill=(*tape_rgb, 254), outline=(210, 214, 220, 175))

    # 表面微弱拉带压痕纹理
    mid_y_1 = y1 + (y2 - y1) * 0.32
    mid_y_2 = y1 + (y2 - y1) * 0.68
    draw.line([rot(x1 + 3 * scale, mid_y_1), rot(x2 - 3 * scale, mid_y_1)], fill=(255, 255, 255, 110), width=max(1, scale))
    draw.line([rot(x1 + 3 * scale, mid_y_2), rot(x2 - 3 * scale, mid_y_2)], fill=(232, 235, 240, 85), width=max(1, scale))


def _resolve_style(style: str, rng: random.Random) -> str:
    if style in ("slash", "scribble", "strikethrough", "whiteout"):
        return style
    # mixed 默认自然混合：以同色墨水笔迹为主
    r = rng.random()
    if r < 0.45:
        return "slash"
    if r < 0.80:
        return "scribble"
    return "strikethrough"


def apply_smudges_to_page(
    image: Image.Image,
    page_boxes: List[Tuple[int, int, int, int, int, int]],
    char_tags: Dict[int, CharSmudgeTag],
    fill_rgb: Tuple[int, int, int],
    cfg: SmudgeConfig,
    font_size: int,
    rng: random.Random,
    is_grid: bool = False,
) -> Image.Image:
    """将本页所有涂改痕迹以 2x 超采样抗锯齿叠加到页面图像上。"""
    if not char_tags or not page_boxes:
        return image

    # 聚合本页被标记涂改的字符包围盒
    # - 同一手动词组在同一行时，流式模式下合并成连贯涂改区间；格子模式下若跨格超过 1 格也允许连贯划掉
    grouped: Dict[Tuple[int, int], List[Tuple[int, int, int, int]]] = {}
    for char_idx, x1, y1, x2, y2, line_idx in page_boxes:
        tag = char_tags.get(char_idx)
        if tag is None:
            continue
        # 避免极窄/极扁字符（如“一”“丨”）导致涂改框过扁
        cx = (x1 + x2) * 0.5
        cy = (y1 + y2) * 0.5
        min_w = max(14.0, font_size * 0.52)
        min_h = max(14.0, font_size * 0.58)
        bw = max(float(x2 - x1), min_w)
        bh = max(float(y2 - y1), min_h)
        nx1 = int(round(cx - bw * 0.5))
        ny1 = int(round(cy - bh * 0.5))
        nx2 = int(round(cx + bw * 0.5))
        ny2 = int(round(cy + bh * 0.5))

        key = (tag.group_id, line_idx)
        grouped.setdefault(key, []).append((nx1, ny1, nx2, ny2))

    if not grouped:
        return image

    canvas = image.convert("RGBA")
    img_w, img_h = canvas.size
    scale = 2

    for key in sorted(grouped.keys()):
        boxes = grouped[key]
        gx1 = min(b[0] for b in boxes)
        gy1 = min(b[1] for b in boxes)
        gx2 = max(b[2] for b in boxes)
        gy2 = max(b[3] for b in boxes)

        gh = max(16, gy2 - gy1)
        pad = max(24, int(gh * 0.55))

        px1 = max(0, gx1 - pad)
        py1 = max(0, gy1 - pad)
        px2 = min(img_w, gx2 + pad)
        py2 = min(img_h, gy2 + pad)
        pw = px2 - px1
        ph = py2 - py1
        if pw <= 0 or ph <= 0:
            continue

        # 局部 2x 超采样 RGBA 图层，保证边缘丝滑抗锯齿且渲染极快
        patch = Image.new("RGBA", (pw * scale, ph * scale), (0, 0, 0, 0))
        pdraw = ImageDraw.Draw(patch)

        lx1 = (gx1 - px1) * scale
        ly1 = (gy1 - py1) * scale
        lx2 = (gx2 - px1) * scale
        ly2 = (gy2 - py1) * scale

        stroke_w = max(2.2, font_size * 0.052 * cfg.intensity) * scale
        chosen_style = _resolve_style(cfg.style, rng)

        if chosen_style == "slash":
            _draw_slash_smudge(pdraw, lx1, ly1, lx2, ly2, fill_rgb, stroke_w, rng)
        elif chosen_style == "scribble":
            _draw_scribble_smudge(pdraw, lx1, ly1, lx2, ly2, fill_rgb, stroke_w, rng)
        elif chosen_style == "strikethrough":
            _draw_strikethrough_smudge(pdraw, lx1, ly1, lx2, ly2, fill_rgb, stroke_w, rng)
        elif chosen_style == "whiteout":
            _draw_whiteout_smudge(pdraw, lx1, ly1, lx2, ly2, rng, scale=scale)

        downsampled = patch.resize((pw, ph), Image.Resampling.LANCZOS)
        canvas.alpha_composite(downsampled, dest=(px1, py1))

    return canvas.convert("RGB")
