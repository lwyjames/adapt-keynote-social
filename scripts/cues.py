"""Check one master edit list and produce source mappings and optional SRT."""
import argparse
import csv
import json
import math
import re
from pathlib import Path

def require(test, message):
    if not test:
        raise ValueError(message)

def number(x):
    return type(x) in (int, float) and math.isfinite(x)

def interval(item, limit, label, hold=False):
    a, b = item["t"]
    require(number(a) and number(b) and 0 <= a < limit and b <= limit
            and (a == b if hold else a < b), f"{label}: 无效或越界的时间 {a}, {b}")
    return a, b

def stamp(t):
    seconds, ms = divmod(round(t * 1000), 1000)
    minutes, seconds = divmod(seconds, 60)
    hours, minutes = divmod(minutes, 60)
    return f"{hours:02}:{minutes:02}:{seconds:02},{ms:03}"

def compile_plan(data):
    duration, fps, limit = (data[k] for k in ("duration", "fps", "sourceDuration"))
    require(all(number(v) and v > 0 for v in (duration, fps, limit)), "检查片长、源长度与帧率")
    last, ids, rows = 0, set(), []
    for clip in data["clips"]:
        key = clip["id"]
        require(re.fullmatch(r"P[0-9]{2,}-[0-9]{2,}", key) and key not in ids, f"重复或无效行号 {key}")
        ids.add(key)
        a,b = interval(clip, duration, key)
        require(abs(a-last)<1e-6 and b-a >= 1/fps-1e-6, f"{key}: 时间断开、重叠或不足一帧")
        last = b
        sources = clip["sources"]
        require(isinstance(sources,list), f"{key}: sources 应为数组")
        if not sources:
            rows.append([key,a,b,"","","","external",""])
        for src in sources:
            mode = src.get("mode", "normal")
            require(mode in ("normal","hold","replay"), f"{key}: 未知播放方式")
            x,y = interval(src, limit, key, mode=="hold")
            rate = (y-x)/(b-a)
            require(mode!="normal" or abs((y-x)-(b-a))<1e-6, f"{key}: 原速与成片时长不符")
            require(mode!="replay" or rate<=1.000001, f"{key}: 复看不能加速")
            name = src["row"].strip()
            require(name and name == src["row"] and name[0] not in "=+-@"
                    and not re.search(r"[\x00-\x1f\x7f]",name), f"{key}: 无效来源")
            if re.fullmatch(r"[eE]\d+", name):
                require(re.fullmatch(r"E[0-9]{3,}",name), f"{key}: 无效事件编号")
            rows.append([key,a,b,name,x,y,mode,round(rate,8)])
    require(ids and abs(last-duration)<1e-6, "时间轴未覆盖片长")
    last, subs = 0, []
    for i, cap in enumerate(data.get("captions",[]),1):
        a,b = interval(cap,duration,f"字幕 {i}")
        s = cap["text"].strip().replace("\r\n","\n").replace("\r","\n")
        require(a>=last and stamp(a)!=stamp(b) and s and len(s.splitlines())<=2 and all(t.strip() for t in s.splitlines()), f"字幕 {i}: 重叠、过短、空白或超过两行")
        last = b
        subs.append(f"{i}\n{stamp(a)} --> {stamp(b)}\n{s}\n\n")
    return rows, "".join(subs)

def link_screen(data, rows, path):
    from screen_master import read_master, usage, pin
    m,digest=read_master(path)
    pin(data,digest)
    require(data['sourceDuration']==m['duration'],'母版时长变化，请重核')
    links=[(key,[a,b],[x,y]) for key,a,b,_,x,y,mode,_ in rows if mode!='external']
    record=usage(m,digest,'social',links)
    sources=[s for clip in data['clips'] for s in clip['sources']]
    for src,ref in zip(sources,record['uses']):
        ref['origin']=src['row']
        ref['mode']=src.get('mode','normal')
        if 'results' in src:
            require(set(src['results'])==set(ref['results']),ref['row']+' 结果留帧与来源不符')
        if 'events' in src:
            require(set(src['events'])==set(ref['events']),ref['row']+' 声明的操作与实际秒段不符')
        if re.fullmatch(r'E[0-9]{3,}', src['row']):
            require(src['row'] in ref['events'] or (ref['mode']=='hold' and src['row'] in ref['results']),ref['row']+' 来源事件与秒段不符')
    return record


def write_maps(folder, rows, subs, record):
    folder.mkdir(parents=True,exist_ok=True)
    out = folder/"captions.srt"
    if not subs and out.exists():
        raise ValueError("此版无字幕，输出目录含旧字幕。请使用新版本目录。")
    with (folder/"map.csv").open("x",encoding="utf-8-sig",newline="") as f:
        writer=csv.writer(f)
        writer.writerow(["传播行","成片入","成片出","母版行","母版入","母版出","模式","速率"] + (["事件","结果留帧"] if record else []))
        if record:
            # Add the full event list without changing the legacy eight-column export.
            it=iter(record['uses'])
            for r in rows:
                link=next(it) if r[6]!='external' else {}
                writer.writerow([*r,','.join(link.get('events',[])),','.join(link.get('results',[]))])
        else:
            writer.writerows(rows)
    if subs:
        out.write_text(subs,encoding="utf-8")
    if record:
        (folder/'usage.json').write_text(json.dumps(record,ensure_ascii=False,indent=2),encoding='utf8')
    print(f"时间轴通过，映射 {len(rows)} 条，" + ("已导出字幕" if subs else "无字幕"))


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("plan",type=Path)
    parser.add_argument("--out",type=Path,required=True)
    parser.add_argument('--master',type=Path,help='已核对的干净屏内母版 HTML')
    args=parser.parse_args()
    from screen_master import unique_keys
    try:
        data=json.loads(args.plan.read_text(encoding="utf-8-sig"),object_pairs_hook=unique_keys)
        rows,subs=compile_plan(data)
        require(args.master or 'sha256' not in data,'已绑定母版，请附 --master')
        record=link_screen(data,rows,args.master) if args.master else None
        if args.out.exists():
            require(not any(args.out.iterdir()),'每个剪辑版本请指定独立空目录')
        write_maps(args.out,rows,subs,record)
    except (KeyError,TypeError,ValueError,AttributeError,OSError) as err:
        parser.error(str(err))

if __name__=="__main__":
    main()
