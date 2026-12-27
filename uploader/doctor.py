"""설치 점검 — 빠진 설정을 ✅/⚠️/❌ 로 알려 준다 (`python -m uploader doctor`).

처음 설치할 때, venv를 다시 만든 뒤, 뭔가 조용히 안 될 때 돌린다.
비밀 값은 절대 출력하지 않는다 (있는지만 본다). 네트워크 확인은 노션 토큰 하나뿐.
"""
from __future__ import annotations

import os
import shutil
import subprocess
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import requests

from .config import ROOT, Config

OK, WARN, FAIL = "✅", "⚠️", "❌"


@dataclass
class Check:
    mark: str
    name: str
    hint: str = ""


def env_checks(cfg: Config) -> list[Check]:
    """.env 키: 꼭 필요한 건 ❌, 있으면 좋은 건 ⚠️."""
    out: list[Check] = []

    def need(key: str, why: str, required: bool = True) -> None:
        if os.getenv(key):
            out.append(Check(OK, f".env {key}"))
        else:
            out.append(Check(FAIL if required else WARN, f".env {key} 없음", why))

    need("NOTION_TOKEN", "노션 통합 시크릿 (docs/setup.md 4단계)")
    if cfg.instagram.get("enabled"):
        if cfg.ig_mode == "make":
            need("MAKE_WEBHOOK_URL", "Make 시나리오 웹훅 주소 (docs/make.md)")
        else:
            need("IG_USER_ID", "Meta 앱에서 받은 인스타 사용자 ID")
            need("IG_ACCESS_TOKEN", "Meta 앱에서 받은 장기 토큰")
    else:
        out.append(Check(WARN, "instagram.enabled: false", "게시하지 않고 '승인'에서 기다림"))
    need("CLAUDE_CODE_OAUTH_TOKEN", "크론에서 claude 로그인이 풀리지 않게: `claude setup-token`", required=False)
    need("TYPECAST_API_KEY", "릴스 내레이션 (없으면 무료 edge-tts 음성)", required=False)
    need("PIXABAY_API_KEY", "카드 표지 사진 (없으면 사진 없는 표지)", required=False)
    if (cfg.raw.get("film") or {}).get("enabled"):
        need("FILM_SSH_HOST", "영상 릴스용 윈도우 PC (없으면 카드 릴스로 대체). 안 쓰면 config film.enabled: false")
    return out


def media_checks(cfg: Config) -> list[Check]:
    """미디어 레포 클론과 Pages 주소가 같은 계정·레포를 가리키는지."""
    repo, base = cfg.media_repo, str(cfg.media.get("pages_base", "")).rstrip("/")
    if not (repo / ".git").exists():
        return [Check(FAIL, f"미디어 레포 클론 없음 ({cfg.media['repo_dir']})",
                      "GitHub에 공개 레포를 만들고 Pages를 켠 뒤 git clone (docs/setup.md 3단계)")]
    try:
        remote = subprocess.run(["git", "-C", str(repo), "remote", "get-url", "origin"],
                                capture_output=True, text=True, timeout=10).stdout.strip()
    except (OSError, subprocess.SubprocessError):
        remote = ""
    owner_repo = remote.removesuffix(".git").split("github.com")[-1].strip(":/")
    if "/" in owner_repo:
        owner, name = owner_repo.split("/", 1)
        want = f"https://{owner.lower()}.github.io/{name}"
        if base.lower() != want.lower():
            return [Check(FAIL, "media.pages_base 가 클론한 레포와 다름", f"config.yaml media.pages_base: {want}")]
    return [Check(OK, "미디어 레포·Pages 주소")]


def tool_checks(cfg: Config) -> list[Check]:
    out: list[Check] = []
    v = sys.version_info
    out.append(Check(OK if v >= (3, 11) else FAIL, f"Python {v.major}.{v.minor}", "3.11 이상 필요"))
    out.append(Check(OK, "ffmpeg") if shutil.which("ffmpeg") else Check(FAIL, "ffmpeg 없음", "sudo apt install ffmpeg"))
    try:
        fonts = subprocess.run(["fc-list", ":lang=ko", "family"], capture_output=True, text=True, timeout=20).stdout
    except (OSError, subprocess.SubprocessError):
        fonts = ""
    out.append(Check(OK, "한글 폰트") if fonts.strip() else Check(FAIL, "한글 폰트 없음", "sudo apt install fonts-noto-cjk"))
    claude = (cfg.caption.get("command") or ["claude"])[0]
    out.append(Check(OK, f"{claude} (Claude Code)") if shutil.which(claude)
               else Check(FAIL, f"{claude} 없음", "Claude Code 설치 후 `claude` 로 로그인 (docs/setup.md 2단계)"))
    out.append(browser_check())
    return out


def browser_check() -> Check:
    """Playwright 브라우저가 실제로 뜨는지 (버전만 바뀌고 브라우저가 없으면 카드 생성이 전부 실패한다)."""
    try:
        from playwright.sync_api import sync_playwright
        with sync_playwright() as p:
            p.chromium.launch().close()
        return Check(OK, "Playwright 브라우저")
    except Exception as e:  # noqa: BLE001
        return Check(FAIL, "Playwright 브라우저가 안 뜸", f".venv/bin/python -m playwright install --with-deps chromium ({str(e)[:80]})")


def notion_checks(cfg: Config, db: Any) -> list[Check]:
    token = os.getenv("NOTION_TOKEN")
    if not token:
        return []
    try:
        r = requests.get("https://api.notion.com/v1/users/me", timeout=15,
                         headers={"Authorization": f"Bearer {token}", "Notion-Version": cfg.raw["notion"]["api_version"]})
        ok = r.status_code == 200
    except requests.RequestException:
        ok = False
    out = [Check(OK, "노션 토큰") if ok else Check(FAIL, "노션 토큰이 안 먹힘", "통합 시크릿을 다시 복사 (docs/setup.md 4단계)")]
    if not db.kv_get("notion_db_id"):
        out.append(Check(FAIL, "노션 게시물 표 없음", 'python -m uploader notion-setup "<노션 페이지 URL>"'))
    if not db.kv_get("notion_plan_db_id"):
        out.append(Check(WARN, "노션 기획표 없음", "python -m uploader notion-dashboard"))
    return out


def cron_check() -> Check:
    try:
        tab = subprocess.run(["crontab", "-l"], capture_output=True, text=True, timeout=10).stdout
    except (OSError, subprocess.SubprocessError):
        tab = ""
    if "uploader sync" not in tab:
        return Check(WARN, "크론 미설치", "경로를 고친 뒤 crontab deploy/crontab (docs/setup.md 7단계)")
    app = next((line.split("=", 1)[1].strip() for line in tab.splitlines() if line.startswith("APP=")), "")
    if app and Path(app).resolve() != ROOT:
        return Check(FAIL, f"크론 APP 경로가 다름 ({app})", f"deploy/crontab 의 APP={ROOT}")
    return Check(OK, "크론")


def run(cfg: Config, db: Any) -> int:
    checks = [*tool_checks(cfg), *env_checks(cfg), *media_checks(cfg), *notion_checks(cfg, db), cron_check()]
    for c in checks:
        print(f"{c.mark} {c.name}" + (f"\n     → {c.hint}" if c.hint and c.mark != OK else ""))
    bad = sum(c.mark == FAIL for c in checks)
    print(f"\n{'모두 준비됨' if not bad else f'고칠 것 {bad}개'} (⚠️ 는 없어도 돌아감)")
    return 1 if bad else 0
