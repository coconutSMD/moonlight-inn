// 카트 장식(매화 휘장, 처마 테두리, 색)과 검은 단발 주인의 입체 머리. 받은 디자인 소스(카트 아트 01)이고 model-owner.js와 model-kart.js에 덧붙는다.
/* 온천 카트. 선명한 주홍색, 남색 기와, 입체 매화 휘장과 금빛 처마 장식. */
(function(w){
  'use strict';
  const {T,join,part,tube,rim}=w.KartShapes, base=w.createKartModel;
  w.createKartModel=function(env){
    const make=base(env);
    const bits=[],tile=[],gold='#ffbc30',red='#fa2432',blue='#24448a';
    const ball=new T.SphereGeometry(1,16,12);
    const dot=(batch,at,size,color,turn=[0,0,0])=>batch.push(part(ball,{at,size,color,turn}));
    for(let j=0;j<5;j++){
      const a=j*Math.PI*2/5;
      dot(bits,[Math.sin(a)*.104,Math.cos(a)*.104,.035],[.079,.108,.049],j%2?'#ff7b86':'#ff99a5',[0,0,-a]);
      dot(bits,[Math.sin(a)*.088,Math.cos(a)*.088,.076],[.023,.047,.013],'#ffccd4',[0,0,-a]);
    }
    dot(bits,[0,0,.071],[.071,.071,.053],gold);
    const curve=(t)=>[t*1.298,1.29+.36*Math.abs(t)**2.6,-1.822];
    tile.push(part(tube(Array.from({length:25},(_,i)=>curve(i/12-1)),.027,38,8),{color:gold}));
    for(const s of [-1,1]){
      const at=curve(s);
      dot(tile,at,[.078,.078,.073],gold);
      dot(tile,[at[0],at[1],at[2]-.06],[.041,.043,.021],red);
    }
    const emblem=join(bits),edge=join(tile),material=rim(new T.MeshStandardMaterial({vertexColors:true,roughness:.294,metalness:.127,envMap:env,envMapIntensity:.67}),'#fff6de',3,.13);
    function assemble(ghost=false){
      const kart=make(ghost);if(ghost)return kart;
      const {body}=kart;
      // 카트 몸체에서 복제한 색만 수정한다. 고스트와 바퀴의 축을 그대로 둔다.
      const gloss=body.children.find(o=>o.isMesh&&o.material?.isMeshPhysicalMaterial&&o.material.vertexColors);
      if(gloss){
        const geo=gloss.geometry=gloss.geometry.clone(),attr=geo.attributes.color,c=new T.Color(),cherry=new T.Color(red),navy=new T.Color(blue);
        for(let i=0;i<attr.count;i++){
          c.fromBufferAttribute(attr,i);
          if(c.r>c.b*2.4&&c.g<.116&&c.r>.165)c.lerp(cherry,.39);
          if(c.b>c.r*1.65&&c.b>c.g*1.27&&c.r<.205)c.lerp(navy,.52);
          attr.setXYZ(i,c.r,c.g,c.b);
        }
        gloss.material=gloss.material.clone();gloss.material.roughness=.371;gloss.material.clearcoatRoughness=.165;
      }
      const hood=body.children.find(o=>o.geometry?.type==='CircleGeometry'&&Math.abs(o.position.z-1.06)<.01);
      if(hood){const flower=new T.Mesh(emblem,material);flower.name='inn-plum';flower.castShadow=true;hood.add(flower);}
      const trim=new T.Mesh(edge,material);trim.name='inn-eaves';body.add(trim);
      return kart;
    }
    assemble.dress=make.dress;return assemble;
  };
})(window);
/* 카트에서만 검은 단발과 평온한 표정을 입체화한다. 다른 머리와 장비는 원래 렌더링 경로를 사용한다. */
(function(w){
'use strict';
const {T,part,join,lathe,surface,tube,rim,smooth}=w.KartShapes;
const pi=Math.PI, sin=Math.sin,cos=Math.cos;
function makeBob(env,pale){
  const root=new T.Group(),hair=new T.Group(),base=[],locks=[],skin=pale?'#ffdcc7':'#ffc29e',ink='#301923';
  root.name='owner-face';hair.name='owner-hair';root.add(hair);
  const materials={
    skin:new T.MeshStandardMaterial({vertexColors:true,roughness:.6,envMap:env,envMapIntensity:.33,side:T.DoubleSide}),
    bob:rim(new T.MeshStandardMaterial({vertexColors:true,roughness:.38,envMap:env,envMapIntensity:.54,side:T.DoubleSide}),'#c1bcff',3.8,.134),
    eyes:new T.MeshStandardMaterial({vertexColors:true,roughness:.28,envMap:env,envMapIntensity:.18,side:T.DoubleSide})};
  Object.entries(materials).forEach(([key,m])=>m.name=key==='bob'?'glaze':'satin');
  const sphere=new T.SphereGeometry(1,18,12);
  function dot(g,at,size,color,turn=[0,0,0]){g.push(part(sphere,{at,size,color,turn}));}
  function path(g,pts,r,color){g.push(part(tube(pts,r,14,8),{color}));}
  function attach(parent,list,type,title){const m=new T.Mesh(join(list),materials[type]);m.name=title;m.castShadow=true;parent.add(m);return m}
  const rows=[[0,.038],[.16,.056],[.306,.107],[.41,.187],[.48,.29],[.514,.411],[.525,.52],[.497,.724],[.348,.925],[0,1.021]];
  const profile=new T.CatmullRomCurve3(rows.map(([x,y])=>new T.Vector3(x,y,0))).getPoints(54).map(p=>[p.x,p.y]);
  base.push(part(lathe(profile,66),{color:skin,size:[1,1,.961],at:[0,0,.112],paint(c,x,y,z){
    const r=Math.hypot((Math.abs(x)-.329)*1.2,y-.295);
    c.lerp(new T.Color('#ff7b76'),(1-smooth(.03,.149,r))*smooth(.18,.41,z)*.68);
  }}));
  for(const s of [-1,1])dot(base,[s*.509,.358,.023],[.079,.124,.078],skin);
  attach(root,base,'skin','skin');
  // 둥근 뒷단발과 길이가 다른 앞머리 다발
  const hairTone=(c,x,y,z)=>{const a=Math.atan2(x,z+.029);c.multiplyScalar(.85+.12*cos(37*a)+.07*sin(19*a));c.lerp(new T.Color('#776f89'),.30*Math.exp(-(((y-.929+.043*cos(6*a))/.081)**2)));};
  const bob=surface(86,40,(u,v)=>{
    const a=u*pi*2,front=cos(a),ends=.028+.007*cos(16*a)+smooth(.56,.64,front)*.684;
    const y=ends+(1.292-ends)*v;
    const r=(y>.631?Math.sqrt(Math.max(0,1-((y-.631)/.661)**2)):.896+.113*smooth(.01,.235,y))*(1+.007*cos(a*31));
    return [.683*r*sin(a),y,.637*r*front-.028];
  });
  locks.push(part(bob,{color:'#2b2535',paint:hairTone}));
  const inner=surface(48,10,(u,v)=>{
    const a=.949+u*(pi*2-1.898),r=.50+.137*sin(v*pi);
    return [sin(a)*r,.149-.127*sin(v*pi)+.008*cos(16*a),cos(a)*r*.926-.027];
  });locks.push(part(inner,{color:'#211c2b'}));
  for(const s of [-1,1])dot(locks,[.516*s,.427,.319],[.114,.435,.169],'#2c2638',[.012,s*.314,-.071*s]);
  for(let i=0;i<9;i++){
    const lock=surface(9,16,(u,v)=>{
      const a=((i+u*1.11)/9-.5)*1.875-.021*sin(pi*v);
      const y=.624+.031*cos((i-4)*.92)+.042*(2*u-1)**4+.437*v;
      const r=.689*Math.sqrt(Math.max(.015,1-((y-.636)/.684)**2))+.018*sin(pi*u)-.069*smooth(.81,1.06,y);
      return [r*sin(a),y,r*.937*cos(a)-.005];
    });
    locks.push(part(lock,{color:i%2?'#30293b':'#312a3d',paint:hairTone}));
    const p=lock.attributes.position;
    path(locks,Array.from({length:10},(_,i)=>[p.getX(i),p.getY(i),p.getZ(i)]),.012,'#2b2434');
  }
  attach(hair,locks,'bob','black-bob');
  const moods={};
  for(const mood of ['calm','blink','corner','hit','win']){
    const q=[],win=mood==='win',blink=win||mood==='blink',shock=mood==='hit',focus=mood==='corner';
    for(const s of [-1,1]){
      const x=s*.208, h=shock?.462:.445;
      if(!blink){
        dot(q,[x,h,.572],[.136,shock?.118:.084,.05],'#fff9ed',[0,s*.396,.057*s]);
        dot(q,[x-s*.014,h-.005,.599],[.079,shock?.108:.081,.036],'#713924',[0,s*.386,.052*s]);
        dot(q,[x-s*.011,h+.018,.615],[.064,.061,.028],'#321925',[0,s*.391,.033*s]);
        dot(q,[x-s*.014,h-.042,.63],[.041,.024,.012],'#e3942b',[0,s*.43,.01]);
        dot(q,[x-s*.022-.014,h+.021,.648],[.017,.017,.009],'#fffef1');
      }
      const l=blink?.44:shock?.564:.504,dy=focus?.059:.022;
      path(q,[[s*.081,l-dy,.625],[s*.14,l+.004,.645],[s*.23,l+(win?.052:.016),.631],[s*.326,l+dy,.568],[s*.373,l+dy+.017,.529]],.021,ink);
      if(!blink)path(q,[[s*.109,.576-(focus?.043:0),.602],[s*.22,.596,.588],[s*.309,.592,.521]],.013,'#45212a');
    }
    if(win||shock){
      dot(q,[0,.252,.578],[win?.078:.052,win?.057:.062,.022],'#712535');
      dot(q,[0,.232,.605],[.039,.023,.012],'#ff8574');
    }else path(q,[[-.046,.224,.543],[0,.246,.551],[.046,.224,.543]],.011,'#962f32');
    // 얼굴의 둥근 표면에 표정 조각을 밀착시킨다.
    for(const gg of q){
      const p=gg.attributes.position;
      for(let i=0;i<p.count;i++){
        const x=p.getX(i),y=p.getY(i),z=p.getZ(i),idx=Math.max(1,profile.findIndex(t=>t[1]>y)),l=profile[idx-1],h=profile[idx];
        const r=l[0]+(h[0]-l[0])*(y-l[1])/(h[1]-l[1]);
        const skinZ=.112+.961*Math.sqrt(Math.max(0,r*r-x*x));
        p.setZ(i,skinZ+(y<.337 ? .004+(z-.546)*.151 : .008+(z-skinZ)*.27));
      }
      gg.computeVertexNormals();
    }
    moods[mood]=attach(root,q,'eyes',mood);
  }
  function step(k={},t=0){
    const state=k.cheer?.[0]?'win':k.hit>.27?'hit':t%3.43>3.32?'blink':k.drifting||Math.abs(k.steer)>.49?'corner':'calm';
    for(const n in moods)moods[n].visible=n===state;
    hair.rotation.z=.041*(k.slip||0)+.012*sin(t*7)*Math.min(1,(k.v||0)/30);
  }
  step();return {root,step};
}
w.InnBobModel=makeBob;
const original=w.KartOwner.build;
w.KartOwner.build=function*(own,draw){
  const parts=yield* original.call(this,own,draw);
  const eligible=own.hair==='024-black-bob'&&own.face==='027-calm'&&['light','pale'].includes(own.skin)&&!own.hat&&!own.ornament;
  if(eligible)parts.innBob=own.skin;return parts;
};
const prev=w.createKartModel;
w.createKartModel=function(env){
  const make=prev(env),seats=[],heads=new Map();let worn;
  function build(ghost=false){
    const car=make(ghost);if(ghost)return car;
    const skull=car.rider.children[0],old=car.pose;let figure;
    function dress(parts){
      if(figure){skull.remove(figure.root);figure=null;}
      if(!parts?.innBob)return;
      let model=heads.get(parts.innBob);
      if(!model){model=makeBob(env,parts.innBob==='pale');heads.set(parts.innBob,model);}
      for(const child of skull.children)if(child.geometry===parts.head.geo||child.geometry===parts.crest?.geo)child.visible=false;
      figure=model;skull.add(model.root);
    }
    seats.push(dress);if(worn)dress(worn);
    car.pose=function(k,y,pitch,dt,time){old.call(car,k,y,pitch,dt,time);if(figure)figure.step(k,time);};
    return car;
  }
  build.dress=parts=>{make.dress(parts);worn=parts;for(const f of seats)f(parts)};
  return build;
};
})(window);
