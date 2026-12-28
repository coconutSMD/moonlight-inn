# 소환 그림을 두 배로 또렷하게 키우고, 앞뒤 거리와 사람·뱀 자리를 나눈 그림을 만든다. numpy와 Pillow가 필요하다.
# python tools/legend-film/layers.py → tools/legend-film/out/ (bake.py가 읽는다)
import numpy as np
from pathlib import Path
from PIL import Image,ImageFilter,ImageDraw
OUT=Path(__file__).parent/'out';OUT.mkdir(exist_ok=True)
p=Image.open(Path(__file__).resolve().parents[2]/'art/staff-info/dusk_summon.png').convert('RGB');up=p.resize((3840,2400),Image.LANCZOS)
# 만화 선이 흐려지지 않게: 밝은 쪽과 어두운 쪽 중 가까운 값으로 끌어당긴다
for size,mixv in((5,.55),(3,.35)):
    a=np.asarray(up).astype(np.float32);lo=np.asarray(up.filter(ImageFilter.MinFilter(size))).astype(np.float32);hi=np.asarray(up.filter(ImageFilter.MaxFilter(size))).astype(np.float32)
    s=np.asarray(up.filter(ImageFilter.GaussianBlur(3))).astype(np.float32);k=np.clip((a-s)/6,-1,1);t=np.where(k>0,a+(hi-a)*k,a+(lo-a)*-k)
    up=Image.fromarray(np.clip(a*(1-mixv)+t*mixv,0,255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(.7))
up.save(OUT/'paint2.png')
wiz=[(168,95),(300,220),(440,345),(530,400),(560,430),(700,520),(790,580),(728,515),(850,480),(838,400),(834,330),(870,265),(930,228),(1000,215),(1070,228),(1140,275),(1180,340),(1182,395),(1212,405),(1210,450),(1330,480),(1262,600),(1330,690),(1440,760),(1510,825),(1580,885),(1500,930),(1380,900),(1260,985),(1100,1200),(330,1200),(365,900),(410,700),(480,560),(520,500),(430,450),(398,400),(330,300),(240,190),(160,112)]
snk=[(1235,175),(1290,130),(1380,65),(1450,48),(1560,72),(1690,150),(1770,250),(1795,380),(1770,520),(1660,690),(1800,755),(1700,880),(1560,1000),(1300,1060),(1330,900),(1500,825),(1330,690),(1262,600),(1330,480),(1450,400),(1480,330),(1380,350),(1300,400),(1258,405),(1300,300),(1240,210)]
d=Image.new('L',(1920,1200),30);g=ImageDraw.Draw(d);g.ellipse((960,115,1300,430),fill=45);g.polygon([(0,0),(230,0),(120,190),(110,480),(0,560)],fill=90);g.polygon([(1560,0),(1920,0),(1920,760),(1790,700),(1800,300)],fill=95)
g.polygon(snk,fill=150);g.polygon(wiz,fill=205);d=d.filter(ImageFilter.GaussianBlur(9))
a=np.asarray(d).astype(np.float32);y=np.arange(1200)[:,None]/1200;x=np.abs(np.arange(1920)[None]/1920-.5)*2;f=np.clip((y-.62-.18*(1-x))/.25,0,1);a=a*(1-f)+240*f
def m(poly,b):
    i=Image.new('L',(1920,1200),0);ImageDraw.Draw(i).polygon(poly,fill=255);return i.filter(ImageFilter.GaussianBlur(b))
Image.merge('RGB',(Image.fromarray(a.astype(np.uint8)).filter(ImageFilter.GaussianBlur(7)),m(wiz,2.2),m(snk,2.2))).save(OUT/'depth.png')
