// 레전드 1 소환 영상의 컷. 받은 소환 그림 한 장을 가까이 당기고 흔들고 물들인다.
const soft=(t,a,b)=>{const x=Math.min(1,Math.max(0,(t-a)/(b-a)));return x*x*(3-2*x);},lin=(t,a,b)=>Math.min(1,Math.max(0,(t-a)/(b-a))),mix=(a,b,t)=>a+(b-a)*t,out=(t,a,b,n=3)=>1-(1-lin(t,a,b))**n,hit=(t,a,k)=>t<a?0:Math.exp(-k*(t-a));
// [시작, 끝, (지난 시간, 0~1) → 값]
const ease=(a,b,x)=>a+(b-a)*(1-(1-Math.min(1,Math.max(0,x)))**3),creep=(a,b,x)=>a+(b-a)*Math.min(1,Math.max(0,x)),cam=(a,b,e)=>a.map((v,i)=>v+(b[i]-v)*e);
const ANIME={knocks:[.22,.62],creak:.95,open:1.45,end:12.35};
const CUTS=[
 // 문이 울리고 열린다. 안쪽은 망령이 떠도는 폐허
 [0,2.75,(t,u)=>{const kn=ANIME.knocks.map((a,i)=>hit(t,a,9)*Math.cos((t-a)*58)*(i?1.5:1)),leak=.30*hit(t,.22,3)+.55*hit(t,.62,3)+.15*soft(t,.62,.7)+.75*soft(t,.95,1.45),o=t<1.45?.035*soft(t,.95,1.2):.035+.965*out(t,1.45,2.75,2.4);
  return {cam:[mix(560,520,lin(t,1.4,2.75)),mix(330,300,lin(t,1.4,2.75)),mix(1100,900,out(t,1.4,2.75)),0],move:[0,0,.10*hit(t,1.5,3),1],door:[t<2.6?1:0,o,leak,kn[0]+kn[1]],fx:[.35,0,0,0],look:[.9,0,0,.5*hit(t,1.47,9)],wipe:[0,0,.7*soft(t,1.5,2),.55]};}],
 // 망령
 [2.75,4.40,(t,u)=>({cam:cam([455,212,690,-.05],[400,196,590,-.02],ease(0,1,u)),move:[mix(-60,60,u),-14*u,.05*hit(t,0,6),1],fx:[.45,0,0,.85*hit(t,0,14)],look:[1,0,0,0],wipe:[0,0,1,.42]})],
 // 지팡이를 쥔 손 → 지팡이를 따라 끝까지
 [4.40,6.45,(t,u)=>{const w=soft(t,1.05,1.42),q=out(t,1.42,2.05);return {cam:[mix(mix(520,500,u),270,w),mix(mix(430,415,u),170,w),mix(mix(500,450,u),520,w)-30*q,mix(-.12,.03,w)],move:[mix(26,-10,u),6,.05*hit(t,0,7)+.30*Math.sin(Math.PI*w)*(w>0&&w<1?1:0)+.10*hit(t,1.42,6),.62*(1-soft(t,1.1,1.5))],fx:[.25+.3*soft(t,.6,1.1)+1.1*soft(t,1.36,1.5),t>1.42?1:0,.55*hit(t,1.42,3.5),.9*hit(t,0,16)],look:[1,0,0,.55*hit(t,1.44,10)],wipe:[0,0,1,.12]};}],
 // 뱀의 눈이 뜨이고 확 물러나며 송곳니
 [6.45,8.15,(t,u)=>{const o=out(t,.22,.42),z=out(t,.86,1.08),sh=hit(t,.88,6);return {cam:[mix(1432,1540,z)+16*sh*Math.sin(t*95),mix(mix(118,114,u),238,z)+13*sh*Math.cos(t*83),mix(mix(330,300,lin(t,0,.86)),780,z)-40*lin(t,1.0,1.7),mix(.08,-.05,z)],move:[mix(10,-46,u),0,.22*hit(t,.88,7),1-out(t,.86,1.0)],eyes:[1,0,o,.35*hit(t,.3,3)+.25*o+.9*hit(t,.88,3)],fx:[.4,0,.95*hit(t,.90,2.4),.95*hit(t,.86,17)],look:[1,0,0,.35*hit(t,.86,14)],wipe:[0,0,1,.10]};}],
 // 웃는 입
 [8.15,9.75,(t,u)=>({cam:cam([1000,520,440,.05],[980,505,380,.02],creep(0,1,u)),move:[mix(-18,18,u),0,.05*hit(t,0,8),.34],eyes:[0,0,1,0],face:[1,0,0,0],fx:[.4,0,0,.9*hit(t,0,16)],look:[1,0,0,0],wipe:[0,0,.8,.10]})],
 // 감은 눈이 번쩍
 [9.75,11.0,(t,u)=>{const o=out(t,.42,.52),sh=hit(t,.44,5);return {cam:[974+9*sh*Math.sin(t*90),424+7*sh*Math.cos(t*77),mix(470,430,lin(t,0,.42))-26*out(t,.44,1.2),mix(-.05,-.02,u)],move:[mix(12,-12,u),0,.16*hit(t,.44,6),0],face:[1-.22*soft(t,.6,1.2),0,0,0],eyes:[o,1.4*hit(t,.44,2.2)+.45*o,1,0],fx:[.4,0,.8*hit(t,.44,2.6),.9*hit(t,.42,16)],look:[mix(.42,1,o),0,0,.4*hit(t,.43,16)],wipe:[0,0,1,.08*o]};}],
 // 몰아치는 세 컷
 [11.0,11.14,(t,u)=>({cam:[430,360,560,-.15],move:[0,0,.05,0],fx:[1,1,.5,1]})],
 [11.14,11.28,(t,u)=>({cam:[1400,215,600,.12],move:[0,0,.05,0],eyes:[1,0,1,1],fx:[.4,0,.5,1],look:[1,0,0,0]})],
 [11.28,11.42,(t,u)=>({cam:[975,430,400,-.05],move:[0,0,.05,0],eyes:[1,1.2,1,0],fx:[.4,0,.5,1]})],
 // 지팡이 끝이 터진다
 [11.42,12.35,(t,u)=>{const g=lin(t,0,.52),b=Math.max(0,t-.52),inv=t>.50&&t<.60?1:0;return {cam:[mix(330,300,g)+7*g*Math.sin(t*88),mix(215,190,g)+6*g*Math.cos(t*79),mix(640,470,g*g)+260*out(b,0,.2),mix(.10,-.02,g)],move:[-30*g,0,.05+.20*g*g+.35*soft(b,0,.1),0],eyes:[1,1,1,.6],fx:[.7+1.4*g*g+9*soft(b,.05,.22),1,.35+.65*g,inv],look:[1,inv,0,t<.60?0:1.0*soft(t,.62,.74)],wipe:[0,0,1,0]};}]];
function anime(t){const c=CUTS.find(([a,b])=>t<b)||CUTS.at(-1),x=t-c[0],o=c[2](x,x/(c[1]-c[0])),z=[0,0,0,0];
 return {cam:[0,0,1],aim:[0,0,0],k:[o.cam,o.move||z,o.eyes||[1,0,1,0],o.fx||z,o.door||z,o.look||[1,0,0,0],o.wipe||[0,0,1,0],o.face||z],post:{exposure:1,bloom:.07,vignette:.42,fringe:0,flash:0,sat:1,grain:0}};}
const SHOTS={anime:{scene:'anime',at:anime,tex:['paint2','depth','door'],shutter:.45}};
