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
