#!/usr/bin/env python3
# Copyright (C) 2026 bryant24hao and contributors
# SPDX-License-Identifier: AGPL-3.0-only
"""Build a self-contained, printable arc storyboard from local plates and a frame timeline."""
import argparse
import array
import math
import base64
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import sys
sys.dont_write_bytecode = True
from arc import series_audio, series_timing


def thumbnail(path):
    """Accept only raster files. Pass bytes to FFmpeg, never an input URL."""
    buf = path.read_bytes()
    if buf.startswith(b"\xff\xd8\xff"):
        codec, mime = "mjpeg", "jpeg"
    elif buf.startswith(b"\x89PNG\r\n\x1a\n"):
        codec = mime = "png"
    elif buf.startswith(b"RIFF") and buf[8:12] == b"WEBP":
        codec = mime = "webp"
    else:
        raise ValueError("仅支持 JPG、PNG 和 WebP 底图")
    if len(buf) > 160000 and shutil.which("ffmpeg"):
        cmd = ["ffmpeg", "-nostdin", "-loglevel", "error", "-protocol_whitelist", "pipe",
               "-f", "image2pipe", "-c:v", codec, "-i", "pipe:0", "-frames:v", "1",
               "-vf", "scale=min(1280\\,iw):-2:flags=lanczos", "-q:v", "3",
               "-f", "image2pipe", "-c:v", "mjpeg", "pipe:1"]
        res = subprocess.run(cmd, input=buf, capture_output=True, timeout=30)
        if res.returncode == 0 and res.stdout:
            mime, buf = "jpeg", res.stdout
    return mime, buf


def waveform(audio, count=1200):
    """Use actual, normalized RMS values. If FFmpeg is absent show cut boundaries only."""
    if not shutil.which("ffmpeg"):
        return []
    cmd = ["ffmpeg", "-nostdin", "-v", "error", "-protocol_whitelist", "file",
           "-i", str(audio), "-map", "0:a:0", "-ar", "12000", "-ac", "1", "-f", "s16le", "-"]
    pcm = array.array("h")
    try:
        pcm.frombytes(subprocess.check_output(cmd, timeout=25))
    except (OSError, subprocess.SubprocessError):
        return []
    if sys.byteorder == "big":
        pcm.byteswap()
    rms = []
    for i in range(count):
        window = pcm[i*len(pcm)//count:(i+1)*len(pcm)//count]
        rms.append(math.sqrt(sum(x*x for x in window)/max(1,len(window))))
    top = max(1, sorted(rms)[int(.995*count)])
    return [min(255,round(255*(x/top)**.74)) for x in rms]


def read_project(project, silent=False):
    obj = json.loads(project.read_text(encoding="utf-8-sig"))
    fps, end, shots = obj["fps"], obj["end_frame"], obj["shots"]
    if type(fps) not in (int,float) or not 0 < fps <= 240 or type(end) is not int or end<=0 or not shots:
        raise ValueError("fps 须为正数，end_frame 须为正整数，分镜不能为空")
    data = dict(title=obj.get("title") or obj.get("place") or "城市的弧度",
                title_en=obj.get("title_en"), fps=fps, end=end, shots=[], images=[])
    series_timing(obj)
    audio = None if silent else series_audio(obj)
    if audio is not None and not silent:
        data["wave"] = waveform(audio)
        data["sound"] = "data:audio/mp4;base64," + base64.b64encode(audio.read_bytes()).decode()
    root, seen, cache = project.parent, {}, {}
    last = -1
    for i, raw in enumerate(shots, 1):
        start = raw["start"]
        if type(start) is not int or not last < start < end or (i == 1 and start != 0):
            raise ValueError(f"第 {i} 镜起始帧有误，首镜从 0 开始，后续须严格递增且小于 end_frame")
        last = start
        row = {k: str(raw.get(k) or "") for k in ("zh", "en", "note", "role", "ink")}
        row.update(start=start, image=-1)
        if raw.get("plate"):
            src = Path(raw["plate"])
            path = (root / src).resolve()
            if src.is_absolute() or root not in path.parents:
                raise ValueError(f"第 {i} 镜底图必须位于项目内并使用相对路径")
            if not path.is_file():
                print(f"第 {i} 镜缺图，将显示弧线示意", file=sys.stderr)
            elif path not in cache:
                mime, buf = thumbnail(path)
                digest = hashlib.sha256(buf).digest()
                if digest not in seen:
                    seen[digest] = len(data["images"])
                    url = "data:image/" + mime + ";base64," + base64.b64encode(buf).decode()
                    data["images"].append(url)
                cache[path] = seen[digest]
            row["image"] = cache.get(path, -1)
        data["shots"].append(row)
    return data


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("project", type=Path)
    cli.add_argument("html", type=Path)
    cli.add_argument("--silent", action="store_true", help="不在分镜页嵌入音轨")
    args = cli.parse_args()
    if args.html.exists():
        cli.error("请选择未使用的 HTML 文件名")
    if args.html.suffix.lower() != ".html" or args.html.resolve() == args.project.resolve():
        cli.error("请指定独立的 .html 输出文件")
    try:
        data = read_project(args.project.resolve(), args.silent)
    except (KeyError, TypeError, OSError, ValueError, subprocess.TimeoutExpired) as e:
        cli.error(str(e))
    # No raw markup, local paths, source URLs or production prompts are needed in a viewing copy.
    payload = json.dumps(data, ensure_ascii=False, separators=(",", ":")).replace("<", "\\u003c")
    args.html.parent.mkdir(parents=True, exist_ok=True)
    template = (Path(__file__).resolve().parent.parent/"assets/board.html").read_text(encoding="utf-8")
    with args.html.open("x", encoding="utf-8") as page:
        page.write(template.replace("__DATA__", payload))
    print(f"{args.html}  ·  {len(data['shots'])} 镜  ·  {len(data['images'])} 张底图")


if __name__ == "__main__":
    main()
