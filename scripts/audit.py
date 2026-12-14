#!/usr/bin/env python3
# Copyright (C) 2026 bryant24hao and contributors
# SPDX-License-Identifier: AGPL-3.0-only
"""Audit an arc MP4 against its frame plan. Use --silent for a picture-only export."""
import argparse
import json
import operator
import statistics
import subprocess as sp
import sys
from fractions import Fraction
from pathlib import Path

sys.dont_write_bytecode = True
from arc import series_audio, series_timing

FF = ["ffmpeg", "-nostdin", "-n", "-v", "error", "-xerror", "-protocol_whitelist", "file"]


def require(ok, message):
    if not ok:
        raise SystemExit(message)


def aac_hash(path):
    # Strip ADTS framing when comparing a raw .aac file to AAC inside MP4.
    return sp.check_output(FF + ["-i", str(path), "-map", "0:a:0", "-c:a", "copy",
        "-bsf:a", "aac_adtstoasc", "-f", "hash", "-hash", "sha256", "-"], text=True).strip()


def decode(path, cuts, sheet, sound):
    # One complete decode. Split off the midpoint thumbnails before reducing the analysis stream.
    graph = "[0:v:0]"
    extra = []
    if sheet:
        require(sheet.suffix.lower() in {".jpg", ".jpeg", ".png"} and not sheet.exists(),
                "Use a new JPG or PNG path for --sheet.")
        sheet.parent.mkdir(parents=True, exist_ok=True)
        cols = min(5, len(cuts)-1)
        rows = (len(cuts)-2)//cols+1
        select = "+".join(f"eq(n,{(a+b)//2})" for a,b in zip(cuts, cuts[1:]))
        graph += (f"split[stats][pic];[pic]select='{select}',scale=384:216:flags=lanczos,"
                  f"tile={cols}x{rows}:padding=3:margin=3:color=0xedecea[sheet];[stats]")
        extra += ["-map", "[sheet]", "-frames:v", "1", "-q:v", "2", "-update", "1", str(sheet)]
    if sound:
        extra += ["-map", "0:a:0", "-f", "null", "-"]
    graph += "scale=160:90:flags=area,format=rgb24[low]"
    cmd = FF + ["-i", str(path), "-filter_complex", graph, "-map", "[low]",
                "-fps_mode", "passthrough", "-f", "rawvideo", "-"] + extra
    prev, scores = None, []
    size = 160*90*3
    with sp.Popen(cmd, stdout=sp.PIPE) as proc:
        while True:
            raw = proc.stdout.read(size)
            if not raw:
                break
            require(len(raw) == size, "Partial decoded frame")
            scores.append(sum(map(abs, map(operator.sub, raw, prev)))/size if prev else 0.)
            prev = raw
    require(proc.returncode == 0, "Full decode failed")
    require(len(scores) == cuts[-1], f"Decoded {len(scores)} frames, expected {cuts[-1]}")
    if sheet:
        require(sheet.stat().st_size > 0, "Contact sheet was not written")
    return scores


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("project", type=Path)
    p.add_argument("video", type=Path)
    p.add_argument("--height", type=int)
    p.add_argument("--sheet", type=Path)
    sound = p.add_mutually_exclusive_group()
    sound.add_argument("--audio-copy", type=Path, help="Compare with first AAC stream in this file")
    sound.add_argument("--silent", action="store_true")
    sound.add_argument("--other-audio", action="store_true", help="Check duration only for a replacement mix")
    a = p.parse_args()
    for f in (a.project, a.video, a.audio_copy):
        require(f is None or f.is_file(), f"Missing local file {f}")
    plan = json.loads(a.project.read_text(encoding="utf-8"))
    if series_timing(plan) and not (a.silent or a.other_audio or a.audio_copy):
        a.audio_copy = series_audio(plan)
        print("Qiong: checking all 38 cuts and the original soundtrack.")
    fps = Fraction(str(plan.get("fps_exact") or plan["fps"]))
    cuts = [s["start"] for s in plan["shots"]] + [plan["end_frame"]]
    require(fps > 0 and len(cuts) >= 2 and cuts[0] == 0 and all(type(i) is int for i in cuts)
            and all(x<y for x,y in zip(cuts,cuts[1:])), "Invalid frame plan")
    total = float(cuts[-1]/fps)
    path = a.video.resolve()
    info = json.loads(sp.check_output(["ffprobe", "-v", "error", "-protocol_whitelist", "file",
        "-show_packets", "-show_streams", "-show_format", "-show_entries",
        "packet=pts_time,flags,stream_index:stream=codec_type,index,width,height,avg_frame_rate,"
        "duration,start_time,codec_name:format=duration", "-of", "json", str(path)]))
    video = [s for s in info["streams"] if s["codec_type"] == "video"]
    audio = [s for s in info["streams"] if s["codec_type"] == "audio"]
    require(len(video)==1 and len(audio)==int(not a.silent),
            f"Found {len(video)} video and {len(audio)} audio tracks. Check --silent.")
    v = video[0]
    w,h = v["width"],v["height"]
    print(f"{w}x{h}, {v['avg_frame_rate']} fps, {v['duration']} s, audio {len(audio)}")
    require(w*9 == h*16 and (a.height is None or h == a.height), "Unexpected 16:9 output dimensions")
    require(abs(Fraction(v["avg_frame_rate"])-fps) < .0001, f"Expected {fps} fps")
    require(abs(float(v["duration"])-total)<.002 and abs(float(info["format"]["duration"])-total)<.03,
            f"Expected {total:.6f} s")
    if audio:
        require(abs(float(audio[0]["start_time"])) < .03 and abs(float(audio[0]["duration"])-total)<.03,
                "Audio timing does not cover the planned video")
    if a.audio_copy:
        require(audio[0]["codec_name"] == "aac", "Expected an AAC soundtrack")
        digest = aac_hash(path)
        require(digest == aac_hash(a.audio_copy.resolve()), "AAC packet SHA-256 mismatch")
        original = json.loads(sp.check_output(["ffprobe","-v","error","-protocol_whitelist","file",
            "-select_streams","a:0","-show_entries","packet=pts_time","-of","json",str(a.audio_copy.resolve())]))["packets"]
        dest = [x for x in info["packets"] if x["stream_index"]==audio[0]["index"]]
        require(len(original)==len(dest) and all(abs(float(x["pts_time"])-float(y["pts_time"])) < .00005
                for x,y in zip(original,dest)), "AAC packet time mismatch")
        print("AAC payload and packet times verified", digest)
    pts = sorted((float(x["pts_time"]), x["flags"]) for x in info["packets"]
                 if x["stream_index"] == v["index"])
    require(len(pts) == cuts[-1] and all(abs(t*float(fps)-i)<.05 for i,(t,_) in enumerate(pts)),
            f"Expected {cuts[-1]} video packets on a zero-based constant frame grid")
    expected = set(cuts[:-1])
    missing = sorted(i for i in expected if "K" not in pts[i][1])
    require(not missing, f"Missing forced keyframes at {missing}")
    scores = decode(path, cuts, a.sheet.resolve() if a.sheet else None, bool(audio))
    weak, extra = [], []
    for i,score in enumerate(scores[1:],1):
        base = statistics.median([scores[j] for j in range(max(1,i-3),min(i+4,len(scores)))
                                  if j != i and j not in expected] or [0.])
        if i in expected and score < max(1.,1.6*base):
            weak.append((i,round(score,2)))
        elif i not in expected and score > max(25.,4*base):
            extra.append(i)
    print(f"Decoded {len(scores)} frames. All {len(expected)} planned shot starts are keyframes.")
    if weak or extra:
        print("Review manually. Weak changes (frame, mean RGB difference)", weak,
              "Unexpected peaks", extra)
    else:
        print("Visible change detected at each planned cut.")


if __name__ == "__main__":
    try:
        main()
    except (OSError, sp.CalledProcessError, KeyError, TypeError, ValueError, ZeroDivisionError) as e:
        sys.exit(str(e))
