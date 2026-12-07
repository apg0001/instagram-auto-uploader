---
name: uploader-ops
description: 이 인스타그램 자동 업로더를 운영·확장할 때의 절차 — 게시물 생성·예약, 노션 대시보드/콘텐츠 기획, 새 소스 추가, 라즈베리파이 부하 규칙, 릴리스 흐름. 게시물을 만들거나, 노션을 만지거나, 소스·생성기를 추가하거나, 릴리스할 때 먼저 읽는다.
---

# 업로더 운영

라즈베리파이 한 대에서 돈다. 구조와 사용법은 README.md가 기준이고, 여기에는 **작업 순서와 지켜야 할 것**만 적는다.

## 1. 파이 부하 규칙 (가장 먼저)
- 무거운 작업(`uploader generate`, pytest, Playwright, ffmpeg)은 `nice -n 19`로, **한 번에 하나만**.
- 시작 전에 다른 무거운 작업이 끝날 때까지 기다린다. **실행 파일 이름(명령줄 맨 앞)으로만** 찾는다:
  ```bash
  until ! pgrep -f '^(\S*/)?(ffmpeg|pytest|chrome|headless_shell|chromium|node \S*vit(est|e)|docker build|python3?(\.[0-9]+)? -m pytest)( |$)' >/dev/null; do sleep 15; done
  ```
- 패턴을 명령줄 아무 곳에서 찾으면 안 된다: 같은 파이의 Agent Office Claude 프로세스는 시스템 프롬프트 인자에
  'pytest'·'vite build' 등이 들어 있어 영원히 기다리게 된다(VS Code Claude의 `--no-chrome`도 마찬가지).

## 2. 게시물 만들기
```bash
nice -n 19 .venv/bin/python -m uploader generate --source <소스> [--at 2026-11-19T19:00]
```
- 결과는 노션 📥 게시물 표에 올라간다. 지금은 전부 자동 승인(`auto_approve: ["*"]`) — 취소는 노션에서 '반려'.
- `--at`은 노션 '예약'에 들어가고, 그 시각 전에는 승인돼도 올라가지 않는다. 하루 한 편 시리즈는 이걸로 미리 쌓는다.
- 카드는 찍기 직전 자동 검사(`cards/render.check_layout`): 그림 등 `data-decor` 장식이 글자 줄과 겹치면 숨기고,
  글자가 카드 밖으로 잘리면 `CardLayoutError`로 멈춘다. 새 장식 요소에는 꼭 `data-decor`를 붙인다.
- **템플릿·카드 CSS를 고쳤으면 커밋 전에** `nice -n 19 .venv/bin/python -m uploader check-cards` (최근 8개 다시 찍기)
  → 전부 OK인지 + `data/check-cards/` 이미지를 눈으로. 이미 예약된 게시물이 옛 템플릿으로 만들어졌으면 다시 찍어 바꾼다.
- 만든 뒤 꼭 눈으로 확인: 카드는 전 장을 한 장으로 이어 붙여 보고(오른쪽 위 그림·글자 겹침, 잘림), 릴스는 첫 프레임(=커버)과 장면 몇 개를 이어 붙여 본다.
  ```bash
  ffmpeg -v error -i a.jpg -i b.jpg -filter_complex "[0]scale=360:-1[a];[1]scale=360:-1[b];[a][b]hstack=2" sheet.jpg
  ```

## 3. 노션
- 처음 한 번: `notion-setup <페이지>` → `notion-dashboard` (여러 번 실행해도 안전, 새 속성만 추가).
- 구조(`workspace.py`): 홈 = 📌 오늘 요약 콜아웃 + 하위 페이지(📥 게시물 · 🧭 시리즈 기획 · 💡 아이디어 수신함 · 🕒 타임테이블 · 📖 운영 설명서).
  페이지 id는 kv `notion_page_<key>`, 표는 `PATCH /databases {parent}`(VIEWS_VERSION)로 옮긴다. 2주 지난 게시됨·반려는 '보관' 체크.
  아이디어는 `plan`이 처리: 기존 시리즈면 '다듬은 규칙' 끝 `# 다음 회차 후보`에, 새 기획이면 기획 표에 '새 요청'.
- 콘텐츠 기획 표: 새 요청 → (`plan`이 Claude로 다듬음) 검토 대기 → 사람이 '사용' → '다음 게시' 5시간 전에 초안 + 예약.
  게시 칸은 평일 12:00·20:00, 주말 09·12·16·20시 (하루 4개, 증시 07:30·16:00 포함). 새 시리즈는 빈 칸에 넣는다.
  '횟수'+'이어서'로 유한 시리즈를 다음 시리즈로 넘긴다. 속성 이름이 바뀌면 `planner.RENAMED`에 추가하고 `notion-dashboard`.
  '생성기'가 정해진 행은 전용 생성기를, 아니면 웹 조사 카드뉴스(`generate_topic`)를 쓴다.
- 보기 API는 `Notion-Version: 2026-03-11` (`notion.VIEWS_VERSION`), 나머지는 2022-06-28.

## 4. 새 소스·생성기 추가 체크리스트
1. `uploader/sources/<이름>.py` 수집, 합성은 `compose.py`/`cards/` 재사용. 주제 색은 `themes.get(<주제>)`/`themes.css(...)`.
2. `Pipeline.generate()` 분기 + `generate_<이름>()` → `_finalize(..., meta={"topic_theme": ...})`.
3. 숫자는 데이터에서 코드로 넣고, Claude에게는 문장만 쓰게 한다. 캡션 해시태그 4~5개.
4. 노션 기획에서 고를 수 있게 하려면 `planner.GENERATORS`와 `run_due` 분기에 추가 후 `notion-dashboard`.
5. 테스트(`tests/`) + README(무엇을 올리나·명령·구조) 갱신.

## 5. 콘텐츠 규칙
- 랩워즈: 레포·소스코드 언급 금지, 게임과 플레이 링크만.
- Agent Office: 로그인 안 한 합성 데모(`/demo`)만 녹화.
- 증시: 숫자는 데이터에서만, 매수·매도 권유 금지, 면책 문구.
- 계정 주인 실명·핸들 쓰지 않기. `.env` 값은 출력하지 않는다(있는지·길이만 확인, `source .env` 금지 — python-dotenv로 읽기).

## 6. Git·릴리스
- 한국어 이슈 → develop에서 `feat/#번호-설명` → 커밋 `[feat] 설명 (#번호)` → PR(develop) → CI Gate 통과 후 병합.
- 릴리스: develop→main PR `[release] x.y.z` → `mergeStateStatus`가 CLEAN일 때 병합 → **병합 후** `gh release create vX.Y.Z` → 백머지 이슈·브랜치·PR.
- 파이 작업본은 늘 `main`으로 돌려 두고, `deploy/crontab`이 바뀌었으면 `crontab deploy/crontab`.

## 7. 만약에 3D 릴스
- `video/whatif` (Remotion 4 + three.js). Node는 `~/.local/node/bin`. 의존성은 `cd video/whatif && npm ci` (node_modules는 git 밖).
- 3D 규칙(remotion 3d 스킬): `<ThreeCanvas>`, 움직임은 `useCurrentFrame()`으로만, 렌더는 `--gl=swangle`. 1분 영상 렌더 약 5분 — 무거운 작업 규칙대로 혼자.
- 숫자는 코드 계산값만 (대본 틀에 숫자 직접 금지, `whatif.check_spec`). 투자 소재는 낙폭 반전 + 면책 필수.
- 타입캐스트 무료 15,000크레딧/월 (1자≈1크레딧). 시험 생성으로 낭비하지 말 것 — 사용자 지시(11/19).

