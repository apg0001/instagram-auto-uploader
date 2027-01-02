"""릴스 썸네일 — 0초 화면(=인스타 썸네일)에 쓸 큰 글씨 표지.

영상 쪽 포스터는 글씨가 작고 매번 달라서, 썸네일은 여기서 직접 그린다:
배경은 그 영상의 포스터·장면을 흐리고 어둡게 깔고, 가운데(프로필 그리드에서 잘리지 않는 3:4 영역)에
두세 줄 제목을 화면 폭 가득 크게, 강조 단어 하나만 노란색으로.

글은 대본 쓰는 Claude가 thumb {"lines": [...], "accent": "..."} 로 쓴다 (THUMB_RULE).
"""
from __future__ import annotations

import math
import random
from pathlib import Path
from typing import Any

from PIL import Image, ImageDraw, ImageEnhance, ImageFilter

from .compose import font

W, H = 1080, 1920
MAX_W = 960            # 제목 한 줄 최대 폭
SIZES = range(200, 99, -6)
CENTER_Y = 900         # 제목 덩어리 가운데 (3:4 그리드 영역 240~1680, 아래 릴스 UI 피함)
ACCENT = (255, 214, 64)
# 시리즈가 많아도 썸네일 칩은 4종으로 (계정이 한눈에 정리돼 보이게). (칩 글자, 칩 색, 시리즈 이름에 들어 있는 말)
CATEGORIES = [
    ("AI 뉴스", (255, 96, 96), ("속보", "뉴스")),
    ("AI 공감", (255, 150, 196), ("공감", "물어봤다", "크리스마스")),
    ("개발 도구", (96, 206, 255), ("개발 도구", "깃허브", "도구 검증", "레포")),
    ("AI 가이드", ACCENT, ("숨은 기능", "툴킷", "가이드", "한마디", "자동화")),
]
WHITE = (255, 255, 255)
SHADOW = (8, 10, 18)

THUMB_RULE = """- thumb: 릴스 썸네일(0초 화면)에 아주 크게 들어갈 글. {"lines": ["1줄", "2줄"], "accent": "강조 단어", "quote": null}
  · 목표는 "재밌다, 뭔데?" 하고 누르게 만드는 것. 자세히 설명하지 않는다. 짧고 재밌고 궁금하게.
  · 2줄(많아야 3줄), 줄마다 띄어쓰기 포함 9자 안팎. 한눈에 읽혀야 한다.
  · 잘 먹히는 틀:
    - 익숙한 인물·사물 + 엉뚱한 상황: ["산타의", "커밋 로그 유출"], ["산타가", "AI를 쓴다면?"]
    - 반전 결과: ["참고문헌 12개", "전부 가짜였다"], ["AI가 산타한테", "빈 소원", "\"말 좀 똑바로 해\""]
    - 공감 대사·밈: quote에 짧은 대사 2~3줄 (예: quote ["\"안 돼! 안 바꿔 줘.", "바꿀 생각 없어.", "빨리 돌아가!\""])
    - 귀찮음을 덜어 줌: ["편집 프로그램 없이", "릴스 뽑는 조합"]
  · 금지: 내용 없는 낚시(["충격적인 사실"], ["이거 모르면", "손해"]), 밋밋한 설명(["개발자 필수", "도구 3가지"]),
    전문 용어 한 단어로 끝내기(["AI가 원한 선물", "맥락이었다"]) — 궁금증은 구체적인 상황에서 나와야 한다.
  · accent: lines 안에 그대로 있는 단어 하나 (제일 웃기거나 궁금한 말). 없으면 null.
  · quote: 대사가 핵심일 때만 짧은 줄 2~3개 (제목 아래 노란색으로 작게). 아니면 null."""


def clean(thumb: Any) -> dict[str, Any] | None:
    """모델이 쓴 thumb 을 다듬는다. 쓸 수 없으면 None."""
    if not isinstance(thumb, dict):
        return None
    lines = [str(x).strip() for x in thumb.get("lines") or [] if str(x).strip()][:3]
    if not lines:
        return None
    accent = str(thumb.get("accent") or "").strip() or None
    if accent and accent not in " ".join(lines):
        accent = None
    quote = [str(x).strip() for x in thumb.get("quote") or [] if str(x).strip()][:3] or None
    return {"lines": lines, "accent": accent, "quote": quote}


def problems(thumb: Any) -> list[str]:
    t = clean(thumb)
    if not t:
        return ["thumb 없음"]
    out = []
    if len(t["lines"]) > 3:
        out.append("thumb 줄이 3줄 넘음")
    out += [f"thumb 줄이 김({len(x)}자): {x}" for x in t["lines"] if len(x) > 11]
    return out


def category(label: str | None) -> tuple[str, tuple[int, int, int]] | None:
    """시리즈 이름 → (칩 글자, 색). 모르는 시리즈는 이름 그대로 노란 칩."""
    if not label:
        return None
    for name, color, words in CATEGORIES:
        if any(w in label for w in words):
            return name, color
    return label, ACCENT


def _fit(draw: ImageDraw.ImageDraw, lines: list[str]):
    for s in SIZES:
        f = font(s)
        if max(draw.textlength(x, font=f) for x in lines) <= MAX_W:
            return f, s
    return font(SIZES[-1]), SIZES[-1]


def _background(bg: Path | None) -> Image.Image:
    if bg and Path(bg).exists():
        im = Image.open(bg).convert("RGB")
        scale = max(W / im.width, H / im.height)
        im = im.resize((round(im.width * scale), round(im.height * scale)))
        left, top = (im.width - W) // 2, (im.height - H) // 2
        im = im.crop((left, top, left + W, top + H)).filter(ImageFilter.GaussianBlur(22))
        return ImageEnhance.Brightness(im).enhance(0.38)
    return Image.new("RGB", (W, H), (18, 20, 32))


# 특집 장식 — 시리즈 이름에 이 말이 있으면 (예: "설날 특집"). (위 색, 아래 색, 칩 색, 장식)
SEASONS = {
    "크리스마스": ((10, 55, 30), (80, 20, 20), (214, 40, 52), "xmas"),
    "연말": ((40, 20, 70), (10, 10, 30), (255, 196, 64), "confetti"),
    "새해": ((20, 30, 80), (255, 120, 60), (255, 196, 64), "sunrise"),
    "설날": ((120, 20, 30), (40, 10, 20), (255, 196, 64), "pouch"),
    "추석": ((15, 25, 70), (10, 10, 30), (255, 214, 120), "moon"),
    "한글날": ((240, 232, 214), (200, 180, 150), (40, 40, 40), "confetti"),
    "어린이날": ((80, 170, 255), (255, 170, 200), (255, 120, 80), "confetti"),
}


def season_of(label: str | None) -> str | None:
    if label and "특집" in label:
        return next((k for k in SEASONS if k in label), None)
    return None


def _season(im: Image.Image, name: str) -> Image.Image:
    """특집 배경: 그라데이션을 얹고 날에 맞는 장식을 그린다 (제목 자리는 비움)."""
    top_c, bot_c, _, kind = SEASONS[name]
    tint = Image.new("RGB", (W, H))
    td = ImageDraw.Draw(tint)
    for y in range(H):
        t = y / H
        td.line([(0, y), (W, y)], fill=tuple(int(a + (b - a) * t) for a, b in zip(top_c, bot_c, strict=True)))
    im = Image.blend(im, tint, 0.55).convert("RGBA")
    layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    g = ImageDraw.Draw(layer)
    rnd = random.Random(name)
    gold, white, red = (255, 214, 64), (255, 255, 255), (214, 40, 52)
    if kind == "xmas":
        pts = [(x, 70 + 55 * math.sin(math.pi * x / W)) for x in range(-20, W + 21, 8)]
        g.line(pts, fill=(30, 30, 30, 255), width=5)
        for i, x in enumerate(range(30, W, 90)):
            y = 96 + 55 * math.sin(math.pi * x / W)
            c = [red, gold, (60, 200, 110), (90, 160, 255)][i % 4]
            g.ellipse((x - 30, y - 30, x + 30, y + 30), fill=c + (90,))
            g.ellipse((x - 15, y - 19, x + 15, y + 19), fill=c + (255,))
        for cx, sc in ((120, 1.0), (W - 130, 0.85)):
            for k in range(3):
                w, top = int((150 - 30 * k) * sc), int(1880 - (150 + 110 * k) * sc)
                g.polygon([(cx, top), (cx - w, top + int(180 * sc)), (cx + w, top + int(180 * sc))], fill=(24, 120, 64, 255))
        g.ellipse((-200, 1830, W + 200, 2150), fill=(245, 248, 255, 255))
    if kind in ("xmas", "pouch", "moon"):  # 눈·별
        for _ in range(110):
            x, y, r = rnd.randrange(W), rnd.randrange(H), rnd.choice([3, 4, 5, 7])
            if not (430 < y < 1380 and r > 5):
                g.ellipse((x - r, y - r, x + r, y + r), fill=white + (rnd.randrange(110, 220),))
    if kind == "confetti":
        cols = [gold, red, (90, 160, 255), (60, 200, 110), (255, 150, 196), white]
        for _ in range(140):
            x, y = rnd.randrange(W), rnd.randrange(H)
            if 430 < y < 1380 and 120 < x < W - 120:
                continue
            a, s = rnd.random() * math.pi, rnd.choice([10, 14, 18])
            dx, dy = math.cos(a) * s, math.sin(a) * s / 2
            g.polygon([(x - dx, y - dy), (x + dy, y - dx), (x + dx, y + dy), (x - dy, y + dx)],
                      fill=rnd.choice(cols) + (230,))
    if kind == "sunrise":
        for r, al in ((520, 60), (380, 110), (260, 255)):
            g.ellipse((W / 2 - r, 1900 - r, W / 2 + r, 1900 + r), fill=(255, 170, 70, al))
    if kind == "moon":
        g.ellipse((W - 330, 110, W - 90, 350), fill=(255, 236, 170, 255))
    if kind == "pouch":  # 복주머니 두 개
        for cx in (150, W - 150):
            g.ellipse((cx - 95, 1600, cx + 95, 1800), fill=red + (255,))
            g.polygon([(cx - 55, 1610), (cx + 55, 1610), (cx + 30, 1560), (cx - 30, 1560)], fill=red + (255,))
            g.rectangle((cx - 60, 1600, cx + 60, 1615), fill=gold + (255,))
            g.text((cx, 1705), "福", font=font(90), fill=gold + (255,), anchor="mm")
    im.alpha_composite(layer.filter(ImageFilter.GaussianBlur(0.8)))
    return im.convert("RGB")


HERO = (70, 250, 1010, 880)   # 결과 화면 자리 (위쪽, 그리드 3:4 안)


def _content_top(src: Image.Image) -> int:
    """배경이 아닌 것(글·그림)이 처음 나오는 줄. 줄 안에서 색이 크게 달라지는 곳을 찾는다
    (세로 그라데이션 배경은 한 줄 안에서는 고르니 걸리지 않음). 못 찾으면 0."""
    g = src.convert("L")
    small = g.resize((g.width // 4, g.height // 4))
    px = small.load()
    for y in range(small.height):
        row = sorted(px[x, y] for x in range(small.width))
        med = row[len(row) // 2]
        if sum(1 for v in row if abs(v - med) > 48) >= 3:
            return y * 4
    return 0


def _hero(im: Image.Image, hero: Path) -> None:
    """결과 화면(영상 포스터·카드·스크린샷)을 위쪽에 선명하게 둥근 모서리로."""
    x0, y0, x1, y1 = HERO
    w, h = x1 - x0, y1 - y0
    src = Image.open(hero).convert("RGB")
    scale = max(w / src.width, h / src.height)
    src = src.resize((round(src.width * scale), round(src.height * scale)))
    # 포스터는 제목이 위에 있다: 글·그림이 시작되는 줄 바로 위부터 잘라야 첫 줄이 안 잘린다
    left, top = (src.width - w) // 2, max(0, min(src.height - h, _content_top(src) - 36))
    src = src.crop((left, top, left + w, top + h))
    mask = Image.new("L", (w, h), 0)
    ImageDraw.Draw(mask).rounded_rectangle((0, 0, w, h), radius=36, fill=255)
    shadow = Image.new("L", (w + 60, h + 60), 0)
    ImageDraw.Draw(shadow).rounded_rectangle((30, 30, w + 30, h + 30), radius=40, fill=170)
    im.paste((0, 0, 0), (x0 - 30, y0 - 18), shadow.filter(ImageFilter.GaussianBlur(18)))
    im.paste(src, (x0, y0), mask)
    ImageDraw.Draw(im).rounded_rectangle((x0, y0, x1, y1), radius=36, outline=(255, 255, 255), width=3)


def render(thumb: dict[str, Any], out: Path, bg: Path | None = None, label: str | None = None,
           hero: Path | None = None) -> Path:
    """label: 시리즈 이름 (칩은 카테고리 4종으로 바꿔 그림). hero: 위쪽에 보여 줄 결과 화면."""
    t = clean(thumb)
    if not t:
        raise ValueError("thumb 없음")
    hero = Path(hero) if hero and Path(hero).exists() else None
    im = _background(hero or bg)
    season = season_of(label)
    if season:
        im = _season(im, season)
    if hero:
        _hero(im, hero)
    d = ImageDraw.Draw(im)
    f, size = _fit(d, t["lines"])
    if hero:  # 아래 칸에 맞게
        size = min(size, 160)
        f = font(size)
    gap = round(size * 1.22)
    quote = t.get("quote") or []
    qf, qsize = _fit(d, quote) if quote else (None, 0)
    if quote:
        qsize = min(qsize, int(size * 0.7))
        qf = font(qsize)
    qgap = round(qsize * 1.25)
    block = gap * len(t["lines"]) + (40 + qgap * len(quote) if quote else 0)
    center = (HERO[3] + 1680) // 2 + 40 if hero else CENTER_Y
    top = center - block // 2
    chip = (label.split(" · ")[0], SEASONS[season][2]) if season else category(label)
    if chip:  # 카테고리 칩
        name, color = chip
        lf = font(46)
        lw = d.textlength(name, font=lf)
        x0, y0 = (W - lw) / 2 - 28, top - 110
        d.rounded_rectangle((x0, y0, x0 + lw + 56, y0 + 76), radius=38, fill=color,
                            outline=WHITE if season else None, width=3 if season else 0)
        d.text((W / 2, y0 + 38), name, font=lf, fill=WHITE if season and sum(color) < 500 else SHADOW, anchor="mm")
    acc = t["accent"]
    for i, line in enumerate(t["lines"]):
        y = top + gap * i + gap // 2
        x = (W - d.textlength(line, font=f)) / 2
        parts = line.split(acc, 1) if acc and acc in line else [line]
        for j, part in enumerate(parts):
            for text, color in ([(part, WHITE)] + ([(acc, ACCENT)] if j == 0 and len(parts) == 2 else [])):
                if text:
                    d.text((x, y), text, font=f, fill=color, anchor="lm", stroke_width=max(4, size // 28),
                           stroke_fill=SHADOW)
                    x += d.textlength(text, font=f)
        if acc and acc in line:
            acc = None  # 강조는 한 번만
    y = top + gap * len(t["lines"]) + 40
    for i, line in enumerate(quote):  # 대사는 노란색으로 조금 작게
        d.text((W / 2, y + qgap * i + qgap // 2), line, font=qf, fill=ACCENT, anchor="mm",
               stroke_width=max(4, qsize // 28), stroke_fill=SHADOW)
    im.save(out, "JPEG", quality=93)
    return out
