# 样例来源与复现

本仓库内本项目有权授权的代码、文档、原创配乐和示例工程素材统一采用 [AGPL-3.0-only](LICENSE.md)。外部参考链接、第三方标识及自备字体、模型与素材由各自权利人管理。仓库没有打包第三方字体、模型权重或参考广告音轨。

## 安徽图像

- `assets/anhui/plates/` 有 38 张 AI 概念底图，使用 OpenAI 图像生成工具制作，经过裁切、对齐和局部处理。黄山迎客松用于第 38 和 39 镜。最终题字、运镜与光效由渲染器添加。
- 24 张底图为 1280 × 720，13 张为 960 × 540，片尾底图经超分处理到 3840 × 2160。4K 指输出画幅。图像为艺术示意，建筑、文物细部及英文译名请在正式使用前核实。
- `project.json` 的 `source` 记录选题参考。文旅口号「皖美如画·迎客天下」用于安徽示例。本项目是独立创作，未声称由文旅机构或参考片制作方授权、出品或背书。
- 换城市时请自行准备可用的图片。分镜 HTML 会直接包含图片、题字和所选配乐，分享前请检查内容。

## 原创曲《穹》

`assets/qiong.m4a` 是 20 秒、48 kHz 的立体声 AAC 音轨。用 [score.py](scripts/score.py) 在本地从振荡器、噪声和混响合成，不依赖外部采样。一般使用直接读取随包音频，无需安装 NumPy。

若想研究音色或重新合成，准备 Python 3、NumPy 2 和 FFmpeg，指定一个尚不存在的输出目录。

```sh
python3 scripts/score.py work/score
python3 scripts/render.py assets/anhui/project.json outputs/score.mp4 --audio-copy work/score/qiong.m4a
python3 scripts/audit.py assets/anhui/project.json outputs/score.mp4 --audio-copy work/score/qiong.m4a
```

脚本保存工作母带和 20 秒发行版，最后 0.25 秒淡出。不同编码器和数值库版本的文件摘要可能不同。默认预设会核对随包音轨的 SHA-256。可用 `--audio` 或 `--audio-copy` 选择自己的配乐。

## 参考作品

弧线剪辑和 39 镜切点研究参考 [Mother-Made 的 Claude Opus 5.5 Launch](https://www.mother-made.studio/work/anthropic-opus)。逐镜短题字参考[潮汕版](https://x.com/xin_pai88825/status/2131961768876691662)。本包使用安徽示例画面和《穹》。所有工具均可在本地使用，不需要下载参考片。
