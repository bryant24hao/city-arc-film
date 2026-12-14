# 城市的弧度 · City Arc Film

**把家乡剪进同一道弧里。** 39 镜 · 20 秒 · 25 fps · 最高 4K · VibeCut.tv

[看安徽样片](https://github.com/bryant24hao/city-arc-film/releases/latest/download/anhui-720p.mp4) · [下载离线互动分镜](https://github.com/bryant24hao/city-arc-film/releases/latest/download/anhui-storyboard.html) · [下载完整 Skill](https://github.com/bryant24hao/city-arc-film/releases/latest/download/city-arc-film.zip) · [English](README.en.md)

<p>
  <img width="32%" alt="第 1 镜，黄山日出" src="assets/anhui/plates/01.jpg">
  <img width="32%" alt="第 37 镜，淮南牛肉汤" src="assets/anhui/plates/24.jpg">
  <img width="32%" alt="第 38 和第 39 镜，黄山迎客松" src="assets/anhui/plates/25.jpg">
</p>

黄山云海、徽州黛瓦、鱼灯和一碗牛肉汤，轮廓的最高点始终落在画面正中。15.80 秒，汤汽升起。五帧后，碗沿接成云海，迎客松从左侧伸出。17.32 秒，画面留下「皖美如画·迎客天下」。

这是一个能在本地运行的剪辑 Skill。仓库包含完整安徽项目、38 张无字底图、原创配乐《穹》及合成脚本、分镜生成器、双语字幕、渲染器和验片工具。可以交给支持 `SKILL.md` 的助手，也能直接使用命令行。运行内置样例无需模型、密钥或上传素材。

## 先看分镜

下载上方 HTML，保存后用浏览器打开。按空格播放，左右键逐帧，上下键切镜，G 显示弧线，L 循环当前镜头。可以切换中文、英文、仅落款和无字。分镜用静态图对照节奏，成片另有镜内运动、光线和粒子。

也可以从源码生成。以下命令在仓库根目录运行。使用 Python 3.9+，配有 FFmpeg 时会同时生成音频波形和压缩预览图。

```sh
git clone https://github.com/bryant24hao/city-arc-film.git
cd city-arc-film
python3 scripts/arc.py check assets/anhui/project.json --images
python3 scripts/board.py assets/anhui/project.json outputs/anhui.html
```

## 用 AI 助手改编

解压发布包，把整个 `city-arc-film` 文件夹交给助手，保留相对路径。也可以在工作区直接指向 [SKILL.md](SKILL.md)。已安装同名私人版时，请将两份目录分开，避免覆盖。

> 阅读 city-arc-film/SKILL.md。用我提供的泉州照片做一版 39 镜中文分镜。先选最能认出当地的远景、建筑、手艺和生活细节，找出每张图里能接上同一道弧的边缘。保留《穹》和切点。标出还缺哪些照片与待核实的地名。最后用开元寺双塔的远景收束，先交付离线 HTML。

新城市需要自己的素材。脚本可以生成提示词和缺图示意，不会自动向外部服务请求图片。

## 导出并验片

本地渲染需要带 libx264 的 FFmpeg、FFprobe、支持 C++20 的 clang++、FreeType、freetype-config 或 pkg-config，以及相应字体。macOS 可用 Xcode Command Line Tools 和 Homebrew 的 `ffmpeg freetype pkgconf`。Linux 可指定 Noto CJK 等字体。运行前确认这些依赖在本机可用。

```sh
P=assets/anhui/project.json
python3 scripts/render.py "$P" outputs/anhui.mp4 --lang zh --height 720
python3 scripts/audit.py "$P" outputs/anhui.mp4 --height 720 --sheet outputs/shots.jpg
```

验片会完整解码 500 帧，对照 39 个镜头起点、音频数据和时间戳。对弱变化或意外峰值会提示人工复看。使用新文件名再次导出。

| 想做什么 | 参数或命令 |
| --- | --- |
| 4K 输出 | `--height 2160`，另有 720 和 1080。预留约 1 GB 临时空间及成片空间 |
| 调整题字 | `--lang zh` 中文，`en` 英文，`none` 仅中文落款，`clean` 无字 |
| 自选字体 | `--font /path/to/font.ttf`，字体集合可补 `--face 0` |
| 换音乐 | 渲染时传 `--audio music.wav`，验片时传 `--other-audio`，分镜用 `--silent` |
| 无声试切 | 分镜、渲染和验片均可加 `--silent` |
| 英文字幕 | `python3 scripts/arc.py srt assets/anhui/project.json --lang en -o outputs/en.srt` |

## 新建自己的城市

```sh
python3 scripts/arc.py new work/town/project.json --place 泉州 --slogan '泉州'
python3 scripts/board.py work/town/project.json outputs/town-draft.html
```

编辑新项目中的 `zh`、`en`、`note` 和 `plate`，把 16∶9 无字底图放在项目文件夹内。保持 `start` 帧号不变。按 1280 × 720 设计时，轮廓经过 (0,438)、(640,349)、(1280,438)，题字中心在 (640,297)。用几张新图先试一段，确认主体在切镜时不会跳动。

- [选景、构图和弧线对齐](references/direction.md) · 可选对齐工具需要 Node.js 18+
- [项目结构、分镜、时间表和提示词](references/project.md)
- [高清渲染、声音和验收](references/production.md)
- [示例来源和配乐重建](ASSETS.md)

## 许可

Copyright (C) 2026 bryant24hao and contributors. 本项目按 [GNU AGPL 第 3 版](LICENSE.md) 发布，标识为 **AGPL-3.0-only**，不附带担保。可商用。分发修改版须遵守同一协议的许可和源码提供要求。若修改程序并让用户通过网络与该修改版交互，应显著提供让这些用户免费取得对应源码的方式。详见协议第 5、6、13 条。

仅运行本程序不会使你用自有素材制作的独立影片自动适用 AGPL。若成片包含本项目受保护的素材或程序，需按其实际内容判断。见[素材说明](ASSETS.md)和协议第 2 条。
