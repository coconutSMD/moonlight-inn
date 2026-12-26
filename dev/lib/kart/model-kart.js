// 온천 카트와 운전하는 여관 주인 모형. 앞이 +z, 왼쪽이 +x.
window.createKartModel=function(env){
'use strict';
const K=window.KartShapes,{T,TAU,mix,clamp,smooth,part,join,loft,lathe,tube,rounded,surface,paint,rim}=K;
const RED='#cc1420',BRIGHT='#e3242a',DEEP='#7d0f1a',CREAM='#fff1d8',GOLD='#ffc64a',SLATE='#33405e',TILE='#4c5d88',WOOD='#b9743c',INK='#262130';
const ball=new T.SphereGeometry(1,22,16),small=new T.SphereGeometry(1,12,9),bead=new T.SphereGeometry(1,8,6),ring=(r,t,arc=TAU,a=8,b=32)=>new T.TorusGeometry(r,t,a,b,arc);
const gloss=[],matte=[],metal=[],glow=[],pulse=[];
// 거리마다 정한 값 사이를 부드럽게 잇는다. list: [z, 값]
const key=list=>z=>{const n=list.length;if(z<=list[0][0])return list[0][1];if(z>=list[n-1][0])return list[n-1][1];let i=0;while(z>list[i+1][0])i++;const [a,p]=list[i],[b,q]=list[i+1],h=b-a,t=(z-a)/h,g=j=>{const u=list[Math.max(0,j-1)],v=list[Math.min(n-1,j+1)];return (v[1]-u[1])/(v[0]-u[0])*h;},m=g(i),k=g(i+1),t2=t*t,t3=t2*t;return (2*t3-3*t2+1)*p+(t3-2*t2+t)*m+(3*t2-2*t3)*q+(t3-t2)*k;};
// 각이 살아 있는 차체 판. sec(z)가 준 단면 꼭짓점을 앞뒤로 잇고, 모서리는 살짝 굴려 빛이 맺히게 한다. cols는 면마다 색.
const C0=new T.Color(),C1=new T.Color();
function panel(z0,z1,n,sec,cols,{r=.03,flip=1,caps=null}={}){
  const pos=[],col=[],index=[];let w=0,area=0;const tone=(f,z,c)=>{const k=cols[f%cols.length];return c.set(typeof k==='function'?k(z):k);};
  for(let i=0;i<=n;i++){const z=mix(z0,z1,i/n),p=sec(z),m=p.length;w=m*3;if(i===n>>1){area=0;p.forEach((a,j)=>{const b=p[(j+1)%m];area+=a[0]*b[1]-b[0]*a[1];});}
    p.forEach((c,j)=>{const a=p[(j+m-1)%m],b=p[(j+1)%m],la=Math.hypot(a[0]-c[0],a[1]-c[1])||1,lb=Math.hypot(b[0]-c[0],b[1]-c[1])||1,ra=Math.min(r,la*.45)/la,rb=Math.min(r,lb*.45)/lb,A=[mix(c[0],a[0],ra),mix(c[1],a[1],ra)],B=[mix(c[0],b[0],rb),mix(c[1],b[1],rb)];
      for(const [q,f] of [[A,j+m-1],[[.25*A[0]+.5*c[0]+.25*B[0],.25*A[1]+.5*c[1]+.25*B[1]],j],[B,j]]){pos.push(q[0]*flip,q[1],z);tone(f,z,C0);col.push(C0.r,C0.g,C0.b);}});}
  const out=(area>0)===(z1>z0)===(flip>0);const tri=(a,b,c)=>out?index.push(a,b,c):index.push(a,c,b);
  for(let i=0;i<n;i++)for(let j=0;j<w;j++){const a=i*w+j,b=i*w+(j+1)%w;tri(a,b,a+w);tri(b,b+w,a+w);}
  for(const e of [0,1]){const at=e*n*w,base=pos.length/3;let x=0,y=0;for(let j=0;j<w;j++){x+=pos[(at+j)*3]/w;y+=pos[(at+j)*3+1]/w;}C0.set(caps?caps[e]:INK);for(let j=0;j<w;j++){pos.push(pos[(at+j)*3],pos[(at+j)*3+1],pos[(at+j)*3+2]);col.push(C0.r,C0.g,C0.b);}pos.push(x,y,pos[at*3+2]);col.push(C0.r,C0.g,C0.b);for(let j=0;j<w;j++)e?tri(base+j,base+(j+1)%w,base+w):tri(base+(j+1)%w,base+j,base+w);}
  const g=new T.BufferGeometry();g.setAttribute('position',new T.Float32BufferAttribute(pos,3));g.setIndex(index);g.computeVertexNormals();const N=g.attributes.normal;for(let i=0;i<N.count;i++){const k=mix(.6,1.05,smooth(-.7,.5,N.getY(i)));col[i*3]*=k;col[i*3+1]*=k;col[i*3+2]*=k;}g.setAttribute('color',new T.Float32BufferAttribute(col,3));return g;
}
const line=(fn,z0,z1,r,color,n=26)=>part(tube(Array.from({length:n+1},(_,i)=>fn(mix(z0,z1,i/n))),r,n,6),{color});

// ---- 몸통: 앞은 낮고 뾰족하고 뒤로 갈수록 솟는다 ----
const top=key([[-1.55,.84],[-1.1,.93],[-.4,.88],[.35,.93],[.9,.83],[1.5,.61],[2.02,.4]]),xTop=key([[-1.55,.3],[-1,.38],[-.4,.42],[.35,.37],[.9,.27],[1.5,.17],[2.02,.07]]),
  xSh=key([[-1.55,.44],[-1,.54],[-.4,.58],[.35,.54],[.9,.45],[1.5,.33],[2.02,.17]]),ySh=key([[-1.55,.7],[-1,.78],[-.4,.78],[.35,.77],[.9,.66],[1.5,.48],[2.02,.335]]),
  xW=key([[-1.55,.48],[-1,.6],[-.4,.66],[.35,.62],[.9,.53],[1.5,.4],[2.02,.2]]),yW=key([[-1.55,.56],[-1,.55],[-.4,.52],[.35,.5],[.9,.44],[1.5,.36],[2.02,.29]]),xB=z=>xW(z)*.84,yB=key([[-1.55,.36],[-1,.27],[1.5,.24],[2.02,.25]]);
gloss.push(panel(-1.55,2.02,44,z=>[[xB(z),yB(z)],[xW(z),yW(z)],[xSh(z),ySh(z)],[xTop(z),top(z)],[-xTop(z),top(z)],[-xSh(z),ySh(z)],[-xW(z),yW(z)],[-xB(z),yB(z)]],[DEEP,RED,BRIGHT,RED,BRIGHT,RED,DEEP,INK],{r:.035,caps:[INK,CREAM]}));
// 차체 겉면에 붙는 얇은 조각. face 1은 옆면, 2는 어깨면. u는 면의 아래(0)에서 위(1)
const skin=(face,z,u,s,off)=>{const a=face===1?[xW(z),yW(z)]:[xSh(z),ySh(z)],b=face===1?[xSh(z),ySh(z)]:[xTop(z),top(z)],dx=b[0]-a[0],dy=b[1]-a[1],l=Math.hypot(dx,dy);return [s*(mix(a[0],b[0],u)+dy/l*off),mix(a[1],b[1],u)-dx/l*off,z];};
const patch=(face,z0,z1,lo,hi,s,off,color,n=16)=>{const g=surface(n,1,(u,v)=>{const t=s>0?u:1-u,z=mix(z0,z1,t);return skin(face,z,mix(lo(t),hi(t),v),s,off);});return part(g,{color});};
gloss.push(panel(.66,1.96,18,z=>{const w=Math.min(.75,(z-.6)*2.4)*xTop(z)*.8,y=top(z)+.012;return [[w,y-.03],[w,y],[-w,y],[-w,y-.03]];},[CREAM],{r:.006,caps:[CREAM,CREAM]}));
for(const s of [-1,1]){
  metal.push(line(z=>[s*(xSh(z)+.008),ySh(z)+.004,z],-1.5,1.98,.017,GOLD,34));
  gloss.push(patch(1,.72,1.72,t=>.16+.5*t,t=>.72-.02*t,s,.008,CREAM));
  // 앞등: 비스듬히 뻗은 칼날 모양
  metal.push(patch(2,.98,1.78,t=>.05+.12*t,t=>.95-.5*t,s,.007,GOLD));
  matte.push(patch(2,1.01,1.75,t=>.1+.11*t,t=>.89-.47*t,s,.011,'#1b1622'));for(const [a,b,c] of [[1.05,1.3,'#fff3bf'],[1.33,1.66,'#ffffff']])glow.push(patch(2,a,b,()=>.24,t=>.8-.62*(mix(a,b,t)-1.01),s,.016,c,8));
}
// 바닥판과 금테
{const half=key([[-1.6,.56],[-.56,.6],[-.42,.98],[-.2,1.09],[.45,1.07],[.62,.94],[.76,.56],[1.6,.42],[1.92,.3]]);matte.push(panel(-1.6,1.92,40,z=>{const w=half(z);return [[w,.16],[w,.215],[-w,.215],[-w,.16]];},[INK],{r:.02}));for(const s of [-1,1])metal.push(line(z=>[s*(half(z)+.005),.2,z],-.36,.58,.022,GOLD,16));}

// ---- 뒷바퀴를 덮는 어깨: 몸통에서 이어져 솟았다가 꼬리로 뻗는다. 윗면에는 기와를 얹었다 ----
const RW=.54,RX=1.03,RZ=-1,hyp=key([[-1.82,1.02],[-1.5,1.21],[-1.05,1.3],[-.6,1.16],[-.2,.93],[.3,.7]]),hOut=key([[-1.82,1.1],[-1.5,1.27],[-1,1.34],[-.5,1.25],[0,1.06],[.3,.86]]),hLow=z=>{const d=Math.abs(z-RZ),R=.63;return d<R?RW+Math.sqrt(R*R-d*d)*.98:z<RZ?mix(RW+.05,.74,clamp((RZ-.63-z)/.2)):mix(RW,.44,clamp((z+.37)/.5));};
for(const s of [-1,1]){
  gloss.push(panel(-1.82,.3,46,z=>{const o=hOut(z),t=hyp(z),b=Math.min(hLow(z),t-.1);return [[.46,b],[o-.03,b],[o,mix(b,t,.42)],[o-.17,t-.01],[.62,t],[.46,t-.13]];},[INK,RED,BRIGHT,z=>z>-1.7&&z<-.12?SLATE:BRIGHT,RED,INK],{flip:s,r:.03,caps:[DEEP,RED]}));
  for(let i=0;i<5;i++){const u=i/4,x=z=>mix(.665,hOut(z)-.225,u);gloss.push(line(z=>[s*x(z),hyp(z)+.006,z],-1.68,-.2,.036,TILE,18));for(const z of [-1.69,-.19])metal.push(part(bead,{at:[s*x(z),hyp(z)+.006,z],size:[.05,.05,.024],color:GOLD}));}
  metal.push(line(z=>[s*(hOut(z)-.165),hyp(z)+.004,z],-1.8,.2,.02,GOLD,26));metal.push(line(z=>[s*(hOut(z)-.01),Math.min(hLow(z),hyp(z)-.1)+.012,z],-1.6,-.4,.02,GOLD,30));
  // 뒷등
  matte.push(part(rounded(.52,.19,.04,.05,3),{at:[s*.79,.885,-1.815],turn:[0,0,s*.07],color:INK}));glow.push(part(rounded(.45,.07,.03,.03,3),{at:[s*.79,.91,-1.835],turn:[0,0,s*.07],color:'#ff3b30'}));glow.push(part(rounded(.36,.02,.02,.009,2),{at:[s*.79,.914,-1.85],turn:[0,0,s*.07],color:'#ffc2b4'}));for(let i=0;i<4;i++)glow.push(part(rounded(.075,.026,.03,.012,2),{at:[s*(.62+i*.115),.835+i*.008,-1.835],turn:[0,0,s*.07],color:'#ff9a3a'}));
  // 옆 주머니: 앞이 뚫린 흡입구, 단청 띠
  const po=key([[-.5,1.0],[.1,1.13],[.74,1.0]]),pt=key([[-.5,.72],[.1,.73],[.74,.6]]);
  gloss.push(panel(-.5,.74,18,z=>{const o=po(z),t=pt(z);return [[.46,.21],[o-.07,.21],[o,.4],[o-.05,t-.12],[o-.17,t],[.46,t+.06]];},[INK,DEEP,CREAM,BRIGHT,RED,INK],{flip:s,r:.028,caps:[INK,'#120e18']}));
  metal.push(part(tube([[.52,.25,.75],[.9,.25,.75],[.985,.4,.75],[.94,.5,.75],[.82,.6,.75],[.52,.645,.75]].map(([x,y,z])=>[s*x,y,z]),.022,24,7,true),{color:GOLD}));for(let i=0;i<3;i++)matte.push(part(rounded(.4,.02,.04,.008,1),{at:[s*.72,.33+i*.09,.745],color:'#5b5468'}));
  // 앞바퀴를 잡는 팔과 용수철
  for(const [y,z] of [[.34,.92],[.34,1.28],[.5,1.1]])metal.push(part(tube([[s*.36,y,z],[s*.84,.42,1.1]],.028,4,7),{color:'#8d8798'}));for(let i=0;i<5;i++)metal.push(part(ring(.055,.016,TAU,6,14),{at:[s*(.52+i*.042),.54-i*.02,1.06],turn:[0,Math.PI/2,s*.45],color:GOLD}));
}
// ---- 처마 날개: 가운데가 낮고 양끝이 들린다. 기와, 서까래, 금 막새 ----
function eave(half,depth,lift,n,at,{rafters=false,red=false}={}){const up=u=>lift*Math.abs(u)**2.6,rings=[];for(let i=-10;i<11;i++){const u=i/10;rings.push([u*half,at[2]-0,at[1]+up(u),depth*(.5-.08*Math.abs(u)),.032,3]);}
  // loft는 z로 자라므로 옆으로 눕힌다. 가운데x 자리에 앞뒤 위치를 넣는다.
  const g=loft(rings.map(([z,x,y,a,b,e])=>[z,-x,y,a,b,e]),{seg:14,steps:2});g.rotateY(Math.PI/2);gloss.push(part(g,{color:red?RED:SLATE}));
  for(let i=0;i<=n;i++){const u=(i/n*2-1)*.97,x=u*half,y=at[1]+up(u);gloss.push(part(new T.CapsuleGeometry(depth*.09,depth*.86,2,7),{at:[x,y+.035,at[2]],turn:[Math.PI/2,0,0],color:red?BRIGHT:TILE}));for(const e of rafters?[-1]:[1,-1])metal.push(part(bead,{at:[x,y+.035,at[2]+e*depth*.5],size:[depth*.115,depth*.115,.024],color:'#93a2cc'}));
    if(rafters&&i<n){const v=((i+.5)/n*2-1)*.95;gloss.push(part(new T.BoxGeometry(.062,.05,depth*.8),{at:[v*half,at[1]+up(v)-.052,at[2]-.02],color:DEEP}));matte.push(part(new T.BoxGeometry(.066,.054,.012),{at:[v*half,at[1]+up(v)-.052,at[2]-.02-depth*.4],color:CREAM}));}}}
const WING=[0,1.29,-1.6],WHALF=1.3,WLIFT=.36;eave(WHALF,.42,WLIFT,18,WING,{rafters:true});
for(const s of [-1,1]){gloss.push(panel(WING[2]-.27,WING[2]+.27,10,z=>{const y=WING[1]+WLIFT,k=1-((z-WING[2])/.34)**2;return [[WHALF-.005,y-.1*k],[WHALF+.05,y-.1*k],[WHALF+.075,y+.2*k],[WHALF+.02,y+.2*k]];},[RED],{flip:s,r:.02,caps:[RED,RED]}));metal.push(part(small,{at:[s*(WHALF+.06),WING[1]+WLIFT+.05,WING[2]],size:[.035,.085,.085],color:GOLD}));
  metal.push(part(tube([[s*.6,.86,-1.36],[s*.62,1.1,-1.5],[s*.6,1.3,-1.58]],.04,14,8),{color:GOLD}));}
// 앞날개도 작은 처마
{const up=u=>.24+.17*Math.abs(u)**2.4,back=u=>1.98-.2*u*u,g=[];for(let i=-12;i<13;i++){const u=i/12;g.push([u*1.02,-back(u),up(u),.17-.03*Math.abs(u),.03,3.2]);}const w=loft(g,{seg:18,steps:3});w.rotateY(Math.PI/2);gloss.push(part(w,{color:RED,paint:(c,x,y,z)=>{if(z<back(x/1.02)-.045)c.set(SLATE);}}));
  const lip=o=>Array.from({length:21},(_,i)=>{const u=i/10-1;return [u*1.02,up(u)+.012,back(u)+o(u)];});metal.push(part(tube(lip(u=>.16-.03*Math.abs(u)),.024,50,8),{color:GOLD}));
  for(const s of [-1,1])metal.push(part(small,{at:[s*1.03,.41,1.79],size:[.035,.06,.17],color:GOLD}));}

// ---- 운전석 ----
matte.push(part(ball,{at:[0,.905,-.16],size:[.45,.07,.6],color:'#241a22'}));
matte.push(part(ring(1,.11,TAU,12,48),{at:[0,.935,-.16],turn:[Math.PI/2,0,0],size:[.5,.66,.6],color:'#7a4526',paint:(c,x,y,z,nx,ny)=>c.multiplyScalar(mix(.65,1.15,smooth(-.5,.8,ny)))}));
gloss.push(part(loft([[-.12,0,0,.32,.15,3],[-.09,0,0,.41,.21,3],[.05,0,0,.41,.21,3],[.09,0,0,.35,.16,3]],{seg:32,steps:4}),{at:[0,.95,-.74],turn:[.2,0,0],color:RED}));
matte.push(part(loft([[-.03,0,0,.26,.1,3],[0,0,0,.32,.15,3],[.06,0,0,.32,.15,3],[.09,0,0,.26,.1,3]],{seg:28,steps:4}),{at:[0,.97,-.67],turn:[.2,0,0],color:CREAM}));
metal.push(part(tube([[-.4,.86,-.78],[-.41,1.06,-.83],[-.3,1.16,-.86],[0,1.19,-.87],[.3,1.16,-.86],[.41,1.06,-.83],[.4,.86,-.78]],.026,36,8),{color:GOLD}));

// ---- 뒤쪽: 온천통 엔진, 구리관, 배기구 ----
matte.push(part(lathe([[0,0],[.29,0],[.33,.08],[.35,.2],[.33,.36],[.35,.38],[.35,.41],[.3,.41],[.29,.35],[0,.35]],40),{at:[0,.86,-1.13],color:WOOD,paint:(c,x,y,z)=>{const a=Math.atan2(z+1.13,x)/TAU*16;c.multiplyScalar(.82+.28*(Math.floor(a+16)%2)+((a%1+1)%1<.12?-.25:0));if(y>1.19&&Math.hypot(x,z+1.13)<.295)c.set('#59d4d6');}}));
for(const [y,r] of [[.97,.348],[1.15,.352]])metal.push(part(ring(r,.022),{at:[0,y,-1.13],turn:[Math.PI/2,0,0],color:GOLD}));
for(const s of [-1,1]){
  metal.push(part(tube([[s*.3,1.02,-1.16],[s*.47,1.05,-1.24],[s*.5,.92,-1.44],[s*.42,.68,-1.56],[s*.34,.55,-1.5]],.055,26,10),{color:'#cfc6bd'}));for(const [x,y,z] of [[.47,1.05,-1.24],[.49,.86,-1.48]])metal.push(part(ring(.062,.018,TAU,6,18),{at:[s*x,y,z],turn:[.9,s*.4,0],color:GOLD}));
  metal.push(part(lathe([[.12,0],[.15,.02],[.155,.2],[.2,.32],[.215,.38],[.195,.39],[.15,.3],[.12,.2],[0,.18]],28),{at:[s*.33,.52,-1.4],turn:[-Math.PI/2-.04,0,0],color:'#efe2cc'}));
  for(const [r,z] of [[.208,-1.785],[.165,-1.58]])metal.push(part(ring(r,.02),{at:[s*.33,.53,z],color:GOLD}));pulse.push(part(new T.CircleGeometry(.15,24),{at:[s*.33,.525,-1.62],turn:[0,Math.PI,0],color:'#ffffff'}));
}
matte.push(part(rounded(1.06,.045,.3,.02,2),{at:[0,.27,-1.62],turn:[.35,0,0],color:INK}));metal.push(part(rounded(1.0,.02,.02,.008,1),{at:[0,.325,-1.765],color:GOLD}));

// ---- 바퀴: 깊은 테 안에 꽃잎 살, 둘레에 빛나는 고리 ----
function wheel(r,w){
  const h=w/2,rubber=[part(lathe([[r*.66,-h*.84],[r*.84,-h],[r*.96,-h*.86],[r,-h*.5],[r,h*.5],[r*.96,h*.86],[r*.84,h],[r*.66,h*.84]],34),{turn:[0,0,Math.PI/2],color:'#2a2631'})],hub=[],lit=[];
  for(let i=0;i<24;i++)for(const s of [-1,1]){const a=(i+(s>0?.5:0))/24*TAU;rubber.push(part(new T.BoxGeometry(w*.42,.024,.05),{at:[s*w*.23,Math.cos(a)*r,Math.sin(a)*r],turn:[a,s*.38,0],color:'#45404f'}));}
  for(const s of [-1,1]){
    hub.push(part(lathe([[0,-.03],[r*.3,-.04],[r*.5,-.07],[r*.62,.0],[r*.7,.02],[r*.72,-.02],[r*.7,-.08]],26),{at:[s*h*.9,0,0],turn:[0,0,-s*Math.PI/2],color:RED,paint:(c,X,y,z)=>{const q=Math.hypot(y,z)/r;if(q>.6)c.set(GOLD);else if(q<.52)c.set(DEEP);}}));
    for(let i=0;i<5;i++){const a=i/5*TAU;hub.push(part(small,{at:[s*(h*.9-.01),Math.cos(a)*r*.35,Math.sin(a)*r*.35],turn:[a,0,0],size:[.045,r*.25,r*.135],color:CREAM}));hub.push(part(bead,{at:[s*(h*.9+.026),Math.cos(a)*r*.27,Math.sin(a)*r*.27],turn:[a,0,0],size:[.016,r*.12,r*.03],color:'#f3d9b8'}));}
    hub.push(part(small,{at:[s*(h*.9+.025),0,0],size:[.05,r*.14,r*.14],color:GOLD}));lit.push(part(ring(r*.775,.014,TAU,5,32),{at:[s*(h*.965),0,0],turn:[0,Math.PI/2,0],color:'#ffffff'}));
  }
  return {rubber:join(rubber),hub:join(hub),lit:join(lit)};
}
// 앞바퀴 덮개는 바퀴와 함께 꺾인다
const guard=s=>{const g=[],yt=key([[-.66,.3],[-.4,.52],[-.02,.6],[.35,.5],[.8,.1]]),o=key([[-.66,.12],[-.2,.21],[.3,.21],[.8,.09]]),lo=z=>Math.abs(z)<.48?Math.sqrt(.48*.48-z*z):0,b=z=>Math.min(lo(z),yt(z)-.055);
  g.push(panel(-.66,.8,28,z=>{const w=o(z),t=yt(z),l=b(z);return [[-w,l],[w,l],[w+.02,mix(l,t,.5)],[w*.42,t],[-w*.3,t],[-w,t-.05]];},[INK,RED,BRIGHT,CREAM,RED,RED],{flip:s,r:.02,caps:[RED,RED]}));for(const k of [.42,-.3])g.push(line(z=>[s*o(z)*k,yt(z)+.003,z],-.64,.78,.014,GOLD,14));return join(g);};
const FRONT=wheel(.42,.34),REAR=wheel(RW,.46),GUARD={[-1]:guard(-1),1:guard(1)},SPOTS=[[-.98,.42,1.1,FRONT,1],[.98,.42,1.1,FRONT,1],[-RX,RW,RZ,REAR,0],[RX,RW,RZ,REAR,0]];
// 날개 끝에 매단 노리개: 매듭과 술
const tassel=(()=>{const g=[part(tube([[0,0,0],[0,-.12,0]],.012,4,5),{color:GOLD}),part(small,{at:[0,-.15,0],size:.045,color:CREAM}),part(new T.TorusGeometry(.05,.016,6,16),{at:[0,-.23,0],color:GOLD}),part(small,{at:[0,-.3,0],size:[.05,.04,.05],color:GOLD}),part(lathe([[0,-.62],[.075,-.6],[.06,-.44],[.045,-.33],[0,-.31]],14),{color:RED,paint:(c,x,y,z)=>c.multiplyScalar(.8+.25*Math.sin(Math.atan2(z,x)*9))})];return join(g);})();

// ---- 운전대 ----
const rimGeo=join([part(ring(.27,.035,TAU,12,40),{color:'#3a2430'}),part(rounded(.46,.05,.03,.02,2),{color:CREAM}),part(rounded(.05,.24,.03,.02,2),{at:[0,-.12,0],color:CREAM}),part(ball,{size:[.08,.08,.035],color:RED})]);
const column=join([part(new T.CylinderGeometry(.035,.045,.62,12),{at:[0,1.02,.51],turn:[-.95,0,0],color:'#3a2430'})]);
const glass=surface(24,6,(u,v)=>{const a=mix(-1.15,1.15,u),r=mix(.5,.42,v);return [Math.sin(a)*r,.84+v*.27*(1-.25*Math.abs(Math.sin(a))),.12+Math.cos(a)*r*.95];});

const G={gloss:join(gloss),matte:join(matte),metal:join(metal),glow:join(glow),pulse:join(pulse)};
const solid={
  gloss:new T.MeshPhysicalMaterial({vertexColors:true,roughness:.5,clearcoat:.9,clearcoatRoughness:.08,envMap:env,envMapIntensity:.62}),
  matte:rim(new T.MeshStandardMaterial({vertexColors:true,roughness:.75,envMap:env,envMapIntensity:.55}),'#ffe9d0',3,.22),
  metal:new T.MeshStandardMaterial({vertexColors:true,metalness:.95,roughness:.22,envMap:env,envMapIntensity:1.25}),
  glow:new T.MeshBasicMaterial({vertexColors:true}),
  cloth:rim(new T.MeshStandardMaterial({vertexColors:true,roughness:.85,envMap:env,envMapIntensity:.6}),'#fff0dc',2.6,.3),
  glass:new T.MeshPhysicalMaterial({color:'#bfefff',transparent:true,opacity:.32,roughness:.05,envMap:env,envMapIntensity:1.4,side:T.DoubleSide,depthWrite:false})
};
const HEAT={idle:new T.Color('#ffb35a'),mini:new T.Color('#7fd6ff'),big:new T.Color('#fff0b0')},RIM={idle:new T.Color('#fff1d8'),mini:new T.Color('#58b8ff'),big:new T.Color('#ffd23a')};
// 기록 유령: 속은 비치고 테두리는 푸르게 빛난다
const spook=new T.MeshLambertMaterial({color:'#2b8cff',emissive:'#0a56d8',emissiveIntensity:.5,transparent:true});spook.onBeforeCompile=s=>{s.fragmentShader=s.fragmentShader.replace('#include <opaque_fragment>','float edge=pow(1.-clamp(abs(dot(normalize(normal),normalize(vViewPosition))),0.,1.),1.7);outgoingLight=mix(outgoingLight,vec3(.75,.96,1.),edge);diffuseColor.a=mix(.5,.95,edge);\n#include <opaque_fragment>');};const veil=new T.MeshBasicMaterial({colorWrite:false});

// 앞코와 뒤판에 붙이는 표시
const mark=paint(256,256,(g)=>{g.clearRect(0,0,256,256);g.fillStyle='#fff1d8';g.beginPath();g.arc(128,128,120,0,TAU);g.fill();g.lineWidth=12;g.strokeStyle='#ffc64a';g.beginPath();g.arc(128,128,112,0,TAU);g.stroke();
  g.strokeStyle='#d3202c';g.lineCap='round';g.lineWidth=18;g.beginPath();g.ellipse(128,150,70,42,0,Math.PI*1.17,Math.PI*1.83,true);g.stroke();for(const x of [92,128,164]){g.beginPath();g.moveTo(x,140);g.bezierCurveTo(x-24,112,x+24,92,x,58);g.stroke();}});
const plate=paint(384,176,(g)=>{g.clearRect(0,0,384,176);g.fillStyle='#fff1d8';g.beginPath();g.roundRect(4,4,376,168,48);g.fill();g.lineWidth=9;g.strokeStyle='#ffc64a';g.stroke();g.fillStyle='#8f1420';g.font='112px Jua,sans-serif';g.textAlign='center';g.textBaseline='middle';g.fillText('모량',192,96);});

const {UNIT,HIP,NECK,PALM,row}=window.KartOwner,seats=[];let wearing=null;
const make=function(ghost=false){
  const root=new T.Group(),body=new T.Group(),wheels=[],rider=new T.Group(),skull=new T.Group(),steering=new T.Group();root.add(body);
  const put=(geo,mat,to=body)=>{const m=new T.Mesh(geo,ghost?spook:solid[mat]);if(ghost){const v=new T.Mesh(geo,veil);v.renderOrder=5;m.renderOrder=6;to.add(v);}else m.castShadow=mat!=='glass'&&mat!=='glow';to.add(m);return m;};
  for(const n of ghost?['gloss','matte']:['gloss','matte','metal','glow'])put(G[n],n);
  // 배기구 안쪽과 바퀴 고리는 부스터 색을 따라 빛난다
  const heat=new T.MeshBasicMaterial({color:HEAT.idle.clone(),toneMapped:false}),lit=new T.MeshBasicMaterial({color:RIM.idle.clone(),toneMapped:false}),lamp=(geo,mat,to)=>{if(!ghost)to.add(new T.Mesh(geo,mat));};lamp(G.pulse,heat,body);
  const tassels=[];if(!ghost)for(const s of [-1,1]){const m=put(tassel,'cloth');m.position.set(s*(WHALF+.02),WING[1]+WLIFT-.08,WING[2]);tassels.push({m,s,x:0,vx:0,z:0,vz:0});}put(column,'matte');if(!ghost)put(glass,'glass');
  steering.position.set(0,1.2,.3);steering.rotation.order='YXZ';steering.rotation.x=-.62;body.add(steering);const spinner=new T.Group();steering.add(spinner);put(rimGeo,'matte',spinner);
  // 주인: 지금 입은 옷 그대로 빚은 인형을 앉힌다. 옷을 갈아입으면 다시 앉힌다.
  rider.position.set(0,1.1,-.26);body.add(rider);skull.position.set(0,(HIP-NECK)*UNIT-.045,0);rider.add(skull);let doll=[],arms=[];
  const seat=parts=>{for(const m of doll)m.removeFromParent();for(const m of arms)m.limb.geo.dispose();doll=[];arms=[];
    const add=(geo,p,to=rider)=>{const m=new T.Mesh(geo,ghost?spook:p.mat);if(ghost){const v=new T.Mesh(geo,veil);v.renderOrder=5;m.renderOrder=6;m.add(v);}else{m.castShadow=true;p.aim?.(m);}to.add(m);doll.push(m);return m;};
    add(parts.torso.geo,parts.torso);add(parts.head.geo,parts.head,skull);if(parts.crest&&!ghost)add(parts.crest.geo,parts.crest,skull).castShadow=false;if(parts.pack)add(parts.pack.geo,parts.pack).position.z=.035;
    const lap=parts.lap.limb();lap.bend(new T.Vector3(0,-.02,0),new T.Vector3(0,-.11,.13),new T.Vector3(0,-.11,.4),row(466));add(lap.geo,parts.lap);
    for(const s of [-1,1]){const limb=parts.arms[s].limb();add(limb.geo,parts.arms[s]);arms.push({s,limb});}};
  if(wearing)seat(wearing);seats.push(seat);
  for(const [x,y,z,w,front] of SPOTS){const g=new T.Group(),spin=new T.Group();g.position.set(x,y,z);g.add(spin);root.add(g);put(w.rubber,'matte',spin);if(!ghost)put(w.hub,'gloss',spin);lamp(w.lit,lit,spin);if(front)put(GUARD[Math.sign(x)],'gloss',g);wheels.push({g,spin,front,r:y});}
  if(!ghost){
    const a=new T.Mesh(new T.CircleGeometry(.15,32),new T.MeshStandardMaterial({map:mark,transparent:true,roughness:.4,envMap:env,envMapIntensity:.6}));a.position.set(0,top(1.06)+.022,1.06);a.rotation.set(-Math.PI/2+Math.atan((top(.96)-top(1.16))/.2),0,Math.PI);a.rotation.order='YXZ';body.add(a);
    const b=new T.Mesh(new T.PlaneGeometry(.42,.19),new T.MeshStandardMaterial({map:plate,transparent:true,roughness:.5,envMap:env,envMapIntensity:.6}));b.position.set(0,.735,-1.56);b.rotation.set(0,Math.PI,0);b.rotation.order='YXZ';body.add(b);
  }
  // 불꽃: 속에서 겉으로 네 겹 색이 또렷하게 갈리고, 끝이 바람에 일렁인다
  const flames=[],FIRE={big:['#fffbe2','#ffd84a','#ff9a26','#ee3a1c'],mini:['#f6fdff','#a4e4ff','#4aaeff','#1f66f0']};let surge=0,lastPower=0;
  if(!ghost){const shape=lathe([[0,0],[.1,.0],[.15,.05],[.176,.14],[.172,.26],[.145,.42],[.105,.6],[.06,.78],[.025,.92],[0,1]],22);shape.rotateX(-Math.PI/2);
    for(const s of [-1,1]){const m=new T.Mesh(shape,new T.ShaderMaterial({transparent:true,depthWrite:false,side:T.DoubleSide,uniforms:{time:{value:0},seed:{value:s*2},c0:{value:new T.Color()},c1:{value:new T.Color()},c2:{value:new T.Color()},c3:{value:new T.Color()}},
      vertexShader:'uniform float time,seed;varying float t;varying vec3 n,e;void main(){vec3 p=position;t=clamp(-p.z,0.,1.);p.xy*=1.+.1*t*sin(t*9.-time*46.+seed);p.x+=.07*t*t*sin(t*8.-time*37.+seed*2.);p.y+=.06*t*t*sin(t*7.-time*31.+seed*3.);vec4 v=modelViewMatrix*vec4(p,1.);n=normalMatrix*normal;e=-v.xyz;gl_Position=projectionMatrix*v;}',
      fragmentShader:'uniform vec3 c0,c1,c2,c3;uniform float time,seed;varying float t;varying vec3 n,e;void main(){float f=abs(dot(normalize(n),normalize(e))),h=f*(1.04-t*.72)+.025*sin(t*11.-time*52.+seed);vec3 c=mix(c3,c2,smoothstep(.2,.25,h));c=mix(c,c1,smoothstep(.42,.47,h));c=mix(c,c0,smoothstep(.68,.74,h));gl_FragColor=vec4(c,smoothstep(.02,.1,h)*(1.-smoothstep(.86,1.,t)));}'}));
      m.position.set(s*.33,.53,-1.74);m.renderOrder=3;m.visible=false;body.add(m);flames.push(m);}
  }
  const A=new T.Vector3(),B=new T.Vector3(),C=new T.Vector3(),D=new T.Vector3();
  let roll=0,turnZ=0,tiltV=0,dip=0,dipV=0,knock=0,grip=0,sway=0,look=0,push=0,hop=0,nod=0,slid=false,cutting=false;
  return {root,body,rider,wheels,
    show(on){root.visible=on;},
    // k: 카트 상태, y: 땅 높이, pitch: 앞뒤 기울기
    pose(k,y,pitch,dt,time){
      root.position.set(k.x,y,k.z);root.rotation.order='YXZ';root.rotation.set(pitch,k.a,0);
      const ease=v=>1-Math.exp(-v*dt),power=k.boost>0||k.start>0?1:k.mini>0?.62:0;
      // 차체는 스프링 위에 얹혀 있다. 드리프트를 걸고 풀 때, 커팅할 때, 벽에 부딪힐 때 출렁인다.
      const speed=Math.min(1,Math.abs(k.v)/30),rest=clamp(k.steer*.03+Math.sin(clamp(k.slip,-1.5,1.5))*.16,-.14,.14)*speed;
      if(k.hit>.27&&knock<=0){tiltV+=(k.joltSide||1)*(1+3*k.jolt);dipV+=1+3*k.jolt;hop=Math.max(hop,.05+.1*k.jolt);}knock=k.hit;
      for(let left=Math.min(dt,.05);left>1e-4;left-=1/240){const h=Math.min(left,1/240);tiltV+=((rest-turnZ)*190-tiltV*11)*h;turnZ+=tiltV*h;dipV+=(-dip*190-dipV*12)*h;dip+=dipV*h;}
      if(k.drifting&&!slid)hop=.07;slid=!!k.drifting;if(k.cut&&!cutting)hop=Math.max(hop,.11);cutting=!!k.cut;hop*=Math.exp(-11*dt);
      const hum=Math.min(1,Math.abs(k.v)/25)*(k.offroad?.03:.004);
      body.rotation.z=turnZ;push+=(power-push)*ease(9);body.rotation.x=-.06*push+clamp(dip,-.16,.16);body.position.y=Math.sin(time*47)*hum+hop;
      roll+=k.v*dt/root.scale.x;for(const w of wheels){w.spin.rotation.x=roll/w.r;if(w.front)w.g.rotation.y=clamp(k.steer*.42-k.slip*.55,-.6,.6);}
      // 운전: 꺾는 쪽으로 몸을 기울이고 고개를 돌린다. 드리프트 중에는 운전대를 반대로 푼다. 시작 애니메이션(gaze 0)에서는 앞만 본다.
      grip+=(clamp(k.steer*1.25-k.slip*1.5,-1.7,1.7)-grip)*ease(13);const gaze=k.gaze??1;sway+=(clamp(k.steer*.36+k.slip*.12,-.42,.42)*gaze-sway)*ease(10);look+=(clamp(k.steer*.34+k.slip*.3,-.6,.6)*gaze-look)*ease(9);nod+=((k.v<0?.1:0)-push*.16-nod)*ease(7);
      spinner.rotation.z=-grip;rider.rotation.order='YXZ';rider.rotation.set(-.1*push+.04,sway*.35,-sway);skull.rotation.order='YXZ';skull.rotation.set(nod+.05+Math.sin(time*9)*.012,look,sway*.5);
      rider.updateMatrix();const back=rider.matrix.clone().invert();
      for(const m of arms){const s=m.s,a=(s>0?0:Math.PI)+grip*.55*-1;
        B.set(Math.cos(a)*.27,Math.sin(a)*.27,0).applyEuler(steering.rotation).add(steering.position).applyMatrix4(back);
        const up=k.cheer?.[s>0?1:0]||0;if(up)B.lerp(D.set(s*(.97+.05*Math.cos(time*9+s)),.8+.13*Math.sin(time*9+s*1.2),s>0?.2:-.36),up); // 결과 무대에서 팔을 뻗어 흔든다. 무대 카메라에서 보아 두 손 모두 머리 바깥에 온다
        A.set(s*.165,.425,-.01);C.addVectors(A,B).multiplyScalar(.5);C.x+=s*mix(.13,.06,up);C.y-=mix(.1,.17,up);m.limb.bend(A,C,B,PALM);}
      const big=k.boost>0||k.start>0,glowing=power?(big?'big':'mini'):'idle',fade=ease(power?16:4);heat.color.lerp(HEAT[glowing],fade);lit.color.lerp(RIM[glowing],fade);
      // 노리개는 속도에 뒤로 날리고 미끄러지면 옆으로 쏠린다
      for(const q of tassels){const back=.12+speed*(.75+power*.35)+Math.sin(time*13+q.s)*.05*speed,side=clamp(k.slip,-1.2,1.2)*.8*speed-turnZ*1.5;for(let left=Math.min(dt,.05);left>1e-4;left-=1/120){const h=Math.min(left,1/120);q.vx+=((back-q.x)*70-q.vx*7)*h;q.x+=q.vx*h;q.vz+=((side-q.z)*70-q.vz*7)*h;q.z+=q.vz*h;}q.m.rotation.set(q.x,0,q.z);}
      // 켜는 순간 길게 뿜었다가 제 길이로 돌아온다
      if(power>lastPower)surge=1;lastPower=power;surge*=Math.exp(-6*dt);
      for(const m of flames){m.visible=power>0;if(!power)continue;const u=m.material.uniforms,w=(big?1.6:1.2)*(1+surge*.3);FIRE[big?'big':'mini'].forEach((c,i)=>u['c'+i].value.set(c).convertLinearToSRGB());u.time.value=time;m.scale.set(w,w,(big?2.05:1.4)*(1+surge*.75));}
    }};
};
// 주인을 새로 빚어 모든 카트에 앉힌다
make.dress=parts=>{const old=wearing;wearing=parts;for(const f of seats)f(parts);old?.dispose();};
return make;
};
