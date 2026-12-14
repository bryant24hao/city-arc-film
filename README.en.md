# City Arc Film · 城市的弧度

[中文](README.md) · [20-second film](https://github.com/bryant24hao/city-arc-film/releases/latest/download/anhui-720p.mp4) · [Offline storyboard](https://github.com/bryant24hao/city-arc-film/releases/latest/download/anhui-storyboard.html) · [Download the Skill](https://github.com/bryant24hao/city-arc-film/releases/latest/download/city-arc-film.zip)

<p>
  <img width="32%" alt="A sea of clouds on Huangshan" src="assets/anhui/plates/01.jpg">
  <img width="32%" alt="The rim of a bowl of Huainan beef soup" src="assets/anhui/plates/24.jpg">
  <img width="32%" alt="The Greeting Pine on Huangshan" src="assets/anhui/plates/25.jpg">
</p>

At 15.80 seconds, steam rises from a bowl. Five frames later the rim becomes a cloud bank beneath a pine. The entire film follows this curve through 39 shots of Anhui.

Build a hometown film with an offline storyboard, English or Chinese titles, a 20-second score and a frame-accurate renderer. Give [SKILL.md](SKILL.md) to a compatible assistant or use the command line. The included example runs locally with no account or model API.

## Quick start

Use Python 3.9+ for the storyboard. FFmpeg adds waveform analysis and smaller preview images. Save the generated HTML file locally, then open it in a browser. Press Space to play, G for the guide, L to loop and the arrow keys to change frames or shots.

```sh
git clone https://github.com/bryant24hao/city-arc-film.git
cd city-arc-film
python3 scripts/arc.py check assets/anhui/project.json --lang en --images
python3 scripts/board.py assets/anhui/project.json outputs/anhui.html
```

Rendering also requires FFmpeg with libx264, FFprobe, clang++ with C++20 support, FreeType and either freetype-config or pkg-config. Tested on macOS. Set a custom font with `--font /path/to/font.ttf` and optionally `--face 0`.

```sh
P=assets/anhui/project.json
python3 scripts/render.py "$P" outputs/anhui.mp4 --height 720 --lang en
python3 scripts/audit.py "$P" outputs/anhui.mp4 --height 720 --sheet outputs/shots.jpg
```

Choose 720, 1080 or 2160 for height, and `zh`, `en`, `none` (Chinese end title only) or `clean` (no titles). Use a fresh filename for each run. To replace the score, render with `--audio my-music.wav`, audit with `--other-audio` and generate the board with `--silent`.

## Make a new film

```sh
python3 scripts/arc.py new work/town/project.json --place Quanzhou --slogan Quanzhou
python3 scripts/board.py work/town/project.json outputs/draft.html
```

Edit the project title and the fields `zh`, `en`, `note` and `plate` for each shot. Provide local 16:9 images relative to the project folder. The guide runs through (0,438), (640,349) and (1280,438) on a 1280 × 720 canvas. Titles center on (640,297). Keep the `start` values to preserve the rhythm. The landmark appears at frame 400 and the closing line at frame 433. The 500-frame film ends at 20 seconds.

The sample uses 38 AI concept images. Its final image has been upscaled to 4K. Other images are scaled for UHD output. The original soundtrack, *Qiong*, is synthesized locally. Rebuild it with NumPy 2 and FFmpeg using `python3 scripts/score.py work/score`. See [asset notes](ASSETS.md) and [production notes](references/production.md) in Chinese. Run the tests with `python3 -B -m unittest discover -s tests -v`.

## License

Copyright (C) 2026 bryant24hao and contributors. Distributed under [GNU AGPL version 3 only](LICENSE.md), SPDX **AGPL-3.0-only**, without warranty. This covers the project materials the authors can license, including the sample assets. Commercial use is allowed. See sections 5, 6 and 13 for redistribution and source obligations, including when users interact with a modified version over a network. Running the software alone does not automatically license a film made with your own content under the AGPL. Check section 2 if your output incorporates covered material.
