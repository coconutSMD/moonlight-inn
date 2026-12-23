"""받은 머리카락 한 장(guides.py의 hair 규격)으로 게임 그림을 모두 만든다: python hair.py 024-black-bob

원본은 art/player/hd2/<이름>/source.png. 앞 겹은 보통 이름, 몸 뒤로 보이는 겹은 behind-로 시작하는 이름으로 저장한다.
가닥마다 뿌리는 머리에 붙고 끝으로 갈수록 늦게 따라오는 용수철이다. 옷과 달리 그물이 아니라 그림을 휘어 그린다.
"""
import sys
from multiprocessing import Pool

import numpy as np
from PIL import Image, ImageFilter, ImageOps
from scipy.ndimage import binary_opening, distance_transform_edt, gaussian_filter, gaussian_filter1d, label, map_coordinates, maximum_filter, minimum_filter

import draw as D
import guides as G
import poses as M
import sheets as Q
import sim as S

TYPE='hair-bob';SKIN='green';K,(X0,Y0)=G.SPEC[TYPE]                        # 받은 그림은 몸 좌표 1칸이 3px
TOP,TIP=29,164                                                            # 정수리와 머리끝의 높이
LANES=np.linspace(-78,78,27)                                              # 머리 가운데에서 잰 가닥의 자리
KS=np.linspace(0,1.06,9)                                                  # 정수리 0, 끝 1

# ── 받은 그림에서 머리카락만 떼기
def mannequin(n):
    c=G.Cell(TYPE,SKIN);c.body(M.rigged('standing',n),True,True);o=Image.new('RGBA',(G.N,G.N),(255,0,255,255));o.alpha_composite(c.im)
    return np.asarray(o.convert('RGB').resize((512,512),Image.LANCZOS)).astype(float)
def cut(cell,bare):
    """마네킹만 그린 그림과 견주어 머리카락의 진하기를 구한다. 색은 배경이 섞이지 않은 곳에서 가져온다."""
    k=1 if SKIN=='green' else 2;r,g,b=(cell[...,i] for i in range(3))
    key=lambda a:np.clip(a[...,k]-np.maximum(a[...,0],a[...,3-k]),0,None);pink=lambda a:np.clip(np.minimum(a[...,0],a[...,2])-a[...,1],0,None)
    s=maximum_filter(key(bare),5);m=maximum_filter(pink(bare),5)              # 가장자리의 섞인 색에 속지 않게 둘레에서 가장 진한 값
    al=1-np.clip(key(cell)/np.maximum(s,60)+pink(cell)/np.maximum(m,60),0,1);same=abs(cell-bare).max(-1)<26;al[same]=0
    ink=maximum_filter((key(bare)<115)&(pink(bare)<115),3);w=gaussian_filter((~ink).astype(float),3);near=gaussian_filter(np.where(ink,0,al),3)/np.maximum(w,1e-3);al=np.where(ink,np.clip((near-.7)/.25,0,1),al)      # 검은 머리와 마네킹 외곽선은 색이 같아 둘레를 보고 정한다
    al=np.clip((al-.10)/.80,0,1);al[:2]=al[-3:]=0;al[:,:2]=al[:,-2:]=0;low=np.arange(len(al))[:,None]>(161-Y0)*K;thick=gaussian_filter(binary_opening(al>.5,np.ones((4,4))).astype(float),1.2);al=np.where(low,al*np.clip(thick*2,0,1),al)      # 머리끝 아래에 남은 어깨선
    lab,n=label(al>.25);big=np.bincount(lab.ravel());big[0]=0;keep=gaussian_filter((big[lab]>60).astype(float),1.2)>.02;al=al*keep
    deep=minimum_filter(al,3)>.97;d,j=distance_transform_edt(~deep,return_indices=True);i=distance_transform_edt(al<.97,return_distances=False,return_indices=True)
    i=np.where(d<5,j,i);solid=cell[i[0],i[1]];q=np.clip((al-.80)/.2,0,1)[...,None]
    o=cell*q+solid*(1-q);other=(o[...,0]+o[...,3-k])/2;own=np.percentile((o[...,k]-other)[al>.99],70)
    near=maximum_filter((key(cell)>40).astype(float),25)
    o[...,k]=np.where(near>0,np.minimum(o[...,k],np.maximum(other+own,0)),o[...,k])               # 마네킹 곁의 가닥에 밴 색
    rimmed=np.clip(1-distance_transform_edt(al>.5)/5,0,1);m=np.clip(np.minimum(o[...,0],o[...,2])-o[...,1]-14,0,None)*rimmed*(gaussian_filter(m,3)>120);o[...,0]-=m;o[...,2]-=m*.8
    return np.dstack([o,al*255])
def flat(a):p=a.copy();p[...,:3]*=p[...,3:]/255;return p                    # 섞을 때 가장자리가 어두워지지 않게 진하기를 곱해 둔다
def gather(name):
    """(방향, 겹) → 512px 그림. behind는 정면과 비스듬한 앞에서 목 뒤로 보이는 안쪽 머리"""
    page=np.asarray(Image.open(M.ART/'hd2'/name/'source.png').convert('RGB')).astype(float);o={}
    for i,(n,l) in enumerate(G.CELLS[TYPE]):o[G.VIEWS[n],l]=cut(page[i//3*512:i//3*512+512,i%3*512:i%3*512+512],mannequin(n))
    dark=lambda a:np.dstack([gaussian_filter(a[...,:3],(2,2,0))*.42,a[...,3]])
    b=o['back','back'];cx=(M.rigged('standing',4)['head'][0]-X0)*K;y,x=np.mgrid[:512,:512].astype(float)
    o['front','behind']=dark(np.dstack([map_coordinates(b[...,c],(y,2*cx-1-x),order=1) for c in range(4)]));o['front-right','behind']=dark(o['back-right','back'])
    return {k:flat(v) for k,v in o.items()}

# ── 흔들림: 가닥마다 뿌리에서 끝으로 이어진 용수철
def swing(clip):
    """장면마다 가닥 마디가 제자리에서 밀린 거리 [장면, 가닥, 마디, xy]"""
    ps=[(M.rigged(c,i)['head'],t) for c,i,t in clip];view=M.rigged(*clip[0][:2])['view'];walk=clip[0][0] in('walk','sweep-start')
    n=len(LANES);m=len(KS);k=np.clip(KS,0,1);free=np.clip((k-.22)/.78,0,1)**1.5
    r=np.random.default_rng(5);var=gaussian_filter1d(r.uniform(-1,1,n),.8);W=(11+34*(1-free)**2)[None]*(1+.16*var[:,None]/abs(var).max())       # 끝일수록, 가닥마다 조금씩 느리다
    off=np.zeros((n,m,2));vel=np.zeros((n,m,2));last=ps[0][0].copy();hv=np.zeros(2);out=[];time=0;SUB=1/960
    side=np.clip(LANES/60,-1,1)[:,None]
    for f,(h,sec) in enumerate(ps):
        N=max(1,round(sec/SUB));a=last.copy()
        for q in range(N):
            dv=(h-a)/sec;hv+=(dv-hv)*min(1,SUB/.018);time+=SUB              # 머리의 움직임. 장면 사이에서 속도가 튀지 않게 고른다
            goal=np.zeros((n,m,2))
            if walk:                                                      # 걸을 때 뒤로 날리는 바람. 한 바퀴에 맞춰 되풀이된다
                ph=2*np.pi*time;goal[...,0]=-free*(1.5+1.1*np.sin(ph*2-LANES[:,None]*.035-k*1.6)+.5*np.sin(ph*3+1-k*2));goal[...,1]=-free*.35*(1+np.sin(ph*2-k))
            goal[...,0]+=side*np.clip(-off[...,1],0,8)*.45                  # 내려앉을 때 떠오른 머리는 옆으로 부푼다
            pull=np.zeros_like(off);pull[:,1:]=off[:,:-1]-off[:,1:]            # 윗마디가 끌어당긴다
            across=np.zeros_like(off);across[1:-1]=(off[:-2]+off[2:])/2-off[1:-1]
            acc=(goal-off)*W[...,None]**2+pull*70+across*150-vel*(8.5+9*(1-free))[None,:,None]
            vel+=acc*SUB;off+=vel*SUB
            off[...,0]-=hv[0]*SUB*free;off[...,1]-=hv[1]*SUB*free*.55         # 머리가 먼저 가고 가닥은 남는다
            lim=np.array([13.,7.])*free[None,:,None];off=np.clip(off,-lim*1.6,lim*1.6)
        last=h.copy();out.append(off.copy())
    return np.array(out),view
def bend(layer,off,view,px):
    """그림 한 겹을 가닥의 흔들림대로 휘어 px칸짜리 장면에 놓는다."""
    p=off['head'];c=8;s=256/px*c;y,x=np.mgrid[:px//c+2,:px//c+2];hx=(x+.5/c)*s-p[0];hy=(y+.5/c)*s-p[1];a,q=off['tilt'];hx,hy=(hx*np.cos(a)+hy*np.sin(a))*q**.6,(hy*np.cos(a)-hx*np.sin(a))/q+96;d=off['d'];home=M.rigged('standing',G.VIEWS.index(view))['head']
    lim=lambda v:np.sign(v)*15*np.tanh(abs(v)/15);dx=dy=0
    for _ in range(5):                                                     # 휜 뒤의 자리에서 원래 자리를 거꾸로 찾는다
        u=np.interp(hx-dx,LANES,np.arange(len(LANES)));t=np.interp((hy-dy-TOP)/(TIP-TOP),KS,np.arange(len(KS)))
        dx=lim(map_coordinates(d[...,0],(u,t),order=1,mode='nearest'));dy=map_coordinates(d[...,1],(u,t),order=1,mode='nearest');dy=dy-dx**2*.022*np.clip((hy-TOP)/(TIP-TOP),0,1)
    y,x=np.mgrid[:px,:px];big=lambda q:map_coordinates(q,(y/c,x/c),order=1);hx,hy,dx,dy=map(big,(hx,hy,dx,dy))
    sx=(hx-dx+home[0]-X0)*K-.5;sy=(hy-dy-96+home[1]-Y0)*K-.5
    return np.dstack([map_coordinates(layer[...,c],(sy,sx),order=1) for c in range(4)])
def arms(p,px):
    """머리보다 앞에 오는 손과 팔. 팔은 소매 두께까지 비운다."""
    b=S.body(S.joints(p));z=np.zeros((px,px));y,x=(np.mgrid[:px,:px]+.5)*256/px
    for k in(1,2):
        a=D.dense(b[b[:,5]==k]);n=len(a)
        for i in range(int(n*.30),n):
            t=i/n;z=np.maximum(z,np.clip((a[i,3]+(1.5 if t>.80 else 3.4)-np.hypot(x-a[i,0],y-(236-a[i,1])))*px/256+.5,0,1))
    return z
def over(a,b):return a+b*(1-a[...,3:]/255)
def picture(q,px):
    o=q.copy();o[...,:3]/=np.maximum(q[...,3:]/255,1e-3);return Image.fromarray(o.clip(0,255).round().astype('uint8'),'RGBA')
def hair(L,c,i,d,px,behind=False):
    """한 장면의 머리카락. 뒤에서 보는 방향과 옆에서는 뒷머리도 머리보다 앞에 온다."""
    p=M.rigged(c,i);v=p['view'];w=px*2;off=dict(head=p['head'],d=d,tilt=(p['ha'],p['q']))
    if behind:
        if (v,'behind') not in L:return Image.new('RGBA',(px,px))
        a=bend(L[v,'behind'],off,v,w)
    else:
        a=np.zeros((w,w,4))
        for l in('back','front'):
            if (v,l) in L:a=over(bend(L[v,l],off,v,w),a)
        if c.startswith('dance') or c in('recover','archer'):a=a*(1-arms(p,w))[...,None]
    return picture(a.reshape(px,2,px,2,4).mean((1,3)),px)

CLIPS=S.clips()
def moves(clip):
    d,_=swing(CLIPS[clip])
    if clip.startswith('dance'):
        q=np.clip((np.arange(len(d))-12.)/5,0,1);q[18:28]=1;q[28:40]=0;q[40:]=np.arange(1,7)/6;q=q**2*(3-2*q);d=d*(1-q)[:,None,None,None]      # 멈춘 장면에서는 제자리로 돌아와 있다
    return clip,d
def cell(job):clip,n,behind=job;c,i,_=CLIPS[clip][n];return hair(ART,c,i,SWING[clip][n],D.CELL,behind)
if __name__=='__main__':
    name=sys.argv[1];want=sys.argv[2:] or ['stand','walk','sweep-start','archer','dance','follow'];ART=gather(name);out=D.ART/('s-'+name);out.mkdir(exist_ok=True)
    save=lambda im,f:(im.save(out/(f+'.webp'),quality=92,alpha_quality=100,method=5),print(f,im.size,(out/(f+'.webp')).stat().st_size//1024,'KB',flush=True))
    still=np.zeros((len(LANES),len(KS),2))
    if 'stand' in want:
        for n,v in enumerate(G.VIEWS):
            for b in(False,True):
                if b and (v,'behind') not in ART:continue
                im=hair(ART,'standing',n,still,512,b);t='behind-' if b else 'stand-';save(im,t+v)
                if v.endswith('right'):save(ImageOps.mirror(im),t+v.replace('right','left'))
        a=hair(ART,'standing',0,still,1024,True);a.alpha_composite(hair(ART,'standing',0,still,1024));a=a.crop(a.getchannel('A').point(lambda v:255*(v>8)).getbbox());a.thumbnail((224,224),Image.LANCZOS);save(a,'icon')
    with Pool(4) as pool:SWING=dict(pool.map(moves,[c for c in CLIPS if c in want or c.startswith('dance') and {'dance','follow'}&set(want)],1))
    with Pool(4) as pool:
        for s in want:
            if s=='stand':continue
            q=Q.cells(s);w=D.CELL;col=12 if s in('dance','follow') else 6
            for b in((False,True) if col==12 else (False,)):
                page=Image.new('RGBA',(w*col,w*-(-len(q)//col)))
                for k,im in enumerate(pool.imap(cell,[(*j,b) for j in q],2)):page.paste(im,(k%col*w,k//col*w))
                save(page,('behind-' if b else '')+s)
