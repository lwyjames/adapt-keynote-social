"""Create a 2 s geometry chart and a 3 s silent result without external assets."""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess
import sys

def make(folder):
    folder.mkdir(parents=True,exist_ok=False)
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
