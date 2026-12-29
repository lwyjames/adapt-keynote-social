# 社媒动画

从可核对的产品变化出发，为竖屏观看单独编排开场、操作与结果。把整个目录交给支持本地 Skill 的环境，使用 [SKILL.md](SKILL.md) 规划创意。若只做分镜或剪辑表，无需安装浏览器或其他 Skill。

**[工作流指导书](docs/workflow-guide.md)**　用方框测试片练习，试改一句开场字幕。

## 第一次尝试

可先提问「我有一个点按以后切换状态的两秒演示，先给一个静音也能看懂的开场，再安排原速、定格和复看。」只有文字时应明确哪些秒段仍待核对。

本地试跑需 Python 3.10+、Playwright 和 Chromium，演示样例及 MP4 读写还需系统提供 FFmpeg、ffprobe 与 libx264，中文标题需本机中文字体。先审阅脚本，在独立环境从本目录运行。首次安装依赖通常需联网。已有可用 Chromium 时可指定 CHROMIUM_PATH。

```sh
python3 -m pip install -r requirements.txt
python3 -m playwright install chromium
python3 examples/check.py work/first
```

样例自动生成几何测试片及三段计划，输出在 work/first/result。将 work/first/plan.json 另存为 work/first/plan-v02.json，只改新计划的第一条字幕，再执行下面第一条命令。无需准备产品素材、账户声线或上游工程。

```sh
python3 scripts/render.py work/first/plan-v02.json --video work/first/chart.mp4 --out work/second --width 360 --mp4
python3 scripts/render.py plan.json --master master.html --out work/screen --width 360
python3 scripts/render.py stage-plan.json --stage stage.html --out work/stage --width 540 --mp4
```

后两条用于自备的合规 HTML 与对应计划，任选其一。见[来源与计划](references/screen-source.md)及[制作边界](references/production.md)。输出 preview.html、map.csv、render.json，有字幕时输出 captions.srt，结构化母版另有 usage.json，选择 --mp4 时输出 silent.mp4。全程不改变输入文件。发布前另核真实画面、声明与授权。

在 Windows 已启用的 Python 环境中，可将命令里的 `python3` 换成 `python`。要验证修改，请保留首版并换一个新的输出目录。

[更新记录](CHANGELOG.md) · [维护者 · 发行核查与复测示例](docs/release-checklist.md)
