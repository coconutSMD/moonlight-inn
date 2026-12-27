(function(){
'use strict';
// 공통 채색 도구. 초기화 때만 실행한다. 게임이 배치에 사용하는 난수와 독립적이다.
function tile05(paint,name,W,H,scale,repeat,draw){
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
    function ellipse(x,y,a,b,angle,c){
      const u=a*Math.cos(angle),v=a*Math.sin(angle),k=b*Math.cos(angle),l=b*Math.sin(angle),pts=[];
      for(let j=0;j<20;j++){
        const t=j*Math.PI/10;pts.push([x+u*Math.cos(t)-l*Math.sin(t),y+v*Math.cos(t)+k*Math.sin(t)]);
      }
      poly(pts,c);
    }
    function wrap(x,y,r,fn){
      for(let X=x-W;X<=x+W+.001;X+=W)for(let Y=y-H;Y<=y+H+.001;Y+=H)
        if(X>-r&&Y>-r&&X<W+r&&Y<H+r)fn(X,Y);
    }
    let seed=3721;const random=()=>((seed=Math.imul(1664525,seed)+1013904223>>>0)/4294967296);
    draw({rect,disc,poly,stroke,mix,grad,ellipse,wrap,random,w,h,d});
    g.putImageData(image,0,0);
  },{repeat});
  tex.name='Inn05/'+name;
  return tex;
}

// 장면 생성이 끝나고 공간별로 묶기 전에 한 번만 적용한다. 프레임 루프와 난수에는 개입하지 않는다.
function attachVillage(kits){
  const old=window.decorateCourse;
  if(!old||old.innVillage)return;
  function* decorate(ctx){
    const first=ctx.scene.children.length;
    const K=window.KartShapes,T=K.T;
    const answer=yield* K.share(0,.55,old.call(this,ctx));
    const before=ctx.scene.children.slice(0,first),extra=ctx.scene.children.slice(first);
    const scene={...ctx,K,T,paint:K.paint,before,extra,
      find:(p,i)=>extra.find(m=>m.isMesh&&m.geometry.attributes.position.count===p&&m.geometry.index?.count===i),
      count:m=>m?.geometry?.attributes.position.count||0};
    for(const [i,kit] of kits.entries()){
      const task=yield* kit(scene);yield .55+.45*(i+1)/kits.length;
      if(!task)console.warn('[모량여관] '+kit.name+' 적용 대상이 바뀌어 건너뛰었습니다.');
    }
    return answer;
  }
  decorate.innVillage=true;
  window.decorateCourse=decorate;
}
function studio(T,key){
  const sat=t=>Math.max(0,Math.min(1,t));
  const swatches=new Map(),sample=n=>{if(!swatches.has(n))swatches.set(n,new T.Color(n));return swatches.get(n)};
  const tone=(c,a,b,t)=>c.copy(sample(a)).lerp(sample(b),sat(t));
  function shade(m,func,useUV=false){
    const g=m.geometry,{position:p,normal:n,color:old,uv}=g.attributes;
    const colors=new Float32Array(3*p.count),coords=useUV?new Float32Array(2*p.count):null;
    const col=new T.Color();
    for(let j=0;j<p.count;j++){
      if(old)col.fromBufferAttribute(old,j);else col.setRGB(1,1,1);
      const pair=func(col,p.getX(j),p.getY(j),p.getZ(j),n.getX(j),n.getY(j),n.getZ(j),j,uv);
      colors[j*3]=col.r;colors[j*3+1]=col.g;colors[j*3+2]=col.b;
      if(coords){coords[2*j]=pair[0];coords[2*j+1]=pair[1];}
    }
    g.setAttribute('color',new T.BufferAttribute(colors,3));
    if(coords)g.setAttribute('uv',new T.BufferAttribute(coords,2));
    m.material.vertexColors=true;
  }
  function skin(m,map,shine){
    const mat=m.material.clone();
    mat.name='Inn05/'+key;
    if(map)mat.map=map;
    if(shine!==undefined&&mat.isMeshStandardMaterial)mat.roughness=shine;
    m.material=mat;return mat;
  }
  // 원래 움직이던 텍스처와 offset. 그려진 표면만 교체한다.
  function flowing(m,image){
    const t=m.material.map;
    t.image=image.image;t.name=image.name;t.needsUpdate=true;
    m.material.name='Inn05/'+key;
    image.dispose();
  }
  return {tone,sat,skin,shade,flowing};
}
function blossom(d,x,y,r,a=0){
  const {ellipse,disc}=d;
  for(let i=0;i<5;i++){
    const t=a+2*Math.PI*i/5;
    ellipse(x+r*.58*Math.sin(t),y-r*.58*Math.cos(t),r*.37,r*.49,t,0xfffaf1);
  }
  disc(x,y,r*.25,0xffc540);
}
// 본관만 붉은 기와와 청록 현판을 쓴다. 출발 문은 03번의 재질을 유지한다.
function innPaint(paint){
  const roof=tile05(paint,'inn_roof',384,384,1,true,({rect,grad,wrap,ellipse,stroke})=>{
    rect(0,0,384,384,0x85203b);
    for(let j=0;j<4;j++)for(let i=0;i<4;i++){
      const x=i*96+j%2*48,y=j*96,k=(i*3+j)%4;
      wrap(x+48,y+48,78,(u,v)=>{
        const X=u-48,Y=v-48;
        rect(X+1,Y,94,95,0xa52636,20);
        rect(X+3,Y,90,90,grad(Y,Y+88,[0xa72241,0xbd2434,0xbb2947,0xaa1639][k],[0xff8556,0xff6843,0xff9a51,0xff7046][k]),17);
        rect(X+7,Y+9,13,56,grad(Y+10,Y+60,0xc6353b,0xff854b),7);
        rect(X+65,Y+7,15,53,grad(Y+10,Y+57,0xaf2239,0xec4b34),7);
        stroke([[X+10,Y+72],[X+16,Y+78],[X+32,Y+81],[X+64,Y+81],[X+81,Y+75]],5,0xffbd75);
        ellipse(X+21,Y+67,9,4,.17,0xffdb88);
      });
    }
  });
  const wood=tile05(paint,'inn_timber',512,512,1,false,d=>{
    const {rect,poly,disc,grad,stroke,random}=d;
    rect(0,0,512,512,0xffffff);
    for(let j=0;j<10;j++){
      const y=j*25;
      rect(0,y,384,25,grad(y,y+25,0xe8ac94,0xffedc4));rect(0,y+24,384,1,0xb56256);
      for(let k=0;k<6;k++){const x=24+random()*284,b=y+6+random()*14;poly([[x-22,b],[x+12,b-3],[x+59,b],[x+20,b+1]],k%2?0xffedc8:0xe7b498);}
    }
    // 청록색 대문. 다섯 문짝에 이어지는 금박과 매화 문양.
    rect(0,256,222,256,grad(256,509,0x225581,0x0fada4));
    for(let i=0;i<5;i++){
      rect(44*i+3,259,40,248,grad(259,497,i%2?0x11597d:0x0e6f91,i%2?0x1ab0aa:0x1fbcb1));
      rect(44*i+4,273,3,217,0x42dbbb);
    }
    for(const y of [268,304,477]){
      rect(0,y,222,13,0x993c2c);rect(0,y,222,10,grad(y,y+10,0xffea76,0xeb8024));
      for(const x of [11,52,110,167,209])disc(x,y+5,2.6,0xfff5c1);
    }
    for(const [k,c] of [[57,0xef8925],[51,0xffdf77],[46,0x163863]])poly([[110-k,385],[110,385-k],[110+k,385],[110,385+k]],c);
    blossom(d,110,385,33);
    rect(239,256,146,256,grad(256,511,0x14376b,0x26abac));
    for(let k=0;k<6;k++){const y=263+k*45;rect(248,y,128,8,0x159297);rect(250,y,123,2,0x35d2bf);}
    for(const y of [269,473]){rect(242,y,142,28,grad(y,y+27,0xfff481,0xf18224));disc(313,y+14,9,0xfffaaf);}
    rect(405,268,98,233,grad(268,498,0xffb53b,0xffe476));
    for(let k=0;k<5;k++)rect(412,282+k*46,85,6,0xfff5c6);
    rect(405,72,98,156,grad(72,227,0xffac34,0xfffcac));
    for(const y of [85,102,193,211])rect(405,y,98,4,0xf3893d);
  });
  const sign=tile05(paint,'inn_sign',540,100,2,false,d=>{
    const {rect,grad,poly,disc,ellipse,stroke}=d;
    rect(0,0,540,100,0x541f37);rect(2,2,536,96,grad(2,97,0xfff49d,0xe67720),15);
    rect(7,7,526,86,grad(8,92,0x126888,0x182d5d),11);rect(11,11,518,78,0x45b0a9,9);rect(13,13,514,74,grad(13,87,0x195679,0x133160),7);
    for(const x of [53,487]){poly([[x-27,50],[x,23],[x+27,50],[x,77]],0x19a8b0);blossom(d,x,50,19,.1);}
    for(const x of [22,518])for(const y of [22,78])disc(x,y,3,0xffdf61);
    // 모 량 여 관
    const paths=[
      [[114,25],[166,25],[166,48],[114,48],[114,25]],[[140,50],[140,73]],[[108,74],[172,74]],
      [[198,23],[228,23],[228,35],[198,35],[198,47],[230,47]],[[244,21],[244,49]],[[244,27],[257,27]],[[244,41],[257,41]],
      [[339,22],[339,77]],[[319,39],[338,39]],[[319,59],[338,59]],
      [[368,25],[404,25],[401,45]],[[385,38],[385,55]],[[365,56],[407,54]],[[417,22],[417,62]],[[418,40],[430,40]],[[378,65],[378,77],[419,77]]
    ];
    for(const [x,y,a,b] of [[223,67,20,11],[299,49,18,23]])
      paths.push(Array.from({length:33},(_,j)=>[x+a*Math.cos(j*Math.PI/16),y+b*Math.sin(j*Math.PI/16)]));
    for(const [off,r,c] of [[3,14,0x0c2249],[2,10,0xffb74d],[0,8,0xfff6cf]])for(const line of paths)stroke(line.map(([x,y])=>[x,y+off]),r,c);
  });
  return {roof,wood,sign};
}
function* apply_inn({before,T,paint,count}){
  const g=before.find(m=>m.isGroup&&m.position.x===33&&m.position.z===-37);
  if(!g||g.children.length!==12||count(g.children[0])!==91369)return false;
  const {tone,sat,skin,shade}=studio(T,'inn'),{roof,wood,sign}=innPaint(paint);
  const [base,lit,...rest]=g.children;
  skin(base,wood,.55);
  shade(base,(c,x,y,z,nx,ny,nz)=>{
    const color=c.getHex(),v=.51+.28*ny-.23*nx+.13*nz;
    let u=.89,t=.95;
    switch(color){
      case 0xa8683c:
        tone(c,0xff9953,0xffda94,.4+.27*ny-.09*nx);
        u=.012+.72*sat(.5+x/(y>11?15:40));t=.984-.46*sat(y>11?(17.3-y)/5.4:(9.5-y)/8.2);break;
      case 0x8a5230:tone(c,0x973853,0xd76439,v);break;
      case 0x7a452a:
        if(y<9.82&&Math.abs(x)<20.65&&z<8.01&&y<9.72){
          const cx=(Math.abs(x)<8?5:Math.abs(x)<16?12.5:20)*Math.sign(x);
          c.set(0xffffff);u=.48+.24*sat(.5+(x-cx)/1.15);t=.013+.474*sat((y-1.2)/8.6);
        }else tone(c,0x602345,0xd34d24,v);break;
      case 0xd99a4a:case 0xffc64a:tone(c,0xe16b1d,0xffea76,v);break;
      case 0xa8652f:tone(c,0x803041,0xda692e,v);break;
      case 0xc5b9ae:tone(c,0xfe9534,0xffee9b,v);break;
      case 0x8f5226:case 0xb06c36:case 0xa3622f:
        c.set(0xffffff);u=.004+.421*sat(.5+x/5);t=.004+.49*sat((y-1.65)/5.9);break;
      case 0x5a2f20:c.set(0x461e36);break;
      default:if(y<1.65)tone(c,0x635185,0xf1dbbb,v*.66+.06*(Math.round(x)%3)+y*.16);else tone(c,0x502747,0xfab424,v);
    }
    return [u,t];
  },true);
  skin(lit,wood);shade(lit,(c,x,y,z,nx,ny)=>{
    if(z>8.31)tone(c,0xf7252c,0xffd23d,1-Math.abs(y-6.52)*1.14);
    else{c.set(0xffffff);return [.89,.56+.29*sat(y>11?(y-13.5)/2.4:(y-3.75)/3.3)];}
    return [.88,.95];
  },true);
  const tile=skin(rest[0],roof);
  for(const m of rest.slice(0,8)){
    m.material=tile;
    shade(m,(c,x,y,z,nx,ny,nz,j,uv)=>{
      const e=Math.min(1,Math.abs(uv.getY(j))/(m.position.y>12?2.81:4.12));
      c.setRGB(1.19,1.10,1.07).multiplyScalar(.95+.21*e);
      return [uv.getX(j)*.48,uv.getY(j)*.60];
    },true);
  }
  skin(rest[8],null,.29);shade(rest[8],(c,x,y,z,nx,ny)=>tone(c,Math.abs(x)>3.3?0xe9851b:0x153963,Math.abs(x)>3.3?0xfff282:0x40e1d2,.53+.42*ny-.13*nx));
  const plaque=skin(rest[9],sign);plaque.color.setRGB(1.38,1.38,1.38);
  const uv=rest[9].geometry.attributes.uv;for(let j=0;j<uv.count;j++)uv.setY(j,uv.getY(j)*1.16-.18);
  return true;
}
// 거리의 17채. 앞면이 도로를 향하는 원래 방향과 같은 좌표계를 사용한다.
function shopsPaint(paint){
  const roof=tile05(paint,'shop_roof',256,256,1,true,({rect,grad,stroke,disc})=>{
    rect(0,0,256,256,0x102653);
    for(let i=0;i<2;i++)for(let j=0;j<2;j++){
      const x=i*128,y=j*128;
      rect(x+2,y,124,124,grad(y,y+121,0x1d3366,0x3e87b6),10);
      rect(x+12,y,34,118,grad(y,y+118,0x244476,0x59beda),12);
      rect(x+18,y+2,9,98,grad(y+2,y+95,0x396199,0x8ddfe8),5);
      rect(x+81,y,38,117,grad(y,y+105,0x162452,0x28568f),9);
      stroke([[x+7,y+106],[x+18,y+115],[x+108,y+115],[x+121,y+108]],7,0x71d1d9);
      disc(x+33,y+105,5,0xb3f2f4);
    }
  });
  const cloth=tile05(paint,'shop_front',512,256,1,false,d=>{
    const {rect,grad,ellipse,poly,stroke,disc}=d;
    rect(0,0,512,256,0xffffff);
    for(let i=0;i<4;i++){
      const x=i*128;rect(x,1,128,192,grad(1,165,[0xb22131,0x096d85,0x1958aa,0xbc360e][i],[0xff6545,0x32e7c1,0x66c9ff,0xffc11b][i]));
      rect(x+6,9,9,103,grad(5,114,0xffffff,0xffecb2),4);
      rect(x,130,128,7,0xffdf63);rect(x,171,128,10,0xffcd3c);
      blossom(d,x+68,86,26,i*.45);
    }
    rect(0,202,240,54,grad(202,256,0x43315f,0x24334e));
    for(let i=0;i<10;i++){rect(8+i*24,206,6,50,0x8a5256);disc(11+i*24,210,2,0xffc245);}
    rect(256,205,128,51,grad(205,256,0xffe5ad,0xfffef0));
    rect(256,241,128,7,0xffc33f);rect(256,226,128,3,0xffd267);
    rect(362,208,32,48,0xffffff);rect(399,208,113,48,grad(208,256,0x9a4b39,0xe58d39));
    for(let k=0;k<5;k++)rect(404+k*23,209,3,47,0x763448);
  });
  const sign=tile05(paint,'shop_signs',768,192,1,false,d=>{
    const {rect,disc,ellipse,grad,stroke,poly}=d;
    for(let k=0;k<4;k++){
      const a=192*k,x=a+96;
      rect(a,0,192,192,0x4d2841);rect(a+3,3,186,186,grad(3,187,0xfff38c,0xe77a15),21);
      rect(a+10,10,172,172,grad(10,179,[0xee534b,0x0bbfb6,0x3396dc,0xd95890][k],[0x9e1537,0x0e537b,0x203c8d,0x912354][k]),16);
      for(const X of [a+24,a+168])for(const y of [24,168])disc(X,y,5,0xffe68b);
      if(k===0){
        ellipse(x,134,68,18,0,0x67203e);ellipse(x,129,68,12,0,0x42dba4);
        for(const [u,y,t] of [[0,76,0xffb6d3],[-29,109,0x9ce275],[29,109,0xfffcce]]){
          ellipse(x+u,y,34,29,0,0xa54234);ellipse(x+u,y-5,32,28,0,grad(y-33,y+21,0xffffff,t));ellipse(x+u-11,y-18,8,5,-.4,0xffffff);
        }
      }else if(k===1){
        ellipse(x+51,98,20,18,0,0xffedaf);ellipse(x+51,98,12,10,0,0x136689);
        ellipse(x,140,62,10,0,0xffdc56);
        ellipse(x,90,53,47,0,0xffefc8);rect(x-56,34,112,48,0x1598ad,11);
        ellipse(x,82,55,14,0,0xfffcef);ellipse(x,82,47,9,0,0x974027);blossom(d,x,111,17);
        for(const u of [-13,11])stroke([[x+u,60],[x+u+6,51],[x+u-2,42],[x+u+2,32]],7,0xfff2ce);
      }else if(k===2){
        poly([[x+14,95],[x+68,57],[x+63,94],[x+68,133]],0xffb72c);
        ellipse(x-12,96,58,37,0,grad(60,130,0xff9931,0xfff196));ellipse(x-17,108,47,19,0,0xfff1c4);
        for(const u of [-7,12])stroke([[x+u,69],[x+u-9,91],[x+u+1,113]],7,0xff8148);
        disc(x-43,90,10,0x233464);disc(x-46,86,4,0xffffff);
        disc(x-54,45,6,0xb9ffff);disc(x-35,32,4,0x7aeafa);
      }else{
        poly([[x-38,37],[x,46],[x+38,37],[x+20,76],[x-19,76]],0xffe77b);
        ellipse(x,109,55,45,0,grad(61,150,0xffbd36,0xff7943));rect(x-35,60,70,12,0xfef3b4,5);
        disc(x,108,27,0xb72b47);blossom(d,x,108,20);
      }
    }
  });
  return {roof,cloth,sign};
}
function* apply_shops({T,paint,find,track,at,land}){
  const body=[[15640,24516],[20009,31212],[23766,37152],[8126,12636]].map(a=>find(...a));
  const top=find(18700,97920),icons=find(68,102);
  if(!body.every(Boolean)||!top||!icons)return false;
  const {skin,tone,shade,sat}=studio(T,'shops'),{roof,cloth,sign}=shopsPaint(paint);
  const spots=[[952,1],[968,1],[984,1],[1000,1],[944,-1],[960,-1],[977,-1],[993,-1],[1010,-1],[8,-1],[24,-1],[40,-1],[57,-1],[74,-1],[91,-1],[84,1],[101,1]];
  const E=window.Race.TUNE.half+window.Race.TUNE.verge;
  const state=spots.map(([m,s],k)=>{
    const q=track.nodes[Math.round(m/track.step)%track.count],p=at(q,s*(E+8.2)),a=q.a-s*Math.PI/2;
    return {k,c:Math.cos(a),s:Math.sin(a),h:land(p[0],p[2]),x:p[0],z:p[2],len:k%3===1?4369:3757};
  });
  body.forEach((mesh,block)=>{
    let shop=state[[0,4,9,15][block]],start=0;
    skin(mesh,cloth);
    shade(mesh,(c,X,Y,Z,nx,ny,nz,j)=>{
      if(j>=start+shop.len){start+=shop.len;shop=state[shop.k+1];}
      const x=(X-shop.x)*shop.c-(Z-shop.z)*shop.s,y=Y-shop.h,z=(X-shop.x)*shop.s+(Z-shop.z)*shop.c;
      const k=shop.k%4,b=.47+.33*ny-.18*nx+.09*nz,key=c.getHex();
      switch(key){
        case 0xc9453c:case 0xfff2dc:{
          const u=(x+5.814)/.969,strip=Math.max(0,Math.min(7,Math.round(u-.45))),v=sat((z-3.4)/2.10+(y<3.2?.14:0));
          c.setRGB(1.25,1.22,1.20);
          if(key===0xfff2dc)return [.51+sat(u-strip)*.23,.19-.18*v];
          return [(.04+sat(u-strip)*.92+k)/4,.985-.706*v];
        }
        case 0x5a2f20:
          if(y<4.1){c.set(0xffffff);return [.01+sat((x+5.47)/7.08)*.45,.2-.19*sat((3.55-y)/2.5)];}
          c.set(0x54213a);break;
        case 0xb06c36:c.set([0x84cdec,0xffc156,0x68ffd3,0x92ceff][k]);return [.79+sat((x-2.62)/2.28)*.2,.17-.15*sat(y/4)];
        case 0x8a4a2e:
          if(y>4.26&&ny>-.6&&Math.abs(x)>4.9)tone(c,0xbc4822,0xffcf4b,b);
          else tone(c,0x69203a,0xd34427,b);break;
        case 0xc9bcb0:tone(c,0x655e87,0xffdebe,b);break;
        case 0xfbecd0:tone(c,[0xffb774,0x80d8c8,0xb5c8ff,0xffbc75][k],0xfffae1,.27+.60*sat(y/5)+.12*ny);break;
        case 0xc17d3f:tone(c,0xac3b24,0xffc443,b);break;
        case 0x27324f:tone(c,0x1a3363,0x3bc0cf,b);break;
        case 0xffe6a8:tone(c,0xffab3a,0xfffdda,.48+.42*(y-6.3));break;
        case 0xa8652f:c.set(0x9a4031);break;
        default:tone(c,key===0xf2a552?0xff7044:0xffb831,0xfff8b2,.43+.51*ny-.13*nx);
      }
      return [.732,.083];
    },true);
  });
  skin(icons,sign);skin(top,roof,.53);
  shade(top,(c,x,y,z,nx,ny,nz,j,uv)=>{
    const k=Math.floor(j/1100)%4;
    c.set([0xbcdeff,0xaaffef,0xd7d4ff,0xf8e0ff][k]).multiplyScalar(1.17);
    return [uv.getX(j)*.55,uv.getY(j)*.55];
  },true);
  return true;
}
// 온천 연못, 돌 테두리, 계곡과 폭포, 석등. 물의 UV 이동은 개발판에서 계속 담당한다.
function spaPaint(paint){
  const pool=tile05(paint,'spring_pool',512,512,1,false,({rect,ellipse,disc,stroke,random,mix})=>{
    rect(0,0,512,512,0xfff5c2);
    for(let i=257;i>0;i--){
      const f=i/256;
      disc(256,256,i,f>.79?mix(0x19d5cb,0xb5ffe0,(f-.79)*4.75):mix(0x0979bf,0x14d3d3,f*f*1.53));
    }
    for(let j=0;j<73;j++){
      const a=random()*Math.PI*2,r=Math.sqrt(random())*210,l=3+random()*20,x=256+Math.cos(a)*r,y=256+Math.sin(a)*r;
      ellipse(x,y,l,l*.14,-.4,j%2?0x44e1e8:0x14aecb);
      if(j%6===0){ellipse(x,y-3,l*.73,2,-.4,0xeaffed);disc(x+l+2,y-7,2.3,0xffffff);}
    }
    for(let k=0;k<17;k++){
      const a=k*.37,r=210+random()*34;
      const L=Array.from({length:21},(_,j)=>[256+Math.cos(a+j*.018)*r,256+Math.sin(a+j*.018)*r]);
      stroke(L,k%2?4:2,0xc2fff0);
    }
  });
  const water=tile05(paint,'spring_water',512,512,1,true,({rect,stroke,ellipse,wrap,random,disc,poly})=>{
    rect(0,0,512,512,0x12aec8);
    for(let j=0;j<48;j++){
      const x=random()*512,y=random()*512,r=34+random()*60;
      wrap(x,y,r+4,(X,Y)=>ellipse(X,Y,r,r*.6,-.24,[0x19c6c9,0x16b9db,0x18d3d1,0x0ca5c8][j%4]));
    }
    for(let j=0;j<50;j++){
      const x=random()*512,y=random()*512,r=random()*33+8;
      wrap(x,y,49,(X,Y)=>{
        const c=j%3?0x79eee9:0xccfffa;
        poly([[X-r,Y+1],[X-r*.27,Y-3],[X+r,Y-5],[X+r*.12,Y+1]],c);
        if(j%4===0)ellipse(X+10,Y+6,6,1.8,0,0xd8fffe);
      });
    }
    for(let j=0;j<10;j++)wrap(random()*512,random()*512,16,(x,y)=>{
      poly([[x,y-13],[x+2,y-3],[x+10,y],[x+2,y+2],[x,y+13],[x-2,y+2],[x-10,y],[x-2,y-3]],0xffffff);
      disc(x+10,y+7,1.8,0xbcfcff);
    });
  });
  const falls=tile05(paint,'waterfall',256,512,1,true,({rect,wrap,grad,random})=>{
    rect(0,0,256,512,0x28c5ee);
    for(let k=0;k<10;k++)rect(6+k*25,0,18,512,k%3?0x83f3f7:0x30e0fa);
    for(let j=0;j<64;j++){
      const x=random()*256,y=random()*512,w=3+random()*10,h=28+random()*144;
      wrap(x,y,190,(a,b)=>rect(a,b,w,h,grad(b,b+h,j%2?0xefffff:0xa5ffff,j%3?0x4ad8f2:0xffffff),w*.5));
    }
    for(const x of [0,248])rect(x,0,8,512,0xd4fffc);
  });
  const pebble=tile05(paint,'spa_stone',256,256,1,true,({rect,ellipse,random,wrap})=>{
    rect(0,0,256,256,0xf5f8ff);
    for(let j=0;j<95;j++)wrap(random()*256,random()*256,18,(x,y)=>ellipse(x,y,2+j%14,1+j%3,-.21,j%2?0xe1e6f8:0xfffbe8));
  });
  return {pool,water,falls,pebble};
}
function* apply_spa({T,paint,find,count,before,extra}){
  const poolGroup=before.find(m=>m.isGroup&&m.position.x===96&&m.position.z===54);
  const stream=before.filter(m=>m.material?.isMeshStandardMaterial&&m.material.map?.image?.height===512&&m.material.roughness===.12&&!m.geometry.attributes.color);
  const falls=extra.filter(m=>count(m)===65&&m.material.map?.image?.height===256&&m.material.transparent);
  const lamp=find(2395,3036),foam=find(1617,6300);
  if(!poolGroup||count(poolGroup.children[1])!==3776||!stream.length||falls.length!==3||!lamp||!foam)return false;
  const {skin,tone,flowing,shade}=studio(T,'spa'),ink=spaPaint(paint);
  const [pool,stone]=poolGroup.children;
  skin(pool,ink.pool,.16).color.set(0xffffff);
  skin(stone,ink.pebble,.74);shade(stone,(c,x,y,z,nx,ny,nz)=>{
    const moss=c.g>c.r*1.26;
    if(moss)tone(c,0x19a577,0xd5fc5e,ny*.8-.23*nx);
    else tone(c,0x243e70,0xdbe9e5,.24+.42*ny-.13*nx+.06*Math.sin(x*3)+.05*y);
    return [(x+.63*z)*.38,(y+.38*z)*.42];
  },true);
  flowing(stream[0],ink.water);flowing(falls[0],ink.falls);
  skin(foam);
  shade(foam,(c,x,y,z,nx,ny)=>tone(c,0x50daf8,0xf9ffff,.45+.65*ny));
  skin(lamp,null,.38);
  shade(lamp,(c,x,y,z,nx,ny)=>{
    const t=.5+.31*ny-.16*nx;
    if(y>3.52||y>1.86&&y<2.1)tone(c,0xfe6a1f,0xffed82,t);
    else if(y>2.91)tone(c,0x11225a,0x2588b2,t);
    else if(c.r>.89&&c.g>.56)tone(c,0xff861c,0xfff5a6,1-Math.abs(y-2.5));
    else tone(c,0x394370,0x9ad7e1,t);
  });
  return true;
}
// 벚꽃 고개의 문. 붉은 기둥에 꽃과 금박 띠를 더한다.
function archPaint(paint){
  const sash=tile05(paint,'blossom_post',256,512,1,false,d=>{
    const {rect,grad,poly,disc,stroke}=d;
    rect(0,0,256,512,grad(0,512,0xfa3d3e,0xb51446));
    for(let i=0;i<80;i++)rect(3*i,0,3,512,i%17===1?0xd52542:0xef3744);
    for(const y of [19,358]){
      rect(0,y,256,120,grad(y,y+120,0x114984,0x0e98a7));
      for(const j of [0,103]){
        rect(0,y+j,256,16,0xff9926);rect(0,y+j+1,256,7,0xffec70);
      }
      for(let i=0;i<3;i++){
        const x=43+85*i;
        poly([[x-40,y+60],[x,y+21],[x+40,y+60],[x,y+99]],0x13c5be);blossom(d,x,y+60,25);
      }
    }
    rect(0,150,256,6,0xffbc33);rect(0,344,256,6,0xffbc33);
    blossom(d,128,247,48);blossom(d,62,305,16);blossom(d,184,186,17);
    rect(0,481,256,31,0xffffff);
  });
  return {sash};
}
function* apply_arch({T,paint,find,track,at}){
  const gate=find(3563,9024);if(!gate)return false;
  const {skin,shade,tone,sat}=studio(T,'arch'),{sash}=archPaint(paint);
  const n=track.nodes[Math.round(127/track.step)],p=at(n,0),a=n.a+Math.PI,edge=window.Race.TUNE.half+window.Race.TUNE.verge+1.7;
  skin(gate,sash,.35);
  shade(gate,(c,X,Y,Z,nx,ny,nz)=>{
    const x=Math.abs((X-p[0])*Math.cos(a)-(Z-p[2])*Math.sin(a)),y=Y-p[1],k=c.getHex(),l=.54+.41*ny-.24*nx+.1*nz;
    if(Math.abs(x-edge)<.64&&c.g<c.r*.12&&k!==0xc42f30&&k!==0xef5a4c){
      c.setRGB(1.18,1.22,1.17);
      return [.06+.88*sat((x-edge+.6)/1.2),.064+.93*sat(y/10.5)];
    }
    if(k===0xffb0cc)tone(c,0xff3280,0xffe3ef,l);
    else if(k===0xef5a4c||k===0xc42f30)tone(c,0x9c1344,0xff6133,l);
    else if(k===0xd8cfc4)tone(c,0x22305f,0x3ec1c3,l);
    else tone(c,0xf87a17,0xfff992,l);
    return [.5,.026];
  },true);
  return true;
}
// 꽃밭의 방앗간. 바퀴의 원점, 회전축 및 주기를 그대로 둔다.
function millPaint(paint){
  const straw=tile05(paint,'mill_thatch',512,512,1,false,({rect,disc,stroke,random,ellipse,poly,grad})=>{
    rect(0,0,512,512,0xffffff);
    for(let i=240;i>0;i--){
      const v=i%71;
      disc(256,256,i,v<7?0xbd5324:v<17?0xef871e:v<51?0xffbf36:0xffdf57);
    }
    for(let j=0;j<1650;j++){
      const a=random()*Math.PI*2,r=random()*206+12,len=4+random()*17;
      stroke([[256+Math.cos(a)*r,256+Math.sin(a)*r],[256+Math.cos(a)*(r+len),256+Math.sin(a)*(r+len)]],1+j%3,j%3?0xffde74:0xe78223);
    }
    for(const r of [71,139,206]){
      const line=Array.from({length:151},(_,j)=>[256+Math.cos(j*Math.PI/75)*r,256+Math.sin(j*Math.PI/75)*r]);
      stroke(line,8,0xb84f20);stroke(line,4,0xffbd48);
    }
    rect(0,0,81,81,grad(0,80,0x217f9a,0x145075));
    for(let i=0;i<5;i++)rect(4+16*i,3,3,77,0x35b2b4);
    for(const y of [9,61])rect(1,y,78,8,0xffc137);
  });
  const wood=tile05(paint,'mill_wheel',256,256,1,true,({rect,ellipse,grad,wrap,random})=>{
    rect(0,0,256,256,0xf6d9b1);
    for(let j=0;j<4;j++){
      const y=j*64;
      rect(0,y,256,62,grad(y,y+62,0xfff6df,0xffdcad));rect(0,y+58,256,6,0xaa7273);
      for(let k=0;k<8;k++)wrap(random()*256,y+10+random()*41,30,(x,Y)=>ellipse(x,Y,9+2*k,1.8,-.04,k%2?0xe9b19a:0xfff1c9));
    }
  });
  return {straw,wood};
}
function* apply_mill({T,paint,find,extra,count}){
  const shed=find(1891,2928),base=extra.find(m=>m.isGroup&&count(m.children[0])===8304);
  if(!shed||!base)return false;
  const {skin,shade,tone,sat}=studio(T,'mill'),{straw,wood}=millPaint(paint);
  const wheel=base.children[0],a=base.rotation.y,p=base.position;
  skin(shed,straw);shade(shed,(c,X,Y,Z,nx,ny,nz)=>{
    const x=(X-p.x)*Math.cos(a)-(Z-p.z)*Math.sin(a)+4.6,z=(X-p.x)*Math.sin(a)+(Z-p.z)*Math.cos(a)+.6,y=Y-p.y+2.6;
    const k=c.getHex(),light=.5+.32*ny-.18*nx;
    if(k===0xf3dfb8)tone(c,0xff9559,0xffedb5,.22+.12*y+.28*ny);
    else if(k===0x8a4a2e)tone(c,0x752444,0xe94824,light);
    else if(k===0xa8683c){c.set(0xffffff);return [.009+sat((x+2.35)/1.7)*.138,.853+sat(y/2.8)*.137];}
    else if(k===0xc98f3a)tone(c,0xa93036,0xeb6022,light);
    else{
      c.setRGB(1.15,1.12,1.14).multiplyScalar(.62+.48*sat((y-3.7)/.96));
      return [.5+x*.090,.5-z*.105];
    }
    return [.97,.965];
  },true);
  skin(wheel,wood);shade(wheel,(c,x,y,z,nx,ny,nz)=>{
    const k=c.getHex(),q=.47+.32*ny-.19*nx+.14*nz;
    if(k===0x5a2f20)tone(c,0x0a507e,0x2ae5d4,q);
    else if(k===0xb9763f)tone(c,0xc43a1f,0xffc02a,q);
    else tone(c,0x62213e,0xd4572c,q);
    return [x*.23+z*.22,y*.24+z*.135];
  },true);
  return true;
}
attachVillage([apply_inn,apply_shops,apply_spa,apply_arch,apply_mill]);
})();
