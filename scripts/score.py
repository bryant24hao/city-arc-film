# Copyright (C) 2026 bryant24hao and contributors
# SPDX-License-Identifier: AGPL-3.0-only
"""穹 · original music for 安徽的弧度 / 20.100 s.
No samples. Requires Python 3, NumPy 2 and ffmpeg on PATH.
Cues and overall loudness refer only to public measurements, not the source audio.
https://cutsheet.studio/launch-videos/anthropic-claude-opus-5-5-launch-video-2026
"""
import subprocess, re
import numpy as np, wave, os
from pathlib import Path
import argparse
parser=argparse.ArgumentParser(description="Recreate Qiong in a new directory.")
parser.add_argument("directory", type=Path)
dest = parser.parse_args().directory.resolve()
if dest.exists():
    parser.error("Choose a new directory.")
dest.mkdir(parents=True,exist_ok=False)
os.chdir(dest)
R=48000; N=R*201//10; rng=np.random.default_rng(20261214)
tau=2*np.pi
def hz(k):return 440*2**((k-69)/12)
def tm(d):return np.arange(int(R*d))/R
def sin(c):return np.sin(tau*c)
def env(t,s):return np.interp(t, s[::2],s[1::2])
def shape(t,a,d,rel):return np.minimum(1,np.maximum(0,t/a))**1.1*np.exp(-t/d)*np.minimum(1,(t[-1]-t)/rel)
def band(t,f1,f2,lo=4,hi=6):
    f=np.fft.rfftfreq(len(t),1/R)
    H=(1+(f/max(f2,1))**hi)**(-.5)*(1+(f1/(f+1))**lo)**(-.5)
    H[0]=0
    y=np.fft.irfft(np.fft.rfft(rng.normal(size=len(t)))*H,n=len(t))
    return y/y.std()
def randomcurve(t,speed):
    n=max(4,int(speed*t[-1])+2)
    v=np.interp(t,np.linspace(0,t[-1],n),rng.normal(size=n))
    return v
dry=np.zeros((2,N));aux=np.zeros_like(dry)
def play(st,y,gain,pan=0,rev=.45):
    start=int(st*R);end=min(start+len(y),N)
    if start>=N:return
    z=gain*y[max(-start,0):end-start]
    for ch,ga in enumerate([np.cos(np.pi*(pan+1)/4),np.sin(np.pi*(pan+1)/4)]):
        dry[ch,max(0,start):end]+=z*ga
        aux[ch,max(0,start):end]+=z*ga*rev

def felt(at,key,vol,p,soft=1):
    # Hammer response. Detuned felted duplex with frequency-dependent dispersion.
    f=hz(key);t=tm(3.3); y=t*0
    phase=f*t+.016*(1-np.exp(-t/.041))
    a=(.000048+.00000011*f)
    for k in range(1,20):
        q=phase*k*(1+a*(k*k-1))**.5
        h=[.96,.59,.41,.18,.118,.18,.064,.01,.045,.062,.037,.034,.017,.013,.01,.009,.005,.003,.004][k-1]
        h*=rng.uniform(.87,1.12)*(1 if k<3 else 1/(1+(.00045*k*f)**1.55))*(1 if k<4 else soft)
        t60=4.85*(1.3-.27*np.log2(f/220))/(1+.32*(k-1)**1.16)
        envv=.68*np.exp(-8.6*t/t60)+.32*np.exp(-4.4*t/t60)
        h1=.51*sin(q+.003)+.295*sin(q*1.0019-.017)+.195*sin(q*.99879+.04)
        y+=h*h1*envv
    y*=env(t,[0,0,.002,.46,.006,1,2.46,1,3.29,0])
    tt=tm(.24)
    y[:len(tt)]+=.103*band(tt,320,2750)*shape(tt,.00078,.023,.091)
    y[:len(tt)]+=.086*band(tt,1650,6700)*shape(tt,.00056,.005,.047)
    for fr in [136,239,388]:
        y[:len(tt)]+=.1*sin(fr*tt+rng.random())*shape(tt,.0022,.032,.04)
    play(at,y,.096*vol,p,.56)
def floor(at,n,v):
    f=hz(n);t=tm(1.12);x=t*f+.098*(1-np.exp(-t/.017))
    y=(sin(x)+.385*sin(x*2-.08)+.211*sin(x*3+.013)+.16*sin(5*x)*np.exp(-4*t))
    y=y*shape(t,.007,.385,.35)
    y+=.4*sin(t*f+.85*(1-np.exp(-t/.016)))*shape(t,.002,.047,.11)
    play(at,y,.163*v,0,.19)
def cap(at,n,v):
    # One muted impact built from the note itself, a body mode and slight finger noise.
    f=hz(n);t=tm(.31);x=t*f+.28*(1-np.exp(-t/.007))
    y=.8*sin(2*x)*shape(t,.002,.076,.08)+.42*sin(3.97*x+.16)*shape(t,.0013,.034,.087)
    y+=.39*band(t,240,1200)*shape(t,.0005,.027,.09)+.23*band(t,2440,7000)*shape(t,.001,.007,.03)
    play(at,y,.124*v,.03,.48)
def bloom(at,d,notes,vol=1,a=.26,r=.65,air=.88):
    # Chamber chord. Three bowed voices per note including an intimate, slightly restless wood resonator.
    t=tm(d+r);gate=env(t,[0,0,a*.4,.29,a,.78,max(a+.01,d*.81),1,d,.85,d+r*.5,.26,d+r,0])
    for j,n in enumerate(notes):
        f=hz(n)
        for k in range(3):
            freqs=f*(1+.00288*(k-1)+.0009*randomcurve(t,8)+.00151*sin(t*rng.uniform(4.35,5.36)+rng.random()))
            x=np.cumsum(freqs)/R
            u=0*t
            for i,h in enumerate([1,.41,.265,.164,.131,.098,.066,.073,.047,.029,.036,.026,.019,.017,.018],1):
                h*=air if i>1 else 1
                h*=1/(1+(i*f/2890)**2)*(1+.1*randomcurve(t,15))
                u+=h*sin(x*i+rng.random())
            b=band(t,1480,4100)
            u+=b*(.014+.017*(1-gate))
            p=(k-1)*.65+(-1)**j*.18
            play(at,u*gate,vol*(.024 if j==0 else .0189),p,.56)
def bass(at,n,d,v,att=.24,rel=.52):
    t=tm(d+rel); x=t*hz(n)
    z=(sin(x)+.34*sin(2*x+.12)+.117*sin(3*x+.21)+.08*sin(4*x+.09))
    z*=env(t,[0,0,att,.72,d*.85,1,d,.82,d+rel,0])
    play(at,z,.1*v,.0,.27)
def top(at,n,d,v,a,r):
    # Gentle harmonic drawn out of the mist without a discrete hammer.
    t=tm(d+r);f=hz(n)
    gate=env(t,[0,0,a*.5,.36,a,.94,d*.95,1,d,.87,d+r*.56,.23,d+r,0])
    for k in [-1,1]:
        x=f*t*(1+k*.0012)+.012*sin(t*5.7)+randomcurve(t,4)*.018
        y=(sin(x)+.192*sin(2*x+.23)+.125*sin(3*x+.041)+.033*sin(4*x+.155)+.022*sin(7*x)+.026*band(t,1200,4260))
        play(at,y*gate,.033*v,k*.42,.95)

# 0. A suspended resonance, +33 dB into the first arc.
bloom(0,1.21,[51,58,63],.033,.34,.12)
bass(.03,32,1,.021,.31,.3)
# I. Eight unquantized felt pulses. The top voice rocks back before rising.
marks=[1.30,2.4,3.4,4.4,5.5,6.6,7.7,8.7]
events=[(32,51,63,1),(32,55,70,.91),(36,56,68,.98),(36,51,63,.94),
        (37,56,65,1.07),(37,60,68,1.1),(39,58,70,1.09),(39,56,63,.98)]
for j,(st,(root,mid,key,v)) in enumerate(zip(marks,events)):
    floor(st-.016,root,v)
    cap(st-.008,root,v*.88)
    felt(st-.007,root+12,v*.72,-.14)
    felt(st+.013,mid,v*.65,.24)
    felt(st+.003,key,v*.97,(-.14,.08)[j%2])
bloom(1.208,2.149,[51,56,60],.42,.49,.69)
bloom(3.308,2.105,[48,55,63],.6,.59,.73)
bloom(5.384,2.149,[49,56,60,63],.8,.44,.76)
bloom(7.548,1.03,[51,58,65],.81,.42,.74)
top(5.57,75,1.73,.28,.66,.88)
# II. Pulse disappears. Each phrase breathes into the next. The timbre opens with the size of the title.
bloom(8.518,2.119,[44,51,60,63],.9,.69,1.03)
bass(8.643,32,1.882,.628,.65,.69)
top(8.628,72,1.864,.56,.62,1.13)
bloom(10.459,1.944,[41,53,60,68],.93,.653,.85)
bass(10.455,29,1.956,.86,.615,.79)
top(10.54,70,1.686,.617,.67,.71)
bloom(12.217,1.978,[49,56,60,65,68],1.18,.652,.937)
bass(12.186,37,1.882,.862,.516,.754)
top(12.174,75,1.822,.68,.55,.82)
bloom(13.797,1.9,[51,58,63,65,68],1.34,.694,.62)
top(13.764,77,1.682,.719,.58,.542)
bass(13.862,39,1.709,1.02,.49,.69)
# III. One large downbeat, then almost complete silence. Reprise.
bloom(15.163,.885,[44,51,60,63,70],1.53,.78,.57)
top(15.283,75,.716,1,.63,.58)
bass(15.656,32,.38,1.278,.221,.384)
felt(15.935,51,.92,-.24);felt(15.948,63,1,.19);felt(15.972,72,.91,.014)
floor(15.93,32,1.03)
bloom(17.18,1.675,[44,51,60,63,68],1.1,.595,.782)
bass(17.253,32,1.488,.817,.49,.67)
top(17.29,70,.762,.57,.482,.652)
top(17.85,68,.984,.691,.37,.6)
felt(17.559,51,.74,-.16)
felt(17.58,63,.785,.084)
felt(17.613,75,.734,.23)
floor(19.274,32,.843)
cap(19.293,32,.599)
felt(19.294,51,.655,-.198);felt(19.302,56,.803,.24);felt(19.316,68,.798,.032)
# Early room taps + three-band diffuse tail. No imported effects or recordings.
def reverb():
    m=2**21;t=tm(3.05)
    for ch in range(2):
        ir=np.zeros(len(t))
        for dt,h in [(.018,.257),(.035,.21),(.049,.16),(.074,.14),(.089,.11),(.125,.09),(.182,.079)]:
            ir[int((dt+rng.uniform(-.004,.004))*R)]+=h*rng.choice([-1,1])
        for l,h,d,v in [(80,520,.462,.49),(455,2100,.384,.575),(1880,7100,.227,.324)]:
            z=band(t,l,h)*np.exp(-t/d)*env(t,[0,0,.038,0,.081,1,3.045,1])
            ir+=z/np.linalg.norm(z)*v
        dry[ch]+=np.fft.irfft(np.fft.rfft(aux[ch]*.65+aux[1-ch]*.35,m)*np.fft.rfft(ir,m),m)[:N]
reverb()
t=tm(20.1)
f=np.fft.rfftfreq(N,1/R)
eq=(1+(33/(f+1e-7))**6)**-.5
for f0,db,w in [(271,-1.7,.37),(538,-.97,.24),(1200,.7,.33),(2500,1.66,.42),(4270,2.35,.44)]:
    eq*=10**(db/20*np.exp(-.5*(np.log2((f+1e-6)/f0)/w)**2))
for y in dry:y[:]=np.fft.irfft(np.fft.rfft(y)*eq,N)
dry=.94*dry+.06*dry[::-1]
# Leave air at 16.5-17.0 and let the last felt chord release.
scale=[0,0,.25,1,1.18,1,1.278,.96,3.25,1,8.58,1,9.276,.78,10.06,.863,12.236,.97,13.4,1.07,15.71,1.235,16,1.32,16.125,1.18,16.3,.486,16.47,.042,16.57,.016,16.99,.017,17.214,.21,17.484,.99,17.786,1.15,18.74,1,19.14,.87,19.297,1,19.553,.72,19.82,.32,20.042,.018,20.099,0]
dry*=env(t,scale)
dry=np.tanh(dry*1.42)
def write(a):
    with wave.open('arc.wav','wb') as file:
        file.setparams((2,2,R,N,'NONE','uncompressed'))
        file.writeframes(np.clip(a.T*32767+rng.uniform(-.5,.5,size=(N,2))+rng.uniform(-.5,.5,size=(N,2)),-32767,32767).round().astype('<i2').tobytes())
def analyze():
    y=subprocess.run(['ffmpeg','-hide_banner','-i','arc.wav','-af','ebur128=peak=true','-f','null','-'],text=True,capture_output=True).stderr
    print(y.split('Summary:')[-1][:340])
    return float(re.findall(r'I:\s+(-?[.\d]+) LUFS',y)[-1])
write(dry);db=analyze()
dry*=10**((-16.40-db)/20)
assert np.abs(dry).max()<.985
write(dry);analyze()
subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-n", "-i", "arc.wav", "-t", "20",
                "-af", "afade=t=out:st=19.75:d=0.25", "-c:a", "aac", "-b:a", "192k",
                "-ar", "48000", "-metadata", "title=穹", "-movflags", "+faststart", "qiong.m4a"], check=True)
print(dest / "qiong.m4a")
