import pytest
from PIL import Image

from uploader import compose, thumb


def test_clean_and_problems():
    assert thumb.clean({"lines": ["참고문헌 12개", "전부 가짜였다"], "accent": "가짜"})["accent"] == "가짜"
    assert thumb.clean({"lines": ["a"], "accent": "없는말"})["accent"] is None
    assert thumb.clean(None) is None
    assert thumb.problems(None) == ["thumb 없음"]
    assert thumb.problems({"lines": ["이건 정말 너무너무 긴 썸네일 한 줄"]})


@pytest.mark.skipif(not (compose.FONT_DIR / "NotoSansCJK-Bold.ttc").exists(), reason="CJK 글꼴 없음 (CI)")
def test_render_big_text(tmp_path):
    bg = tmp_path / "bg.jpg"
    Image.new("RGB", (1080, 1920), (40, 40, 80)).save(bg)
    out = thumb.render({"lines": ["참고문헌 12개", "전부 가짜였다"], "accent": "가짜"}, tmp_path / "t.jpg", bg, "AI 공감 모먼트")
    im = Image.open(out)
    assert im.size == (1080, 1920)
    # 노란 강조색이 화면에 있다
    assert any(r > 230 and g > 190 and b < 120 for r, g, b in im.convert("RGB").resize((270, 480)).getdata())


def test_category_chips_and_seasons():
    assert thumb.category("아는 사람만 아는 개발 도구")[0] == "개발 도구"
    assert thumb.category("AI 속보")[0] == "AI 뉴스"
    assert thumb.category("AI한테 물어봤다")[0] == "AI 공감"
    assert thumb.category("클로드 숨은 기능")[0] == "AI 가이드"
    assert thumb.category("새 시리즈")[0] == "새 시리즈"
    assert thumb.season_of("설날 특집 잔소리") == "설날" and thumb.season_of("설날 정리") is None
    assert thumb.clean({"lines": ["a"], "quote": ["\"안 돼!", "", "빨리 돌아가!\""]})["quote"] == ["\"안 돼!", "빨리 돌아가!\""]


@pytest.mark.skipif(not (compose.FONT_DIR / "NotoSansCJK-Bold.ttc").exists(), reason="CJK 글꼴 없음 (CI)")
def test_render_hero_quote_season(tmp_path):
    bg = tmp_path / "bg.jpg"
    Image.new("RGB", (1080, 1920), (200, 40, 40)).save(bg)
    out = thumb.render({"lines": ["대학원생의", "소원 5가지"], "quote": ["\"안 돼!\""]}, tmp_path / "t.jpg", bg,
                       "크리스마스 특집", hero=bg)
    im = Image.open(out).convert("RGB")
    assert im.size == (1080, 1920)
    assert im.getpixel((540, 560))[0] > 150  # 위쪽 결과 화면(빨강)이 선명하게
