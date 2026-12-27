from datetime import datetime
from zoneinfo import ZoneInfo

from uploader.pipeline import parse_when

KST = ZoneInfo("Asia/Seoul")


def test_parse_when_date_and_datetime():
    assert parse_when(None, KST) is None
    assert parse_when("2026-11-18", KST) == datetime(2026, 11, 18, tzinfo=KST).timestamp()
    assert parse_when("2026-11-18T09:00:00.000+09:00", KST) == datetime(2026, 11, 18, 9, tzinfo=KST).timestamp()


def test_auto_approve_matches_market_sources():
    from uploader.config import Config
    from uploader.pipeline import Pipeline

    p = Pipeline.__new__(Pipeline)
    p.cfg = Config({"auto_approve": ["market"]})
    assert p.auto_approved("market-close") and p.auto_approved("market-weekly")
    assert not p.auto_approved("lab-wars") and not p.auto_approved("marketing")
    p.cfg = Config({})
    assert not p.auto_approved("market-close")


def test_auto_approve_star_means_everything():
    from uploader.config import Config
    from uploader.pipeline import Pipeline

    p = Pipeline.__new__(Pipeline)
    p.cfg = Config({"auto_approve": ["*"]})
    assert p.auto_approved("lab-wars") and p.auto_approved("plan-tech") and p.auto_approved("manual")


def test_github_reel_only_when_carousel_off(tmp_path, monkeypatch):
    from types import SimpleNamespace

    from uploader import github_reel
    from uploader.config import Config
    from uploader.pipeline import Pipeline
    from uploader.sources import github_trending as gt

    p = Pipeline.__new__(Pipeline)
    p.tz = KST
    p.cfg = Config({"data_dir": str(tmp_path), "caption": {}, "github_trending": {"carousel": False}})
    p._new_id = lambda src, kind: (f"x-{kind}", tmp_path)
    made = []
    p._finalize = lambda pid, src, kind, *a: made.append((kind, a[-1])) or SimpleNamespace(id=pid)
    monkeypatch.setattr(gt, "fetch", lambda: [])
    for name in ("previous", "save", "readme", "details"):
        monkeypatch.setattr(gt, name, lambda *a, **k: {})
    res = SimpleNamespace(desc=[], reel=tmp_path / "r.mp4", cover=None, reel_caption="c", carousel=[], carousel_caption="c")
    monkeypatch.setattr(github_reel, "build", lambda *a, **k: res)
    at = datetime(2027, 1, 3, 20, tzinfo=KST).timestamp()
    p.generate_github(at)
    assert made == [("REELS", at)]  # 캐러셀 없이, 오프셋 없이 예약 시각에

    made.clear()
    p.cfg = Config({"data_dir": str(tmp_path), "caption": {}, "github_trending": {}})
    p.generate_github(at)
    assert [k for k, _ in made] == ["REELS", "CAROUSEL"] and made[0][1] == at + 8 * 3600
