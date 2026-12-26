// 달리는 길. 여섯 구간마다 바닥, 길섶, 난간, 화살표 판, 공기 색이 다르다.
// 눈에 보이는 것만 정한다. 길의 모양과 폭, 달리는 규칙은 race-logic.js에 있다.
window.courseZones=function(track){
'use strict';
const {T,mix,clamp}=window.KartShapes,{nodes,count,step}=track;
// at: 시작하는 거리(m). 땅은 [기본, 짙은 곳, 밝은 곳]
const ZONES=[
  {id:'village',at:930,ground:['#86cc3c','#55a837','#c0df52'],verge:'#ecd2a4',kerb:['#e2453f','#b5262c'],board:['#3a4a78','#28345a','#fff6e2'],fog:'#cfeaf4',haze:[150,560],air:'#e2f3ff',bounce:'#c9b684',dust:[.93,.82,.66],grit:[[.93,.84,.68],[.8,.7,.56]]},
  {id:'blossom',at:124,ground:['#8fd150','#5fb04a','#d6e58a'],verge:'#93d64c',kerb:['#e2453f','#b5262c'],board:['#3a4a78','#28345a','#fff6e2'],fog:'#f0dff0',haze:[130,520],air:'#f3e9ff',bounce:'#c4b07c',dust:[1,.84,.86],grit:[[.6,.86,.32],[1,.74,.84]]},
  {id:'spring',at:300,ground:['#6fbf5a','#3f9a5c','#a9d968'],verge:'#7fd0b0',kerb:['#e2453f','#b5262c'],board:['#3a4a78','#28345a','#fff6e2'],fog:'#cdeef0',haze:[95,420],air:'#dcfbff',bounce:'#8fc4b0',dust:[.8,.97,1],grit:[[.72,.97,1],[1,1,1]]},
  {id:'maple',at:436,ground:['#b9b33c','#87923a','#e6bf4c'],verge:'#c9a63c',kerb:['#e2453f','#b5262c'],board:['#3a4a78','#28345a','#fff6e2'],fog:'#fbe2c2',haze:[120,480],air:'#fff0dc',bounce:'#d08a52',dust:[1,.74,.5],grit:[[1,.5,.2],[1,.82,.32]]},
  {id:'bamboo',at:612,ground:['#57ae3e','#2f8a3c','#93cf4c'],verge:'#74b53e',kerb:['#e2453f','#b5262c'],board:['#3a4a78','#28345a','#fff6e2'],fog:'#cfeec4',haze:[90,400],air:'#e2ffd8',bounce:'#86a84c',dust:[.86,.9,.62],grit:[[.56,.82,.26],[.86,.94,.46]]},
  {id:'field',at:796,ground:['#9ad43a','#6cb832','#d9e84e'],verge:'#a6dc42',kerb:['#e2453f','#b5262c'],board:['#3a4a78','#28345a','#fff6e2'],fog:'#cdebf7',haze:[160,600],air:'#e6f5ff',bounce:'#b6c05a',dust:[.94,.88,.6],grit:[[.6,.88,.26],[.84,.97,.44]]},
];
const LEN=count*step,order=[...ZONES].sort((a,b)=>a.at-b.at);
for(const z of ZONES){z.from=Math.round(z.at/step);const i=order.indexOf(z);z.next=order[(i+1)%order.length];z.span=Math.round((((z.next.at-z.at)%LEN+LEN)%LEN)/step);z.C=z.ground.map(c=>new T.Color(c));z.V=new T.Color(z.verge);}
const zoneOf=i=>{i=((i%count)+count)%count;for(const z of ZONES)if((i-z.from+count)%count<z.span)return z;return ZONES[0];};
const inside=(i,a,b)=>{a/=step;b/=step;i=((i%count)+count)%count;return a<=b?i>=a&&i<=b:i>=a||i<=b;}; // a~b는 m
// 두 구간이 만나는 곳은 넓이 w마디에 걸쳐 섞인다
const blend=(i,w=5)=>{const z=zoneOf(i),d=((i-z.from)%count+count)%count,left=z.span-d;if(d<w){const p=ZONES.find(q=>q.next===z);return [p,z,.5+.5*d/w];}if(left<w)return [z,z.next,.5-.5*left/w];return [z,z,0];};
const near=(x,z)=>{let b=0,best=1e9;for(let i=0;i<count;i++){const p=nodes[i],d=(p.x-x)**2+(p.z-z)**2;if(d<best){best=d;b=i;}}const n=nodes[b],side=(x-n.x)*Math.cos(n.a)-(z-n.z)*Math.sin(n.a);return {i:b,d:Math.sqrt(best),side};};
// 굽이 바깥쪽(+1 왼쪽, -1 오른쪽). 곧은 길은 0
const outer=i=>{let k=0;for(let j=-5;j<6;j++){const q=nodes[(i+j+count)%count].k;if(Math.abs(q)>Math.abs(k))k=q;}return Math.abs(k)>1/62?-Math.sign(k):0;};
// 절벽: 굽이 바깥에만 세운다. off는 난간에서 떨어진 거리. 카메라가 난간 밖 1.6m까지 나가므로 3m 넘게 띄운다.
const CLIFFS=[
  {a:134,b:300,side:1,h:7.5,off:3.6,kind:'blossom'},
  {a:318,b:398,side:-1,h:11,off:13,kind:'spring'},{a:384,b:436,side:1,h:10,off:12,kind:'spring'},
  {a:434,b:584,side:1,h:14,off:3.6,kind:'maple'},{a:462,b:502,side:-1,h:9,off:4.4,kind:'maple'},{a:578,b:624,side:-1,h:10,off:3.8,kind:'maple'},
];
const cliffTop=(c,i)=>{const d=((i*step-c.a)%LEN+LEN)%LEN,e=c.b-c.a-d;if(d<0||e<0)return 0;const t=clamp(Math.min(d,e)/14),q=t*t*(3-2*t);return c.h*q*(.86+.2*Math.sin(i*.31+c.h)+.1*Math.sin(i*.83));};
const cliffAt=(i,side)=>CLIFFS.find(c=>c.side===side&&inside(i,c.a,c.b));
return {ZONES,zoneOf,blend,near,outer,inside,CLIFFS,cliffTop,cliffAt,LEN};
};

window.createCourse=function(ctx){
'use strict';
const {scene,track,zones,H,env,add,lambert,std,scatter,at,moving,calm}=ctx,K=window.KartShapes,{T,TAU,mix,clamp,rnd,part,join,surface,paint,blob}=K,{TUNE}=window.Race;
const {nodes,count,step,length}=track,{ZONES,zoneOf,outer,CLIFFS,cliffTop}=zones,HALF=TUNE.half,EDGE=HALF+TUNE.verge,TILE=20,laps=Math.round(length/TILE),v=d=>d/length*laps;
const woodMat=std({roughness:.6});

// ---- 길을 따라 이어지는 면. rows: [옆 거리, 높이, 색], 함수면 마디마다 부른다 ----
function sweep(rows,{from=0,to=count,uv=null,flip=false,alpha=null}={}){
  const pos=[],col=[],tex=[],index=[],c=new T.Color();let w=0;
  for(let i=from;i<=to;i++){const n=nodes[((i%count)+count)%count],row=typeof rows==='function'?rows(i):rows;w=row.length;row.forEach(([s,h,k],j)=>{pos.push(...at(n,s,h));if(k&&k.isColor)c.copy(k);else c.set(k||'#ffffff');col.push(c.r,c.g,c.b);if(alpha)col.push(alpha(i,j));if(uv)tex.push(...uv(j/(w-1),i*step,s,h));});}
  for(let i=0;i<to-from;i++)for(let j=0;j<w-1;j++){const a=i*w+j;flip?index.push(a,a+1,a+w,a+1,a+w+1,a+w):index.push(a,a+w,a+1,a+1,a+w,a+w+1);}
  const g=new T.BufferGeometry();g.setAttribute('position',new T.Float32BufferAttribute(pos,3));g.setAttribute('color',new T.Float32BufferAttribute(col,alpha?4:3));if(uv)g.setAttribute('uv',new T.Float32BufferAttribute(tex,2));g.setIndex(index);g.computeVertexNormals();return g;
}
const CHUNK=44,pieces=z=>{const out=[];for(let a=0;a<z.span;a+=CHUNK)out.push([z.from+a,z.from+Math.min(z.span,a+CHUNK)]);return out;};

// ---- 바닥 그림 ----
const spot=paint(64,64,g=>{const s=g.createRadialGradient(32,32,0,32,32,32);s.addColorStop(0,'rgba(255,255,255,1)');s.addColorStop(1,'rgba(255,255,255,0)');g.fillStyle=s;g.fillRect(0,0,64,64);}).image;
const tinted={},dab=c=>tinted[c]??=(()=>{const q=document.createElement('canvas');q.width=q.height=64;const g=q.getContext('2d');g.drawImage(spot,0,0);g.globalCompositeOperation='source-in';g.fillStyle=c;g.fillRect(0,0,64,64);return q;})();
// 위아래가 이어지게 같은 것을 한 번 더 그린다
const loop=(h,y,r,f)=>{f(y);if(y<r)f(y+h);if(y>h-r)f(y-h);};
const soft=(g,h,x,y,rx,ry,c,a)=>{g.globalAlpha=a;loop(h,y,ry,Y=>g.drawImage(dab(c),x-rx,Y-ry,rx*2,ry*2));g.globalAlpha=1;};
const wash=(g,w,h,stops)=>{const s=g.createLinearGradient(0,0,w,0);for(const [t,c] of stops)s.addColorStop(t,c);g.fillStyle=s;g.fillRect(0,0,w,h);};
const ruts=(g,w,h,c,a)=>{for(const x of [.3,.41,.59,.7]){g.globalAlpha=a;g.drawImage(dab(c),0,31,64,1,w*x-38,0,76,h);}g.globalAlpha=1;};
const edgeward=()=>{const u=rnd()**2.2*.5;return rnd()<.5?u:1-u;};
const petal=(g,x,y,r,a,c)=>{g.save();g.translate(x,y);g.rotate(a);g.fillStyle='rgba(120,60,50,.18)';g.beginPath();g.ellipse(2,3,r,r*.62,0,0,TAU);g.fill();g.fillStyle=c;g.beginPath();g.moveTo(-r,0);g.bezierCurveTo(-r*.4,-r*.9,r*.8,-r*.7,r,-r*.12);g.lineTo(r*.72,0);g.lineTo(r,r*.12);g.bezierCurveTo(r*.8,r*.7,-r*.4,r*.9,-r,0);g.fill();g.restore();};
const leaf=(g,x,y,r,a,c)=>{g.save();g.translate(x,y);g.rotate(a);const star=(d,s)=>{g.fillStyle=s;g.beginPath();for(let i=0;i<5;i++){const q=i/5*TAU-Math.PI/2,k=r*(i===0?1.18:i===2||i===3?.8:1.02),c=Math.cos(q),e=Math.sin(q),wd=r*.3;g.moveTo(d,d);g.quadraticCurveTo(d+c*k*.5-e*wd*1.5,d+e*k*.5+c*wd*1.5,d+c*k,d+e*k);g.quadraticCurveTo(d+c*k*.5+e*wd*1.5,d+e*k*.5-c*wd*1.5,d,d);}g.fill();};star(2.5,'rgba(90,30,10,.25)');star(0,c);g.strokeStyle=c;g.lineWidth=2;g.beginPath();g.moveTo(0,r*.3);g.lineTo(r*.15,r*1.3);g.stroke();g.restore();};
const PAINT={
  // 넓적한 돌을 깐 마을길. 가운데에는 긴 돌이 한 줄로 놓인다.
  village(g,w,h){
    g.fillStyle='#a98360';g.fillRect(0,0,w,h);const tone=['#ead2ac','#e4c9a0','#eed8b4','#dfc299','#e8cfac','#e0c7a2'];
    const stone=(x,y,W,H2,c)=>{const j=()=>rnd(-4,4),q=[[x+j(),y+j()],[x+W+j(),y+j()],[x+W+j(),y+H2+j()],[x+j(),y+H2+j()]],r=16;loop(h,y,H2+20,Y=>{const o=Y-y;for(const [d,s] of [[4,'#8a6547'],[0,c]]){g.fillStyle=s;g.beginPath();q.forEach((p,i)=>{const n=q[(i+1)%4],m=q[(i+3)%4],a=Math.hypot(n[0]-p[0],n[1]-p[1]),b=Math.hypot(m[0]-p[0],m[1]-p[1]);g.lineTo(p[0]+(m[0]-p[0])/b*r,p[1]+o+d+(m[1]-p[1])/b*r);g.quadraticCurveTo(p[0],p[1]+o+d,p[0]+(n[0]-p[0])/a*r,p[1]+o+d+(n[1]-p[1])/a*r);});g.fill();}
      g.globalAlpha=.5;g.drawImage(dab('#fff8e4'),x+W*.08,y+o+H2*.06,W*.7,H2*.55);g.globalAlpha=1;});};
    const rows=11,rh=h/rows;for(let r=0;r<rows;r++)for(const [a,b] of [[.012,.42],[.58,.988]]){let x=w*a;while(x<w*b-8){let W=rnd(84,150);if(w*b-x-W<60)W=w*b-x;stone(x+4,r*rh+4,W-8,rh-9,tone[rnd(0,6)|0]);x+=W;}}
    const long=6;for(let r=0;r<long;r++)stone(w*.432,r*h/long+5,w*.136,h/long-11,r%2?'#fbeccb':'#f5e0b9');
    for(let i=0;i<46;i++)soft(g,h,rnd(0,w),rnd(0,h),rnd(60,150),rnd(70,170),i%2?'#fff0cc':'#a5704c',.13);ruts(g,w,h,'#8a5a3c',.12);
  },
  // 고운 흙길 위로 벚꽃잎이 쌓였다
  blossom(g,w,h){
    wash(g,w,h,[[0,'#dba06f'],[.1,'#eabb88'],[.35,'#f2cb9b'],[.5,'#f7d8ad'],[.65,'#f2cb9b'],[.9,'#eabb88'],[1,'#dba06f']]);
    for(let i=0;i<60;i++)soft(g,h,rnd(0,w),rnd(0,h),rnd(50,140),rnd(70,200),i%2?'#ffe9c8':'#c98a5e',.2);ruts(g,w,h,'#b8784e',.26);
    for(let i=0;i<60;i++)soft(g,h,edgeward()*w,rnd(0,h),rnd(40,110),rnd(60,170),'#ff9fc0',.2);
    for(let i=0;i<300;i++){const x=(i%8?edgeward():rnd())*w,y=rnd(0,h),r=rnd(6,11),a=rnd(0,TAU),c=['#ffd3e2','#ffe4ec'][i%2];loop(h,y,20,Y=>petal(g,x,Y,r,a,c));}
  },
  // 온천 위에 놓은 널다리
  spring(g,w,h){
    const tone=['#d79a5c','#c98a4e','#e2aa6c','#cf9156','#dca266'];let y=0;g.fillStyle='#6b3d24';g.fillRect(0,0,w,h);
    const W=[78,92,70,88,96,74,84,90,72,86,94,100];for(let i=0;i<W.length;i++){const b=W[i];const s=g.createLinearGradient(0,y,0,y+b);const c=tone[(i*3)%5];s.addColorStop(0,'#f1c288');s.addColorStop(.12,c);s.addColorStop(.86,c);s.addColorStop(1,'#a3683a');g.fillStyle=s;g.beginPath();g.roundRect(-6,y+3,w+12,b-6,7);g.fill();
      g.strokeStyle='rgba(120,68,34,.3)';g.lineWidth=2.5;for(let j=0;j<5;j++){const Y=y+b*(.2+j*.15);let x=rnd(-60,40);while(x<w){const l=rnd(90,320);g.beginPath();g.moveTo(x,Y);g.bezierCurveTo(x+l*.3,Y+rnd(-5,5),x+l*.7,Y+rnd(-5,5),x+l,Y);g.stroke();x+=l+rnd(20,90);}}
      for(const x of [.045,.955])for(const d of [.32,.68]){g.fillStyle='rgba(70,34,16,.6)';g.beginPath();g.arc(w*x,y+b*d+1,6,0,TAU);g.fill();g.fillStyle='#ffd98a';g.beginPath();g.arc(w*x-1,y+b*d-1,4,0,TAU);g.fill();}y+=b;}
    for(let i=0;i<34;i++)soft(g,h,rnd(0,w),rnd(0,h),rnd(60,170),rnd(60,160),i%2?'#fff0cc':'#8a4c2a',.16);
    for(let i=0;i<16;i++){const x=edgeward()*w,q=rnd(0,h),r=rnd(30,80);soft(g,h,x,q,r*1.5,r,'#7a4a34',.42);soft(g,h,x-6,q-6,r*.7,r*.4,'#d8fbff',.5);}ruts(g,w,h,'#7a4326',.14);
  },
  // 붉은 흙과 갈라진 바위, 단풍잎
  maple(g,w,h){
    wash(g,w,h,[[0,'#9c5a40'],[.1,'#b87658'],[.35,'#cd9070'],[.5,'#d9a183'],[.65,'#cd9070'],[.9,'#b87658'],[1,'#9c5a40']]);
    for(let i=0;i<64;i++)soft(g,h,rnd(0,w),rnd(0,h),rnd(50,150),rnd(60,190),i%2?'#ffd9b0':'#8f4a34',.2);
    for(let i=0;i<60;i++)soft(g,h,edgeward()*w,rnd(0,h),rnd(40,110),rnd(50,140),'#d9793f',.24);
    for(let i=0;i<50;i++){const x=rnd(.03,.97)*w,y=rnd(0,h),r=rnd(4,9);loop(h,y,16,Y=>{g.fillStyle='rgba(110,42,20,.45)';g.beginPath();g.ellipse(x+2,Y+3,r*1.2,r*.9,0,0,TAU);g.fill();g.fillStyle=i%3?'#f0b083':'#ffd0a4';g.beginPath();g.ellipse(x,Y,r*1.15,r*.8,0,0,TAU);g.fill();});}
    ruts(g,w,h,'#7d3219',.26);
    for(let i=0;i<130;i++){const x=(i%8?edgeward():rnd())*w,y=rnd(0,h),r=rnd(9,16),a=rnd(0,TAU),c=['#ef8a45','#f6b066'][i%2];loop(h,y,30,Y=>leaf(g,x,Y,r,a,c));}
  },
  // 이끼 낀 숲길에 디딤돌
  bamboo(g,w,h){
    wash(g,w,h,[[0,'#6c9a3c'],[.08,'#9cae55'],[.24,'#cdbd7c'],[.5,'#e2cf94'],[.76,'#cdbd7c'],[.92,'#9cae55'],[1,'#6c9a3c']]);
    for(let i=0;i<60;i++)soft(g,h,rnd(0,w),rnd(0,h),rnd(50,140),rnd(60,170),i%2?'#efe6a0':'#6d7a3a',.22);for(let i=0;i<46;i++)soft(g,h,edgeward()*w,rnd(0,h),rnd(40,120),rnd(50,130),'#4f8f34',.42);
    for(let i=0;i<30;i++){const x=(.5+(i%2?1:-1)*rnd(.05,.36))*w,y=(i+.5)/30*h,rx=rnd(40,66),ry=rnd(26,36);loop(h,y,60,Y=>{for(const [d,c,o] of [[7,'#6f6a3e',.75],[0,['#e6e2cc','#d6d4bc','#f0ebd4'][i%3],1]]){g.globalAlpha=o;g.fillStyle=c;g.beginPath();g.roundRect(x-rx,Y-ry+d,rx*2,ry*2,24);g.fill();}g.globalAlpha=.55;g.drawImage(dab('#ffffff'),x-rx*.8,Y-ry*.9,rx*1.2,ry);g.globalAlpha=1;});}
    ruts(g,w,h,'#8a7440',.2);for(let i=0;i<40;i++)soft(g,h,rnd(.08,.92)*w,rnd(0,h),rnd(18,46),rnd(20,52),'#fdf6a8',.42);
    for(let i=0;i<130;i++){const x=(i%8?edgeward():rnd())*w,y=rnd(0,h),l=rnd(12,22),a=rnd(0,TAU);g.fillStyle=['#b9cf62','#a3be52'][i%2];loop(h,y,30,Y=>{g.save();g.translate(x,Y);g.rotate(a);g.beginPath();g.moveTo(-l,0);g.quadraticCurveTo(0,-l*.22,l,0);g.quadraticCurveTo(0,l*.22,-l,0);g.fill();g.restore();});}
  },
  // 바퀴 자국만 흙이 드러난 풀길
  field(g,w,h){
    wash(g,w,h,[[0,'#7cc234'],[.2,'#96d53f'],[.5,'#abe04c'],[.8,'#96d53f'],[1,'#7cc234']]);
    for(let i=0;i<70;i++)soft(g,h,rnd(0,w),rnd(0,h),rnd(50,130),rnd(60,170),i%2?'#d5f27a':'#5fae30',.26);
    const wave=(y,s)=>16*Math.sin(y/h*TAU*2+s)+9*Math.sin(y/h*TAU*5+s*2.1)+5*Math.sin(y/h*TAU*13+s*3);
    for(const [x,s] of [[.285,0],[.715,2.2]])for(const [r,c] of [[88,'#6fa838'],[80,'#c99a5e'],[66,'#e6bd80'],[36,'#f0cf98']]){g.fillStyle=c;g.beginPath();for(let y=0;y<=h;y+=8)g.lineTo(w*x-r+wave(y,s+r*.01),y);for(let y=h;y>=0;y-=8)g.lineTo(w*x+r+wave(y,s+3+r*.01),y);g.fill();}
    for(const x of [.285,.715])for(let i=0;i<40;i++){const X=w*x+rnd(-58,58),y=rnd(6,h-6),r=rnd(3,7);g.fillStyle='rgba(150,96,52,.4)';g.beginPath();g.ellipse(X+1,y+2,r*1.2,r,0,0,TAU);g.fill();g.fillStyle='#fbe6bf';g.beginPath();g.ellipse(X,y,r,r*.8,0,0,TAU);g.fill();}
    g.lineCap='round';for(let i=0;i<900;i++){const x=rnd(0,w),y=rnd(16,h-4),d=Math.min(Math.abs(x/w-.285),Math.abs(x/w-.715));if(d<.085)continue;const l=rnd(7,16);g.strokeStyle=['#6fb82e','#c6ee66','#83c93a'][i%3];g.lineWidth=rnd(2,4);g.beginPath();g.moveTo(x,y);g.quadraticCurveTo(x+rnd(-3,3),y-l*.6,x+rnd(-6,6),y-l);g.stroke();}
    for(let i=0;i<56;i++){const u=rnd(),x=(i%2?.5+(u-.5)*.22:u<.5?u*.28:1-(1-u)*.28)*w,y=rnd(10,h-10),r=rnd(4,7);for(let j=0;j<5;j++){const a=j/5*TAU;g.fillStyle='#ffffff';g.beginPath();g.arc(x+Math.cos(a)*r,y+Math.sin(a)*r,r*.72,0,TAU);g.fill();}g.fillStyle='#ffc02e';g.beginPath();g.arc(x,y,r*.6,0,TAU);g.fill();}
  }
};
// 길섶이 바닥으로 번지는 가장자리. 위쪽(v)으로 이어지고 u=0이 풀 쪽이다.
const fringe=(base,light,dark,salt)=>paint(256,1024,(g,w,h)=>{K.reseed(salt);const line=(o,s)=>{const q=[];for(let y=0;y<=h;y+=8)q.push([w*(.53+o)+w*.1*Math.sin(y/h*TAU*3+s)+w*.06*Math.sin(y/h*TAU*8+s*2)+w*.035*Math.sin(y/h*TAU*21+s),y]);return q;};
  const fill=(q,c)=>{g.fillStyle=c;g.beginPath();g.moveTo(0,0);for(const [x,y] of q)g.lineTo(x,y);g.lineTo(0,h);g.fill();};fill(line(.045,salt),dark);fill(line(0,salt),base);fill(line(-.12,salt+1),light);
  for(let i=0;i<150;i++){const y=rnd(0,h),q=line(0,salt)[Math.min(128,y/8|0)][0]+rnd(-26,16),l=rnd(12,30);g.fillStyle=[base,light,base][i%3];loop(h,y,30,Y=>{g.beginPath();g.moveTo(q-14,Y-7);g.quadraticCurveTo(q+l*.5,Y-6,q+l,Y+rnd(-6,6));g.quadraticCurveTo(q+l*.4,Y+7,q-14,Y+7);g.fill();});}
  g.globalCompositeOperation='destination-out';const out=g.createLinearGradient(0,0,w*.36,0);out.addColorStop(0,'rgba(0,0,0,1)');out.addColorStop(1,'rgba(0,0,0,0)');g.fillStyle=out;g.fillRect(0,0,w*.36,h);g.globalCompositeOperation='source-over';},{repeat:true});
const grain=paint(512,512,(g,w,h)=>{g.fillStyle='#f0f2e2';g.fillRect(0,0,w,h);K.reseed(3);for(let i=0;i<70;i++){const x=rnd(0,w),r=rnd(30,80);for(const d of [-w,0,w])soft(g,h,x+d,(i*83)%h,r,r,i%2?'#ffffff':'#c2cf9e',.4);}g.lineCap='round';for(let i=0;i<620;i++){const x=rnd(8,w-8),y=rnd(14,h-4),l=rnd(6,14);g.strokeStyle=['#c4d6a0','#ffffff','#d6e4b4'][i%3];g.globalAlpha=.8;g.lineWidth=rnd(2,3.6);g.beginPath();g.moveTo(x,y);g.quadraticCurveTo(x+rnd(-2,2),y-l*.6,x+rnd(-6,6),y-l);g.stroke();}g.globalAlpha=1;},{repeat:true});
const pebble=paint(512,512,(g,w,h)=>{g.fillStyle='#e6ddcf';g.fillRect(0,0,w,h);K.reseed(9);for(let i=0;i<420;i++){const x=rnd(12,w-12),y=rnd(12,h-12),r=rnd(5,15),a=rnd(0,3);g.fillStyle='rgba(120,92,66,.35)';g.beginPath();g.ellipse(x+1,y+3,r*1.2,r*.85,a,0,TAU);g.fill();g.fillStyle=['#fffaf0','#e9dfd0','#d8cbb8','#f4ecdf'][i%4];g.beginPath();g.ellipse(x,y,r*1.15,r*.8,a,0,TAU);g.fill();}},{repeat:true});
// 온천물: 바닥 자갈 위로 그물 같은 빛이 일렁인다
const ripple=paint(512,512,(g,w,h)=>{g.fillStyle='#39c3c6';g.fillRect(0,0,w,h);K.reseed(12);for(let i=0;i<40;i++){const x=rnd(0,w);for(const d of [-w,0,w])soft(g,h,x+d,(i*97)%h,rnd(50,110),rnd(50,110),i%2?'#7fe6dc':'#1f9fb4',.45);}
  const N=7,q=[];for(let y=0;y<N;y++)for(let x=0;x<N;x++)q.push([(x+rnd(.15,.85))/N*w,(y+rnd(.15,.85))/N*h]);const P=(x,y)=>{const p=q[((y+N)%N)*N+(x+N)%N];return [p[0]+(x<0?-w:x>=N?w:0),p[1]+(y<0?-h:y>=N?h:0)];};
  for(const [lw,c] of [[13,'rgba(190,255,246,.22)'],[5,'rgba(235,255,252,.6)']]){g.strokeStyle=c;g.lineWidth=lw;g.lineCap='round';for(let y=-1;y<=N;y++)for(let x=-1;x<=N;x++)for(const [a,b] of [[1,0],[0,1],...((x*3+y*5+20)%4===0?[[1,1]]:[])]){const A=P(x,y),B=P(x+a,y+b),s=((x*7+y*11+99)%5-2)*9;g.beginPath();g.moveTo(...A);g.quadraticCurveTo((A[0]+B[0])/2+s,(A[1]+B[1])/2-s,...B);g.stroke();}}},{repeat:true});

// ---- 바닥, 턱, 길섶, 난간 ----
const EDGES={blossom:['#8ed14a','#b2e76a','#58a03a'],maple:['#c89f38','#edc75a','#8f5a26'],bamboo:['#64ab38','#94cf4e','#3a7030'],field:['#8bd038','#b8ec5e','#5aa02c']};
const kerbOf=z=>paint(64,256,g=>{for(const [y,a,b] of [[0,'#fffaf0','#e6d5ba'],[128,...z.kerb]]){const s=g.createLinearGradient(0,0,64,0);s.addColorStop(0,b);s.addColorStop(.3,a);s.addColorStop(.7,a);s.addColorStop(1,b);g.fillStyle=s;g.fillRect(0,y,64,128);g.fillStyle='rgba(60,20,10,.28)';g.fillRect(0,y,64,5);}},{repeat:true});
const flat=[];for(let j=0;j<=8;j++)flat.push([mix(-HALF,HALF,j/8),.1]);
const RAILS={blossom:['#eab06a','#b87438'],spring:['#f0563f','#b52a2c'],maple:['#a86a3c','#6e3d24'],bamboo:['#d3dd6a','#8aa83c']};
const water=new T.MeshStandardMaterial({map:ripple,roughness:.12,metalness:0,envMap:env,envMapIntensity:.55});
if(!calm)moving.push(t=>{ripple.offset.set(Math.sin(t*.23)*.12+t*.012,Math.cos(t*.19)*.12);});
const roadMats={};
ZONES.forEach((z,zi)=>{
  const mat=roadMats[z.id]=new T.MeshLambertMaterial({map:paint(1024,1024,(g,w,h)=>{K.reseed(80+zi);PAINT[z.id](g,w,h);},{repeat:true})}),kerbMat=std({vertexColors:false,map:kerbOf(z),roughness:.45});
  const soil=lambert({map:z.id==='village'?pebble:grain,side:T.DoubleSide}),edge=EDGES[z.id]&&new T.MeshLambertMaterial({map:fringe(...EDGES[z.id],zi+3),transparent:true,depthWrite:false,polygonOffset:true,polygonOffsetFactor:-1});
  for(const [a,b] of pieces(z)){
    add(sweep(flat,{from:a,to:b,uv:(u,d)=>[u,v(d)]}),mat);
    // 굽이와 마을에는 줄무늬 턱, 나머지는 풀이 길로 번진다
    const kerbs=[],fringes=[],verge=[],fence=[];
    for(const s of [-1,1]){
      const k=[[-.5,.06],[-.42,.17],[-.2,.23],[.2,.23],[.42,.17],[.5,.04]].map(([x,y])=>[s*(HALF+.05)+x,y]),wide=k.map(([x])=>[x,-.05]);
      const has=i=>!edge||outer(i)!==0;let run=null;
      for(let i=a;i<=b;i++){const on=has(i)&&i<b;if(on&&run===null)run=i;if(!on&&run!==null){kerbs.push(sweep(j=>edge&&(j===run||j===i)&&!has(j-1&&(j===run?j-1:j+1))?wide:k,{from:run,to:i,uv:(u,d)=>[u,d/length*Math.round(length/4.8)]}));run=null;}}
      if(edge)fringes.push(sweep([[s*(HALF+1.7),.125],[s*(HALF-1.3),.125]],{from:a,to:b,flip:s>0,uv:(u,d)=>[u,v(d)+(s>0?.37:0)]}));
      if(z.id!=='spring')verge.push(sweep(i=>{const [p,q,t]=zones.blend(i),c=(p.id==='spring'?q:q.id==='spring'?p:p).V.clone().lerp((q.id==='spring'?p:q).V,t);return [[s*(HALF-.1),.07,c.clone().multiplyScalar(.88)],[s*(HALF+1.6),.1,c],[s*(EDGE-.3),.1,c.clone().multiplyScalar(.94)],[s*(EDGE+1.2),.02,c.clone().multiplyScalar(.8)]];},{from:a,to:b,flip:s<0,uv:(u,d,x)=>[x/6,d/6]}));
      const r=RAILS[z.id];if(r)for(const [y,q] of [[.5,.13],[1.02,.16]]){const o=[];for(let j=0;j<=7;j++){const t=j/7*TAU;o.push([s*EDGE+Math.cos(t)*q*.62,y+Math.sin(t)*q,Math.sin(t)>.2?r[0]:r[1]]);}fence.push(sweep(o,{from:a,to:b,flip:true}));}
    }
    if(kerbs.length)add(join(kerbs),kerbMat);if(fringes.length)add(join(fringes),edge);if(verge.length)add(join(verge),soil);if(fence.length)add(join(fence),woodMat,{cast:true});
  }
});
// 구간이 바뀌는 곳: 앞 구간 바닥이 다음 구간 위로 옅어지며 겹친다. 널다리는 굵은 문턱으로 나눈다.
for(const z of ZONES){const b=z.from+z.span;if(z.id==='spring'||z.next.id==='spring'){add(sweep([[-HALF-.6,.02,'#8a4c2a'],[-HALF-.6,.2,'#e2aa6c'],[HALF+.6,.2,'#e2aa6c'],[HALF+.6,.02,'#8a4c2a']],{from:b-1,to:b,flip:false}),lambert({side:T.DoubleSide}));continue;}
  const m=roadMats[z.id].clone();Object.assign(m,{transparent:true,vertexColors:true,depthWrite:false,polygonOffset:true,polygonOffsetFactor:-1});const reach=7;add(sweep(flat.map(([s])=>[s,.108]),{from:b,to:b+reach,uv:(u,d)=>[u,v(d)],alpha:(i,j)=>clamp(1-(i-b)/reach+(i===b||i===b+reach?0:.22*Math.sin(j*2.3+i*1.7)))}),m);}

// ---- 난간 기둥과 담 ----
{
  const posts={};for(const id in RAILS)posts[id]=[];
  for(let i=0;i<count;i+=2){const z=zoneOf(i);if(!posts[z.id])continue;for(const s of [-1,1]){const p=at(nodes[i],s*EDGE);posts[z.id].push({x:p[0],y:p[1],z:p[2],r:nodes[i].a});}}
  const post=(body,ring,cap)=>join([part(new T.CylinderGeometry(.17,.2,1.5,9,1,true),{at:[0,.62,0],color:body,paint:(c,x,y)=>c.multiplyScalar(mix(.7,1.08,clamp(y)))}),part(new T.CylinderGeometry(.205,.205,.2,9,1,true),{at:[0,1.18,0],color:ring}),part(new T.SphereGeometry(.2,9,4,0,TAU,0,Math.PI/2),{at:[0,1.36,0],color:cap})]);
  scatter(post('#c17d3f','#ff7fae','#fff1d8'),std(),posts.blossom,{cast:true,far:150});scatter(post('#d2362f','#d2362f','#fff1d8'),std(),posts.spring,{cast:true,far:150});scatter(post('#8a5232','#ffb52e','#d8cfc4'),std(),posts.maple,{cast:true,far:150});scatter(post('#a9c24a','#5f8a2e','#e4f08a'),std(),posts.bamboo,{cast:true,far:150});
  // 마을: 돌 위에 흰 벽, 기와를 얹은 낮은 담. 꽃밭: 둥근 돌을 쌓은 돌담.
  const brick=paint(512,256,(g,w,h)=>{g.fillStyle='#fff3dc';g.fillRect(0,0,w,h);g.fillStyle='#8d7f78';g.fillRect(0,h*.45,w,h);K.reseed(6);for(let r=0;r<2;r++){let x=0;while(x<w){const W=Math.min(w-x,rnd(50,86));g.fillStyle=['#c9bcb0','#b8aba2','#d8ccc0'][rnd(0,3)|0];g.beginPath();g.roundRect(x+3,h*(.47+r*.27)+2,W-6,h*.25-4,14);g.fill();x+=W;}}for(let i=0;i<4;i++){const x=(i+.5)*w/4,y=h*.23;g.strokeStyle='#d98a5a';g.lineWidth=9;g.beginPath();g.arc(x,y,24,0,TAU);g.stroke();g.beginPath();g.moveTo(x-46,y);g.lineTo(x-26,y);g.moveTo(x+26,y);g.lineTo(x+46,y);g.stroke();}},{repeat:true});
  const rubble=paint(512,256,(g,w,h)=>{g.fillStyle='#7c7480';g.fillRect(0,0,w,h);K.reseed(16);for(let r=0;r<4;r++){let x=r%2?-20:0;while(x<w){const W=rnd(56,96),c=['#d9d2cc','#c4bcba','#e8e0d4','#b7b0b4'][rnd(0,4)|0];for(const d of [0,w]){g.fillStyle='#5f5868';g.beginPath();g.roundRect(x+3-d,r*64+6,W-5,58,24);g.fill();g.fillStyle=c;g.beginPath();g.roundRect(x+3-d,r*64+2,W-5,56,24);g.fill();g.globalAlpha=.6;g.drawImage(dab('#ffffff'),x+8-d,r*64+4,W*.6,30);g.globalAlpha=1;}x+=W;}}},{repeat:true});
  const V=ZONES[0],F=ZONES[5],face=std({map:brick,roughness:.8,side:T.DoubleSide}),pile=std({map:rubble,roughness:.85,side:T.DoubleSide});
  for(const [a,b] of pieces(V)){const wall=[],cap=[];for(const s of [-1,1]){const o=EDGE;for(const [x,f] of [[o,false],[o+.75,true]])wall.push(sweep([[s*x,0],[s*x,1.05]],{from:a,to:b,uv:(u,d)=>[d/4.4,u]}));
      cap.push(sweep([[s*(o-.28),.98,'#1f2a45'],[s*(o-.3),1.08,'#4a5b85'],[s*(o+.3),1.5,'#5d7098'],[s*(o+.375),1.56,'#7f93bb'],[s*(o+.45),1.5,'#5d7098'],[s*(o+1.05),1.08,'#4a5b85'],[s*(o+1.03),.98,'#1f2a45']],{from:a,to:b,flip:s<0}));}
    add(join(wall),face,{cast:true});add(join(cap),std({roughness:.45}),{cast:true});}
  for(const [a,b] of pieces(F)){const wall=[];for(const s of [-1,1])wall.push(sweep(i=>{const h=1.12+.1*Math.sin(i*1.9+s)+.06*Math.sin(i*4.1);return [[s*EDGE,0],[s*(EDGE+.03),h*.8],[s*(EDGE+.18),h],[s*(EDGE+.6),h],[s*(EDGE+.8),h*.7],[s*(EDGE+.85),0]];},{from:a,to:b,uv:(u,d)=>[d/4.2,u*2.1]}));add(join(wall),pile,{cast:true});}
  const tile=join([part(new T.CylinderGeometry(.11,.11,.86,7,1,true),{turn:[0,0,-Math.PI/2+.62],at:[-.33,1.35,0],color:'#6e82ac'}),part(new T.CylinderGeometry(.13,.13,.1,9),{turn:[0,0,-Math.PI/2+.62],at:[-.68,1.09,0],color:'#a9b6d6'})]),caps=[];
  for(let i=0;i<V.span*2;i++){const j=V.from+i/2,n=nodes[(j|0)%count],m=nodes[((j|0)+1)%count],f=j%1;for(const s of [-1,1]){const A=at(n,s*(EDGE+.375)),B=at(m,s*(EDGE+.375));caps.push({x:mix(A[0],B[0],f),y:mix(A[1],B[1],f),z:mix(A[2],B[2],f),r:n.a+(s<0?Math.PI:0)});}}
  scatter(tile,std({roughness:.45}),caps,{cell:110,far:110});
}
// ---- 온천물: 널다리 양옆에서 바위 기슭까지 ----
{const Z=ZONES[2];for(const [a,b] of pieces(Z)){const g=[];for(const s of [-1,1])g.push(sweep([[s*(HALF-.2),.03],[s*(EDGE+2),.03],[s*(EDGE+11),.03],[s*(EDGE+19),.03]],{from:a,to:b,flip:s<0}));const m=join(g),p=m.attributes.position,uv=[];for(let i=0;i<p.count;i++)uv.push(p.getX(i)/11,p.getZ(i)/11);m.setAttribute('uv',new T.Float32BufferAttribute(uv,2));m.deleteAttribute('color');add(m,water);}}

// ---- 굽이 바깥의 화살표 판: 구간 색을 따른다 ----
{
  const face=(z,dir)=>paint(256,128,g=>{const s=g.createLinearGradient(0,0,0,128);s.addColorStop(0,z.board[0]);s.addColorStop(1,z.board[1]);g.fillStyle=s;g.fillRect(0,0,256,128);g.fillStyle=z.board[2];g.fillRect(0,0,256,9);g.fillRect(0,119,256,9);
    for(const x of [0,128]){const q=[[30,24],[68,24],[104,64],[68,104],[30,104],[66,64]];for(const [d,c] of [[5,z.board[1]],[0,z.board[2]]]){g.fillStyle=c;g.beginPath();q.forEach(([u,y])=>g.lineTo(x+(dir>0?u:128-u),y+d));g.fill();}}},{repeat:true}),mats={};let i=0;
  while(i<count){const n=nodes[i];if(Math.abs(n.k)<1/46){i++;continue;}
    let j=i;const sign=Math.sign(n.k);while(j<count&&Math.abs(nodes[j].k)>1/60&&Math.sign(nodes[j].k)===sign)j++;
    if(j-i>4){const a=Math.max(0,i-3),b=Math.min(count,j+2),s=-sign,o=EDGE+.42,z=zoneOf((a+b)>>1),m=mats[z.id+s]??=std({vertexColors:false,map:face(z,s),roughness:.4});
      add(sweep([[s*(o-.1),1.62],[s*(o-.1),3.2]],{from:a,to:b,flip:s<0,uv:(u,d)=>[d/5.2*(s>0?1:-1),u]}),m,{cast:true});
      add(sweep([[s*(o-.16),3.2,z.board[2]],[s*(o+.25),3.2,z.board[2]],[s*(o+.25),3.2,z.board[1]],[s*(o+.25),1.6,z.board[1]],[s*(o-.16),1.6,z.board[1]]],{from:a,to:b,flip:s<0}),woodMat);
      const legs=[];for(let q=a;q<=b;q+=4)legs.push(part(new T.CylinderGeometry(.13,.15,3.4,8),{at:at(nodes[q%count],s*(o+.34),1.6),color:z.board[1]}));add(join(legs),woodMat,{cast:true});}
    i=j+1;}
}

// ---- 절벽: 붓자국이 있는 바위벽 ----
const rockTex=paint(1024,1024,(g,w,h)=>{g.fillStyle='#978ca6';g.fillRect(0,0,w,h);K.reseed(27);const NX=5,NY=5,cells=[];for(let r=0;r<NY;r++)for(let c=0;c<NX;c++)cells.push([(c+(r%2)*.5+rnd(-.16,.16))/NX*w,(r+.5+rnd(-.14,.14))/NY*h,rnd(.86,1.16),Array.from({length:7},()=>rnd(.8,1.12)),r]);
  for(const [x,y,k,wob] of cells){const rx=w/NX*.62*k,ry=h/NY*.66*k,hue=['#ece7ea','#ddd6de','#f4efee','#d3cad6'][rnd(0,4)|0],P=wob.map((q,i)=>{const a=i/7*TAU+.3,f=t=>Math.sign(t)*Math.abs(t)**.7;return [f(Math.cos(a))*rx*q,f(Math.sin(a))*ry*q];});
    for(const X of [x-w,x,x+w])for(const Y of [y-h,y,y+h]){if(X<-rx*1.4||X>w+rx*1.4||Y<-ry*1.4||Y>h+ry*1.4)continue;const path=(o,k2)=>{g.beginPath();P.forEach((q,i)=>{const n=P[(i+1)%7],m=[(q[0]+n[0])/2,(q[1]+n[1])/2],l=P[(i+6)%7],b=[(q[0]+l[0])/2,(q[1]+l[1])/2];if(!i)g.moveTo(X+mix(b[0],q[0],.45)*k2,Y+o+mix(b[1],q[1],.45)*k2);g.quadraticCurveTo(X+q[0]*k2,Y+o+q[1]*k2,X+mix(m[0],q[0],.45)*k2,Y+o+mix(m[1],q[1],.45)*k2);const nn=mix(m[0],n[0],.45),ny=mix(m[1],n[1],.45);g.lineTo(X+nn*k2,Y+o+ny*k2);});g.closePath();};
      g.fillStyle='rgba(84,70,104,.5)';path(9,1.03);g.fill();const t=g.createLinearGradient(X-rx*.3,Y-ry,X+rx*.3,Y+ry);t.addColorStop(0,'#ffffff');t.addColorStop(.28,hue);t.addColorStop(.72,hue);t.addColorStop(1,'#a99db4');g.fillStyle=t;path(0,1);g.fill();
      g.save();g.clip();g.globalAlpha=.5;g.drawImage(dab('#ffffff'),X-rx*.9,Y-ry*1.1,rx*1.2,ry*.8);g.globalAlpha=.28;g.drawImage(dab('#7d6e92'),X-rx*.1,Y+ry*.2,rx*1.3,ry*1.1);g.restore();g.globalAlpha=1;}}
},{repeat:true});
const rockMat=lambert({map:rockTex,side:T.DoubleSide,color:new T.Color(1.22,1.22,1.22)});
const turf=lambert({map:grain,side:T.DoubleSide});
const TINT={blossom:['#a79bbb','#efe2e4','#8ed14a','#5fa53c'],spring:['#7899a4','#d8e8e0','#74c25a','#3f8f4c'],maple:['#a8666a','#f6cda4','#dcae42','#a87a2c']};
const hash=(a,b=0)=>{const s=Math.sin(a*12.9898+b*78.233)*43758.5453;return s-Math.floor(s);};
for(const c of CLIFFS){const [lo,hi,grass,shade]=TINT[c.kind].map(q=>new T.Color(q)),a=Math.round(c.a/step),b=Math.round(c.b/step),VS=[0,.16,.34,.52,.7,.86,.97];
  const rows=i=>{const n=nodes[i%count],top=cliffTop(c,i),col=Math.floor((i+hash(i>>3)*2)/3.4),out=[],base=EDGE+c.off,push=(1-clamp(top/c.h*1.4))*1.5;
      VS.forEach((q,j)=>{const ledge=hash(col,j>>1)*1.5+hash(col)*1.3,s=base+push+q*2.6+ledge+(j%2?.35:0),k=clamp(q*.85+hash(col,j)*.28);out.push([c.side*s,q*top-(q===0?1.2:0),lo.clone().lerp(hi,k).multiplyScalar(.9+.2*hash(col,9))]);});
      const lip=base+push+2.2+hash(col)*1.3;const hang=.35+hash(i,4)*.75;out.push([c.side*(lip-.45),top-hang,shade],[c.side*(lip-.3),top+.25,grass],[c.side*(lip+.9),top+.62,grass],[c.side*(lip+3),top+.8,grass],[c.side*(lip+9),top+.6,grass],[c.side*(lip+17),Math.min(top*.6,top)-1.5,shade]);return out;},cut=VS.length+1;
  for(let f=a;f<b;f+=36){const t=Math.min(b,f+36),o={from:f,to:t,flip:c.side<0};add(sweep(i=>rows(i).slice(0,cut),{...o,uv:(u,d,s,h)=>[d/13,h/13]}),rockMat,{cast:true});add(sweep(i=>rows(i).slice(VS.length),{...o,uv:(u,d,s)=>[s/6,d/6]}),turf,{cast:true});}
}
return {sweep,rockMat,rockTex,water,hash,dab,TINT};
};
