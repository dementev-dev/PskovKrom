"""Два коротких показа без подсказок и сверка света из готовых облётов v2.1.

    python scripts/flyover_pick.py

Нужны ffmpeg и ffprobe. Исходные ролики в media/progress, результат в media/renders/pick.
"""
import json
import os
import subprocess
from pathlib import Path

MEDIA = Path(__file__).resolve().parents[1] / "media"
OUT = MEDIA / "renders" / "pick"
FPS = 24
# Отрезки [начало, конец) в секундах исходника. На 73–76 с обзор закрывают кроны.
CUTS = [(1, 5), (11, 16), (32, 38), (48, 52), (85, 90)]
FRAMES = sum(end - start for start, end in CUTS) * FPS


def check_video(path, frames):
    result = subprocess.check_output([
        "ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries",
        "stream=width,height,r_frame_rate,nb_frames", "-of", "json", path,
    ])
    video = json.loads(result)["streams"][0]
    if (video["width"], video["height"], video["r_frame_rate"], int(video["nb_frames"])) != (1920, 1080, "24/1", frames):
        raise ValueError(f"{path}: неожиданные параметры видео {video}")


def cut(source, output):
    ranges = "+".join(f"between(n,{start * FPS},{end * FPS - 1})" for start, end in CUTS)
    filters = f"select='{ranges}',setpts=N/({FPS}*TB),fade=out:s={FRAMES - 12}:n=11"
    subprocess.run([
        "ffmpeg", "-v", "error", "-xerror", "-y", "-i", source, "-vf", filters, "-an", "-map_metadata", "-1",
        "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "18", "-movflags", "+faststart", output,
    ], check=True)
    check_video(output, FRAMES)


def compare(day, sunset):
    # Середина каждого отрезка. Подписи находятся за пределами кадра.
    frames = []
    offset = 0
    for start, end in CUTS:
        length = (end - start) * FPS
        frames.append(f"eq(n,{offset + length // 2})")
        offset += length
    column = f"select='{'+'.join(frames)}',scale=800:450,tile=1x{len(CUTS)}:padding=6:color=0x162535"
    font = Path(os.environ.get("WINDIR", "C:/Windows")) / "Fonts/segoeui.ttf"
    face = "fontfile='" + font.as_posix().replace(":", r"\:") + "'" if font.is_file() else "font=sans"
    header = f"pad=iw+4:ih+72:0:72:0x162535,drawtext={face}:fontsize=32:y=16:x=22:fontcolor=white"
    graph = (f"[0:v]{column},{header}:text='01   /   День'[left];"
             f"[1:v]{column},{header}:text='02   /   Закат'[right];[left][right]hstack")
    subprocess.run([
        "ffmpeg", "-v", "error", "-xerror", "-y", "-i", day, "-i", sunset, "-filter_complex", graph,
        "-frames:v", "1", "-q:v", "2", OUT / "compare.jpg",
    ], check=True)


def main():
    sources = [MEDIA / "progress" / f"2026-09-27_flyover_v21_1080_{light}.mp4" for light in ("day", "sunset")]
    for source in sources:
        check_video(source, 90 * FPS)
    OUT.mkdir(parents=True, exist_ok=True)
    for i, source in enumerate(sources, 1):
        cut(source, OUT / f"{i:02}.mp4")
    compare(OUT / "01.mp4", OUT / "02.mp4")
    print(f"{OUT}: 01.mp4, 02.mp4 по {FRAMES} кадров, compare.jpg")


if __name__ == "__main__":
    main()
