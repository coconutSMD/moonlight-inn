// 숲길 트랙의 풍경. 하늘, 땅, 등불, 여관, 출발 문, 온천, 응원하는 손님. 길은 model-track.js, 나무와 소품은 model-nature.js.
window.createWorld=function*(scene,track,crowd,env,H,road,calm,air){
'use strict';
const K=window.KartShapes,{T,TAU,mix,clamp,smooth,rnd,part,join,loft,lathe,tube,rounded,surface,blob,paint}=K,{TUNE,pointAt}=window.Race;
const {nodes,count,step,length}=track,EDGE=TUNE.half+TUNE.verge,HALF=TUNE.half,V=new T.Vector3(),Q=new T.Quaternion(),E=new T.Euler(),S=new T.Vector3(),M=new T.Matrix4();
const lambert=(o={})=>new T.MeshLambertMaterial({vertexColors:true,...o}),std=(o={})=>new T.MeshStandardMaterial({vertexColors:true,roughness:.7,envMap:env,envMapIntensity:.45,...o});
const add=(geo,mat,{cast=false,get=true,to=scene}={})=>{const m=new T.Mesh(geo,mat);m.castShadow=cast;m.receiveShadow=get;to.add(m);return m;};
const zones=window.courseZones(track);
// 03 | 모량여관 표지용 도형. 색은 0xRRGGBB, 좌표는 원화 기준이다.
// 같은 함수를 게임 캔버스와 PNG 내보내기에 사용한다. 외부 이미지와 웹폰트는 필요 없다.
function innInk(paint,name,W,H,scale,repeat,draw){
  const tex=paint(W*scale,H*scale,(g,w,h)=>{
    const image=g.createImageData(w,h), d=image.data;
    const mix=(a,b,t)=>{t=Math.min(1,Math.max(0,t));const s=1-t;
      return Math.round((a>>16)*s+(b>>16)*t)<<16|Math.round((a>>8&255)*s+(b>>8&255)*t)<<8|Math.round((a&255)*s+(b&255)*t);};
    const grad=(a,b,c,e)=>y=>mix(c,e,(y-a)/(b-a));
    const i=v=>Math.ceil(v*scale-.5);
    function span(y,l,r,col){
      if(y<0||y>=h)return;
      const c=typeof col==='function'?col((y+.5)/scale):col;
      const a=Math.max(0,i(l)),b=Math.min(w,i(r)),R=c>>16,G=c>>8&255,B=c&255;
      let p=(y*w+a)*4;
      for(let x=a;x<b;x++,p+=4){d[p]=R;d[p+1]=G;d[p+2]=B;d[p+3]=255;}
    }
    function rect(x,y,a,b,c,r=0){
      for(let v=Math.max(0,i(y));v<Math.min(h,i(y+b));v++){
        let t=(v+.5)/scale-y,k=Math.max(0,r-t,r-b+t),off=r-Math.sqrt(Math.max(0,r*r-k*k));
        span(v,x+off,x+a-off,c);
      }
    }
    function disc(x,y,r,c){rect(x-r,y-r,2*r,2*r,c,r);}
    function poly(P,c){
      const Y=P.map(z=>z[1]),top=Math.max(0,i(Math.min(...Y))),bottom=Math.min(h,i(Math.max(...Y)));
      for(let k=top;k<bottom;k++){
        const y=(k+.5)/scale,cuts=[];let last=P.at(-1);
        for(const t of P){
          if((last[1]>y)!==(t[1]>y))cuts.push(last[0]+(t[0]-last[0])*(y-last[1])/(t[1]-last[1]));
          last=t;
        }
        cuts.sort((a,b)=>a-b);for(let j=1;j<cuts.length;j+=2)span(k,cuts[j-1],cuts[j],c);
      }
    }
    function stroke(P,size,c){
      const r=size*.5;let prev;
      for(const [x,y] of P){
        if(prev){const [a,b]=prev,mag=Math.hypot(x-a,y-b)||1,u=(b-y)*r/mag,v=(x-a)*r/mag;
          poly([[a+u,b+v],[x+u,y+v],[x-u,y-v],[a-u,b-v]],c);}
        disc(x,y,r,c);prev=[x,y];
      }
    }
    function bloom(x,y,r){
      disc(x,y,r,0x0a2357);disc(x,y,.9*r,grad(y-r,y+r,0xfffaab,0xff9c18));
      disc(x,y,.76*r,grad(y-r,y+r,0x226ada,0x0b2254));
      for(let k=0;k<5;k++){const t=k*2*Math.PI/5;
        disc(x+r*.37*Math.sin(t),y-r*.37*Math.cos(t),r*.255,grad(y-r*.4,y+r*.6,0xffffff,0xffccdc));}
      disc(x,y,r*.20,0xf28737);disc(x,y,r*.13,0xffef7c);
    }
    draw({rect,disc,poly,stroke,mix,grad,bloom,w,h,d});
    g.putImageData(image,0,0);
  },{repeat});
  tex.name='Inn03/'+name;
  return tex;
}
// 한 무늬에 화살표 두 개. 원본 텍스처와 같은 가로 방향을 사용한다.
function innArrowTexture(paint,dir){
  return innInk(paint,dir>0?'arrow_right':'arrow_left',512,256,1,true,({rect,poly,disc,grad,w,h,d})=>{
    rect(0,0,512,256,grad(0,256,0x15284e,0x081229));
    rect(0,0,512,5,0x7ce9ff);
    rect(0,5,512,11,grad(5,16,0xfffcaf,0xffb822));
    rect(0,18,512,4,0x5c687b);
    rect(0,234,512,4,0x304d78);
    rect(0,240,512,11,grad(240,251,0xffdf48,0xff9616));
    rect(0,251,512,5,0x162c49);
    for(const x of [0,256]){
      rect(x,22,3,212,0x081128);
      rect(x+3,22,2,212,0x233857);
      for(const y of [36,219]){
        disc(x+15,y,6,0x02091a);disc(x+15,y-1,3.5,0x8da5c2);
      }
      const wing=[[30,35],[139,35],[229,127],[139,218],[30,218],[118,127]];
      poly(wing.map(([u,v])=>[x+u+3,v+7]),0x040f26);
      poly(wing.map(([u,v])=>[x+u,v]),grad(35,218,0xfff575,0xffa00a));
      poly([[x+42,41],[x+137,41],[x+221,127],[x+136,207],[x+47,207],[x+127,127]],grad(40,208,0xfffd9b,0xffcd18));
      poly([[x+40,40],[x+136,40],[x+147,51],[x+51,51]],0xffffd7);
      poly([[x+121,136],[x+201,136],[x+134,204],[x+55,204]],grad(136,204,0xffce15,0xffe436));
    }
    if(dir<0)for(let y=0;y<h;y++)for(let x=0;x<w/2;x++){
      let a=4*(y*w+x),b=4*(y*w+w-1-x);
      for(let k=0;k<4;k++){const q=d[a+k];d[a+k]=d[b+k];d[b+k]=q;}
    }
  });
}
// 기존 코스 생성 중 방향판에 쓰이는 재질만 가로챈다. 02 트랙 파일과 원래 UV는 건드리지 않는다.
function innArrowAdd(add,paint){
  const seen=new WeakSet(),cache=new Map();
  return (geo,mat,opts)=>{
    const uv=geo.attributes.uv,im=mat.map?.image;
    if(!seen.has(mat)&&im?.width===256&&im?.height===128&&opts?.cast&&mat.vertexColors===false
        &&uv?.count>=4&&uv.getY(0)===0&&uv.getY(1)===1&&uv.getX(0)===uv.getX(1)){
      const dir=Math.sign(uv.getX(2)-uv.getX(0));
      if(dir){
        if(!cache.has(dir))cache.set(dir,innArrowTexture(paint,dir));
        mat.map=cache.get(dir);mat.roughness=.47;
        mat.emissiveMap=mat.map;mat.emissive.set(0xfff6db);mat.emissiveIntensity=.19;
        seen.add(mat);
      }
    }
    return add(geo,mat,opts);
  };
}
// 출발과 결승이 만나는 체크 라인. 원본 16열 × 4행과 면의 너비를 유지한다.
function innCheck(paint){
  return innInk(paint,'check',768,168,2,false,({rect,poly,grad})=>{
    rect(0,0,768,168,0x0a1c39);
    for(let row=0;row<4;row++)for(let col=0;col<16;col++){
      const x=48*col,y=12+row*36,black=(row+col)%2===0;
      rect(x,y,48,36,black?grad(y,y+36,0x14294e,0x0a1936):grad(y,y+36,0xffffff,0xe6f6ff));
      rect(x,y,48,1,black?0x29426b:0xe1ebf8);
    }
    for(const side of [0,1]){
      const y=side?156:0;
      rect(0,y,768,12,0x10244a);
      rect(0,y+2,768,8,grad(y+2,y+10,0x91faff,0x26bffc));
      rect(0,y+2,768,2,0xffffff);
      for(const end of [0,1]){
        const X=x=>end?768-x:x;
        poly([[X(0),y+1],[X(114),y+1],[X(104),y+11],[X(0),y+11]],0xffb009);
        for(const k of [0,1,2]){const u=12+27*k;
          poly([[X(u),y+1],[X(u+11),y+1],[X(u+1),y+11],[X(u-10),y+11]],0xffef86);}
      }
    }
  });
}
// 모량여관 숲길 | 현판은 획을 직접 그린다. 화면 양쪽에 기존처럼 같은 이름이 보인다.
function innPlaque(paint){
  return innInk(paint,'gate_sign',1024,232,2,false,({rect,disc,poly,stroke,grad,bloom})=>{
    rect(0,0,1024,232,0x092244,38);
    rect(4,4,1016,222,grad(4,226,0xfff5af,0xfd9024),34);
    rect(10,10,1004,208,0x783919,30);
    rect(12,12,1000,202,grad(12,214,0x69e5ff,0x1159a8),26);
    rect(16,18,992,192,grad(18,210,0x114898,0x112b69),24);
    rect(24,28,976,170,grad(28,198,0x0b2350,0x1749a3),19);
    for(const side of [0,1]){
      const X=x=>side?1024-x:x;
      for(let j=0;j<5;j++)for(let i=0;i<4;i++){
        const x=30+i*32,y=34+j*32;
        poly([[X(x+8),y],[X(x+40),y],[X(x+32),y+32],[X(x),y+32]],(i+j)%2?0x285db1:0x194490);
      }
      for(const [u,c] of [[150,0x076fd0],[166,0x41d8ff]]){
        poly([[X(u-37),33],[X(u-24),33],[X(u+12),114],[X(u-24),193],[X(u-37),193],[X(u-1),114]],c);
      }
      bloom(X(81),114,48);
      for(const y of [28,198]){disc(X(26),y,6,0x0b1e47);disc(X(26),y,4,0xc4f7ff);}
      poly([[X(196),25],[X(400),25],[X(389),33],[X(205),33]],0x65cfff);
      poly([[X(196),196],[X(400),196],[X(389),188],[X(205),188]],0x1488db);
    }
    for(let i=0;i<3;i++){
      const x=491+18*i;
      poly([[x,19],[x+12,19],[x+4,31],[x-8,31]],0xffdf4e);
      poly([[x,195],[x+12,195],[x+4,207],[x-8,207]],0xffdf4e);
    }
    // 좌표는 글자 한 칸 96 × 110. 두 번째 단어는 금색으로 구분한다.
    const ring=Array.from({length:41},(_,j)=>[48+27*Math.cos(j*Math.PI/20),85+16*Math.sin(j*Math.PI/20)]);
    const 글자=[
      [[[17,7],[77,7],[77,55],[17,55],[17,7]],[[47,72],[47,95]],[[6,95],[89,95]]],
      [[[6,5],[47,5],[47,27],[6,27],[6,49],[50,49]],[[70,4],[70,54]],[[70,14],[90,14]],[[70,41],[90,41]],ring],
      [Array.from({length:41},(_,j)=>[28+21*Math.cos(j*Math.PI/20),51+38*Math.sin(j*Math.PI/20)]),[[53,31],[80,31]],[[53,71],[80,71]],[[80,4],[80,100]]],
      [[[7,7],[51,7],[51,38]],[[23,31],[23,54]],[[4,55],[55,55]],[[72,4],[72,68]],[[72,32],[91,32]],[[19,76],[19,99],[79,99]]],
      [[[13,32],[47,5],[80,32]],[[4,50],[90,50]],[[47,50],[47,64]],[[14,75],[80,75]],[[26,75],[26,100]],[[68,75],[68,100]],[[12,100],[82,100]]],
      [[[8,6],[52,6],[52,26],[42,39],[12,44]],[[78,4],[78,44]],[[15,63],[78,63],[78,82],[15,82],[15,101],[81,101]]]
    ];
    for(const [dx,dy,size,col] of [[1,7,24,0x081b46],[0,0,23,0x051837],[0,3,16,0x4ca5de],[0,0,14,null]]){
      글자.forEach((paths,j)=>{
        const x=181+108*j+(j>3?22:0);
        const ink=col===null?(j>3?grad(80,162,0xfff89d,0xffc22b):grad(95,163,0xffffff,0xccefff)):col;
        for(const path of paths)stroke(path.map(([u,v])=>[x+u+dx+(55-v)*.054,58+dy+v]),size,ink);
      });
    }
  });
}
function innGateAtlas(paint){
  return innInk(paint,'gate_frame',512,512,2,false,({rect,poly,grad,mix})=>{
    rect(0,0,512,512,0xffffff);
    // 왼쪽 반은 기둥, 오른쪽은 두 가로보의 마감이다.
    rect(0,0,256,512,grad(0,512,0x287cf4,0x133b9c));
    for(let x=0;x<256;x++){
      const d=Math.abs(x-128);
      rect(x,0,1,512,mix(0x248aff,0x103884,(d/127)**1.6));
    }
    for(const x of [24,215])rect(x,0,12,512,0x104fb3);
    for(const y of [34,380]){
      for(const [dy,c] of [[0,0x091943],[4,0xffb52f],[9,0xffef86],[13,0x051a49]]){
        rect(0,y+dy,256,5,c);
      }
    }
    for(const [y,width,c] of [[110,51,0x0e2860],[116,40,0xe9faff],[168,10,0x74e3ff],[187,5,0xffffff],[302,26,0xffc12e],[335,11,0xfbffff]]){
      poly([[0,y],[256,y-36],[256,y-36+width],[0,y+width]],c);
    }
    for(let i=0;i<6;i++)for(let j=0;j<2;j++)rect(i*42+2,61+j*16,42,16,(i+j)%2?0xf9fcff:0x132751);
    rect(256,0,256,256,grad(0,256,0x3691ec,0x0c276c));
    rect(256,9,256,19,0x67ddff);rect(256,203,256,25,0xfea51c);rect(256,203,256,8,0xffef96);
    for(let i=0;i<9;i++){
      const x=265+i*27;
      for(let j=0;j<3;j++)rect(x,54+j*40,27,40,(i+j)%2?0x184092:0x2461b3);
    }
    rect(256,256,256,232,grad(256,488,0xff7246,0xe62342));
    rect(256,266,256,18,0xffaf68);rect(256,438,256,32,0xffc234);rect(256,438,256,9,0xfffac1);
  });
}
function innGateMaterial(parts,w,paint,std,T){
  const map=innGateAtlas(paint);
  parts.forEach((geo,i)=>{
    const p=geo.attributes.position,uv=[];
    for(let j=0;j<p.count;j++){
      const x=p.getX(j),y=p.getY(j);
      let u=.875,v=.02;
      if(i===0||i===4){u=.25+(x-(i===0?-w:w))*.30;v=.008+.984*y/8.4;}
      if(i===8||i===9){
        u=.51+.48*(x/(2*w+(i===8?3.2:4.4))+.5);
        v=i===8?.75+.47*(y-8.9)/.8:.275+.42*(y-9.7)/.6;
      }
      uv.push(u,v);
    }
    geo.setAttribute('uv',new T.Float32BufferAttribute(uv,2));
  });
  return std({map,roughness:.36,metalness:.065});
}
function innBlueTile(paint){
  return innInk(paint,'gate_tiles',128,64,2,true,({rect,mix})=>{
    const key=[[0,0x102854],[16,0x578df5],[22,0x91ddff],[31,0x2872cc],[49,0x133473],[90,0x2452a8],[109,0x19478f],[127,0x102854]];
    for(let j=1;j<key.length;j++){
      const [x0,a]=key[j-1],[x1,b]=key[j];
      for(let x=x0;x<=x1;x++)rect(x,0,1,64,mix(a,b,(x-x0)/(x1-x0)));
    }
    rect(0,57,128,2,0x478ee7);rect(0,59,128,5,0x13346c);
  });
}
// 눈에 보이는 땅 높이. 온천 구간은 물이 고이게 땅을 낮추고, 물가는 물보다 높인다.
const land=(x,z,sink=0,q=zones.near(x,z))=>{const h=H(x,z,sink),s=zones.zoneOf(q.i);if(s.id!=='spring'||q.d>EDGE+40)return h;const d=((q.i-s.from)%count+count)%count,w=clamp(Math.min(d,s.span-d)/3),y=nodes[q.i].y,bowl=1-smooth(EDGE+14,EDGE+19,q.d),rim=smooth(EDGE+14,EDGE+20,q.d)*(1-smooth(EDGE+24,EDGE+40,q.d));return mix(h,mix(mix(h,Math.max(h,y+1.1),rim),y-1.5,bowl),w);};
const moving=[],at=(n,s,h=0)=>[n.x+Math.cos(n.a)*s,road(n)+h,n.z-Math.sin(n.a)*s];

// ---- 하늘, 구름, 먼 산 ----
const sky=new T.Group();scene.add(sky);
{
  const dome=new T.Mesh(new T.SphereGeometry(700,32,24),new T.ShaderMaterial({side:T.BackSide,depthWrite:false,fog:false,uniforms:{sun:{value:new T.Vector3(-60,58,-40).normalize()}},
    vertexShader:'varying vec3 d;void main(){d=normalize(position);gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.);gl_Position.z=gl_Position.w*.99999;}',
    fragmentShader:'varying vec3 d;uniform vec3 sun;void main(){vec3 n=normalize(d);float h=max(0.,n.y);vec3 c=mix(vec3(.80,.945,1.),vec3(.33,.72,.985),smoothstep(0.,.32,h));c=mix(c,vec3(.10,.44,.90),smoothstep(.25,.95,h));float s=max(0.,dot(n,sun));c+=vec3(1.,.86,.55)*(pow(s,9.)*.22+pow(s,220.)*.7);gl_FragColor=vec4(c,1.);}'}));
  dome.renderOrder=-3;sky.add(dome);
  const cloud=salt=>paint(512,256,(g,w,h)=>{
    K.reseed(salt);const puffs=[];for(let i=0;i<26;i++){const u=rnd(-1,1);puffs.push([w/2+u*w*.36,h*.68-rnd(0,1)*(1-u*u)*h*.36,rnd(24,52)*(1-.45*Math.abs(u))]);}
    for(const [dx,dy,k,c] of [[0,7,1.04,'#a9cdeb'],[0,1,1,'#dcedfa'],[-5,-7,.86,'#ffffff']])for(const [x,y,r] of puffs){const s=g.createRadialGradient(x+dx,y+dy,r*k*.6,x+dx,y+dy,r*k);s.addColorStop(0,c);s.addColorStop(1,c+'00');g.fillStyle=s;g.beginPath();g.arc(x+dx,y+dy,r*k,0,TAU);g.fill();}
  });
  const kinds=[5,21,77].map(n=>new T.MeshBasicMaterial({map:cloud(n),transparent:true,depthWrite:false,fog:false,toneMapped:false}));K.reseed(40);
  for(let i=0;i<24;i++){const a=i/24*TAU+rnd(-.1,.1),e=i%3?rnd(.13,.24):rnd(.3,.6),w=rnd(170,330),m=new T.Mesh(new T.PlaneGeometry(w,w*.5),kinds[i%3]);m.position.set(Math.sin(a)*Math.cos(e)*600,Math.sin(e)*600,Math.cos(a)*Math.cos(e)*600);m.lookAt(0,0,0);m.renderOrder=-2;sky.add(m);}
  for(const [r,base,amp,f,lo,hi] of [[520,30,150,5,'#b5e0f2','#86b9e8'],[450,18,104,7,'#a3dbd2','#74b8cc'],[385,10,66,9,'#8fd092','#58a888']]){
    const a=new T.Color(lo),b=new T.Color(hi),g=surface(180,4,(u,v)=>{const t=u*TAU,h=base+amp*Math.abs(.55*Math.sin(t*f+r)+.3*Math.sin(t*(f*2+1)+1.3)+.2*Math.sin(t*(f*4+1)+r));return [-6+Math.sin(t)*(r-v*12),mix(-14,h,v),108+Math.cos(t)*(r-v*12)];}),c=[];
    const p=g.attributes.position;for(let i=0;i<p.count;i++){const k=clamp((p.getY(i)+8)/(base+amp*.8)),o=a.clone().lerp(b,k);c.push(o.r,o.g,o.b);}g.setAttribute('color',new T.Float32BufferAttribute(c,3));
    const m=new T.Mesh(g,new T.MeshBasicMaterial({vertexColors:true,side:T.DoubleSide,fog:false}));m.renderOrder=-1;scene.add(m);}
}

yield;
// ---- 땅 ----
{
  const grass=paint(512,512,(g,w,h)=>{
    g.fillStyle='#f3f7e6';g.fillRect(0,0,w,h);K.reseed(3);
    for(let i=0;i<120;i++){const x=rnd(0,w),y=rnd(0,h),r=rnd(24,70),c=i%2?'255,255,240':'206,222,178';for(const dx of [-w,0,w])for(const dy of [-h,0,h]){if(x+dx<-r||x+dx>w+r||y+dy<-r||y+dy>h+r)continue;const s=g.createRadialGradient(x+dx,y+dy,0,x+dx,y+dy,r);s.addColorStop(0,'rgba('+c+',.3)');s.addColorStop(1,'rgba('+c+',0)');g.fillStyle=s;g.fillRect(x+dx-r,y+dy-r,r*2,r*2);}}
    g.lineCap='round';for(let i=0;i<950;i++){const x=rnd(8,w-8),y=rnd(14,h-4),l=rnd(5,12);g.strokeStyle=['#c9dba4','#ffffff','#dbe8bd','#b9d08f'][i%4];g.globalAlpha=.75;g.lineWidth=rnd(1.5,3);g.beginPath();g.moveTo(x,y);g.quadraticCurveTo(x+rnd(-2,2),y-l*.6,x+rnd(-5,5),y-l);g.stroke();}g.globalAlpha=1;
  },{repeat:true});
  const g=new T.PlaneGeometry(900,900,170,170);g.rotateX(-Math.PI/2);g.translate(-6,0,108);
  const p=g.attributes.position,uv=g.attributes.uv,col=[],far=new T.Color('#5fae4a'),o=new T.Color(),u=new T.Color(),tone=(z,c,n,k)=>c.copy(z.C[0]).lerp(z.C[1],n*.8).lerp(z.C[2],k);
  for(let i=0;i<p.count;i++){if(i%2000===0)yield;const x=p.getX(i),z=p.getZ(i),q=zones.near(x,z),d=Math.hypot(x+6,z-108);p.setY(i,land(x,z,.14,q)-Math.max(0,d-370)*1.5);uv.setXY(i,x/13,z/13); // 땅은 먼 산 앞에서 끝난다. 하늘에서 볼 때 산이 땅을 뚫고 나오지 않는다
    const n=.5+.5*Math.sin(x*.05+Math.sin(z*.07)*1.7)*Math.cos(z*.043),k=.45*smooth(.2,1,Math.sin(x*.13+z*.09)),[A,B,t]=zones.blend(q.i,8);tone(A,o,n,k);if(t)o.lerp(tone(B,u,n,k),t);o.lerp(far,Math.max(smooth(180,320,d),smooth(45,110,q.d)*.75));col.push(o.r,o.g,o.b);}
  yield;g.setAttribute('color',new T.Float32BufferAttribute(col,3));g.computeVertexNormals();add(g,lambert({map:grass}));
}

// ---- 여러 번 쓰는 모형을 한 번에 그린다 ----
// 화면과 그림자 상자에 걸리는 것만 앞자리로 모은다. 그림자가 지는 것(lit)을 맨 앞에 두어 그림자를 그릴 때는 거기까지만 그린다.
const packs=[];
const WIDE=.88;let looked=new T.Vector3(),aimed=new T.Vector3(),aim=new T.Vector3();
function sight(cam){ // 카메라에 보이는 범위의 옆면 네 개와 앞면. 안쪽이 +. 몇 장면 동안 그대로 쓰므로 옆을 조금 넓게 잡는다
  const e=M.multiplyMatrices(cam.projectionMatrix,cam.matrixWorldInverse).elements;
  return [[0,1],[0,-1],[1,1],[1,-1],[2,1]].map(([r,s])=>{const p=[0,4,8,12].map(c=>e[c+3]+s*(r<2?WIDE:1)*e[c+r]),l=Math.hypot(p[0],p[1],p[2]);return p.map(v=>v/l);});
}
const seen=(P,s)=>{for(const p of P)if(p[0]*s.x+p[1]*s.y+p[2]*s.z+p[3]<-s.r)return false;return true;};
// 해 쪽에서 본 그림자 상자 안인지
const shaded=(o,s)=>{const x=s.x-o.c.x,y=s.y-o.c.y,z=s.z-o.c.z,b=o.b+s.r;return Math.abs(x*o.u.x+y*o.u.y+z*o.u.z)<b&&Math.abs(x*o.v.x+y*o.v.y+z*o.v.z)<b;};
const ball=l=>{const lo=[1e9,1e9,1e9],hi=[-1e9,-1e9,-1e9];for(const s of l)[s.x,s.y,s.z].forEach((v,i)=>{lo[i]=Math.min(lo[i],v-s.r);hi[i]=Math.max(hi[i],v+s.r);});const [x,y,z]=lo.map((v,i)=>(v+hi[i])/2);return {x,y,z,r:Math.max(...l.map(s=>Math.hypot(s.x-x,s.y-y,s.z-z)+s.r))};};
// far: 이보다 멀면 그리지 않는다(작은 것들). cell(m) 칸을 통째로 켜고 끈다
function scatter(geo,mat,list,{cast=false,cell=120,get=false,far=0}={}){
  if(!list.length)return;geo.computeBoundingSphere();
  const m=new T.InstancedMesh(geo,mat,list.length),B=geo.boundingSphere,c=new T.Color(),cells=new Map(),into=(map,k,v)=>map.has(k)?map.get(k).push(v):map.set(k,[v]);
  list.forEach((o,i)=>{const s=o.s||1;M.compose(V.set(o.x,o.y,o.z),Q.setFromEuler(E.set(o.t||0,o.r||0,o.q||0,'YXZ')),Array.isArray(s)?S.set(...s):S.setScalar(s));m.setMatrixAt(i,M);if(o.c)m.setColorAt(i,c.set(o.c));V.copy(B.center).applyMatrix4(M);into(cells,Math.floor(o.x/cell)+','+Math.floor(o.z/cell),{i,x:V.x,y:V.y,z:V.z,r:B.radius*M.getMaxScaleOnAxis()+.5});});
  // 칸 안에서 다시 나눈다. 큰 것은 하나씩, 풀처럼 작은 것은 30m씩 함께 켠다
  const size=(geo.index?geo.index.count:geo.attributes.position.count)/3,sets=[...cells.values()].map(l=>{const near=new Map();for(const s of l)into(near,size>250?s.i:Math.floor(s.x/30)+','+Math.floor(s.z/30),s);return {...ball(l),sets:[...near.values()].map(q=>({...ball(q),at:q.map(s=>s.i)}))};});
  const from=m.instanceMatrix.array.slice(),hue=m.instanceColor?.array.slice();let was=[];
  m.receiveShadow=get;m.frustumCulled=false;let all=0,lit=0;m.onBeforeShadow=()=>{m.count=lit;};m.onBeforeRender=()=>{m.count=all;};scene.add(m);
  packs.push((P,cam)=>{
    const front=[],back=[];
    for(const g of sets){if(far&&P&&Math.hypot(g.x-cam.position.x,g.z-cam.position.z)-g.r>=far*(cam.reach||1))continue;
      const see=!P||seen(P,g),dim=cast&&(!P||cam.shade&&shaded(cam.shade,g));if(!see&&!dim)continue;
      for(const s of g.sets)if(dim&&(!P||shaded(cam.shade,s)))front.push(s);else if(see&&(!P||seen(P,s)))back.push(s);}
    const now=front.concat(back);lit=front.reduce((n,s)=>n+s.at.length,0);
    if(now.length!==was.length||now.some((s,i)=>s!==was[i])){was=now;all=0;
      for(const s of now)for(const i of s.at){m.instanceMatrix.array.set(from.subarray(i*16,i*16+16),all*16);if(hue)m.instanceColor.array.set(hue.subarray(i*3,i*3+3),all*3);all++;}
      for(const [q,n] of [[m.instanceMatrix,16],[m.instanceColor,3]])if(q&&all){q.clearUpdateRanges();q.addUpdateRange(0,all*n);q.needsUpdate=true;}}
    m.count=all;m.visible=all>0;m.castShadow=lit>0;
  });
}
// 코스 전체에 걸친 큰 면을 칸으로 잘라, 보이는 칸만 그린다. 꼭짓점은 함께 쓴다
function carve(m,cell){
  const g=m.geometry,p=g.attributes.position,ix=g.index?.array||Uint32Array.from({length:p.count},(_,i)=>i),cells=new Map(),mid=(i,k)=>Math.floor((p.getComponent(ix[i],k)+p.getComponent(ix[i+1],k)+p.getComponent(ix[i+2],k))/3/cell);
  for(let i=0;i<ix.length;i+=3){const k=mid(i,0)+','+mid(i,2);let l=cells.get(k);if(!l)cells.set(k,l=[]);l.push(ix[i],ix[i+1],ix[i+2]);}
  for(const l of cells.values()){const q=new T.BufferGeometry(),part=new T.Mesh(q,m.material),lo=new T.Vector3(1e9,1e9,1e9),hi=new T.Vector3(-1e9,-1e9,-1e9);for(const n in g.attributes)q.setAttribute(n,g.attributes[n]);
    q.setIndex(l);for(const i of l){V.fromBufferAttribute(p,i);lo.min(V);hi.max(V);}
    const c=lo.clone().add(hi).multiplyScalar(.5);let r=0;for(const i of l)r=Math.max(r,V.fromBufferAttribute(p,i).distanceTo(c));q.boundingSphere=new T.Sphere(c,r);part.castShadow=m.castShadow;part.receiveShadow=m.receiveShadow;scene.add(part);}
  m.removeFromParent();
}
// 길과 길가: 구간마다 다른 바닥, 난간, 절벽은 model-track.js에 있다
yield .14;
const course=yield* K.share(.14,.3,window.createCourse({scene,track,zones,H,env,add:innArrowAdd(add,paint),lambert,std,scatter,at,moving,calm}));
yield .3;

// ---- 등롱, 줄등 ----
const lamp=[],lampFrame=[],glows=[];
const lantern=(r,color)=>part(lathe([[0,-r*.95],[r*.45,-r*.92],[r*.86,-r*.6],[r,0],[r*.86,r*.6],[r*.45,r*.92],[0,r*.95]],20),{color,paint:(c,x,y,z,nx,ny)=>{c.lerp(new T.Color('#fff2b0'),.75*(1-Math.min(1,Math.abs(y)/r)));}}),cap=(r)=>[r*.98,-r*.98].map(y=>part(new T.CylinderGeometry(r*.42,r*.42,r*.18,14),{at:[0,y,0],color:'#3a2430'}));
const placed=(g,p,turn=0)=>{const q=g.clone();q.rotateY(turn);q.translate(...p);return q;};
{
  const L=lantern(.42,'#ffab4a'),C=join([...cap(.42),part(new T.CylinderGeometry(.03,.03,.5,5),{at:[0,-.66,0],color:'#ffc64a'})]);
  const pole=join([part(tube([[0,0,0],[0,2.6,0],[0,3.8,0],[.35,4.35,0],[1.0,4.5,0],[1.55,4.35,0]],.09,26,9),{color:'#7a3d2a'}),part(lathe([[0,0],[.42,0],[.42,.18],[.28,.3],[.2,.62],[0,.62]],16),{color:'#c9c2b8'}),part(new T.SphereGeometry(.13,12,8),{at:[1.55,4.35,0],color:'#ffc64a'})]);
  for(let i=8;i<count;i+=26)for(const s of [-1,1]){if(zones.zoneOf(i).id==='spring')continue;const n=nodes[i],p=at(n,s*(EDGE+1.1)),turn=n.a+(s>0?Math.PI:0);lampFrame.push(placed(pole,p,turn));const q=at(n,s*(EDGE+1.1-1.55),3.7);lamp.push(placed(L,q));lampFrame.push(placed(C,q));glows.push(q);}
  // 길을 가로지르는 줄등
  const S1=lantern(.34,'#ffab4a'),S2=S1,C2=join(cap(.34));
  for(const i of [16,34,50,482,498].map(x=>x%count)){const n=nodes[i],w=EDGE+1.2,sag=u=>7.6-1.7*(1-u*u),line=[];
    for(let j=-10;j<=10;j++)line.push(at(n,j/10*w,sag(j/10)));lampFrame.push(part(tube(line,.03,50,5),{color:'#4a2f2a'}));
    for(const s of [-1,1])lampFrame.push(part(tube([at(n,s*w,0),at(n,s*w,4),at(n,s*(w+.1),7.75)],.16,10,10),{color:'#b0502f'}),part(new T.SphereGeometry(.26,12,8),{at:at(n,s*(w+.1),7.9),color:'#ffc64a'}));
    for(let j=-4;j<=4;j++){const p=at(n,j/4.6*w,sag(j/4.6)-.45);lamp.push(placed(j%2?S2:S1,p));lampFrame.push(placed(C2,p));}}
}
yield;
// 하늘에 뜬 풍등
{
  const body=join([part(lathe([[.7,-1.1],[.95,-.5],[1.0,.2],[.75,.8],[0,1.1]],16),{color:'#ff9a4a',paint:(c,x,y)=>c.lerp(new T.Color('#fff0a8'),clamp(.75-(y+1.1)*.36))}),part(new T.TorusGeometry(.7,.06,6,20),{at:[0,-1.1,0],turn:[Math.PI/2,0,0],color:'#a8502a'})]),mat=new T.MeshBasicMaterial({vertexColors:true,side:T.DoubleSide});K.reseed(31);
  for(let i=0;i<14;i++){const m=new T.Mesh(body,mat);const y=rnd(26,60);m.position.set(rnd(-170,160),y,rnd(-30,230));m.scale.setScalar(rnd(1.5,2.9));scene.add(m);moving.push(t=>{m.position.y=y+Math.sin(t*.35+i)*2.2;m.rotation.y=t*.12+i;});}
}

yield;
// ---- 기와지붕과 건물 ----
const tiles=paint(256,256,(g)=>{g.fillStyle='#7d3f2b';g.fillRect(0,0,256,256);for(let r=0;r<4;r++)for(let i=-1;i<5;i++){const x=i*64+(r%2)*32,y=r*64,s=g.createLinearGradient(0,y,0,y+64);const k=(i*7+r*5+20)%4;s.addColorStop(0,['#b9603f','#c86d48','#ad5638','#d07a50'][k]);s.addColorStop(1,['#e08a5c','#ee9a68','#d67e54','#f2a673'][k]);g.fillStyle='#6a3121';g.fillRect(x,y,64,64);g.fillStyle=s;g.beginPath();g.roundRect(x+2,y-10,60,68,18);g.fill();}},{repeat:true});
const slate=paint(128,64,(g)=>{const s=g.createLinearGradient(0,0,128,0);for(const [t,c] of [[0,'#1f2a45'],[.16,'#5d7098'],[.34,'#2b3757'],[.5,'#25304d'],[.8,'#3b4970'],[1,'#1f2a45']])s.addColorStop(t,c);g.fillStyle=s;g.fillRect(0,0,128,64);g.fillStyle='rgba(12,16,32,.4)';g.fillRect(0,58,128,6);},{repeat:true});
// 네 방향으로 흐르는 지붕. 모서리가 살짝 들린다.
function roof(w,d,h,ridge,lift,rep){
  const side=(W,D,turn,top)=>{const g=surface(28,10,(u,v)=>{const s=u*2-1,half=mix(top,W/2,v),x=s*half,y=h*(1-v)**1.35+lift*(Math.abs(s)**4)*v*v,z=mix(0,D/2,v);return [x,y,z];});g.rotateY(turn);const uv=g.attributes.uv;for(let i=0;i<uv.count;i++)uv.setXY(i,(uv.getX(i)-.5)*W/rep,-uv.getY(i)*Math.hypot(D/2,h)/rep);return g;};
  const a=[side(w,d,0,ridge/2),side(w,d,Math.PI,ridge/2)],hip=(turn)=>{const g=surface(20,10,(u,v)=>{const s=u*2-1,z=s*d/2*v,x=mix(ridge/2,w/2,v),y=h*(1-v)**1.35+lift*(Math.abs(s)**4)*v*v;return [z*-1,y,x];});g.rotateY(turn);const uv=g.attributes.uv;for(let i=0;i<uv.count;i++)uv.setXY(i,(uv.getX(i)-.5)*d/rep,-uv.getY(i)*Math.hypot(w/2,h)/rep);return g;};
  return [...a,hip(Math.PI/2),hip(-Math.PI/2)];
}
const roofMats={brown:new T.MeshLambertMaterial({map:tiles,side:T.DoubleSide}),slate:new T.MeshStandardMaterial({map:slate,side:T.DoubleSide,roughness:.45,envMap:env,envMapIntensity:.6})},beam=std({roughness:.65});
yield;
{// 여관: 있는 여관 그림을 보고 만든 두 층 건물
  const g=new T.Group(),y=Math.min(H(34,-34),H(12,-34),H(56,-34));g.position.set(33,y-.3,-37);g.rotation.y=.06;scene.add(g);const b=[],lit=[],box=(w,h,d,p,c,r=.12)=>b.push(part(rounded(w,h,d,r,2),{at:p,color:c}));
  box(43,1.5,17,[0,.75,0],'#b7aaa0',.3);for(let i=0;i<22;i++)box(1.86,.9,.5,[-20.6+i*1.96,.55,8.55],['#c9bdb2','#a89b92','#b9ada4'][i%3],.16);
  box(40,8.2,14,[0,5.4,0],'#a8683c');for(let i=0;i<9;i++)box(40.1,.12,14.12,[0,2.1+i*.9,0],'#8a5230',.04);
  for(const x of [-20,-12.5,-5,5,12.5,20])box(1.15,8.6,1.15,[x,5.5,7.4],'#7a452a',.18);box(42,.9,1,[0,9.3,7.5],'#7a452a',.16);
  for(const x of [-16.2,-8.7,8.7,16.2]){box(5.2,4.1,.5,[x,5.4,7.2],'#d99a4a',.14);lit.push(part(rounded(4.4,3.3,.3,.08,1),{at:[x,5.4,7.4],color:'#ffe08a',paint:(c,X,Y)=>c.lerp(new T.Color('#fffbe0'),clamp(.8-Math.abs(Y-5.4)*.4))}));for(let k=-2;k<3;k++)box(.1,3.4,.12,[x+k*.86,5.4,7.6],'#a8652f',.03);for(let k=-1;k<2;k++)box(4.4,.1,.12,[x,5.4+k*.95,7.6],'#a8652f',.03);}
  box(7.4,7.4,.9,[0,5.1,7.3],'#c5b9ae',.25);box(5.2,6.2,.7,[0,4.6,7.7],'#8f5226',.12);for(let k=-2;k<3;k++)box(.95,5.9,.12,[k*1.0,4.6,8.05],k%2?'#b06c36':'#a3622f',.05);b.push(part(new T.SphereGeometry(.22,12,8),{at:[1.8,4.6,8.2],color:'#ffc64a'}));
  yield;box(15,5.4,9,[0,14.6,0],'#a8683c');for(const x of [-7.3,-2.5,2.5,7.3])box(.8,5.6,.8,[x,14.6,4.5],'#7a452a',.14);
  for(const x of [-4.9,0,4.9]){box(3.6,3,.4,[x,14.7,4.5],'#d99a4a',.1);lit.push(part(rounded(3,2.4,.3,.08,1),{at:[x,14.7,4.65],color:'#ffe08a'}));for(let k=-1;k<2;k++)box(.1,2.5,.1,[x+k*.8,14.7,4.85],'#a8652f',.03);}
  for(const x of [-3.9,3.9]){const p=[x,6.6,9.1];lit.push(placed(lantern(.75,'#ffab4a'),p));for(const c of cap(.75))b.push(placed(c,p));}
  box(12,2.2,.5,[0,11.0,8.4],'#5a2f20',.2);
  yield;add(join(b),beam,{cast:true,to:g});add(join(lit),new T.MeshBasicMaterial({vertexColors:true}),{to:g,get:false});
  for(const [q,yy] of [[roof(50,24,5.4,17,1.5,3.2),9.4],[roof(21,15,5,7,1.2,3.2),17.1]])for(const r of q)add(r,roofMats.brown,{cast:true,to:g}).position.y=yy;
  const ridge=[part(tube([[-3.7,22.3,0],[0,22.15,0],[3.7,22.3,0]],.42,12,10),{color:'#8a4a30'})];for(const s of [-1,1])ridge.push(part(new T.SphereGeometry(.62,14,10),{at:[s*3.8,22.4,0],color:'#ffc64a'}));add(join(ridge),beam,{cast:true,to:g});
  const board=paint(512,96,(q)=>{q.fillStyle='#5a2f20';q.fillRect(0,0,512,96);q.font='68px Jua,sans-serif';q.textAlign='center';q.textBaseline='middle';q.fillStyle='#ffe9b8';q.fillText('모 량 여 관',256,52);});
  const m=add(new T.PlaneGeometry(10.6,1.95),new T.MeshLambertMaterial({map:board}),{to:g});m.position.set(0,11,8.68);
}
yield;
{// 출발 문: 붉은 기둥과 기와지붕
  const n=nodes[0],g=new T.Group();g.position.set(...at(n,0));g.rotation.y=n.a+Math.PI;scene.add(g);const w=EDGE+1.6,b=[],box=(W,h,d,p,c,r=.12)=>b.push(part(rounded(W,h,d,r,2),{at:p,color:c}));
  for(const s of [-1,1]){b.push(part(new T.CylinderGeometry(.72,.78,8.4,24),{at:[s*w,4.2,0],color:'#ffffff',paint:(c,x,y)=>c.multiplyScalar(mix(.75,1.05,clamp(y/4)))}));b.push(part(lathe([[0,0],[1.35,0],[1.35,.5],[1.05,.8],[.95,1.2],[0,1.2]],24),{at:[s*w,0,0],color:'#567bac'}));b.push(part(new T.CylinderGeometry(.82,.82,.35,24),{at:[s*w,7.4,0],color:'#ffcf48'}));box(2.6,.6,1.5,[s*w,8.5,0],'#124487',.14);}
  box(w*2+3.2,.8,1.0,[0,8.9,0],'#ffffff',.16);box(w*2+4.4,.6,2.2,[0,9.7,0],'#ffffff',.14);for(let i=-11;i<=11;i++)box(.42,.42,3.6,[i*1.42,10.15,0],i%2?'#ffed92':'#40caff',.08);
  const innGateBody=b.length===33?innGateMaterial(b,w,paint,std,T):beam,innRoof=roofMats.slate.clone();innRoof.map=innBlueTile(paint);
  yield;add(join(b),innGateBody,{cast:true,to:g});for(const r of roof(w*2+8,6.4,2.5,w*2+1.5,1.1,.9))add(r,innRoof,{cast:true,to:g}).position.y=10.2;
  const L=lantern(.62,'#ff883a');for(const s of [-1,1])for(const k of [.62,.86]){const p=[s*w*k,7.6-(k<.7?.35:0),.1];lampFrame.push(...cap(.62).map(c=>placed(placed(c,p),at(n,0),n.a+Math.PI)));lamp.push(placed(placed(L,p),at(n,0),n.a+Math.PI));}
  add(join([part(tube([[-w-.9,12.75,0],[0,12.6,0],[w+.9,12.75,0]],.28,20,10),{color:'#174498'}),...[-1,1].map(s=>part(new T.SphereGeometry(.42,14,10),{at:[s*(w+1),12.85,0],color:'#ffc64a'}))]),beam,{cast:true,to:g});
  yield;const sign=innPlaque(paint);
  for(const back of [0,1]){const m=add(new T.PlaneGeometry(10.4,2.35),new T.MeshBasicMaterial({map:sign,transparent:true}),{to:g});m.position.set(0,7.25,back?-.56:.56);m.rotation.y=back?Math.PI:0;}
  const check=innCheck(paint);
  const line=add(new T.PlaneGeometry(HALF*1.86,3.4),new T.MeshLambertMaterial({map:check}),{to:g});line.rotation.x=-Math.PI/2;line.position.y=.125;
}
yield;
{// 온천
  const g=new T.Group();g.position.set(96,H(96,54)-.1,54);scene.add(g);K.reseed(14);const stones=[],w=add(new T.CircleGeometry(10,56),new T.MeshStandardMaterial({color:'#3fd0d2',roughness:.08,envMap:env,envMapIntensity:1.1}),{to:g});w.rotation.x=-Math.PI/2;w.position.y=.75;w.scale.set(1.15,.85,1);
  for(let i=0;i<34;i++){const a=i/34*TAU,k=rnd(1.1,1.75);stones.push(part(blob(2,.13,i),{at:[Math.cos(a)*12,.45,Math.sin(a)*9],size:[k*1.15,k*.85,k],turn:[0,a,0],color:['#b7afa8','#9f9793','#c9c1b8'][i%3],paint:(c,x,y,z,nx,ny)=>{c.multiplyScalar(mix(.6,1.1,ny*.5+.5));if(ny>.8&&i%2)c.lerp(new T.Color('#86c24a'),.7);}}));}
  for(const [x,y,z,k] of [[-11,1.6,-6,2.8],[-13,2.4,-3,2.6],[-9,3.2,-8,2.3],[-12,4.2,-5.6,2]])stones.push(part(blob(3,.13,x),{at:[x,y,z],size:k,color:'#a8a09a',paint:(c,X,Y,Z,nx,ny)=>{c.multiplyScalar(mix(.6,1.1,ny*.5+.5));if(ny>.7)c.lerp(new T.Color('#86c24a'),.7);}}));
  add(join(stones),std({roughness:.9}),{cast:true,to:g});
  const mist=paint(128,128,(q)=>{const s=q.createRadialGradient(64,64,4,64,64,62);s.addColorStop(0,'rgba(255,255,255,.75)');s.addColorStop(1,'rgba(255,255,255,0)');q.fillStyle=s;q.fillRect(0,0,128,128);});
  for(let i=0;i<9;i++){const m=new T.Mesh(new T.PlaneGeometry(1,1),new T.MeshBasicMaterial({map:mist,transparent:true,depthWrite:false}));g.add(m);const x=rnd(-8,8),z=rnd(-5,5);moving.push((t,cam)=>{const u=(t*.12+i/9)%1;m.position.set(x+Math.sin(t*.4+i)*1.2,1+u*9,z);m.scale.setScalar(4+u*7);m.material.opacity=.55*Math.sin(u*Math.PI);m.quaternion.copy(cam.quaternion);});}
}
yield .38;
const seats=window.CROWD.map(s=>pointAt(track,(s.m+length)%length,s.side*(EDGE+s.off+1.8))); // 응원하는 자리에는 나무와 바위를 두지 않는다
yield* K.share(.38,.72,window.decorateCourse({scene,track,zones,course,land,env,add,lambert,std,scatter,at,moving,calm,crowd,roof,roofMats,lantern,cap,placed,avoid:(x,z)=>x>4&&x<66&&z<-14&&z>-62||Math.hypot(x-96,z-54)<21||seats.some(q=>Math.hypot(x-q.x,z-q.z)<5.6),seats}));
yield .72;
add(join(lampFrame),beam,{cast:true});add(join(lamp),new T.MeshBasicMaterial({vertexColors:true}),{get:false});
yield;
{// 등불 둘레의 은은한 빛
  const halo=paint(128,128,(q)=>{const s=q.createRadialGradient(64,64,2,64,64,62);s.addColorStop(0,'rgba(255,214,120,.8)');s.addColorStop(.4,'rgba(255,170,80,.28)');s.addColorStop(1,'rgba(255,150,60,0)');q.fillStyle=s;q.fillRect(0,0,128,128);});
  const mat=new T.MeshBasicMaterial({map:halo,transparent:true,depthWrite:false,blending:T.AdditiveBlending,fog:false,opacity:.55}),mesh=new T.InstancedMesh(new T.PlaneGeometry(2.6,2.6),mat,glows.length);mesh.frustumCulled=false;scene.add(mesh);
  moving.push((t,cam)=>{glows.forEach((p,i)=>mesh.setMatrixAt(i,M.compose(V.set(...p),cam.quaternion,S.setScalar(1))));mesh.instanceMatrix.needsUpdate=true;});
}
// ---- 응원하는 손님: model-crowd.js ----
window.CROWD.level=m=>road(nodes[Math.round(((m+length)%length)/step)%count]);
yield* K.share(.74,.98,window.createCrowd({scene,track,crowd,land,EDGE,beam,add,placed,calm,moving,shaded}));
yield .98;
for(const m of [...scene.children])if(m.isMesh&&!m.isInstancedMesh&&!m.renderOrder&&!m.material.transparent&&m.position.lengthSq()===0&&(m.geometry.index?.count||0)>4500){m.geometry.computeBoundingSphere();const r=m.geometry.boundingSphere.radius;if(r>38)carve(m,r>400||!m.castShadow?100:44);}
// 구간마다 공기 색과 안개가 천천히 바뀐다
const tint=ZN=>({fog:new T.Color(ZN.fog),air:new T.Color(ZN.air),bounce:new T.Color(ZN.bounce),haze:ZN.haze}),moods=new Map(zones.ZONES.map(z=>[z,tint(z)]));let last=-1;
function mood(i,snap){const [a,b,t]=zones.blend(i,8),A=moods.get(a),B=moods.get(b),k=snap?1:.06,f=scene.fog;for(const [to,key] of [[f.color,'fog'],[air.color,'air'],[air.groundColor,'bounce']])to.lerp(tmp.copy(A[key]).lerp(B[key],t),k);f.near+=(mix(A.haze[0],B.haze[0],t)-f.near)*k;f.far+=(mix(A.haze[1],B.haze[1],t)-f.far)*k;}
const tmp=new T.Color();
return {sky,zoneAt:(x,z)=>zones.zoneOf(zones.near(x,z).i),step(t,cam,stage,fresh=true){const i=zones.near(cam.position.x,cam.position.z).i;mood(i,last<0||Math.abs(i-last)>12&&Math.abs(i-last)<count-12);last=i;sky.position.set(cam.position.x,0,cam.position.z);for(const f of moving)f(t,cam,stage,i);
  // 무엇을 그릴지는 그림자를 새로 만들 때나 카메라가 꽤 움직였을 때만 다시 고른다
  cam.getWorldDirection(aim);if(fresh||cam.whole||looked.distanceToSquared(cam.position)>20||aimed.dot(aim)<.9985){looked.copy(cam.position);aimed.copy(aim);const P=cam.whole?null:sight(cam);for(const f of packs)f(P,cam);}}}; // stage: 무대에 선 손님이 길가에 한 번 더 보이지 않게
};
