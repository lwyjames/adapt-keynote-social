# 来源与改版

优先核对用户指定版本、授权、设备方向和实际事件。保留一份独立源文件。结构化母版的 `screen-master/1` 解析器与演示动画公开提交 `578dcceb` 一致，随本目录提供。使用已有母版无需安装上游。

- `--master` 接受干净屏内 HTML，核对文件 SHA-256、设备、尺寸、片长、帧率和事件。`row` 可填实际 E 事件号或原始来源行。声明 `events` 和 `results` 时逐项对照。结果定格可引用刚结束的事件，保留至下一事件前。检查用量文件确认剪辑没有丢掉真实反馈。
- `--stage` 接受同版演示动画构建器的纯黑或纯白舞台 HTML，复用整个画面，原机位已在其中。`--video` 接受本地从零开始、方形像素的恒帧率 MP4，使用首个视频轨的实际帧。两者都按时间码引用，不虚构事件与分层。仅用有权处理的文件，渲染前先核安全与内容。未知 HTML 模板请从受信任的上游另导出 MP4。
- 三个入口都在 plan.json 填写 `sha256` 和 `sourceDuration`。可用 `python3 -c "import hashlib,pathlib,sys;print(hashlib.sha256(pathlib.Path(sys.argv[1]).read_bytes()).hexdigest())" 文件名` 取实际指纹。换版重查共同来源、被剪区间、复看、结果定格与相邻衔接。不要只换指纹跳过核对。

## 屏内母版的时间表

```json
{"sha256":"换成实际母版指纹","sourceDuration":2,"duration":2,"fps":30,
 "clips":[{"id":"P01-01","t":[0,1.5],"sources":[{"row":"E001","t":[0,1.5]}]},
          {"id":"P01-02","t":[1.5,2],"sources":[{"row":"E001","t":[1.5,1.5],"mode":"hold"}]}],
 "captions":[{"t":[0,1.5],"text":"看这一处变化"}]}
```

示例假设 E001 在前 1.5 秒内结束且之后保留其结果。`t` 均为秒，成片与源时域分开。传播行首尾相接、至少一帧、覆盖片长。默认 normal 原速，hold 使用相同源入出点，replay 只允许原速或减速。渲染时成片镜头和字幕边界须对齐帧，字幕最多两行。

只验结构化母版映射时，运行 `python3 scripts/cues.py plan.json --master master.html --out work/maps`。脚本也能检查不带指纹的草稿，允许空 sources 表示独立画面，允许多源，不能据此认定已实看。渲染使用完整绑定计划，每行仅一个源。多屏、独立剧情或额外机位须另做合成。


## 舞台 HTML 或 MP4 的时间表

下面的示例使用时长 2 秒、在第 1.5 秒已呈现结果的舞台文件。把 `sha256` 换成实际文件摘要，按源文件填写 `sourceDuration`。另存为 `stage-plan.json`。前 1.5 秒原速播放，接着保持该画面半秒。

```json
{"sha256":"换成实际舞台文件的摘要","sourceDuration":2,"duration":2,"fps":30,
 "clips":[{"id":"P01-01","t":[0,1.5],"sources":[{"row":"stage","t":[0,1.5]}]},
          {"id":"P01-02","t":[1.5,2],"sources":[{"row":"stage","t":[1.5,1.5],"mode":"hold"}]}],
 "captions":[{"t":[0,1.5],"text":"看这一处变化"}]}
```

```sh
python3 scripts/render.py stage-plan.json --stage stage.html --out work/stage-v01 --width 540 --mp4
```

如果使用 MP4，另存为 `video-plan.json`，将两个 `row` 换成 `video` 并更新摘要、时长及区间，确认实际画面和帧率。使用另一个空闲输出路径。

```sh
python3 scripts/render.py video-plan.json --video source.mp4 --out work/video-v01 --width 360 --mp4
```

两种成片都按时间码引用。不要填 `E001` 一类事件行，也不要在来源中加入 `events` 或 `results`。遇到“压平来源不可声明事件”时，检查是否误用了屏内母版的计划。

[返回工作流指导书](../docs/workflow-guide.md)
