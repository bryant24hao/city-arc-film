# 项目格式与分镜

`S` 指向技能根目录。基础脚本使用 Python 3.9+ 标准库。分析和渲染需要 FFmpeg、FFprobe。分镜页有 FFmpeg 时会自动缩小内嵌预览图。弧线对齐额外用 Node 18+，无需 npm。

## 选择节奏

- 默认运行 `arc.py new`，不传 `--timing`。它将新城市绑定到 [内置时间表](../assets/rhythm.json) 和原创配乐《穹》。25 fps 共 500 帧，39 镜，最短 5 帧。400 帧切入片尾形象，433 帧换落款。保留每镜的 `start`，为最后两镜填入当地标志和口号。未给出口号时可用地名落款。
- `sync` 为 `qiong` 的项目会检查帧率、片长、全部边界和音频文件。旧项目没有此字段时，只有完全匹配系列时间表才会自动采用该配乐。用户明确要求更换节奏时，在副本中改为 `"sync": "custom"` 或用下方命令新建自定义项目，单独选音源。
- 仅在另选参考片时执行下方分析。没有文件先主动找制作方的作品页与可用素材，记录版本、时长、帧率和声音署名。只读到文章或第三方时码时标为粗估。

```sh
python3 "$S/scripts/scan.py" reference.mp4 -o work/timing.json
python3 "$S/scripts/arc.py" new work/film/project.json --place 泉州 --timing work/timing.json
```

`scan.py` 按显示时间戳比较整帧及文字区域。打开 `candidates` 中可疑帧及前后各一帧复核。`source_index` 是解码帧序号，`frame` 是成片帧号。不要把闪光、单帧插入和连续运动混为一谈。检查 `audio_start_s`、`video_start_s` 和 `origin_s`。片头视频落后声音一帧时，不能把第一幅画面强行当作两者的共同零点。`--origin` 可指定成片零点对应的源秒数。手工改动用 `--add 32,58` 或 `--drop 212` 指定成片帧号，仅在复核后使用。源为可变帧率时，保留 PTS，明确 `--fps` 映射产生的取整。`cuts` 从 0 开始，含片尾独占边界，不能漏掉最后一镜。

自定义节奏时也能自行写时间表，例如 `{"fps":25,"end_frame":100,"cuts":[0,32,68,100]}`。按重音、换气和停顿切，避免只按平均 BPM 平分。

## 填写 project.json

`new` 创建时间轴骨架，在新项目中编辑它。顶层 `place`、`title`、`fps`、`end_frame` 与 `shots` 必填，`title_en` 为英文片名。非整数帧率另写 `fps_exact` 如 `"30000/1001"`，`fps` 使用对应数值。修改帧率时同步更新这两项。每镜由本镜起点到下一镜起点，最后一镜止于 `end_frame`，左闭右开。

| 每镜字段 | 填写方式 |
|---|---|
| `start` | 整数帧号，首镜 0，严格递增 |
| `zh`、`en` | 该版要显示的短标题。先做中文时英文可留空。相邻同名导出 SRT 时合并 |
| `role` | `scene` 常规、`detail` 细节、`hero` 片尾主视觉、`tagline` 落款。片尾可共用底图 |
| `plate` | 相对项目文件的本地无字 JPG、PNG 或 WebP 路径。分镜缺图可留空，渲染前应为对齐的 16:9 单图 |
| `ink` | `dark` 深色字，`light` 浅色字 |
| `motion` | 选下列动效名。`hold` 可做静帧或另配 `camera` |
| `note` | 给观众看的动作或转场说明，避免写提示词或工作日志 |
| `source`、`prompt` | 可选，资料链接和比 note 更具体的生成指令。二者不会写入 HTML |
| `camera` | 可选数组 [沿弧位移, 起始倍率, 结束倍率, 扫光强度]。位移范围 ±300，倍率 1–2，强度 0–2。以 1280 宽画幅计算 |

例如 `"motion":"bronze","camera":[24,1.08,1.05,0.7]`。让图像边界有足够余量。特写连续切时把位移减小，观察两侧是否拉丝。

- `dawn mist sunrise` 适合起光、云雾和日出收尾。`sunrise` 预设太阳在正中弧顶。`river` 的行舟在右侧。`rail` 需要车身已贴合轨道。
- `rain jade bronze paper ink iron theatre coil jewel` 表现细雨或不同材质的扫光。`drum fan pearls lantern compass` 对应震动、扇褶、珠光、灯纸和转盘。
- `paper-match clay-match` 成对使用，需原图局部位置吻合。`drop tea pastry soup` 适合露珠、茶叶、酥皮和热汽。它们是特定取景下的效果，换场景先检查遮挡。位置不合时改预设或改渲染器副本。

## 生成与复核

```sh
P=work/film/project.json
python3 "$S/scripts/arc.py" check "$P"
python3 "$S/scripts/arc.py" prompts "$P" -o work/prompts.json
python3 "$S/scripts/board.py" "$P" outputs/分镜.html
python3 "$S/scripts/arc.py" srt "$P" --lang zh -o outputs/中文.srt
python3 "$S/scripts/arc.py" srt "$P" --lang en -o outputs/英文.srt
```

仅执行需要的命令。使用新文件名保存修订。`board.py` 会将 [审片页模板](../assets/board.html)、画面与系列配乐合成一份离线 HTML。交付生成后的单文件。若环境有 FFmpeg，时间轴绘出实际音轨的响度变化和每镜边界。无声或缺少波形数据时仅显示切点。如需不含音频的网页，生成时传 `--silent`。

- 点击画面或播放键，播放器以音频时钟驱动切镜。波形可拖动定位，左右键逐帧，上下键换镜。快切段可用倍速与单镜循环检查。按 G 显示弧线与题字中心线，L 切换单镜循环，F 切换全屏，M 静音。
- 镜头目录支持列表和网格，按 / 搜索镜号或名称。英文填齐后才显示英文选项。“仅落款”对应 none，“无字”对应 clean。
- 打印时保留当前题字模式，输出白底双栏全镜分镜，隐藏播放器、搜索过滤与参考线。网页预演速度受设备影响，严格卡点用成片验收。
