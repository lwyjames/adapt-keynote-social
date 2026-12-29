"""Build a silent 9:16 proof from one local source and a pinned plan."""
import argparse
import base64
from fractions import Fraction
import hashlib
import json
import math
import os
from pathlib import Path
import re
import subprocess as sp
import tempfile

from cues import compile_plan, require, link_screen, write_maps
from screen_master import MARK, unique_keys

ASSETS = Path(__file__).resolve().parents[1] / 'assets'
SCORE = '<script id="score" type="application/json">'
# Normalized official public templates, after removing the JSON payloads.
TEMPLATES = {
    'transparent':'98de351ae91b07c9779a6968d33af7a12718a677ecc5a98194a78e88e67982ef',
    '#000000':'46da2f0e697628e79d090e0f8f7501d94433d7c587a03ca80d06c01525c2122b',
    '#FFFFFF':'a6ad0cf3e4fd572d2599e1f1c433c89ba08ca268503ef81bae23fd590b717956',
}

def digest(path):
    h = hashlib.sha256()
    with path.open('rb') as f:
        for b in iter(lambda: f.read(1024*1024), b''):
            h.update(b)
    return h.hexdigest()

def payload(doc, marker, stub):
    require(doc.count(marker)==1,'模板数据区不唯一')
    head, rest = doc.split(marker)
    raw, end = rest.split('</script>',1)
    require('<' not in raw,'只接受已转义的内嵌数据')
    return head+marker+stub+'</script>'+end, json.loads(raw,object_pairs_hook=unique_keys)

def checked_html(source, is_master, duration):
    doc = source.read_text(encoding='utf-8-sig')
    shell, score = payload(doc, SCORE, '__SCORE__')
    w,h,bg = score['width'],score['height'],score['background']
    require(all(type(n) is int and 0<n<=8192 for n in (w,h)) and w*h<=20000000,'源画幅过大或无效')
    require(score['duration']==duration,'源时长不符')
    if is_master:
        shell, meta = payload(shell, MARK, '__META__')
        require(meta['screen']==[w,h] and meta['fps']==score['fps'] and bg=='transparent','屏内参数不符')
    else:
        require(bg in ('#000000','#FFFFFF'),'需要已支持的舞台')
    require(hashlib.sha256(shell.encode()).hexdigest()==TEMPLATES.get(bg),'未识别的播放器模板')
    for ref in score['assets'].values():
        require(re.fullmatch(r'data:image/(?:png|jpe?g|webp);base64,[A-Za-z0-9+/]+={0,2}',ref),
                '只接受内嵌静态位图')
    policy = """<meta http-equiv="Content-Security-Policy" content="default-src 'none'; script-src 'unsafe-inline'; style-src 'unsafe-inline'; img-src data:">"""
    return doc.replace('<title>',policy+'<title>',1),w,h

def schedule(plan,rows):
    fps = plan['fps']
    require(type(fps) is int and 1<=fps<=60,'帧率须为 1 到 60 的整数')
    require(len(rows)==len(plan['clips']) and all(row[6]!='external' for row in rows),'每镜限单一来源')
    require(1 <= round(plan['duration']*fps) <= 1800,'请将成片分为不超过 1800 帧的短段')
    caps = plan.get('captions',[])
    for t in [t for item in plan['clips']+caps for t in item['t']]:
        require(abs(t*fps-round(t*fps))<1e-6,'剪辑和字幕须对齐成片帧')
    result=[]
    for _,a,b,_,x,y,mode,_ in rows:
        n = round(b*fps)-round(a*fps)
        for i in range(n):
            k = round(a*fps)+i
            caption = next((c['text'].strip().splitlines() for c in caps
                            if round(c['t'][0]*fps)<=k<round(c['t'][1]*fps)), [])
            result.append((x+(y-x)*i/n, mode, caption))
    return result

def video_frames(path,duration,frames,folder,width):
    local = ['-protocol_whitelist','file','-f','mov','-i',str(path.resolve())]
    info = json.loads(sp.check_output(['ffprobe','-v','error',*local,'-select_streams','v:0',
        '-show_entries','stream=start_time,duration,r_frame_rate,avg_frame_rate,nb_frames,width,height,sample_aspect_ratio',
        '-of','json']))['streams'][0]
    rate = Fraction(info['avg_frame_rate'])
    count = int(info['nb_frames'])
    require(rate>0 and rate==Fraction(info['r_frame_rate']) and abs(float(info['start_time']))<1e-6
            and abs(float(info['duration'])-duration)<1e-5 and abs(float(rate)*duration-count)<.001,
            '需要从零开始、时长匹配的恒帧率视频')
    require(info['width']*info['height']<=20000000,'源画幅过大')
    indexes = [min(count-1,math.floor(t*float(rate)+1e-8)) for t,_,_ in frames]
    unique = sorted(set(indexes))
    require(info.get('sample_aspect_ratio','1:1') in ('1:1','N/A'),'请先转换为方形像素')
    filt = 'select='+ '+'.join('eq(n\\,%d)'%n for n in unique)
    filt += f',scale={width}:{width*16//9}:force_original_aspect_ratio=decrease'
    sp.run(['ffmpeg','-nostdin','-v','error',*local,'-map','0:v:0','-an','-vf',filt,
            '-vsync','0','-frames:v',str(len(unique)),str(folder/'frame-%05d.png')],check=True)
    lookup = {n:folder/('frame-%05d.png'%(i+1)) for i,n in enumerate(unique)}
    return [lookup[k] for k in indexes]

def render(args):
    from playwright.sync_api import sync_playwright
    source = args.master or args.stage or args.video
    raw = args.plan.read_bytes()
    plan = json.loads(raw.decode('utf-8-sig'),object_pairs_hook=unique_keys)
    plan_hash = hashlib.sha256(raw).hexdigest()
    require(not args.out.exists(),'请提供新输出目录')
    require(180<=args.width<=1080 and args.width%18==0,'宽度须为 180 到 1080 的 18 倍数')
    require(source.is_file() and digest(source)==plan['sha256'],'源文件指纹不符')
    rows,subs = compile_plan(plan)
    frames = schedule(plan,rows)
    record = link_screen(plan,rows,source) if args.master else None
    if not args.master:
        require(all(not re.fullmatch(r'E[0-9]+',r[3]) for r in rows) and
                all(not {'events','results'} & c['sources'][0].keys() for c in plan['clips']),
                '压平来源不可声明事件')
    width,height = args.width,args.width*16//9
    bg = plan.get('background','#101319')
    require(re.fullmatch(r'#[A-Fa-f0-9]{6}',bg),'需要六位十六进制纯色背景')
    fps = plan['fps']
    if not args.video:
        doc,w,h = checked_html(source,bool(args.master),plan['sourceDuration'])
    args.out.parent.mkdir(exist_ok=True,parents=True)
    with tempfile.TemporaryDirectory(dir=args.out.parent) as tmp:
        root = Path(tmp)
        result = root/'export'
        result.mkdir()
        paths = video_frames(source,plan['sourceDuration'],frames,root,width) if args.video else None
        gallery,order,cache = [],[],{}
        size = 0
        with sync_playwright() as pw:
            browser = pw.chromium.launch(executable_path=os.getenv('CHROMIUM_PATH') or None)
            ctx = browser.new_context(offline=True,service_workers='block',accept_downloads=False)
            ctx.route('**/*',lambda route:route.abort())
            if not paths:
                page = ctx.new_page()
                page.set_viewport_size(dict(width=w,height=h))
                page.set_content(doc)
                page.evaluate("""async () => {
                    const start=performance.now()
                    while(!window.demo?.ready) {
                        if(performance.now()-start>12000)throw Error('母版加载超时')
                        await new Promise(resolve=>setTimeout(resolve,30))
                    }
                }""")
                page.evaluate('demo.pause()')
            canvas = ctx.new_page()
            draw = (ASSETS/'compose.js').read_text(encoding='utf8')
            last = None
            for i,(t,mode,lines) in enumerate(frames):
                key = paths[i] if paths else t
                if key!=last:
                    if paths:
                        png = key.read_bytes()
                    else:
                        page.evaluate('(t)=>demo.seek(t)',t)
                        png = page.screenshot(omit_background=True,timeout=12000)
                    last = key
                code = hashlib.sha256(png).digest(),mode,tuple(lines)
                if code not in cache:
                    contents = canvas.evaluate(draw,[base64.b64encode(png).decode(),width,height,bg,mode,lines])
                    size += len(contents)
                    require(size<=80*1024*1024,'预览过大，请缩小宽度或拆段')
                    cache[code] = len(gallery)
                    gallery.append(contents)
                order.append(cache[code])
            browser.close()
        require(digest(source)==plan['sha256'],'渲染期间源素材变更')
        data = json.dumps(dict(images=gallery,frames=order,fps=fps),separators=(',',':'))
        preview = (ASSETS/'preview.html').read_text(encoding='utf8').replace('__FRAMES__',data)
        (result/'preview.html').write_text(preview,encoding='utf8')
        if args.mp4:
            cmd=['ffmpeg','-nostdin','-v','error','-f','image2pipe','-framerate',str(fps),
                 '-vcodec','png','-i','pipe:0','-an','-c:v','libx264','-pix_fmt','yuv420p',
                 '-crf','16','-movflags','+faststart',str(result/'silent.mp4')]
            with sp.Popen(cmd,stdin=sp.PIPE) as enc:
                for idx in order:
                    enc.stdin.write(base64.b64decode(gallery[idx]))
                enc.stdin.close()
                require(enc.wait()==0,'视频导出失败')
        require(plan_hash==digest(args.plan), "剪辑计划已变化")
        write_maps(result,rows,subs,record)
        info = dict(plan=plan_hash,source=plan['sha256'],width=width,height=height,frames=len(order),fps=fps,
                    duration=len(order)/fps,audio=False,files={x.name:digest(x) for x in sorted(result.iterdir())})
        (result/'render.json').write_text(json.dumps(info,indent=2),encoding='utf8')
        args.out.mkdir()
        for item in sorted(result.iterdir()):
            item.rename(args.out/item.name)
    print(args.out,len(order),'frames')

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('plan',type=Path)
    choice=p.add_mutually_exclusive_group(required=True)
    for kind in ('master','stage','video'):
        choice.add_argument('--'+kind,type=Path)
    p.add_argument('--out',required=True,type=Path)
    p.add_argument('--mp4',action='store_true')
    p.add_argument('--width',type=int,default=1080)
    try:
        render(p.parse_args())
    except (OSError,KeyError,TypeError,ValueError,sp.CalledProcessError,IndexError,ZeroDivisionError) as err:
        p.error(str(err))
