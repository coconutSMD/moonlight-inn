"""부위별 공통 밑그림(art/player/kit/)을 만들고, 받은 그림을 명령 하나로 게임에 넣는다.

python tools/hd-wear/kit3.py guide                                   밑그림 다시 만들기
python tools/hd-wear/kit3.py add 상의 001-white-tee 그림1 그림2 그림3    자르기 → 도트 → 검사 → 게임 목록 → 미리보기(--out 폴더)
  1번 판 한 장만 줘도 된다(rig3.py가 동작을 만든다). 그림 순서는 몰라도 된다. 파란 밑그림이면 --blue, 치마면 --skirt, 새 코스튬처럼 굵은 도트로 찍으려면 --coarse.
  한 장을 받을 때는 검사와 자리 맞춤까지 하는 source3.py를 쓴다. 끝나면 tools/prep-assets.py를 돌린다.

요청문은 docs/코스튬-공통-요청문.md. 옷 목록은 art/player/base3/wear.json.
모든 1번 판은 3칸×2줄(앞, 오른쪽 비스듬한 앞, 오른쪽 옆 / 오른쪽 비스듬한 뒤, 뒤, 왼쪽 비스듬한 앞).
2번 판은 4칸×3줄(걷기 6, 쓸기 6), 3번 판은 4칸×3줄(댄스 6, 점프 3, 활쏘기 3). 옷이 있는 높이만 담아 한 칸의 도트 크기를 지킨다.
"""
import sys,json,argparse,itertools,subprocess
from pathlib import Path
from concurrent.futures import ProcessPoolExecutor
import numpy as np
from PIL import Image
from scipy.ndimage import binary_closing,binary_dilation,binary_erosion,binary_fill_holes,binary_opening,distance_transform_edt,gaussian_filter
import body3,sheets3
from body3 import Page,view,body
from sheets3 import ROOT,ORDER,mannequin,HMID
KIT=ROOT/'art/player/kit';BASE=ROOT/'art/player/base3';BOOK=BASE/'wear.json'
# 부위: 게임 자리, 밑그림 이름, 장수
PARTS={'상의':('top','상의',3),'외투':('outer','상의',3),'장갑':('gloves','상의',3),'하의':('bottom','하의',3),'원피스':('onepiece','원피스',3),'신발':('shoes','하의',3),
       '머리':('hair','머리',1),'긴머리':('hair','긴머리',1),'모자':('hat','모자',1),'얼굴':('face','얼굴',1),'가방':('back','가방',1),'손':('hand','손',1),'머리장식':('ornament','모자',1)}
# 머리 쪽 판: 한 칸(단위)의 픽셀, 턱끝의 높이
HEADS={'머리':(10,448),'긴머리':(8,344),'모자':(8,372),'얼굴':(10,448)}
ACTS={'walk':'front-right','sweep':'front-right','dance':'front','jump-archery':'front-and-right'}
PAGES={2:[('walk',i) for i in range(6)]+[('sweep',i) for i in range(6)],3:[('dance',i) for i in range(6)]+[('jump-archery',i) for i in range(6)]}
CW,CH=384,1024/3;TOP={'상의':(36,432),'하의':(96,496),'원피스':(36,486)}                 # 512칸에서 담는 높이
SIZE={'상의':11.5/14,'하의':11.5/14,'원피스':.74}                                     # 한 칸에 담는 배율. 원피스는 목부터 발까지 담아 조금 작다
KEY={'green':[(0,96,0),(0,236,0),(160,255,0),(0,176,80)],'blue':[(0,40,120),(40,110,255),(0,200,255),(60,60,190)]};BG=(255,0,255)
def spot(kind,i):
    """동작 판에서 i번째 장면의 512칸 (0,0)이 놓이는 자리"""
    return i%4*CW+CW/2-256*SIZE[kind],i//4*CH+6-TOP[kind][0]*SIZE[kind]
def base(act):return Image.open(BASE/act/f'{ACTS[act]}.png').convert('RGB')
def tile(im,i):return np.asarray(im)[i//3*512:i//3*512+512,i%3*512:i%3*512+512]
def legs(act,i):
    """팔 없는 동작 마네킹. 몸통은 먼저 받은 바지 그림의 팔 없는 몸통을, 다리는 맨몸 동작을 쓴다"""
    import motion3 as M
    ref=tile(base(act),i);c=tile(Image.open(BASE/act/f'wear/012-wide-denim-{ACTS[act]}.png').convert('RGB'),i);_,dx,dy=M.offset(c,ref,False);c=np.roll(c,(-dy,-dx),(0,1))
    l=M.man(ref);w=M.man(c);cloth=M.split(c);d=np.zeros(l.shape,bool);z,n=M.label(np.isin(l,(2,3)))
    for k in range(1,n+1):
        q=z==k
        for v in(2,3):
            zz,m=M.label(q&(l==v))
            for h in range(1,m+1):
                p=zz==h
                if p.sum()>150 and np.nonzero(p.any(1))[0][0]<250:d|=p                      # 팔
    leg=np.isin(l,(2,3))&~d;z,_=M.label(leg);leg&=np.bincount(z.ravel())[z]>1500;o=np.full(l.shape,4);near=distance_transform_edt(~leg)<=8;o[near&(l==0)]=0;o[leg]=l[leg]      # 다리와 그 외곽선
    low=np.arange(512)[:,None]>np.nonzero(cloth.any(1))[0][0]-4                             # 바지 허리 위는 받은 몸통, 아래는 맨몸 몸통
    disk=lambda r:np.hypot(*np.mgrid[-r:r+1,-r:r+1])<=r+.3
    m=np.where(low,(l==1)|((w!=4)|cloth)&d,w==1);m=binary_opening(binary_fill_holes(binary_closing(m,disk(9))),disk(16));z,n=M.label(m);q=np.bincount(z.ravel());q[0]=0;m=z==q.argmax()
    m=gaussian_filter(m.astype(float),9)>.46;m=binary_dilation(m,disk(3));o[m]=1;o[m&(distance_transform_edt(m)<=6)]=0;return o
def codes(kind,act,i):
    import motion3 as M
    return legs(act,i) if kind=='하의' else M.man(tile(base(act),i))
def moves(kind,page,color):
    o=np.zeros((1024*2,1536*2,3),'uint8');o[:]=BG;P=np.array([*KEY[color],BG],'uint8')
    for i,(act,k) in enumerate(PAGES[page]):
        l=codes(kind,act,k);a,b=TOP[kind];l[:a]=4;l[b:]=4;x0,y0=spot(kind,i);x0*=2;y0*=2;s=SIZE[kind]*2;w=int(CW*2);h=int(CH*2);X=i%4*w;Y=int(i//4*CH*2)
        yy=np.floor((np.arange(Y,Y+h)+.5-y0)/s).astype(int);xx=np.floor((np.arange(X,X+w)+.5-x0)/s).astype(int);u=(xx>=0)&(xx<512);v=(yy>=0)&(yy<512);c=np.full((h,w),4);c[np.ix_(v,u)]=l[np.ix_(yy[v],xx[u])];o[Y:Y+h,X:X+w]=P[c]
    return Image.fromarray(o).resize((1536,1024),Image.BOX)
def skin(color):
    k=KEY[color];return dict(ink=k[0],t=[k[1]]*2+[tuple(int(v*.93) for v in k[1])]*2)
def heads(kind,color):
    """머리 쪽 판. 모자는 단발만큼 부푼 머리 모양(진한 색) 위에 씌운다"""
    g,hy=HEADS[kind];o=Image.new('RGBA',(1536,1024),(*BG,255));sk=skin(color)
    for i,n in enumerate(ORDER):
        l=n.replace('right','left');p=Page(g,512,256-HMID[l]*g,hy,6)
        if l=='front-left':body(p,sk);body3.head(p,sk)
        else:view(p,sk,{'left':'side','back-left':'back-side'}.get(l,l))
        if kind=='모자':
            m=np.zeros((512,512),bool)
            for front in((0,) if 'back' in l else (0,1) if l=='left' else (1,)):q=Page(g,512,256-HMID[l]*g,hy,6);sheets3.bob(q,l,front);m|=q.a[...,3]>0
            p.a[m]=(*KEY[color][3],255);p.a[m&(distance_transform_edt(m)<=6)]=(*KEY[color][0],255)
        a=p.a[:,::-1].copy() if 'right' in n else p.a;o.alpha_composite(Image.fromarray(a),(i%3*512,i//3*512))
    return o.convert('RGB')
def stands(color,arms):
    o=Image.new('RGBA',(1536,1024),(*BG,255))
    for i,n in enumerate(ORDER):o.alpha_composite(mannequin(n,skin(color),arms),(i%3*512,i//3*512))
    return o.convert('RGB')
def where(kind,page=0,color='green'):
    return KIT/('초록' if color=='green' else '파랑')/f"{kind}{f'-{page}' if page else ''}{'' if color=='green' else '-파랑'}.png"
def one(job):
    kind,page,color=job;p=where(*job);p.parent.mkdir(parents=True,exist_ok=True)
    (heads(kind,color) if kind in HEADS else moves(kind,page,color) if page>1 else stands(color,kind!='하의')).save(p,optimize=True)
def guide():
    jobs=[(k,p,c) for c in KEY for k,p in [(h,0) for h in HEADS]+[(k,p) for k in TOP for p in(1,2,3)]+[('가방',0),('손',0)]]
    with ProcessPoolExecutor(4) as pool:list(pool.map(one,jobs))
# ---- 받은 그림 넣기 ----
def picture(path):
    im=Image.open(path).convert('RGB');return np.asarray(im if im.size==(1536,1024) else im.resize((1536,1024),Image.LANCZOS))
def ground(a):
    """배경. 보라색 물건은 남기고, 배경이 섞인 가장자리는 뺀다"""
    r,g,b=(a[...,i].astype(int) for i in range(3));return (r-g>110)&(b-g>110)&(abs(r-b)<60)
def unblue(a):
    """파란 밑그림을 초록 밑그림처럼 바꾼다. 물건의 초록과 파랑도 맞바꾸고 wear3.back이 마지막에 되돌린다"""
    r,g,b=(a[...,i].astype(int) for i in range(3));out=a[...,[0,2,1]].copy();K=np.array(KEY['blue']);m=(b-r>25)&(b-g>25)&~ground(a);out[m]=np.array(KEY['green'],'uint8')[((a[m][:,None].astype(int)-K)**2).sum(-1).argmin(-1)];out[ground(a)]=BG;return out
def sort(pics,part,color):
    """어느 그림이 몇 번 판인지 윤곽으로 찾는다. 돌려주는 값은 1번 판부터의 그림과 닮은 정도"""
    _,kind,n=PARTS[part];n=1 if n==3 and len(pics)==1 else n;small=lambda a:~ground(a)[::4,::4];ref=[small(picture(where(kind,p,color))) for p in((1,2,3) if n==3 else (1,) if PARTS[part][2]==3 else (0,))]
    score=np.array([[(small(a)&r).sum()/(small(a)|r).sum() for r in ref] for a in pics]);best=max(itertools.permutations(range(n)),key=lambda q:sum(score[q[k],k] for k in range(n)));return [pics[k] for k in best],[round(float(score[best[k],k]),2) for k in range(n)]
def unpack(a,kind,page,name):
    """동작 판을 예전 규격(동작마다 여섯 칸, 한 칸 512)으로 펼쳐 저장한다. 뒤의 도구는 그대로 쓴다"""
    j=np.arange(512)+.5
    for act in ACTS:
        got=[(i,k) for i,(q,k) in enumerate(PAGES[page]) if q==act]
        if not got:continue
        o=np.zeros((1024,1536,3),'uint8');o[:]=BG
        for i,k in got:
            x0,y0=spot(kind,i);x=np.floor(j*SIZE[kind]+x0).astype(int);y=np.floor(j*SIZE[kind]+y0).astype(int);u=(x>=i%4*CW)&(x<i%4*CW+CW);v=(y>=np.ceil(i//4*CH))&(y<np.floor(i//4*CH+CH));c=np.zeros((512,512,3),'uint8');c[:]=BG;c[np.ix_(v,u)]=a[np.ix_(y[v],x[u])];o[k//3*512:k//3*512+512,k%3*512:k%3*512+512]=c
        d=BASE/act/'wear';d.mkdir(parents=True,exist_ok=True);Image.fromarray(o).save(d/f'{name}-{ACTS[act]}.png')
HEADX={'front':128,'back':128,'front-right':113.5,'back-right':113.5,'right':112.25,'front-left':142.5}
def headdots(a,name,kind):
    """머리 쪽 판의 한 칸들을 도트로. 돌려주는 값은 방향마다의 그림과, 그 그림을 뒤쪽 머리처럼 어둡게 하는 함수"""
    import wear3,hair3
    g,hy=HEADS[kind];f={}
    for i,n in enumerate(ORDER):
        c=tile(a,i);m=wear3.split(c)&~ground(c)&~fringe(c);z,_=hair3.label(m,np.ones((3,3)));q=np.bincount(z.ravel());q[0]=0;f[n]=hair3.dots(c,HEADX[n]*body3.R,g,hy,m&(q[z]>(400 if '머리' in kind else 60)))
    if wear3.coarse(name):f={n:wear3.chunky(*q) for n,q in f.items()}
    P=wear3.palette([c[on] for c,on in f.values()],*((24,) if wear3.coarse(name) else ()));return {n:wear3.snap(c,on,P) for n,(c,on) in f.items()},lambda o:wear3.snap(o[...,:3]*.72,o[...,3]>0,P)
def fringe(c):
    """초록 마네킹이나 분홍 배경이 섞인 흐린 가장자리"""
    r,g,b=(c[...,i].astype(int) for i in range(3));bg=binary_dilation(ground(c),iterations=3);return bg&(np.minimum(r,b)-g>46+.22*g)&(abs(r-b)<60)|(g-r>14)&(g-b>14)&binary_dilation((g-r>90)&(g-b>90),iterations=3)
def mirror(o):
    for n in('right','back-right'):o[n.replace('right','left')]=o[n][:,::-1].copy()
    return o
def rigid(a,name,part):
    """한 장짜리 부위를 겹으로 나눠 dots/<이름>/<겹>-<방향>.webp에 둔다"""
    import wear3
    kind=PARTS[part][1];L={}
    if kind in HEADS:
        o,dark=headdots(a,name,kind);o=mirror(o)
        for n,v in o.items():L[f'wear-{n}']=v
        if part in('머리','긴머리'):
            for n,src in(('front','back'),('front-right','back-right'),('front-left','back-left')):L[f'behind-{n}']=dark(o[src][:,::-1] if n=='front' else o[src])
        if part=='모자':
            ref=mirror({n:guide_dots(kind,i) for i,n in enumerate(ORDER)})
            for n,v in o.items():L[f'cut-{n}']=hatcut(v[...,3]>0,ref[n])
        if part=='얼굴':L={k:v for k,v in L.items() if 'back' not in k}
    else:
        wear3.main(name);d=BASE/f'dots/{name}'
        for n in('front','front-right','right','back-right','back','back-left','left','front-left'):
            v=np.array(Image.open(d/f'stand-{n}.webp').convert('RGBA'))
            if part=='가방' and 'back' not in n:                                             # 몸 밖으로 보이는 부분은 몸 뒤, 몸 위의 끈은 옷 앞
                m=np.asarray(Image.open(BASE/f'dots/charcoal/stand-{n}.webp').convert('RGBA'))[...,3]>0;b=v.copy();b[m]=0;v[~m]=0;L[f'behind-{n}']=b
            L[f'wear-{n}']=v
    d=BASE/f'dots/{name}';d.mkdir(parents=True,exist_ok=True)
    for f in d.glob('*.webp'):f.unlink()
    for k,v in L.items():Image.fromarray(np.ascontiguousarray(wear3.back(v,name) if kind in HEADS else v)).save(d/f'{k}.webp',lossless=True,exact=True) if v.any() else None      # 가방과 손은 wear3.main이 이미 색을 되돌렸다
def guide_dots(kind,i):
    import wear3,hair3
    g,hy=HEADS[kind];c=tile(picture(where(kind)),i);return hair3.dots(c,HEADX[ORDER[i]]*body3.R,g,hy,~ground(c))[1]
def hatcut(hat,head):
    """모자가 머리 꼭대기를 덮은 세로줄에서 모자 위로 솟은 머리카락을 지운다. 귀 장식이나 머리띠처럼 덮지 않는 것은 지우지 않는다"""
    o=np.zeros((*hat.shape,4),'uint8');xs=[x for x in np.nonzero(hat.any(0))[0] if head[:,x].any() and hat[:,x].argmax()<=head[:,x].argmax()+3*body3.R]
    for x in xs:o[:hat[:,x].argmax()+1,x,3]=255
    if len(xs)>40*body3.R:
        for x0,side in((xs[0],range(xs[0])),(xs[-1],range(xs[-1]+1,hat.shape[1]))):
            y=np.nonzero(hat[:,x0])[0][-1]
            for x in side:o[:y,x,3]=np.where(hat[:y,x],0,255)
    return o
def add(part,name,files,out,blue=False,cid=None,skirt=False,coarse=False):
    from collections import OrderedDict
    slot,kind,n=PARTS[part];one=len(files)==1 and n==3;assert one or len(files)==n,f'{part}은 그림 {n}장이 필요해요';color='blue' if blue else 'green';pics,like=sort([picture(f) for f in files],part,color);print('판과 닮은 정도',like,'(3장짜리가 0.7보다 낮으면 밑그림이 바뀐 것)')
    book=json.loads(BOOK.read_text(encoding='utf-8'));kd=dict(part=part,slot=slot,id=cid or 'costume-'+name[:3])
    if blue:kd['blue']=True;pics=[unblue(a) for a in pics]
    if skirt:kd['skirt']=True                                                              # 치마는 두 다리로 가르지 않고 한 자락으로 움직인다
    if coarse:kd['coarse']=True                                                            # 굵은 도트
    if one or n==1:kd['source']=True                                                       # 한 장으로 받은 그림
    if book.get(name,{}).get('high'):kd['high']=True                                        # 상의 위에 입는 하의라는 표시는 그림을 바꿔도 남긴다
    book[name]=kd;BOOK.write_text(json.dumps(OrderedDict(sorted(book.items())),ensure_ascii=False,indent=1)+'\n',encoding='utf-8')
    (BASE/'wear').mkdir(exist_ok=True);Image.fromarray(pics[0]).save(BASE/f'wear/{name}.png')
    import wear3,export3
    if one:import rig3;rig3.main(name);wear3.main(name);print('한 장으로 동작 24칸을 만들었어요')
    elif n==3:
        for page in(2,3):unpack(pics[page-1],kind,page,name)
        wear3.main(name);check(part,name)
    else:rigid(pics[0],name,part)
    print(export3.main(name)[name],'겹');export3.listing();preview(name,out)
def check(part,name):
    """몸이 밀렸거나 옷이 빠진 칸을 알려 준다. 칸 번호는 받은 판에서 왼쪽 위부터 센다"""
    import motion3 as M
    bad=[]
    for page in(2,3):
        area=[]
        for i,(act,k) in enumerate(PAGES[page]):
            c=tile(Image.open(BASE/act/f'wear/{name}-{ACTS[act]}.png'),k);s,x,y=M.offset(c,tile(base(act),k),PARTS[part][1]!='하의');area.append(int(M.split(c).sum()))
            if s<(.5 if act=='jump-archery' and k==0 else .7) or max(abs(x),abs(y))>9:bad.append(f'{page}번 판 {i+1}번 칸: 마네킹이 밀리거나 바뀜(닮음 {s:.2f}, 가로 {x}, 세로 {y})')
        for i,v in enumerate(area):
            if v<np.median(area)*.5:bad.append(f'{page}번 판 {i+1}번 칸: 옷이 너무 작거나 없음')
    print('\n'.join(bad) or '모든 칸의 자리와 크기가 맞아요')
def order():
    """겹치는 순서는 게임(dev/index.html)의 표를 그대로 읽는다"""
    t=(ROOT/'dev/index.html').read_text(encoding='utf-8');i=t.index('const NEW_KEEPER_BASE=');j=t.index('// 입은 것이 모두 새 그림이면',i);return json.loads(subprocess.check_output(['node','-e',t[i:j]+';console.log(JSON.stringify({...NEW_KEEPER_ORDER,tucked:NEW_KEEPER_TUCKED}))']))
def scenes(outfit,pose,table,swap=None):
    """게임(layNewKeeper)과 같은 방법으로 겹친 512칸 그림들. 서 있는 방향이면 한 장, 동작이면 장면 수만큼. swap은 상의 그림을 바꿔치기한다"""
    import export3 as X
    own=dict(skin='charcoal',props='props');own.update(outfit);table=table['tucked'] if 'tucked' in table and (X.OUT/str(own.get('bottom'))/'waist-front.webp').exists() else table;move=pose in X.POSES;still=X.still(pose) if move else pose;L=[]
    def get(who,part):
        for p in (pose,)+((still,) if move and (who in('back','hair','hat','face','ornament') or part=='head') else ()):
            f=X.OUT/str(own.get(who))/f'{part}-{p}.webp'
            if who in own and f.exists():im=Image.open(f).convert('RGBA');return swap(im) if swap and who=='top' and part!='cut' else im
    for who,part,*off in table.get(pose,table['stand']):
        a=get(who,part)
        if a is not None:L.append((a,[c for c in(get(*off[k:k+2]) for k in range(0,len(off),2)) if c is not None]))
    def put(a,k):
        if a.width==X.N:return a.transform(a.size,Image.AFFINE,(1,0,-X.shift(pose,k)[0],0,1,-X.shift(pose,k)[1])) if move else a
        x,y,w,h=X.CELL if a.width==X.CELL[2]*X.COLS else X.PROPS;o=Image.new('RGBA',(X.N,X.N));o.paste(a.crop((k%X.COLS*w,k//X.COLS*h,k%X.COLS*w+w,k//X.COLS*h+h)),(x,y));return o
    out=[]
    for k in range(len(X.T.frames(pose)) if move else 1):
        o=Image.new('RGBA',(X.N,X.N))
        for a,cuts in L:
            v=np.array(put(a,k))
            for c in cuts:v[np.asarray(put(c,k))[...,3]>0]=0
            o.alpha_composite(Image.fromarray(v))
        out.append(o)
    return out
def preview(name,out):
    """다른 옷과 섞어 입은 모습 두 벌. 확인용 그림이라 저장소에 넣지 않는다"""
    out=Path(out);out.mkdir(parents=True,exist_ok=True);slot=json.loads(BOOK.read_text(encoding='utf-8'))[name]['slot'];table=order();both=slot in('top','bottom');mix={'top':'025-plum-knit','bottom':'012-wide-denim','hair':'024-black-bob','face':'033-smile','shoes':'040-black-ankle-boots'} if slot!='onepiece' else {'hair':'024-black-bob','face':'033-smile','shoes':'040-black-ankle-boots'};plain={'hair':'042-long-waves','face':'027-calm',**({'top':'001-white-tee','bottom':'002-black-shorts'} if both else {'onepiece':'045-white-dress'} if slot!='onepiece' else {})}
    S=512;bg=(205,222,196,255);rows=[[im for n in('front','front-right','right','back-right','back','back-left','left','front-left') for im in scenes(s,n,table)] for s in({**plain,slot:name,'skin':'pale'},{**mix,slot:name,'skin':'light'})]
    A={p:scenes({**mix,slot:name,'skin':'light'},p,table) for p in('walk','sweep','dance','archer')};rows+=[A['walk'][::3],[*A['sweep'][::5],*A['archer'][::10]],[*A['dance'][3::4]]]
    o=Image.new('RGBA',(8*S,len(rows)*S),bg)
    for r,row in enumerate(rows):
        for i,im in enumerate(row[:8]):o.alpha_composite(im,(i*S,r*S))
    o.convert('RGB').save(out/f'{name}.png')
    seq=[*A['walk']*2,*A['sweep'],*A['sweep'][::-1],*[f for k in(0,8,16) for f in(*A['dance'][k:k+8],*[A['dance'][k+7]]*8,*A['dance'][k:k+8][::-1])],*A['dance'][24:],*A['archer'],*[A['archer'][-1]]*15];g=[]
    for im in seq:f=Image.new('RGBA',(S,S),bg);f.alpha_composite(im);g.append(f.convert('RGB').crop((30,20,482,500)))
    pal=o.convert('RGB').resize((768,480)).quantize(255);g=[f.quantize(palette=pal,dither=0) for f in g];g[0].save(out/f'{name}.gif',save_all=True,append_images=g[1:],duration=30,loop=0);print('미리보기',out/f'{name}.png')
if __name__=='__main__':
    p=argparse.ArgumentParser();q=p.add_subparsers(dest='do',required=True);q.add_parser('guide');a=q.add_parser('add');a.add_argument('part',choices=PARTS);a.add_argument('name');a.add_argument('files',nargs='+');a.add_argument('--blue',action='store_true');a.add_argument('--skirt',action='store_true');a.add_argument('--coarse',action='store_true');a.add_argument('--id');a.add_argument('--out',required=True);v=p.parse_args()
    guide() if v.do=='guide' else add(v.part,v.name,v.files,v.out,v.blue,v.id,v.skirt,v.coarse)
