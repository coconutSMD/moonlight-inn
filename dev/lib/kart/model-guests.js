// 입체 손님의 공통 도구: 몸 조각, 여덟 표정, 관절 움직임. 받은 디자인 소스(카트 아트 01)이고 손님마다의 모양은 model-friends.js에 있다. 앞은 +z, 바닥은 0.
(function(w){
'use strict';
const K=w.KartShapes,T=K.T,{part,join,surface,tube,rounded,lathe,rim}=K;
const PI=Math.PI, TAU=2*PI, sin=Math.sin, cos=Math.cos, sides=[-1,1];
const gold='#ffbd3f', honey='#c87525', cocoa='#733624', ink='#301624', cream='#fff0c9', white='#fffdf4', rose='#f95139';
const registry=new Map(), expressions=['idle','blink','focus','surprise','smile','fluster','sad','cheer'];
function register(key,name,draw){registry.set(key,{key,name,draw})}
const zero=[0,0,0];
function design(info,lite) {
  const groups={}, origins={}, bins={}, bind={}, meta={};
  function pivot(k,at,parent='root'){
    const node=groups[k]=new T.Group();node.name=k;origins[k]=at;
    if(k!=='root'){groups[parent].add(node);node.position.set(...at.map((x,i)=>x-origins[parent][i]));}
    bind[k]=node.position.clone();bins[k]={};return node;
  }
  const root=pivot('root',zero);
  const put=(k,g,c,at=zero,size=1,turn=zero,mat='satin',paint)=>{
    const a=origins[k];if(!a)throw Error(info.key+' '+k);
    const origin=at.map((x,i)=>x-a[i]);
    const v=part(g,{at:origin,size,turn,color:c,paint:paint&&((col,x,y,z,nx,ny,nz)=>paint(col,x+a[0],y+a[1],z+a[2],nx,ny,nz))});
    (bins[k][lite?'satin':mat]??=[]).push(v);
  };
  const ell=[new T.SphereGeometry(1,lite?7:12,lite?5:8),new T.SphereGeometry(1,lite?13:28,lite?9:18),new T.SphereGeometry(1,lite?5:9,lite?4:6)];
  function ball(k,x,y,z,a,b,d,c,rz=0,mat='satin',detail=0,paint){
    put(k,ell[detail],c,[x,y,z],[a,b,d],Array.isArray(rz)?rz:[0,0,rz],mat,paint);
  }
  function box(k,x,y,z,a,b,d,r,c,turn=zero,mat='satin'){
    put(k,rounded(a,b,d,r,lite?1:2),c,[x,y,z],1,turn,mat);
  }
  function line(k,pts,r,c,m='satin',seg=8){
    put(k,tube(pts,r,lite?Math.max(3,Math.ceil(seg*.6)):seg,lite?5:8),c,zero,1,zero,m);
  }
  function torus(k,x,y,z,r,t,c,turn=[PI/2,0,0],mat='satin',stretch=1){
    put(k,new T.TorusGeometry(r,t,lite?5:9,lite?16:32),c,[x,y,z],stretch,turn,mat);
  }
  function drop(k,x,y,z,a,h,d,c,turn=zero,mat='satin',tip=.56){
    put(k,lathe([[0,0],[.56,.03],[.91,.19],[1,.34],[.83,.57],[tip,.79],[.19,.96],[0,1]],lite?6:13),c,[x,y,z],[a,h,d],turn,mat)
  }
  function boot(gap=.208,y=.16,sz=1,c='#ac522d'){
    for(const s of sides){
      const k=s<0?'bootL':'bootR', x=s*gap;
      pivot(k,[x,y*1.65,0]);
      ball(k,x,y,.073,.198*sz,y,.255*sz,c,0,'satin',lite?0:1);
      ball(k,x,.061*sz,.062,.201*sz,.061*sz,.252*sz,'#5e2921');
      ball(k,x,y*1.67,0,.16*sz,.11*sz,.174*sz,cocoa);
      if(!lite)torus(k,x,y*1.60,0,.158*sz,.018*sz,honey);
    }
  }
  function arm(s,a,b,c,skin,r=.128,opt={}){
    const k=s<0?'left':'right';
    pivot(k,a,opt.parent||'root');
    const mid=a.map((v,i)=>(v+b[i])*.5+(i===0?.025*s:i===1?-.038:0));
    line(k,[a,mid,b],r*.81,c,'cloth',5);
    ball(k,...a,r*.83,r*.85,r*.84,c,0,'cloth');
    ball(k,...b,r*1.11,r*1.14,r,skin,0,'satin',lite?0:1);
    if(!lite)ball(k,b[0]-s*r*.57,b[1]+r*.21,b[2]+r*.65,r*.51,r*.55,r*.44,skin);
    if(opt.grip)meta.grip={k,at:b};return k;
  }
  function scarf(y,r,c,accent,small=1){
    torus('root',0,y,0,r,.089*small,c,[PI/2-.05,0,0],'cloth',[1,.89,1]);
    for(const s of sides)drop('root',s*.022,y-.026,r*.91,.081*small,.28*small,.046,c,[0,0,PI+s*.55],'cloth');
    ball('root',0,y,r*.92,.097*small,.099*small,.071*small,accent||c);
  }
  function bag(k,x,y,z,r=1,c='#a64022'){
    box(k,x,y,z,.4*r,.34*r,.178*r,.06*r,c,[0,.16,.04],'cloth');
    box(k,x,y+.076*r,z+.065*r,.41*r,.17*r,.104*r,.041*r,'#d3622b',[0,.16,.04],'cloth');
    ball(k,x,y+.012*r,z+.139*r,.049*r,.059*r,.022*r,gold,0,'brass');
  }
  // 기준점은 양 눈의 표면 중심. z 위치와 입 위치는 얼굴의 곡률에 맞춰 별도로 받는다.
  function face({x=0,y,z,g=.20,r=.10,mz=z+.037,my=y-r*1.48,cz=z-.045,cy=y-r*.97,
       blush='#ff7759',base='normal',brow=false,beak=false,ear=false,parent='head',cheeks=1,slant=.08}){
    meta.hasFace=true;
    for(const s of sides)if(blush)ball(parent,x+s*g*1.54,cy,cz,r*1.11*cheeks,r*.76*cheeks,r*.30,blush,[.06,s*.25,0]);
    for(const e of (lite?['idle']:expressions)){
      const k='face_'+e;
      pivot(k,[x,y,z],parent);
      const happy=e==='cheer'||e==='smile',sad=e==='sad',startled=e==='surprise'||e==='fluster';
      const narrowed=e==='focus'||(e==='idle'&&base==='stern');
      const sleepy=base==='sleepy'&&e==='idle';
      for(const s of sides){
        const a=x+s*g, h=r*(sleepy?.72:1.21);
        if(happy||e==='blink'){
          let dy=happy?.49:-.07;
          line(k,[[a-r*.77,y-r*.11,z+.022],[a-r*.4,y+r*dy*.75,z+.03],[a,y+r*dy,z+.034],[a+r*.4,y+r*dy*.75,z+.03],[a+r*.77,y-r*.11,z+.022]],r*.195,ink);
        }else{
          const scale=startled?1.09:1;
          ball(k,a,y,z,r*.9*scale,h*scale,r*.47,ink,[0,s*slant,-s*.025],'glaze',lite?0:1,
            (c,u,v)=>c.lerp(new T.Color('#9c4921'),.77*K.smooth(y-r*.36,y-r*1.18,v)));
          ball(k,a-r*.256,y+h*.414,z+r*.419,r*.278,r*.284,r*.091,white,0,'bright',2);
          if(!lite)ball(k,a+r*.29,y-h*.43,z+r*.42,r*.114,r*.105,r*.055,'#ffeac2',0,'bright',2);
          if(narrowed||sad||brow||sleepy||startled){
            const slope=sad?-.34:narrowed?.46:sleepy?0:.12;
            const yb=y+r*(sleepy?.52:narrowed?1.02:startled?1.66:1.46);
            ball(k,a,yb,z+(sleepy||narrowed?.045:-.014),r*1.03,r*.207,r*.155,ink,s*slope,'cloth');
          }
        }
      }
      if(beak){
        const b=beak==='duck'?2.14:1.12;
        ball(k,x,my-.047-(happy||startled?.062:0),mz+.038,r*b*.9,r*.42,r*.93,beak==='duck'?'#f18b13':'#6c3520');
        ball(k,x,my+.01,mz+.046,r*b,r*.53,r*1.08,beak==='duck'?'#ffcc2b':'#995027');
      }else if(e==='cheer'||startled||e==='idle'&&base==='o'){
        const a=e==='cheer'?1.12:e==='fluster'?.75:.57;
        ball(k,x,my,mz,r*a,r*(e==='cheer'?.77:.68),r*.28,'#561629');
        ball(k,x,my-r*.31,mz+r*.228,r*a*.62,r*.275,r*.104,'#ff7370');
      }else{
        const dy=sad?.45:narrowed||sleepy||base==='plain'&&e==='idle'?0:happy?-.56:-.382;
        const w=r*(happy?1.04:.765);
        line(k,[[x-w,my-r*dy*.5,mz-.008],[x,my+r*dy*.5,mz+.008],[x+w,my-r*dy*.5,mz-.008]],r*.148,ink,'satin',10);
        for(const s of sides)ball(k,x+s*w,my-r*dy*.5,mz-.008,r*.15,r*.15,r*.15,ink,0,'satin',2);
      }
      if(e==='fluster')drop(k,x+g*1.52,y+.04,z,.055,.16,.049,'#50caff',[0,0,-.08],'glaze');
    }
  }
  const api={K,T,PI,TAU,cos,sin,sides,lite,pivot,put,ball,box,line,torus,drop,boot,arm,bag,scarf,face,meta,gold,honey,cocoa,ink,cream,white,rose};
  const motion=info.draw(api);
  if(!groups.head||!meta.hasFace)throw Error(info.key+' incomplete');
  const models=[];
  for(const [k,b] of Object.entries(bins))for(const [type,pieces] of Object.entries(b)){
    const geo=join(pieces);models.push({k,geo,type});
    if(pieces.length>1)pieces.forEach(p=>p.dispose());
  }
  return {groups,origins,bind,root,models,motion,meta};
}
function makeLibrary(env){
  // 여럿 세우는 손님(shape)은 한 덩어리로 묶어 이 재질 하나로 그린다
  const skin=rim(new T.MeshStandardMaterial({vertexColors:true,roughness:.5,envMap:env,envMapIntensity:.55,side:T.DoubleSide}),'#ffffff',2.6,.22);
  const cache=new Map(), flat=new Map(), materials={};
  const create=(k,lite)=>design(registry.get(k),lite);
  function mat(t){
    if(!materials[t]){
      const rough={cloth:.77,brass:.26,satin:.47,glaze:.25,bright:.36};
      materials[t]=t==='bright'?new T.MeshBasicMaterial({vertexColors:true,toneMapped:false,side:T.DoubleSide}):
        rim(new T.MeshStandardMaterial({vertexColors:true,roughness:rough[t]||.46,metalness:t==='brass'?.38:.025,
          side:T.DoubleSide,envMap:env,envMapIntensity:t==='brass'?.81:.42}),'#fff8ec',3.5,t==='cloth'?.08:.148);
      materials[t].name=t;
    }
    return materials[t];
  }
  function shape(key){
    if(!flat.has(key)){
      const d=create(key,true);grip[key]=d.meta.grip?.at||null;d.root.updateMatrixWorld(true);
      const parts=d.models.map(({k,geo})=>geo.applyMatrix4(d.groups[k].matrixWorld));
      flat.set(key,join(parts));if(parts.length>1)parts.forEach(g=>g.dispose());
    }
    return flat.get(key);
  }
  function guest(key){
    if(!cache.has(key))cache.set(key,create(key,false));
    const d=cache.get(key),root=d.root.clone(true),bones={};
    root.traverse(b=>{bones[b.name]=b});
    for(const {geo,k,type} of d.models){
      const m=new T.Mesh(geo,mat(type));m.name=k+'_'+type;
      m.receiveShadow=m.castShadow=type!=='bright';bones[k].add(m);
    }
    const keys=Object.keys(bones).filter(k=>k!=='root'&&!k.startsWith('face_'));
    let active='';
    function step(time,mode='idle',phase=0,level=1,still=false,manual=null){
      const t=still?0:time, v=still?0:level, f=phase;
      const a=sin(t*4.8+f),b=sin(t*4.8+f-.51),y=sin(t*2.45+f);
      const cheering=mode==='best'||mode==='cheer'||mode==='result';
      const amp=v*(cheering?1:mode==='road'?.87:mode==='signal'?.63:.1);
      const open=(.6+.4*a)*amp;
      let e=manual||'idle';
      if(!manual&&!still){
        const blink=((t+f+99)%3.18)<.114;
        if(mode==='signal')e=t<-.42?(blink?'blink':'focus'):t<0?'surprise':'cheer';
        else if(cheering&&level>.28)e=sin(t*4+f)>.1?'cheer':'smile';
        else if(mode==='road'&&level>.56)e=a>.4?'cheer':a<-.63?'smile':'idle';
        else if(blink)e='blink';
      }
      if(!expressions.includes(e))e='idle';
      if(e!==active){for(const name of expressions)bones['face_'+name].visible=name===e;active=e;}
      for(const k of keys){const p=bones[k];p.position.copy(d.bind[k]);p.rotation.set(0,0,0);p.scale.set(1,1,1);}
      const head=bones.head;
      head.position.y+=still?0:y*.014+b*.027*amp;
      head.rotation.set(-.042*amp+.038*b*amp,still?0:y*(.035+amp*.075),still?0:y*.023+b*amp*.099);
      if(bones.left)bones.left.rotation.z=-(.58+.37*a)*amp;
      if(bones.right)bones.right.rotation.z=(.38-.22*a)*amp;
      for(const k of ['bootL','bootR'])if(bones[k]){
        let p=bones[k],j=k==='bootL'?1:-1;
        p.rotation.x=-.18*amp*Math.max(0,j*a);p.position.y+=Math.max(0,j*b)*.047*amp;
      }
      if(d.motion)d.motion(bones,{t,a,b,y,open,amp,v,mode,still,cheering});
    }
    step(0,'idle',0,0,true);
    function hold(){
      const h=d.meta.grip;if(!h)return null;
      const v=new T.Vector3(...h.at.map((x,i)=>x-d.origins[h.k][i]));
      for(let n=bones[h.k];n&&n!==root;n=n.parent){n.updateMatrix();v.applyMatrix4(n.matrix);}
      return v.toArray();
    }
    return {root,bones,swing:bones.lantern||null,step,hold};
  }
  const grip={},actors=new Map();let used=0;
  for(const [key,d] of registry)grip[key]=d.grip||null;
  // 움직이지 않는 큰 손님: 재질마다 한 덩어리로 합친다
  function statue(key){
    const {root}=guest(key),by=new Map(),out=new T.Group();root.updateMatrixWorld(true);
    root.traverseVisible(o=>{if(o.isMesh)by.set(o.material,(by.get(o.material)||[]).concat(o.geometry.clone().applyMatrix4(o.matrixWorld)));});
    for(const [m,list] of by){const o=new T.Mesh(join(list),m);o.castShadow=o.receiveShadow=m.name!=='bright';out.add(o);}
    return {root:out};
  }
  // 카메라 곁의 두 명만 관절을 움직인다. 달리는 도중에 만들면 멈칫하므로 모형은 ready에서 미리 만들고, 쓰지 않는 동안 장면에서 뺀다.
  let stage=null;
  const show=(a,on)=>{if(on===!!a.root.parent)return;on?stage.add(a.root):stage.remove(a.root);};
  function* ready(scene,who){stage=scene;for(const key of who)for(const n of [1,2]){yield;const a=guest(key);actors.set(key+'@'+n,a);scene.add(a.root);a.root.matrixAutoUpdate=false;}}
  function reset(whole=false){used=0;for(const a of actors.values()){a.busy=false;if(whole)show(a,true);}}
  function settle(whole=false){if(!whole)for(const a of actors.values())if(!a.busy)show(a,false);}
  function nearby(q,dist,pose,time,calm,shadow){
    if(dist>30||used>=2||calm)return null;
    const actor=actors.get(q.who+'@'+(++used));actor.busy=true;show(actor,true);
    actor.root.matrix.copy(pose);actor.root.matrixWorldNeedsUpdate=true;
    actor.step(time,'road',q.ph*.21,K.smooth(30,21,dist)*q.e,false);
    if(actor.shadows!==shadow){actor.root.traverse(o=>{if(o.isMesh)o.castShadow=shadow&&o.material.name!=='bright';});actor.shadows=shadow;}
    return actor;
  }
  function hold(key){
    if(!flat.has(key))shape(key);
    return grip[key]||null;
  }
  return {names:[...registry.keys()],skin,guest,shape,statue,ready,reset,settle,nearby,hold};
}
w.createGuests=makeLibrary;
w.InnRacers={register,expressions,registry};
})(window);

