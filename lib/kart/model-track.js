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

window.createCourse=function*(ctx){
'use strict';
const {scene,track,zones,H,env,add,lambert,std,scatter,at,moving,calm}=ctx,K=window.KartShapes,{T,TAU,mix,clamp,rnd,part,join,surface,paint,blob}=K,{TUNE}=window.Race;
const {nodes,count,step,length}=track,{ZONES,zoneOf,outer,CLIFFS,cliffTop}=zones,HALF=TUNE.half,EDGE=HALF+TUNE.verge,TILE=20,laps=Math.round(length/TILE),v=d=>d/length*laps;
const woodMat=std({roughness:.6});
// 모량여관 | 직접 만든 반복 무늬를 한 번 그린다. 별도 이미지 로딩이나 프레임별 연산이 없다.
function innSurface(paint,w,h,draw,name){
  const texture=paint(w,h,(g,W,H)=>{
    const image=g.createImageData(W,H), data=image.data;
    const byte=v=>Math.round(Math.min(255,Math.max(0,v)));
    const set=(x,y,rgb,light=0)=>{
      const p=(y*W+x)*4;
      data[p]=byte((rgb>>16)+light);
      data[p+1]=byte(((rgb>>8)&255)+light);
      data[p+2]=byte((rgb&255)+light);
      data[p+3]=255;
    };
    // 로컬 좌표 해시. 게임의 난수 발생기를 사용하지 않는다.
    const noise=(x,y)=>{
      let a=Math.imul(x,374761393)+Math.imul(y,668265263)|0;
      a=Math.imul(a^(a>>>13),1274126177);
      return ((a^(a>>>16))>>>0)/4294967296-.5;
    };
    draw(W,H,set,noise);
    g.putImageData(image,0,0);
  },{repeat:true});
  texture.name='Moryang/'+name;
  return texture;
}
// 01 | 회청색 아스팔트. 가로는 노폭, 세로는 게임의 TILE 한 주기다.
// 6개 구간이 같은 그림을 공유한다. 마을부터 꽃밭까지 빛깔만 조금씩 바꾼다.
function innRoad(paint){
  const tint={village:0xfff9f5,blossom:0xfff4ff,spring:0xe1f9ff,
              maple:0xffefdf,bamboo:0xe5fff8,field:0xf6fbff};
  const map=innSurface(paint,1024,1024,(W,H,set,noise)=>{
    const sq=x=>x*x;
    const across=Array.from({length:W},(_,x)=>{
      const u=Math.abs((x+.5)/W-.5)*2;
      // 넓게 번지는 타이어 광택. 드리프트 자국은 게임에서 원래 그리는 것을 사용한다.
      const band=t=>Math.exp(-sq((u-t)/.054));
      return 5*(1-u*u)-11*u**8-3.3*(band(.29)+band(.65))
          +1.4*band(.46)+noise(x,36)*1.5;
    });
    for(let y=0;y<H;y++){
      const phase=(y+.5)/H*Math.PI*2;
      const a=Math.sin(phase),b=Math.sin(phase*3+1.5);
      const dash=Math.abs((y%512)-255.5);
      for(let x=0;x<W;x++){
        const side=Math.min(x,W-1-x), center=Math.abs(x+.5-W*.5);
        const small=noise(x,y)*5.0+noise(x>>1,y>>1)*3;
        const tone=across[x]+a*(x/W-.5)*2.4+b*1.2+small;
        let c=0x626b80, light=tone;
        // 바깥 고무 이음, 노란 실선, 안쪽 흰 반사선.
        if(side<30){c=0x384460;light=small-6+side*.26;}
        else if(side<33){c=0x26334d;light=small;}
        else if(side<46){c=side===33?0xffeea0:side===45?0xd99126:0xffc342;light=small;}
        else if(side<52){c=0x414e69;light=small;}
        else if(side<57){c=0xe9f7ff;light=small;}
        else if(side<60){c=0x424e64;light=small;}
        if(center<11&&dash<116){
          const edge=Math.min(10.5-center,115.5-dash);
          c=edge<1?0xbec6d2:0xf5f6f9;light=small*1.2;
        }
        set(x,y,c,light);
      }
    }
  },'road');
  return id=>new T.MeshLambertMaterial({map,color:tint[id]});
}
// 02 | 적백 연석. 기존 블록 수와 폭, 굽이에만 나타나는 조건은 그대로다.
function innCurb(paint){
  return innSurface(paint,128,512,(W,H,set,noise)=>{
    for(let y=0;y<H;y++)for(let x=0;x<W;x++){
      const red=y>=H/2, d=y%256, k=Math.min(x,W-1-x);
      const grit=noise(x,y)*4+noise(x>>2,y>>2)*2;
      let c=red?0xf33146:0xf8fbff, v=grit;
      // 두 어깨 각도에 맞춘 도색. 좌우 연석에 한 장을 공용한다.
      if(k<8)c=red?0x8c1837:0x808eaa;
      else if(k<24){c=red?0xc01b39:0xb2c7df;v+=(k-18)*1.35;}
      else if(k<26)c=red?0xa31237:0x809abc;
      else if(k<31)c=red?0xff9382:0xffffff;
      else if(k<51){c=red?0xff4851:0xe4edfa;v-=(50-k)*.55;}
      else if(k<54)c=red?0xff7867:0xffffff;
      if(d<3){c=0x3a3850;v=0;}
      else if(d<7)v+=red?38:16;
      else if(d>250)v-=(d-250)*6;
      // 윗면의 작은 고정 볼트 한 쌍.
      const p=(x-63.5)**2+(Math.min(d,255-d)-23)**2;
      if(p<31)c=red?0xbb1832:0xaebed6;
      if(p<15)c=red?0xff6871:0xf2f8ff;
      set(x,y,c,v);
    }
  },'curb');
}
// 03 | 마을 기와 담, 꽃밭 돌담, 나머지 구간의 2단 난간을 같은 계열로 칠한다.
// 둥근 캡과 얇은 금색 띠, 매화 표식은 모량여관 전용 장식이다.
function* innGuard(paint){
  const palette={
    // 난간 몸체, 금속 띠, 둥근 덮개, 위쪽 레일의 은은한 반사색
    blossom:['#2d55ba','#ff79a2','#fff1fc','#fff5ff'],
    spring: ['#1653a6','#44e2fc','#ebffff','#dffaff'],
    maple:  ['#334996','#ff843b','#fff3d1','#fff5e8'],
    bamboo: ['#176493','#32dfbd','#eeffed','#dafff6']
  };
  // 한 장의 위아래 절반을 두 레일에 나눠 쓴다. 중앙 금색 반사판은 기둥과 엇갈린다.
  const bars=innSurface(paint,512,128,(W,H,set,noise)=>{
    for(let y=0;y<H;y++)for(let x=0;x<W;x++){
      const j=y%64,top=y<64, d=Math.abs(x-255.5);
      let c=top?0xf1f8ff:0x3070d0;
      if(j<10)c=top?0xffffff:0x6cbcff;
      else if(j<15)c=top?0xcdeaff:0x408fea;
      else if(j>=54)c=0x193570;
      else if(j>45)c=top?0x60c6fa:0x204d9a;
      const cut=d+(j-32)*.74;
      if(cut>196&&j>=9&&j<=54)c=top?0x2672db:0xe1f1fc;
      if(cut>180&&cut<191&&j>=9&&j<=54)c=top?0x47bfff:0xffffff;
      const e=Math.max(d-33,Math.abs(j-31.5)-12);
      if(top&&e<3)c=0x274995;
      if(top&&e<0)c=j<27?0xffed90:0xffac24;
      if(x<3)c=0x193662;
      if(x>=3&&x<6)c=0xa8d9ff;
      set(x,y,c,noise(x,y)*1.4);
    }
  },'guardrail_bars');
  const panel=(field)=>innSurface(paint,1024,256,(W,H,set,noise)=>{
    for(let y=0;y<H;y++)for(let x=0;x<W;x++){
      const d=Math.abs(x+.5-W/2),e=512-d;
      let c=field?0xf7ffff:0xf5f8ff,light=noise(x,y)*2;
      // 파란 하단, 그늘진 이음, 노란 반사 띠, 흰색 에나멜.
      if(y<13)c=0x243e78;
      else if(y<24)c=0x6edfff;
      else if(y<33)c=0xfaffff;
      else if(y<49)c=0xbfd8f6;
      else if(y<157)light-=(y-49)*.18;
      else if(y<165)c=0x6594c7;
      else if(y<173)c=0x173e81;
      else if(y<190)c=y<178?0xffed89:0xffb323;
      else if(y<237){c=field?0x22799e:0x2354ab;light-=(y-190)*.51;}
      else c=0x182e57;
      if(y>=24&&y<165){
        const cut=d+(y-93)*.74;
        if(cut<152)c=field?0x0d89a0:0x2b68d1;
        if(cut>=152&&cut<169)c=field?0x22cebd:0x45c6ff;
        if(cut>=177&&cut<189)c=field?0x23ae9d:0x3f8aff;
        if(cut>423)c=field?0x13859c:0x2655af;
        if(cut>399&&cut<410)c=field?0x42dbb1:0x7ecfff;
      }
      if(d<66&&Math.abs(y-96)<66){
        const dx=x-511.5,dy=y-96,r2=dx*dx+dy*dy;
        if(r2<60*60)c=0x184081;
        if(r2<56*56)c=0xffd467;
        if(r2<51*51)c=field?0x117f9d:0x20489a;
        // 다섯 꽃잎
        for(let i=0;i<5;i++){
          const a=i*Math.PI*.4,tx=dx-24*Math.sin(a),ty=dy+24*Math.cos(a);
          if(tx*tx+ty*ty<17*17)c=field?0xe8fff5:0xffecf3;
        }
        if(r2<15*15)c=0xffb132;
        if(r2<10*10)c=0xffed81;
      }
      const bolt=(e-29)**2+(Math.abs(y-102)-40)**2;
      if(bolt<82)c=0x122e60;
      if(bolt<42)c=0xb8e5ff;
      if(e<6)c=0x162c51;
      else if(e<10)c=0x6a9ed5;
      set(x,y,c,light);
    }
  },field?'guardrail_field':'guardrail_village');
  yield;const village=panel(false);yield;const field=panel(true);yield;
  return {palette,bars,village,field};
}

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
// 길섶이 바닥으로 번지는 가장자리. 위쪽(v)으로 이어지고 u=0이 풀 쪽이다.
const fringe=(base,light,dark,salt)=>paint(256,1024,(g,w,h)=>{K.reseed(salt);const line=(o,s)=>{const q=[];for(let y=0;y<=h;y+=8)q.push([w*(.53+o)+w*.1*Math.sin(y/h*TAU*3+s)+w*.06*Math.sin(y/h*TAU*8+s*2)+w*.035*Math.sin(y/h*TAU*21+s),y]);return q;};
  const fill=(q,c)=>{g.fillStyle=c;g.beginPath();g.moveTo(0,0);for(const [x,y] of q)g.lineTo(x,y);g.lineTo(0,h);g.fill();};fill(line(.045,salt),dark);fill(line(0,salt),base);fill(line(-.12,salt+1),light);
  for(let i=0;i<150;i++){const y=rnd(0,h),q=line(0,salt)[Math.min(128,y/8|0)][0]+rnd(-26,16),l=rnd(12,30);g.fillStyle=[base,light,base][i%3];loop(h,y,30,Y=>{g.beginPath();g.moveTo(q-14,Y-7);g.quadraticCurveTo(q+l*.5,Y-6,q+l,Y+rnd(-6,6));g.quadraticCurveTo(q+l*.4,Y+7,q-14,Y+7);g.fill();});}
  g.globalCompositeOperation='destination-out';const out=g.createLinearGradient(0,0,w*.36,0);out.addColorStop(0,'rgba(0,0,0,1)');out.addColorStop(1,'rgba(0,0,0,0)');g.fillStyle=out;g.fillRect(0,0,w*.36,h);g.globalCompositeOperation='source-over';},{repeat:true});
yield;
const grain=paint(512,512,(g,w,h)=>{g.fillStyle='#f0f2e2';g.fillRect(0,0,w,h);K.reseed(3);for(let i=0;i<70;i++){const x=rnd(0,w),r=rnd(30,80);for(const d of [-w,0,w])soft(g,h,x+d,(i*83)%h,r,r,i%2?'#ffffff':'#c2cf9e',.4);}g.lineCap='round';for(let i=0;i<620;i++){const x=rnd(8,w-8),y=rnd(14,h-4),l=rnd(6,14);g.strokeStyle=['#c4d6a0','#ffffff','#d6e4b4'][i%3];g.globalAlpha=.8;g.lineWidth=rnd(2,3.6);g.beginPath();g.moveTo(x,y);g.quadraticCurveTo(x+rnd(-2,2),y-l*.6,x+rnd(-6,6),y-l);g.stroke();}g.globalAlpha=1;},{repeat:true});
yield;
const pebble=paint(512,512,(g,w,h)=>{g.fillStyle='#e6ddcf';g.fillRect(0,0,w,h);K.reseed(9);for(let i=0;i<420;i++){const x=rnd(12,w-12),y=rnd(12,h-12),r=rnd(5,15),a=rnd(0,3);g.fillStyle='rgba(120,92,66,.35)';g.beginPath();g.ellipse(x+1,y+3,r*1.2,r*.85,a,0,TAU);g.fill();g.fillStyle=['#fffaf0','#e9dfd0','#d8cbb8','#f4ecdf'][i%4];g.beginPath();g.ellipse(x,y,r*1.15,r*.8,a,0,TAU);g.fill();}},{repeat:true});
// 온천물: 바닥 자갈 위로 그물 같은 빛이 일렁인다
yield;
const ripple=paint(512,512,(g,w,h)=>{g.fillStyle='#39c3c6';g.fillRect(0,0,w,h);K.reseed(12);for(let i=0;i<40;i++){const x=rnd(0,w);for(const d of [-w,0,w])soft(g,h,x+d,(i*97)%h,rnd(50,110),rnd(50,110),i%2?'#7fe6dc':'#1f9fb4',.45);}
  const N=7,q=[];for(let y=0;y<N;y++)for(let x=0;x<N;x++)q.push([(x+rnd(.15,.85))/N*w,(y+rnd(.15,.85))/N*h]);const P=(x,y)=>{const p=q[((y+N)%N)*N+(x+N)%N];return [p[0]+(x<0?-w:x>=N?w:0),p[1]+(y<0?-h:y>=N?h:0)];};
  for(const [lw,c] of [[13,'rgba(190,255,246,.22)'],[5,'rgba(235,255,252,.6)']]){g.strokeStyle=c;g.lineWidth=lw;g.lineCap='round';for(let y=-1;y<=N;y++)for(let x=-1;x<=N;x++)for(const [a,b] of [[1,0],[0,1],...((x*3+y*5+20)%4===0?[[1,1]]:[])]){const A=P(x,y),B=P(x+a,y+b),s=((x*7+y*11+99)%5-2)*9;g.beginPath();g.moveTo(...A);g.quadraticCurveTo((A[0]+B[0])/2+s,(A[1]+B[1])/2-s,...B);g.stroke();}}},{repeat:true});

// ---- 바닥, 턱, 길섶, 난간 ----
const EDGES={blossom:['#8ed14a','#b2e76a','#58a03a'],maple:['#c89f38','#edc75a','#8f5a26'],bamboo:['#64ab38','#94cf4e','#3a7030'],field:['#8bd038','#b8ec5e','#5aa02c']};
const innBlock=innCurb(paint),kerbOf=()=>innBlock;
const flat=[];for(let j=0;j<=8;j++)flat.push([mix(-HALF,HALF,j/8),.1]);
yield;
const innRails=yield* innGuard(paint),RAILS=innRails.palette,railFinish=std({map:innRails.bars,roughness:.36,metalness:.04});
const water=new T.MeshStandardMaterial({map:ripple,roughness:.12,metalness:0,envMap:env,envMapIntensity:.55});
if(!calm)moving.push(t=>{ripple.offset.set(Math.sin(t*.23)*.12+t*.012,Math.cos(t*.19)*.12);});
const roadMats={},innAsphalt=innRoad(paint);
for(const [zi,z] of ZONES.entries()){
  yield .3+.4*zi/ZONES.length;
  const mat=roadMats[z.id]=innAsphalt(z.id),kerbMat=std({vertexColors:false,map:kerbOf(z),roughness:.52});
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
      const r=RAILS[z.id];if(r)for(const [y,q] of [[.5,.13],[1.02,.16]]){const o=[];for(let j=0;j<=7;j++){const t=j/7*TAU;o.push([s*EDGE+Math.cos(t)*q*.62,y+Math.sin(t)*q,y>.8?r[3]:"#f1f6ff"]);}fence.push(sweep(o,{from:a,to:b,flip:true,uv:(u,d,x,h)=>[d/(step*2),(y>.8?.75:.25)+.235*(h-y)/q]}));}
    }
    if(kerbs.length)add(join(kerbs),kerbMat);if(fringes.length)add(join(fringes),edge);if(verge.length)add(join(verge),soil);if(fence.length)add(join(fence),railFinish,{cast:true});
  }
}
yield .7;
// 구간이 바뀌는 곳: 앞 구간 바닥이 다음 구간 위로 옅어지며 겹친다. 널다리는 굵은 문턱으로 나눈다.
for(const z of ZONES){const b=z.from+z.span;if(z.id==='spring'||z.next.id==='spring'){add(sweep([[-HALF-.6,.02,'#35435a'],[-HALF-.6,.2,'#8294aa'],[HALF+.6,.2,'#8294aa'],[HALF+.6,.02,'#35435a']],{from:b-1,to:b,flip:false}),lambert({side:T.DoubleSide}));continue;}
  const m=roadMats[z.id].clone();Object.assign(m,{transparent:true,vertexColors:true,depthWrite:false,polygonOffset:true,polygonOffsetFactor:-1});const reach=7;add(sweep(flat.map(([s])=>[s,.108]),{from:b,to:b+reach,uv:(u,d)=>[u,v(d)],alpha:(i,j)=>clamp(1-(i-b)/reach+(i===b||i===b+reach?0:.22*Math.sin(j*2.3+i*1.7)))}),m);}

// ---- 난간 기둥과 담 ----
{
  const posts={};for(const id in RAILS)posts[id]=[];
  for(let i=0;i<count;i+=2){const z=zoneOf(i);if(!posts[z.id])continue;for(const s of [-1,1]){const p=at(nodes[i],s*EDGE);posts[z.id].push({x:p[0],y:p[1],z:p[2],r:nodes[i].a});}}
  const post=(body,ring,cap)=>join([part(new T.CylinderGeometry(.17,.2,1.5,9,1,true),{at:[0,.62,0],color:body,paint:(c,x,y)=>c.multiplyScalar(mix(.7,1.08,clamp(y)))}),part(new T.CylinderGeometry(.205,.205,.2,9,1,true),{at:[0,1.18,0],color:ring}),part(new T.SphereGeometry(.2,9,4,0,TAU,0,Math.PI/2),{at:[0,1.36,0],color:cap})]);
  for(const id of Object.keys(RAILS))scatter(post(...RAILS[id].slice(0,3)),std({roughness:.38}),posts[id],{cast:true,far:150});
  // 마을: 돌 위에 흰 벽, 기와를 얹은 낮은 담. 꽃밭: 둥근 돌을 쌓은 돌담.
  const brick=innRails.village;
  const rubble=innRails.field;
  const V=ZONES[0],F=ZONES[5],face=std({map:brick,roughness:.4,side:T.DoubleSide}),pile=std({map:rubble,roughness:.46,side:T.DoubleSide});
  for(const [a,b] of pieces(V)){const wall=[],cap=[];for(const s of [-1,1]){const o=EDGE;for(const [x,f] of [[o,false],[o+.75,true]])wall.push(sweep([[s*x,0],[s*x,1.05]],{from:a,to:b,uv:(u,d)=>[d/4.4,u]}));
      cap.push(sweep([[s*(o-.28),.98,'#172e69'],[s*(o-.3),1.08,'#1f58b7'],[s*(o+.3),1.5,'#277ee2'],[s*(o+.375),1.56,'#7ad7ff'],[s*(o+.45),1.5,'#277ee2'],[s*(o+1.05),1.08,'#1f58b7'],[s*(o+1.03),.98,'#172e69']],{from:a,to:b,flip:s<0}));}
    add(join(wall),face,{cast:true});add(join(cap),std({roughness:.45}),{cast:true});}
  for(const [a,b] of pieces(F)){const wall=[];for(const s of [-1,1])wall.push(sweep(i=>{const h=1.12+.1*Math.sin(i*1.9+s)+.06*Math.sin(i*4.1);return [[s*EDGE,0],[s*(EDGE+.03),h*.8],[s*(EDGE+.18),h],[s*(EDGE+.6),h],[s*(EDGE+.8),h*.7],[s*(EDGE+.85),0]];},{from:a,to:b,uv:(u,d)=>[d/4.2,[.006,.794,.992,.992,.701,.006][Math.round(u*5)]]}));add(join(wall),pile,{cast:true});}
  const tile=join([part(new T.CylinderGeometry(.11,.11,.86,7,1,true),{turn:[0,0,-Math.PI/2+.62],at:[-.33,1.35,0],color:'#539ff2'}),part(new T.CylinderGeometry(.13,.13,.1,9),{turn:[0,0,-Math.PI/2+.62],at:[-.68,1.09,0],color:'#ffce54'})]),caps=[];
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
