# 制片与验收

## 可直接运行的安徽样例

从工作区运行。`S` 是技能所在目录。渲染依赖 Python 3.9+、FFmpeg（含 libx264 与 AAC）、FFprobe、clang++（支持 C++20）、FreeType 及 freetype-config 或 pkg-config。默认在 macOS 找宋体和 Baskerville，Linux 可用 Noto Serif CJK 和 DejaVu Serif。缺字体时用 `--font 字体路径 --face 字体集合序号` 指定。缺字会中止导出。

```sh
P="$S/assets/anhui/project.json"
python3 "$S/scripts/arc.py" check "$P" --lang zh --images
python3 "$S/scripts/board.py" "$P" work/anhui-board.html
python3 "$S/scripts/render.py" "$P" work/anhui.mp4 --lang zh --height 720
python3 "$S/scripts/audit.py" "$P" work/anhui.mp4 --height 720 --sheet work/anhui-check.jpg
```

安徽样例含 38 张 AI 概念底图和 39 镜时间表。每张图都可替换。完整的 20 秒配乐为《穹》，合成源码在 [score.py](../scripts/score.py)。样例引用的地名和文物请在正式宣传前另行核实。

## 声音与卡点

默认使用 `assets/qiong.m4a`，48 kHz 双声道 AAC，文件和音频摘要记录在 [rhythm.json](../assets/rhythm.json)。默认分镜和成片使用同一个音频文件。生成分镜时会把配乐嵌入 HTML。选用自己的音乐时请确保有适当权限。

默认无需声音参数。只有用户明确要求变化时才覆盖默认设置。自定义时间表需明确选用以下一种声音方式。

- `--silent` 做无音轨试切。对应验片也加 `--silent`。
- `--audio mix.wav` 重新编码为 AAC，验片传 `--other-audio`。时长不足会在末尾补静音，过长则截断。更换音乐时用 `board.py --silent` 避免分镜误用系列音乐，另渲染有声试片。
- `--audio-copy mix.m4a` 将首条 AAC 音轨原样封装，适合已可用且与片长相同、起点为零的原混音。也接受含匹配 AAC 轨的本地 MP4。检查封装延迟与音画起点，避免覆盖原片的拟音。只修整末尾编码填充的时长。验片也传同一参数，整条 AAC 数据流的 SHA-256 相同且包时间戳吻合后才说明原声一致。声音起点不同或无同一条音频时，报告差异，不把重新编码写成直接拷贝。

## 画面

`render.py` 按项目逐镜生成影像。它以已统一弧线的静态底图为基础，按极坐标运镜、云雾、反光、雨滴和粒子等程序效果合成。需要真实人物表演、复杂转身或新视角时，另拍或生成对应镜头，按同一时间表剪入。程序渲染器只吃静态图。不同版本都从无字源图重新排字，不在烧录过文字的成片上盖字。

- `--lang zh` 中文，`en` 英文，`none` 仅保留中文落款，`clean` 连落款也不显示。`--height` 选 720、1080 或 2160。默认 720p 试切，正片显式传 2160。请求英文时逐个检查专名和字宽。
- 渲染器会在目标文件夹创建临时目录，结束时清理。每张独立 4K 底图约占 25 MB 临时空间。`--threads 2` 可降低内存占用。默认 H.264 High、CRF 14、BT.709、方形像素，强制每镜首帧可寻址。可用 `--crf 18` 生成轻量版。
- 4K 首选足够细节的原图。若底图较小，未传模型时只做 Lanczos 缩放。macOS 可选 `--model /本地路径/realesr-general-x4v3.pth`。搭配已有 PyTorch、NumPy 的 Python 和系统 Accelerate。模型取自 [Real-ESRGAN 上游发布页](https://github.com/xinntao/Real-ESRGAN/releases/tag/v0.2.5.0)，只接受脚本中校验过的权重。开关不会自动下载。先对纹理和人文符号做小样，超分会推测细节。控制台报告 SR、普通放大、原尺寸或缩小数量。
- 成片的字形、灯光和粒子按选定尺寸生成。普通放大和超分都不等同于原生 4K 拍摄。需要更清晰的主视觉时优先换源图。

## 新片导出与验片

```sh
P=work/film/project.json
python3 "$S/scripts/arc.py" check "$P" --lang zh --images
python3 "$S/scripts/render.py" "$P" work/master.mp4 --lang zh --height 2160
python3 "$S/scripts/audit.py" "$P" work/master.mp4 --height 2160 --sheet work/check.jpg
```

逐项比较定稿时间表、参考片复核后的 `cuts` 与项目所有 `start` 加 `end_frame`，包括首帧和尾帧边界。`audit.py` 检查全片解码、显示时间戳、声画时长、尺寸、每镜首帧、帧间变化与异常峰值。关键帧只能证明编码器放置了索引。弱变化需复核镜头前后各一帧。联系表用于查看整体跳动和重复。再用播放器按 100% 查边缘、文字、暗部色带、松枝遮挡，听片头和收尾，检查最后一帧。只交付已核对的版本。
