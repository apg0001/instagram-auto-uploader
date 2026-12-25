"""공휴일·명절 특집 — 며칠 전에 특집 아이디어 두 개를 노션 기획에 '검토 대기'로 올린다.

사람이 '사용'으로 바꾸면 그날 정해진 시각에 릴스로 올라간다 (릴스 '대신').
썸네일 장식은 시리즈 이름("설날 특집 …")을 보고 thumb.SEASONS 가 고른다.
음력 명절(설날·추석) 날짜는 holidays 패키지에서 가져온다 (직접 계산하지 않음).
현충일·삼일절·광복절처럼 가볍게 다루기 어려운 날은 넣지 않는다.
"""
from __future__ import annotations

import json
import logging
from datetime import date, datetime, timedelta
from typing import TYPE_CHECKING, Any

import holidays

from .caption import call_claude, parse_json
from .notion import rich

if TYPE_CHECKING:
    from .pipeline import Pipeline

log = logging.getLogger("uploader")

LEAD_DAYS = 4                     # 이만큼 앞에서 제안
DONE_KEY = "holiday_planned"      # kv: 이미 제안한 특집 (["2027-02-07 설날", ...])
TIMES = ["12:00", "19:00"]        # 특집 두 편 게시 시각
HOLIDAY_NAMES = {"설날": "설날", "추석": "추석", "어린이날": "어린이날", "한글날": "한글날"}  # holidays 이름 → 특집 이름
FIXED = {(1, 1): "새해", (12, 25): "크리스마스", (12, 31): "연말"}

IDEA_PROMPT = """너는 한국 AI·개발 인스타그램 계정의 기획자다. {day:%Y년 %m월 %d일} '{name}'에 올릴 특집 릴스 아이디어 두 개를 낸다.

# 계정 콘셉트
개발자·대학생·대학원생이 보는 AI·개발 계정. 특집도 반드시 AI·개발과 그날을 엮는다.

# 규칙
- 조회수 교훈: 2026 크리스마스 농담 특집은 122~152회, 바로 따라 하는 AI 가이드는 1,147회였다.
  그날 분위기는 '포장'으로만 쓰고, 알맹이는 보고 바로 써먹는 AI·개발 팁이어야 한다.
  좋은 예: "설날 세뱃돈 가계부, AI로 3분 만에", "추석 잔소리 받아치는 프롬프트 3개", "올해 진짜 쓸 만했던 AI 기능 TOP 5".
- 웃기기만 하고 남는 게 없는 아이디어 금지. 썸네일은 재밌고 궁금하게, 짧게 (설명조 금지).
- 두 아이디어는 형식이 달라야 한다 (예: 하나는 TOP 5 정리, 하나는 따라 하기 한 가지).
- 지어낸 통계·사실 금지, 실존 인물·회사 비방 금지. 써 봤다고 주장 금지, 공식 문서로 확인된 기능만.
- rules: 원고 작가가 읽을 지침 (구성, 톤, 마지막 장 저장·댓글 유도 등) 300자 안팎. 썸네일 예시 한 개 포함.
- name: '{name} 특집 ' 뒤에 붙일 짧은 말 (예: 'AI 가계부', 'TOP 5').

# 출력 (JSON 하나만)
{{"ideas": [{{"name": "...", "rules": "..."}}, {{"name": "...", "rules": "..."}}]}}"""


def specials(start: date, end: date) -> list[tuple[date, str]]:
    """start~end(포함) 사이 특집할 날: (날짜, 특집 이름)."""
    out: dict[date, str] = {}
    kr = holidays.KR(years=range(start.year, end.year + 1))
    for d, n in kr.items():
        if start <= d <= end:
            for key, special in HOLIDAY_NAMES.items():
                if n == key:  # '설날 전날'·'대체 휴일'은 빼고 당일만
                    out[d] = special
    d = start
    while d <= end:
        if (d.month, d.day) in FIXED:
            out[d] = FIXED[(d.month, d.day)]
        d += timedelta(days=1)
    return sorted(out.items())


def _row_date(pr: dict[str, Any]) -> str:
    from .workspace import prop_text
    return (prop_text(pr, "다음 게시") or "")[:10]


def plan(pl: Pipeline, rows: list[dict], now: datetime) -> list[str]:
    """다가오는 특집을 노션 기획에 '검토 대기'로 올린다. 이미 같은 날 특집 행이 있으면 건너뜀. 반환: 올린 이름들."""
    from .planner import REVIEW
    from .workspace import prop_text

    db = pl.db.kv_get("notion_plan_db_id")
    if not db:
        return []
    done = set(json.loads(pl.db.kv_get(DONE_KEY) or "[]"))
    made: list[str] = []
    today = now.date()
    for day, name in specials(today + timedelta(days=1), today + timedelta(days=LEAD_DAYS)):
        key = f"{day} {name}"
        title = f"{name} 특집"
        have = any(prop_text(r["properties"], "이름").startswith(title) and _row_date(r["properties"]) == str(day)
                   for r in rows)
        if key in done or have:
            done.add(key)
            continue
        ideas = parse_json(call_claude(IDEA_PROMPT.format(day=day, name=name), pl.cfg.caption)).get("ideas") or []
        for idea, hm in zip(ideas[:2], TIMES, strict=False):
            full = f"{title} {str(idea.get('name') or '').strip()}".strip()
            pl.notion._req("POST", "/pages", json={"parent": {"database_id": db}, "properties": {
                "이름": {"title": rich(full)}, "상태": {"select": {"name": REVIEW}},
                "주제": {"select": {"name": "테크·AI"}}, "주기": {"select": {"name": "한 번"}},
                "요일": {"multi_select": [{"name": "월화수목금토일"[day.weekday()]}]},
                "게시 시각": {"rich_text": rich(hm)}, "릴스": {"rich_text": rich("대신")},
                "다음 게시": {"date": {"start": f"{day}T{hm}:00+09:00"}},
                "다듬은 규칙": {"rich_text": rich(str(idea.get("rules") or "")[:1900])},
                "확인할 점": {"rich_text": rich(f"🎉 {name} 특집 자동 제안 — 괜찮으면 '사용'으로 바꿔 주세요")},
            }})
            made.append(full)
        done.add(key)
        log.info("특집 제안: %s %s", day, name)
    pl.db.kv_set(DONE_KEY, json.dumps(sorted(done)[-50:], ensure_ascii=False))
    return made
