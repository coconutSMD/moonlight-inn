"""티셔츠 사진 한 장을 게임 코스튬으로 바꾼다. 새 그림을 받지 않는다. 옷본(흰 티)에 사진의 색과 무늬를 입힌다.

python tools/hd-wear/photo3.py try 사진.jpg --out 미리보기폴더           사진을 읽어 옷 코드와 미리보기를 만든다
python tools/hd-wear/photo3.py add 코드.txt --name blue-tee --grade 일반    옷 코드를 게임 코스튬으로 넣는다. 번호는 자동(코드는 글자 그대로 줘도 된다)
python tools/hd-wear/photo3.py drop 026-blue-tee                         넣은 옷을 다시 뺀다. 이미 공개한 옷에는 쓰지 않는다
python tools/hd-wear/photo3.py redo                                      사진으로 만든 옷을 모두 다시 칠한다(옷본을 고친 뒤)
python tools/hd-wear/photo3.py base                                      옷본을 다시 만든다(흰 티 그림을 바꿨을 때)
python tools/hd-wear/photo3.py page 옷공방.html                          아이패드에서 쓰는 화면을 만든다

사진을 읽고 칠하는 계산은 photo-tee/core.js 하나다. 화면에서 본 모습이 그대로 게임에 들어간다.
새 몸(dev/img/innkeeper/)과 예전 몸(dev/img/keeper-hd/)의 그림을 함께 만든다. 예전 옷과 섞어 입으면 예전 몸으로 그려지기 때문이다.
끝나면 tools/prep-assets.py를 돌린다.
"""
import sys,re,json,argparse,base64,shutil,subprocess,tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import numpy as np
from PIL import Image,ImageOps
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[1];KIT=HERE/'photo-tee';BASE=ROOT/'art/player/base3';BOOK=BASE/'wear.json';OUT=ROOT/'dev/img/innkeeper';OLD=ROOT/'dev/img/keeper-hd';DYE=BASE/'dye';PAGE=ROOT/'dev/index.html'
SIDES=('front','front-right','right','back-right','back','back-left','left','front-left');SHEETS={'walk':6,'sweep':6,'dance':9,'archer':3};MASTER='001-white-tee'
OUTFITS={'set':{'skin':'light','bottom':'012-wide-denim','hair':'024-black-bob'},'plain':{'skin':'charcoal'}}
op=lambda p:np.asarray(Image.open(p).convert('RGBA'))
def frames():return [(n,n,0) for n in SIDES]+[(f'{p}-{k}',p,k) for p,n in SHEETS.items() for k in range(n)]
def cell(a,k):return a[:,k*256:k*256+256]
def fold(d):
    d=d.ravel();o=bytearray();i=0
    while i<len(d):
        n=1
        while i+n<len(d) and d[i+n]==d[i] and n<255:n+=1
        o+=bytes((int(d[i]),n));i+=n
    return base64.b64encode(bytes(o)).decode()
def base():
    """흰 티를 도트로 바꾸고, 도트마다 밝기 단계와 구역을 적은 옷본(photo-tee/base.json)과 미리보기 몸 그림을 만든다"""
    import tee3,wear3,export3,motion3 as M
    from scipy.ndimage import distance_transform_edt as E
    R=tee3.main(MASTER);wear3.main(MASTER);print(*export3.main(MASTER))
    art={p:op(OUT/MASTER/f'wear-{p}.webp') for p in(*SIDES,*SHEETS)};cols=np.unique(np.concatenate([a[a[...,3]>0][:,:3] for a in art.values()]),axis=0);cols=cols[np.argsort(cols.sum(1))]
    def small(z):
        """그림의 구역 번호를 도트로. 비는 곳은 가장 가까운 구역"""
        b=M.place(z.astype(int),0);n=np.stack([(b==k).reshape(256,8,256,8).sum((1,3)) for k in range(1,7)],-1);l=n.argmax(-1)+1;i=E(n.sum(-1)==0,return_distances=False,return_indices=True);return l[i[0],i[1]]
    T=dict(tones=cols.tolist(),ink=int((cols.sum(1)<cols.sum(1).max()*.5).sum()),frames={})
    for name,p,k in frames():
        a=cell(art[p],k);flip=name in('left','back-left')
        if p in SHEETS:key=export3.scenes(p)[k];z,l=R[key]
        else:z,l=R['stand',name.replace('left','right') if flip else name]
        z=small(z);l=json.loads(json.dumps(l))
        if flip:
            z=z[:,::-1].copy();q=z.copy();z[q==2]=3;z[q==3]=2;f=lambda r:[-r[0],r[1],round(r[2]+255*r[0],5)]     # 좌우로 뒤집은 방향. 등의 글자는 뒤집히지 않는다
            l['s']=[f(l['s'][1]),f(l['s'][0])];u=l['u'];l['u']=[u[0],u[1],round(-(u[0]*255+u[2]),5)] if l['side']!='side' else u;l['v']=f(l['v'])
        on=a[...,3]>0;y,x=np.nonzero(on);x0,x1,y0,y1=x.min(),x.max()+1,y.min(),y.max()+1;tone=(np.abs(a[...,None,:3].astype(int)-cols).sum(-1)).argmin(-1);code=np.where(on,tone+z*16,255)[y0:y1,x0:x1]
        f=T['frames'][name]=dict(x=int(x0),y=int(y0),w=int(x1-x0),h=int(y1-y0),d=fold(code),side=l['side'],u=l['u'],v=l['v'],s=l['s'],cx=round(float((x0+x1)/2),1))
        if l['side']=='side':
            body=on&(z==1);xs=np.nonzero(body[190:205].any(0))[0];d=1 if name=='right' else -1;f['edge']=dict(dir=d,f=.42,front=int(xs[-1] if d>0 else xs[0]),back=int(xs[0] if d>0 else xs[-1]))
    # 미리보기: 옷이 보이는 자리만 비워 둔 완성 그림
    import kit3
    table=kit3.order();flag={n:np.zeros((*art[p].shape[:2],4),'uint8') for n,p in((p,p) for p in art)};shots={}
    for p,a in art.items():flag[p][a[...,3]>0]=(255,0,255,255)
    for bit,(who,outfit) in enumerate(OUTFITS.items()):
        for p in art:
            im=blend({**outfit,'top':MASTER},p,table,flag[p])
            for name,q,k in frames():
                if q!=p:continue
                c=cell(im,k);see=(c==(255,0,255,255)).all(-1);f=T['frames'][name];s=np.s_[f['y']:f['y']+f['h'],f['x']:f['x']+f['w']];f.setdefault('top',np.zeros((f['h'],f['w']),'uint8'));f['top']|=(see[s].astype('uint8')<<bit);c=c.copy();c[see]=0;shots[who,name]=c
    for f in T['frames'].values():f['top']=fold(f['top'])
    names=[n for n,*_ in frames()];X,Y,W,H=38,14,184,236;T['shot']=dict(x=X,y=Y,w=W,h=H,cols=8,names=names)
    for who in OUTFITS:
        o=np.zeros((H*-(-len(names)//8),W*8,4),'uint8')
        for i,n in enumerate(names):
            c=shots[who,n];edge=c.copy();edge[Y:Y+H,X:X+W]=0
            if (edge[...,3]>0).any():print('미리보기 칸 밖으로 나간 도트',who,n,int((edge[...,3]>0).sum()))
            o[i//8*H:i//8*H+H,i%8*W:i%8*W+W]=c[Y:Y+H,X:X+W]
        Image.fromarray(o).save(KIT/f'body-{who}.webp',lossless=True,quality=100,method=6)
    (KIT/'base.json').write_text(json.dumps(T,separators=(',',':')),encoding='utf-8');print('옷본',len(T['frames']),'장면',(KIT/'base.json').stat().st_size,'바이트, 단계',T['tones'],'선',T['ink'])
def old():
    """예전 몸의 옷본(photo-tee/old.json). 예전 흰 티를 재단하는 코드에서 도트마다 단계와 구역, 무늬가 놓일 자리를 얻는다"""
    import closet as C,archer as A
    from wear import Ctx,top,sh
    W=C.W.astype(int);turn=W.sum(1).argsort();rank=turn.argsort();sp=C.I[MASTER]['sp'];T=dict(tones=W[turn].tolist(),ink=1,sheets={},frames={})
    clips={'stand':([(*f,True) for f in C.clip('standing')],8),'walk':([(*f,False) for f in C.clip('walk')],6),'sweep-start':([(*f,False) for f in C.clip('sweep-start')],6),
        'dance':([(*f,False) for k in('dance1','dance2','dance3','dance4','recover') for f in C.clip(k)],12),'archer':([(*f,True) for f in A.clip()],6)}
    for sheet,(fr,cols) in clips.items():
        if sheet!='stand':T['sheets'][sheet]=[len(fr),cols]
        for i,(L,f,view,_,stand) in enumerate(fr):
            c=Ctx(L,f,view,stand);top(c,sp);on=c.on.copy();near=sum(sh(on,a,b).astype(int) for a in(-1,0,1) for b in(-1,0,1) if a or b);on&=near>=2;part=c.o[...,1].astype(int);z=np.ones((256,256),int)
            z[c.t>c.hem-3.4]=6
            arms=sorted((('near',2),('far',5)),key=lambda q:c.arm[q[0]]['q']['shoulder'][0]);along=[]                # 화면 왼쪽 팔부터
            for h,(s,k) in enumerate(arms):p,g=c.arm[s]['q']['shoulder'],c.arm[s]['ud'];along.append([round(float(g[0]),4),round(float(g[1]),4),round(9-float(p@g),4)]);m=part==k;z[m]=2+h;z[m&(c.arm[s]['p']>c.arm[s]['pn']*.92-2.6)]=5
            z[part==6]=4;y,x=np.nonzero(on);x0,x1,y0,y1=int(x.min()),int(x.max())+1,int(y.min()),int(y.max())+1
            code=np.where(on,rank[np.clip(c.o[...,0].astype(int)-1,0,5)]+z*16,255)[y0:y1,x0:x1];side='side' if c.side else 'back' if c.back else 'front'
            k=1.1*(1 if view in(0,4) else 18.5/22.5);ux,uy=(float(v)/k for v in c.uu);tx,ty=(float(v)*1.04 for v in c.ut);hx,hy=(float(v) for v in c.hp);nx,ny=(float(v) for v in c.nk)
            q=T['frames'][f'stand-{SIDES[i]}' if sheet=='stand' else f'{sheet}-{i}']=dict(x=x0,y=y0,w=x1-x0,h=y1-y0,d=fold(code),side=side,u=[round(ux,5),round(uy,5),round(-(hx*ux+hy*uy)-(0 if c.side else c.cx*.75/k),4)],v=[round(tx,5),round(ty,5),round(-(nx*tx+ny*ty)+3.1,4)],s=along,cx=round((x0+x1)/2,1))
            if c.side:
                xs=np.nonzero(((z==1)&(part==1)&on&(abs(c.t-28)<8)).any(0))[0];d=1 if view==2 else -1;q['edge']=dict(dir=d,f=.42,front=int(xs[-1] if d>0 else xs[0]),back=int(xs[0] if d>0 else xs[-1]))
    (KIT/'old.json').write_text(json.dumps(T,separators=(',',':')),encoding='utf-8');print('예전 몸 옷본',len(T['frames']),'장면',(KIT/'old.json').stat().st_size,'바이트')
def blend(outfit,pose,table,top):
    """게임과 같은 순서로 겹친다. 상의 그림만 넘겨받은 것을 쓴다"""
    own=dict(props='props',**outfit)
    def get(who,part):
        f=OUT/str(own.get(who))/f'{part}-{pose}.webp'
        if who not in own or not f.exists():return None
        a=op(f)
        if who=='top' and part in('wear','over'):a=np.where(a[...,3:]>0,top,0).astype('uint8')
        return a
    out=None
    for who,part,*off in table.get(pose,table['stand']):
        a=get(who,part)
        if a is None:continue
        out=np.zeros_like(a) if out is None else out;a=a.copy()
        for k in range(0,len(off),2):
            c=get(off[k],off[k+1])
            if c is not None:a[c[...,3]>0]=0
        out=np.where(a[...,3:]>0,a,out)
    return out
def node(job,**kw):
    """core.js를 돌린다. 그림은 RGBA 바이트 파일로 주고받는다"""
    r=subprocess.run(['node',str(KIT/'run.js'),job,json.dumps(kw,ensure_ascii=False)],capture_output=True,text=True)
    if r.returncode:sys.exit(r.stderr.strip().splitlines()[-1] if r.stderr else '계산에 실패했어요')
    return json.loads(r.stdout)
def paint(code,kit='base'):
    """옷 코드로 게임 시트를 칠한다. base는 새 몸(8방향과 동작 4개), old는 예전 몸"""
    with tempfile.TemporaryDirectory() as d:
        got=node('paint',code=code,out=d,kit=kit);return {p:np.fromfile(Path(d)/f'{p}.rgba','uint8').reshape(h,w,4) for p,(w,h) in got['sheets'].items()}
def store(a,f):Image.fromarray(np.ascontiguousarray(a)).save(f,lossless=True,exact=False,quality=100,method=6)
def export(name,code=None):
    """옷 코드를 게임 그림으로 저장한다. 자르는 자리(cut)와 위에 다시 놓는 자리(over)는 옷본과 같다"""
    code=code or (DYE/f'{name}.txt').read_text(encoding='utf-8');S=paint(code);d=OUT/name;e=OLD/name
    for k in(d,e):
        k.mkdir(parents=True,exist_ok=True)
        for f in k.glob('*.webp'):f.unlink()
    jobs=[(a,d/f'wear-{p}.webp') for p,a in S.items()]+[(a,e/f'{p}.webp') for p,a in paint(code,'old').items()]
    for f in (OUT/MASTER).glob('cut-*.webp'):(d/f.name).write_bytes(f.read_bytes())
    o=op(OUT/MASTER/'over-dance.webp');store(np.where(o[...,3:]>0,S['dance'],0).astype('uint8'),d/'over-dance.webp')
    a=S['front'];y,x=np.nonzero(a[...,3])
    for k in(d,e):store(a[y.min():y.max()+1,x.min():x.max()+1],k/'icon.webp')
    with ThreadPoolExecutor(4) as pool:list(pool.map(lambda j:store(*j),jobs))
    return name,len(list(d.glob('*.webp')))+len(list(e.glob('*.webp')))
def between(t,a,b):i=t.index(a)+len(a);return i,t.index(b,i)
def enlist(name,cid,title,grade):
    """dev/index.html의 코스튬 목록과 예전 몸 그림 목록에 한 벌을 적는다"""
    t=PAGE.read_text(encoding='utf-8');quote=lambda v:"'"+v.replace('\\','').replace("'","\\'").replace('<','').replace('\n',' ')+"'";at=lambda f:f"'img/keeper-hd/{name}/{f}.webp'"
    _,j=between(t,'const COSTUMES=[\n','\n];');t=t[:j]+f",\n  // 사진으로 만든 티셔츠. 옷 코드는 art/player/base3/dye/{name}.txt\n  {{id:'{cid}',number:{int(cid[-3:])},slot:'top',name:{quote(title)},grade:'{grade}',art:'hd',\n    icon:{at('icon')}}}"+t[j:]
    i=t.index('const KEEPER_HD={');_,j=between(t[i:],'\n  wear:{\n','\n  },');j+=i;rows=[','.join(f"'{n}':{at('stand-'+n)}" for n in SIDES[k:k+2]) for k in range(0,8,2)]+[f"walk:{at('walk')},sweep:{at('sweep-start')}",f"dance:{at('dance')},archer:{at('archer')}"]
    PAGE.write_text(t[:j]+f",\n    '{cid}':{{"+',\n      '.join(rows)+'}'+t[j:],encoding='utf-8')
def delist(name,cid):
    t=PAGE.read_text(encoding='utf-8');t,a=re.subn(r",\n  // 사진으로 만든 티셔츠\. 옷 코드는 art/player/base3/dye/"+re.escape(name)+r"\.txt\n  \{id:'"+cid+r"'[^}]*\}",'',t);t,b=re.subn(r",\n    '"+cid+r"':\{'front':[^}]*\}",'',t);assert a==b==1,(a,b);PAGE.write_text(t,encoding='utf-8')
def keep(book):BOOK.write_text(json.dumps(dict(sorted(book.items())),ensure_ascii=False,indent=1)+'\n',encoding='utf-8')
def relist():
    import importlib,wear3,export3
    importlib.reload(wear3);importlib.reload(export3);export3.listing()
def add(code,slug,grade,title=None):
    f=Path(code) if len(code)<240 and '|' not in code else None;got=node('check',code=f.read_text(encoding='utf-8') if f else code);used=[int(v) for v in re.findall(r"\{id:'costume-(\d{3})'",PAGE.read_text(encoding='utf-8'))]
    n=max(used)+1;cid=f'costume-{n:03}';name=f'{n:03}-{slug}';title=title or got['name'];assert re.fullmatch(r'[a-z0-9-]+',slug),'--name은 영어 소문자와 숫자, -만 써요';DYE.mkdir(exist_ok=True);(DYE/f'{name}.txt').write_text(got['code']+'\n',encoding='utf-8')
    book=json.loads(BOOK.read_text(encoding='utf-8'));book[name]=dict(part='상의',slot='top',id=cid,dye=MASTER);keep(book);print(*export(name),'장');enlist(name,cid,title,grade);relist();print(f'{cid} {title} ({grade}) 넣었어요. 이제 tools/prep-assets.py를 돌려요')
def drop(name):
    book=json.loads(BOOK.read_text(encoding='utf-8'));assert 'dye' in book.get(name,{}),'사진으로 만든 옷이 아니에요';cid=book.pop(name)['id'];delist(name,cid);keep(book);(DYE/f'{name}.txt').unlink()
    for d in(OUT/name,OLD/name):shutil.rmtree(d)
    relist();print(name,'뺐어요')
def shots(code,who='set'):
    """미리보기 장면. 이름 → 256칸 그림"""
    S=paint(code);T=json.loads((KIT/'base.json').read_text());q=T['shot'];b=op(KIT/f'body-{who}.webp');bit=1<<list(OUTFITS).index(who);out={}
    for i,(n,p,k) in enumerate(frames()):
        f=T['frames'][n];raw=np.frombuffer(base64.b64decode(f['top']),'uint8').reshape(-1,2);top=np.repeat(raw[:,0],raw[:,1]).reshape(f['h'],f['w']);o=np.zeros((256,256,4),'uint8');o[q['y']:q['y']+q['h'],q['x']:q['x']+q['w']]=b[i//8*q['h']:i//8*q['h']+q['h'],i%8*q['w']:i%8*q['w']+q['w']]
        s=np.s_[f['y']:f['y']+f['h'],f['x']:f['x']+f['w']];see=(top&bit)>0;o[s][see]=cell(S[p],k)[s][see];out[n]=o
    return out
def preview(code,out,name='preview',photo=None):
    out=Path(out);out.mkdir(parents=True,exist_ok=True);A,B=shots(code,'set'),shots(code,'plain');bg=(205,222,196,255);rows=[[A[n] for n in SIDES],[A[f'walk-{k}'] for k in range(6)]+[A['sweep-0'],A['sweep-5']],[A[f'dance-{k}'] for k in(0,1,2,3,4,5,7)]+[A['archer-2']]];w,h=150,200
    im=Image.new('RGBA',(w*8,h*3),bg)
    for r,row in enumerate(rows):
        for c,a in enumerate(row):im.alpha_composite(Image.fromarray(a[50:250]).crop((53,0,203,200)),(c*w,r*h))
    im=im.resize((im.width*2,im.height*2),0).convert('RGB')
    if photo is not None:p=ImageOps.contain(photo.convert('RGB'),(560,im.height));o=Image.new('RGB',(im.width+p.width+20,im.height),(255,255,255));o.paste(p,(0,(im.height-p.height)//2));o.paste(im,(p.width+20,0));im=o
    im.save(out/f'{name}.png');print('미리보기',out/f'{name}.png')
def read(path):return ImageOps.exif_transpose(Image.open(path)).convert('RGBA')
def attempt(path,out,opt):
    im=read(path);im.thumbnail((1400,1400));out=Path(out);out.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory() as d:raw=Path(d)/'p.rgba';np.asarray(im).tofile(raw);got=node('photo',file=str(raw),w=im.width,h=im.height,**opt)
    n=Path(path).stem;(out/f'{n}.txt').write_text(got['code']+'\n',encoding='utf-8');print(json.dumps({k:v for k,v in got.items() if k!='code'},ensure_ascii=False));print('옷 코드',out/f'{n}.txt',len(got['code']),'자');preview(got['code'],out,n,im);return got
def page(to):
    t=(KIT/'page.html').read_text(encoding='utf-8');uri=lambda f,m:f'data:{m};base64,'+base64.b64encode(Path(f).read_bytes()).decode()
    t=t.replace('/*CORE*/',(KIT/'core.js').read_text(encoding='utf-8')).replace('/*BASE*/null',(KIT/'base.json').read_text(encoding='utf-8'))
    for who in OUTFITS:t=t.replace(f'BODY_{who.upper()}',uri(KIT/f'body-{who}.webp','image/webp'))
    Path(to).write_text(t,encoding='utf-8');print('화면',to,len(t.encode()),'바이트')
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__,formatter_class=argparse.RawDescriptionHelpFormatter);q=p.add_subparsers(dest='do',required=True);q.add_parser('base');q.add_parser('redo');a=q.add_parser('drop');a.add_argument('name')
    a=q.add_parser('try');a.add_argument('photo');a.add_argument('--out',required=True);a.add_argument('--box',help='몸판의 네모. 왼쪽,위,오른쪽,아래를 0~1로');a.add_argument('--mode',choices=('none','chest','band','stripe','full'));a.add_argument('--size',type=float);a.add_argument('--colors',type=int);a.add_argument('--thick',type=float)
    for k in('body','sleeve','collar','cuff','hem'):a.add_argument('--'+k)
    a=q.add_parser('add');a.add_argument('code');a.add_argument('--name',default='photo-tee',help='폴더 이름. 영어 소문자');a.add_argument('--title',help='게임에 나올 이름. 없으면 옷 코드의 이름');a.add_argument('--grade',default='일반',choices=('일반','희귀','레어','고급','영웅','전설','유니크','레전드'));a=q.add_parser('page');a.add_argument('to');v=p.parse_args()
    if v.do=='base':base();old()
    elif v.do=='page':page(v.to)
    elif v.do=='add':add(v.code,v.name,v.grade,v.title)
    elif v.do=='drop':drop(v.name)
    elif v.do=='redo':
        for f in sorted(DYE.glob('*.txt')):print(*export(f.stem))
    else:
        opt={'box':[float(x) for x in v.box.split(',')] if v.box else None,'mode':v.mode,'colours':{k:getattr(v,k) for k in('body','sleeve','collar','cuff','hem') if getattr(v,k)},'print':{k:x for k,x in(('size',v.size),('n',v.colors),('thick',v.thick)) if x}};attempt(v.photo,v.out,opt)
