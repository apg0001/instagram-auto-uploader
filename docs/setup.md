# 처음부터 똑같이 구성하기

이 레포를 포크해서 **내 인스타 계정용 자동 업로더**를 만드는 순서입니다.
위에서부터 차례대로 하면 되고, 끝나면 `python -m uploader doctor`로 빠진 게 없는지 점검합니다.

> ⏱ 처음 해 보면 반나절~하루. 가장 오래 걸리는 건 인스타·페이스북·Make 연결(2·6단계)입니다.

```
0. 준비물 확인
1. 컴퓨터 준비 (라즈베리파이·리눅스)
2. Claude Code 설치·로그인
3. GitHub: 레포 포크 + 미디어 레포(Pages)
4. 노션: 통합 만들고 표 만들기
5. 인스타그램: 프로페셔널 계정 + 페이스북 페이지
6. Make: 게시 시나리오
7. .env · config.yaml 채우기 (+ 선택 키)
8. 점검 → 첫 게시물 → 크론 등록
9. 내 주제로 바꾸기 (소재·시리즈)
10. (선택) 영상 릴스용 윈도우 PC
```

---

## 0. 준비물

| 계정·물건 | 필수? | 비용 | 어디에 쓰나 |
|---|---|---|---|
| 인스타그램 계정 | 필수 | 무료 | 게시할 계정. **프로페셔널(비즈니스) 계정**으로 바꿔야 함 |
| 페이스북 계정 + 페이지 | 필수 | 무료 | Make가 페이스북 로그인으로 인스타에 접근. 인스타와 **연결된 페이지**가 있어야 함 |
| Make 계정 | 필수 | 무료로 시작 (월 1,000 작업) | 업로더 → 인스타 게시 중계 |
| 노션 계정 | 필수 | 무료 | 기획표, 게시물 승인/반려 |
| GitHub 계정 | 필수 | 무료 | 코드 포크, 미디어 공개 URL(GitHub Pages) |
| Claude 구독 (Pro 이상) | 필수 | 유료 | 원고·캡션 작성 (Claude Code CLI) |
| 항상 켜 둘 컴퓨터 | 필수 | — | 라즈베리파이 4/5(4GB+) 또는 리눅스 PC·서버 |
| Typecast | 선택 | 무료 플랜 있음 | 릴스 내레이션. 없으면 무료 edge-tts 음성 |
| Pixabay | 선택 | 무료 | 카드 표지 사진 |
| Tailscale | 선택 | 무료 | 밖에서 파이 접속, 윈도우 PC 연결 |
| 윈도우 PC | 선택 | — | 캐릭터 애니메이션 영상 릴스 (없으면 카드 릴스) |

> 💡 같은 이메일로 모든 서비스를 만들 필요는 없지만, **계정 비밀번호·토큰은 한곳(비밀번호 관리자)에** 모아 두세요.

---

## 1. 컴퓨터 준비

라즈베리파이 기준입니다 (Raspberry Pi OS 64-bit 또는 Ubuntu 24.04). 일반 리눅스도 같습니다.

```bash
sudo apt update
sudo apt install -y git python3-venv ffmpeg fonts-noto-cjk libatomic1 curl
sudo timedatectl set-timezone Asia/Seoul     # 크론 시각이 한국 시간이 되게
```

- 파이는 **정품 전원 어댑터**를 쓰세요. 전력이 약하면 브라우저·영상 작업 중에 멈춥니다.
- 파이에서 무거운 작업(브라우저·ffmpeg)은 한 번에 하나만 돌도록 코드가 잠금을 겁니다. 손으로 돌릴 때도 `nice -n 19`를 붙이세요.

---

## 2. Claude Code 설치·로그인

원고는 `claude -p`(Claude Code)로 씁니다. **Claude Pro 이상 구독**이 필요합니다.

```bash
curl -fsSL https://claude.ai/install.sh | bash   # 설치 (공식 설치 스크립트)
claude                                           # 처음 한 번: 브라우저로 로그인 → 끝나면 /exit
claude setup-token                               # 크론용 장기 토큰 → 출력값을 7단계 .env 에
```

- 설치 위치(`~/.local/bin`)가 크론 `PATH`에 들어 있어야 합니다 (`deploy/crontab` 맨 위).
- 설치 방법은 바뀔 수 있으니 막히면 Claude Code 공식 문서를 확인하세요.

---

## 3. GitHub: 레포 포크 + 미디어 레포

### 3-1. 이 레포 포크·클론

1. GitHub에서 이 레포 → **Fork** (내 계정으로 복사).
2. 파이에서:
   ```bash
   sudo apt install -y gh
   gh auth login                 # GitHub.com → HTTPS → 브라우저 로그인
   gh auth setup-git             # git push 가 gh 로그인을 쓰게
   git config --global user.name  "<아무 이름>"
   git config --global user.email "<GitHub noreply 메일 등>"

   cd ~
   git clone https://github.com/<내 아이디>/instagram-auto-uploader.git
   cd instagram-auto-uploader
   python3 -m venv .venv
   .venv/bin/pip install -r requirements.txt
   .venv/bin/python -m playwright install --with-deps chromium
   ```
   > ⚠️ `.venv`를 지우고 다시 만들었다면 **playwright install 도 다시** 해야 합니다. 안 하면 카드 생성이 조용히 전부 실패합니다.

### 3-2. 미디어 레포 (공개 URL 만들기)

인스타그램은 **공개 URL에 있는 파일**만 가져갑니다. 그래서 이미지·영상을 GitHub Pages에 잠깐 올립니다.

1. GitHub → **New repository** → 이름 예: `ig-media` → **Public** → *Add a README* 체크 → Create.
2. 그 레포 → **Settings → Pages** → Source: **Deploy from a branch** → Branch: `main` / `(root)` → Save.
3. 1~2분 뒤 `https://<내 아이디>.github.io/ig-media/` 가 열리면 성공.
4. 파이에서 업로더 폴더 안에 클론:
   ```bash
   git clone https://github.com/<내 아이디>/ig-media.git media-repo
   ```
5. 7단계에서 `config.yaml`의 `media.pages_base`를 `https://<내 아이디>.github.io/ig-media` 로 바꿉니다.

> 게시가 끝난 파일은 7일 뒤 히스토리째 지웁니다 (`cleanup`). 공개 레포이므로 **올리면 안 되는 파일은 넣지 마세요.**

---

## 4. 노션: 통합 만들고 표 만들기

1. https://www.notion.so/profile/integrations → **새 통합(New integration)**
   - 유형: **내부(Internal)**, 워크스페이스: 내 워크스페이스, 이름: 예 `ig-uploader`
   - 저장 후 **내부 통합 시크릿**(`ntn_…`)을 복사 → 7단계 `.env`의 `NOTION_TOKEN`
2. 노션에 빈 페이지를 하나 만듭니다 (예: `📷 인스타 자동화`).
3. 그 페이지 오른쪽 위 **`···` → 연결(Connections) → 연결 추가** → 방금 만든 통합 선택.
4. 7단계에서 `.env`를 채운 다음 아래를 실행합니다 (8단계에서 해도 됨):
   ```bash
   .venv/bin/python -m uploader notion-setup "<그 페이지 URL>"   # 게시물 표
   .venv/bin/python -m uploader notion-dashboard                  # 홈·기획표·아이디어 수신함·타임테이블
   ```

---

## 5. 인스타그램: 프로페셔널 계정 + 페이스북 페이지

1. **프로페셔널 계정으로 전환** — 인스타 앱 → 프로필 → ☰ → *계정 유형 및 도구* → **프로페셔널 계정으로 전환** → **비즈니스** 권장 (크리에이터도 게시는 됨).
2. **페이스북 페이지 만들기** — 페이스북 → 메뉴 → *페이지* → **새 페이지 만들기** (이름은 인스타 계정명과 같게).
3. **인스타와 페이지 연결** — 인스타 앱 → *프로필 편집* → **페이지** → 방금 만든 페이지 연결.
   (또는 Meta Business Suite → 설정 → Instagram 계정 → 연결)
4. 확인: 페이스북 페이지 설정에서 *연결된 계정*에 인스타가 보이면 됩니다.

> 메뉴 이름은 앱 버전에 따라 조금 다를 수 있습니다. 핵심은 "프로페셔널 계정" + "연결된 페이스북 페이지" 두 가지입니다.

---

## 6. Make: 게시 시나리오

자세한 화면 순서는 **[docs/make.md](make.md)** 에 있습니다. 요약:

1. https://www.make.com 가입 (무료 플랜).
2. **Create a new scenario** → 첫 모듈 **Webhooks → Custom webhook** → 주소 복사 → 7단계 `.env`의 `MAKE_WEBHOOK_URL`.
   > 🔒 이 주소를 아는 사람은 누구나 게시를 시킬 수 있습니다. 비밀로 두세요.
3. **Router** → `kind` 값별 경로 3개: `IMAGE` / `CAROUSEL` / `REELS` → 각각 *Instagram for Business* 게시 모듈.
   - 첫 모듈에서 **Create a connection** → 페이스북 로그인 → 5단계에서 연결한 **페이지** 선택.
4. 각 경로 끝에 **Webhook response** `{"id": "{{게시 모듈 ID}}"}` — **이게 없으면 업로더가 실패로 처리**합니다.
5. 스케줄 **Immediately** → **ON**.

---

## 7. .env · config.yaml 채우기

### 7-1. `.env` (비밀 값 — 절대 커밋하지 않음)

```bash
cp .env.example .env
nano .env
```

| 키 | 필수 | 어디서 |
|---|---|---|
| `NOTION_TOKEN` | ✅ | 4단계 통합 시크릿 |
| `MAKE_WEBHOOK_URL` | ✅ | 6단계 웹훅 주소 |
| `CLAUDE_CODE_OAUTH_TOKEN` | 권장 | 2단계 `claude setup-token` 출력 |
| `TYPECAST_API_KEY` | 선택 | typecast.ai 가입 → 내 정보 → API 키 |
| `PIXABAY_API_KEY` | 선택 | pixabay.com/api/docs 로그인 후 페이지에 보이는 키 |
| `FILM_SSH_HOST` | 선택 | 10단계 윈도우 PC (`user@100.x.x.x`) |
| `IG_USER_ID`, `IG_ACCESS_TOKEN` | — | Make 대신 공식 API(`mode: graph`)를 쓸 때만 |

> `.env`는 `.gitignore`에 있어서 커밋되지 않습니다. 화면 공유·캡처할 때도 값이 보이지 않게 조심하세요.

### 7-2. `config.yaml` (★ 표시된 곳)

```yaml
media:
  repo_dir: media-repo
  pages_base: https://<내 아이디>.github.io/ig-media   # ★

instagram:
  enabled: true
  mode: make

auto_approve: []        # 처음엔 비워서 전부 노션에서 직접 승인. 익숙해지면 ["*"] (전부 자동, 싫은 것만 반려)

film:
  enabled: false        # ★ 윈도우 PC가 없으면 false (카드 릴스로 만듦)
```

- `sources:` 의 `lab-wars`, `agent-office` 는 **원래 계정 전용**입니다. 지우거나 무시하세요 (크론에서 부르지 않으면 안 돕니다).
- 증시(`market:*`) 게시물도 원래 계정 전용입니다. 9단계에서 크론 줄을 지웁니다.

---

## 8. 점검 → 첫 게시물 → 크론 등록

### 8-1. 점검

```bash
.venv/bin/python -m uploader doctor
```

```
✅ Python 3.12
✅ ffmpeg
✅ 한글 폰트
✅ claude (Claude Code)
✅ Playwright 브라우저
✅ .env NOTION_TOKEN
❌ .env MAKE_WEBHOOK_URL 없음
     → Make 시나리오 웹훅 주소 (docs/make.md)
...
고칠 것 1개 (⚠️ 는 없어도 돌아감)
```

❌가 0개가 될 때까지 고칩니다. 비밀 값은 출력되지 않으니 캡처해서 물어봐도 됩니다.

### 8-2. 첫 게시물 (손으로)

```bash
nice -n 19 .venv/bin/python -m uploader topic "휴머노이드 로봇 최신 동향 5가지"
```

1. 노션 게시물 표에 **초안**이 생기면 미리보기를 확인합니다.
2. 상태를 **승인**으로 바꿉니다.
3. `.venv/bin/python -m uploader sync` → 1~3분 뒤 인스타에 올라가고 노션 상태가 **게시됨**이 되면 성공.
4. 실패하면 노션 '오류' 칸과 Make의 **History**를 봅니다 (docs/make.md 맨 아래 표).

### 8-3. 크론 등록 (자동으로 돌게)

`deploy/crontab`을 내 환경에 맞게 고칩니다.

```bash
sed -i "s#/home/gichan#$HOME#g" deploy/crontab     # 경로를 내 홈으로
nano deploy/crontab                                 # 필요 없는 줄 앞에 # (증시 4줄, backup, refresh-token 등)
crontab deploy/crontab                              # ⚠️ 기존 crontab을 덮어씀. 있으면 crontab -l 로 먼저 백업
.venv/bin/python -m uploader doctor                 # '크론' 항목 ✅ 확인
```

꼭 남길 줄: `sync`(매분, 게시), `plan`(5분마다, 기획표 실행), `cleanup`(새벽 정리).
`news`(속보 감시)는 9단계에서 소재를 바꾼 뒤에 켜세요.

---

## 9. 내 주제로 바꾸기

### 9-1. 노션 기획표에 시리즈 넣기 (코드 수정 없음)

노션 **🧭 시리즈 기획** 표에 행을 추가합니다.

| 칸 | 예시 |
|---|---|
| 이름 | 이번 주 로봇 뉴스 5 |
| 상태 | 새 요청 → Claude가 규칙을 다듬어 '검토 대기'로 → 확인 후 **사용** |
| 주기 · 요일 · 게시 시각 | 매주 · 일 · 12:00 |
| 릴스 | 비움 = 캐러셀, `대신` = 릴스만, `월 18:00` = 캐러셀 + 다음 날 릴스 |
| 메모 | "IEEE Spectrum, The Robot Report에서 이번 주 소식 5개. 공식 출처만." |

이것만으로 매주 웹 조사 → 카드 → 초안이 자동으로 만들어집니다.

### 9-2. 속보 감시 소재 바꾸기 (코드 수정)

`uploader/newswatch.py`의 `FEEDS` 목록이 감시할 RSS입니다. AI 매체를 로봇 매체로 바꿉니다. 예:

```python
FEEDS = [
    ("IEEE Spectrum Robotics", "https://spectrum.ieee.org/feeds/topic/robotics.rss", "feed"),
    ("The Robot Report", "https://www.therobotreport.com/feed/", "feed"),
    ("arXiv cs.RO", "https://rss.arxiv.org/rss/cs.RO", "feed"),
]
```

같은 파일의 판단 프롬프트(무엇이 '속보'인지)와 `SERIES_TITLE`도 로봇에 맞게 고칩니다. 주소는 바뀔 수 있으니 브라우저로 열어 확인하세요.

### 9-3. 디자인·캡션

- 카드 색: `uploader/themes.py`, 카드 템플릿: `uploader/cards/`
- 캡션 원칙(해시태그 5개, 영어 요약 등): `uploader/caption.py`
- 고친 뒤 `python -m uploader check-cards` 로 최근 게시물을 새 템플릿으로 다시 찍어 겹침·잘림 확인

> ⚠️ **저작권** — 다른 회사의 로봇 영상·사진을 그대로 쓰지 마세요. 표지 사진은 Pixabay(무료 라이선스), 나머지는 코드로 그린 카드를 씁니다.

---

## 10. (선택) 영상 릴스용 윈도우 PC

카드 릴스 대신 캐릭터 애니메이션 영상을 만들고 싶을 때만 합니다. 난도가 높으니 **1~9단계가 한 달쯤 안정적으로 돈 뒤**에 하세요.

1. 파이와 윈도우 PC 둘 다 **Tailscale** 설치·같은 계정 로그인 (https://tailscale.com, 무료).
2. 윈도우: *설정 → 시스템 → 선택적 기능* → **OpenSSH 서버** 설치·시작, 파이의 SSH 공개키를 `authorized_keys`에 등록.
3. 윈도우에 Claude Code와 영상 제작 플러그인을 설치하고 로그인.
4. `.env`의 `FILM_SSH_HOST=<윈도우 사용자>@<윈도우의 Tailscale IP>`, `config.yaml`의 `film.enabled: true`.
5. 영상이 실패하거나 늦으면 자동으로 카드 릴스로 대신합니다 (`uploader/film.py`).

> `uploader/film.py`·`backup.py`에는 윈도우 경로(`C:\Users\USER\…`)가 들어 있습니다. 윈도우 사용자 이름이 다르면 그 부분을 고치세요.

---

## 문제 해결

| 증상 | 원인 | 할 일 |
|---|---|---|
| 아무것도 안 만들어짐 | 크론 미등록·경로 틀림 | `doctor`, `tail -50 data/cron.log` |
| `Executable doesn't exist ... ms-playwright` | venv 재설치 후 브라우저 없음 | `.venv/bin/python -m playwright install --with-deps chromium` |
| `claude` 관련 실패 | 로그인 만료 | `claude setup-token` → `.env` 갱신 |
| 노션에 초안이 안 생김 | 페이지에 통합 연결 안 함 | 4단계 3번 |
| 승인했는데 안 올라감 | 예약 시각 전 / Make 꺼짐 | 노션 '예약' 칸, Make 시나리오 ON |
| `Make 응답에 id 없음` | Webhook response 모듈 없음 | docs/make.md 3번 |
| 한글이 □로 나옴 | 한글 폰트 없음 | `sudo apt install fonts-noto-cjk` |
| 파이가 멈춤·재부팅 | 전력 부족 | 정품 어댑터, 무거운 작업 동시 실행 금지 |

로그: `data/cron.log`(크론), `data/uploader.log`(전체). 실패한 게시물은 노션 '오류' 칸에도 남습니다.
