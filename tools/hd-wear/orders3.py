"""아직 새 그림이 없는 옷의 주문 묶음을 만든다. 옷 한 벌에 그림 두 장을 붙이고 문장 하나를 보내면 한 장을 받는다.

python tools/hd-wear/orders3.py <폴더>      <이름>-1.png(밑그림), <이름>-2.png(왼쪽 디자인, 오른쪽 그림체), orders.json(문장)

받은 그림은 kit3.py add로 넣는다. 상의와 치마는 한 장이면 된다(one3.py가 동작을 만든다). 초록색 물건은 --blue를 붙인다.
"""
import sys,json,shutil
from pathlib import Path
import numpy as np
from PIL import Image
import prompts3 as P
ART=P.ROOT/'art/player/costumes';HOLD='손';BAG='가방'
ORDERS=[
('005-sky-stripe-shirt','하늘색 스트라이프 셔츠','상의',False,'긴소매 셔츠. 아주 옅은 하늘색 바탕에 조금 진한 하늘색 세로줄이 있어. 줄은 굵고 성기게. 접힌 셔츠 깃, 앞 가운데에 흰 단추 다섯 개, 손목까지 오는 소매와 소맷단.'),
('006-white-puff-blouse','흰색 퍼프소매 블라우스','상의',False,'긴소매 흰 블라우스. 뾰족한 셔츠 깃, 앞 가운데에 작은 흰 단추 다섯 개. 소매는 어깨에서 주름이 잡혀 크게 부풀고 손목에서 좁은 소맷단으로 조여져.'),
('008-brown-plaid-off-shoulder','브라운 체크 오프숄더','상의',False,'어깨를 드러낸 긴소매 윗옷. 양쪽 어깨와 목은 마네킹 색 그대로 보여. 가슴 위를 옆으로 두른 넓은 접힌 깃, 갈색 바탕에 크림색 굵은 체크. 허리에는 무늬 없는 진한 갈색 띠. 소매 끝은 한 번 접어 올렸어.'),
('003-olive-skirt','올리브 롱 스커트','하의',True,'올리브색 긴 치마. 두 다리를 한 자락으로 덮어. 허리는 주름 잡힌 띠와 큰 리본. 앞 가운데에 금갈색 단추 다섯 개가 세로로. 아래로 갈수록 넓게 퍼지고 굵은 세로 주름 몇 개, 물결 모양 치맛단. 길이는 발목 바로 위까지. 리본과 단추는 앞쪽 칸에서만 보여.'),
('023-black-fringe','블랙 시스루 숏컷','머리',False,'검은색 짧은 머리. 앞머리는 가늘게 갈라져 이마가 조금씩 보이고, 옆머리는 귀 둘레를 따라 짧아. 뒷머리는 목 위에서 끝나. 정수리에 짧은 잔머리 한두 가닥.'),
('019-black-trek','블랙 트레킹 백팩',BAG,False,'검은색 둥근 배낭. 뒷면 위쪽에 은색 작은 별 하나, 옆으로 내려오는 지퍼와 고리 모양 지퍼 손잡이, 짙은 숯색 옆주머니. 어깨끈도 검은색.'),
('020-black-string','블랙 스트링 백팩',BAG,False,'검은 천을 끈으로 조인 주머니 모양 배낭. 뒷면 가운데에 금빛 초승달, 아래쪽에 망사 주머니 두 개와 그 안의 파란색·빨간색 작은 장식. 어깨끈도 검은색.'),
('021-black-bungee','블랙 번지 백팩',BAG,False,'검은색 둥근 작은 배낭. 뒷면 위쪽에 흰 산봉우리 무늬, 그 아래 검은 끈이 X자로 두 번 엇갈리고, 맨 아래에 작은 고리. 어깨끈도 검은색.'),
('022-beige-fur','베이지 퍼 백팩',BAG,False,'베이지색 털이 복슬복슬한 작은 배낭. 털은 큰 뭉치 몇 개로 단순하게. 어깨끈은 금색 체인, 뒷면 가운데에 금색 B 글자 장식.'),
('010-apple-book','애플북',HOLD,False,'검은 표지에 큰 빨간 사과가 그려진 두꺼운 책 한 권. 위쪽 빨간 띠, 금색 모서리, 크림색 종이 옆면, 아래로 나온 빨간 책갈피 끈. 크기는 마네킹 손의 두 배쯤. 표지가 보는 사람 쪽을 향해.'),
]
BLUE=[('초록 마네킹','파란 마네킹'),('진한 초록','남색'),('연두색','하늘색'),('초록','파랑'),('파랑 손','파란 손'),('파랑 몸통','파란 몸통'),('파랑 발','파란 발')]
def prompt(part,what,blue):
    how=(P.BODY[part][2] if part in P.BODY else P.HEAD[part][1]);how=[h for h in how if '바지는 두' not in h and '긴바지' not in h and '내가 짧은' not in h and '들면 자락' not in h and '팔이 몸통 앞에' not in h];hair=part=='머리'
    t=f'''첨부한 그림 두 장으로 게임 캐릭터의 {'손에 드는 물건' if part==HOLD else part} 그림 한 장을 만들어 줘. 묻지 말고 바로 그려.
- 첫째 그림은 초록 마네킹 밑그림이야. 이 그림을 고쳐 그려서 여섯 칸 모두 그대로 돌려줘.
- 둘째 그림의 왼쪽은 만들 디자인, 오른쪽은 선과 색칠의 기준이야. 디자인은 왼쪽만 따르고, 둘째 그림의 배치와 도트 느낌은 따라 하지 마.

[만들 것]
{what}

[그림 크기와 칸]
- {P.STAND}.

[절대 바꾸지 말 것]
- 칸의 순서, 마네킹의 위치, 크기, 자세, 팔다리 모양, 색. 마네킹을 다시 그리거나 옮기지 마.
- 가려지지 않은 마네킹은 원래 색 그대로. 피부색으로 칠하지 마.
- 칸의 위나 아래에서 몸이 잘려 보이는 것은 일부러 그런 거야. 이어 그리지 마.
- 배경은 전부 단색 #FF00FF. 그림자, 글자 설명, 칸 나누는 선, 테두리는 넣지 마.
- 물건에 배경의 분홍색이나 마네킹의 색이 비치거나 섞이지 않게.

[입히는 방법]
{P.li(how)}
- 여섯 칸이 모두 같은 물건이야. 색, 무늬, 크기, 장식 위치를 서로 맞춰 줘.

[{'머릿결' if hair else '그림체'}]
{P.li(P.HAIR if hair else P.CLOTH)}'''
    for a,b in BLUE if blue else ():t=t.replace(a,b)
    return t
def design(name,part,blue,to):
    """왼쪽에 지금 아이콘, 오른쪽에 이미 통과한 새 그림의 앞과 뒤"""
    ic=Image.open(ART/name/'icon.png').convert('RGBA');ic=ic.crop(ic.getbbox());s=660/max(ic.size);ic=ic.resize((round(ic.width*s),round(ic.height*s)),Image.LANCZOS);o=Image.new('RGB',(1536,768),(255,255,255));o.paste(ic,(384-ic.width//2,384-ic.height//2),ic)
    st=P.BODY[part][1] if part in P.BODY else '012-wide-denim' if part==HOLD else P.HEAD[part][0];a=np.asarray(Image.open(P.WEAR/f'{st}.png').convert('RGB'))
    for k,(x,y) in enumerate(((0,0),(512,512))):
        c=a[y:y+512,x:x+512].copy();q=c.astype(int);c[(q[...,0]-q[...,1]>110)&(q[...,2]-q[...,1]>110)]=255
        if blue:g=(q[...,1]-q[...,0]>25)&(q[...,1]-q[...,2]>25);c[g]=c[g][:,[0,2,1]]
        o.paste(Image.fromarray(c).resize((360,360),Image.LANCZOS),(792+360*k,204))
    d=np.array(o);d[:,766:770]=(200,200,205);Image.fromarray(d).save(to,optimize=True)
def main(out):
    out=Path(out);out.mkdir(parents=True,exist_ok=True);L=[]
    for name,title,part,blue,what in ORDERS:
        base=P.files(part,blue)[0];shutil.copy(base,out/f'{name}-1.png');design(name,part,blue,out/f'{name}-2.png');L.append(dict(id=name,name=title,part='치마' if name[:3]=='003' else {'손':'손 장식','가방':'등 장식'}.get(part,part),text=prompt(part,what,blue)))
    (out/'orders.json').write_text(json.dumps(dict(orders=L,fix=P.FIX),ensure_ascii=False,indent=1),encoding='utf-8');print(len(L),'벌',out)
if __name__=='__main__':main(sys.argv[1])
