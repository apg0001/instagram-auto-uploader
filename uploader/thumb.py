"""릴스 썸네일 — 0초 화면(=인스타 썸네일)에 쓸 큰 글씨 표지.

영상 쪽 포스터는 글씨가 작고 매번 달라서, 썸네일은 여기서 직접 그린다:
배경은 그 영상의 포스터·장면을 흐리고 어둡게 깔고, 가운데(프로필 그리드에서 잘리지 않는 3:4 영역)에
두세 줄 제목을 화면 폭 가득 크게, 강조 단어 하나만 노란색으로.

글은 대본 쓰는 Claude가 thumb {"lines": [...], "accent": "..."} 로 쓴다 (THUMB_RULE).
"""
from __future__ import annotations

from pathlib import Path
from typing import Any

from PIL import Image, ImageDraw, ImageEnhance, ImageFilter

from .compose import font

W, H = 1080, 1920
MAX_W = 960            # 제목 한 줄 최대 폭
SIZES = range(200, 99, -6)
CENTER_Y = 900         # 제목 덩어리 가운데 (3:4 그리드 영역 240~1680, 아래 릴스 UI 피함)
ACCENT = (255, 214, 64)
WHITE = (255, 255, 255)
SHADOW = (8, 10, 18)

THUMB_RULE = """- thumb: 릴스 썸네일(0초 화면)에 아주 크게 들어갈 글. {"lines": ["1줄", "2줄"], "accent": "강조 단어"}
  · 2줄(많아야 3줄), 줄마다 띄어쓰기 포함 9자 이내. 한눈에 읽혀야 한다.
  · 자극적이되, 이 영상이 말하려는 결론이 썸네일만 봐도 느껴지게. 무엇이 어떻게 됐는지(반전·결과)가 글자 안에 있어야 한다.
    좋은 예: ["참고문헌 12개", "전부 가짜였다"], ["AI가 수학 난제", "증명해 버렸다"], ["들여쓰기만 바꿨는데", "diff 전부 빨강"]
    나쁜 예: ["충격적인 사실"], ["개발자 필수", "도구 3가지"], ["이거 모르면", "손해"] (내용 없이 호기심만 끄는 낚시)
  · accent: lines 안에 그대로 있는 단어 하나 (반전·결과를 담은 말). 없으면 null."""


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
    return {"lines": lines, "accent": accent}


def problems(thumb: Any) -> list[str]:
    t = clean(thumb)
    if not t:
        return ["thumb 없음"]
    out = []
    if len(t["lines"]) > 3:
        out.append("thumb 줄이 3줄 넘음")
    out += [f"thumb 줄이 김({len(x)}자): {x}" for x in t["lines"] if len(x) > 11]
    return out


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


def render(thumb: dict[str, Any], out: Path, bg: Path | None = None, label: str | None = None) -> Path:
    t = clean(thumb)
    if not t:
        raise ValueError("thumb 없음")
    im = _background(bg)
    d = ImageDraw.Draw(im)
    f, size = _fit(d, t["lines"])
    gap = round(size * 1.22)
    top = CENTER_Y - gap * len(t["lines"]) // 2
    if label:  # 시리즈 이름 칩
        lf = font(46)
        lw = d.textlength(label, font=lf)
        x0, y0 = (W - lw) / 2 - 28, top - 120
        d.rounded_rectangle((x0, y0, x0 + lw + 56, y0 + 76), radius=38, fill=ACCENT)
        d.text((W / 2, y0 + 38), label, font=lf, fill=SHADOW, anchor="mm")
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
    im.save(out, "JPEG", quality=93)
    return out
