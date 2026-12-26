"""서 있는 그림 한 장(1번 판)만 받고 움직이는 24칸을 만든다. 윗옷과 치마에 쓴다. 새로 그리지 않고 받은 그림과 옷본을 옮긴다.

가진 옷을 다시 만들 때(003 스커트, 006 블라우스 같은 것) 쓴다. 새로 받은 한 장은 rig3.py가 동작을 만든다.
- 윗옷: 몸판은 받은 그림을 장면의 몸통대로 옮긴다. 긴소매는 플럼 니트의 소매 모양을 받은 옷의 색으로 물들인다. 반소매는 tee3.py와 같다.
- 치마: 받은 그림을 허리의 움직임대로 옮긴다. 다리는 치마 밑에서 따로 움직인다.
"""
import sys
import numpy as np
from PIL import Image
import motion3 as M
import tee3,long3
from sheets3 import ROOT,ORDER
BASE=ROOT/'art/player/base3';PLATES=tee3.ACTS;BG=np.array((255,0,255),'uint8')
def long(name):
    """긴소매인지: 앞모습에서 팔꿈치 아래의 팔이 옷에 덮였는지 본다"""
    c=tee3.stood(name)['front'];on=M.split(c);return float(on[236:262,96:150].mean())>.35
def colors(name):
    t=tee3.tones(tee3.stood(name)['front']);return np.array([t['line'],t['shade'],t['base'],t['light']],float)
def save(name,act,cells):Image.fromarray(np.concatenate([np.concatenate(cells[k:k+3],1) for k in(0,3)])).save(BASE/act/f'wear/{name}-{PLATES[act]}.png')
def top(name,paint=None):
    """paint(장면, 소매 색, 소매 자리)로 소매에 줄무늬 같은 무늬를 더할 수 있다"""
    if not long(name):tee3.main(name,free=True);return 'short'
    G=long3.build(name,free=True);cols=colors(name)
    for act in PLATES:
        done=[]
        for i in range(6):
            g=G[act,i];o=g['ref'].astype(float).copy();arm=g['on']&((g['full'])|~g['cloth']);o[g['on']]=g['art'][g['on']];s=np.stack([np.interp(g['t'],(.12,.62,1,1.15),cols[:,k]) for k in range(3)],-1)
            if paint:s=paint(g,s)
            o[arm]=s[arm];e=g['on']&(g['t']<.12);o[e]=cols[0];done.append(o.clip(0,255).round().astype('uint8'))
        save(name,act,done)
    return 'long'
def skirt(name):
    S=tee3.stood(name)
    for act in PLATES:
        done=[]
        for i in range(6):
            c=S[tee3.VIEW(act,i)];z,_=M.label(M.split(c));n=np.bincount(z.ravel());n[0]=0;on=z==n.argmax();A,t=tee3.matrix(act,i);m=tee3.move(on.astype(float),A,t)>.5;a=c.astype(float).copy();from_=tee3.E(~on,return_distances=False,return_indices=True);a=a[from_[0],from_[1]];a=tee3.move(a,A,t)
            o=M.cells(BASE/act/f'{PLATES[act]}.png')[i].copy();o[m]=a[m].clip(0,255);done.append(o)
        save(name,act,done)
    return 'skirt'
def main(name,part):return skirt(name) if part=='하의' else top(name)
if __name__=='__main__':print(main(sys.argv[1],sys.argv[2]))
