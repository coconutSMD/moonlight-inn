"""새 몸과 새 옷을 게임이 겹쳐 쓰는 겹 그림(dev/img/innkeeper/)으로 내보낸다. 몸, 옷, 머리를 따로 저장해 어떤 조합으로도 입힌다.

python tools/hd-wear/export3.py            전부(4코어에서 몇 분)
python tools/hd-wear/export3.py 025-plum-knit   한 가지만(charcoal, light, props도 된다)

겹 이름은 dev/index.html의 NEW_KEEPER_ORDER와 같다. cut은 아래 옷을 지우는 판이다. 하의 cut은 내보내지 않고 옆선을 맞출 때만 쓴다.
waist와 trunk도 지우는 판이다. 허리가 높은 하의(wear.json의 high)를 상의 위에 입힐 때 waist는 상의에서 허리 아래를, trunk는 상의에서 소매만 남기고 지운다.
서 있는 그림은 512x512 한 장이다. 동작 시트는 한 줄에 여섯 칸이고, 한 칸은 512칸 그림에서 CELL 자리만 잘라 담는다(소품은 PROPS 자리).
동작의 장면 목록은 tween3.frames다. 머리와 머리카락처럼 모양이 그대로인 것은 시트를 만들지 않고, 게임이 서 있는 그림을 장면마다의 자리(shift)로 옮겨 그린다.
"""
import sys
from concurrent.futures import ProcessPoolExecutor
from PIL import ImageDraw
from scipy.ndimage import binary_dilation,binary_opening
import tween3 as T
from fit3 import finish, cuffs, cover_waist, join_strap
import wardrobe
from motion3 import *
from tween3 import opened,closed
from body3 import HEAD,OY,K,Page
BASE=ROOT/'art/player/base3';OUT=ROOT/'dev/img/innkeeper'
SIDES=('front','front-right','right','back-right','back','back-left','left','front-left');POSES=('walk','sweep','dance','archer')
WEAR={k:v['slot'] for k,v in wear3.KIND.items()}                                     # art/player/base3/wear.json
CELL=(128,256,256,232);PROPS=(40,96,432,400);COLS=6                                  # 가로, 세로, 너비, 높이
op=lambda p:np.asarray(Image.open(p).convert('RGBA'))
dot=lambda x,y:((x-256)/G*K+N/2,(y-FOOT)/G*K+N*15/16)
FRONT=lambda pose:pose=='dance';still=lambda pose:'front' if FRONT(pose) else 'front-right'
lerp=lambda a,b,u:np.array(a,float)+(np.array(b,float)-a)*u
@lru_cache(None)
def lift(key):
    """받은 장면에서 머리가 서 있는 그림보다 옮겨 간 자리"""
    act,i=key
    if act=='stand':return 0,0
    if act=='walk':return 0,(0,-R,-R)[i%3]
    g=cells(ROOT/f'art/player/template/base/{act}-green.png')[3 if i>2 and act=='jump-archery' else 0];t0,x0,_=neck(man(g));t,x,_=neck(man(T.picture(act)[i]));return (x-x0)/G*K,(t-t0)/G*K
def shift(pose,k):a,b,u=T.frames(pose)[k];return tuple(int(v) for v in lerp(lift(a),lift(b),u).round())
def grip(l,k):
    """손 가운데(그림 픽셀)와 반지름: 팔 색 덩어리에 들어가는 가장 큰 원"""
    m=l==k;m[330:]=False;d=E(m);x=np.arange(512)[None]*m;s=d+x*(.02 if k==2 else -.04)
    if k==2:s[:220]=0
    y,x=np.unravel_index(s.argmax(),s.shape);return x,y,d[y,x]
def fist(l):
    """걸을 때 가까운 손: 가장 아래쪽의 큰 원"""
    m=l==2;m[360:]=False;z,_=label(m);q=np.bincount(z.ravel());q[0]=0;m=z==min((c for c in np.nonzero(q>1500)[0]),key=lambda c:np.nonzero((z==c).any(1))[0][0]);d=E(m);yy=np.arange(512)[:,None]*(d>d.max()*.8);y,x=np.unravel_index((d+yy*.05).argmax(),d.shape);return x,y,d[y,x]
# 양궁에서 화살 쥔 손과 활 쥔 손의 자리, 활의 기울기
HANDS={3:((252,212),(335,212)),4:((228,196),(380,168)),5:((200,180),(436,170))};TILT={3:32,4:16,5:14}
@lru_cache(None)
def held(key,h):
    """받은 장면에서 쥔 손의 자리와 반지름. h는 가까운 손 n이나 먼 손 f"""
    act,i=key
    if act=='jump-archery':return (*HANDS[i]['nf'.index(h)],33.)
    l=man(T.picture(act)[i]);return fist(l) if act=='walk' else grip(l,2 if h=='n' else 3)
def hand(pose,k,h):
    """장면의 손: 앞뒤 그림의 손을 관절에서 벗어난 만큼까지 이어 옮긴다"""
    a,b,u=T.frames(pose)[k];p,q=(np.array(held(v,h),float) for v in(a,b));e,f=(p[:2]-T.JOINT[a][h][2],q[:2]-T.JOINT[b][h][2]);x,y=T.joints(a,b,u)[h][2]+lerp(e,f,u);return x,y,lerp(p[2],q[2],u)
def bow(k,q=4):
    a,b,u=T.frames('archer')[k];hs,hb=hand('archer',k,'n')[:2],hand('archer',k,'f')[:2];t=np.radians(lerp(TILT[a[1]],TILT[b[1]],u));u=np.array([np.sin(t),-np.cos(t)]);v=np.array([np.cos(t),np.sin(t)]);s,b=np.array(dot(*hs)),np.array(dot(*hb));o=np.zeros((N,N,4),'uint8');c=K/G*.76
    tips=[b+v*(728-812)*c-u*(y-512)*c for y in(318,706)];im=Image.new('L',(N*q,N*q));d=ImageDraw.Draw(im);st=s if k else (tips[0]+tips[1])/2
    for t in tips:d.line([tuple(t*q),tuple(st*q)],fill=255,width=int(1.3*R*q))
    m=np.asarray(im).reshape(N,q,N,q).astype(bool).sum((1,3))>q*q/2;o[m]=(120,104,96,255);w=prop('bow',b,b+u*10,size=.76);o[w[...,3]>0]=w[w[...,3]>0];return o
def circle(b,x,y,r):
    yy,xx=np.mgrid[:N,:N];X_,Y_=dot(x,y);o=b.copy();o[(xx+.5-X_)**2+(yy+.5-Y_)**2>r*r]=0;return o
def raised(d,arm):return arm&np.isin(d,(2,3))&(np.arange(N)[:,None]<172*R)
def shape(job):
    """장면 하나의 몸: 도트 번호 판과 팔 자리"""
    a,b,u=T.frames(job[0])[job[1]];m=T.limbs_at(a,b,u) if 0<u<1 else T.limbs(a if u<=0 else b);d=dots(T.compose(None,a,b,u));arm=dots(np.where(m['n']|m['f'],2,4))==2;return d,arm
def tidy(a):
    """팔 겹에 묻은 다리와 허리의 부스러기를 뗀다. 남기면 하의 위에 살색 점으로 찍힌다"""
    m=a[...,3]>0;q=grow(opened(m,2.5*R),1.1*R)&m;z,_=label(q,np.ones((3,3)));n=np.bincount(z.ravel());n[0]=0;a=a.copy();a[~(q&(n[z]>40*R*R))]=0;return a
def skin_scene(job):
    skin,pose,k,d,arm=job;b=paint(d,skin,FRONT(pose));a=tidy(arms(d,arm,b));o={'body':b,'arms':a}
    if pose=='dance':w=a.copy();w[~grow(raised(d,arm),5*R)]=0;o['hands']=w
    elif pose=='archer':
        w=b.copy();up=raised(d,arm);w[~(grow(up,2*R)&(up|(d==0)))]=0                              # 활 위에 다시 놓을 팔
        for part,h in(('hands','f'),('hands2','n')):x,y,_=hand(pose,k,h);o[part]=circle(w,x,y,12*R)
    else:
        w=np.zeros_like(b)
        for h in('n',) if pose=='walk' else ('f','n'):x,y,r=hand(pose,k,h);q=circle(b,x,y,(r+9)/G*K);w[q[...,3]>0]=q[q[...,3]>0]
        o['hands']=w
    return o
def prop_scene(job):
    _,pose,k,*_=job;at=lambda h:np.array(dot(*hand(pose,k,h)[:2]))
    if pose=='walk':return {'prop':prop('broom',at('n'),at('n')+[10,-4.6])}
    if pose=='sweep':return {'prop':prop('broom',at('n'),at('f'))}
    return {'prop':bow(k),'prop2':prop('arrow',at('n'),at('f')-[0,3*R])}
def mask(m):o=np.zeros((N,N,4),'uint8');o[m]=(0,0,0,255);return o
def under(on,body,arm):
    """외투가 지우는 아래 옷: 외투 밖으로 삐져나온 곳만. 열린 앞섶, 목, 소매 없는 팔처럼 외투 그림에서 몸이 드러난 곳에는 안에 입은 옷이 보인다"""
    y=np.nonzero(on.any(1))[0];bare=body&~on;core=opened(bare,2*R);c=~on&~(grow(core,2*R)&bare)&~grow(core&arm,4*R);c[:y[0]]=False;c[y[-1]-4*R:]=False;return c
FULL=np.full((N,N,4),255,'uint8');CUTS=('cut','waist','trunk')
def waist(a):
    """허리가 높은 하의의 허리선 아래 전부. 허리선은 하의 윗선의 가운데 토막에 맞춘 곧은 선이다"""
    on=a[...,3]>0;c=np.nonzero(on.any(0))[0];x=c[len(c)//4:-(len(c)//4)];y=on.argmax(0)[x];f=np.polyfit(x,y,1)
    for _ in range(3):r=abs(y-np.polyval(f,x));q=r<=max(1.5,np.median(r)*2);f=np.polyfit(x[q],y[q],1)
    yy,xx=np.mgrid[:N,:N];m=yy>np.polyval(f,xx)+4;b=np.zeros_like(m);l,t,w,h=CELL;b[t:t+h,l:l+w]=True;return m&b
def seen(n):
    """서 있는 몸에서 보이는 팔과 몸통. 몸통 뒤로 가려진 먼 팔은 팔로 치지 않는다"""
    arm=op(BASE/f'dots/light/arms-{n}.webp')[...,3]>0;b=op(BASE/f'dots/light/stand-{n}.webp');on=b[...,3]>0;far=B.arms(n,True)&~B.arms(n);skin=on&(b[...,:3].astype(int).sum(-1)>200)&~arm;skin[:345]=False
    z,_=label(skin);q=np.bincount(z.ravel());ok=(np.bincount(z[far],minlength=len(q))>q*.6)&(q>60);ok[0]=False;arm|=grow(ok[z],3);return arm,on&~arm
def sleeve(a,arm,trunk):
    """상의에서 소매인 곳: 팔을 덮은 천과 이어진 조각 가운데 몸통보다 팔을 더 많이 덮은 것"""
    on=a[...,3]>0;near=on&grow(opened(on&arm,3),9);lum=a[...,:3].astype(int).sum(-1);z,_=label(near&(lum>=lum[on].min()+70));n=np.bincount(z.ravel());count=lambda m:np.bincount(z[m],minlength=len(n))
    ok=(count(arm)>=count(trunk))&(count(arm)>n*.2);ok[0]=False;rest=(z>0)&~ok[z];m=opened(closed(near&grow(ok[z],4)&~rest,6)&near&~rest,2.5);z,_=label(m);n=np.bincount(z.ravel());n[0]=0;return m&(n[z]>160)
def trunk(a,arm,body):return mask((a[...,3]>0)&~sleeve(a,arm,body))
def sole(a,line):
    """굽 아래와 깎인 모서리로 한두 줄 비치는 맨발의 외곽선(line)을 굽의 선 색으로 덮는다"""
    on=a[...,3]>0;r,i=E(~on,return_indices=True);c=a[on][:,:3];a=a.copy();a[line&~on&(r<=4.5)&(i[0]<=np.arange(N)[:,None])]=[*c[c.astype(int).sum(-1).argmin()],255];return a
def wear_scene(job):
    name,pose,k,d,arm=job;slot=WEAR[name];c,m=T.compose(name,*T.frames(pose)[k]);col,on=wear3.soften(c,m);col,on=wear3.mosaic(col,on) if wear3.drawn(name) else (col,wear3.whole(on,160));a=wear3.snap(col,on,wear3.stand(name)[1]);o={}
    if slot in('top','outer','onepiece'):
        hole=np.zeros((N,N,4),'uint8');hole[176*R:,:,3]=(d<2)[176*R:]*255;hand_=arms(d,arm,mask(d<4))[...,3]>0;w=a if wear3.drawn(name) else seal(a,d,arm,None if slot=='outer' else hole)      # 도트판에 그린 옷은 팔 모양에 맞춰 그려 메울 틈이 없다
        if slot!='top':far=~grow(hand_|((slot=='onepiece')&(d==1)),3*R);w[far]=a[far]              # 외투는 손 옆, 원피스는 손과 몸통 옆의 틈만 메운다. 열린 앞섶과 치맛단은 그대로 둔다
        a=w;c=tuck(FULL,a,d,arm)[...,3]==0
        if slot=='outer':c&=under(a[...,3]>0,d<4,hand_)
        o['cut']=mask(c)
        if slot=='top':m=arm&grow((d==2)|(d==3),3);o['trunk']=trunk(a,m,(d<4)&~m)
        if pose=='dance':w=a.copy();w[~grow(raised(d,arm),5*R)]=0;o['over']=w
    elif slot=='shoes' and wear3.drawn(name):a=sole(a,d==0)
    elif slot=='bottom':
        o['cut']=mask(slim(d,mask(d<4),a)[...,3]!=mask(d<4)[...,3])
        if wear3.KIND[name].get('high'):o['waist']=mask(waist(a))
    o['wear']=a;return {q:wear3.back(v,name) if q not in CUTS else v for q,v in o.items()}
def stands(name):
    """서 있는 여덟 방향의 겹"""
    P={}
    if name in SKIN:
        for n in SIDES:P[f'body-{n}']=op(BASE/f'dots/{name}/stand-{n}.webp');P[f'arms-{n}']=op(BASE/f'dots/{name}/arms-{n}.webp')
        front=P['body-front'].copy();front[151*R:]=0;side=P['body-front-right'][:,::-1].copy();side[~Page(K,N,84*R,OY,2*R).area(HEAD)]=0;P['head-front']=front;P['head-front-right']=side[:,::-1]
    elif name!='props' and wear3.KIND[name].get('layers')==2:
        for part,file in(('wear','hair'),('behind','behind')):
            for n in SIDES:
                f=BASE/f'dots/{name}/{file}-{n}.webp'
                if f.exists():P[f'{part}-{n}']=op(f)
    elif name!='props' and WEAR[name] in MOVES:
        slot=WEAR[name]
        for n in SIDES:
            a=op(BASE/f'dots/{name}/stand-{n}.webp')
            if slot=='shoes' and wear3.drawn(name):b=op(BASE/f'dots/light/stand-{n}.webp');a=sole(a,(b[...,3]>0)&(b[...,:3].astype(int).sum(-1)<200))
            P[f'wear-{n}']=a
            if slot=='outer':P[f'cut-{n}']=mask(under(a[...,3]>0,op(BASE/f'dots/charcoal/stand-{n}.webp')[...,3]>0,B.arms(n,True)))
            elif slot=='top':P[f'cut-{n}']=mask(wear3.tuck(FULL,a)[...,3]==0);P[f'trunk-{n}']=trunk(a,*seen(n))
            elif wear3.KIND[name].get('high'):P[f'waist-{n}']=mask(waist(a))
    elif name!='props':
        for f in (BASE/f'dots/{name}').glob('*-*.webp'):P[f.stem]=op(f)                    # 몸이나 머리에 붙어 그대로 옮겨 가는 것(새 머리, 모자, 얼굴, 가방, 손에 든 것)
    if name=='020-black-string':
        for pose in ('back','back-left','back-right'):
            key='wear-'+pose
            P[key]=join_strap(P[key])
    return {k:v for k,v in P.items() if v[...,3].any()}
MOVES=('top','outer','onepiece','bottom','shoes','gloves')
ICON={'bottom':'wear-front','back':'wear-back','hand':'wear-front'}                          # 옷장 아이콘으로 쓰는 방향
def face(n,P):
    """옷장 아이콘. 아이콘에서 옮겨 만든 가방과 책은 끈이나 손에 가린 곳이 없는 원래 아이콘을 쓴다"""
    if WEAR[n] in('back','hand') and wear3.KIND[n].get('from')=='icon':import icon3;return icon3.still(n)
    if WEAR[n]=='face':a=P['wear-front'];y,x=np.nonzero(a[...,3]);return a[y.min():y.max()+1,x.min():x.max()+1]                 # 눈, 입, 볼이 떨어져 있으니 모두 둔다
    return icon(P[ICON.get(WEAR[n],'wear-front-right')])
def crop(a,box,what):
    x,y,w,h=box;out=a[...,3]>0;out[y:y+h,x:x+w]=False
    if out.any() and 'cut' not in what:yy,xx=np.nonzero(out);print(f'{what}번 장면이 칸 밖으로 나갔어요: 가로 {xx.min()}~{xx.max()}, 세로 {yy.min()}~{yy.max()}')
    return a[y:y+h,x:x+w].copy()
def pack(frames):
    """장면들을 한 장으로 모은다"""
    h,w=frames[0].shape[:2];o=np.zeros((-(-len(frames)//COLS)*h,COLS*w,4),'uint8')
    for i,a in enumerate(frames):o[i//COLS*h:i//COLS*h+h,i%COLS*w:i%COLS*w+w]=a
    return o
def save(job):
    f,a=job
    if f.stem.startswith('wear-'):
        a=finish(a,WEAR[f.parent.name],f.stem[5:])
    elif f.stem=='over-dance' and WEAR[f.parent.name]=='outer':
        a=cuffs(a)
    # 새 의상은 prep-art.py에서 만든 시리즈와 동일한 무손실 설정으로 압축한다.
    cloth=WEAR.get(f.parent.name) in ('top','bottom','onepiece','outer','shoes') and f.stem.startswith(('wear-','over-','icon'))
    Image.fromarray(np.ascontiguousarray(a)).save(f,lossless=True,exact=False,quality=85 if cloth else 100,method=4 if cloth else 6)
def scene(job):n,p,k,*_=job;return {q:crop(a,PROPS if n=='props' else CELL,f'{n} {q}-{p} {k}') for q,a in (skin_scene if n in SKIN else prop_scene if n=='props' else wear_scene)(job).items()}
def main(*names):
    names=list(names);moving=[n for n in names if n in SKIN or n=='props' or WEAR[n] in MOVES];count={}
    keys=[(p,k) for p in POSES for k in range(len(T.frames(p)))] if moving else []
    with ProcessPoolExecutor(4) as pool:
        bodies=dict(zip(keys,pool.map(shape,keys,chunksize=3)));todo=[(n,*q,*bodies[q]) for n in moving for q in keys if not(n=='props' and q[0]=='dance')];got=pool.map(scene,todo,chunksize=3);sheets={}
        for (n,p,k,*_),o in zip(todo,got):
            for part,a in o.items():sheets.setdefault((n,part,p),[]).append(a)
        files=[]
        for n in names:
            d=OUT/n;d.mkdir(parents=True,exist_ok=True)
            for f in d.glob('*-*.webp'):f.unlink()
            P=wardrobe.hair(n) if n in wardrobe.HAIR else stands(n)
            count[n]=len(P)
            for (m,part,p),v in sheets.items():
                if m!=n or (WEAR.get(n)=='bottom' and part=='cut'):continue
                sheet=pack(v)
                if WEAR.get(n)=='bottom' and part=='wear':
                    sheet=cover_waist(sheet,pack(sheets[n,'cut',p]))
                P[f'{part}-{p}']=sheet;count[n]+=1
            if WEAR.get(n) in ('top','bottom','onepiece','outer','shoes'):
                # 원래 있던 옷은 잔여물을 먼저 걷는다. 같은 옷본을 다시 쓸 때도 같은 팔레트가 된다.
                if n not in wardrobe.FABRIC:
                    for key in P:
                        if key.startswith('wear-'):P[key]=finish(P[key],WEAR[n],key[5:])
                wardrobe.dress(n,P,slot=WEAR[n])
            if n in WEAR and 'icon' not in P:P['icon']=face(n,P)
            files+=[(d/f'{k}.webp',a) for k,a in P.items()]
        list(pool.map(save,files))
    return count
def icon(a):
    """옷장 아이콘. 몸의 외곽선과 이어지던 가는 선은 아이콘에서만 뗀다"""
    a=a.copy();on=a[...,3]>0;r=np.hypot(*np.mgrid[-2:3,-2:3])<=2.3;core=binary_opening(on,r);z,_=label(core);n=np.bincount(z.ravel());n[0]=0;keep=binary_dilation(n[z]>n.max()*.05,iterations=2)&on;a[~keep]=0;y,x=np.nonzero(keep);return a[y.min():y.max()+1,x.min():x.max()+1]
def listing():
    """게임이 아는 그림 목록과 장면마다의 머리 자리를 새로 적는다. 지문은 tools/prep-assets.py가 붙인다"""
    page=ROOT/'dev/index.html';t=page.read_text(encoding='utf-8');a,b='const NEW_KEEPER_ART=[\n','];\n';i=t.index(a)+len(a);j=t.index(b,i);rows=[]
    for d in sorted(p for p in OUT.iterdir() if p.is_dir()):rows.append('  '+','.join(f"'{f.relative_to(ROOT/'dev').as_posix()}'" for f in sorted(d.glob('*.webp'))))
    t=t[:i]+',\n'.join(rows)+'\n'+t[j:];a,b='KEEPER_HD.next={','};\nfor(const [id,name]';i=t.index(a);j=t.index(b,i);h=t[i:j];k=h.index('  wear:{');e=h.index('}',k)
    h=h[:k]+'  wear:{'+','.join(f"'{v['id']}':'{n}'" for n,v in sorted(wear3.KIND.items(),key=lambda q:q[1]['id']) if (OUT/n).is_dir())+h[e:];t=t[:i]+h+t[j:]
    a='const NEW_KEEPER_HEADS={';i=t.index(a);j=t.index('};',i);t=t[:i]+a+','.join(p+':['+','.join('[%d,%d]'%shift(p,k) for k in range(len(T.frames(p))))+']' for p in POSES)+t[j:];page.write_text(t,encoding='utf-8')
if __name__=='__main__':
    for n,k in main(*(sys.argv[1:] or [*SKIN,'props',*WEAR])).items():print(n,k)
    listing()
