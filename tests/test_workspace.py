from datetime import datetime
from zoneinfo import ZoneInfo

from uploader import workspace

KST = ZoneInfo("Asia/Seoul")


def rich(text):  # 노션이 돌려주는 모양 (plain_text 포함)
    return [{"type": "text", "text": {"content": text}, "plain_text": text}]


def row(**props):
    out = {}
    for k, v in props.items():
        if k in ("상태", "출처", "주기", "생성기", "형식"):
            out[k] = {"type": "select", "select": {"name": v} if v else None}
        elif k == "요일":
            out[k] = {"type": "multi_select", "multi_select": [{"name": d} for d in v.split(",")]}
        elif k in ("예약", "다음 게시"):
            out[k] = {"type": "date", "date": {"start": v}}
        elif k in ("제목", "아이디어", "이름"):
            out[k] = {"type": "title", "title": rich(v)}
        else:
            out[k] = {"type": "rich_text", "rich_text": rich(v)}
    return {"properties": out}


def test_summary_lists_today_and_todo():
    now = datetime(2026, 11, 19, 10, 0, tzinfo=KST)
    posts = [
        row(제목="[A] 오늘 낮", 상태="승인", 예약="2026-11-19T12:00:00+09:00"),
        row(제목="[B] 오늘 밤", 상태="초안", 예약="2026-11-19T20:00:00+09:00"),
        row(제목="[C] 내일", 상태="승인", 예약="2026-11-20T12:00:00+09:00"),
        row(제목="[D] 어제 실패", 상태="실패"),
    ]
    plan = [row(이름="시리즈", 상태="검토 대기")]
    ideas = [row(아이디어="새거", 상태=""), row(아이디어="끝난 거", 상태="정리됨")]
    text = workspace.summary_text(now, posts, plan, ideas)
    assert "11/19(목)" in text
    assert text.index("12:00  A · 오늘 낮") < text.index("20:00  B · 오늘 밤")
    assert "[C]" not in text
    assert "확인할 초안 1개" in text and "실패·오류 1개" in text
    assert "검토 대기 시리즈 1개" in text and "아이디어 1개" in text


def test_summary_nothing_to_do():
    now = datetime(2026, 11, 19, 10, 0, tzinfo=KST)
    text = workspace.summary_text(now, [], [], [])
    assert "예약된 게시물 없음" in text and "할 일: 없음" in text


def test_add_candidate_keeps_rules_and_drops_oldest():
    rules = "규칙 본문"
    r = workspace.add_candidate(rules, "첫 후보")
    r = workspace.add_candidate(r, "둘째 후보")
    assert r.startswith("규칙 본문") and r.count(workspace.CANDIDATES) == 1
    assert r.endswith("- 첫 후보\n- 둘째 후보")
    long = workspace.add_candidate("x" * 1800, "a" * 60)
    long = workspace.add_candidate(long, "b" * 60)
    assert long.startswith("x" * 1800) and len(long) <= 1900 and "b" * 60 in long and "a" * 60 not in long


def test_short_title():
    assert workspace.short_title("[주 2회 신규 기술 브리핑] [기술 브리핑] Gemini 출시") == "주 2회 신규 기술 브리핑 · Gemini 출시"
    assert workspace.short_title("그냥 제목") == "그냥 제목"
    assert len(workspace.short_title("[a] " + "가" * 80)) == 48


def test_week_rows_mix_posts_plan_and_market():
    now = datetime(2026, 11, 20, 10, 0, tzinfo=KST)  # 금
    posts = [row(제목="[랩워즈 소개] 장비 뽑기", 상태="승인", 예약="2026-11-20T20:00:00+09:00", 형식="REELS"),
             row(제목="[X] 다음 주", 상태="승인", 예약="2026-11-23T12:00:00+09:00")]
    plan = [row(이름="증시 용어 한 장", 상태="사용", 주기="매주", 요일="금", **{"게시 시각": "12:00"},
                **{"다음 게시": "2026-11-20T12:00:00+09:00"}),
            row(이름="AI 공감 모먼트", 상태="사용", 주기="매주", 요일="토", **{"게시 시각": "12:00"}, 릴스="대신"),
            row(이름="쉬는 줄", 상태="일시중지", 주기="매주", 요일="토", **{"게시 시각": "16:00"})]
    rows = workspace.week_rows(now, posts, plan)
    got = [(f"{t:%a %H:%M}", k, w, s) for t, k, w, s in rows]
    assert ("Fri 12:00", "🖼 캐러셀", "증시 용어 한 장", "⏳ 만들 예정") in got
    assert ("Fri 16:00", "🖼 캐러셀", "📈 장 마감 시황", "🤖 자동") in got
    assert ("Fri 20:00", "🎬 릴스", "랩워즈 소개 · 장비 뽑기", "✅ 준비됨") in got
    assert ("Sat 09:00", "🖼 캐러셀", "📈 주간 증시 리포트", "🤖 자동") in got
    assert ("Sat 12:00", "🎬 릴스", "AI 공감 모먼트", "⏳ 만들 예정") in got
    assert not any("다음 주" in w or "쉬는" in w or "07:30" in t for t, _, w, _ in got)
    assert [r[0] for r in rows] == sorted(r[0] for r in rows)
    table = workspace.week_table(rows)
    assert table["table"]["table_width"] == 5 and len(table["table"]["children"]) == len(rows) + 1


def test_recent_failures_shown_in_summary():
    import json
    now = datetime(2026, 11, 21, 10, 0, tzinfo=KST)
    raw = json.dumps([{"at": now.timestamp() - 3600, "source": "market:weekly", "error": "CaptionError: 숫자"},
                      {"at": now.timestamp() - 3 * 86400, "source": "market:close", "error": "옛날"}])
    fails = workspace.recent_failures(raw, now)
    assert fails == ["11/21 09:00 주간 증시 리포트: CaptionError: 숫자"]
    assert "⚠️ 생성 실패 11/21 09:00 주간 증시 리포트" in workspace.summary_text(now, [], [], [], fails)


def test_week_rows_shows_card_reels():
    now = datetime(2026, 11, 26, 8, 0, tzinfo=KST)  # 목
    plan = [row(이름="주 2회 신규 기술 브리핑", 상태="사용", 주기="매주", 요일="월,목", **{"게시 시각": "12:00"},
                **{"릴스": "목 18:00"})]
    got = [(f"{t:%a %H:%M}", k, w) for t, k, w, _ in workspace.week_rows(now, [], plan)]
    assert ("Thu 12:00", "🖼 캐러셀", "주 2회 신규 기술 브리핑") in got
    assert ("Thu 18:00", "🎬 릴스", "주 2회 신규 기술 브리핑") in got


def test_summary_shows_typecast_usage():
    from uploader import typecast
    now = datetime(2026, 12, 7, 10, 0, tzinfo=ZoneInfo("Asia/Seoul"))
    text = workspace.summary_text(now, [], [], [], voice=(7243, 15000))
    assert "🎙 타입캐스트 7,243 / 15,000 크레딧 사용 (48%)" in text
    assert typecast.usage_line(12500, 15000).startswith("⚠️")
    assert "타입캐스트" not in workspace.summary_text(now, [], [], [])


def test_make_usage_line_and_cycle():
    now = datetime(2026, 12, 7, 10, 0, tzinfo=ZoneInfo("Asia/Seoul"))
    assert workspace.cycle_start(now, 1) == datetime(2026, 12, 1, tzinfo=ZoneInfo("Asia/Seoul"))
    assert workspace.cycle_start(now, 15) == datetime(2026, 11, 15, tzinfo=ZoneInfo("Asia/Seoul"))
    text = workspace.summary_text(now, [], [], [], make=(860, 1000))
    assert "⚠️ Make 약 860 / 1,000 작업" in text


def test_week_rows_kind_for_generators():
    now = datetime(2026, 11, 23, 8, 0, tzinfo=KST)  # 월
    plan = [row(이름="깃허브 인기 레포", 상태="사용", 주기="매주", 요일="월", 생성기="깃허브 트렌딩 릴스",
                **{"게시 시각": "10:00"}),
            row(이름="만약에", 상태="사용", 주기="매주", 요일="월", 생성기="만약에 3D 릴스", **{"게시 시각": "20:00"})]
    got = [(f"{t:%H:%M}", k, w) for t, k, w, _ in workspace.week_rows(now, [], plan) if t.day == 23]
    assert ("10:00", "🖼 캐러셀", "깃허브 인기 레포") in got and ("18:00", "🎬 릴스", "깃허브 인기 레포") in got
    assert ("20:00", "🎬 릴스", "만약에") in got


def test_goal_line():
    assert workspace.goal_line(225, "12/25") == "🎯 🎁 릴스 선물까지 275명 (225 / 500, 12/25 기준)"
    assert workspace.goal_line(1200, "1/5").startswith("🎯 ⭐ 구독까지 8,800명")
