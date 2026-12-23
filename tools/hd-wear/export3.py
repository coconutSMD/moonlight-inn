"""새 몸과 새 옷을 게임이 겹쳐 쓰는 겹 그림(dev/img/innkeeper/)으로 내보낸다. 몸, 옷, 머리를 따로 저장해 어떤 조합으로도 입힌다.

python tools/hd-wear/export3.py            전부
python tools/hd-wear/export3.py 025-plum-knit   한 가지만(charcoal, light, props도 된다)

겹 이름은 dev/index.html의 NEW_ORDER와 같다. cut은 그 자리의 아래 겹을 지우는 판이다(하의 cut은 몸, 상의 cut은 하의).
동작 시트는 256칸이 가로로 이어진다: walk 6, sweep 6, dance 9(왼쪽 2, 오른쪽 2, 위 2, 점프 3), archer 3.
"""
import sys
from concurrent.futures import ProcessPoolExecutor
from functools import lru_cache
from PIL import ImageDraw
from scipy.ndimage import binary_opening,distance_transform_edt as E
from motion3 import *
from body3 import HEAD,OY,K,Page
BASE=ROOT/'art/player/base3';OUT=ROOT/'dev/img/innkeeper'
SIDES=('front','front-right','right','back-right','back','back-left','left','front-left')
WEAR={k:v['slot'] for k,v in wear3.KIND.items()}                                     # art/player/base3/wear.json
SHEET={'walk':('walk','front-right'),'sweep':('sweep','front-right'),'dance':('dance','front'),'jump-archery':('jump-archery','front-and-right')}
op=lambda p:np.asarray(Image.open(p).convert('RGBA'))
dot=lambda x,y:((x-256)/G*K+128,(y-FOOT)/G*K+240)
@lru_cache(None)
def sheet(act):f,n=SHEET[act];return cells(BASE/f/f'{n}.png')
@lru_cache(None)
def shape(act,i):return body(sheet(act)[i])
def scenes(pose):
    """게임 시트의 장면이 어느 그림의 몇째 칸인지"""
    return {'walk':[('walk',i) for i in range(6)],'sweep':[('sweep',i) for i in range(6)],'dance':[('dance',i) for i in range(6)]+[('jump-archery',i) for i in range(3)],'archer':[('jump-archery',i) for i in range(3,6)]}[pose]
FRONT=lambda pose:pose=='dance'
@lru_cache(None)
def shift(pose,k):
    """머리와 머리카락이 서 있는 그림에서 옮겨 갈 자리"""
    act,i=scenes(pose)[k]
    if act=='walk':return 0,(0,-1,-1)[i%3]
    g=cells(ROOT/f'art/player/template/base/{act}-green.png')[3 if pose=='archer' else 0];T,X0,_=neck(man(g));t,x,_=neck(man(sheet(act)[i]));return int(round((x-X0)/G*K)),int(round((t-T)/G*K))
roll=lambda a,d:np.roll(a,(d[1],d[0]),(0,1))
def grown(m,r):
    e=m.copy()
    for y in range(-r,r+1):
        for x in range(-r,r+1):e|=np.roll(m,(y,x),(0,1))
    return e
def paint(d,skin,front):
    s=SKIN[skin];s=s[:3]+(s[2:3] if front else s[3:]);b=np.zeros((N,N,4),'uint8');on=d<4;b[on,:3]=np.array(s)[d[on]];b[on,3]=255;z,_=label(on);q=np.bincount(z.ravel());b[(q[z]<40)|~on]=0;return b
def grip(l,k):
    """손 가운데(그림 픽셀)와 반지름: 팔 색 덩어리에 들어가는 가장 큰 원"""
    m=l==k;m[330:]=False;d=E(m);x=np.arange(512)[None]*m;s=d+x*(.02 if k==2 else -.04)
    if k==2:s[:220]=0
    y,x=np.unravel_index(s.argmax(),s.shape);return x,y,d[y,x]
def fist(l):
    """걸을 때 가까운 손: 가장 아래쪽의 큰 원"""
    m=l==2;m[360:]=False;z,_=label(m);q=np.bincount(z.ravel());q[0]=0;m=z==min((c for c in np.nonzero(q>1500)[0]),key=lambda c:np.nonzero((z==c).any(1))[0][0]);d=E(m);yy=np.arange(512)[:,None]*(d>d.max()*.8);y,x=np.unravel_index((d+yy*.05).argmax(),d.shape);return x,y,d[y,x]
# 양궁에서 화살 쥔 손과 활 쥔 손의 자리, 활의 기울기
HANDS=(((252,212),(335,212)),((228,196),(380,168)),((200,180),(436,170)));TILT=(32,16,14)
def bow(k,q=6):
    hs,hb=HANDS[k];a=np.radians(TILT[k]);u=np.array([np.sin(a),-np.cos(a)]);v=np.array([np.cos(a),np.sin(a)]);s,b=np.array(dot(*hs)),np.array(dot(*hb));o=np.zeros((N,N,4),'uint8');c=K/G*.76
    tips=[b+v*(728-812)*c-u*(y-512)*c for y in(318,706)];im=Image.new('RGBA',(N*q,N*q));d=ImageDraw.Draw(im);st=s if k else (tips[0]+tips[1])/2
    for t in tips:d.line([tuple(t*q),tuple(st*q)],fill=(120,104,96,255),width=int(1.4*q))
    m=np.asarray(im)[...,3].reshape(N,q,N,q).astype(bool).sum((1,3))>q*q/2;o[m]=(120,104,96,255);w=prop('bow',b,b+u*10,size=.76);o[w[...,3]>0]=w[w[...,3]>0];return o
def circle(b,x,y,r):
    yy,xx=np.mgrid[:N,:N];X_,Y_=dot(x,y);o=b.copy();o[(xx+.5-X_)**2+(yy+.5-Y_)**2>r*r]=0;return o
def raised(d):return np.where(np.arange(N)[:,None]<172,np.isin(d,(2,3)),False)
def lifted(d,b):
    """양궁에서 활 위에 다시 놓을 팔"""
    m=raised(d);w=b.copy();w[~(grown(m,2)&(np.isin(d,(2,3))|(d==0)))]=0;return w
def skin_parts(skin):
    P={}
    for n in SIDES:P[f'body-{n}']=op(BASE/f'dots/{skin}/stand-{n}.webp');P[f'arms-{n}']=op(BASE/f'dots/{skin}/arms-{n}.webp')
    front=op(BASE/f'dots/{skin}/stand-front.webp').copy();front[151:]=0
    side=op(BASE/f'dots/{skin}/stand-front-right.webp')[:,::-1].copy();side[~Page(K,N,84,OY,2).area(HEAD)]=0;side=side[:,::-1]
    for pose in('walk','sweep','dance','archer'):
        L={k:[] for k in('body','arms','head','hands')}
        if pose=='archer':L['hands2']=[]
        for k,(act,i) in enumerate(scenes(pose)):
            d=shape(act,i);b=paint(d,skin,FRONT(pose));l=man(sheet(act)[i]);a=arms(d,b);L['body'].append(b);L['arms'].append(a);L['head'].append(roll(front if FRONT(pose) else side,shift(pose,k)))
            if pose=='dance':w=a.copy();w[~grown(raised(d),5)]=0;L['hands'].append(w)
            elif pose=='archer':(hs,hb),w=HANDS[k],lifted(d,b);L['hands'].append(circle(w,*hb,12));L['hands2'].append(circle(w,*hs,12))
            elif pose=='sweep':
                w=np.zeros_like(b)
                for c in(3,2):x,y,r=grip(l,c);q=circle(b,x,y,(r+9)/G*K);w[q[...,3]>0]=q[q[...,3]>0]
                L['hands'].append(w)
            else:x,y,r=fist(l);L['hands'].append(circle(b,x,y,(r+9)/G*K))
        P.update({f'{part}-{pose}':v for part,v in L.items()})
    return P
def prop_parts():
    walk=[];sweep=[]
    for c in sheet('walk'):
        x,y,_=fist(man(c));p=np.array(dot(x,y));walk.append(prop('broom',p,p+[10,-4.6]))
    for c in sheet('sweep'):l=man(c);n,f=grip(l,2),grip(l,3);sweep.append(prop('broom',np.array(dot(*n[:2])),np.array(dot(*f[:2]))))
    arrow=[np.zeros((N,N,4),'uint8')]+[prop('arrow',np.array(dot(*HANDS[k][0])),np.array(dot(*HANDS[k][1]))-[0,3]) for k in(1,2)]
    return {'prop-walk':walk,'prop-sweep':sweep,'prop-archer':[bow(k) for k in range(3)],'prop2-archer':arrow}
def mask(m):o=np.zeros((N,N,4),'uint8');o[m]=(0,0,0,255);return o
def fitted(name,act,top):
    ref=sheet(act);f,n=SHEET[act];o,info=cloth(cells(BASE/f/'wear'/f'{name}-{n}.png'),ref,name,top);print(name,act,info);return o
def under(on,body,arm):
    """외투가 지우는 아래 옷: 외투 밖으로 삐져나온 곳만. 열린 앞섶, 목, 소매 없는 팔처럼 외투 그림에서 몸이 드러난 곳에는 안에 입은 옷이 보인다"""
    y=np.nonzero(on.any(1))[0];bare=body&~on;core=binary_opening(bare,np.ones((5,5)));c=~on&~(grown(core,2)&bare)&~grown(core&arm,4);c[:y[0]]=False;c[y[-1]-4:]=False;return c
def wear_parts(name):
    slot=WEAR[name];dress=slot=='onepiece';top=dress or slot in('top','outer');high=top or slot=='gloves';P={};full=np.full((N,N,4),255,'uint8')
    for n in SIDES:
        a=op(BASE/f'dots/{name}/stand-{n}.webp');P[f'wear-{n}']=a
        if slot=='outer':P[f'cut-{n}']=mask(under(a[...,3]>0,op(BASE/f'dots/charcoal/stand-{n}.webp')[...,3]>0,wear3.arms(n,True)))
        elif top and not dress:P[f'cut-{n}']=mask(wear3.tuck(full,a)[...,3]==0)
    art={act:fitted(name,act,high) for act in SHEET}
    for pose in('walk','sweep','dance','archer'):
        L={k:[] for k in('wear',*(('cut',) if slot in('top','outer','bottom') else ()),*(('over',) if pose=='dance' and top else ()))}
        for act,i in scenes(pose):
            d=shape(act,i);a=art[act][i]
            if top:
                hole=np.zeros((N,N,4),'uint8');hole[176:,:,3]=(d<2)[176:]*255;hand=arms(d,mask(d<4))[...,3]>0;w=seal(a,d,None if slot=='outer' else hole)
                if slot!='top':far=E(~(hand|(dress&(d==1))))>3;w[far]=a[far]                       # 외투는 손 옆, 원피스는 손과 몸통 옆의 틈만 메운다. 열린 앞섶과 치맛단은 그대로 둔다
                a=w;c=tuck(full,a,d)[...,3]==0
                if slot=='outer':c&=under(a[...,3]>0,d<4,hand)
                if pose=='dance':w=a.copy();w[~grown(raised(d),5)]=0;L['over'].append(w)
            elif slot=='bottom':c=slim(d,mask(d<4),a)[...,3]!=mask(d<4)[...,3]
            L['wear'].append(a)
            if 'cut' in L:L['cut'].append(mask(c))
        P.update({f'{part}-{pose}':v for part,v in L.items()})
    return P
def hair_parts(name):
    D=BASE/f'dots/{name}';P={}
    for part,file in(('wear','hair'),('behind','behind')):
        for n in SIDES:
            if (D/f'{file}-{n}.webp').exists():P[f'{part}-{n}']=op(D/f'{file}-{n}.webp')
        for pose in('walk','sweep','dance','archer'):P[f'{part}-{pose}']=[roll(P[f'{part}-front' if FRONT(pose) else f'{part}-front-right'],shift(pose,k)) for k in range(len(scenes(pose)))]
    return P
def rigid(name):
    """몸이나 머리에 붙어 그대로 옮겨 가는 것(새 머리, 모자, 얼굴, 가방): dots/<이름>/<겹>-<방향>.webp를 장면마다 옮긴다"""
    P={}
    for f in (BASE/f'dots/{name}').glob('*-*.webp'):P[f.stem]=op(f)
    parts={k.split('-')[0] for k in P};none=np.zeros((N,N,4),'uint8')
    if WEAR[name]!='hand':                                                               # 손에 든 것은 서 있을 때만 보인다
        for part in parts:
            for pose in('walk','sweep','dance','archer'):
                a=P.get(f'{part}-front' if FRONT(pose) else f'{part}-front-right',none)
                if a.any():P[f'{part}-{pose}']=[roll(a,shift(pose,k)) for k in range(len(scenes(pose)))]
    return {k:v for k,v in P.items() if isinstance(v,list) or v.any()}
def main(name):
    if 'dye' in wear3.KIND.get(name,{}):import photo3;return photo3.export(name)              # 사진으로 만든 티셔츠
    P=skin_parts(name) if name in SKIN else prop_parts() if name=='props' else hair_parts(name) if wear3.KIND[name].get('layers')==2 else wear_parts(name) if WEAR[name] in('top','outer','onepiece','bottom','shoes','gloves') else rigid(name)
    d=OUT/name;d.mkdir(parents=True,exist_ok=True)
    for f in d.glob('*-*.webp'):f.unlink()
    for k,v in P.items():Image.fromarray(np.concatenate(v,1) if isinstance(v,list) else v).save(d/f'{k}.webp',lossless=True,exact=False,quality=100,method=6)
    if name in WEAR:
        a=P['wear-front-right' if WEAR[name]!='bottom' else 'wear-front'];y,x=np.nonzero(a[...,3]);Image.fromarray(a[y.min():y.max()+1,x.min():x.max()+1]).save(d/'icon.webp',lossless=True,method=6)
    return name,len(P)
def listing():
    """게임이 아는 그림 목록을 새로 적는다. 지문은 tools/prep-assets.py가 붙인다"""
    page=ROOT/'dev/index.html';t=page.read_text(encoding='utf-8');a,b='const NEW_KEEPER_ART=[\n','];\nKEEPER_HD.next';i=t.index(a)+len(a);j=t.index(b,i);rows=[]
    for d in sorted(p for p in OUT.iterdir() if p.is_dir()):rows.append('  '+','.join(f"'{f.relative_to(ROOT/'dev').as_posix()}'" for f in sorted(d.glob('*.webp'))))
    t=t[:i]+',\n'.join(rows)+'\n'+t[j:];a,b='KEEPER_HD.next={','};\nfor(const [id,name]';i=t.index(a);j=t.index(b,i);h=t[i:j];k=h.index('  wear:{');e=h.index('}',k)
    h=h[:k]+'  wear:{'+','.join(f"'{v['id']}':'{n}'" for n,v in sorted(wear3.KIND.items(),key=lambda q:q[1]['id']) if (OUT/n).is_dir())+h[e:];page.write_text(t[:i]+h+t[j:],encoding='utf-8')
if __name__=='__main__':
    names=sys.argv[1:] or [*SKIN,'props',*WEAR]
    dyed=[n for n in names if 'dye' in wear3.KIND.get(n,{})]
    with ProcessPoolExecutor(4) as pool:
        for r in pool.map(main,[n for n in names if n not in dyed]):print(*r)
    for n in dyed:print(*main(n))                                                        # 옷본이 끝난 뒤에 칠한다
    listing()
