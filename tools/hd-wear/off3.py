"""어깨가 드러난 윗옷(wear.json의 off)의 윗선. 008 브라운 체크 오프숄더가 쓴다.

목까지 덮은 그림(<이름>-full)을 다른 옷처럼 움직인 뒤 장면마다 여기서 윗선을 자르고 접은 단을 얹는다.
미리 자른 그림을 움직이면 팔이 돌 때 소매 윗부분이 함께 돌아 뾰족하게 솟는다.
"""
import numpy as np
from scipy.ndimage import distance_transform_edt as E
FOLD=32                                                                                    # 접은 단의 너비(그림 픽셀)
soft=lambda v:np.clip(v+.5,0,1)
def cut(o,on,arm,A,t,J,ink):
    """o 그림, on 옷인 곳, arm 소매인 곳, A와 t는 서 있는 몸통이 옮겨 간 자리, J는 관절(서 있으면 None). 내린 팔은 몸통과 같은 높이로, 든 팔은 어깨에서 잰 길이로 자른다"""
    yy,xx=np.mgrid[:512,:512].astype(float);I=np.linalg.inv(A);lx,ly=(I[k,0]*(xx-t[0])+I[k,1]*(yy-t[1]) for k in(0,1));body=ly-132-16*((lx-250)/85).clip(-1.6,1.6)**2;h=body.copy();cuff=np.zeros(on.shape,bool)
    if J is not None:
        far=np.stack([np.hypot(xx-J[k][0][0],yy-J[k][0][1]) for k in 'nf']);mine=far.argmin(0)
        for i,k in enumerate('nf'):
            r,e,p=(np.array(v,float) for v in J[k]);d=(e-r)/np.hypot(*(e-r));raised=np.clip((.7-d[1])/.35,0,1);s=(xx-r[0])*d[0]+(yy-r[1])*d[1]+np.interp(d[1],(-.3,.1),(12,-20));w=raised*np.clip((abs(lx-250)-74)/16,0,1)*(arm&(mine==i));h=h*(1-w)+s*w;cuff|=arm&(mine==i)&(np.hypot(xx-p[0],yy-p[1])<62)
    keep=on&(h>0);keep&=(E(E(np.pad(keep,1))[1:-1,1:-1]<=11)<=11)|(h>46)                      # 소매 바깥쪽의 뾰족한 모서리를 둥글린다
    o=o.astype(float).copy();o=o+(o*.62-o)*(soft((FOLD+9-h)*.5)*soft(h-FOLD)*(keep&~cuff))[...,None];o=o+(ink-o)*(soft(2.4-abs(h-FOLD))*keep)[...,None]
    edge=keep&(E(np.pad(keep,1))[1:-1,1:-1]<=6.5);o[edge]=ink;return o,keep
