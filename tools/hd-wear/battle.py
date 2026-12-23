"""전투 새 동작 시안: 앞팔로 지르고 뒤쪽 주먹은 허리로 당긴다. 아직 게임에 쓰지 않는다.

python tools/hd-wear/battle.py <저장할 png>
옷은 밑그림용 임시 그림이다. 공격 12장(5번째가 치는 순간)과 피격 8장.
"""
import io
import sys
import numpy as np
from multiprocessing import Pool
from PIL import Image
import poses as M,motion as T,bottoms as B
from poses import P
R=P()
GUARD=P(hx=126,hy=207.5,nx=126,ny=164,hdx=127,hdy=100,hda=-.02,hsq=.985,sq=1.02,nhx=117,nhy=188,nex=99,ney=186,fhx=148,fhy=180,fex=153,fey=190,nfx=109,ffx=146)
WIND=P(hx=120,hy=209.5,nx=115,ny=168,bx=-2,hdx=113,hdy=104.5,hda=-.09,hsq=.965,sq=1.05,nhx=117,nhy=182,nex=93,ney=187,fhx=131,fhy=186,fex=147,fey=193,nfx=107,ffx=142)
GO=P(hx=128,hy=208.5,nx=134,ny=166,bx=2,hdx=130,hdy=102,hda=.02,hsq=1,sq=1,nhx=108,nhy=187,nex=96,ney=184,fhx=171,fhy=181,fex=156,fey=187,nfx=105,nfy=230,nfa=.12,ffx=156,ffy=228,ffa=-.2)
HIT=P(hx=133,hy=209,nx=146,ny=166,bx=3,hdx=145,hdy=101.5,hda=.1,hsq=1.02,sq=.98,nhx=112,nhy=197,nex=106,ney=184,fhx=200,fhy=179,fex=178,fey=179,nfx=101,nfy=229,nfa=.28,ffx=160)
BACK=P(hx=130,hy=208,nx=134,ny=165,bx=0,hdx=132,hdy=101,hda=.02,hsq=.99,sq=1.01,nhx=110,nhy=190,nex=99,ney=184,fhx=169,fhy=184,fex=160,fey=193,nfx=106,nfy=230.5,nfa=.08,ffx=153)
HURT=P(hx=132,hy=208,nx=117,ny=167,bx=4,hdx=107,hdy=104.5,hda=-.17,hsq=.98,sq=1.0,nhx=126,nhy=196,nex=108,ney=188,fhx=160,fhy=186,fex=146,fey=188,nfx=112,ffx=151,ffy=228,ffa=-.35)
L=lambda a,b,q:{k:a[k]*(1-q)+b[k]*q for k in a}
SEQ=[L(R,GUARD,.8),L(GUARD,WIND,.6),WIND,GO,HIT,L(HIT,BACK,-.06),L(HIT,BACK,.10),L(HIT,BACK,.35),BACK,L(BACK,GUARD,.7),L(GUARD,R,.5),L(GUARD,R,.93)]
HSEQ=[L(R,HURT,.75),HURT,L(HURT,R,.05),L(HURT,R,.2),L(HURT,R,.6),L(R,GUARD,.6),L(R,GUARD,.25),R]
def frame(p):
    q=M.limbs(p);body=T.pre(T.arr(M.draw((p,False,True))));raw=M.draw((p,True))
    pg=Image.new('RGB',(1536,1024),(255,0,255));pg.paste(raw,(0,0));f=io.BytesIO();pg.save(f,'PNG');f.seek(0)
    knit=T.pre(M.tidy(np.asarray(M.cut(f)[0]).astype(float)/255));den=T.pre(T.arr(B.draw((q,'denim',True))))*(1-T.front(q))
    a=T.over(knit,T.over(den,body));return Image.fromarray((a*255).clip(0,255).round().astype('uint8'),'RGBa').convert('RGBA')
if __name__=='__main__':
    with Pool(4) as pool:fr=pool.map(frame,SEQ+HSEQ+[R],1)
    o=Image.new('RGBA',(2000,1640),(205,190,160,255))
    for i,c in enumerate(fr[:20]):o.alpha_composite(c.resize((400,400),Image.LANCZOS),(i%5*400,i//5*410))
    o.convert('RGB').save(sys.argv[1])
