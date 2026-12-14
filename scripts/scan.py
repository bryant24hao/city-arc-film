#!/usr/bin/env python3
# Copyright (C) 2026 bryant24hao and contributors
# SPDX-License-Identifier: AGPL-3.0-only
"""Estimate shot boundaries from a local clip. Frame intervals are [start, end)."""
import argparse
import json
import operator
import re
import statistics
import subprocess as sp
import tempfile
from fractions import Fraction
from pathlib import Path


def mean_abs(a, b):
    return sum(map(abs, map(operator.sub, a, b))) / len(a)


def analyze(path, index):
    # Let FFmpeg preserve display order and presentation timestamps, including gaps.
    cmd = ["ffmpeg", "-nostdin", "-hide_banner", "-nostats", "-v", "info",
           "-protocol_whitelist", "file", "-copyts", "-i", str(path), "-map", f"0:{index}",
           "-vf", "scale=160:90:flags=area,format=rgb24,showinfo", "-fps_mode", "passthrough",
           "-f", "rawvideo", "-"]
    full, center, across = [0.], [0.], [0.]
    prev = older = None
    with tempfile.TemporaryFile() as log:
        with sp.Popen(cmd, stdout=sp.PIPE, stderr=log) as proc:
            while True:
                raw = proc.stdout.read(160 * 90 * 3)
                if not raw:
                    break
                if len(raw) != 160 * 90 * 3:
                    raise SystemExit("Incomplete frame in reference")
                roi = b"".join(raw[(y*160+48)*3:(y*160+112)*3] for y in range(29, 53))
                if prev is not None:
                    full.append(mean_abs(prev, raw))
                    center.append(mean_abs(prev_roi, roi))
                    # A flash may go straight back to the previous scene.
                    across.append(mean_abs(older, raw) if older and full[-2] > 4 else 255.)
                older, prev, prev_roi = prev, raw, roi
        log.seek(0)
        pts = []
        for line in log:
            if b"showinfo" not in line:
                continue
            match = re.search(rb"\bpts_time:([-+.\deE]+)", line)
            if match:
                pts.append(float(match[1]))
                duration = re.search(rb"\bduration_time:([-+.\deE]+)", line)
        if proc.returncode or not pts or len(pts) != len(full):
            log.seek(max(0, log.tell()-800))
            raise SystemExit("Cannot pair decoded frames with PTS.\n" + log.read().decode(errors="replace"))
    return pts, (float(duration[1]) if duration else 0.), full, center, across


def decisions(full, center, across, threshold):
    def baseline(series, i):
        return statistics.median(series[max(1, i-3):i] + series[i+1:i+4] or [0.])

    for i in range(1, len(full)):
        g, c = full[i], center[i]
        if max(g, c) < threshold * .25:
            continue
        bg, bc = baseline(full, i), baseline(center, i)
        flash = (i + 1 < len(full) and across[i+1] < .23 * min(g, full[i+1])) or (
            i > 1 and across[i] < .23 * min(g, full[i-1]))
        if flash:
            reason, keep = "flash-or-single-frame", False
        elif g >= threshold:
            keep = g > 1.8*bg
            reason = "hard-cut" if keep else "sustained-motion"
        elif c >= .32*threshold and c > 4*bc and c > 1.9*g:
            reason, keep = "center-change", True
        elif g >= .42*threshold and g > 4*bg:
            reason, keep = "low-contrast-cut", True
        elif g >= .75*threshold and g > 1.3*bg or c > 4*bc and c > 1.4*g:
            reason, keep = "weak-peak", False
        else:
            continue
        yield i, dict(reason=reason, selected=keep, mad=round(g, 2), center_mad=round(c, 2),
                      nearby_mad=round(bg, 2), nearby_center_mad=round(bc, 2))


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("reference", type=Path)
    p.add_argument("-o", "--output", type=Path, required=True)
    p.add_argument("--threshold", type=float, default=25., help="RGB mean absolute difference (0–255)")
    p.add_argument("--fps", type=Fraction, help="output frame grid, e.g. 25 or 30000/1001")
    p.add_argument("--origin", type=float, help="PTS in seconds corresponding to frame zero")
    for option in ("--add", "--drop"):
        p.add_argument(option, type=lambda s: set(map(int, s.split(","))), default=set(),
                       help="comma-separated output frames to add or remove after review")
    a = p.parse_args()
    path = a.reference.resolve()
    if not path.is_file() or a.output.resolve() == path:
        p.error("Use a local video file and a different JSON destination")
    if not 0 < a.threshold <= 255 or (a.fps is not None and a.fps <= 0):
        p.error("Invalid threshold or frame rate")
    streams = json.loads(sp.check_output(["ffprobe", "-v", "error", "-protocol_whitelist", "file",
        "-show_streams", "-of", "json", str(path)]))["streams"]
    video = next((s for s in streams if s["codec_type"] == "video" and
                  not s.get("disposition", {}).get("attached_pic")), None)
    if not video:
        p.error("No video stream")
    audio = next((s for s in streams if s["codec_type"] == "audio"), {})
    sound = float(audio["start_time"]) if audio.get("start_time") not in (None, "N/A") else None
    pts, duration, full, center, across = analyze(path, video["index"])
    gaps = [b-x for x, b in zip(pts, pts[1:])]
    rates = [Fraction(video[k]) for k in ("avg_frame_rate", "r_frame_rate")
             if video.get(k) not in (None, "N/A", "0/0", "0/1")]
    if not rates and a.fps is None:
        p.error("Missing frame rate. Supply --fps")
    rate = a.fps or rates[0]
    fps = float(rate)
    origin = a.origin
    if origin is None:
        first = min(pts[0], sound) if sound is not None else pts[0]
        origin = 0. if 0 <= first <= .1 else first
    # Keep a small leading video delay on the audio clock. Never count packets as frames.
    end = round((pts[-1] - origin + (duration or (statistics.median(gaps) if gaps else 1/fps))) * fps)
    if end < 1 or a.add & a.drop or any(n <= 0 or n >= end for n in a.add | a.drop):
        p.error("Check --origin, --add and --drop against the output duration")
    cuts = {0, end} | a.add
    candidates = []
    for i, item in decisions(full, center, across, a.threshold):
        f = round((pts[i] - origin) * fps)
        if not 0 < f < end:
            continue
        item.update(frame=f, source_index=i, pts_s=pts[i])
        if f in a.add | a.drop:
            item.update(selected=f in a.add, manual=True)
        if item["selected"]:
            cuts.add(f)
        candidates.append(item)
    report = dict(fps=int(rate) if rate.denominator == 1 else fps, fps_exact=str(rate),
                  end_frame=end, cuts=sorted(cuts), decoded_frames=len(pts), origin_s=origin,
                  video_start_s=pts[0], audio_start_s=sound, threshold=a.threshold,
                  irregular_or_resampled=any(abs(g*fps-1) > .08 for g in gaps),
                  added=sorted(a.add), dropped=sorted(a.drop), candidates=candidates)
    a.output.parent.mkdir(parents=True, exist_ok=True)
    try:
        with a.output.open("x", encoding="utf-8") as fp:
            print(json.dumps(report, indent=2), file=fp)
    except FileExistsError:
        p.error("Use a new JSON output filename.")
    print(f"{len(cuts)-1} proposed shots at {rate} fps. Review candidate source_index ± 1 and A/V origin.")
    if report["irregular_or_resampled"]:
        print("Timing is irregular or resampled. Source PTS was rounded onto the chosen frame grid.")


if __name__ == "__main__":
    main()
