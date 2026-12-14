#!/usr/bin/env python3
# Copyright (C) 2026 bryant24hao and contributors
# SPDX-License-Identifier: AGPL-3.0-only
"""Render normalized 16:9 plates and a frame-indexed JSON timeline to a new H.264 MP4."""
import argparse
import hashlib
import json
import os
import platform
import shlex
import shutil
import subprocess as sp
import sys
import tempfile
from pathlib import Path

sys.dont_write_bytecode=True
from arc import FX, LANG, caption, boundaries, plate, project, rate, require, series_audio
HERE=Path(__file__).resolve().parent
FF=['ffmpeg','-nostdin','-v','error','-xerror']
CXX=['clang++','-std=c++20','-O3','-ffast-math','-pthread']
PROBE=['ffprobe','-v','error','-protocol_whitelist','file','-of','json']


def compile_renderer(width):
    if shutil.which('freetype-config'):
        flags=sp.check_output(['freetype-config','--cflags','--libs'],text=True)
    else:
        flags=sp.check_output(['pkg-config','--cflags','--libs','freetype2'],text=True)
    sp.run(CXX+[f'-DOUTPUT_WIDTH={width}',HERE/'renderer.cc','-o','render']+
           shlex.split(flags),check=True)


def setup_sr(model):
    require(platform.system()=='Darwin','The bundled optional Accelerate backend needs macOS.')
    require(hashlib.sha256(model.read_bytes()).hexdigest()==
            '8dc7edb9ac80ccdc30c3a5dca6616509367f05fbc184ad95b731f05bece96292',
            'Expected the original realesr-general-x4v3.pth file. Check its source and hash.')
    import torch
    weights=torch.load(model,map_location='cpu',weights_only=True)['params']
    with open('weights.bin','wb') as out:
        for k in range(34):
            layer=f'body.{2*k}'
            tensors=[weights[layer+'.weight'].permute(0,2,3,1),weights[layer+'.bias']]
            if k<33:
                tensors.append(weights[f'body.{2*k+1}.weight'])
            for t in tensors:
                out.write(t.contiguous().float().numpy().tobytes())
    sp.run(CXX+[HERE/'sr.cc','-framework','Accelerate','-o','sr'],check=True)


def prepare(src,asset,w,h,sr):
    image=['-protocol_whitelist','file','-f','image2','-pattern_type','none','-i',src]
    dim=json.loads(sp.check_output(PROBE+image[2:]+['-show_entries','stream=width,height']))['streams'][0]
    iw,ih=dim['width'],dim['height']
    require(abs(iw/ih-16/9)<.008,f'Align or crop to 16:9 before rendering {src.name}.')
    neural=sr and iw<w
    # Retain source detail until the last reduction. Limit peak activation memory.
    tw=max(w//4,min(iw,1664)) if neural else w
    th=round(tw*9/16)
    def scale(x,y):
        return ['-frames:v','1','-vf',f'scale={x}:{y}:flags=lanczos','-f','rawvideo','-pix_fmt','rgb24']
    raw=sp.check_output(FF+image+scale(tw,th)+['-'])
    if neural:
        raw=sp.check_output(['./sr',str(tw),str(th)],input=raw)
        if tw*4!=w or th*4!=h:
            raw=sp.check_output(FF+['-f','rawvideo','-video_size',f'{tw*4}x{th*4}',
               '-pixel_format','rgb24','-i','-']+scale(w,h)+['-'],input=raw)
    require(len(raw)==w*h*3,'Incomplete RGB frame.')
    Path(f'{asset}.rgb').write_bytes(raw)
    return 'SR' if neural else 'scale-up' if iw<w else 'native/down'


def load_layers(a,p,w,h):
    assets={}
    prev=None
    modes={}
    with open('cues.txt','w',encoding='utf8') as cues:
        for s,last in zip(p['shots'],boundaries(p)[1:]):
            path=plate(a.project,s)
            if path not in assets:
                assets[path]=len(assets)+1
                mode=prepare(path,assets[path],w,h,a.model is not None)
                modes[mode]=modes.get(mode,0)+1
            role=s.get('role','scene')
            offset=0
            if prev and role=='tagline' and prev.get('plate')==s['plate']:
                offset=float((s['start']-prev['start'])/rate(p))
            row=[s['start'],last,int(s.get('ink')=='dark'),assets[path],FX.index(s.get('motion','hold')),
                 int(role=='hero'),int(role=='tagline'),offset,int('camera' in s),
                 *s.get('camera',[0,1,1,0]),caption(s,a.lang)]
            print(*row,file=cues)
            prev=s
    print('Input plates',modes,flush=True)


def audio_args(file,copy,duration):
    if not file:
        return ['-map','0:v:0','-an']
    require(file.is_file(),'Use a local audio file or a local video with a soundtrack.')
    audio=json.loads(sp.check_output(PROBE+['-select_streams','a:0','-show_streams',file]))['streams']
    require(audio,'Audio stream not found.')
    s=audio[0]
    args=['-protocol_whitelist','file','-i',file,'-map','0:v:0','-map','1:a:0']
    if copy:
        hz=int(s['sample_rate'])
        require(s['codec_name']=='aac' and s['time_base']==f'1/{hz}' and
                abs(float(s.get('duration',-1))-duration)<=1024/hz+.0001 and
                abs(float(s.get('start_time',0)))<.0001,
                'Copy needs a zero-based AAC mix matching film duration within one packet. Check sync.')
        # Preserve AAC payload bytes, trimming only trailing container padding.
        return args+['-c:a','copy','-bsf:a',rf'setts=duration=min(DURATION\,{round(duration*hz)}-PTS)']
    return args+['-af','apad','-c:a','aac','-b:a','256k','-ar','48000']


def choose_font(a):
    if a.font:
        return a.font.resolve(),a.face or 0
    paths=[('/System/Library/Fonts/Supplemental/Songti.ttc',1),
           ('/usr/share/fonts/opentype/noto/NotoSerifCJK-Regular.ttc',2),
           ('/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc',2)]
    if a.lang=='en':
        paths=[('/System/Library/Fonts/Supplemental/Baskerville.ttc',0),
               ('/usr/share/fonts/truetype/dejavu/DejaVuSerif.ttf',0)]+paths
    for file,idx in paths:
        if Path(file).is_file():
            return file, a.face if a.face is not None else idx
    raise SystemExit('Specify --font /path/to/font.ttf [--face 0].')


def run(a,p,tmp):
    w,h=a.height*16//9,a.height
    fps=rate(p)
    duration=float(p['end_frame']/fps)
    secs=','.join(f'{float(f/fps):.9f}' for f in boundaries(p)[:-1])
    sound=audio_args(a.audio or a.audio_copy,bool(a.audio_copy),duration)
    font,face=choose_font(a)
    compile_renderer(w)
    if a.model:
        setup_sr(a.model)
    load_layers(a,p,w,h)
    enc=FF+['-f','rawvideo','-pixel_format','rgb24','-video_size',f'{w}x{h}','-framerate',str(fps),'-i','-']
    enc+=sound+['-vf','scale=in_range=pc:out_range=tv:out_color_matrix=bt709:flags=accurate_rnd+full_chroma_int,format=yuv420p,setsar=1',
        '-c:v','libx264','-preset','fast','-crf',str(a.crf),'-threads',str(a.threads),'-profile:v','high',
        '-fps_mode','cfr','-g',str(max(1,round(float(fps)*4))),'-sc_threshold','0','-force_key_frames',secs,
        '-colorspace','bt709','-color_trc','bt709','-color_primaries','bt709','-t',f'{duration:.9f}',
        '-map_metadata','-1','-map_chapters','-1','-metadata','title='+str(p.get('title_en') if a.lang=='en' and p.get('title_en') else p['title']),
        '-movflags','+faststart','film.mp4']
    cmd=['./render',font,str(face),str(float(fps)),str(a.threads)]
    with sp.Popen(cmd,stdout=sp.PIPE) as renderer:
        with renderer.stdout:
            sp.run(enc,stdin=renderer.stdout,check=True)
    require(renderer.returncode==0,'Renderer error. See the first error above.')
    stream=json.loads(sp.check_output(PROBE+['-show_streams','-select_streams','v:0','film.mp4']))['streams'][0]
    require(int(stream['nb_frames'])==p['end_frame'],'Incomplete encode.')
    with open('film.mp4','rb') as src, a.output.open('xb') as dest:
        shutil.copyfileobj(src,dest)
    print(a.output)


def main():
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument('project',type=Path)
    cli.add_argument('output',type=Path)
    cli.add_argument('--height',type=int,choices=(720,1080,2160),default=720)
    cli.add_argument('--lang',choices=LANG,default='zh',help='none keeps Chinese tagline, clean removes all text')
    cli.add_argument('--font',type=Path)
    cli.add_argument('--face',type=int)
    cli.add_argument('--threads',type=int,choices=range(1,13),default=4)
    cli.add_argument('--crf',type=int,choices=range(10,31),default=14)
    cli.add_argument('--model',type=Path,help='macOS only, local realesr-general-x4v3.pth')
    sound=cli.add_mutually_exclusive_group()
    sound.add_argument('--silent',action='store_true')
    sound.add_argument('--audio',type=Path,help='Encode a timed local soundtrack, pad or trim at the end')
    sound.add_argument('--audio-copy',type=Path,help='Stream-copy a matching AAC soundtrack')
    a=cli.parse_args()
    for k in ('project','output','font','model','audio','audio_copy'):
        if getattr(a,k):
            setattr(a,k,getattr(a,k).resolve())
    require(not a.output.exists() and a.output.suffix.lower()=='.mp4','Use a new MP4 output filename.')
    p=project(a.project,a.lang,True)
    if not (a.silent or a.audio or a.audio_copy):
        a.audio_copy=series_audio(p)
        require(a.audio_copy, 'Custom timeline: specify --audio, --audio-copy or --silent.')
        print('Qiong: copying the bundled AAC score with the locked cut list.',flush=True)
    a.output.parent.mkdir(parents=True,exist_ok=True)
    original=Path.cwd()
    with tempfile.TemporaryDirectory(prefix='arc-',dir=a.output.parent) as tmp:
        try:
            os.chdir(tmp)
            run(a,p,tmp)
        finally:
            os.chdir(original)


if __name__=='__main__':
    try:
        main()
    except (OSError,ValueError,KeyError,ImportError,sp.CalledProcessError) as err:
        sys.exit(str(err))
