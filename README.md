# 社媒动画

用两秒方框原片练习竖屏剪辑，只改开场字幕。

**[下载候选安装包 ZIP](https://github.com/lwyjames/adapt-keynote-social/raw/refs/heads/main/downloads/adapt-keynote-social-20261229-rc1.zip)**　·　**[工作流指导书](docs/workflow-guide.md)**

无需 GitHub 账号。下载后保留完整 ZIP。此包已做离线检查，ChatGPT 和 WorkBuddy 的实际导入均待验证。

### 1　选择你使用的平台

- [ChatGPT](https://help.openai.com/en/articles/20001066-skills-in-chatgpt)　插件（Plugins）→ Skills → 添加（Add）→ 从电脑上传。确认来源可信，按提示选包，查看扫描结果。
- [WorkBuddy](https://www.codebuddy.cn/docs/workbuddy/From-Beginner-to-Expert-Guide/Function-Description/Skills-Market)　技能 → 添加技能 → 上传技能。导入后在“已安装”里确认已开启。

找不到上传入口，先确认账号权限。若平台不接受这个 ZIP，保留提示和文件名反馈给维护者。不用反复下载或手动改包。

### 2　第一次使用

新开对话，选择「社媒动画」。若只显示英文，找 `adapt-keynote-social`。发送下面这句，有调用提示时核对名称。

```text
原片长 2 秒，开始只有空框，第 0.75 秒出现色块。请给我一份三秒竖屏分镜。先看空框里出现色块，再停一下，最后慢放回看。开头字幕用“看方框里”，第二句用“颜色出现了”。先给我时间安排，再等我确认。
```

### 3　第一次修改

在同一对话接着发。

```text
把第一条字幕“看方框里”改为“留意方框内”。第二条字幕、画面顺序、停留和片长都不变。保留初版。上一步拿到的是分镜就给新版分镜，拿到的是预览就给新版预览。
```

两版都是 3 秒。只换第一条字幕，后半段仍为“颜色出现了”。想生成预览，请看指导书。

**练习素材**　[下载 2 秒原片](https://github.com/lwyjames/adapt-keynote-social/raw/refs/heads/main/docs/practice/source.mp4) · [看 3 秒初版](https://github.com/lwyjames/adapt-keynote-social/raw/refs/heads/main/docs/practice/first.mp4) · [看改字幕版](https://github.com/lwyjames/adapt-keynote-social/raw/refs/heads/main/docs/practice/second.mp4)

## 更多用法和本地运行说明

从可核对的产品变化出发，为竖屏观看单独编排开场、操作与结果。把整个目录交给支持本地 Skill 的环境，使用 [SKILL.md](SKILL.md) 规划创意。若只做分镜或剪辑表，无需安装浏览器或其他 Skill。

需要源码时，选 main 分支的 Code → Download ZIP。源码包和上面的单项候选包用途不同。仅阅读指导书或做文字练习，无需配置本地制作工具。

## 本地运行练习

可先提问「我有一个点按以后切换状态的两秒演示，先给一个静音也能看懂的开场，再安排原速、定格和复看。」只有文字时应明确哪些秒段仍待核对。

本地试跑需 Python 3.10+、Playwright 和 Chromium，演示样例及 MP4 读写还需系统提供 FFmpeg、ffprobe 与 libx264，中文标题需本机中文字体。先审阅脚本，在独立环境从本目录运行。首次安装依赖通常需联网。已有可用 Chromium 时可指定 CHROMIUM_PATH。

```sh
python3 -m pip install -r requirements.txt
python3 -m playwright install chromium
python3 examples/check.py work/first
```

样例先检查运行环境，再生成测试片。默认输出在 work/first/result。重试时若目录已存在，会自动使用带编号的新目录。请把下文的 work/first 替换为实际显示的目录。将 work/first/plan.json 另存为 work/first/plan-v02.json，只改新计划的第一条字幕，再执行下面第一条命令。无需准备产品素材、账户声线或上游工程。

```sh
python3 scripts/render.py work/first/plan-v02.json --video work/first/chart.mp4 --out work/second --width 360 --mp4
python3 scripts/render.py plan.json --master master.html --out work/screen --width 360
python3 scripts/render.py stage-plan.json --stage stage.html --out work/stage --width 540 --mp4
```

后两条用于自备的合规 HTML 与对应计划，任选其一。见[来源与计划](references/screen-source.md)及[制作边界](references/production.md)。输出 preview.html、map.csv、render.json，有字幕时输出 captions.srt，结构化母版另有 usage.json，选择 --mp4 时输出 silent.mp4。全程不改变输入文件。发布前另核真实画面、声明与授权。

在 Windows 已启用的 Python 环境中，可将命令里的 `python3` 换成 `python`。要验证修改，请保留首版并换一个新的输出目录。

[更新记录](CHANGELOG.md) · [维护者 · 发行核查与复测示例](docs/release-checklist.md)
