"""Create a 2 s geometry chart and a 3 s silent result without external assets."""
import argparse
import hashlib
import os
import shutil
import json
from pathlib import Path
import subprocess
import sys

def preflight():
    missing = [name for name in ('ffmpeg', 'ffprobe') if not shutil.which(name)]
    if missing:
        raise SystemExit('缺少 ' + ', '.join(missing) + '。可先看 docs/practice 中的短片，或直接练习改分镜。')
    try:
        from playwright.sync_api import sync_playwright, Error
    except ImportError:
        raise SystemExit('未安装 Playwright。可先看 docs/practice 中的短片，制作环境见 README。')
    try:
        with sync_playwright() as pw:
            browser = pw.chromium.launch(executable_path=os.getenv('CHROMIUM_PATH') or None)
            browser.close()
    except (Error, OSError) as exc:
        raise SystemExit('无法启动 Chromium。可先看 docs/practice 中的短片。'
                         '制作时按 README 安装浏览器或核对 CHROMIUM_PATH。') from exc


def new_output(requested):
    for n in range(1, 1001):
        path = requested if n == 1 else requested.with_name(f'{requested.name}-{n:02d}')
        try:
            path.mkdir(parents=True, exist_ok=False)
        except FileExistsError:
            continue
        print(f'本次练习目录  {path}', flush=True)
        return path
    raise SystemExit('输出目录已占用，请另选目录。')


def make(folder):
    if not folder.name or folder.name == '..':
        raise SystemExit('请指定新目录名，例如 work/first。')
    preflight()
    folder = new_output(folder)
    source=folder/'chart.mp4'
    subprocess.run(['ffmpeg','-nostdin','-v','error','-f','lavfi','-i',
        'color=c=0x143353:s=288x432:r=24:d=2',
        '-vf',"drawbox=x=44:y=116:w=200:h=200:color=white:t=3,drawbox=x=72:y=144:w=144:h=144:color=0x56e7cb:t=fill:enable='gte(t,0.75)'",
        '-an','-c:v','libx264','-pix_fmt','yuv420p',source],check=True)
    data=dict(sha256=hashlib.sha256(source.read_bytes()).hexdigest(),duration=3,fps=24,
         sourceDuration=2,background='#101a29',clips=[
         dict(id='P01-01',t=[0,1.5],sources=[dict(row='chart',t=[0,1.5])]),
         dict(id='P02-01',t=[1.5,2],sources=[dict(row='chart',mode='hold',t=[1.5,1.5])]),
         dict(id='P03-01',t=[2,3],sources=[dict(row='chart',mode='replay',t=[.5,1])])],
         captions=[dict(t=[0,1.5],text='看方框里'),dict(t=[1.5,3],text='颜色出现了')])
    plan=folder/'plan.json'
    plan.write_text(json.dumps(data,ensure_ascii=False,indent=2),encoding='utf8')
    tool=Path(__file__).resolve().parents[1]/'scripts/render.py'
    subprocess.run([sys.executable,tool,plan,'--video',source,'--width','360',
                    '--mp4','--out',folder/'result'],check=True)

if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('out',type=Path)
    make(parser.parse_args().out)
