"""보관해 둔 레전드 전용 뽑기 장면(달빛 과수원)을 dev/index.html에 다시 붙인다.

python art/ui/shop/staff-legend/attach.py          dev/index.html에 붙인다
python art/ui/shop/staff-legend/attach.py --check  지금 코드에 그대로 붙는지만 본다

공통 연출(createStaffShow)이 그사이 바뀌었으면 어디가 달라졌는지 알리고 멈춘다. 파일은 다 맞을 때만 고친다.
장면 설명은 docs/레전드-뽑기-장면.md. 붙인 뒤에는 python tools/prep-assets.py를 돌린다.
"""
import pathlib,re,sys
sys.stdout.reconfigure(encoding='utf-8')
here=pathlib.Path(__file__).resolve().parent
page=here.parents[3]/'dev/index.html'
s=page.read_bytes().decode('utf-8')
if 'STAFF_WORLDS' in s:raise SystemExit('이미 붙어 있다.')
def sub(a,b):
    global s
    if s.count(a)!=1:raise SystemExit('이 자리의 코드가 바뀌었다 ('+str(s.count(a))+'곳): '+a.strip()[:90])
    s=s.replace(a,b)
def stamp(path):return re.search(re.escape(path)+r'\?h=\w+',s)[0]
# 쓸 그림. 정식 레전드가 나오면 직원 ID와 그림을 여기서 바꾼다.
sub("function staffShowSources(item){\n","// 레전드 직원마다 보여 줄 세계의 그림. 새 레전드는 여기에 그림을 적고 createStaffShow에 장면을 더한다. 적지 않으면 전설과 같은 장면이 나온다.\nconst STAFF_WORLDS={dusk:{world:'"+stamp('img/shop/feature/moon-orchard.webp')+"',lotus:asset('img/farm/crops-7.webp'),pumpkin:asset('img/farm/crops-6.webp')}};\nfunction staffShowSources(item){\n")
sub("shard:item.id==='wizard'?WIZARD_SHARD:DRAW_SHARDS[6]};","shard:item.id==='wizard'?WIZARD_SHARD:DRAW_SHARDS[6],...STAFF_WORLDS[item.id]};")
# 시각
sub("// pause·turn·resume 반전, face 가까이 훑는 장면, hero 등장,","// pause·turn·resume 반전, face 가까이 훑는 장면(레전드는 그 직원의 세계. touch 나비가 닿음, heart 빛이 모임, rise 달 앞에 섬, step 발을 디딤, wide 과수원, close 얼굴), hero 등장,")
sub("function staffShowTimes(grade,twist){","function staffShowTimes(grade,twist,world){")
sub("const face=stop+(quick?.5:.64),hero=face+(top?2.45:0),","const face=stop+(quick?.5:.64),touch=face+1.25,heart=touch+.95,rise=heart+.5,step=rise+1.6,wide=step+1,close=wide+1.1,hero=world?close+1.35:face+(top?2.45:0),")
sub("walk,pause,turn,resume,stop,face,hero,land,card,end:card+.6};","walk,pause,turn,resume,stop,face,...(world?{touch,heart,rise,step,wide,close}:{}),hero,land,card,end:card+.6};")
sub("  if(twist)list.push(stop(T.turn,.12),slow(T.turn,.004,.24,.3));\n","  if(twist)list.push(stop(T.turn,.12),slow(T.turn,.004,.24,.3));\n  if(T.touch)list.push(stop(T.touch,.14),slow(T.touch,.004,.3,.5),slow(T.rise,-.14,-.03,.45),slow(T.step,-.3,-.02,.4),stop(T.step,.12),slow(T.step,.004,.22,.4),slow(T.close,.6,1.15,.7));\n")
sub("T=staffShowTimes(grade,twist),rank=","T=staffShowTimes(grade,twist,!!art.world),rank=")
# 등장 장면의 배경
sub("    veil(deep,.3+.25*wait*(1-come));veil('#04030c',.42*(1-come));","    // 레전드는 넓게 퍼지는 빛을 그 직원의 빛깔로, 몸 가까이는 금빛으로 물들인다.\n    const aura=world?world.night:final;\n    veil(aura[0],.3+.25*wait*(1-come));veil('#04030c',.42*(1-come));")
sub("    glow(mark,by,max(620,W*.6),base,(.14+.5*rank)*come);\n    beams(mark,by,W*(.5+.38*rank),base,24,","    glow(mark,by,max(620,W*.6),aura[1],(.14+.5*rank)*come);\n    beams(mark,by,W*(.5+.38*rank),aura[1],24,")
sub("    beams(mark,by,W*(.34+.26*rank),halo,16,-t*.1+4,(.1+.7*rank)*come","    beams(mark,by,W*(.34+.26*rank)*(world?.66:1),halo,16,-t*.1+4,(.1+.7*rank)*come")
sub("g.globalAlpha=.88*come;g.fillStyle=o>.5?halo:core;","g.globalAlpha=.88*come;g.fillStyle=world&&i%3?aura[o>.5?2:3]:o>.5?halo:core;")
sub("    // 발밑의 빛. 바닥에 금이 가듯","    if(world&&b>0)for(let i=0;i<6;i++){const [p,q,r,o]=dots[i*4+3],age=b*(.5+.3*q);butterfly(mark+cos(age+i*1.05)*(320+110*r)*come,by-90+sin(age*1.4+i*2.2)*(170+60*q),17+13*o,t*(10+4*p)+i,world.soul,.95*come,.35*sin(age*2+i));}\n    // 발밑의 빛. 바닥에 금이 가듯")
sub("    cover(art.garden,cx,top,h);\n","    if(world){const k=max(890,(W-mark)/1.136*1.02)/887;scenery(art.world,1008,706,mark,feet,k);}else cover(art.garden,cx,top,h);\n")
sub("    if('AS'.includes(grade))flash(1-soft(a,0,.14));else","    if(world)veil('#04020c',1-soft(a,0,.2));else if('AS'.includes(grade))flash(1-soft(a,0,.14));else")
sub("t<T.hero?pan:hero)(t);","t<T.hero?world?orchard:pan:hero)(t);")
sub("...(twist?[[T.turn,24]]:[]),[T.land,","...(twist?[[T.turn,24]]:[]),...(world?[[T.touch,4],[T.rise,14],[T.step,20]]:[]),[T.land,")
sub("...(T.hero>T.face?[T.face+.1,T.face+1,T.hero-.4]:[]),","...(world?[T.face+.6,T.touch+.2,T.touch+.7,T.rise-.1,T.rise+.3,T.step-.1,T.step+.3,T.wide+.2,T.close+.2,T.close+.8]:T.hero>T.face?[T.face+.1,T.face+1,T.hero-.4]:[]),")
mark="  // 등장. 하늘에서 떨어지다 땅에 닿기 직전 느려지고,"
sub(mark,(here/'scene.js').read_text(encoding='utf-8')+mark)
if '--check' in sys.argv:print('그대로 붙는다')
else:
    page.write_bytes(s.encode('utf-8'));print('붙였다. python tools/prep-assets.py를 돌린다')
