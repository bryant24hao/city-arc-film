# Copyright (C) 2026 bryant24hao and contributors
# SPDX-License-Identifier: AGPL-3.0-only
"""Exercise the packaged CLI using Python's standard library."""
import base64
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
ASSETS = ROOT / "assets"
SAMPLE = ASSETS / "anhui" / "project.json"


class CityArcTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.work = Path(tmp.name)

    def cli(self, script, *args, success=True):
        result = subprocess.run(
            [sys.executable, "-B", "-X", "utf8", ROOT / "scripts" / script, *args],
            cwd=self.work, capture_output=True, text=True, encoding="utf-8", timeout=60,
        )
        self.assertEqual(result.returncode == 0, success, result.stdout + result.stderr)

    def test_locked_timeline(self):
        plan = self.work / "new project.json"
        self.cli("arc.py", "new", plan, "--place", "泉州", "--slogan", "欢迎来泉州")
        self.cli("arc.py", "check", plan, "--lang", "clean")
        data = json.loads(plan.read_text(encoding="utf-8"))
        shots = data["shots"]
        self.assertEqual((data["sync"], data["fps"], data["end_frame"]), ("qiong", 25, 500))
        self.assertEqual(len(shots), 39)
        self.assertEqual([s["start"] for s in shots[-3:]], [395, 400, 433])
        self.assertEqual([s["role"] for s in shots[-2:]], ["hero", "tagline"])
        self.assertEqual(shots[-1]["zh"], "欢迎来泉州")
        shots[1]["start"] += 1
        plan.write_text(json.dumps(data), encoding="utf-8")
        self.cli("arc.py", "check", plan, "--lang", "clean", success=False)

    def test_sample_captions(self):
        for lang, hero, end in [
            ("zh", "黄山迎客松", "皖美如画·迎客天下"),
            ("en", "Huangshan Greeting Pine", "Picturesque Anhui Welcomes the World"),
        ]:
            with self.subTest(lang=lang):
                self.cli("arc.py", "check", SAMPLE, "--lang", lang, "--images")
                path = self.work / (lang + ".srt")
                self.cli("arc.py", "srt", SAMPLE, "--lang", lang, "-o", path)
                text = path.read_text(encoding="utf-8").strip()
                self.assertIn("00:00:16,000 --> 00:00:17,320\n" + hero, text)
                self.assertTrue(text.endswith("00:00:17,320 --> 00:00:20,000\n" + end))

    def test_board_audio(self):
        meta = json.loads((ASSETS / "rhythm.json").read_text(encoding="utf-8"))
        music = (ASSETS / "qiong.m4a").read_bytes()
        self.assertEqual(hashlib.sha256(music).hexdigest(), meta["file_sha256"])
        plan = self.work / "plan.json"
        self.cli("arc.py", "new", plan, "--place", "泉州")
        for silent in (True, False):
            path = self.work / f"board-{silent}.html"
            self.cli("board.py", plan, path, *(["--silent"] if silent else []))
            html = path.read_text(encoding="utf-8")
            payload = json.loads(html.split('id="payload">', 1)[1].split("</script>", 1)[0])
            self.assertEqual([s["start"] for s in payload["shots"]], meta["cuts"][:-1])
            self.assertEqual(html.count("data:audio/"), int(not silent))
            if silent:
                self.assertNotIn("sound", payload)
                self.assertNotIn("wave", payload)
            else:
                sound = base64.b64decode(payload["sound"].split(",", 1)[1], validate=True)
                self.assertEqual(hashlib.sha256(sound).hexdigest(), meta["file_sha256"])


if __name__ == "__main__":
    unittest.main()
