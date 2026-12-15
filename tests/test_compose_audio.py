import shutil
import subprocess

import pytest
from PIL import Image

from uploader import bgm, compose, tts

pytestmark = pytest.mark.skipif(not shutil.which("ffmpeg"), reason="ffmpeg 없음")


def _mean_db(path) -> float:
    out = subprocess.run(["ffmpeg", "-i", str(path), "-af", "volumedetect", "-f", "null", "-"],
                         capture_output=True, text=True).stderr
    return float(out.split("mean_volume:")[1].split("dB")[0])


def test_bgm_survives_concat_and_prepend_cover(tmp_path):
    img = tmp_path / "c.jpg"
    Image.new("RGB", (1080, 1920), (200, 100, 50)).save(img)
    clip = tmp_path / "clip.mp4"
    compose.run_ffmpeg(["-loop", "1", "-t", "2", "-i", str(img), "-f", "lavfi", "-i", "anullsrc=r=44100:cl=stereo",
                        "-t", "2", "-c:v", "libx264", "-preset", "ultrafast", "-pix_fmt", "yuv420p", "-c:a", "aac", str(clip)])
    body = compose.concat([clip, clip], tmp_path / "body_silent.mp4")
    body = compose.replace_audio(body, bgm.write(4, 3, tmp_path / "m.wav"), tmp_path / "body.mp4")
    reel = compose.prepend_cover(body, img, tmp_path / "reel.mp4")
    assert _mean_db(reel) > -40  # 커버를 붙여도 BGM이 살아 있어야 한다


def test_cover_first_puts_cover_at_zero_and_keeps_sound(tmp_path):
    cover = tmp_path / "cover.jpg"
    Image.new("RGB", (1080, 1920), (240, 240, 240)).save(cover)
    dark = tmp_path / "dark.jpg"
    Image.new("RGB", (1080, 1920), (10, 10, 30)).save(dark)
    clip = tmp_path / "clip.mp4"  # 어두운 화면으로 시작하는 릴스 (페이드인 영상처럼)
    compose.run_ffmpeg(["-loop", "1", "-t", "2", "-i", str(dark), "-c:v", "libx264", "-preset", "ultrafast",
                        "-pix_fmt", "yuv420p", str(tmp_path / "v.mp4")])
    body = compose.replace_audio(tmp_path / "v.mp4", bgm.write(2, 3, tmp_path / "m.wav"), clip)
    assert not compose.starts_with(body, cover)
    out = compose.cover_first(body, cover, tmp_path / "out.mp4")
    assert compose.starts_with(out, cover)
    assert _mean_db(out) > -40
    assert tts.duration(out) >= tts.duration(body)  # 본편은 잘리지 않는다
