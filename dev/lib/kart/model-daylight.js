(function(){
'use strict';
// 카트의 기존 풍경 생성과 화면 초기화가 끝나는 시점에만 재질과 빛을 바꾼다.
function attachDaylight(packs){
  const W=window,K=W.KartShapes,T=K.T;
  if(typeof W.createWorld!=='function'||W.createWorld.daylight06)return;
  const original=W.createWorld;
  if(packs.some(k=>k.zones)){
    const prev=W.decorateCourse;
    W.decorateCourse=function*(ctx){
      const result=yield* prev.apply(this,arguments);
      for(const k of packs)if(k.zones)k.zones(ctx.zones.ZONES);
      return result;
    };
  }
  W.createWorld=function*(scene,track,crowd,env,height,road,calm,air){
    const game=yield* K.share(0,.93,original.apply(this,arguments));
    const sun=scene.children.find(m=>m.isDirectionalLight&&m.castShadow);
    const info={K,T,scene,game,sun,air,paint:K.paint};
    for(const k of packs)if(k.world){yield;k.world(info);}
    return game;
  };
  W.createWorld.daylight06=true;
  // race-view가 화면을 다 만든 뒤에 부른다
  W.kartDaylight=v=>{for(const k of packs)if(k.view)k.view(v,K.paint);};
}
// 게임의 난수와 독립적으로, 원래의 CanvasTexture에 무늬만 갱신한다.
function surface06(paint,id,w,h,fn){
  const t=paint(w,h,g=>{
    const im=g.createImageData(w,h);
    fn(im.data,w,h);g.putImageData(im,0,0);
  });
  t.name='Inn06/'+id;
  return t;
}
function replace06(tex,art){
  tex.image=art.image;tex.name=art.name;tex.needsUpdate=true;
  art.dispose?.();
}
// 카메라를 따라가는 기존 천구의 정점과 태양 방향은 그대로 둔다. 색은 원래 천구와 같은 출력 공간이다.
const sky06=`
varying vec3 d;
uniform vec3 sun;
void main(){
  vec3 n=normalize(d);
  float h=max(0.0,n.y);
  vec3 col=mix(vec3(.84,.981,1.),vec3(.285,.792,1.),smoothstep(0.,.175,h));
  col=mix(col,vec3(.095,.494,.993),smoothstep(.105,.455,h));
  col=mix(col,vec3(.115,.314,.81),smoothstep(.38,1.,h));
  float t=clamp(dot(n,sun),0.,1.);
  col+=vec3(1.,.86,.52)*(.185*pow(t,8.)+.31*pow(t,75.)+.48*pow(t,450.));
  col=mix(col,vec3(1.,.991,.845),smoothstep(.9979,.99865,t));
  gl_FragColor=vec4(col,1.);
}`;
// 구름의 외곽, 하늘빛 반사와 위쪽 하이라이트를 세 가지 실루엣에 직접 칠한다.
function cloud06(paint,kind){
  const names=['cloud_tower','cloud_breeze','cloud_islands'];
  const banks=[
    [[233,159,182,26],[113,142,58,35],[156,117,54,48],[200,86,61,59],[246,78,61,55],[285,114,73,60],[342,136,52,39],[381,147,49,32],[423,163,43,13],[58,166,38,11],[120,167,63,18]],
    [[244,166,189,22],[145,154,87,23],[195,142,55,31],[256,115,57,57],[296,113,51,51],[354,141,64,34],[403,151,52,24],[456,163,43,10],[70,163,47,11],[100,150,30,16]],
    [[252,166,171,20],[119,129,47,34],[151,119,44,45],[199,139,40,38],[256,142,64,32],[292,118,50,46],[335,85,53,48],[370,114,46,48],[409,147,63,23],[63,152,43,16],[97,147,44,25]]
  ];
  const streaks=[[[78,194,63,2.6],[351,199,86,3.3],[460,184,30,2]],[[79,199,41,2],[192,201,85,2.6],[437,188,44,2.2]],[[166,200,75,2.5],[375,192,67,3.3],[100,189,28,2]]];
  return surface06(paint,names[kind],768,384,(out,w,h)=>{
    const clip=x=>Math.max(0,Math.min(1,x));
    const layer=(x,y,rx,ry,top,base,opacity,feather)=>{
      const lo=Math.max(0,Math.floor((x-rx)*1.5)),hi=Math.min(w,Math.ceil((x+rx)*1.5));
      for(let j=Math.max(0,Math.floor((y-ry)*1.5));j<Math.min(h,(y+ry)*1.5);j++){
        const b=((j+.5)/1.5-y)/ry;
        for(let i=lo;i<hi;i++){
          const a=((i+.5)/1.5-x)/rx,ds=1-b*b-a*a;
          if(ds<=0)continue;
          const alpha=opacity*clip(ds*Math.min(rx,ry)/feather);
          const p=4*(j*w+i),old=(1-alpha)*out[p+3]/255,k=old+alpha;
          const l=clip(.41+.56*b+.14*a);
          for(let t=0;t<3;t++)out[p+t]=(out[p+t]*old+alpha*(top[t]+(base[t]-top[t])*l))/k;
          out[p+3]=k*255;
        }
      }
    };
    const puff=banks[kind],white=[255,255,255],blue=[131,190,247];
    for(const [x,y,u,v] of puff)layer(x+2,y+5,u+3,v+5,white,blue,.42,13);
    for(const [x,y,u,v] of puff)layer(x+1,y+3,u,v,[227,249,255],[156,202,251],.97,4.3);
    for(const [x,y,u,v] of puff)layer(x-1,y-3,u*.975,v*.96,white,[207,232,255],.98,3.2);
    for(const [x,y,u,v] of puff)if(v>15)layer(x-u*.08,y-v*.16,u*.88,v*.818,white,[240,250,255],.98,4.8);
    for(const [x,y,u,v] of puff)if(v>29)layer(x-u*.32,y-v*.64,u*.38,v*.19,[255,255,245],white,.85,3.2);
    for(const [x,y,u,v] of streaks[kind])layer(x,y,u,v,white,[220,248,255],.9,2);
    // 투명 영역의 테두리에 흰색을 남겨 축소할 때 검은 줄이 생기지 않게 한다.
    for(let i=0;i<out.length;i+=4)if(!out[i+3])out[i]=out[i+1]=out[i+2]=251;
  });
}
const pack_sky={
  world({T,scene,game,paint}){
    const parts=game.sky?.children||[];
    const dome=parts.find(m=>m.material?.isShaderMaterial&&m.material.uniforms.sun);
    const clouds=[...new Set(parts.filter(m=>m.renderOrder===-2&&m.material?.map).map(m=>m.material.map))];
    if(!dome||clouds.length!==3)throw Error('06 하늘 기준 모형이 변경되었습니다.');
    dome.material.fragmentShader=sky06;dome.material.needsUpdate=true;
    clouds.forEach((tex,k)=>replace06(tex,cloud06(paint,k)));
    const ranges=scene.children.filter(m=>m.renderOrder===-1&&m.material?.isMeshBasicMaterial&&m.geometry?.attributes.position.count===905);
    const colors=[[0xbfeaff,0x6b9ee3,0xa2dcff],[0x9fdee7,0x3e96b6,0x6ad4d7],[0x88d8c8,0x229092,0x7cd798]];
    if(ranges.length!==3)return;
    ranges.forEach((m,k)=>{
      const {position:p,color:c,normal:n}=m.geometry.attributes;
      const [lo,mid,hi]=colors[k].map(v=>new T.Color(v)),t=new T.Color();
      for(let i=0;i<p.count;i++){
        const y=Math.max(0,(p.getY(i)+14)/[164,122,76][k]);
        const u=Math.min(1,y*1.36),a=Math.max(0,.24-.58*n.getX(i)+.23*n.getZ(i));
        t.copy(lo).lerp(mid,Math.min(1,u*1.5)).lerp(hi,Math.min(.82,a*u+.18*y));
        c.setXYZ(i,t.r,t.g,t.b);
      }
      c.needsUpdate=true;
    });
  }
};
// 위쪽 빛, 지면 반사, 먼 풍경의 색. 안개 거리와 구간 전환 곡선은 기존 값을 쓴다.
const daylight06={
  village:['#b5dfff','#ffd3a7','#b9edff'],
  blossom:['#cfdaff','#ffb9a0','#ecdeff'],
  spring: ['#aee8ff','#8edfd3','#b1f7ff'],
  maple:  ['#d6e6ff','#ffac74','#ffe1b0'],
  bamboo: ['#ade8ff','#a0db86','#bfeee3'],
  field:  ['#b5dfff','#e5d87d','#bfefff']
};
const pack_light={
  zones(zones){
    for(const z of zones){
      const row=daylight06[z.id];
      if(row)[z.air,z.bounce,z.fog]=row;
    }
  },
  world({air,sun}){
    if(air?.isHemisphereLight)air.intensity=1.96;
    if(sun){sun.color.set(0xfff1d5);sun.intensity=3.50;}
  }
};
// 기본 모드는 기존 그림자 맵과 PCF 필터를 그대로 쓴다. 저사양 모드에서는 기존 바닥 면에 전용 무늬를 넣는다.
function contact06(paint){
  return surface06(paint,'kart_contact',256,256,(d,w,h)=>{
    for(let j=0;j<h;j++)for(let i=0;i<w;i++){
      const x=Math.abs((i+.5)/128-1),y=(j+.5)/128-1;
      const at=4*(i+j*w);
      const outer=Math.max(0,1-(x/.97)**2-(y/.96)**2);
      const body=Math.exp(-((x/.63)**4+(y/.66)**4));
      const tires=Math.exp(-(((x-.56)/.15)**2+((Math.abs(y)-.44)/.18)**2));
      const a=Math.min(.98,outer*.39+body*.51+tires*.52);
      d[at]=17;d[at+1]=29;d[at+2]=69;d[at+3]=Math.round(255*a);
    }
  });
}
const pack_shadow={
  world({sun}){
    if(sun?.shadow)sun.shadow.intensity=.76;
  },
  view(v,paint){
    const plate=v.scene.children.find(m=>{
      const p=m.geometry?.parameters;
      return p?.width===3.6&&p.height===5&&m.material?.isMeshBasicMaterial&&
        m.material.transparent&&!m.material.depthWrite&&m.material.map?.image?.width===128;
    });
    if(plate){
      replace06(plate.material.map,contact06(paint));
      plate.material.opacity=.62;
    }
  }
};
attachDaylight([pack_sky,pack_light,pack_shadow]);
})();
