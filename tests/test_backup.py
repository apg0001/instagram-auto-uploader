import sqlite3

from uploader import backup


def test_snapshot_copies_and_drops_secrets(tmp_path):
    src = sqlite3.connect(tmp_path / "state.db")
    src.execute("CREATE TABLE kv (key TEXT PRIMARY KEY, value TEXT)")
    src.executemany("INSERT INTO kv VALUES (?, ?)", [("notion_db_id", "abc"), ("ig_token", "secret")])
    src.commit()
    out = backup.snapshot(src, tmp_path / "copy.db")
    rows = dict(sqlite3.connect(out).execute("SELECT key, value FROM kv").fetchall())
    assert rows == {"notion_db_id": "abc"}
    assert dict(src.execute("SELECT key, value FROM kv").fetchall())["ig_token"] == "secret"  # 원본은 그대로
