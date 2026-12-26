"""챗지피티가 그려 준 코스튬 그림(소스) 한 장을 받아 게임 코스튬으로 만든다. 받는 일은 이 도구 하나로 끝난다.

python tools/hd-wear/source3.py check 상의 그림.png                          그림만 검사한다. 고칠 곳이 있으면 챗지피티에 보낼 문장을 준다
python tools/hd-wear/source3.py try 상의 그림.png --out 폴더                 저장소를 건드리지 않고 입은 모습(png)과 움직이는 모습(gif)을 만든다
python tools/hd-wear/source3.py add 상의 그림.png --name gray-hoodie --title '회색 후드티' --grade 일반 [--hp 1] [--atk 1] --out 폴더
                                                                            번호를 매겨 게임(개발판)에 넣는다. 이어서 tools/prep-assets.py를 돌린다
python tools/hd-wear/source3.py swap 005-sky-stripe-shirt 그림.png --out 폴더  이미 있는 옷의 그림만 바꾼다
python tools/hd-wear/source3.py drop 046-gray-hoodie                         넣은 옷을 다시 뺀다. 이미 올린 옷에는 쓰지 않는다

부위: 상의 외투 장갑 바지 치마 원피스 신발 머리 긴머리 모자 머리장식 얼굴 가방 손. 모두 한 장이면 된다(여섯 방향, 3칸×2줄).
크기나 자리가 조금 달라도 칸마다 마네킹에 맞춰 옮긴다. 파란 마네킹(초록 물건)은 저절로 알아본다. 요청문은 docs/코스튬-공통-요청문.md.
도트는 새 코스튬(037~045)과 같은 굵은 도트다. --fine이면 플럼 니트처럼 고운 도트로 찍는다.
"""
import sys,re,json,argparse,shutil,subprocess
from pathlib import Path
import numpy as np
from PIL import Image,ImageFilter,ImageOps
from scipy.fft import irfft2,rfft2
from scipy.ndimage import binary_dilation,distance_transform_edt as E,label
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[1];BASE=ROOT/'art/player/base3';BOOK=BASE/'wear.json';OUT=ROOT/'dev/img/innkeeper';PAGE=ROOT/'dev/index.html';KIT=ROOT/'art/player/kit'
CELLS=('앞','오른쪽 비스듬한 앞','오른쪽 옆','오른쪽 비스듬한 뒤','뒤','왼쪽 비스듬한 앞')
# 부위: kit3의 부위, 밑그림, 그 부위가 있을 수 없는 높이(위 끝, 아래 끝. 한 칸 512픽셀)
PARTS={'상의':('상의','상의-1',(0,425)),'외투':('외투','상의-1',(0,500)),'장갑':('장갑','상의-1',(150,400)),'바지':('하의','하의-1',(175,500)),'치마':('하의','하의-1',(175,500)),'원피스':('원피스','원피스-1',(0,500)),'신발':('신발','하의-1',(300,512)),
 '머리':('머리','머리',None),'긴머리':('긴머리','긴머리',None),'모자':('모자','모자',None),'머리장식':('머리장식','모자',None),'얼굴':('얼굴','얼굴',None),'가방':('가방','가방',None),'손':('손','손',None)}
GRADES=('일반','희귀','레어','고급','영웅','전설','유니크','레전드')
ground=lambda a:(lambda r,g,b:(r-g>70)&(b-g>70)&(abs(r-b)<90))(*(a[...,i].astype(int) for i in range(3)))
def doll(a,blue):
    r,g,b=(a[...,i].astype(int) for i in range(3));return ((b-r>60)&(b-g>30) if blue else (g-r>25)&(g-b>25))&~ground(a)
def pure(a,blue):q=a.astype(int);k=2 if blue else 1;return float(((q[...,k]-np.delete(q,k,-1).max(-1))>(70 if blue else 120)).mean())
def guide(part,blue):return np.asarray(Image.open(KIT/('파랑' if blue else '초록')/f"{PARTS[part][1]}{'-파랑' if blue else ''}.png").convert('RGB'))
def tile(a,i):return a[i//3*512:i//3*512+512,i%3*512:i%3*512+512]
def read(path):
    """그림을 읽어 배경을 단색 분홍으로 맞춘다. 투명하거나 흰 배경도 받는다"""
    im=ImageOps.exif_transpose(Image.open(path)).convert('RGBA');a=np.array(im);notes=[];clear=a[...,3]<128
    if clear.mean()>.15:a[clear]=(255,0,255,255);notes.append('배경이 투명해서 분홍으로 채웠어요')
    a=a[...,:3]
    if ground(a).mean()<.15:                                                                    # 분홍이 아니다: 네 귀퉁이의 색과 이어진 곳을 배경으로 본다
        rim=np.concatenate([a[:6].reshape(-1,3),a[-6:].reshape(-1,3),a[:,:6].reshape(-1,3),a[:,-6:].reshape(-1,3)]).astype(int);c=np.median(rim,0)
        if (abs(rim-c).sum(1)<45).mean()<.8:sys.exit('배경이 한 가지 색이 아니에요. 배경을 단색 #FF00FF로 다시 받아야 해요')
        z,_=label(abs(a.astype(int)-c).sum(-1)<70);edge=np.unique(np.concatenate([z[0],z[-1],z[:,0],z[:,-1]]));a=a.copy();a[np.isin(z,edge[edge>0])]=(255,0,255);notes.append('배경이 분홍이 아니라서 바꿔 읽었어요. 밝은 물건이면 가장자리를 꼭 보세요')
    g=ground(a);r=np.nonzero(g.mean(1)>.05)[0];c=np.nonzero(g.mean(0)>.05)[0]                 # 화면을 찍은 그림의 테두리를 잘라 낸다
    if len(r) and (r[0]>8 or c[0]>8 or r[-1]<len(g)-9 or c[-1]<g.shape[1]-9):a=a[r[0]:r[-1]+1,c[0]:c[-1]+1];notes.append('그림 둘레의 테두리를 잘라 냈어요')
    a=a.copy();a[ground(a)&~binary_dilation(~ground(a),iterations=3)]=(255,0,255);return a,notes
def corr(a,F,n):return irfft2(np.conj(rfft2(a.astype(float),(n,n)))*F,(n,n))
def fit(a,part,blue):
    """칸마다 마네킹을 밑그림에 맞춘다. 돌려주는 값은 맞춘 그림(1536×1024), 배율, 칸마다의 (닮은 정도, 가로, 세로)"""
    H,W=a.shape[:2];G=guide(part,blue);tab={k:(512//k,[(d:=doll(tile(G,i),blue)[k//2::k,k//2::k],rfft2(d.astype(float),(1024//k,)*2)) for i in range(6)]) for k in(4,2)};man=doll(a,blue);thing=~ground(a)
    def cell(s,i,h=4,near=None):
        """배율 s로 맞춘 칸 하나를 h픽셀마다 재어 (닮은 정도, 가로, 세로, 옮기지 않았을 때)를 준다"""
        m,L=tab[h];D,F=L[i];n=2*m
        cx,cy=(i%3+.5)*W/3,(i//3+.5)*H/2;t=(np.arange(m)*h+h/2-256)/s;x=(cx+t).round().astype(int);y=(cy+t).round().astype(int);ok=lambda v,m:(v>=0)&(v<m);u=np.zeros((m,m),bool);v=u.copy();ix=np.ix_(ok(y,H),ok(x,W));q=np.ix_(y[ok(y,H)],x[ok(x,W)]);inx=(x>=i%3*W/3)&(x<(i%3+1)*W/3);iny=(y>=i//3*H/2)&(y<(i//3+1)*H/2)
        u[ix]=man[q];v[ix]=thing[q];box=iny[:,None]&inx[None];u&=box;v&=box;S=(2*corr(u,F,n)-u.sum()-(D.sum()-corr(v,F,n)))/max(u.sum(),D.sum()*.15,1);k=96//h;S=np.block([[S[-k:,-k:],S[-k:,:k]],[S[:k,-k:],S[:k,:k]]]);S=S if near is None else np.where((abs(np.arange(2*k)[None]-k-near[0]/h)<16/h)&(abs(np.arange(2*k)[:,None]-k-near[1]/h)<16/h),S,-9);j=np.unravel_index(S.argmax(),S.shape);return S[j],int(j[1]-k)*h,int(j[0]-k)*h,S[k,k]
    base=min(1536/W,1024/H);best=max(((np.mean([cell(base*q,i)[0] for i in range(6)]),base*q) for q in np.arange(.86,1.17,.02)),key=lambda v:v[0]);s=max(((np.mean([cell(best[1]*q,i)[0] for i in range(6)]),best[1]*q) for q in(.985,.99,.995,1,1.005,1.01,1.015)),key=lambda v:v[0])[1]
    flat=abs(W/H-1.5)<.02;still=[cell(1536/W,i,2) for i in range(6)] if flat else None;got=[cell(s,i,2) for i in range(6)];seen=[man[i//3*H//2:(i//3+1)*H//2,i%3*W//3:(i%3+1)*W//3].mean()*W*H/6*s*s for i in range(6)];much=[q for q,v,(d,_) in zip(got,seen,tab[2][1]) if v>d.sum()*4*.4] or got;mid=[float(np.median([q[k] for q in much])) for k in(1,2)];got=[cell(s,i,2,mid) if v<=d.sum()*4*.4 else q for i,(q,v,(d,_)) in enumerate(zip(got,seen,tab[2][1]))]      # 마네킹이 거의 가려진 칸은 다른 칸이 움직인 만큼을 따른다
    if flat and np.mean([q[3] for q in still])>np.mean([q[0] for q in got])-.02:return np.asarray(Image.fromarray(a).resize((1536,1024),Image.LANCZOS)) if (W,H)!=(1536,1024) else a,1.,[(q[3],0,0) for q in still]
    o=np.zeros((1024,1536,3),'uint8');o[:]=(255,0,255)
    for i,(_,dx,dy,_) in enumerate(got):
        x0,x1,y0,y1=(int(round(v)) for v in(i%3*W/3,(i%3+1)*W/3,i//3*H/2,(i//3+1)*H/2));c=np.array(Image.fromarray(a[y0:y1,x0:x1]).resize((round((x1-x0)*s),round((y1-y0)*s)),Image.LANCZOS))
        X=round(256-c.shape[1]/2+dx);Y=round(256-c.shape[0]/2+dy);p=np.zeros((512,512,3),'uint8');p[:]=(255,0,255);sx,sy=max(-X,0),max(-Y,0);w=min(512-max(X,0),c.shape[1]-sx);h=min(512-max(Y,0),c.shape[0]-sy);p[max(Y,0):max(Y,0)+h,max(X,0):max(X,0)+w]=c[sy:sy+h,sx:sx+w];o[i//3*512:i//3*512+512,i%3*512:i%3*512+512]=p
    o=np.where(ground(o)[...,None],o,np.asarray(Image.fromarray(o).filter(ImageFilter.MedianFilter(3))));return o,s*W/1536 if flat else s,[(q[0],q[1],q[2]) for q in got]
def look(path,part):
    """그림 한 장을 검사한다. 돌려주는 값: 맞춘 그림, 파란 밑그림인지, 고칠 곳(문장), 알려 줄 것"""
    a,notes=read(path);g,b=pure(a,False),pure(a,True);blue=b>g;G=guide(part,blue)
    if max(g,b)<.02:
        c=a.astype(int);r,g_,b_=c[...,0],c[...,1],c[...,2]
        if ((r>185)&(r-g_>18)&(r-g_<95)&(g_-b_>8)&(b_>95)).mean()>.08:return a,blue,['마네킹이 피부색으로 칠해졌어. 마네킹은 밑그림의 초록색 그대로 두고 옷만 입혀 줘'],notes
        return a,blue,['마네킹이 없어요. 물건만 따로 그리지 말고, 첨부한 마네킹 밑그림 위에 입혀서 여섯 칸 모두 그려 줘'],notes
    a,s,at=fit(a,part,blue);bad=[];stats=[];limit=PARTS[part][2];cell=lambda q:', '.join(f'{i+1}번 칸({CELLS[i]})' for i in q)
    moved=[i for i,(v,x,y) in enumerate(at) if abs(x)>3 or abs(y)>3]
    if moved or abs(s-1)>.012:notes.append(f'마네킹의 자리와 크기를 밑그림에 맞췄어요(배율 {s:.2f}, 옮긴 칸 {len(moved)}개)')
    lost=[i for i,v in enumerate(at) if v[0]<(.3 if part in('머리','긴머리') else .5 if part in('모자','원피스','외투') else .62)]
    if lost:bad.append(f'{cell(lost)}의 마네킹이 밑그림과 달라졌어. 첨부한 밑그림의 '+('칸 순서, ' if len(lost)>3 else '')+'자세, 크기, 위치 그대로 다시 그려 줘')
    thin,clip,wide,skin,area,tone=[],[],[],[],[],[]
    for i in range(6):
        c,ref=tile(a,i),tile(G,i);on=~ground(c)&~doll(c,blue);on&=E(on)>2.5;z,_=label(on);n=np.bincount(z.ravel());n[0]=0;on=(n>90)[z];area.append(int(on.sum()));r,g_,b_=(c[...,k].astype(int) for k in range(3))
        if on.any():tone.append(np.median(c[on].astype(float),0))
        rim=max(on[:5].any(0).sum(),on[-5:].any(0).sum(),on[:,:5].any(1).sum(),on[:,-5:].any(1).sum())
        if rim>30:clip.append(i)
        body=doll(ref,blue)&(E(doll(ref,blue))>5);flesh=on&body&(r>185)&(r-g_>18)&(r-g_<95)&(g_-b_>8)&(b_>95)
        far=np.zeros(on.shape,bool)
        if limit:far[:limit[0]]=True;far[limit[1]:]=True;far&=on
        if far.sum()>500:wide.append(i)
        if limit:
            hand=body.copy();hand[:(400 if part in('상의','외투','장갑') else 90 if part=='원피스' else 0)]=part=='원피스';hand[(512 if part in('상의','외투','장갑') else 110):]=False
            if part in('바지','치마','신발'):hand=body.copy();hand[165:]=False
            if (flesh&hand).sum()>.4*max(hand.sum(),1):skin.append(i)
    want=[0,1,2,5] if part=='얼굴' else [0,1,4] if part=='손' else range(6);top=np.median([area[i] for i in want]);thin=[i for i in want if area[i]<max(150,top*.12)]
    if thin:bad.append(f'{cell(thin)}에 {josa(part,"이","가")} 없거나 너무 작아. 여섯 칸 모두 같은 {josa(part,"을","를")} 입혀 줘' if part!='얼굴' else f'{cell(thin)}에 표정이 없어. 그 칸에도 같은 표정을 그려 줘')
    if clip and part not in('외투','원피스'):bad.append(f'{cell(clip)}의 그림이 칸 끝에 닿아 잘렸어. 칸 안에 다 들어오게 조금 작게 그려 줘')
    if wide:bad.append(f'{cell(wide)}에 {josa(part,"이","가")} 아닌 다른 옷이나 몸이 그려졌어. {part}만 그리고 나머지는 마네킹 색 그대로 둬')
    if skin:bad.append(f'{cell(skin)}의 마네킹이 피부색으로 칠해졌어. 마네킹은 원래의 {"파란색" if blue else "초록색"} 그대로 둬')
    if part=='얼굴' and 0 not in lost+thin:                                                    # 443은 밑그림의 턱
        c,ref=tile(a,0),doll(tile(G,0),blue);head=np.nonzero(ref.sum(1)>60)[0];y=np.nonzero(~ground(c)&~doll(c,blue)&(E(ref)>12))[0];mid=(np.median(y)-head[0])/(443-head[0]) if len(y) else 1
        if mid<.64:bad.append('눈이 너무 높아서 앞머리에 가려. 눈의 가운데가 정수리에서 턱까지 높이의 4분의 3 자리에 오도록 표정 전체를 내려 줘')
    if len(tone)>3 and part not in('얼굴','손','가방','머리장식'):
        d=[float(np.abs(t-np.median(tone,0)).sum()) for t in tone];q=[i for i,v in enumerate(d) if v>120]
        if q and len(q)<3 and len(tone)==6:notes.append(f'{cell(q)}의 색이 다른 칸과 달라 보여요. 미리보기에서 확인하세요')
    if not blue:
        hole=0
        for i in range(6):                                                                       # 마네킹의 초록은 맑고 물건의 초록은 탁하다. 마네킹 바깥으로 넓게 나간 초록도 물건이다
            c=tile(a,i);d=doll(c,False);q=c[d&(E(d)>5)].astype(int);z,n=label(d&~binary_dilation(doll(tile(G,i),False),iterations=12));hole+=len(q)>0 and (np.minimum(q[:,0],q[:,2])>40).mean()>.08 or n>0 and np.bincount(z.ravel())[1:].max()>1800
        if hole>1 and len(lost)<4:bad.append('물건에 초록색이 있어서 마네킹과 섞여. 파란 마네킹 밑그림으로 다시 그려 줘(파란 밑그림을 새로 첨부했어)');notes.append('초록 물건이에요: 주문표에서 ‘초록색이 들어가요’를 켜고 파란 밑그림을 저장해 보내 주세요')
    return a,blue,bad,notes
def josa(w,a,b):return w+(a if (ord(w[-1])-44032)%28 else b)
def report(path,part):
    a,blue,bad,notes=look(path,part)
    for v in notes:print('·',v)
    if bad:import prompts3;print('고칠 곳이 있어요. 챗지피티에 이렇게 보내세요:\n---\n'+prompts3.FIX.replace('(여기에 한 줄)','\n- '+'\n- '.join(bad)).replace(': \n',':\n')+'\n---')
    else:print('검사를 통과했어요.','파란' if blue else '초록','마네킹')
    return a,blue,bad
# ── 게임에 넣기 ────────────────────────────────────────────
def used():return [int(v) for v in re.findall(r"\{id:'costume-(\d{3})'",PAGE.read_text(encoding='utf-8'))]
def convert(root,part,name,a,blue,out,fine,cid=None):
    """그림을 저장하고 kit3.py로 게임 그림까지 만든다. root는 저장소이거나 그 사본이다"""
    src=Path(out);src.mkdir(parents=True,exist_ok=True);f=src/f'{name}-맞춘그림.png';Image.fromarray(a).save(f);cmd=[sys.executable,str(root/'tools/hd-wear/kit3.py'),'add',PARTS[part][0],name,str(f),'--out',str(src)]+(['--blue'] if blue else [])+(['--skirt'] if part=='치마' else [])+([] if fine else ['--coarse'])+(['--id',cid] if cid else [])
    r=subprocess.run(cmd,capture_output=True,text=True);print(r.stdout.strip())
    if r.returncode:sys.exit((r.stderr.strip().splitlines() or ['변환에 실패했어요'])[-1])
    f.unlink()
def copy(out):
    """미리보기용 사본. 저장소는 건드리지 않는다"""
    root=Path(out)/'.사본'
    if root.exists():shutil.rmtree(root)
    for d in('tools/hd-wear','art/player/base3','art/player/kit','art/player/template','dev/img/innkeeper'):shutil.copytree(ROOT/d,root/d,ignore=shutil.ignore_patterns('__pycache__','cloth'))
    (root/'art/player/costumes').symlink_to(ROOT/'art/player/costumes');shutil.copy(PAGE,root/'dev/index.html');return root
MARK='\n);\n/* DEV_ONLY_END */\nconst COSTUME_BY_ID='
quote=lambda v:"'"+re.sub(r"[\\<>\n]",'',v).replace("'",'’')+"'"
def enlist(name,part,title,grade,hp,atk):
    """dev/index.html의 개발판 코스튬 목록 끝에 한 벌을 적는다"""
    t=PAGE.read_text(encoding='utf-8');assert t.count(MARK)==1,'코스튬 목록의 끝을 찾지 못했어요';slot=json.loads(BOOK.read_text(encoding='utf-8'))[name]['slot'];bonus=','.join(f'{k}:{v}' for k,v in(('hp',hp),('atk',atk)) if v);n=name[:3]
    row=f",\n  {{id:'costume-{n}',number:{int(n)},slot:'{slot}',name:{quote(title)},grade:'{grade}',art:'hd',"+(f"\n    bonus:{{{bonus}}}," if bonus else '')+f"\n    icon:'img/innkeeper/{name}/icon.webp'}}";PAGE.write_text(t.replace(MARK,row+MARK),encoding='utf-8')
def relist():subprocess.run([sys.executable,'-c','import export3;export3.listing()'],cwd=HERE,check=True)
def drop(name):
    if subprocess.run(['git','ls-tree','origin/main',f'dev/img/innkeeper/{name}'],cwd=ROOT,capture_output=True,text=True).stdout.strip():sys.exit('이미 올린 옷은 빼지 않아요(가진 사람이 있을 수 있어요). 그림만 바꾸려면 swap을 써요')
    t=PAGE.read_text(encoding='utf-8');n=name[:3];book=json.loads(BOOK.read_text(encoding='utf-8'));assert 'source' in book.get(name,{}),'받은 그림으로 넣은 옷이 아니에요';t,k=re.subn(r",\n  \{id:'costume-"+n+r"',[^{}]*(?:\{[^{}]*\}[^{}]*)?\}",'',t);assert k==1,k;PAGE.write_text(t,encoding='utf-8')
    del book[name];BOOK.write_text(json.dumps(book,ensure_ascii=False,indent=1)+'\n',encoding='utf-8')
    for d in(OUT/name,BASE/f'dots/{name}'):shutil.rmtree(d,ignore_errors=True)
    for f in [BASE/f'wear/{name}.png',*BASE.glob(f'*/wear/{name}-*.png')]:f.unlink(missing_ok=True)
    relist();print(name,'뺐어요')
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__,formatter_class=argparse.RawDescriptionHelpFormatter);q=p.add_subparsers(dest='do',required=True)
    for k in('check','try','add'):
        s=q.add_parser(k);s.add_argument('part',choices=PARTS);s.add_argument('file')
        if k!='check':s.add_argument('--out',required=True);s.add_argument('--fine',action='store_true');s.add_argument('--force',action='store_true',help='고칠 곳이 있어도 만든다')
        if k=='add':s.add_argument('--name',required=True,help='폴더 이름. 영어 소문자');s.add_argument('--title',required=True,help='게임에 나올 이름');s.add_argument('--grade',required=True,choices=GRADES);s.add_argument('--hp',type=int,default=0);s.add_argument('--atk',type=int,default=0)
    s=q.add_parser('swap');s.add_argument('name');s.add_argument('file');s.add_argument('--out',required=True);s.add_argument('--fine',action='store_true');s.add_argument('--force',action='store_true');s=q.add_parser('drop');s.add_argument('name');v=p.parse_args()
    if v.do=='drop':drop(v.name);sys.exit()
    if v.do=='swap':
        kd=json.loads(BOOK.read_text(encoding='utf-8'))[v.name];part=kd['part'];v.part={'하의':'치마' if kd.get('skirt') else '바지'}.get(part,part)
    a,blue,bad=report(v.file,v.part)
    if v.do=='check':sys.exit(1 if bad else 0)
    if bad and not v.force:sys.exit('그림을 고친 뒤 다시 하세요. 그대로 만들려면 --force를 붙여요')
    if v.do=='try':root=copy(v.out);convert(root,v.part,'999-try',a,blue,v.out,v.fine);shutil.rmtree(root)
    elif v.do=='swap':convert(ROOT,v.part,v.name,a,blue,v.out,v.fine,kd['id']);print(v.name,'그림을 바꿨어요. 이제 tools/prep-assets.py를 돌려요')
    else:
        assert re.fullmatch(r'[a-z0-9-]+',v.name),'--name은 영어 소문자와 숫자, -만 써요';n=max(used())+1;name=f'{n:03}-{v.name}';convert(ROOT,v.part,name,a,blue,v.out,v.fine);enlist(name,v.part,v.title,v.grade,v.hp,v.atk);print(f'{name} {v.title} ({v.grade}) 넣었어요. 이제 tools/prep-assets.py를 돌려요')
