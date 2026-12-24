import json
from datetime import date, datetime
from types import SimpleNamespace
from zoneinfo import ZoneInfo

from uploader import holiday

KST = ZoneInfo("Asia/Seoul")


def test_specials_lunar_and_fixed_days():
    got = dict((d, n) for d, n in holiday.specials(date(2026, 12, 20), date(2027, 10, 31)))
    assert got[date(2026, 12, 31)] == "연말" and got[date(2027, 1, 1)] == "새해"
    assert got[date(2027, 2, 7)] == "설날" and got[date(2027, 9, 15)] == "추석"
    assert date(2027, 2, 6) not in got  # 설날 전날은 빼고 당일만
    assert date(2027, 3, 1) not in got and date(2027, 8, 15) not in got  # 가볍게 다루기 어려운 날 제외


class DB:
    def __init__(self):
        self.kv = {}

    def kv_get(self, k):
        return self.kv.get(k, "notion-plan" if k == "notion_plan_db_id" else None)

    def kv_set(self, k, v):
        self.kv[k] = v


class Notion:
    def __init__(self):
        self.posts = []

    def _req(self, method, path, json=None):
        self.posts.append(json)
        return {"id": "x"}


def _row(name, when):
    return {"properties": {"이름": {"type": "title", "title": [{"plain_text": name}]},
                           "다음 게시": {"type": "date", "date": {"start": when}}}}


def test_plan_proposes_two_ideas_once(monkeypatch):
    monkeypatch.setattr(holiday, "call_claude", lambda prompt, cfg: json.dumps(
        {"ideas": [{"name": "잔소리", "rules": "규칙1"}, {"name": "운세", "rules": "규칙2"}]}))
    pl = SimpleNamespace(db=DB(), notion=Notion(), cfg=SimpleNamespace(caption={}))
    now = datetime(2027, 2, 3, 10, 0, tzinfo=KST)  # 설날(2/7) 4일 전
    made = holiday.plan(pl, [], now)
    assert made == ["설날 특집 잔소리", "설날 특집 운세"]
    props = pl.notion.posts[0]["properties"]
    assert props["상태"]["select"]["name"] == "검토 대기" and props["릴스"]["rich_text"][0]["text"]["content"] == "대신"
    assert props["다음 게시"]["date"]["start"] == "2027-02-07T12:00:00+09:00"
    assert holiday.plan(pl, [], now) == []  # 한 번만


def test_plan_skips_when_row_exists(monkeypatch):
    monkeypatch.setattr(holiday, "call_claude", lambda *a: (_ for _ in ()).throw(AssertionError("부르면 안 됨")))
    pl = SimpleNamespace(db=DB(), notion=Notion(), cfg=SimpleNamespace(caption={}))
    rows = [_row("연말 특집", "2026-12-31T12:00:00.000+09:00"), _row("새해 특집 목표", "2027-01-01T19:00:00.000+09:00")]
    assert holiday.plan(pl, rows, datetime(2026, 12, 28, 9, 0, tzinfo=KST)) == []
