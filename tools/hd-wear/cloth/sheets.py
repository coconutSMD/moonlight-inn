"""천으로 움직이는 게임 시트를 만든다: python sim.py 다음에 python sheets.py [walk sweep-start archer dance follow]

dance는 네 동작과 만세에서 돌아오는 동작(한 줄 12장), follow는 천이 뒤따르는 장면이다.
follow 줄: 0~1 동작을 마친 뒤 출렁임(동작마다 6장), 2~4 앞 세 동작에서 돌아오기(12장), 5~6 돌아온 뒤 출렁임(6장).
"""
import sys
from multiprocessing import Pool

import numpy as np
from PIL import Image

import draw as D
import sim as S

WEAR={'knit':'s-025-plum-knit','denim':'s-012-wide-denim'}
def cells(sheet):
    """시트의 칸 순서대로 (동작, 장면)"""
    if sheet=='walk':return [('walk',72+i) for i in range(24)]
    if sheet=='sweep-start':return [('sweep-start',8+i) for i in range(24)]
    if sheet=='archer':return [('archer',12+i) for i in range(24)]
    d=['dance%d'%r for r in(1,2,3,4)];row=lambda c,a,n:[(c,a+i) for i in range(n)]
    if sheet=='dance':return sum((row(c,0,12) for c in d),[])+row('dance4',28,12)
    return sum((row(c,12,6) for c in d),[])+sum((row(c,28,12) for c in d[:3]),[])+sum((row(c,40,6) for c in d),[])
def cell(job):
    who,(clip,n)=job;c,i,_=S.clips()[clip][n]
    if who=='body':return D.figure(c,i).resize((D.CELL,D.CELL),Image.LANCZOS).convert('RGBA')
    d=np.load(S.OUT/f'{clip}-{who}.npz');X=d['X'][n];p=D.M.rigged(c,i)
    if clip.startswith('dance') and n>=40:q=(n-39)/6;q=q*q*(3-2*q);X=X*(1-q)+d['X'][0]*q     # 처음과 똑같은 모습으로 멈춘다
    return D.layer(who,d['V'],d['F'],X,p,D.sweeper(c,i,p)[1])
if __name__=='__main__':
    want=sys.argv[1:] or ['walk','sweep-start','archer','dance','follow']
    with Pool(4) as pool:
        for sheet in want:
            q=cells(sheet);w=D.CELL;col=12 if sheet in('dance','follow') else 6
            for who in('body','denim','knit'):
                if who=='body' and sheet=='follow':continue                 # 몸은 dance의 같은 자세를 다시 쓴다
                page=Image.new('RGBA',(w*col,w*-(-len(q)//col)))
                for k,im in enumerate(pool.imap(cell,[(who,c) for c in q],2)):page.paste(im,(k%col*w,k//col*w))
                f=D.ART/('s-body' if who=='body' else WEAR[who])/(sheet+'.webp');page.save(f,quality=92,alpha_quality=100,method=5);print(f.parent.name,f.name,page.size,f.stat().st_size//1024,'KB',flush=True)
