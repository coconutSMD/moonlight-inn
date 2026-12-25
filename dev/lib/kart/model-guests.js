// 입체 손님. 모량여관 손님 그림을 보고 만들었고, 출발 신호등 위와 길가에 선다. 나머지 여덟은 model-friends.js에 있다. 앞은 +z, 발밑이 0.
window.createGuests=function(env){
'use strict';
const {T,TAU,mix,clamp,smooth,part,join,lathe,tube,rounded,surface,blob,rim}=window.KartShapes;
const skin=rim(new T.MeshStandardMaterial({vertexColors:true,roughness:.5,envMap:env,envMapIntensity:.55,side:T.DoubleSide}),'#ffffff',2.6,.22),light=new T.MeshBasicMaterial({vertexColors:true,toneMapped:false});
// lite: 길가에 여럿 세우는 손님은 덜 잘게 빚는다
let lite=false;const C=c=>new T.Color(c),balls=[new T.SphereGeometry(1,24,16),new T.SphereGeometry(1,15,10)],beads=[new T.SphereGeometry(1,12,9),new T.SphereGeometry(1,8,6)];
const oval=(at,size,color,o={})=>part((o.fine===false?beads:balls)[+lite],{at,size,color,...o}),bit=(at,size,color,o={})=>part(beads[+lite],{at,size,color,...o});
const limb=(pts,r,color,seg=10)=>part(tube(pts,r,lite?Math.ceil(seg*.7):seg,lite?6:10),{color});
// 여러 조각을 함께 옮기고 돌린다
const E=new T.Euler(),Q=new T.Quaternion(),M=new T.Matrix4(),move=(list,at=[0,0,0],turn=[0,0,0],size=1)=>{M.compose(new T.Vector3(...at),Q.setFromEuler(E.set(...turn,'YXZ')),Array.isArray(size)?new T.Vector3(...size):new T.Vector3().setScalar(size));for(const g of list)g.applyMatrix4(M);return list;};
// 돌려 깎은 몸. prof(t)는 아래(0)에서 위(1)로 가며 [반지름, 높이]. on()은 그 겉면의 한 점과 바라보는 쪽을 준다.
const body=(prof,color,{seg=36,rows=26,...o}={})=>{if(lite){seg=Math.ceil(seg*.62);rows=Math.ceil(rows*.62);}return part(lathe(Array.from({length:rows+1},(_,i)=>{const p=prof(i/rows);return [Math.max(i===0||i===rows?0:.001,p[0]),p[1]];}),seg),{color,...o});};
const on=(prof,t,turn,out=0)=>{const p=prof(t),a=prof(t-.01),b=prof(t+.01),dr=b[0]-a[0],dy=b[1]-a[1],l=Math.hypot(dr,dy)||1,nr=dy/l,ny=-dr/l,r=p[0]+nr*out;return {at:[Math.sin(turn)*r,p[1]+ny*out,Math.cos(turn)*r],turn:[-Math.asin(clamp(ny,-1,1)),turn,0]};};
const egg=(R,H,narrow=0,flat=2)=>t=>{const a=Math.PI*(1-t),c=Math.cos(a),s=Math.sin(a);return [R*Math.abs(s)**(2/flat)*(1-narrow*c),H*Math.sign(c)*Math.abs(c)**(2/flat)];};
// 눈: 까만 구슬에 흰 빛점 둘
function eyes(prof,t,gap,r,{color='#24130f',shine=true,tall=1.3}={}){
  const out=[];for(const s of [-1,1]){const p=on(prof,t,s*gap,0),q=on(prof,t,s*gap,r*.36);out.push(bit(p.at,[r*.82,r*tall,r*.42],color,{turn:p.turn}));
    if(shine){const u=[-r*.26,r*.46,0],d=[r*.24,-r*.42,0],put=(v,k)=>{const w=new T.Vector3(...v).applyEuler(new T.Euler(...q.turn,'YXZ'));out.push(bit([q.at[0]+w.x,q.at[1]+w.y,q.at[2]+w.z],[r*k,r*k,r*.12],'#ffffff',{turn:q.turn}));};put(u,.3);put(d,.14);}}
  return out;
}
const cheeks=(prof,t,gap,r,color)=>[-1,1].map(s=>{const p=on(prof,t,s*gap,-r*.1);return bit(p.at,[r*1.2,r*.8,r*.22],color,{turn:p.turn});});
// 입: 점들을 겉면 위로 이은 줄
const mouth=(prof,pts,r=.018,color='#4a1f18')=>part(tube(pts.map(([a,t])=>on(prof,t,a,.004).at),r,12,6),{color});
const boots=(gap,color,size=[.19,.15,.26],z=.06,sole=null)=>[-1,1].flatMap(s=>[oval([s*gap,size[1]*.95,z],size,color,{fine:false}),...(sole?[part(rounded(size[0]*2.05,.07,size[2]*2.1,.03,2),{at:[s*gap,.035,z],color:sole})]:[])]);
const strap=(prof,t,color,w=.05,tilt=0,turn=0,squash=1)=>{const [r,y]=prof(t);return part(new T.TorusGeometry(r*1.015,w,8,40),{at:[0,y,0],turn:[Math.PI/2+tilt,turn,0],size:[1,1,squash],color});};
const satchel=(at,turn,k=1,color='#a8572a')=>move([part(rounded(.42,.34,.2,.07,3),{color}),part(rounded(.44,.2,.22,.07,3),{at:[0,.1,.01],color:'#8a431f'}),bit([0,.01,.125],[.045,.045,.03],'#ffd45a')],at,turn,k);

const kinds={
  // 은행: 노란 알 머리, 청록 두루마기, 흰 목도리, 초롱
  ginkgo(){
    const H=egg(.47,.6,.2),head=[body(H,'#ffc21f',{paint:(c,x,y,z)=>{c.lerp(C('#f29a0c'),clamp(.55-y*.9)*.55);c.lerp(C('#ffe98a'),smooth(.1,.55,y)*.5);}}),oval([-.17,.33,.31],[.1,.055,.04],'#fffbe0',{turn:[-.75,-.5,.5]}),bit([-.29,.15,.345],[.035,.03,.02],'#fffbe0'),
      ...eyes(H,.4,.36,.085),...cheeks(H,.31,.62,.1,'#f58a4a')];{const p=on(H,.3,0,.005);head.push(bit(p.at,[.045,.06,.03],'#6a1f14',{turn:p.turn}));}
    move(head,[.05,1.72,.03],[0,.08,-.2]);
    const coat=t=>[mix(.5,.25,t**.75)+(t<.08?-.06*(1-t/.08):0),.3+t*.86],b=[...head,body(coat,'#2c666a',{paint:(c,x,y,z)=>{c.multiplyScalar(.82+.26*smooth(.3,1.1,y));if(Math.abs(x)<.025&&z>0)c.multiplyScalar(.55);}}),
      strap(coat,.02,'#1f484c',.035),strap(coat,.46,'#9a5a30',.05),bit([0,.7,.43],[.075,.06,.05],'#7a4220')];
    for(const s of [-1,1])b.push(limb([[s*.02,.69,.45],[s*.05,.58,.49],[s*.07,.47,.52]],.026,'#7a4220',6));
    for(const y of [.86,.99]){for(const s of [-1,1])b.push(limb([[s*.03,y,.385-(y-.86)*.25],[s*.13,y+.01,.355-(y-.86)*.25]],.02,'#ffc64a',4));b.push(bit([0,y,.4-(y-.86)*.25],[.035,.035,.03],'#ffe08a'));}
    {const p=on(coat,.22,-.55,.005);b.push(part(rounded(.17,.17,.03,.02,2),{at:p.at,turn:[p.turn[0],p.turn[1],.78],color:'#e9a13a'}));}
    // 목도리: 두툼한 고리와 어깨 뒤로 넘긴 자락
    b.push(part(new T.TorusGeometry(.27,.115,12,30),{at:[0,1.2,.02],turn:[Math.PI/2-.12,0,0],size:[1.12,1,.95],color:'#f7ead6',paint:(c,x,y,z)=>c.multiplyScalar(.88+.14*Math.sin(Math.atan2(x,z)*9+y*12))}),oval([-.33,1.08,.1],[.22,.15,.2],'#f7ead6',{turn:[0,0,.6]}),oval([-.44,.93,-.02],[.13,.2,.13],'#efdcc2',{turn:[0,0,-.35]}));
    b.push(limb([[-.27,1.05,.02],[-.45,.85,.06],[-.5,.66,.14]],.115,'#2c666a'),oval([-.5,.55,.17],[.095,.1,.095],'#eeb07e',{fine:false}),strap(()=>[.105,0],0,'#1f484c',.022));
    b.push(limb([[.27,1.05,.05],[.44,1.0,.16],[.55,1.08,.27]],.112,'#2c666a'),oval([.59,1.13,.33],[.095,.095,.095],'#eeb07e',{fine:false}));
    for(const s of [-1,1])b.push(limb([[s*.17,.36,0],[s*.18,.2,.01]],.12,'#24474a',4));b.push(...boots(.19,'#b06a38',[.17,.16,.24],.07,'#6a3a1f'));
    // 초롱은 손에 매달려 흔들리게 따로 둔다
    const f=[part(new T.TorusGeometry(.085,.016,8,20),{at:[0,-.09,0],color:'#5a3320'}),part(new T.ConeGeometry(.17,.1,4),{at:[0,-.2,0],turn:[0,Math.PI/4,0],color:'#6b3b22'}),part(rounded(.27,.05,.27,.02,2),{at:[0,-.26,0],color:'#5a3320'}),part(rounded(.29,.06,.29,.02,2),{at:[0,-.6,0],color:'#5a3320'})];for(const x of [-1,1])for(const z of [-1,1])f.push(part(rounded(.035,.32,.035,.01,1),{at:[x*.112,-.43,z*.112],color:'#6b3b22'}));
    const g=[part(rounded(.2,.3,.2,.05,3),{at:[0,-.43,0],color:'#ffb93a',paint:(c,x,y)=>c.lerp(C('#fff6c4'),clamp(1-Math.abs(y+.43)*5))})];for(let i=0;i<4;i++)g.push(part(rounded(.1,.1,.02,.01,1),{at:[Math.sin(i*TAU/4)*.105,-.43,Math.cos(i*TAU/4)*.105],turn:[0,i*TAU/4,Math.PI/4],color:'#ffffff'}));
    return {solid:b,hang:{at:[.6,1.1,.36],solid:f,glow:g}};
  },
  // 도토리: 겹겹이 쌓인 깍정이 모자와 붉은 가방끈
  acorn(){
    const B=egg(.78,.66,.1,2.3),b=[body(B,'#b0703f',{seg:48,paint:(c,x,y,z)=>{const a=Math.atan2(x,z);c.multiplyScalar(.9+.13*Math.sin(a*17+Math.sin(y*6)*1.2)*smooth(-.7,0,y));c.lerp(C('#6e3d22'),clamp(-.1-y)*.9);}}),...eyes(B,.6,.36,.13,{tall:1.35}),mouth(B,[[-.09,.485],[.09,.485]],.02)];
    b.push(strap(t=>[.79,-.12],0,'#a8382c',.05,.38,.42),part(rounded(.2,.17,.06,.03,2),{at:[-.12,-.16,.8],turn:[.1,-.1,-.3],color:'#ffc64a'}),part(rounded(.11,.08,.08,.02,1),{at:[-.12,-.16,.81],turn:[.1,-.1,-.3],color:'#a8382c'}));
    move(b,[0,.8,0]);b.push(...satchel([.66,.62,.42],[0,.95,0],1.05,'#b8432f'),part(rounded(.13,.2,.04,.02,1),{at:[.6,.88,.45],turn:[0,.9,.12],color:'#6f9a3f'}),part(rounded(.16,.16,.02,.01,1),{at:[.7,.88,.36],turn:[0,.9,-.15],color:'#fff6e2'}));
    const hat=[];[[.98,0,.2],[.79,.2,.2],[.5,.38,.17]].forEach(([r,y,h],i)=>hat.push(part(lathe([[0,-.05],[r*.8,-.05],[r*.97,0],[r,h*.35],[r*.94,h*.75],[r*.7,h*1.15],[0,h*1.35]],40),{at:[0,y,0],color:['#6f5a4b','#7d6756','#8b7462'][i],paint:(c,x,yy,z)=>{const a=Math.atan2(x,z),d=Math.hypot(x,z)/r;c.multiplyScalar(.86+.2*Math.abs(Math.sin(a*(15-i*3)+d*4)));const m=Math.sin(a*2+i*2.1)*Math.sin(a*3+i);if(m>.55&&d<.92)c.lerp(C('#7fa83c'),.85);}})));
    hat.push(limb([[0,.55,0],[.02,.75,0],[.12,.92,0],[.27,1.0,0]],.09,'#6b5142'),oval([.29,1.0,0],[.1,.11,.11],'#8b7462',{fine:false}));move(hat,[0,1.2,-.02],[-.09,0,.05]);b.push(...hat,...boots(.3,'#8a5230',[.23,.15,.26],.14));return {solid:b};
  },
  hamster(){
    const H=egg(.62,.5,-.12,2.25),h=[body(H,'#ffb14e',{seg:40,paint:(c,x,y,z)=>{if(z>-.1)c.lerp(C('#fff3df'),smooth(.02,-.12,y-.16*Math.abs(x)+.02));if(Math.abs(x)<.12-Math.abs(y-.36)*.6&&z>0&&y>.2)c.lerp(C('#fff3df'),.95);c.lerp(C('#e98a2e'),smooth(.4,.62,Math.abs(x))*.45*(y>-.1?1:0));}}),...eyes(H,.55,.42,.135,{color:'#3a1a10',tall:1.12}),mouth(H,[[-.17,.36],[-.09,.335],[0,.37],[.09,.335],[.17,.36]],.016),...cheeks(H,.4,.75,.1,'#ffa38a')];
    {const p=on(H,.43,0,.02);h.push(bit(p.at,[.05,.036,.035],'#f58a86'));}
    for(const s of [-1,1]){h.push(oval([s*.5,.47,-.05],[.27,.29,.09],'#ffb14e',{turn:[0,s*.25,-s*.3]}),oval([s*.5,.46,.03],[.19,.21,.05],'#ff9c94',{turn:[0,s*.25,-s*.3]}));for(const k of [-1,1])h.push(limb([[s*.52,-.1+k*.04,.36],[s*.72,-.08+k*.09,.34]],.008,'#5a3320',3));}
    for(const x of [-.07,.01,.09])h.push(part(new T.ConeGeometry(.045,.17,8),{at:[x,.53,.02],turn:[.15,0,-x*3],color:'#f29a3a'}));move(h,[0,1.28,.02],[.03,0,.04]);
    const B=t=>egg(.38,.42,.12)(t),b=[...h,...move([body(B,'#ffb14e',{paint:(c,x,y,z)=>{if(z>.12&&Math.abs(x)<.27)c.lerp(C('#fff3df'),.95);}})],[0,.5,0])];
    b.push(part(lathe([[.16,.92],[.36,.84],[.52,.62],[.5,.6],[.3,.78],[.14,.86]],32),{color:'#7f9246',paint:(c,x,y,z)=>c.multiplyScalar(.85+.18*Math.sin(Math.atan2(x,z)*8))}),bit([0,.8,.34],[.07,.08,.04],'#ffb93a'));
    for(const s of [-1,1])b.push(oval([s*.38,.54,.2],[.09,.1,.09],'#ffd9c4',{fine:false}));b.push(...boots(.19,'#ffc9b8',[.13,.09,.19],.12));
    // 나무 칼
    b.push(...move([part(rounded(.07,.62,.03,.015,1),{at:[0,.36,0],color:'#e6eef2'}),part(rounded(.24,.05,.07,.02,1),{at:[0,.05,0],color:'#ffc64a'}),part(rounded(.05,.16,.05,.02,1),{at:[0,-.04,0],color:'#8a4a30'})],[-.4,.56,.28],[.25,0,.5]));return {solid:b};
  },
  // 온천 아기: 김이 서린 물 위로 얼굴만 내민다
  peach(){
    const B=egg(.72,.7),b=move([body(B,'#ffb294',{paint:(c,x,y)=>{c.lerp(C('#ffd2bb'),smooth(.1,.6,y)*.6);c.lerp(C('#f08d74'),clamp(-y)*.5);}}),...eyes(B,.57,.4,.085),...cheeks(B,.47,.66,.12,'#ff8a80')],[0,.86,0]);
    {const p=on(B,.47,0,-.01);b.push(oval([p.at[0],p.at[1]+.85,p.at[2]],[.1,.075,.04],'#8a2a22',{turn:p.turn}),bit([0,p.at[1]+.82,p.at[2]+.025],[.055,.035,.025],'#ff7a7a'));}
    b.push(limb([[0,1.52,0],[.02,1.64,0]],.03,'#7a4a2a',3),oval([.14,1.72,0],[.19,.035,.09],'#8a5a30',{turn:[0,0,.5]}));
    const foam=['#ffffff','#f6efe9','#ece2dc'];for(let i=0;i<15;i++){const a=i/15*TAU,k=1+.18*Math.sin(i*2.4);b.push(oval([Math.sin(a)*.82*1.12,.24+.06*Math.sin(i*1.7),Math.cos(a)*.82],[.3*k,.22*k,.28*k],foam[i%3],{fine:false}));}
    b.push(oval([0,.16,0],[1.0,.16,.92],'#f3e8e2'),...[[-1.02,.42,.1,.6],[1.04,.4,.05,-.6]].map(([x,y,z,r])=>oval([x,y,z],[.09,.2,.09],'#ffffff',{turn:[0,0,r],fine:false})));
    for(const s of [-1,1])b.push(oval([s*.42,.55,.72],[.15,.12,.14],'#ffb294',{fine:false}));return {solid:b};
  },
  sunflower(){
    const D=t=>egg(.47,.15,0,2.2)(t),h=[part(balls[+lite],{size:[.46,.46,.16],color:'#8a4318',paint:(c,x,y)=>{const r=Math.hypot(x,y),a=Math.atan2(y,x);c.multiplyScalar(r>.3?.78+.5*(Math.sin(a*30)*Math.sin(r*90)>0?1:0):1.12);}}),part(new T.TorusGeometry(.4,.06,8,36),{color:'#6a3012'})];
    const petal=(()=>{const g=surface(4,7,(u,v)=>{const s=u*2-1,w=.125*Math.sin(Math.PI*Math.min(1,v*.92+.08))**.7*(1-v*.25);return [s*w,.38+v*.46,.05*(1-s*s)-.14*v*v+.02];});return g;})();
    for(const [n,z,k,c] of [[13,.0,1,'#ffd84a'],[13,-.06,1.12,'#ffb52a']])for(let i=0;i<n;i++){const a=(i+(z<0?.5:0))/n*TAU;h.push(part(petal,{at:[0,0,z],turn:[0,0,a],size:k,color:c,paint:(q,x,y)=>q.lerp(C('#f08a1a'),smooth(.6,.38,Math.hypot(x,y))*.6)}));}
    for(const s of [-1,1])h.push(bit([s*.15,.05,.155],[.048,.06,.03],'#2a120a'),bit([s*.15-.014,.072,.183],[.016,.018,.008],'#fff'),bit([s*.26,-.06,.135],[.06,.04,.02],'#d9682e'));h.push(part(tube([[-.1,-.09,.165],[-.03,-.135,.168],[.04,-.13,.168],[.11,-.07,.16]],.014,10,6),{color:'#2a120a'}));
    move(h,[0,1.66,.08],[-.06,0,.06]);
    const B=t=>[mix(.36,.2,t),.3+t*.72],b=[...h,limb([[0,.9,-.02],[0,1.3,-.04],[0,1.6,-.02]],.075,'#6f9a34'),body(B,'#d59a4a',{paint:(c,x,y,z)=>{c.multiplyScalar(.86+.2*smooth(.3,1,y));if(z<-.05)c.set('#7aa53a');}}),strap(B,.02,'#a8702f',.03),strap(B,.6,'#a8702f',.026),part(rounded(.24,.2,.04,.03,2),{at:[-.08,.52,.34],turn:[-.2,-.15,0],color:'#c4853a'})];
    const leaf=surface(8,10,(u,v)=>{const s=u*2-1,w=.24*Math.sin(Math.PI*v)**.8;return [s*w,-v*.62,.09*Math.abs(s)+.12*Math.sin(v*Math.PI)];});for(const s of [-1,1]){b.push(part(leaf,{at:[s*.18,1.05,.02],turn:[0,s*.3,s*.95],color:'#6f9f35',paint:(c,x,y,z)=>{const e=Math.abs(x*Math.cos(.95)*s+(y-1.05)*Math.sin(.95));if(e<.03)c.lerp(C('#b7d76a'),.7);}}));}
    b.push(limb([[.2,.92,.08],[.36,.74,.2],[.46,.66,.3]],.05,'#7aa53a'));
    b.push(...move([part(new T.CylinderGeometry(.13,.16,.26,20),{color:'#6d8f8c'}),part(new T.TorusGeometry(.11,.02,8,18),{at:[0,.16,0],color:'#557673'}),part(tube([[.13,-.05,0],[.24,.02,0],[.34,.15,0]],.03,6,8),{color:'#6d8f8c'}),part(new T.ConeGeometry(.075,.08,14),{at:[.37,.19,0],turn:[0,0,2.4],color:'#d08a3a'})],[.5,.46,.34],[0,-.3,0]));
    for(const s of [-1,1])b.push(limb([[s*.13,.36,0],[s*.14,.2,0]],.07,'#7aa53a',4));b.push(...boots(.16,'#8a4f2c',[.14,.13,.2],.06,'#5a2f1a'));return {solid:b};
  },
  // 흰 새: 뚱한 눈, 가죽 가방
  duck(){
    const B=t=>{const [r,y]=egg(.7,.86,.16,2.15)(t);return [r*(1-.12*Math.exp(-((y-.28)**2)/.02)),y];},b=[body(B,'#fffaf6',{paint:(c,x,y)=>c.lerp(C('#f0cfc8'),clamp(-.05-y)*.7)})];
    for(const s of [-1,1]){const p=on(B,.7,s*.4,-.005),q=on(B,.735,s*.41,.03);b.push(bit(p.at,[.115,.085,.05],'#2a1714',{turn:p.turn}));const w=on(B,.695,s*.35,.035);b.push(bit(w.at,[.032,.032,.02],'#fff',{turn:w.turn}));b.push(part(rounded(.3,.075,.09,.03,2),{at:q.at,turn:[q.turn[0],q.turn[1],s*.16],color:'#fffaf6'}),part(rounded(.27,.03,.095,.012,1),{at:[q.at[0],q.at[1]-.04,q.at[2]+.003],turn:[q.turn[0],q.turn[1],s*.16],color:'#3a211c'}));}
    b.push(...cheeks(B,.62,.72,.095,'#ffb3a6'));{const p=on(B,.625,0,.05);b.push(oval(p.at,[.25,.075,.19],'#ffc02a'),oval([0,p.at[1]-.045,p.at[2]-.02],[.21,.05,.16],'#ef9612'));}
    b.push(limb([[0,.8,0],[.03,.95,-.02],[.13,1.03,-.02],[.2,1.13,0],[.16,1.2,.02]],.05,'#fffaf6',14),oval([.15,1.2,.02],[.045,.05,.045],'#fffaf6',{fine:false}));
    b.push(oval([-.68,-.22,.08],[.13,.32,.22],'#fff4ee',{turn:[0,0,-.28]}));move(b,[0,.94,0]);b.push(...satchel([.66,.68,.42],[0,.5,.05],1.35,'#b8622c'),oval([.6,.76,.6],[.2,.14,.13],'#fffaf6',{turn:[0,.5,.25]}));
    for(const s of [-1,1]){b.push(oval([s*.26,.06,.24],[.17,.06,.2],'#ffb81f',{fine:false}));for(const k of [-1,0,1])b.push(bit([s*.26+k*.1,.05,.42],[.05,.045,.07],'#ffb81f'));}return {solid:b};
  },
  // 연잎: 커다란 연잎 우산을 쓰고 노를 든다
  lily(){
    const B=egg(.68,.52,.14,2.2),b=move([body(B,'#a3c768',{paint:(c,x,y,z)=>{c.lerp(C('#7aa344'),clamp(-y)*.8);const a=Math.atan2(x,z);for(const [p,q,r] of [[-.95,.05,.17],[1.0,.1,.15],[-.75,-.22,.13],[.8,-.2,.14],[1.4,-.05,.14],[-1.4,-.1,.15],[2.4,.1,.2],[-2.3,0,.2]])if(Math.hypot((a-p)*.62,y-q)<r*.72)c.lerp(C('#6d9440'),.8);}}),...eyes(B,.6,.36,.085),mouth(B,[[-.1,.485],[0,.46],[.1,.485]],.016),...cheeks(B,.5,.62,.09,'#c8c96a')],[0,.68,0]);
    const G=.34,pad=surface(56,14,(u,v)=>{const a=G/2+u*(TAU-G),r=v*1.12;return [Math.sin(a)*r,.1*v*v+(v>.93?.05*(v-.93)/.07:0)-.03*Math.cos(a*9)*v*v,Math.cos(a)*r];}),under=pad.clone();
    const veins=(c,x,z,k)=>{const r=Math.hypot(x,z),a=(Math.atan2(x,z)+TAU)%TAU,s=TAU/11,d=Math.abs((a/s+.5)%1-.5)*s*r;if(d<.03)c.lerp(C('#d6eb97'),k);if(r>1.04)c.lerp(C('#cbe588'),.8);};
    const hat=[part(pad,{color:'#7fb84a',paint:(c,x,y,z)=>{c.multiplyScalar(.85+.25*Math.hypot(x,z));veins(c,x,z,.75);}}),part(under,{at:[0,-.03,0],color:'#5f9438'}),limb([[0,-.3,0],[0,0,0]],.05,'#6d9440',3)];move(hat,[-.02,1.36,-.02],[.3,.35,.1]);b.push(...hat);
    b.push(part(tube([[-.72,.5,.64],[0,.56,.76],[.62,.6,.66]],.035,8,8),{color:'#b0713a'}),part(rounded(.5,.2,.07,.03,2),{at:[.86,.625,.56],turn:[0,.5,.1],color:'#c98a48',paint:(c,x,y)=>c.multiplyScalar(.9+.12*Math.sin(y*90))}));
    for(const s of [-1,1])b.push(oval([s*.33,.56,.72],[.11,.11,.1],'#b2d377',{fine:false}));for(const s of [-1,1]){b.push(limb([[s*.27,.22,.05],[s*.28,.08,.1]],.04,'#e0a63a',3));for(const k of [-1,0,1])b.push(bit([s*.28+k*.08,.035,.22],[.045,.035,.11],'#e8b24a',{turn:[0,k*.4,0]}));}return {solid:b};
  },
  // 표고버섯: 금 간 갓, 풀색 목도리, 보물 지도
  mushroom(){
    const B=t=>egg(.5,.5,.06,2.5)(t),b=move([body(B,'#ffe3b8',{paint:(c,x,y)=>c.lerp(C('#e8b57e'),clamp(-y-.05)*.8)}),...eyes(B,.68,.4,.085),...cheeks(B,.57,.68,.085,'#f7a58a')],[0,.62,0]);
    const crack=(x,y,z)=>{let a=9,b2=9;for(let i=0;i<26;i++){const t=(i+.5)/26,p=i*2.39996,h=1-t*.92,r=Math.sqrt(1-h*h),d=Math.hypot(x-Math.sin(p)*r,y-h,z-Math.cos(p)*r);if(d<a){b2=a;a=d;}else if(d<b2)b2=d;}return b2-a;};
    const top=surface(72,24,(u,v)=>{const a=u*TAU,f=v*1.72,r=1.05*Math.sin(Math.min(f,Math.PI/2))*(f>Math.PI/2?1-.06*(f-Math.PI/2)/.15:1);return [Math.sin(a)*r,.68*Math.cos(f),Math.cos(a)*r];}),gill=surface(72,6,(u,v)=>{const a=u*TAU,r=mix(1.02,.3,v);return [Math.sin(a)*r,-.1+.14*v,Math.cos(a)*r];});
    const hat=[part(top,{color:'#a5491f',paint:(c,x,y,z)=>{const n=Math.hypot(x/1.05,y/.68,z/1.05)||1,k=crack(x/1.05/n,y/.68/n,z/1.05/n);c.multiplyScalar(.78+.3*clamp(y/.68+.1));if(y>.02)c.lerp(C('#ffdfb0'),smooth(.085,.03,k));}}),part(gill,{color:'#f0c594',paint:(c,x,y,z)=>c.multiplyScalar(.8+.24*Math.abs(Math.sin(Math.atan2(x,z)*18)))})];move(hat,[0,1.18,-.03],[-.1,0,.13]);b.push(...hat);
    b.push(part(new T.TorusGeometry(.47,.085,10,34),{at:[0,.6,.01],turn:[Math.PI/2+.08,0,0],color:'#7f9a3c',paint:(c,x,y,z)=>c.multiplyScalar(.84+.2*Math.sin(Math.atan2(x,z)*12))}),bit([0,.57,.55],[.07,.075,.06],'#6d8632'));for(const s of [-1,1])b.push(oval([s*.15,.57,.54],[.13,.085,.05],'#8dab45',{turn:[0,s*.2,s*.25],fine:false}),oval([s*.09,.42,.54],[.055,.13,.04],'#7f9a3c',{turn:[0,0,s*.35],fine:false}));
    b.push(part(rounded(.7,.6,.34,.12,3),{at:[0,.6,-.52],color:'#a85a30'}),part(rounded(.72,.2,.36,.09,3),{at:[0,.83,-.52],color:'#8a431f'}));
    b.push(oval([-.45,.45,.32],[.095,.1,.095],'#ffe3b8',{fine:false}),oval([.5,.42,.36],[.095,.1,.095],'#ffe3b8',{fine:false}));
    b.push(...move([part(surface(6,10,(u,v)=>[(u-.5)*.42,(v-.5)*.54,.05*Math.sin(v*5)]),{color:'#f0e0a4'}),part(new T.CylinderGeometry(.045,.045,.44,12),{at:[0,.28,.0],turn:[0,0,Math.PI/2],color:'#e0c980'}),limb([[-.12,-.12,.03],[-.02,.0,.055],[.08,-.05,.04],[.13,.1,.05]],.012,'#d0452a',10),bit([-.02,.12,.06],[.06,.06,.01],'#7f9a3c')],[.52,.5,.5],[0,.25,-.12]));
    b.push(...boots(.2,'#a86a3a',[.16,.1,.2],.08));return {solid:b};
  }
};
Object.assign(kinds,window.moreGuests({C,oval,bit,limb,move,body,on,egg,eyes,cheeks,mouth,boots,strap,satchel}));
// 여기까지 만든 조각을 손님 하나로 묶는다. swing은 초롱처럼 매달린 것을 흔드는 자리.
const made={};
function guest(name){
  const s=made[name]||(made[name]=(()=>{const k=kinds[name]();return {solid:join(k.solid),hang:k.hang&&{at:k.hang.at,solid:join(k.hang.solid),glow:join(k.hang.glow)}};})());
  const root=new T.Group(),mesh=(g,m,to)=>{const x=new T.Mesh(g,m);x.castShadow=m===skin;x.receiveShadow=m===skin;to.add(x);return x;};mesh(s.solid,skin,root);let swing=null;
  if(s.hang){swing=new T.Group();swing.position.set(...s.hang.at);mesh(s.hang.solid,skin,swing);mesh(s.hang.glow,light,swing);root.add(swing);}
  return {root,swing};
}
// 매달린 것까지 한 덩어리로 합친 가벼운 모형
const light1={},shape=name=>light1[name]||(light1[name]=(()=>{lite=true;const k=kinds[name]();lite=false;const h=k.hang?move([...k.hang.solid,...k.hang.glow],k.hang.at):[];return join([...k.solid,...h]);})());
return {names:Object.keys(kinds),guest,shape,skin};
};
