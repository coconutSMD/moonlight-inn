// 길가의 나무와 소품. 구간마다 숲도 볼거리도 다르다.
// 높은 것은 난간에서 3m 넘게 떨어뜨리고, 길 위로 나오는 것은 6m보다 높게 둔다. 카메라를 가리지 않기 위해서다.
window.decorateCourse=function*(ctx){
'use strict';
const {scene,track,zones,course,land,env,add,lambert,std,scatter,at,moving,calm,crowd,roof,roofMats,lantern,cap,placed,avoid,seats}=ctx,K=window.KartShapes,{T,TAU,mix,clamp,smooth,rnd,part,join,lathe,tube,rounded,surface,blob,paint}=K,{TUNE}=window.Race;
const {nodes,count,step}=track,{ZONES,zoneOf,outer,CLIFFS,cliffTop,near,LEN}=zones,{hash,rockMat,rockTex,dab,TINT}=course,EDGE=TUNE.half+TUNE.verge,V=new T.Vector3(),S=new T.Vector3(),M=new T.Matrix4(),Q=new T.Quaternion();
const nd=i=>nodes[((Math.round(i)%count)+count)%count],along=m=>Math.round(m/step),Z=Object.fromEntries(ZONES.map(z=>[z.id,z]));
const spin=()=>rnd(0,TAU),beam=std({roughness:.65}),plain=lambert(),both=lambert({side:T.DoubleSide});
const cliffOver=(i,side,s)=>{for(const c of CLIFFS)if(c.side===side){const t=cliffTop(c,((i%count)+count)%count);if(t>.6&&s>EDGE+c.off-1)return s<EDGE+c.off+5?-1:t+.55;}return 0;}; // -1: 바위벽 앞면이라 심을 수 없다
const spot=(i,side,s,lift=0)=>{const p=at(nd(i),side*s),over=cliffOver(i,side,s);if(over<0)return null;return {x:p[0],y:(over?p[1]+over:land(p[0],p[2]))+lift,z:p[2],over};};
const clear=(x,z,d=EDGE+2.6)=>near(x,z).d>=d;

// 공통 채색 도구. 초기화 때만 실행한다. 게임이 배치에 사용하는 난수와 독립적이다.
function innTile(paint,name,W,H,scale,repeat,draw){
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
  tex.name='Inn04/'+name;
  return tex;
}
// 기존 위치와 법선은 읽기만 하고 색과 텍스처 좌표를 기록한다.
function innBrush(T){
  const tint=(g,fn,coords=false)=>{
    const {position:p,normal:n,color:c}=g.attributes;
    const a=new T.Color(),xy=coords?new Float32Array(2*p.count):null;
    for(let j=0;j<p.count;j++){
      a.setRGB(c.getX(j),c.getY(j),c.getZ(j));
      const t=fn(a,p.getX(j),p.getY(j),p.getZ(j),n?.getX(j)||0,n?.getY(j)||0,n?.getZ(j)||0,j);
      c.setXYZ(j,a.r,a.g,a.b);
      if(xy){xy[j*2]=t[0];xy[j*2+1]=t[1];}
    }
    if(xy)g.setAttribute('uv',new T.BufferAttribute(xy,2));
    c.needsUpdate=true;return g;
  };
  const ramp=colors=>{
    const a=colors.map(c=>new T.Color(c));
    return (c,q)=>{
      const t=Math.min(1,Math.max(0,q))*(a.length-1),j=Math.min(a.length-2,Math.floor(t));
      return c.copy(a[j]).lerp(a[j+1],t-j);
    };
  };
  const mat=(id,map,options={})=>{
    const m=new T.MeshLambertMaterial({map,vertexColors:true,...options});m.name='Inn04/'+id;return m;
  };
  return {tint,ramp,mat};
}
// 나뭇잎은 덩어리 그림자, 작은 광택, 벚꽃 다섯 잎 순으로 쌓는다.
// 덤불은 grass.js에서 독립적으로 처리한다.
function* innTreePaint(paint){
  function canopy(pink){
    return innTile(paint,pink?'cherry':'canopy',384,384,1,true,({rect,disc,ellipse,wrap,grad,random})=>{
      rect(0,0,384,384,pink?0xf2cedf:0xe0ebec);
      for(let row=0;row<7;row++)for(let j=0;j<6;j++){
        const x=j*64+random()*32+(row%2)*24,y=row*384/7+random()*27,r=29+random()*20;
        const top=pink?0xfff9fa:0xfaffed,dark=pink?0xef95bd:0xb0cdd6;
        wrap(x,y,90,(X,Y)=>{
          for(const [a,b,k] of [[-.58,.08,.7],[.48,.01,.76],[0,-.22,.9]]){
            const U=X+a*r,V=Y+b*r;
            ellipse(U,V+3,r*k,r*k*.84,0,dark);
            ellipse(U,V,r*k,r*k*.83,0,grad(V-r*.66,V+r*.68,top,pink?0xfec7df:0xd3e2e8));
          }
        });
      }
      for(let i=0;i<55;i++){
        const x=random()*384,y=random()*384,r=4+random()*8;
        wrap(x,y,24,(u,v)=>{
          if(pink&&i%2===0){
            for(let j=0;j<5;j++){
              const a=j*Math.PI*.4;ellipse(u+Math.cos(a)*r*.7,v+Math.sin(a)*r*.7,r*.72,r*.48,a,0xfffaf6);
            }
            disc(u,v,r*.33,0xffac85);
          }else{
            ellipse(u,v,r,r*.46,-.66,0xffffff);ellipse(u-r*.98,v-r*.33,r*.75,r*.33,.48,pink?0xfff7fc:0xf5ffe9);
          }
        });
      }
    });
  }
  const wood=innTile(paint,'bark',256,384,1,true,({rect,ellipse,poly,wrap,random,grad})=>{
    rect(0,0,256,384,0xfde5d1);
    for(let i=0;i<38;i++){
      const x=random()*256,y=random()*384,h=19+random()*90,k=2+random()*6;
      wrap(x,y,130,(u,v)=>{
        poly([[u,v-h],[u+k,v-8],[u,v+h*.55],[u-2,v-14]],i%3?0xe3beb5:0xfff7db);
      });
    }
    for(const [u,v] of [[50,156],[181,325]]){
      ellipse(u,v,16,27,.1,0xc1949b);ellipse(u,v-4,12,21,.1,grad(v-26,v+12,0xe8b899,0xffeac7));ellipse(u,v,6,11,.1,0xc89b94);
    }
  });
  return {canopy:canopy(false),cherry:canopy(true),wood};
}
function* innTreeKit(T,paint,brush){
  const {mat,ramp,tint}=brush,tiles=yield* innTreePaint(paint);
  const paintLeaf=mat('tree',tiles.canopy),petals=mat('tree',tiles.cherry),wood=mat('tree',tiles.wood);
  const stalk=mat('tree',null),blade=mat('tree',null,{side:T.DoubleSide});
  const tones={
    oak:[0x095459,0x159551,0x6cde43,0xe3ffa0],
    tall:[0x10486a,0x138554,0x49cf59,0xc4fc67],
    cherry:[0x88386e,0xe9569d,0xffb6d6,0xfff9ed],
    maple:[0x892341,0xf54225,0xff9328,0xffeb68],
    red:[0x731646,0xc92751,0xf95a27,0xffbb42],
    ginkgo:[0xac4628,0xff9e19,0xffdc26,0xfffa93],
    pine:[0x0c495e,0x0a8e74,0x43cc7a,0xa7f87f]
  };
  const greens=ramp([0x064c54,0x059a71,0x8dea48,0xe1ff81]);
  function crown(g,kind){
    const color=ramp(tones[kind]),p=g.attributes.position,cone=kind==='pine';
    let min=Infinity,max=-Infinity;
    for(let i=0;i<p.count;i++){min=Math.min(min,p.getY(i));max=Math.max(max,p.getY(i));}
    tint(g,(c,x,y,z,nx,ny,nz)=>{
      const t=(y-min)/(max-min),sun=.5+.5*(ny*.85-nx*.42-nz*.16);
      let k=.55*t+.51*sun-.045;
      if(cone){const tier=(y-.76)/1.45;k=.19+.47*t+.18*(tier-Math.floor(tier))-.09*nx;}
      const glint=k>.72?.05:k<.38?-.046:0;
      color(c,k+glint).multiplyScalar(kind==='cherry'?1.14:1.16);
      return [(x+.67*z)*.19,(y+.23*z)*.21];
    },true);
    return [g,kind==='cherry'?petals:paintLeaf];
  }
  function trunk(g){
    const bark=ramp([0x5b2b46,0x985037,0xe09055,0xffbe6d]);
    tint(g,(c,x,y,z,nx,ny,nz)=>{
      bark(c,.27+.12*Math.min(y,2.5)-.16*nx-.07*nz);return [x*.94+z*.48+.04*Math.sin(y*2),y*.32];
    },true);
    return [g,wood];
  }
  function bamboo(g,isLeaf){
    tint(g,(c,x,y,z,nx,ny,nz)=>{
      const ring=!isLeaf&&c.b>.21;
      const value=isLeaf?.12+.64*c.g+.012*y-.12*nx:.26+.28*c.r+.013*y-.15*nx+.045*nz;
      if(ring)c.set(0xd0ff86);else greens(c,value);
    });return [g,isLeaf?blade:stalk];
  }
  return {crown,trunk,bamboo};
}
// 잔디 지면 · 가장자리 · 관목 · 풀잎. 돌바닥과 노면은 바꾸지 않는다.
function* innGrassPaint(paint){
  const lawn=innTile(paint,'lawn',512,512,1,true,({rect,ellipse,poly,wrap,random,grad})=>{
    rect(0,0,512,512,0xe8f6df);
    for(let i=0;i<55;i++){
      const x=random()*512,y=random()*512,r=random()*48+18;
      wrap(x,y,75,(a,b)=>ellipse(a,b,r,r*.56,.22,i%2?0xe1f5dd:0xf4fbe3));
    }
    for(let k=0;k<146;k++){
      const x=random()*512,y=random()*512,r=3+random()*7;
      wrap(x,y,26,(a,b)=>{
        ellipse(a,b,r*.95,r*.24,.1,0xc6e1d2);
        const top=k%4?0xffffe1:0xf6fff4;
        poly([[a-r*.37,b+r*.1],[a-r,b-r*.85],[a-r*.08,b-r*.4],[a+r*.33,b-r*1.38],[a+r*.52,b-r*.34],[a+r*1.24,b-r*.73],[a+r*.55,b+r*.08]],grad(b-r,b,top,0xd4ecd7));
      });
    }
  });
  const bush=innTile(paint,'shrub',256,256,1,true,({rect,ellipse,wrap,random,grad})=>{
    rect(0,0,256,256,0xcde4de);
    for(let i=0;i<8;i++)for(let j=0;j<7;j++){
      const x=32*i+random()*19,y=j*36+random()*12;
      wrap(x,y,42,(a,b)=>{
        for(const k of [-1,1]){
          ellipse(a+9*k,b,21,12,-k*.73,grad(b-13,b+11,0xf7ffd7,0xadd2d2));
          ellipse(a+14*k,b-8,8,3,-k*.73,0xf4ffe1);
        }
      });
    }
  });
  return {lawn,bush};
}
function* innGrassKit(T,paint,brush,scene,EDGE){
  const {tint,ramp,mat}=brush,{lawn,bush}=yield* innGrassPaint(paint);
  const shrub=mat('grass',bush),strand=mat('grass',null,{side:T.DoubleSide});
  const greens=ramp([0x12565e,0x0fa66a,0x70da46,0xe6fb66]),amber=ramp([0x96393b,0xe66f24,0xffac26,0xffef7d]);
  const meshes=scene.children.filter(m=>m.isMesh&&!m.isInstancedMesh&&m.material?.isMeshLambertMaterial&&m.material.map);
  // 절벽 윗면의 첫 두 점은 바깥 방향으로 0.15 m 떨어져 있으며 UV는 6 m 주기다.
  // 같은 텍스처를 쓰는 길섶만 고른다. 마을 자갈과 노면에는 적용하지 않는다.
  const turf=meshes.find(m=>{
    const uv=m.geometry.attributes.uv,im=m.material.map.image;
    return im?.width===512&&im?.height===512&&m.material.side===T.DoubleSide&&uv?.count>=12
       &&Math.abs(uv.getX(0))>EDGE/6&&Math.abs(Math.abs(uv.getX(1)-uv.getX(0))-.025)<.00001
       &&uv.getY(0)===uv.getY(1);
  });
  const turfMap=turf?.material.map;
  const done=new Set();
  for(const m of meshes){
    const g=m.geometry,old=m.material,im=old.map.image;
    const ground=g.type==='PlaneGeometry'&&g.parameters?.width===900&&g.parameters?.height===900;
    const edge=im?.width===256&&im?.height===1024&&old.transparent&&old.polygonOffset;
    if(edge){old.color.setRGB(.78,1.03,1.75);continue;}
    if(!ground&&(!turfMap||old.map!==turfMap))continue;
    if(done.has(g))continue;done.add(g);
    // 새 재질로 분리해 아직 검사하지 않은 구간의 원본 참조를 보존한다.
    const replacement=old.clone();replacement.map=lawn;replacement.name='Inn04/grass';m.material=replacement;
    tint(g,(c,x,y,z)=>{
      const gold=c.r>c.g*1.10;
      if(gold){amber(c,.34+c.g*.67);return;}
      const key=Math.max(0,Math.min(1,c.g));
      greens(c,.13+key*.83+.025*Math.sin(x*.7+z*.6));
      c.multiplyScalar(1.17);
    });
  }
  function hedge(g,fall){
    const choose=fall?amber:greens;
    tint(g,(c,x,y,z,nx,ny)=>{choose(c,.17+y*.43+.19*ny-.085*nx);return [(x+.63*z)*.42,(y+.35*z)*.45];},true);
    return [g,shrub];
  }
  function tuft(g){
    tint(g,(c,x,y,z)=>{greens(c,y*1.68+.08+x*.35-z*.18).multiplyScalar(1.14);});return [g,strand];
  }
  return {hedge,tuft};
}
// 각 꽃에 이미 있는 면을 따라 꽃맥과 씨방을 그린다. 꽃과 줄기의 수는 바뀌지 않는다.
function* innFlowerPaint(paint){
  const petals=innTile(paint,'petals',512,512,1,false,({rect,ellipse,disc,poly,grad,random})=>{
    rect(0,0,512,512,0xffffff);
    // 해바라기 씨방
    rect(0,0,256,256,0xffd43e);
    disc(128,128,126,grad(0,248,0x8d4116,0xffab1e));
    disc(128,128,115,grad(0,228,0x5a1c35,0x9c431c));
    disc(128,128,104,grad(17,233,0xb9501f,0x68303b));
    for(let j=0;j<152;j++){
      const t=j*2.39996,r=8+Math.sqrt(j/152)*92,x=128+Math.sin(t)*r,y=128+Math.cos(t)*r;
      ellipse(x,y,6.1,5.3,t,0x64253b);ellipse(x,y-1.7,5.1,4.4,t,j%3?0xb7581b:0xd47820);
      ellipse(x-1.5,y-3,2.1,1.6,t,0xffbd54);
    }
    // 해바라기 꽃잎. 아래가 뿌리, 위가 끝.
    rect(256,0,256,256,grad(20,229,0xfff764,0xff9311));
    for(let i=-3;i<=3;i++){
      poly([[384+i*9,222],[373+i*29,70],[384+i*30,32],[393+i*29,65]],grad(35,211,0xfffed0,0xffb516));
    }
    poly([[341,222],[384,98],[427,222]],0xffb913);
    // 길가의 작은 꽃
    rect(0,256,256,256,grad(288,492,0xffffff,0xffc6ac));
    for(let k=-2;k<=2;k++)ellipse(128+32*k,380,9,66,.22*k,grad(300,439,0xfffef7,0xffdfd7));
    // 연꽃
    rect(256,256,256,256,grad(275,485,0xff579c,0xffe5ed));
    for(let k=-2;k<=2;k++){
      poly([[384+19*k,289],[391+38*k,404],[384+42*k,482],[378+38*k,404]],grad(290,486,0xff88c5,0xfff6f4));
    }
    rect(0,0,32,32,0xffffff);
  });
  const pad=innTile(paint,'lilypad',192,192,1,false,({rect,stroke,disc,ellipse,grad})=>{
    rect(0,0,192,192,grad(0,190,0xe1ffa3,0x8df3d4));
    for(let k=0;k<16;k++){
      let t=k*Math.PI/8;stroke([[96,96],[96+Math.cos(t)*72,96+Math.sin(t)*72],[96+Math.cos(t+.055)*95,96+Math.sin(t+.055)*95]],2.2,0x75dbbb);
    }
    disc(96,96,8,0xfaff7f);
    for(const [x,y,r] of [[61,53,14],[83,37,6],[122,136,8]]){
      disc(x,y+2,r+1,0x59a8b9);disc(x,y,r,grad(y-r,y+r,0x8bdeff,0xd5fff6));ellipse(x-r*.28,y-r*.36,r*.42,r*.25,-.46,0xffffff);
    }
  });
  return {petals,pad};
}
function* innFlowerKit(T,paint,brush){
  const {tint,mat,ramp}=brush,{petals,pad}=yield* innFlowerPaint(paint);
  const color=mat('flower',petals,{side:T.DoubleSide}),pond=mat('flower',pad,{side:T.DoubleSide});
  const stem=ramp([0x088856,0x4ce54a,0xe7ff71]);
  function sunflower(parts){
    parts.forEach((g,k)=>tint(g,(c,x,y,z,nx,ny,nz,j)=>{
      if(k<3){stem(c,.07+y*.41);return [.027,.973];}
      c.setRGB(1,1,1);
      if(k===14)return [.25+x*.679,.75+(y-2.2)*.679];
      const a=(k-3)/11*2*Math.PI,dx=x-.5*Math.cos(a),dy=y-2.2-.5*Math.sin(a);
      const r=dx*Math.cos(a)+dy*Math.sin(a),s=dy*Math.cos(a)-dx*Math.sin(a);
      if(k%2)c.setRGB(1,.89,.81);
      return [.75+s*1.21,.75+r*.68];
    },true));
    return [parts,color];
  }
  function wild(parts){
    parts.forEach((g,k)=>tint(g,(c,x,y,z)=>{
      if(k===5){c.set(0xffb80b);return [.027,.973];}
      if(k===6){c.set(0x23b960);return [.027,.973];}
      c.setRGB(1.17,1.17,1.17);
      return [.25+x, .25+z];
    },true));return [parts,color];
  }
  function lotus(parts){
    parts.forEach((g,k)=>tint(g,(c,x,y,z)=>{
      if(k===13){c.set(0xffca29);return [.027,.973];}
      c.setRGB(1.12,1.03,1.08);return [.75+x*.32,.03+Math.min(.43,Math.max(0,y*.61))];
    },true));return [parts,color];
  }
  function lily(g){
    tint(g,(c,x,y,z)=>{c.setRGB(.92,1.05,1.24);return [.5+x*.495,.5-z*.495];},true);return [g,pond];
  }
  return {wild,lotus,lily,sunflower};
}
// 절벽의 넓은 절리, 둥근 바위의 미세한 결을 분리한다.
function* innRockPaint(paint){
  const face=innTile(paint,'cliff',640,640,1,true,({rect,poly,grad,random,wrap,mix})=>{
    rect(0,0,640,640,0x8e90ae);
    const X=(i,j)=>i*160+(j%2?68:0)+Math.sin(i*Math.PI*.5+j*2.09+2.7)*22;
    const Y=(i,j)=>j*640/6+Math.cos(i*Math.PI*.5+j*Math.PI/3)*9;
    for(let j=0;j<6;j++)for(let i=0;i<4;i++){
      const l=X(i,j),r=X(i+1,j),cx=(l+r)/2,cy=Y(i,j)+51;
      const slant=(random()-.5)*20,vary=random();
      const body=mix(0xcac8db,0xfffaee,vary),shade=mix(0xa4a7c2,0xddd6dc,vary);
      wrap(cx,cy,190,(a,b)=>{
        const p=l+a-cx,q=r+a-cx,top=Y(i,j)+b-cy,base=Y(i,j+1)+b-cy;
        const shape=[[p+4,top+17],[p+17,top+1],[q-30,top-3],[q-4,top+11],[q-2,base-8],[q-18,base+6],[p+16,base+5],[p+2,base-7]];
        poly(shape,grad(top,base,body,shade));
        poly([[p+4,top+17],[p+17,top+1],[q-30,top-3],[q-4,top+11],[q-28,top+7],[p+25,top+13],[p+15,top+39]],grad(top,top+31,0xfffef3,body));
        poly([[q-4,top+11],[q-2,base-8],[q-18,base+6],[p+16,base+5],[p+4,base-9],[q-35+slant,base-12],[q-18,top+43]],grad(top,base,body,0xa7a7c4));
        poly([[p+6,top+19],[p+19,top+10],[p+12,base-16],[p+4,base-9]],grad(top,base,0xf1f4ff,shade));
        if((i+2*j)%3===0)poly([[a-25,b-32],[a-19,b-37],[a+23,b-38],[a+8,b-32]],0xfffcf3);
        if((i+j)%3===1)poly([[a+7,base+4],[a-4,base-18],[a-3,base-35],[a,base-18],[a+16,base+4]],shade);
      });
    }
  });
  const pebble=innTile(paint,'stone',256,256,1,true,({rect,poly,random,wrap,grad})=>{
    rect(0,0,256,256,0xf5f5fa);
    for(let j=0;j<18;j++){
      const x=random()*256,y=random()*256,w=random()*52+11;
      wrap(x,y,75,(a,b)=>{
        poly([[a-w,b],[a-w*.60,b-7],[a+w,b-3],[a+w*.32,b+3]],grad(b-7,b+3,0xffffff,0xdcdce8));
        poly([[a-w*.54,b+5],[a-w*.32,b+2],[a+w*.39,b+2],[a+w*.22,b+6]],0xe9e6f1);
      });
    }
  });
  return {face,pebble};
}
function* innRockKit(T,paint,brush,scene,rockMat){
  const {tint,ramp,mat}=brush,{face,pebble}=yield* innRockPaint(paint);
  const paintStone=mat('rock',pebble),moss=new T.Color(0x7ddc3d),rust=new T.Color(0xf6bb30);
  const hues={
    blossom:ramp([0x655087,0x9f81b5,0xe4c5d1,0xffefd6]),
    spring:ramp([0x244570,0x467dad,0x8bb9cd,0xe9fff5]),
    maple:ramp([0x773347,0xc15a3f,0xf49952,0xffde87]),
    other:ramp([0x424c77,0x7a86a5,0xc0b5ba,0xffdfb4])
  };
  // 아래쪽 일곱 줄만 절벽이다. 여덟 번째 줄 풀색과 윗면의 별도 지면을 보존한다.
  rockMat.map=face;rockMat.color.setRGB(1.15,1.15,1.15);rockMat.name='Inn04/rock';
  for(const m of scene.children){
    if(m.material!==rockMat)continue;
    const g=m.geometry,c=g.attributes.color;let r=0,b=0,k=0;
    for(let i=0;i<c.count;i+=8){r+=c.getX(i);k+=c.getY(i);b+=c.getZ(i);}
    const key=r>b*1.21?'maple':k>r*1.09?'spring':'blossom';
    tint(g,(col,x,y,z,nx,ny,nz,i)=>{
      const step=i%8;if(step===7)return;
      hues[key](col,.135+.104*step+.115*ny-.055*nx+.068*Math.sin(.32*x+.55*y+.11*z));
    });
  }
  function stone(g,key){
    const shade=hues[key];
    tint(g,(c,x,y,z,nx,ny,nz)=>{
      const limit=.64+.09*Math.sin(6*x+4*z);
      shade(c,.42+.36*ny+.19*y-.11*nx);
      if(ny>limit)c.lerp(key==='maple'?rust:moss,Math.min(1,(ny-limit)*4.5)*.84);
      return [x*.32+z*.19,y*.47+z*.08];
    },true);
    return [g,paintStone];
  }
  function arch(g){
    tint(g,(c,x,y,z,nx,ny,nz)=>{
      hues.maple(c,.23+.026*y+.22*ny-.12*nx);
      if(ny>.61)c.lerp(rust,Math.min(1,(ny-.61)*4));
    });
    return g;
  }
  function stack(g){
    tint(g,(c,x,y,z,nx,ny)=>{hues.other(c,.41+y*.05+ny*.28-nx*.08);return [x*.41+z*.2,y*.44];},true);
    return [g,paintStone];
  }
  return {stone,arch,stack};
}
const brush04=innBrush(T);
const tree04=yield* innTreeKit(T,paint,brush04);
const grass04=yield* innGrassKit(T,paint,brush04,scene,EDGE);
const flower04=yield* innFlowerKit(T,paint,brush04);
const rock04=yield* innRockKit(T,paint,brush04,scene,rockMat);
yield;
// ---- 나무 ----
const leafTex=paint(256,256,(g,w,h)=>{g.fillStyle='#dcdcdc';g.fillRect(0,0,w,h);K.reseed(17);for(let i=0;i<520;i++){const x=rnd(0,w),y=rnd(0,h),r=rnd(7,15),a=spin();g.fillStyle=['#ffffff','#f4f4f4','#d2d2d2','#c6c6c6','#ececec'][i%5];for(const dx of [-w,0,w])for(const dy of [-h,0,h]){if(x+dx<-20||x+dx>w+20||y+dy<-20||y+dy>h+20)continue;g.beginPath();g.ellipse(x+dx,y+dy,r,r*.55,a,0,TAU);g.fill();}}},{repeat:true});
const leafMat=lambert({map:leafTex,color:new T.Color(1.28,1.28,1.28)});
// 잎 덩어리: 아래는 어둡고 위는 밝게, 전체가 한 그루로 보이게 빛 방향을 고르게 편다.
function crown(list,cols,detail,salt){
  const [lo,mid,hi]=cols.map(c=>new T.Color(c)),top=Math.max(...list.map(b=>b[1]+b[3])),low=Math.min(...list.map(b=>b[1]-b[3])),cy=(top+low)/2,out=[];
  list.forEach(([x,y,z,r],i)=>{const g=part(blob(detail,.1,salt+i),{at:[x,y,z],size:[r,r*.88,r],turn:[0,i*1.7,0],paint:(c,X,Y,Z,nx,ny)=>{const t=clamp((Y-low)/(top-low)),k=clamp(t*.62+(ny*.5+.5)*.45);k<.5?c.copy(lo).lerp(mid,k*2):c.copy(mid).lerp(hi,k*2-1);}});
    const p=g.attributes.position,n=g.attributes.normal,uv=[];for(let j=0;j<p.count;j++){V.set(p.getX(j),(p.getY(j)-cy)*1.1+.6,p.getZ(j)).normalize();S.set(n.getX(j),n.getY(j),n.getZ(j)).multiplyScalar(1.15).add(V).normalize();n.setXYZ(j,S.x,S.y,S.z);uv.push((p.getX(j)+p.getZ(j)*.8)*.32,(p.getY(j)+p.getZ(j)*.35)*.32);}
    g.setAttribute('uv',new T.Float32BufferAttribute(uv,2));const buried=j=>list.some(([X,Y,Z,R],o)=>o!==i&&((p.getX(j)-X)/R)**2+((p.getY(j)-Y)/R/.88)**2+((p.getZ(j)-Z)/R)**2<.8),hid=Array.from({length:p.count},(_,j)=>buried(j)),ix=g.index.array,keep=[];for(let j=0;j<ix.length;j+=3)if(!(hid[ix[j]]&&hid[ix[j+1]]&&hid[ix[j+2]]))keep.push(ix[j],ix[j+1],ix[j+2]);g.setIndex(keep);out.push(g);});
  return join(out);
}
const trunk=(h,r,color)=>join([part(tube([[0,-.3,0],[.05*h*.2,h*.35,0],[-.03*h*.2,h*.7,.03*h],[0,h,0]],r,8,8),{color,paint:(c,x,y)=>c.multiplyScalar(mix(.7,1.1,clamp(y/h)))}),...[0,1.3,2.5,3.8,5.1].map(a=>part(new T.ConeGeometry(r*.75,r*3.2,6),{at:[Math.cos(a)*r*.9,r*.9,Math.sin(a)*r*.9],turn:[0,-a,.32],color}))]);
const round=[[0,4.7,0,2.05],[1.5,4.0,.5,1.45],[-1.45,4.15,.6,1.5],[.2,3.9,1.5,1.4],[-.2,4.0,-1.5,1.45],[.7,6.0,-.3,1.35]],tall=[[0,4.2,0,1.8],[.9,5.2,.6,1.4],[-.9,5.3,-.4,1.45],[.1,6.6,.1,1.4],[.4,7.7,-.1,.9],[-1.0,3.8,.9,1.1]];
const KINDS={
  oak:{list:round,cols:['#2c7a2c','#58b332','#c3ea55'],bark:'#8a5a38',r:.38},tall:{list:tall,cols:['#1f6f3c','#3fa147','#a9de5b'],bark:'#7a4e33',r:.34},
  cherry:{list:round,cols:['#ee7fae','#ffb6d2','#fff6f9'],bark:'#6e4538',r:.36},maple:{list:round,cols:['#b5321f','#f0672a','#ffc24a'],bark:'#7a4630',r:.36},
  red:{list:tall,cols:['#8f1f2a','#dd3b2c','#ff9a4a'],bark:'#6e3d2c',r:.34},ginkgo:{list:tall,cols:['#cf8a12','#ffc22e','#fff08a'],bark:'#80573a',r:.34}
};
const pine=n=>{const out=[];for(let t=0;t<4;t++){const r=2.35-t*.48,y=1.7+t*1.45,h=2.3-t*.16;const g=surface(n,4,(u,v)=>{const a=u*TAU,w=1+.12*Math.abs(Math.sin(a*5+t));return [Math.sin(a)*r*w*v**.85,y+h*(1-v)-.35*v*v*Math.abs(Math.sin(a*5+t)),Math.cos(a)*r*w*v**.85];});
  out.push(part(g,{paint:(c,x,Y)=>{const k=clamp((Y-y+.4)/h);c.set('#17603c').lerp(new T.Color('#4fae4c'),clamp(.25+t*.13+(1-k)*.35+(k<.12?.35:0)));}}));}
  const g=join(out),uv=[],p=g.attributes.position;for(let i=0;i<p.count;i++)uv.push((p.getX(i)+p.getZ(i))*.35,p.getY(i)*.35);g.setAttribute('uv',new T.Float32BufferAttribute(uv,2));return g;};
// 대나무. bend가 있으면 +x 쪽으로 크게 휘어 길 위로 드리운다.
const bamboo=(stalks,bend,salt)=>{const out=[],pos=[],nor=[],col=[],c=new T.Color(),lo=new T.Color('#2f8f35'),hi=new T.Color('#d3f27a');K.reseed(salt);
  for(let i=0;i<stalks;i++){const x=rnd(-1.4,1.4)*(bend?.6:1),z=rnd(-1.6,1.6)*(bend?1.7:1),h=rnd(9,13)+(bend?1.5:0),lx=bend?bend*rnd(.72,1.08):rnd(-1.1,1.1),lz=rnd(-1.1,1.1),P=t=>[x+lx*t**2.3,h*t*(bend?1-.13*t*t:1),z+lz*t*t];
    out.push(part(tube([P(0),P(.3),P(.55),P(.78),P(1)],.14,8,6),{color:i%2?'#79c04a':'#9ad157',paint:(q,X,Y)=>q.multiplyScalar(mix(.72,1.1,clamp(Y/5)))}));
    for(const k of [.14,.28,.42,.56,.7])out.push(part(new T.CylinderGeometry(.175,.175,.09,6,1,true),{at:P(k),color:'#d9ef9a'}));
    for(let j=0;j<11;j++){const t=(bend?.62:.5)+j*(bend?.038:.048),[X,Y,Zz]=P(t),a0=spin(),reach=rnd(.35,1.1);
      for(let q=0;q<6;q++){const a=a0+q*.95,l=rnd(1,1.8),w=.21,ux=Math.cos(a),uz=Math.sin(a),bx=X+Math.cos(a0)*reach,bz=Zz+Math.sin(a0)*reach,drop=rnd(.25,.85),A=[bx,Y,bz],B=[bx+ux*l*.45-uz*w,Y+.08,bz+uz*l*.45+ux*w],C=[bx+ux*l*.45+uz*w,Y+.08,bz+uz*l*.45-ux*w],D=[bx+ux*l,Y-drop,bz+uz*l];
        for(const [p,k] of [[A,.25],[B,.6],[C,.6],[B,.6],[D,1],[C,.6]]){pos.push(...p);V.set((p[0]-lx*t*t)*.45,.9,p[2]*.45).normalize();nor.push(V.x,V.y,V.z);c.copy(lo).lerp(hi,clamp(k*.55+(Y/h)*.45-.1));col.push(c.r,c.g,c.b);}}}}
  const g=new T.BufferGeometry();g.setAttribute('position',new T.Float32BufferAttribute(pos,3));g.setAttribute('normal',new T.Float32BufferAttribute(nor,3));g.setAttribute('color',new T.Float32BufferAttribute(col,3));return {stalk:join(out),leaf:g};};
// 모서리가 둥근 바위. 위에는 이끼나 풀이 앉는다.
yield;
const boulder=(salt,moss)=>{const g=blob(2,0,0),p=g.attributes.position;for(let i=0;i<p.count;i++){const f=c=>Math.sign(c)*Math.abs(c)**.62,x=f(p.getX(i)),y=f(p.getY(i)),z=f(p.getZ(i)),k=1+.1*Math.sin(x*2.7+salt)*Math.sin(y*2.3+salt*2)+.07*Math.sin(z*4.1+salt*3+x*2);p.setXYZ(i,x*k,y*k,z*k);}g.computeVertexNormals();
  const o=part(g,{color:'#ffffff',paint:(c,x,y,z,nx,ny)=>{c.set('#8f869e').lerp(new T.Color('#f1ebe6'),clamp(ny*.45+.5+y*.12));if(moss&&ny>.62)c.lerp(new T.Color(moss),smooth(.62,.8,ny));}}),q=o.attributes.position,uv=[];for(let i=0;i<q.count;i++)uv.push((q.getX(i)+q.getZ(i))*.32,q.getY(i)*.36);o.setAttribute('uv',new T.Float32BufferAttribute(uv,2));return o;};

const blots=[];
{
  const trees={near:{},far:{}},pines=[[],[]],canes=[],lean=[],taken=[];K.reseed(23);
  const free=(x,z,r)=>{for(const t of taken)if((t[0]-x)**2+(t[1]-z)**2<(r+t[2])**2)return false;taken.push([x,z,r]);return true;};
  const plant=(kind,p,s,close)=>{const o={x:p.x,y:p.y-.12,z:p.z,s:[s,s*rnd(.92,1.12),s],r:spin()};if(!p.over)blots.push({x:p.x,y:p.y+.07,z:p.z,s:[3.1*s,1,3.1*s]});
    if(kind==='pine')pines[close?0:1].push(o);else if(kind==='cane')canes.push(o);else{const to=trees[close?'near':'far'];(to[kind]||(to[kind]=[])).push(o);}};
  const pick=l=>{let p=rnd();for(const [k,q] of l){if(p<q)return k;p-=q;}return l[0][0];};
  // [구간, 그루 수, 난간에서 가장 가까운 거리, 가장 먼 거리, 크기, 종류]
  const RULES=[['village',46,14,34,[1.1,1.8],[['cherry',.3],['oak',.45],['tall',.15],['pine',.1]]],['blossom',74,3.4,24,[1.25,2.1],[['cherry',.86],['oak',.14]]],['spring',34,20,40,[1.3,2.1],[['pine',.55],['tall',.25],['maple',.2]]],
    ['maple',74,3.8,24,[1.25,2.1],[['maple',.45],['red',.25],['ginkgo',.3]]],['bamboo',84,3.4,26,[.95,1.35],[['cane',.93],['pine',.07]]],['field',22,15,34,[1.3,2],[['oak',.6],['tall',.4]]]];
  for(const [id,n,lo,hi,size,kinds] of RULES){yield;const z=Z[id];let got=0;for(let t=0;t<n*14&&got<n;t++){const i=z.from+rnd(0,z.span),side=rnd()<.5?1:-1,s=EDGE+lo+(hi-lo)*rnd()**1.5,p=spot(i,side,s),k=rnd(...size);if(!p||avoid(p.x,p.z)||!clear(p.x,p.z,EDGE+lo-.2))continue;
      if(!p.over&&k<2&&!clear(p.x,p.z,EDGE+2.1+(id==='bamboo'?3.6:2.95*k)))continue; // 잎이 낮은 나무는 카메라가 닿지 않게 더 물러선다
      const bend=outer(Math.round(i));if(bend&&bend!==side&&s<EDGE+7)continue; // 굽이 안쪽은 앞이 보이게 비운다
      if(!free(p.x,p.z,(id==='bamboo'?1.7:1.75)*k))continue;got++;plant(pick(kinds),p,k,s<EDGE+22);}}
  // 멀리 보이는 숲
  for(let t=0,got=0;t<4000&&got<150;t++){const x=rnd(-250,240),z=rnd(-72,300),q=near(x,z);if(q.d<42||q.d>105||avoid(x,z))continue;const k=rnd(1.3,2.2);if(!free(x,z,2.1*k))continue;got++;const id=zoneOf(q.i).id;plant(pick({village:[['oak',.6],['pine',.4]],blossom:[['cherry',.5],['oak',.5]],spring:[['pine',.7],['tall',.3]],maple:[['maple',.5],['ginkgo',.5]],bamboo:[['pine',.6],['tall',.4]],field:[['oak',.7],['tall',.3]]}[id]),{x,y:land(x,z),z},k,false);}
  for(const k in KINDS){const q=KINDS[k];yield;
    if(trees.near[k]){scatter(...tree04.crown(crown(q.list,q.cols,2,k.length),k),trees.near[k],{cast:true,cell:90});scatter(...tree04.trunk(trunk(4,q.r,q.bark)),trees.near[k],{cast:true,cell:90});}
    if(trees.far[k]){scatter(...tree04.crown(crown(q.list.slice(0,5),q.cols,1,k.length),k),trees.far[k],{cell:200});scatter(...tree04.trunk(part(new T.CylinderGeometry(q.r*.8,q.r*1.2,4,6),{at:[0,2,0],color:q.bark})),trees.far[k],{cell:200});}}
  scatter(...tree04.crown(pine(26),'pine'),pines[0],{cast:true,cell:110});scatter(...tree04.crown(pine(13),'pine'),pines[1],{cell:200});scatter(...tree04.trunk(part(new T.CylinderGeometry(.28,.42,2.4,8),{at:[0,1,0],color:'#7a4e33'})),[...pines[0],...pines[1]],{cell:200});
  // 길 위로 드리운 대나무. 양쪽에서 엇갈려 휘어 지붕을 이룬다.
  const z=Z.bamboo;for(let i=z.from+4,j=0;i<z.from+z.span-3;i+=3.2,j++)for(const s of [-1,1]){if((j+(s>0))%2&&j%5)continue;const p=spot(i,s,EDGE+rnd(3,4));if(p)lean.push({x:p.x,y:p.y-.1,z:p.z,r:nd(i).a+(s>0?Math.PI:0),s:rnd(.95,1.12)});}
  const B=bamboo(7,0,5),A=bamboo(4,11.5,9),blade=lambert({side:T.DoubleSide,color:new T.Color(1.15,1.15,1.15)});
  scatter(...tree04.bamboo(B.stalk,false),canes,{cast:true,cell:90,far:210});scatter(...tree04.bamboo(B.leaf,true),canes,{cast:true,cell:90,far:210});scatter(...tree04.bamboo(A.stalk,false),lean,{cast:true,cell:90,far:210});scatter(...tree04.bamboo(A.leaf,true),lean,{cast:true,cell:90,far:210});
}

yield;
// ---- 바위, 덤불, 꽃, 풀 ----
{
  const rocks={blossom:[],spring:[],maple:[],other:[]},bushes=[[],[]],flowers=[],tufts=[],put=(id,i,side,s,size,sink=.3)=>{const p=at(nd(i),side*s);if(!clear(p[0],p[2],EDGE+(size[1]>1.6?2.3:.9)+Math.max(size[0],size[2])*(size[1]>1.6?1.12:.9))||avoid(p[0],p[2]))return;(rocks[id]||rocks.other).push({x:p[0],y:(id==='spring'&&s<EDGE+18?p[1]:land(p[0],p[2]))+size[1]*(1-2*sink),z:p[2],s:size,r:spin(),t:rnd(-.12,.12)});};
  K.reseed(61);
  // 절벽 발치와 양 끝을 바위로 감싼다
  for(const c of CLIFFS){const a=along(c.a),b=along(c.b);for(let i=a-2;i<b+2;i+=rnd(2.4,4.6)){const k=rnd(.8,1.7);put(c.kind,i,c.side,EDGE+c.off+rnd(-.3,1)+(k-.8)*.4,[k*rnd(.9,1.4),k*rnd(.7,1.2),k]);}
    for(const e of [a,b])for(let j=0;j<5;j++){const k=rnd(1.7,3.4);put(c.kind,e+rnd(-3,3),c.side,EDGE+c.off+2+j*2.8,[k,k*rnd(.8,1.3),k]);}}
  // 온천: 물 위로 솟은 바위와 물가
  {const z=Z.spring;for(let i=z.from+1;i<z.from+z.span;i+=rnd(1.6,3))for(const s of [-1,1]){const k=rnd(1.3,2.7);put('spring',i,s,EDGE+rnd(17,20),[k*1.2,k,k]);if(rnd()<.4){const q=rnd(.5,1.15);put('spring',i,s,EDGE+rnd(3,13),[q*1.3,q,q],.42);}}
    for(const e of [z.from,z.from+z.span])for(const s of [-1,1])for(let j=0;j<8;j++){const k=rnd(1.2,2.1)*(j?1:.62);put('spring',e+rnd(-.7,.7),s,EDGE+1.7+j*2.4,[k*1.2,k*.9,k]);}}
  for(let t=0;t<170;t++){const i=rnd(0,count)|0,z=zoneOf(i).id;if(z==='spring'||z==='village')continue;const s=rnd()<.5?1:-1,k=rnd(.45,1.3)*(z==='maple'?1.5:1);if(!cliffOver(i,s,EDGE+4))put(z,i,s,EDGE+rnd(1.6,11),[k*rnd(.9,1.3),k*rnd(.6,1),k]);}
  const stone=(id,moss,tint,salt)=>{const g=boulder(salt,moss);scatter(...rock04.stone(g,id),rocks[id],{cast:true,cell:100,far:200});};
  stone('blossom','#9ad850','#fff2f8',2);stone('spring','#7fcf7a','#dff2ee',5);stone('maple','#e0b040','#ffd9bc',8);stone('other','#8fd04a','#fffaf2',11);
  const HUES={village:['#ffffff','#ffd84d','#ff8fb3'],blossom:['#ff70bc','#fffaf5','#ff5484'],spring:['#c79bff','#ffffff','#8fd8ff'],maple:['#ffd84d','#ff9a3a','#fff2c0'],bamboo:['#ffffff','#e6f08a','#c79bff'],field:['#fffbea','#ffcb23','#ff6695','#73bdff']};
  for(let t=0;t<7000;t++){const i=rnd(0,count),id=zoneOf(i|0).id;if(id==='spring')continue;const s=(rnd()<.5?-1:1),d=TUNE.half+1.2+(EDGE+12-TUNE.half)*rnd()**1.4,p=at(nd(i),s*d);if(near(p[0],p[2]).d<TUNE.half+1||cliffOver(i,s,d))continue;const y=land(p[0],p[2]),out=d>EDGE+1.6;
    if(id==='village'&&!out)continue;
    if(t%22===0&&out&&d<EDGE+7&&!avoid(p[0],p[2]))bushes[id==='maple'?1:0].push({x:p[0],y:y-.05,z:p[2],s:rnd(.8,1.5),r:spin()});
    else if(t%(id==='field'?2:5)===0)flowers.push({x:p[0],y:y+.02,z:p[2],s:rnd(.9,1.6),r:spin(),c:HUES[id][t%HUES[id].length]});else if(t%2)tufts.push({x:p[0],y:y-.02,z:p[2],s:rnd(.8,1.6),r:spin(),c:id==='maple'?'#f2c85a':id==='bamboo'?'#b8e070':'#ffffff'});}
  const puff=[[0,.55,0,.85],[.75,.42,.2,.6],[-.7,.4,.15,.62],[.1,.4,.7,.6]];scatter(...grass04.hedge(crown(puff,['#24702c','#55ad36','#bfe85a'],1,9),false),bushes[0],{cast:true,far:130});scatter(...grass04.hedge(crown(puff,['#a83a1c','#ec7a2c','#ffd05a'],1,9),true),bushes[1],{cast:true,far:130});
  const bloom=[];for(let i=0;i<5;i++){const a=i/5*TAU;bloom.push(part(new T.CircleGeometry(.1,5),{at:[Math.cos(a)*.1,.34,Math.sin(a)*.1],turn:[-Math.PI/2+.25,-a+Math.PI/2,0],color:'#ffffff'}));}bloom.push(part(new T.SphereGeometry(.055,5,3),{at:[0,.36,0],color:'#ffb52e'}),part(new T.CylinderGeometry(.014,.014,.34,3),{at:[0,.17,0],color:'#4f9a38'}));const material04=flower04.wild(bloom)[1];scatter(join(bloom),material04,flowers,{cell:90,far:75});
  const blade=[];for(let i=0;i<5;i++){const a=i/5*TAU,g=new T.BufferGeometry(),c=Math.cos(a),s=Math.sin(a);g.setAttribute('position',new T.Float32BufferAttribute([c*.05-s*.045,0,s*.05+c*.045,c*.05+s*.045,0,s*.05-c*.045,c*.26,.42+.12*(i%2),s*.26],3));g.setAttribute('normal',new T.Float32BufferAttribute([0,1,0,0,1,0,0,1,0],3));blade.push(part(g,{paint:(q,x,y)=>q.set('#4a9c2e').lerp(new T.Color('#b9ea54'),clamp(y/.45))}));}scatter(...grass04.tuft(join(blade)),tufts,{cell:90,far:65});
  const shade=paint(128,128,g=>{const s=g.createRadialGradient(64,64,6,64,64,62);s.addColorStop(0,'rgba(20,50,20,.62)');s.addColorStop(1,'rgba(20,50,20,0)');g.fillStyle=s;g.fillRect(0,0,128,128);}),disc=new T.PlaneGeometry(2,2);disc.rotateX(-Math.PI/2);scatter(disc,new T.MeshBasicMaterial({map:shade,transparent:true,depthWrite:false,polygonOffset:true,polygonOffsetFactor:-2}),blots,{cell:200,far:190});
}

const sway=(mat,amount)=>{mat.onBeforeCompile=s=>{s.uniforms.clock=clock;s.vertexShader='uniform float clock;\n'+s.vertexShader.replace('#include <begin_vertex>','#include <begin_vertex>\n#ifdef USE_INSTANCING\nfloat ph=instanceMatrix[3].x*.7+instanceMatrix[3].z*.3;\n#else\nfloat ph=0.;\n#endif\ntransformed.z+=sin(clock*3.1+position.x*2.2+position.y*.9+ph)*'+amount.toFixed(2)+'*uv.x;');};mat.customProgramCacheKey=()=>'sway'+amount;return mat;},clock={value:0};if(!calm)moving.push(t=>{clock.value=t;});
const local=(g,p,turn)=>{g.rotateY(turn);g.translate(...p);return g;};

yield;
// ---- 여관 마을: 가게가 줄지어 선 거리 ----
{
  const woods=[],roofs=[],faces=[],spots=[[952,1],[968,1],[984,1],[1000,1],[944,-1],[960,-1],[977,-1],[993,-1],[1010,-1],[8,-1],[24,-1],[40,-1],[57,-1],[74,-1],[91,-1],[84,1],[101,1]];
  const icons=paint(512,128,g=>{for(let i=0;i<4;i++){const x=i*128+64;g.fillStyle='#3a4a78';g.fillRect(i*128,0,128,128);g.strokeStyle='#ffd98a';g.lineWidth=7;g.strokeRect(i*128+7,7,114,114);g.fillStyle='#fff4dc';g.strokeStyle='#fff4dc';g.lineCap='round';
    if(i===0){for(const [a,b,c] of [[-22,14,'#fff4dc'],[22,14,'#fff4dc'],[0,-16,'#fff4dc']]){g.fillStyle=c;g.beginPath();g.ellipse(x+a,64+b,23,19,0,0,TAU);g.fill();}} // 떡
    if(i===1){g.beginPath();g.moveTo(x-30,54);g.lineTo(x+30,54);g.quadraticCurveTo(x+26,92,x,92);g.quadraticCurveTo(x-26,92,x-30,54);g.fill();for(const d of [-12,8]){g.lineWidth=5;g.beginPath();g.moveTo(x+d,44);g.quadraticCurveTo(x+d+9,36,x+d,28);g.stroke();}} // 찻잔
    if(i===2){g.beginPath();g.ellipse(x,64,34,17,0,0,TAU);g.fill();g.beginPath();g.moveTo(x+24,64);g.lineTo(x+46,46);g.lineTo(x+46,82);g.fill();g.fillStyle='#3a4a78';g.beginPath();g.arc(x-18,60,4,0,TAU);g.fill();} // 생선
    if(i===3){g.beginPath();g.arc(x,70,28,0,TAU);g.fill();g.fillStyle='#ffd98a';g.fillRect(x-20,38,40,8);g.fillStyle='#3a4a78';g.beginPath();g.arc(x,70,11,0,TAU);g.fill();} // 복주머니
  }});
  for(const [n,[m,side]] of spots.entries()){yield;const i=along(m),q=nd(i),p=at(q,side*(EDGE+8.2)),y=land(p[0],p[2]),turn=q.a+(side>0?-Math.PI/2:Math.PI/2),tall=n%3===1,w=11.4,d=7,h=tall?7.4:4.5,g=[],box=(W,H,D,P,c,r=.1)=>g.push(part(Math.min(W,H,D)<.32?new T.BoxGeometry(W,H,D):rounded(W,H,D,r,1),{at:P,color:c})),cloth=['#c9453c','#fff2dc'];
    // 앞은 +z(길 쪽)
    box(w+1.2,1.1,d+1.2,[0,.1,0],'#c9bcb0',.18);box(w,h,d,[0,.6+h/2,-.3],'#fbecd0');for(const x of [-w/2+.3,-w/6,w/6,w/2-.3])box(.5,h,.5,[x,.6+h/2,d/2-.2],'#8a4a2e',.08);box(w,.45,.6,[0,.6+h-.2,d/2-.2],'#8a4a2e',.08);if(tall)box(w,.4,.6,[0,4.7,d/2-.2],'#8a4a2e',.08);
    box(w*.62,2.5,.3,[-w*.17,2.3,d/2-.25],'#5a2f20');box(w*.64,.7,1.5,[-w*.17,1.35,d/2+.5],'#c17d3f');for(let j=0;j<7;j++)g.push(part(new T.SphereGeometry(.3,9,7),{at:[-w*.45+j*.95,1.95,d/2+.5+(j%2?.3:-.2)],size:[1,.85,1],color:['#f2a552','#f7cd86'][(j+n)%2]}));
    box(w*.2,3.3,.24,[w*.33,2.3,d/2-.22],'#b06c36');for(let j=-1;j<2;j++)box(.07,2.7,.1,[w*.33+j*.6,2.4,d/2-.08],'#8a4a2e',.02);
    if(tall)for(const x of [-w*.3,0,w*.3]){box(2.4,1.7,.2,[x,6.3,d/2-.25],'#ffe6a8',.05);for(let j=-1;j<2;j++)box(.08,1.7,.1,[x+j*.6,6.3,d/2-.12],'#a8652f',.02);}
    // 줄무늬 차양
    for(let j=0;j<8;j++){const W=w*.68/8;g.push(part(surface(1,4,(u,v)=>[(-w*.17-w*.34)+(j+u)*W,3.95-v*.85-(v>.85?.35*(v-.85)/.15*(1-(u*2-1)**2*.4):0),d/2-.1+Math.min(v,.86)*2.1]),{color:cloth[j%2]}));}
    const block=n<4?0:n<9?1:n<15?2:3;for(const e of g)(woods[block]??=[]).push(local(e,[p[0],y,p[2]],turn));
    for(const r of roof(w+3.4,d+4,tall?3.2:2.7,w-1,.8,1.6)){r.translate(0,.6+h-.1,-.2);roofs.push(local(r,[p[0],y,p[2]],turn));}
    woods[block].push(local(part(tube([[-w/2+.5,.6+h+(tall?3.15:2.65),-.2],[0,.6+h+(tall?3.05:2.55),-.2],[w/2-.5,.6+h+(tall?3.15:2.65),-.2]],.24,8,8),{color:'#27324f'}),[p[0],y,p[2]],turn));
    const f=new T.PlaneGeometry(1.7,1.7),uv=f.attributes.uv;for(let j=0;j<uv.count;j++)uv.setX(j,(uv.getX(j)+n%4)/4);f.translate(w*.33,.6+Math.min(h,4.5)+.55,d/2+.75);faces.push(local(f,[p[0],y,p[2]],turn));woods[block].push(local(part(rounded(1.95,1.95,.16,.06,1),{at:[w*.33,.6+Math.min(h,4.5)+.55,d/2+.64],color:'#5a2f20'}),[p[0],y,p[2]],turn));}
  for(const l of woods){yield;add(join(l),both,{cast:true});}yield;add(T.mergeGeometries(roofs),roofMats.slate,{cast:true});add(T.mergeGeometries(faces),new T.MeshLambertMaterial({map:icons}));
}
yield;
// ---- 깃발: 마을, 꽃밭, 구간이 바뀌는 곳 ----
{
  const design=[['#3a4a78','#fff4dc'],['#3a4a78','#fff4dc'],['#fff1d8','#3a4a78'],['#fff1d8','#3a4a78']].map(([a,b],i)=>paint(128,384,g=>{g.fillStyle=a;g.fillRect(0,0,128,384);g.strokeStyle=b;g.lineWidth=8;g.strokeRect(9,9,110,366);g.fillStyle=b;
    if(i%2){for(const y of [96,192,288]){for(let j=0;j<5;j++){const q=j/5*TAU-Math.PI/2;g.beginPath();g.arc(64+Math.cos(q)*17,y+Math.sin(q)*17,13,0,TAU);g.fill();}g.fillStyle=a;g.beginPath();g.arc(64,y,8,0,TAU);g.fill();g.fillStyle=b;}} // 꽃
    else{for(const y of [110,270]){g.beginPath();g.arc(64,y,36,0,TAU);g.fill();g.fillStyle=a;g.beginPath();g.arc(78,y-8,29,0,TAU);g.fill();g.fillStyle=b;}g.fillRect(50,186,28,8);}})); // 달
  const pole=join([part(new T.CylinderGeometry(.08,.1,7.4,8),{at:[0,3.7,0],color:'#6e3d2c'}),part(new T.CylinderGeometry(.05,.05,1.7,6),{at:[.75,7.05,0],turn:[0,0,Math.PI/2],color:'#6e3d2c'}),part(new T.SphereGeometry(.17,10,8),{at:[0,7.5,0],color:'#ffc64a'})]),cloth=new T.PlaneGeometry(1.4,4.2,5,8);cloth.translate(.84,4.9,0);
  const list=[[],[],[],[]],all=[];let n=0;const flag=(m,s,off=1.5)=>{const p=at(nd(along(m)),s*(EDGE+off)),o={x:p[0],y:land(p[0],p[2])-.05,z:p[2],r:nd(along(m)).a+(s>0?0:Math.PI)};list[n++%4].push(o);all.push(o);};
  for(let m=936;m<1122;m+=15)for(const s of [-1,1])if(!(s>0&&m%LEN>12&&m%LEN<70))flag(m%LEN,s);for(let m=802;m<924;m+=20)if(![822,842,882].includes(m))flag(m,outer(along(m))||1);for(const m of [128,140,440,450])for(const s of [-1,1])flag(m,s);
  scatter(pole,plain,all,{cast:true});list.forEach((l,i)=>scatter(cloth,sway(new T.MeshLambertMaterial({map:design[i],side:T.DoubleSide}),.28),l,{cast:true,cell:200}));
}
yield;
// ---- 벚꽃 고개 어귀의 붉은 문 ----
{
  const n=nd(along(127)),w=EDGE+1.7,g=[];for(const s of [-1,1]){g.push(part(new T.CylinderGeometry(.5,.58,10.6,18),{at:[s*w,5.2,0],color:'#df3f3a',paint:(c,x,y)=>c.multiplyScalar(mix(.78,1.08,clamp(y/5)))}),part(lathe([[0,0],[1.05,0],[1.05,.45],[.72,.95],[0,.95]],18),{at:[s*w,0,0],color:'#d8cfc4'}),part(new T.SphereGeometry(.52,14,8),{at:[s*w,10.6,0],color:'#ffc64a'}));}
  for(const [y,r] of [[9.6,.27],[8.0,.27]])g.push(part(new T.CylinderGeometry(r,r,w*2+3.4,12),{at:[0,y,0],turn:[0,0,Math.PI/2],color:'#c42f30'}));for(let i=-13;i<=13;i++){const x=i*w*2/28,tip=11.1+(Math.abs(i)<3?.9-Math.abs(i)*.3:0);g.push(part(new T.CylinderGeometry(.075,.075,tip-7.6,6),{at:[x,(tip+7.6)/2,0],color:'#ef5a4c'}),part(new T.ConeGeometry(.15,.5,8),{at:[x,tip+.2,0],color:'#ffc64a'}));}
  for(let j=0;j<5;j++){const a=j/5*TAU;g.push(part(new T.SphereGeometry(.62,12,8),{at:[Math.cos(a)*.66,8.85+Math.sin(a)*.66,.34],size:[1,1,.3],color:'#ffb0cc'}));}g.push(part(new T.SphereGeometry(.34,12,8),{at:[0,8.85,.5],size:[1,1,.4],color:'#ffd45a'}));
  add(join(g.map(e=>local(e,at(n,0),n.a+Math.PI))),std({roughness:.5}),{cast:true});
}
yield;
// ---- 온천: 물안개, 폭포, 석등, 연잎, 물에 몸을 담근 큰 오리 ----
{
  const z=Z.spring;K.reseed(44);
  const mist=paint(128,128,q=>{const s=q.createRadialGradient(64,64,4,64,64,62);s.addColorStop(0,'rgba(255,255,255,.7)');s.addColorStop(1,'rgba(255,255,255,0)');q.fillStyle=s;q.fillRect(0,0,128,128);}),plane=new T.PlaneGeometry(1,1);
  for(let i=0;i<16;i++){const side=i%2?1:-1,p=at(nd(z.from+3+i/16*(z.span-6)),side*(EDGE+rnd(4,11))),m=new T.Mesh(plane,new T.MeshBasicMaterial({map:mist,transparent:true,depthWrite:false}));scene.add(m);moving.push((t,cam)=>{m.visible=Math.hypot(cam.position.x-p[0],cam.position.z-p[2])<110;if(!m.visible)return;const u=calm?.4:(t*.09+i*.37)%1;m.position.set(p[0]+Math.sin(t*.35+i)*1.4,p[1]+.6+u*6,p[2]);m.scale.setScalar(5+u*8);m.material.opacity=.5*Math.sin(u*Math.PI);m.quaternion.copy(cam.quaternion);});}
  const falls=paint(128,256,g=>{g.fillStyle='#8fe6ec';g.fillRect(0,0,128,256);K.reseed(70);for(let i=0;i<60;i++){const x=rnd(0,128),w=rnd(3,11);g.globalAlpha=rnd(.3,.85);g.fillStyle=i%3?'#ffffff':'#3fc0d0';const y=rnd(0,256),l=rnd(60,180);for(const d of [0,-256]){g.beginPath();g.roundRect(x,y+d,w,l,w/2);g.fill();}}g.globalAlpha=1;},{repeat:true}),fm=new T.MeshBasicMaterial({map:falls,side:T.DoubleSide,transparent:true,opacity:.93}),foam=[];
  for(const [m,k] of [[346,0],[366,0],[410,1]]){const c=CLIFFS.filter(q=>q.kind==='spring')[k],i=along(m),n=nd(i),top=cliffTop(c,i)+.75,s0=EDGE+c.off,g=surface(4,12,(u,v)=>{const r=v<.12?mix(6.5,1.2,v/.12):1.2-1.8*Math.sqrt((v-.12)/.88),y=v<.12?top+.12:mix(top+.12,.02,((v-.12)/.88)**1.35),p=at(n,c.side*(s0+r),y),w=(u-.5)*(3.6+v*1.2);return [p[0]+Math.sin(n.a)*w,p[1],p[2]+Math.cos(n.a)*w];}),uv=g.attributes.uv;for(let j=0;j<uv.count;j++)uv.setXY(j,uv.getX(j),-uv.getY(j)*1.6);add(g,fm,{get:false});for(let j=0;j<7;j++)foam.push([...at(n,c.side*(s0-.8+rnd(-.6,.6)),.1),(j/6-.5)*5,n.a]);}
  add(join(foam.map(([x,y,Zz,w,a])=>part(new T.SphereGeometry(1,10,6),{at:[x+Math.sin(a)*w,y,Zz+Math.cos(a)*w],size:[rnd(.8,1.3),.5,rnd(.8,1.3)],color:'#f4ffff'}))),lambert(),{get:false});if(!calm)moving.push(t=>{falls.offset.y=t*.9%1;});
  const lamp=join([part(lathe([[0,-.4],[.75,-.4],[.75,.2],[.45,.42],[.24,.6],[.24,1.7],[.5,1.9],[.58,2.1],[0,2.1]],12),{color:'#cfc9c4',paint:(c,x,y)=>c.multiplyScalar(mix(.78,1.05,clamp(y/2)))}),part(rounded(.78,.8,.78,.08,2),{at:[0,2.5,0],color:'#ffe08a'}),...[[1,1],[1,-1],[-1,1],[-1,-1]].map(([a,b])=>part(rounded(.16,.84,.16,.03,1),{at:[a*.38,2.5,b*.38],color:'#b8b2ae'})),part(new T.ConeGeometry(1.05,.7,4,1),{at:[0,3.2,0],turn:[0,Math.PI/4,0],color:'#a8a2a4'}),part(new T.SphereGeometry(.17,8,6),{at:[0,3.62,0],color:'#cfc9c4'})]),lamps=[],pads=[],buds=[];
  for(let i=z.from+7,j=0;i<z.from+z.span-3;i+=9,j++){const s=j%2?1:-1,p=at(nd(i),s*(EDGE+2.4),.05);if(clear(p[0],p[2],EDGE+2))lamps.push({x:p[0],y:p[1],z:p[2],r:nd(i).a});}
  for(let i=0;i<120;i++){const q=nd(z.from+3+rnd(0,z.span-6)),s=rnd()<.5?1:-1,c=i%6,p=at(q,s*(EDGE+rnd(2.4,11)),.075),k=rnd(.5,1.05);if(!clear(p[0],p[2],EDGE+1.8))continue;pads.push({x:p[0],y:p[1],z:p[2],s:k,r:spin(),c:['#36d187','#a1ed55','#19bca1'][i%3]});if(c===0)buds.push({x:p[0],y:p[1],z:p[2],s:k*1.2,r:spin()});}
  scatter(lamp,std({roughness:.8}),lamps,{cast:true,far:170});const pad=new T.CircleGeometry(1,16,.25,TAU-.5);pad.rotateX(-Math.PI/2);scatter(...flower04.lily(part(pad,{color:'#ffffff'})),pads,{far:120});
  const bud=[];for(const [n,r,t] of [[7,.42,.95],[6,.3,.5]])for(let j=0;j<n;j++){const a=j/n*TAU+t;bud.push(part(new T.SphereGeometry(.2,7,5),{at:[Math.cos(a)*r*.62,.26+(1-t)*.24,Math.sin(a)*r*.62],turn:[0,-a,-t],size:[.62,1.5,.95],color:'#ff9fc4',paint:(c,x,y)=>c.lerp(new T.Color('#fff4fa'),clamp(1-(y-.1)*1.6))}));}bud.push(part(new T.SphereGeometry(.13,8,6),{at:[0,.32,0],color:'#ffd45a'}));const material04=flower04.lotus(bud)[1];scatter(join(bud),material04,buds,{far:120});
}
yield;
// 커다란 손님: 멀리서도 보이는 구간의 얼굴
const giants=[];
{
  const giant=(name,m,side,off,size,sink,face=.5,bob=.12)=>{const n=nd(along(m)),p=at(n,side*(EDGE+off)),{root}=crowd.statue(name),y=(zoneOf(along(m)).id==='spring'?p[1]:land(p[0],p[2]))-sink;root.position.set(p[0],y,p[2]);root.rotation.y=n.a+Math.PI+side*face;root.scale.setScalar(size);scene.add(root);giants.push(p);
    moving.push((t,cam)=>{root.visible=Math.hypot(cam.position.x-p[0],cam.position.z-p[2])<170*(cam.reach||1);if(calm||!root.visible)return;root.position.y=y+Math.sin(t*1.3+m)*bob;root.rotation.z=Math.sin(t*.9+m)*.03;});};
  giant('duck',334,-1,7.6,4.2,2.2,.75,.2);yield;giant('mushroom',668,-1,8.4,5,-1.7,.75);yield;giant('hamster',853,1,7.5,5.2,.9,.8);
}
yield;
// ---- 단풍 협곡: 길을 가로지른 바위문 ----
{
  const n=nd(along(482)),R=[[-1,0],[-.99,.2],[-.93,.45],[-.8,.7],[-.55,.9],[-.2,1.0],[.2,1.01],[.55,.92],[.8,.72],[.93,.46],[.99,.2],[1,0]],W=EDGE+6.6,Ht=13.6,curve=new T.CatmullRomCurve3(R.map(([x,y])=>new T.Vector3(x*W,y*Ht-.6,0))),NU=72,NV=20,g=surface(NU,NV,(u,v)=>{const c=curve.getPoint(u),t=curve.getTangent(u),a=v*TAU,nx=-t.y,ny=t.x,th=2.7+.8*Math.abs(u-.5)*2,f=q=>Math.sign(q)*Math.abs(q)**.72,k=1+.12*Math.sin(u*31+Math.cos(a)*2)+.09*Math.sin(u*17+a*3),e=f(Math.cos(a))*th*k,l=f(Math.sin(a))*th*1.75*k;return [c.x+nx*e,c.y+ny*e,l];}),lo=new T.Color('#8a5560'),hi=new T.Color('#f0c8a2'),gr=new T.Color('#dcae42'),q=part(g,{uv:true,paint:(c,x,y,z,nx,ny)=>{c.copy(lo).lerp(hi,clamp(.3+y/26+ny*.35));if(ny>.55)c.lerp(gr,smooth(.55,.75,ny));}}),uv=q.attributes.uv,p=q.attributes.position;for(let i=0;i<uv.count;i++)uv.setXY(i,uv.getX(i)*9,uv.getY(i)*2.4);add(local(rock04.arch(q),at(n,0),n.a+Math.PI),rockMat,{cast:true});
  // 바위문 위의 단풍
  const kind=KINDS.maple,c=crown(kind.list,kind.cols,2,5),l=[];for(const [x,s] of [[-9,1.1],[-2.5,.95],[4.5,1.25],[11,1.0]]){const o=at(n,x),up=Ht*(1-(Math.abs(x)/W)**3.2)+1.2;l.push({x:o[0],y:n.y+up-.2,z:o[2],s,r:x});}scatter(...tree04.crown(c,'maple'),l,{cast:true});scatter(...tree04.trunk(trunk(4,kind.r,kind.bark)),l,{cast:true});
}
yield;
// ---- 대숲 어귀의 장승 두 기, 돌탑 ----
{
  const totem=(red)=>{const main=red?'#d9573f':'#3f7f8f',g=[part(tube([[0,-.3,0],[.04,2.4,0],[0,5.2,0]],.72,16,16),{color:'#c98a52',paint:(c,x,y,z)=>{c.multiplyScalar(mix(.78,1.08,clamp(y/4)));if(y<1.9)c.lerp(new T.Color(main),.75);}})],b=(p,s,c,t=[0,0,0])=>g.push(part(new T.SphereGeometry(1,14,10),{at:p,size:s,color:c,turn:t}));
    for(const s of [-1,1]){b([s*.3,4.0,.62],[.27,.27,.2],'#fff8e6');b([s*.3,3.97,.8],[.12,.13,.07],'#2a1a18');b([s*.32,4.36,.62],[.34,.1,.14],'#5a2f20',[0,0,s*.35]);b([s*.74,3.8,0],[.12,.34,.2],'#c98a52');b([s*.36,3.3,.6],[.17,.12,.1],'#f08a6a');}
    b([0,3.62,.82],[.2,.36,.22],'#b9743e');b([0,2.95,.62],[.46,.2,.16],'#7a2420');for(let i=-2;i<3;i++)g.push(part(rounded(.13,.16,.08,.02,1),{at:[i*.15,3.03,.78],color:'#fffaf0'}));
    if(red){g.push(part(rounded(2.1,.22,1.2,.08,2),{at:[0,5.1,0],color:'#27324f'}),part(lathe([[0,0],[.72,0],[.66,.7],[.5,1.0],[0,1.0]],16),{at:[0,5.15,0],color:'#34436b'}));for(const s of [-1,1])g.push(part(new T.SphereGeometry(.2,8,6),{at:[s*1.2,5.05,0],size:[1.6,.7,1],color:'#34436b'}));}else{g.push(part(lathe([[0,0],[.8,0],[.86,.3],[.5,.55],[0,.62]],16),{at:[0,5.0,0],color:'#3a2430'}),part(new T.CylinderGeometry(.08,.08,1.9,8),{at:[0,5.3,-.1],turn:[0,0,Math.PI/2],color:'#ffc64a'}));for(const s of [-1,1])b([s*.98,5.3,-.1],[.17,.17,.17],'#e23a35');}
    return join(g);};
  const list=[[],[]];[[618,1.3],[694,1.05],[742,1.05],[790,1.3]].forEach(([m,k])=>{for(const s of [-1,1]){const o=outer(along(m));if(o&&s!==o)continue;const n=nd(along(m)),p=at(n,s*(EDGE+2.2)),y=land(p[0],p[2]);list[s>0?0:1].push({x:p[0],y,z:p[2],s:k,r:n.a+Math.PI+s*.55});}});
  yield;scatter(totem(true),std({roughness:.6}),list[0],{cast:true});scatter(totem(false),std({roughness:.6}),list[1],{cast:true});
  yield;const cairn=join([[1,.45],[.82,1.15],[.62,1.75],[.45,2.22],[.3,2.6],[.2,2.9]].map(([r,y],i)=>part(blob(1,.1,i),{at:[(i%2?.06:-.05),y,.03*i],size:[r,r*.5,r*.92],turn:[0,i,0],color:['#cfc9c6','#b8b0b4','#ddd6cf'][i%3],paint:(c,x,Y,z,nx,ny)=>c.multiplyScalar(mix(.66,1.08,ny*.5+.5))}))),cs=[];for(const [m,s] of [[640,-1],[655,1],[706,1],[724,1],[760,1],[776,-1]]){const p=at(nd(along(m)),s*(EDGE+2)),y=land(p[0],p[2]);cs.push({x:p[0],y:y-.1,z:p[2],s:rnd(.8,1.15),r:m});}scatter(...rock04.stack(cairn),cs,{cast:true});
}
yield;
// ---- 꽃밭 언덕: 해바라기밭, 허수아비, 물레방아 ----
{
  const z=Z.field;K.reseed(52);const suns=[],p=[];
  for(let i=z.from+3;i<z.from+z.span-2;i+=1.15)for(const s of [-1,1])for(let r=0;r<7;r++){const o=outer(Math.round(i));if(o&&s!==o&&r<2&&rnd()<.5)continue;if(((i-z.from)/9|0)%3===2&&s<0)continue;const q=spot(i+rnd(-.3,.3),s,EDGE+2.3+r*1.75+rnd(-.4,.4));if(!q||!clear(q.x,q.z,EDGE+1.9)||giants.some(g=>Math.hypot(g[0]-q.x,g[2]-q.z)<5.4)||seats.some(g=>Math.hypot(g.x-q.x,g.z-q.z)<5))continue;suns.push({x:q.x,y:q.y-.05,z:q.z,s:rnd(.9,1.3)*(r?1.12:.92),r:nd(i).a+Math.PI+s*.55+rnd(-.4,.4)});}
  const bloom=[part(tube([[0,0,0],[.05,1.1,-.04],[0,2.1,.06]],.05,3,4),{color:'#5fa034'})];for(const [s,y] of [[1,.8],[-1,1.25]])bloom.push(part(new T.CircleGeometry(.36,6),{at:[s*.36,y,.03],turn:[-1.1,0,s*.35],size:[1.2,.62,1],color:'#74bf3a'}));
  for(let j=0;j<11;j++){const a=j/11*TAU;bloom.push(part(new T.CircleGeometry(.25,4),{at:[Math.cos(a)*.5,2.2+Math.sin(a)*.5,.14],turn:[-.12,0,a],size:[1.35,.72,1],color:j%2?'#ffc92e':'#ffdf4a'}));}bloom.push(part(new T.SphereGeometry(.34,8,4),{at:[0,2.2,.13],size:[1,1,.42],color:'#8a4a22',paint:(c,x,y,zz)=>{if(zz>.24)c.set('#b56a30');}}));
  const material04=flower04.sunflower(bloom)[1];scatter(join(bloom),material04,suns,{cell:70,far:150});
  // 허수아비
  const straw=[part(new T.CylinderGeometry(.09,.09,3.4,7),{at:[0,1.7,0],color:'#8a5a38'}),part(new T.CylinderGeometry(.08,.08,3,7),{at:[0,2.45,0],turn:[0,0,Math.PI/2],color:'#8a5a38'}),part(new T.CylinderGeometry(.42,.72,1.5,12),{at:[0,1.95,0],color:'#e5483c'}),part(new T.SphereGeometry(.5,14,10),{at:[0,3.2,0],color:'#f7dfae'}),part(new T.ConeGeometry(1.05,.75,16,1),{at:[0,3.78,0],color:'#e0ac4e'}),...[-1,1].flatMap(s=>[part(new T.CylinderGeometry(.24,.3,1.1,10),{at:[s*.75,2.45,0],turn:[0,0,Math.PI/2],color:'#e5483c'}),part(new T.ConeGeometry(.2,.5,7),{at:[s*1.55,2.45,0],turn:[0,0,s*Math.PI/2],color:'#f2cf74'}),part(new T.SphereGeometry(.055,6,5),{at:[s*.17,3.24,.47],color:'#3a2430'})]),part(tube([[-.13,3.06,.46],[0,3.0,.49],[.13,3.06,.46]],.022,6,5),{color:'#a8322a'})],crows=[];
  for(const [m,s] of [[812,-1],[866,1],[904,-1]]){const q=spot(along(m),s,EDGE+4.2);if(q)crows.push({x:q.x,y:q.y+.6,z:q.z,s:1.25,r:nd(along(m)).a+Math.PI+s*.6});}scatter(join(straw),both,crows,{cast:true});
  // 물레방아: 초가지붕 방앗간과 도는 바퀴
  const n=nd(along(898)),o=spot(along(898),1,EDGE+11),turn=n.a-Math.PI/2+.5,hut=[part(rounded(6.4,4,5.4,.12,1),{at:[0,2,0],color:'#f3dfb8'}),...[-3.1,0,3.1].map(x=>part(rounded(.42,4,.42,.06,1),{at:[x,2,2.75],color:'#8a4a2e'})),part(rounded(1.7,2.7,.2,.06,1),{at:[-1.5,1.4,2.78],color:'#a8683c'}),part(lathe([[0,3.2],[1.4,2.9],[3.4,1.6],[5.1,0],[5.0,-.35],[0,-.2]],22),{at:[0,4,0],size:[1,1,.86],color:'#e9b956',paint:(c,x,y)=>c.multiplyScalar(mix(.72,1.1,clamp((y-3.6)/2.6)))}),part(new T.TorusGeometry(1.1,.2,6,18),{at:[0,6.9,0],turn:[Math.PI/2,0,0],size:[1,1,1],color:'#c98f3a'})];
  add(join(hut.map(e=>local(e,[o.x,o.y-.2,o.z],turn))),both,{cast:true});const wheel=[];for(const zz of [-.6,.6])wheel.push(part(new T.TorusGeometry(2.7,.16,7,28),{at:[0,0,zz],color:'#8a5232'}));for(let j=0;j<12;j++){const a=j/12*TAU;wheel.push(part(rounded(.9,.12,1.5,.03,1),{at:[Math.cos(a)*2.6,Math.sin(a)*2.6,0],turn:[0,0,a],color:'#b9763f'}));if(j%2)for(const zz of [-.6,.6])wheel.push(part(rounded(2.6,.14,.12,.03,1),{at:[Math.cos(a)*1.3,Math.sin(a)*1.3,zz],turn:[0,0,a],color:'#8a5232'}));}wheel.push(part(new T.CylinderGeometry(.24,.24,1.8,10),{turn:[Math.PI/2,0,0],color:'#5a2f20'}));
  const holder=new T.Group(),W=add(join(wheel),plain,{cast:true,to:holder}),off=new T.Vector3(4.6,2.4,.6).applyAxisAngle(new T.Vector3(0,1,0),turn);holder.position.set(o.x+off.x,o.y+off.y,o.z+off.z);holder.rotation.y=turn+Math.PI/2*0;scene.add(holder);if(!calm)moving.push(t=>{W.rotation.z=-t*.7;});
}
yield;
// ---- 흩날리는 꽃잎과 잎 ----
if(!calm){
  const N=110,geo=new T.CircleGeometry(.1,7).scale(1,.62,1),mat=new T.MeshBasicMaterial({side:T.DoubleSide,transparent:true,opacity:.95}),mesh=new T.InstancedMesh(geo,mat,N),bits=Array.from({length:N},(_,i)=>({x:hash(i,1)*44,y:hash(i,2)*13,z:hash(i,3)*44,s:.7+hash(i,4)*.9,p:hash(i,5)*TAU})),E=new T.Euler(),P=new T.Vector3(),C=new T.Color(),HUE={blossom:['#ffc2d8','#ffffff','#ff9fc4'],maple:['#ff6a2e','#ffc23a','#e23a2a'],bamboo:['#d6ee6a','#a8d84a','#f0f0a0'],field:['#ffffff','#ffe05a','#ffffff'],village:['#ffd0e0','#ffffff','#ffd0e0']},wrap=(v,c)=>c+((v-c)%44+66)%44-22;mesh.frustumCulled=false;scene.add(mesh);let shown='';
  mesh.setColorAt(0,C); // 색 자리를 미리 잡아 두어야 재질이 달리는 도중에 바뀌지 않는다
  moving.push((t,cam,stage,i)=>{const id=zoneOf(i).id,h=HUE[id];mesh.visible=!!h&&!stage;if(!mesh.visible)return;if(id!==shown){shown=id;bits.forEach((b,j)=>mesh.setColorAt(j,C.set(h[j%3])));mesh.instanceColor.needsUpdate=true;mesh.count=id==='village'||id==='field'?40:N;}
    const c=cam.position;bits.forEach((b,j)=>{if(j>=mesh.count)return;const y=((b.y-t*(.9+b.s*.5))%13+13)%13;P.set(wrap(b.x+t*1.3+Math.sin(t+b.p)*.8,c.x),c.y-3.6+y,wrap(b.z+Math.cos(t*.8+b.p)*.8,c.z));const close=clamp((Math.hypot(P.x-c.x,P.z-c.z)-5)/4);mesh.setMatrixAt(j,M.compose(P,Q.setFromEuler(E.set(t*1.7+b.p,b.p*3,t*1.2+b.p)),S.setScalar(close*b.s*(id==='maple'?1.7:1.2)+1e-4)));});mesh.instanceMatrix.needsUpdate=true;});
}
};
