// 새로 온 입체 손님 여덟: 단홍, 바미, 솔팡우, 지눅, 미요, 차무새, 푸루, 토독. 앞은 +z, 발밑이 0. 손님 그림을 보고 만들었다.
window.moreGuests=function(tools){
'use strict';
const {C,oval,bit,limb,move,body,on,egg,eyes,cheeks,mouth,boots,strap,satchel}=tools;
const {T,TAU,mix,clamp,smooth,part,lathe,tube,rounded,surface}=window.KartShapes;
const chip=new T.SphereGeometry(1,7,5),spike=new T.ConeGeometry(1,1,5,1,true);spike.translate(0,.5,0);
// 납작한 얼굴에 붙이는 눈과 볼. gap은 가운데에서 떨어진 거리
const look=(y,z,gap,r,{color='#24130f',tall=1.3,blush=null,low=1.6,out=1.5}={})=>[-1,1].flatMap(s=>[bit([s*gap,y,z],[r*.82,r*tall,r*.42],color,{turn:[0,s*.16,0]}),bit([s*gap-r*.24,y+r*.46,z+r*.36],[r*.3,r*.3,r*.12],'#ffffff'),bit([s*gap+r*.22,y-r*.42,z+r*.36],[r*.14,r*.14,r*.1],'#ffffff'),...(blush?[bit([s*gap*out,y-r*low,z-r*.1],[r*1.15,r*.78,r*.2],blush,{turn:[0,s*.25,0]})]:[])]);
const smile=(y,z,w,dip,r=.016,color='#4a1f18')=>part(tube([[-w,y,z-.01],[-w*.4,y-dip,z],[w*.4,y-dip,z],[w,y,z-.01]],r,10,6),{color});
// 바라보는 쪽(단위 벡터)으로 세우는 각
const aim=(x,y,z)=>[Math.PI/2-Math.asin(clamp(y,-1,1)),Math.atan2(x,z),0];
const spread=(n,fn)=>{for(let i=0;i<n;i++){const y=1-(i+.5)/n*2,r=Math.sqrt(1-y*y),a=i*2.39996;fn(Math.sin(a)*r,y,Math.cos(a)*r,i);}};
// 나뭇잎 한 장: 뿌리에서 +y로 뻗고 +z로 볼록하다
const leaf=(w,l,bend=.2,n=6)=>surface(4,n,(u,v)=>{const s=u*2-1,k=w*Math.sin(Math.PI*Math.min(1,v*.94+.06))**.8*(1-v*.25);return [s*k,l*v,bend*Math.sin(v*2.6)*l-.12*s*s*k];});
return {
  // 단홍: 단풍잎 얼굴, 크림색 앞치마, 남색 책
  danhong(){
    const P=[[0,1.3],[-.13,1.02],[-.24,.82],[-.5,.86],[-.42,.62],[-.38,.4],[-.62,.5],[-1.08,.62],[-1.0,.42],[-1.02,.18],[-.78,.02],[-.7,-.1],[-.9,-.32],[-.62,-.38],[-.3,-.42],[0,-.44]],ring=[...P,...P.slice(1,-1).reverse().map(([x,y])=>[-x,y])],n=ring.length,D=.27,
      edge=u=>{const f=(u%1)*n,i=Math.floor(f)%n,t=f-Math.floor(f),a=ring[i],b=ring[(i+1)%n];return [mix(a[0],b[0],t),mix(a[1],b[1],t)];};
    const vein=(x,y)=>{let k=9;for(const [a,b] of [[0,1.22],[-1,.55],[1,.55],[-.82,-.28],[.82,-.28],[-.45,.8],[.45,.8]]){const l=a*a+(b+.2)**2,t=clamp((x*a+(y+.2)*(b+.2))/l);k=Math.min(k,Math.hypot(x-a*t,y+.2-(b+.2)*t)/(1.1-t*.7));}return k;};
    const g=surface(n*2,14,(u,v)=>{const e=edge(u),r=Math.sin(v*Math.PI),z=D*Math.cos(v*Math.PI);return [e[0]*r**.62,e[1]*r**.62,Math.sign(z)*Math.abs(z)**.8*D**.2];});
    const b=move([part(g,{color:'#e3322a',paint:(c,x,y,z)=>{const d=Math.hypot(x,y);c.lerp(C('#ff5a35'),smooth(.35,1.1,y)*.45);if(z>-.02){const k=vein(x,y);if(k<.045&&Math.hypot(x,y+.1)>.46)c.lerp(C('#ff9a5c'),.8);}c.multiplyScalar(.74+.3*smooth(-.03,.12,Math.abs(z)));if(d<.4&&z>0)c.lerp(C('#ea3f30'),.5);}}),...look(.06,D+.015,.2,.075,{blush:'#ff8a4a'}),smile(-.05,D+.02,.075,.04)],[0,1.42,0],[-.05,0,.03]);
    const skirt=t=>[mix(.5,.36,t)*(1-.25*Math.max(0,.1-t)/.1),.26+t*.72];
    b.push(body(skirt,'#fbeed8',{rows:10,paint:(c,x,y,z)=>c.multiplyScalar(.88+.14*smooth(.26,.9,y)+.04*Math.sin(Math.atan2(x,z)*14))}),strap(skirt,.86,'#c87a3f',.032),part(rounded(.24,.2,.03,.03,2),{at:[-.03,.6,.47],turn:[-.16,0,0],color:'#f3ddbc'}));
    for(const s of [-1,1])b.push(bit([-.3+s*.07,.89,.37],[.075,.05,.03],'#c87a3f',{turn:[0,-.5,s*.5]}),bit([-.3+s*.05,.74,.42],[.028,.12,.02],'#c87a3f',{turn:[0,-.5,s*.2]}));
    b.push(oval([-.55,.86,.16],[.14,.17,.14],'#d92a26',{fine:false}),oval([.56,.82,.34],[.13,.13,.12],'#d92a26',{fine:false}));
    b.push(...move([part(rounded(.42,.52,.13,.05,2),{color:'#3a4a78'}),part(rounded(.435,.09,.135,.02,1),{at:[0,.08,0],color:'#fff1d8'}),part(rounded(.03,.46,.1,.01,1),{at:[.2,0,0],color:'#fff6e2'})],[.42,.98,.44],[0,.25,-.2]));
    b.push(...boots(.2,'#a86336',[.17,.13,.22],.05,'#6a3a1f'));return {solid:b,hand:[-.62,.98,.28]};
  },
  // 바미: 벌어진 밤송이 속의 밤톨, 옆에 찬 렌치
  bami(){
    const O=new T.Vector3(-.1,.66,.75).normalize(),B=[0,.9,-.04],R=.76,b=[oval(B,R*.97,'#6d6a22',{paint:(c,x,y,z)=>{c.multiplyScalar(.75+.3*clamp(y/1.6));if((x-B[0])*O.x+(y-B[1])*O.y+(z-B[2])*O.z>R*.45)c.set('#e8c48c');}})];
    spread(330,(x,y,z,i)=>{const open=x*O.x+y*O.y+z*O.z;if(open>.56||y<-.8)return;const tip=new T.Color('#e0a52e').lerp(C('#8f9a34'),(i*7%10)/12),k=.92+.3*((i*13%10)/10);b.push(part(spike,{at:[B[0]+x*R*.93,B[1]+y*R*.93,B[2]+z*R*.93],turn:aim(x+Math.sin(i)*.16,y+.05,z+Math.cos(i)*.16),size:[.06,.27*k,.06],color:tip,paint:(c,px,py,pz)=>{const d=Math.hypot(px-B[0],py-B[1],pz-B[2]);c.multiplyScalar(.6+.5*smooth(R*.93,R*1.2,d));}}));});
    // 등 뒤로 솟은 껍질
    b.push(...move([oval([0,0,0],[.44,.7,.2],'#f0d6aa',{paint:(c,x,y,z)=>{if(z<.02)c.set('#8b8a2c');c.multiplyScalar(.9+.1*smooth(-.6,.5,y));}}),...Array.from({length:52},(_,i)=>{const a=i*2.39996,k=Math.sqrt((i+.5)/52),x=Math.sin(a)*k,y=Math.cos(a)*k,z=-Math.sqrt(Math.max(0,1-k*k));return part(spike,{at:[x*.42,y*.67,z*.18],turn:aim(x*.8,y*.6+.1,z*.8-.1),size:[.055,.27,.055],color:i%3?'#dfa52f':'#97a03a'});})],[.4,1.62,-.42],[-.12,.35,-.3]));
    const ring=new T.TorusGeometry(R*.83,.05,8,34);b.push(part(ring,{at:[B[0]+O.x*R*.56,B[1]+O.y*R*.56,B[2]+O.z*R*.56],turn:[-Math.asin(O.y),Math.atan2(O.x,O.z),0],color:'#fbe9c9'}));
    const N=t=>{const a=Math.PI*(1-t),s=Math.sin(a),y=-Math.cos(Math.PI*t);return [.6*s**.9*(1-.1*y)+(t>.93?0:0),.52*y+(t>.8?.3*((t-.8)/.2)**2:0)];},h=[body(N,'#b5301a',{rows:28,paint:(c,x,y,z)=>{const a=Math.atan2(x,z);c.multiplyScalar(.92+.13*Math.sin(a*15+Math.sin(y*5)));c.lerp(C('#e0552a'),smooth(.1,.5,y)*.35);if(y>.68)c.lerp(C('#f2c48c'),.9);if(y<-.24)c.lerp(C('#e6b06a'),smooth(-.24,-.36,y));}}),oval([-.24,.32,.42],[.1,.06,.04],'#ff9a78',{turn:[-.5,-.5,.6]}),...eyes(N,.52,.4,.1),...cheeks(N,.42,.62,.11,'#ff7a5c'),mouth(N,[[-.07,.41],[.07,.41]],.018)];
    b.push(...move(h,[-.04,1.32,.18],[-.12,-.05,0]));
    // 렌치와 끈
    b.push(limb([[.12,.62,.72],[.42,.66,.66],[.66,.78,.42]],.05,'#a5492a',8),bit([.4,.66,.71],[.06,.06,.035],'#ffc64a'),...move([part(rounded(.09,.42,.07,.03,2),{color:'#3a4a78'}),part(rounded(.08,.2,.06,.02,1),{at:[0,.28,0],color:'#dfe5ea'}),part(new T.TorusGeometry(.1,.042,7,14,4.6),{at:[0,.45,0],turn:[0,0,-.75],color:'#e9eef2'})],[.52,.78,.72],[0,.4,-.35]));
    b.push(...boots(.22,'#8a4526',[.18,.17,.25],.16,'#54290f'));return {solid:b,hand:[-.74,.98,.34]};
  },
  // 솔팡우: 솔방울 투구, 풀색 망토, 나무 칼과 방패
  solpangu(){
    const cone=y=>mix(.66,.1,smooth(.95,2.3,y)*.55+(y-.95)/1.35*.45),b=[part(lathe([[.5,.9],[.58,1.05],[.52,1.4],[.36,1.85],[.12,2.2],[0,2.25]],18),{color:'#7a4422'})];
    const flake=surface(4,4,(u,v)=>{const s=u*2-1,w=[.62,.98,1,.66,.02][Math.round(v*4)],b=1-s*s*.75;return [s*w,.62-v*1.5,(.18+.62*Math.sin(Math.min(1,v*1.15)*2.5))*b+v*.18];});
    const scale=(x,y,z,k,up,shade)=>part(flake,{at:[x,y,z],turn:[up,Math.atan2(x,z),0],size:[.2*k,.2*k,.17*k],color:'#b9682c',paint:(c,px,py,pz)=>{const t=(py-y)/(.2*k);c.multiplyScalar(mix(1.12,.5,smooth(-.1,.62,t))*shade);c.lerp(C('#f0b264'),smooth(.0,-.75,t)*.6);}});
    for(let r=0;r<8;r++){const y=1.04+r*.165,R=cone(y)*.93,n=Math.max(4,Math.round(TAU*R/.33));for(let i=0;i<n;i++){const a=(i+(r%2)*.5)/n*TAU,wrap=Math.abs(Math.atan2(Math.sin(a),Math.cos(a)));if(y<1.36&&wrap<.66)continue;b.push(scale(Math.sin(a)*R,y,Math.cos(a)*R,mix(1.16,.8,r/7),-.12,.94+.1*((i*5+r*3)%3)));}}
    b.push(part(new T.ConeGeometry(.15,.34,7),{at:[0,2.34,0],color:'#d98f48'}));
    b.push(oval([0,1.17,.36],[.37,.3,.24],'#f6c690'),...look(1.2,.585,.14,.068,{blush:'#f09a6a'}),smile(1.065,.6,.05,-.02));
    const T1=t=>[mix(.4,.3,t),.3+t*.62];b.push(body(T1,'#8a4e26',{rows:6}));for(let r=0;r<3;r++)for(let i=0;i<7;i++){const a=(i+(r%2)*.5)/7*TAU,y=.42+r*.18;b.push(scale(Math.sin(a)*.37,y+.03,Math.cos(a)*.37,.92,0,.95));}b.push(strap(T1,.42,'#5a2f1a',.035),part(rounded(.13,.11,.05,.02,1),{at:[0,.56,.47],color:'#e0a63a'}));
    // 망토
    b.push(part(surface(14,8,(u,v)=>{const a=mix(.95,TAU-.95,u),r=.45+v*.3+.03*Math.sin(u*26)*v;return [Math.sin(a)*r,.98-v*.76,Math.cos(a)*r*.95];}),{color:'#71813a',paint:(c,x,y,z)=>c.multiplyScalar(.8+.22*Math.sin(Math.atan2(x,z)*11)+.1*y)}),part(new T.TorusGeometry(.4,.09,8,26),{at:[0,.94,.02],turn:[Math.PI/2+.1,0,0],color:'#8fa348'}),bit([0,.92,.46],[.06,.06,.04],'#ffc64a'));
    for(const s of [-1,1])b.push(limb([[s*.4,.84,.1],[s*.56,.66,.2],[s*.6,.52,.3]],.085,'#8a4e26',6),bit([s*.6,.5,.33],[.09,.09,.09],'#6a3a1f'));
    b.push(...move([part(rounded(.1,.46,.05,.02,1),{at:[0,-.28,0],color:'#eab26a'}),part(rounded(.24,.06,.08,.02,1),{color:'#b56a34'}),part(rounded(.06,.14,.06,.02,1),{at:[0,.09,0],color:'#8a4a26'})],[-.62,.5,.4],[-.35,0,-.2]));
    b.push(part(new T.CylinderGeometry(.3,.27,.09,6),{at:[.6,.62,.42],turn:[Math.PI/2,0,.45],size:[1,1,1.22],color:'#b0602c'}),part(new T.TorusGeometry(.28,.03,5,6),{at:[.62,.62,.46],turn:[0,.45,Math.PI/6],size:[1,1.22,1],color:'#d98a45'}),bit([.64,.62,.5],[.055,.055,.035],'#ffd45a'));
    b.push(...boots(.17,'#6d3b20',[.15,.15,.19],.05,'#4a2413'));return {solid:b,hand:[-.6,.52,.36]};
  },
  // 지눅: 머리에 수건을 얹고 눌러앉은 진흙
  jinuk(){
    const B=t=>{const q=1-t;return [mix(.0,1.18,q**.62)*(t<.05?.92:1)-.22*Math.sin(q*Math.PI)*q*.6,.92*(1-q**2.3)];},b=[body(B,'#8f7078',{rows:20,paint:(c,x,y,z)=>{c.multiplyScalar(.74+.34*smooth(0,.85,y));c.lerp(C('#b79aa0'),smooth(.55,.9,y)*.5);}})];
    for(const [x,z,r,h] of [[-1.0,.25,.34,.2],[1.02,.2,.36,.22],[-.7,-.6,.42,.3],[.72,-.62,.44,.3],[-.86,.62,.26,.14],[.88,.6,.26,.15],[0,.95,.4,.12]])b.push(oval([x,h*.55,z],[r,h,r*.9],'#86686f',{fine:false}));
    for(const s of [-1,1]){b.push(oval([s*.52,.22,1.0],[.3,.2,.24],'#977a81',{fine:false}));for(const k of [-1,0,1])b.push(bit([s*.52+k*.15,.13,1.18],[.1,.12,.11],'#a68a90'));b.push(mouth(B,[[s*.17,.395],[s*.35,.388],[s*.53,.35]],.03,'#2e1a1e'));const p=on(B,.35,s*.36,.0);b.push(bit(p.at,[.075,.05,.03],'#2e1a1e',{turn:p.turn}));const q=on(B,.28,s*.62,-.01);b.push(bit(q.at,[.13,.07,.03],'#d08f92',{turn:q.turn}));}
    {const p=on(B,.27,0,-.01),q=on(B,.252,0,.015);b.push(bit(p.at,[.21,.085,.05],'#4a1c1e',{turn:p.turn}),bit(q.at,[.11,.035,.035],'#e88a80',{turn:q.turn}));const l=on(B,.75,-.7,-.02);b.push(bit(l.at,[.13,.06,.03],'#e3d0d3',{turn:l.turn}));}
    b.push(...move([part(rounded(.56,.2,.44,.08,3),{color:'#fff4e0',paint:(c,x,y,z)=>c.multiplyScalar(.94+.05*Math.sin(x*42)*Math.sin(z*42))}),part(rounded(.58,.05,.46,.02,1),{at:[0,-.02,0],color:'#c9453c'})],[.02,1.0,.06],[.08,.1,.05]));return {solid:b,low:true};
  },
  // 미요: 겹겹이 물결치는 미역, 그 틈으로 얼굴을 내민다
  miyo(){
    const b=[],frill=(W,H,z,n,ph,wave,c1,c2)=>{const top=u=>{const q=u*2-1;return H*Math.max(.05,1-q*q)**.42*(1+.1*Math.sin(u*n+ph));},Z=(u,v)=>z-Math.sign(z||1)*.42*(u*2-1)**2*W+wave*Math.sin(u*n+ph+.9)*(.25+.75*v);
      b.push(part(surface(38,5,(u,v)=>[(u*2-1)*W*(1+.05*v),top(u)*v,Z(u,v)-.3*v*Math.sign(z||1)]),{color:c1,paint:(c,x,y)=>{const u=clamp(x/W/2+.5),v=clamp(y/top(u));c.lerp(C(c2),.5+.5*Math.sin(u*n+ph+.9));c.multiplyScalar(.5+.6*v);}}),part(tube(Array.from({length:39},(_,i)=>{const u=i/38;return [(u*2-1)*W*1.05,top(u),Z(u,1)-.3*Math.sign(z||1)];}),.042,60,6),{color:'#ffd24a'}));};
    frill(1.1,1.34,.2,17,.6,.1,'#6b7a1a','#a3ad30');frill(1.18,.98,.52,20,2.2,.1,'#75841d','#b0ba38');frill(1.0,.6,.84,17,.2,.1,'#7f8f22','#bcc642');frill(1.1,.95,-.42,19,1.2,.1,'#6b7a1a','#a3ad30');
    b.push(oval([0,.26,-.08],[.9,.4,.36],'#4d5516'),oval([0,.3,.94],[.32,.28,.2],'#d5d560'),...look(.33,1.13,.13,.055,{blush:'#e8b04a',low:1.5}),smile(.235,1.135,.05,.035,.014));for(const s of [-1,1])b.push(oval([s*.24,.08,1.12],[.12,.08,.11],'#c6c74e',{fine:false}));return {solid:b,low:true};
  },
  // 차무새: 갈색 모자 같은 머리, 청회색 스카프를 맨 참새
  chamusae(){
    const B=egg(.56,.56,.16),H=egg(.46,.4,.02),b=move([body(B,'#f8e4cc',{paint:(c,x,y,z)=>{c.multiplyScalar(.92+.08*Math.sin(y*26+Math.sin(Math.atan2(x,z)*9)*1.6));if(z<-.12)c.lerp(C('#8a4e2c'),smooth(-.1,-.3,z));}})],[0,.86,0]);
    const h=[body(H,'#fdecd8',{paint:(c,x,y,z)=>{if(y>.06-(z<0?.4:0))c.lerp(C('#8e4b28'),smooth(.03-(z<0?.4:0),.12-(z<0?.4:0),y));if(y>.2)c.lerp(C('#a9623a'),smooth(.2,.4,y)*.6);}}),...[-1,1].map(s=>{const p=on(H,.36,s*.92,-.01);return bit(p.at,[.085,.085,.03],'#4a2a1e',{turn:p.turn});}),...[[.3,.13,.11],[.2,.1,.08]].map(([t,w,h])=>{const p=on(H,t,0,-.012);return bit(p.at,[w,h,.035],'#3f2219',{turn:p.turn});}),...eyes(H,.56,.42,.075,{color:'#1d100c',tall:1.1}),part(new T.ConeGeometry(.11,.24,8),{at:[0,.0,.52],turn:[Math.PI/2+.12,0,0],size:[1.15,1,.8],color:'#4a3732',paint:(c,x,y,z)=>c.lerp(C('#8a7268'),smooth(.0,.09,y))})];
    b.push(...move(h,[0,1.56,.05],[0,.12,-.08]));
    b.push(part(new T.TorusGeometry(.4,.085,9,28),{at:[0,1.24,.03],turn:[Math.PI/2+.12,0,0],color:'#54807e',paint:(c,x,y,z)=>c.multiplyScalar(.86+.18*Math.sin(Math.atan2(x,z)*10))}),bit([.26,1.2,.36],[.075,.075,.06],'#4a7371'));for(const z of [2.75,1.75])b.push(part(leaf(.11,.34,.1,3),{at:[.27,1.2,.4],turn:[0,.5,-z],color:'#6a9694'}));
    for(const s of [-1,1]){b.push(oval([s*.5,.86,-.06],[.13,.42,.33],'#8e4b28',{turn:[.38,s*.12,s*.16],paint:(c,x,y,z)=>{c.multiplyScalar(.86+.18*Math.sin(y*26+z*14));const k=y+z*.45;if(Math.abs(k-.86)<.04||Math.abs(k-.66)<.035)c.lerp(C('#fbe3c4'),.9);if(k<.52)c.lerp(C('#4a2a1e'),.7);}}));b.push(limb([[s*.17,.34,.04],[s*.18,.06,.06]],.032,'#c98a62',3));for(const k of [-1,0,1])b.push(limb([[s*.18,.05,.06],[s*.18+k*.1,.03,.22]],.026,'#c98a62',2));}
    b.push(part(leaf(.17,.62,.02,3),{at:[0,.64,-.44],turn:[-2.05,0,0],color:'#5f3420'}));return {solid:b,hand:[-.6,.98,.2]};
  },
  // 푸루: 고개 숙인 보리 이삭, 잎 머리, 붉은 스카프
  puru(){
    const B=t=>{const [r,y]=egg(.5,.5,.18,2.2)(t);return [r,y];},H=egg(.42,.38,.06,2.2),b=[...move([body(B,'#b27a45',{paint:(c,x,y,z)=>c.multiplyScalar(.84+.2*smooth(-.4,.4,y))})],[0,.68,0]),...move([body(H,'#f0b278'),...eyes(H,.52,.42,.072),...cheeks(H,.42,.66,.07,'#f59468'),mouth(H,[[-.1,.42],[0,.385],[.1,.42]],.015)],[0,1.38,.03])];
    for(let i=0;i<9;i++){const a=mix(.72,TAU-.72,i/8);b.push(part(leaf(.3,.98,.16),{at:[Math.sin(a)*.05,1.8,Math.cos(a)*.05],turn:[-(Math.PI/2+.62+(i%2)*.2),a+Math.PI,0],color:i%2?'#6f9428':'#8fb336',paint:(c,x,y,z)=>c.multiplyScalar(.78+.3*smooth(.9,1.75,y))}));}
    b.push(part(leaf(.24,.62,.18),{at:[.14,1.8,-.02],turn:[-(Math.PI/2+.16),Math.PI-.55,0],color:'#a8c844'}),part(leaf(.2,.5,.16),{at:[.02,1.8,-.02],turn:[-(Math.PI/2+.2),Math.PI+.75,0],color:'#9abc3c'}),part(leaf(.12,.3,.1),{at:[.12,1.74,0],turn:[.15,.4,-.2],color:'#a9c54a'}));
    const path=[[.12,1.72,0],[.34,1.98,-.02],[.42,2.28,0],[.22,2.52,.04],[-.12,2.56,.1],[-.5,2.36,.16],[-.76,2.04,.2]],cv=new T.CatmullRomCurve3(path.map(p=>new T.Vector3(...p)));b.push(limb(path.slice(0,5),.045,'#8fae3a',14));
    for(let i=0;i<13;i++){const p=cv.getPoint(.46+i/12*.52),d=cv.getTangent(.46+i/12*.52),ang=Math.atan2(d.x,d.y);for(const s of [-1,0,1]){const k=1-.3*(i/12);b.push(part(chip,{at:[p.x+Math.cos(ang)*s*.105*k,p.y-Math.sin(ang)*s*.105*k,p.z+(s?0:.07)],turn:[0,0,-ang-s*.42],size:[.062*k,.15*k,.062*k],color:i%2?'#f6cf74':'#ffe39a'}));}for(const s of [-1,1])b.push(part(spike,{at:[p.x+Math.cos(ang)*s*.12,p.y-Math.sin(ang)*s*.12,p.z],turn:[0,0,-ang-s*.55],size:[.014,.32,.014],color:'#ffe9ac'}));}
    b.push(part(new T.TorusGeometry(.35,.085,9,28),{at:[0,1.05,.02],turn:[Math.PI/2+.12,0,0],color:'#d93f2c',paint:(c,x,y,z)=>c.multiplyScalar(.88+.16*Math.sin(Math.atan2(x,z)*9))}),bit([-.02,.99,.4],[.075,.07,.055],'#c0341f'));for(const s of [-1,1])b.push(part(leaf(.12,.36,.1,3),{at:[-.02,.99,.47],turn:[.16,0,Math.PI+s*.42],color:'#e14a34'}));
    for(const s of [-1,1])b.push(limb([[s*.42,.86,.06],[s*.54,.68,.14],[s*.55,.56,.2]],.085,'#e0a468',5));b.push(...boots(.19,'#8a5230',[.16,.13,.2],.05,'#5a321c'));return {solid:b,hand:[-.56,.56,.24]};
  },
  // 토독: 노란 어깨 망토를 두른 개구리
  todok(){
    const H=t=>{const [r,y]=egg(.62,.42,.1,2.2)(t);return [r,y];},g='#8fb32c',spot=(c,x,y,z)=>{const a=Math.atan2(x,z);for(const [p,q,r] of [[0,.36,.1],[-1.25,.12,.11],[1.25,.1,.11],[-1.7,-.12,.12],[1.75,-.1,.13],[2.6,.15,.16],[-2.6,.1,.16]])if(Math.hypot((a-p)*.5,y-q)<r)c.lerp(C('#5f8a26'),.75);};
    const h=[body(H,g,{seg:40,paint:(c,x,y,z)=>{spot(c,x,y,z);if(z>0&&y<-.06)c.lerp(C('#f0f0a8'),smooth(-.04,-.14,y));}}),mouth(H,[[-.62,.505],[-.35,.435],[0,.415],[.35,.435],[.62,.505]],.02,'#3a4a12')];
    for(const s of [-1,1]){h.push(oval([s*.33,.4,.12],[.23,.24,.2],g),oval([s*.33,.42,.27],[.165,.175,.08],'#f7b53a',{fine:false}),bit([s*.33,.42,.335],[.105,.135,.045],'#24130f'),bit([s*.33-.035,.475,.372],[.038,.04,.014],'#ffffff'),bit([s*.08,.1,.6],[.022,.016,.014],'#3a4a12'));}
    const b=move(h,[0,1.62,.04],[-.06,0,0]),B=egg(.36,.42,-.05);b.push(...move([body(B,g,{paint:(c,x,y,z)=>{spot(c,x,y,z);if(z>.1&&Math.abs(x)<.25)c.lerp(C('#eef0a0'),.95);}})],[0,.86,0]));
    // 어깨 망토
    b.push(part(surface(40,7,(u,v)=>{const a=u*TAU,r=mix(.3,.66,v)*(1+.05*Math.sin(a*9)*v);return [Math.sin(a)*r,1.27-v*.42-.05*Math.cos(a*4)*v,Math.cos(a)*r*.86];}),{color:'#eba62c',paint:(c,x,y,z)=>c.multiplyScalar(.82+.2*Math.sin(Math.atan2(x,z)*9+1))}),part(new T.TorusGeometry(.31,.07,8,26),{at:[0,1.27,.02],turn:[Math.PI/2,0,0],color:'#f2b440'}),part(new T.CylinderGeometry(.09,.09,.05,14),{at:[0,1.18,.42],turn:[Math.PI/2-.3,0,0],color:'#a5522a'}));
    b.push(limb([[-.12,1.06,.42],[.1,.86,.42],[.34,.7,.34]],.036,'#8a431f',6),...satchel([.4,.6,.34],[0,.45,0],.72,'#8a431f'));
    for(const s of [-1,1]){b.push(limb([[s*.36,1.0,.08],[s*.56,.8,.14],[s*.58,.6,.22]],.075,g,6),bit([s*.58,.56,.25],[.1,.09,.09],g));b.push(limb([[s*.2,.62,0],[s*.46,.44,.12],[s*.3,.24,-.02],[s*.32,.07,.06]],.085,g,9));for(const k of [-1,0,1])b.push(limb([[s*.32,.05,.05],[s*.34+k*.16,.045,.34]],.045,g,3),bit([s*.34+k*.165,.05,.36],[.07,.05,.07],'#b2d048'));}
    return {solid:b,hand:[-.58,.56,.26]};
  }
};
};
