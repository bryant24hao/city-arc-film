#!/usr/bin/env python3
# Copyright (C) 2026 bryant24hao and contributors
# SPDX-License-Identifier: AGPL-3.0-only
"""City arc project editor, validator, prompt sheets and subtitle export."""
import argparse
import hashlib
import json
import math
import sys
from fractions import Fraction
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
RHYTHM = ROOT / 'assets/rhythm.json'
SERIES = 'qiong'
LOCK = '507b0686958738f14fc8c823c78f6238328ab3c344081ad070a0fd03e5dc4dc2'
FX = ("hold dawn mist river rain jade bronze paper-match clay-match drum fan pearls "
      "lantern compass paper ink iron rail theatre coil jewel drop tea pastry soup sunrise").split()
LANG = ('zh','en','none','clean')


def require(test, message):
    if not test:
        raise SystemExit(message)


def write(path, text):
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open('x', encoding='utf8') as f:
        f.write(text.rstrip()+'\n')
    print(path)


def rate(p):
    return Fraction(str(p.get('fps_exact') or p['fps']))


def boundaries(p):
    return [s['start'] for s in p['shots']] + [p['end_frame']]


def check_time(p, cuts):
    require(0 < rate(p) <= 240 and abs(float(rate(p))-p['fps']) < .0001, 'Check fps and fps_exact.')
    require(len(cuts)>1 and cuts[0] == 0 and cuts[-1] == p['end_frame']
            and all(type(x) is int for x in cuts) and all(a<b for a,b in zip(cuts,cuts[1:])),
            'Use increasing integer frame boundaries, from 0 to end_frame (exclusive).')


def series_timing(p):
    """Recognize legacy projects by their exact rhythm. Reject drift on locked projects."""
    cuts = boundaries(p)
    check_time(p, cuts)
    mode = p.get('sync')
    require(mode in (None, SERIES, 'custom'), 'Unknown sync preset.')
    if mode == 'custom':
        return False
    digest = hashlib.sha256(','.join(map(str, cuts)).encode('ascii')).hexdigest()
    matches = rate(p) == 25 and p['fps'] == 25 and digest == LOCK
    require(mode != SERIES or matches,
            'Qiong timing changed. Restore fps and frame boundaries from assets/rhythm.json '
            'or choose sync=custom for a different edit.')
    return matches


def series_audio(p):
    if not series_timing(p):
        return None
    meta = json.loads(RHYTHM.read_text(encoding='utf8'))
    audio = ROOT / 'assets/qiong.m4a'
    require(meta.get('sync') == SERIES and meta.get('fps') == 25 and
            meta.get('end_frame') == p['end_frame'] and meta.get('cuts') == boundaries(p),
            'The bundled Qiong timing profile has changed.')
    require(audio.is_file() and hashlib.sha256(audio.read_bytes()).hexdigest() == meta['file_sha256'],
            'The bundled Qiong audio is missing or modified. Restore assets/qiong.m4a.')
    return audio


def caption(s, lang):
    if lang == 'clean' or lang == 'none' and s.get('role') != 'tagline':
        return ''
    text = s.get('zh' if lang=='none' else lang,'').strip()
    require(text and len(text)<=120 and not any(ord(c)<32 for c in text),
            f"Missing or invalid {lang} title at frame {s['start']}")
    return text


def plate(path, s):
    root = path.resolve().parent
    rel = Path(s.get('plate') or '')
    file = (root/rel).resolve()
    require(not rel.is_absolute() and root in file.parents and file.is_file()
            and file.suffix.lower() in ('.jpg','.jpeg','.png','.webp'),
            f"Frame {s['start']} needs a local JPG/PNG/WebP inside the project: {rel}")
    return file


def project(path, lang=None, images=False):
    p = json.loads(path.read_text(encoding='utf8'))
    require(p.get('title') and p.get('shots'), 'Missing title or shots.')
    series_timing(p)
    for s in p['shots']:
        hint = f"Invalid shot at {s['start']}."
        require(s.get('role','scene') in ('scene','detail','hero','tagline'),hint+' Check role')
        require(s.get('ink','light') in ('dark','light'),hint+' Check ink')
        require(s.get('motion','hold') in FX, hint+' Check motion')
        if 'camera' in s:
            cam = s['camera']
            require(len(cam)==4 and all(type(x) in (int,float) and math.isfinite(x) for x in cam)
                    and abs(cam[0])<=300 and 1<=cam[1]<=2 and 1<=cam[2]<=2 and 0<=cam[3]<=2,
                    hint+' Check camera [travel, startZoom, endZoom, light].')
        if lang:
            caption(s,lang)
        if images:
            plate(path,s)
    return p


def create(a):
    timing=json.loads(a.timing.read_text(encoding='utf8'))
    cuts=timing['cuts']
    check_time(timing,cuts)
    p=dict(place=a.place,title=a.place+'的弧度',title_en='',fps=timing['fps'],
           fps_exact=str(rate(timing)),end_frame=cuts[-1],shots=[])
    p['sync'] = SERIES if a.timing.resolve()==RHYTHM or timing.get('sync')==SERIES else 'custom'
    for i,f in enumerate(cuts[:-1]):
        outro = bool(a.slogan) or p['sync']==SERIES
        last=i==len(cuts)-2 and outro
        role='tagline' if last else ('hero' if i==len(cuts)-3 and outro else 'scene')
        p['shots'].append(dict(start=f,role=role,zh=a.slogan if last else '',en='',
                               ink='light',motion='hold',plate='',note=''))
    if series_audio(p):
        print('Qiong | 20 s | 25 fps | 39 shots | original AAC mix')
    write(a.project,json.dumps(p,ensure_ascii=False,indent=2))


def srt(p, lang):
    def stamp(n):
        t=round(n*1000/rate(p))
        return f"{t//3600000:02}:{t//60000%60:02}:{t//1000%60:02},{t%1000:03}"
    events=[]
    for s,end in zip(p['shots'],boundaries(p)[1:]):
        label=caption(s,lang)
        if not label:
            continue
        if events and label==events[-1][2] and s['start']==events[-1][1]:
            events[-1][1]=end
        else:
            events.append([s['start'],end,label])
    require(events,'No titles in this version.')
    return '\n\n'.join(f'{i}\n{stamp(first)} --> {stamp(last)}\n{t}'
                       for i,(first,last,t) in enumerate(events,1))


def prompts(p):
    items=[]
    for i,s in enumerate(p['shots'],1):
        idea=s.get('prompt') or s.get('note')
        require(idea,f"Add a visual note or prompt to shot {i}.")
        if s.get('role')=='tagline' and i>1 and s.get('plate') and s['plate']==p['shots'][i-2].get('plate'):
            items.append(dict(shot=i,reuse=i-1))
            continue
        name=p['place'] if s.get('role')=='tagline' else s.get('zh','')
        scene=f"{p['place']} {name}。{idea}"
        tone='清淡明亮' if s.get('ink')=='dark' else '深色沉静'
        items.append(dict(shot=i,frame=s['start'],subject=name,prompt=(
            f"横幅 16:9，单个无字镜头，旅行电影摄影。{scene} 只呈现一个明确主体，保留地方材质和自然侧光。"
            "把主体上缘或远处云海拍成完整的浅凸弧，弧顶位于画幅正中横坐标、高度的 48.47%，"
            "两端降至高度的 60.83%。弧线延伸出左右边界，下方铺满真实纹理。"
            f"上方{tone}，中央高度 35% 至 46% 留干净空间。保留近中远景的遮挡和景深。"
            "不画参考线、字幕、边框、印章、拼图或水印。")))
    return json.dumps(items,ensure_ascii=False,indent=2)


def main():
    root=argparse.ArgumentParser(description=__doc__)
    sub=root.add_subparsers(dest='action',required=True)
    for cmd in ('new','check','srt','prompts'):
        ap=sub.add_parser(cmd)
        ap.add_argument('project',type=Path)
        if cmd=='new':
            ap.add_argument('--place',required=True)
            ap.add_argument('--slogan',default='')
            ap.add_argument('--timing',type=Path,default=RHYTHM)
        if cmd in ('srt','prompts'):
            ap.add_argument('-o',required=True,type=Path)
        if cmd in ('srt','check'):
            ap.add_argument('--lang',choices=LANG,default='zh')
        if cmd=='check':
            ap.add_argument('--images',action='store_true')
    a=root.parse_args()
    if a.action=='new':
        return create(a)
    p=project(a.project,getattr(a,'lang',None),getattr(a,'images',False))
    if a.action=='check':
        if series_audio(p):
            print('Qiong: soundtrack file and all 38 cuts verified.')
        print(f"{len(p['shots'])} shots, {p['end_frame']} frames, {rate(p)} fps, "
              f"{float(p['end_frame']/rate(p)):.3f} s")
    elif a.action=='srt':
        write(a.o,srt(p,a.lang))
    else:
        write(a.o,prompts(p))


if __name__=='__main__':
    try:
        main()
    except (OSError,ValueError,KeyError,ZeroDivisionError,TypeError) as err:
        sys.exit(str(err))
