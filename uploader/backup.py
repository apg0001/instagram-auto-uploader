"""상태 DB 백업 — 매일 밤 data/state.db 사본을 윈도우 PC(.env FILM_SSH_HOST)로 보낸다.

예약·게시 기록·노션 DB id·영상 작업 대기열이 여기에만 있어서, 파이 디스크가 고장 나면 다 사라진다.
sqlite 백업 API로 쓰는 중에도 일관된 사본을 만들고, 비밀값(ig_token)은 지운 뒤 보낸다. .env 는 보내지 않는다.
윈도우 쪽 C:/Users/USER/backups/ig-uploader/state-YYYYMMDD.db, keep 일 지난 것은 지운다.
"""
from __future__ import annotations

import logging
import sqlite3
import tempfile
import time
from datetime import datetime
from pathlib import Path
from typing import TYPE_CHECKING

from . import film

if TYPE_CHECKING:
    from .pipeline import Pipeline

log = logging.getLogger("uploader")

REMOTE_DIR = "C:/Users/USER/backups/ig-uploader"
SECRET_KEYS = ("ig_token",)


def snapshot(src: sqlite3.Connection, out: Path) -> Path:
    """쓰는 중에도 안전한 사본 + 비밀값 제거."""
    dst = sqlite3.connect(out)
    try:
        src.backup(dst)
        dst.executemany("DELETE FROM kv WHERE key = ?", [(k,) for k in SECRET_KEYS])
        dst.commit()
        dst.execute("VACUUM")
    finally:
        dst.close()
    return out


def run(pl: Pipeline, keep_days: int = 14) -> str:
    if not film.host():
        raise RuntimeError("FILM_SSH_HOST 없음 — 백업할 윈도우 PC가 없음")
    name = f"state-{datetime.now(pl.tz):%Y%m%d}.db"
    with tempfile.TemporaryDirectory() as tmp:
        f = snapshot(pl.db.conn, Path(tmp) / name)
        film.ssh(f"New-Item -ItemType Directory -Force -Path '{REMOTE_DIR}' | Out-Null")
        film.scp([str(f)], f"{film.host()}:{REMOTE_DIR}/{name}")
    film.ssh(f"Get-ChildItem '{REMOTE_DIR}' -Filter 'state-*.db' | "
             f"Where-Object {{ $_.LastWriteTime -lt (Get-Date).AddDays(-{int(keep_days)}) }} | Remove-Item")
    pl.db.kv_set("last_backup", str(time.time()))
    log.info("백업 완료 %s/%s", REMOTE_DIR, name)
    return name
