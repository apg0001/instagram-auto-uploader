import subprocess
from types import SimpleNamespace

from uploader import doctor
from uploader.config import Config


def cfg(**raw):
    base = {"media": {"repo_dir": "media-repo", "pages_base": "https://me.github.io/ig-media"},
            "instagram": {"enabled": True, "mode": "make"}, "caption": {"command": ["claude"]},
            "notion": {"api_version": "2022-06-28"}, "film": {"enabled": False}}
    return Config({**base, **raw})


def marks(checks):
    return {c.name: c.mark for c in checks}


def test_env_required_and_optional(monkeypatch):
    for k in ("NOTION_TOKEN", "MAKE_WEBHOOK_URL", "TYPECAST_API_KEY", "PIXABAY_API_KEY", "CLAUDE_CODE_OAUTH_TOKEN"):
        monkeypatch.delenv(k, raising=False)
    monkeypatch.setenv("NOTION_TOKEN", "secret-value")
    out = doctor.env_checks(cfg())
    m = marks(out)
    assert m[".env NOTION_TOKEN"] == doctor.OK
    assert m[".env MAKE_WEBHOOK_URL 없음"] == doctor.FAIL
    assert m[".env TYPECAST_API_KEY 없음"] == doctor.WARN
    assert not any("secret-value" in c.name + c.hint for c in out)  # 값은 절대 출력하지 않음


def test_film_needs_host_only_when_enabled(monkeypatch):
    monkeypatch.delenv("FILM_SSH_HOST", raising=False)
    assert ".env FILM_SSH_HOST 없음" not in marks(doctor.env_checks(cfg()))
    assert marks(doctor.env_checks(cfg(film={"enabled": True})))[".env FILM_SSH_HOST 없음"] == doctor.FAIL


def test_media_pages_base_must_match_clone(tmp_path, monkeypatch):
    monkeypatch.setattr(doctor, "ROOT", tmp_path)
    c = cfg()
    monkeypatch.setattr(Config, "media_repo", property(lambda self: tmp_path / "media-repo"))
    assert doctor.media_checks(c)[0].mark == doctor.FAIL  # 클론 없음
    (tmp_path / "media-repo" / ".git").mkdir(parents=True)

    def remote(url):
        return lambda *a, **k: SimpleNamespace(stdout=url + "\n")
    monkeypatch.setattr(subprocess, "run", remote("https://github.com/me/ig-media.git"))
    assert doctor.media_checks(c)[0].mark == doctor.OK
    monkeypatch.setattr(subprocess, "run", remote("git@github.com:other/ig-media.git"))
    bad = doctor.media_checks(c)[0]
    assert bad.mark == doctor.FAIL and "other.github.io/ig-media" in bad.hint


def test_cron_check(monkeypatch, tmp_path):
    monkeypatch.setattr(doctor, "ROOT", tmp_path)
    monkeypatch.setattr(subprocess, "run", lambda *a, **k: SimpleNamespace(stdout=""))
    assert doctor.cron_check().mark == doctor.WARN
    tab = f"APP={tmp_path}\n* * * * * cd $APP && .venv/bin/python -m uploader sync\n"
    monkeypatch.setattr(subprocess, "run", lambda *a, **k: SimpleNamespace(stdout=tab))
    assert doctor.cron_check().mark == doctor.OK
    monkeypatch.setattr(subprocess, "run", lambda *a, **k: SimpleNamespace(stdout=tab.replace(str(tmp_path), "/home/x/app")))
    assert doctor.cron_check().mark == doctor.FAIL
