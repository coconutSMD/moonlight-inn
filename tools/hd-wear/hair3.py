"""새 몸의 머리카락을 256칸 도트에 바로 그린다: python tools/hd-wear/hair3.py [이름…]

메이플처럼 정수리에서 가는 결이 흘러내리고, 윤기가 가닥마다 끊긴다. 그림을 도트로 줄이면 결이 뭉개져서 결을 도트 단위로 계산한다.
색은 RAMP의 어두운 색부터 밝은 색까지 아홉 단계만 쓴다. 외곽선은 머리색을 어둡게 한 색이고 색만 바꾸면 염색한 머리가 된다.
결과: art/player/base3/dots/<이름>/{hair,behind}-<방향>.webp
입히는 순서: behind(앞쪽 세 방향에서 목 뒤로 보이는 머리) → 몸과 옷 → 표정 → hair.
왼쪽을 보는 좌표(body3의 칸)로 그리고 오른쪽은 뒤집는다.
"""
import sys
import numpy as np
from pathlib import Path
from PIL import Image
from scipy.interpolate import PchipInterpolator
from scipy.ndimage import distance_transform_edt,gaussian_filter1d,label
from body3 import K,N,OY
ROOT=Path(__file__).resolve().parents[2];KIND={'024-black-bob':'black'}
Q=4
HMID={'front':0,'back':0,'front-left':18.6,'back-left':18.6,'left':18.6}
FX={'front':128,'back':128,'front-left':84,'back-left':84,'left':84}          # u=0이 놓이는 도트
RAMP={'black':['120f1a','1e1a29','2b2639','3a344c','4c4561','625a7a','81799b','aaa3c0','d9d4e6'],
      'milktea':['3d2b2f','5a4444','775d58','93776c','ad9180','c5ab96','d9c3ac','ebdbc6','fbf3e6']}
YS=np.array([-38.5,-38.2,-37,-34.6,-31,-26,-20,-14,-8,-3.5,0,2.6,5]);WS=np.array([.5,4.6,9.6,14.2,17.2,19.6,20.6,20.9,21.9,22.9,22.7,21,17.5]);WIDTH=PchipInterpolator(YS,WS)
sm=lambda v:(lambda c:c*c*(3-2*c))(np.clip(v,0,1))
def noise(n,seed,sig=0):
    r=np.random.default_rng(seed).random(n);r=gaussian_filter1d(r,sig,mode='wrap') if sig else r;return (r-r.min())/np.ptp(r)
def look(v,t):
    """1차원 난수를 부드럽게 읽는다"""
    f=np.clip(t,0,1)*(len(v)-1);i=np.minimum(f.astype(int),len(v)-2);a=sm(f-i);return v[i]*(1-a)+v[i+1]*a
def clumps(edges,t):
    i=np.clip(np.searchsorted(edges,t)-1,0,len(edges)-2);a,b=edges[i],edges[i+1];return i,np.clip((t-a)/(b-a),0,1),b-a
def cut(lo,hi,n,seed,j=.32):
    r=np.random.default_rng(seed);e=np.linspace(lo,hi,n+1);e[1:-1]+=(r.random(n-1)-.5)*(hi-lo)/n*2*j;return e
def grid(n):
    j=(np.arange(N*Q)+.5)/Q;return np.meshgrid((j-FX[n])/K-HMID[n],(j-OY)/K)
def paint(tone,m,whole,ramp):
    """네 배로 계산한 밝기를 도트로 모아 정해진 색 단계에 맞춘다"""
    c=m.reshape(N,Q,N,Q).sum((1,3));on=c>Q*Q/2;z,_=label(on);s=np.bincount(z.ravel());s[0]=0;on&=s[z]>12
    v=(tone*m).reshape(N,Q,N,Q).sum((1,3))/np.maximum(c,1);P=np.array([[int(h[i:i+2],16) for i in(0,2,4)] for h in ramp]);i=np.clip(np.floor(v*(len(P)-1))+1,1,len(P)-1).astype(int)
    d=distance_transform_edt(np.pad(on|(whole.reshape(N,Q,N,Q).sum((1,3))>Q*Q/2),1))[1:-1,1:-1];n=distance_transform_edt(np.pad(on,1))[1:-1,1:-1];i[on&(n<1.1)]=1;i[on&(d<1.5)]=0;k=on&(d>=1.5)&(d<2.3);i[k]=np.minimum(i[k],2)       # 바깥 윤곽은 두 도트, 얼굴 쪽은 머리색을 어둡게 한 한 도트
    o=np.zeros((N,N,4),'uint8');o[on,:3]=P[i[on]];o[on,3]=255;return o
FACE={'front':(-12.6,12.6),'front-left':(-17.8,7.2),'left':(-23,-4.4)}
def hair(n,ramp='black'):
    x,y=grid(n);wide=1 if n in('front','back') else 1.05;w=WIDTH(np.clip(y,-38.5,5))*wide;part={'front':1.5,'front-left':-3,'left':-1}.get(n,0)
    # 결의 좌표: 정수리에서 퍼져 내려와 끝에서 안으로 말린다
    lean=part*np.exp(-((y+38)/9.)**2);u=(x-lean)/w;u=u+.03*np.sin(y*.3+u*4)*sm((y+30)/14)-.05*u*sm((y+5)/8);t=(u+1)/2
    seed={'front':3,'front-left':5,'left':7,'back-left':11,'back':13}[n]
    # 뒤와 옆의 겉머리
    e=cut(0,1,10,seed);i,f,wd=clumps(e,t);tipy=1.5+1.7*(1-abs(2*f-1)**2)+1.1*noise(10,seed+1)[i]-2.2*np.clip(abs(u),0,1)**5
    m=(abs(x)<w)&(y>-38.5)&(y<tipy)
    fine=look(noise(74,seed+2),t);mid=look(noise(30,seed+3),t);big=noise(10,seed+4)[i]
    down=np.clip((y+38)/40,0,1)
    def shine(c,h,tt,k):return np.exp(-(((y-c-3.2*(look(noise(46,seed+k),tt)-.5)*2))/h)**2)
    ring=-25.5+6.5*(x/20)**2
    v=.27+.13*(fine-.5)+.17*(mid-.5)+.10*(big-.5)+(.34+.32*(fine-.4))*shine(ring,3.1,t,6)*(.45+.75*mid)
    v+=.13*np.exp(-((y+6)/7)**2)*(.3+mid);v-=.13*sm((abs(u)-.72)/.28);v-=.10*sm((-33-y)/5)
    gap=np.minimum(f,1-f)*wd*w*2;v-=.20*sm(1-gap/.55)*sm((down-.25)/.5)
    if n in FACE:
        a,b=FACE[n];open_=(x>(a if n!='left' else -99)+.9*np.clip((y+8)/9,0,1)**2*(n!='left')-.5*np.cos(y*.25))&(x<b-1.8*np.clip((y+7)/8,0,1)**1.6+.5*np.cos(y*.25))
        # 앞머리: 가마에서 이마로 모이는 가는 가닥. 끝은 뾰족하고 사이로 이마가 조금 비친다
        top=-37;fan=np.clip((y-top)/(-14-top),.02,1.3);c=lean*0+part;lo,hi=a-.6,b+.6;px=c+(x-c)/fan**.62;bt=(px-lo)/(hi-lo);inb=(bt>0)&(bt<1)
        nb=9 if n!='left' else 7;eb=cut(0,1,nb,seed+20,.3);ib,fb,wb=clumps(eb,bt);r=noise(nb,seed+21)[ib]
        end=-15.2+2.5*(1-abs(2*fb-1)**1.7)-1.1*r+1.2*abs((bt-.5)*2)**3;slit=(fb*wb*(hi-lo)<.62)&(y>-19.6+2.4*r)&np.isin(ib,(2,4,7) if n!='left' else (2,4))
        bang=inb&(y<end)&~slit;whole=m.copy();m&=~(open_&np.where(inb,~bang,y>-13.6)&(y>-22))
        ff=look(noise(52,seed+22),bt);mm=look(noise(20,seed+23),bt);bb=noise(nb,seed+24)[ib]
        vb=.30+.14*(ff-.5)+.17*(mm-.5)+.10*(bb-.5);sh=np.exp(-((y+24.3-.012*(x-c)**2-2.9*(look(noise(34,seed+25),bt)-.5)*2)/3.3)**2);vb+=(.38+.34*(ff-.4))*sh*(.5+.7*mm)
        vb-=.17*sm((y+19)/5);gb=np.minimum(fb,1-fb)*wb*(hi-lo);vb-=.17*sm(1-gb/.5)*sm((y+27)/8);vb-=.12*sm((-33-y)/5)
        edge=np.minimum(bt,1-bt)*(hi-lo);vb-=.13*sm(1-edge/1.6)*sm((y+30)/8)
        v=np.where(inb&(y<end+1),vb,v)
        for s,q in((1,b),(-1,a)):                                               # 얼굴을 감싸는 옆머리의 안쪽 그늘
            if n=='left' and s<0:continue
            v-=.13*sm(1-abs(x-q)/2.4)*sm((y+16)/5)*((x-q)*s>-.5)
    return paint(np.clip(v,.0,.999),m,whole if n in FACE else m,RAMP[ramp])
def build(out,ramp):
    d=Path(out);d.mkdir(parents=True,exist_ok=True);o={f'hair-{n}':hair(n,ramp) for n in HMID};P=np.array([[int(h[i:i+2],16) for i in(0,2,4)] for h in RAMP[ramp]])
    for n,s in(('front','back'),('front-left','back-left')):                    # 목 뒤로 보이는 머리: 같은 결을 두 단계 어둡게
        a=o['hair-'+s].copy();i=(abs(a[...,None,:3].astype(int)-P).sum(-1)).argmin(-1);a[...,:3]=P[np.maximum(i-2,0)];a[a[...,3]==0]=0;o['behind-'+n]=a[:,::-1] if n=='front' else a
    for n in list(o):
        if 'left' in n:o[n.replace('left','right')]=o[n][:,::-1]
    for n,a in o.items():Image.fromarray(np.ascontiguousarray(a)).save(d/f'{n}.webp',lossless=True,exact=True)
if __name__=='__main__':
    for n in sys.argv[1:] or KIND:build(ROOT/f'art/player/base3/dots/{n}',KIND[n])
