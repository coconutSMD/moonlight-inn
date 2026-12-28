# 받은 목소리를 다듬는다: 빈 곳을 자르고, 낮은 겹소리와 속삭임, 돌로 된 방의 울림을 입힌다. ffmpeg가 필요하다.
# python tools/legend-film/voice.py → art/staff-info/dusk_voice.m4a
import numpy as np,wave,subprocess,tempfile,os
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]/'art/staff-info';TMP=Path(tempfile.mkdtemp())
SR=48000
raw=subprocess.run(['ffmpeg','-v','error','-i',str(ROOT/'dusk_voice_raw.mp3'),'-f','f32le','-ac','1','-ar',str(SR),'-'],capture_output=True).stdout
x=np.frombuffer(raw,np.float32).astype(np.float64)
S=lambda t:int(t*SR)
def fade(a,i=.01,o=.02):
    a=a.copy();n,m=S(i),S(o);a[:n]*=np.linspace(0,1,n);a[-m:]*=np.linspace(1,0,m);return a
one=fade(x[S(.22):S(3.30)],.015,.12);two=fade(x[S(3.55):S(9.60)],.03,.25)
v=np.concatenate([one,two]);
# STFT 도구
N=2048;hop=512;win=np.hanning(N+1)[:-1]
def stft(a):
    a=np.pad(a,(N,N));n=(len(a)-N)//hop+1;return np.stack([np.fft.rfft(a[i*hop:i*hop+N]*win) for i in range(n)])
def istft(F,L):
    o=np.zeros(len(F)*hop+N);w=o.copy()
    for i,f in enumerate(F):o[i*hop:i*hop+N]+=np.fft.irfft(f,N)*win;w[i*hop:i*hop+N]+=win**2
    return (o/np.maximum(w,1e-3))[N:N+L]
rng=np.random.default_rng(3);F=stft(v);f=np.fft.rfftfreq(N,1/SR)
whisper=istft(np.abs(F)*np.exp(1j*rng.uniform(0,2*np.pi,F.shape))*(1/(1+(700/np.maximum(f,1))**4))*(1/(1+(f/9000)**6)),len(v))
def pitch(st):
    r=2**(st/12);(TMP/'t.f32').write_bytes(v.astype(np.float32).tobytes())
    o=subprocess.run(['ffmpeg','-v','error','-f','f32le','-ar',str(SR),'-ac','1','-i',str(TMP/'t.f32'),'-af',f'rubberband=pitch={r}:formant=shifted','-f','f32le','-'],capture_output=True)
    a=np.frombuffer(o.stdout,np.float32).astype(np.float64)
    if len(a)<100:print(o.stderr[:300]);raise SystemExit
    return np.pad(a,(0,max(0,len(v)-len(a))))[:len(v)]
low=pitch(-5)
def eq(a):
    G=np.fft.rfft(a,2**int(np.ceil(np.log2(len(a)))));q=np.fft.rfftfreq(2*(len(G)-1),1/SR);db=3.*np.exp(-(np.log2(np.maximum(q,1)/130)/.9)**2)+2.*np.exp(-(np.log2(np.maximum(q,1)/2900)/.8)**2)-2.*np.exp(-(np.log2(np.maximum(q,1)/420)/.6)**2)
    G*=10**(db/20)/(1+(55/np.maximum(q,1))**4);return np.fft.irfft(G)[:len(a)]
dry=eq(v)+.34*low+.55*whisper
# 돌로 된 방의 울림
T=2.4;t=np.arange(S(T))/SR
def ir(seed):
    r=np.random.default_rng(seed).normal(size=len(t))*np.exp(-t*6.9/T);R=np.fft.rfft(r);q=np.fft.rfftfreq(len(r),1/SR);R*=1/(1+(q/3200)**2)/(1+(160/np.maximum(q,1))**4);r=np.fft.irfft(R,len(r));r[:S(.028)]=0
    for d,g in ((.031,.9),(.047,.7),(.071,.55),(.103,.4)):r[S(d+seed*.0013)]+=g*np.abs(r).max()*2.2
    return r/np.sqrt((r**2).sum())
L=len(dry)+S(1.6);n=2**int(np.ceil(np.log2(len(dry)+len(t))))
wet=[np.fft.irfft(np.fft.rfft(dry,n)*np.fft.rfft(ir(s),n))[:L] for s in (1,2)]
d=np.pad(dry,(0,L-len(dry)));D=int(.013*SR)
w2=np.pad(whisper,(0,L-len(dry)));out=np.stack([d+.30*wet[0]+.18*w2,d+.30*wet[1]+.18*np.roll(w2,D)],1)
out*=np.concatenate([np.ones(L-S(.9)),np.linspace(1,0,S(.9))**1.5])[:,None]
out/=np.abs(out).max()/.9
wave_=wave.open(str(TMP/'v.wav'),'wb');wave_.setnchannels(2);wave_.setsampwidth(2);wave_.setframerate(SR);wave_.writeframes((out*32767).astype('<i2').tobytes());wave_.close()
subprocess.run(['ffmpeg','-v','error','-y','-i',str(TMP/'v.wav'),'-af','acompressor=threshold=-20dB:ratio=2.6:attack=12:release=180,loudnorm=I=-15:TP=-1.5:LRA=9,aresample=48000','-c:a','aac','-b:a','112k',str(ROOT/'dusk_voice.m4a')],check=True)
print('두 번째 문장은',round(len(one)/SR,2),'초에 시작')
