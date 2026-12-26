// 입체 모형을 만드는 도구. 매끈한 몸통(loft), 색 입히기(part), 한 덩어리로 합치기(join) 등.
window.KartShapes=(function(T){
'use strict';
const TAU=Math.PI*2,mix=(a,b,t)=>a+(b-a)*t,clamp=(v,a=0,b=1)=>Math.min(b,Math.max(a,v)),smooth=(a,b,v)=>{v=clamp((v-a)/(b-a));return v*v*(3-2*v);};
let seed=11;const rnd=(a=0,b=1)=>{seed=(Math.imul(seed,1664525)+1013904223)>>>0;return a+(b-a)*seed/4294967296;};
const M=new T.Matrix4(),V=new T.Vector3(),Q=new T.Quaternion(),E=new T.Euler(),S=new T.Vector3();
const compose=(at,turn,size)=>M.compose(V.set(...at),Q.setFromEuler(E.set(turn[0],turn[1],turn[2],'YXZ')),Array.isArray(size)?S.set(...size):S.setScalar(size));
// 도형 하나를 옮기고 색을 입힌다. paint(c,x,y,z,nx,ny,nz)로 꼭짓점마다 색을 바꿀 수 있다.
function part(geo,{at=[0,0,0],turn=[0,0,0],size=1,color='#ffffff',paint=null,uv=false}={}){
  const g=geo.clone();g.applyMatrix4(compose(at,turn,size));
  const p=g.attributes.position,n=g.attributes.normal,count=p.count;
  if(!g.index)g.setIndex(Array.from({length:count},(_,i)=>i));
  for(const k of Object.keys(g.attributes))if(k!=='position'&&k!=='normal'&&!(uv&&k==='uv'))g.deleteAttribute(k);
  const col=new Float32Array(count*3),base=new T.Color(color),c=new T.Color();
  for(let i=0;i<count;i++){c.copy(base);paint?.(c,p.getX(i),p.getY(i),p.getZ(i),n.getX(i),n.getY(i),n.getZ(i));col[i*3]=c.r;col[i*3+1]=c.g;col[i*3+2]=c.b;}
  g.setAttribute('color',new T.BufferAttribute(col,3));return g;
}
const join=list=>{const g=list.length>1?T.mergeGeometries(list):list[0];g.computeBoundingSphere();return g;};
// 멀리서 볼 가벼운 모형. 한 변이 size인 칸 안에서 색이 비슷한 꼭짓점을 하나로 모으고, 납작해진 면은 버린다
function coarse(geo,size){
  const names=['position','normal','color'],from=names.map(n=>geo.attributes[n]),out=[[],[],[]],sum=[],cells=new Map(),at=[],index=[];
  for(let i=0;i<from[0].count;i++){
    const v=from.map(a=>[a.getX(i),a.getY(i),a.getZ(i)]),key=v[0].map(x=>Math.round(x/size))+'/'+v[2].map(x=>Math.round(x*2.5));let k=cells.get(key);
    if(k===undefined){cells.set(key,k=sum.length);sum.push([0,v.map(()=>[0,0,0])]);}
    const s=sum[k];s[0]++;v.forEach((a,j)=>a.forEach((x,c)=>{s[1][j][c]+=x;}));at.push(k);}
  for(const [n,v] of sum){out[0].push(...v[0].map(x=>x/n));const l=Math.hypot(...v[1])||1;out[1].push(...v[1].map(x=>x/l));out[2].push(...v[2].map(x=>x/n));}
  const ix=geo.index,n=ix?ix.count:from[0].count;for(let i=0;i<n;i+=3){const [a,b,c]=[0,1,2].map(j=>at[ix?ix.getX(i+j):i+j]);if(a!==b&&b!==c&&a!==c)index.push(a,b,c);}
  const g=new T.BufferGeometry();names.forEach((k,j)=>g.setAttribute(k,new T.Float32BufferAttribute(out[j],3)));g.setIndex(index);g.computeBoundingSphere();return g;
}
// 단면을 z 방향으로 이어 만든 매끈한 몸통. rings: [z, 가운데x, 가운데y, 반폭, 반높이, 모난 정도]
function loft(rings,{seg=28,steps=6}={}){
  const pos=[],index=[],at=(k,i)=>rings[clamp(i,0,rings.length-1)][k];let rows=0;
  for(let i=0;i<rings.length-1;i++)for(let j=0;j<(i===rings.length-2?steps+1:steps);j++){
    const t=j/steps,v=[0,1,2,3,4,5].map(k=>{const p=at(k,i-1),q=at(k,i),r=at(k,i+1),s=at(k,i+2);return .5*(2*q+(r-p)*t+(2*p-5*q+4*r-s)*t*t+(3*q-p-3*r+s)*t*t*t);});
    const lo=Math.min(at(0,i),at(0,i+1)),hi=Math.max(at(0,i),at(0,i+1)),z=clamp(v[0],lo,hi),rx=Math.max(.001,v[3]),ry=Math.max(.001,v[4]),e=2/Math.max(1.2,v[5]);
    for(let a=0;a<seg;a++){const u=a/seg*TAU,c=Math.cos(u),s=Math.sin(u);pos.push(v[1]+rx*Math.sign(c)*Math.abs(c)**e,v[2]+ry*Math.sign(s)*Math.abs(s)**e,z);}rows++;
  }
  for(let r=0;r<rows-1;r++)for(let a=0;a<seg;a++){const b=(a+1)%seg,i=r*seg;index.push(i+a,i+b,i+seg+a,i+b,i+seg+b,i+seg+a);}
  const g=new T.BufferGeometry();g.setAttribute('position',new T.Float32BufferAttribute(pos,3));g.setIndex(index);g.computeVertexNormals();return g;
}
// 돌려 깎은 모양. pts: [반지름, 높이]
const lathe=(pts,seg=24)=>new T.LatheGeometry(pts.map(p=>new T.Vector2(p[0],p[1])),seg);
const tube=(pts,r,seg=24,round=8,closed=false)=>new T.TubeGeometry(new T.CatmullRomCurve3(pts.map(p=>new T.Vector3(...p)),closed),seg,r,round,closed);
const rounded=(w,h,d,r=.08,s=3)=>new T.RoundedBoxGeometry(w,h,d,s,Math.min(r,w/2.01,h/2.01,d/2.01));
// u,v(0~1)로 정한 면
function surface(nu,nv,fn){
  const pos=[],uv=[],index=[];for(let j=0;j<=nv;j++)for(let i=0;i<=nu;i++){pos.push(...fn(i/nu,j/nv));uv.push(i/nu,j/nv);}
  const w=nu+1;for(let j=0;j<nv;j++)for(let i=0;i<nu;i++){const a=j*w+i;index.push(a,a+w,a+1,a+1,a+w,a+w+1);}
  const g=new T.BufferGeometry();g.setAttribute('position',new T.Float32BufferAttribute(pos,3));g.setAttribute('uv',new T.Float32BufferAttribute(uv,2));g.setIndex(index);g.computeVertexNormals();return g;
}
// 울퉁불퉁한 둥근 덩어리(잎, 바위)
function blob(detail,bump,salt=0){
  let g=new T.IcosahedronGeometry(1,detail);g.deleteAttribute('uv');g.deleteAttribute('normal');g=T.mergeVertices(g,1e-3);
  const p=g.attributes.position;for(let i=0;i<p.count;i++){const x=p.getX(i),y=p.getY(i),z=p.getZ(i),k=1+bump*(Math.sin(x*5.1+salt)*Math.sin(y*4.7+salt*2)*Math.sin(z*5.3+salt*3)+.5*Math.sin(x*11+salt)*Math.sin(y*10)*Math.sin(z*12+salt));p.setXYZ(i,x*k,y*k,z*k);}
  g.computeVertexNormals();return g;
}
function paint(w,h,draw,{repeat=false,mips=true,plain=false}={}){
  const c=document.createElement('canvas');c.width=w;c.height=h;draw(c.getContext('2d'),w,h);
  const t=new T.CanvasTexture(c);if(!plain)t.colorSpace=T.SRGBColorSpace;t.magFilter=T.LinearFilter;t.minFilter=mips?T.LinearMipmapLinearFilter:T.LinearFilter;t.generateMipmaps=mips;t.anisotropy=8;
  if(repeat)t.wrapS=t.wrapT=T.RepeatWrapping;return t;
}
// 가장자리에 빛이 도는 재질. 장난감처럼 또렷해 보인다.
function rim(mat,color='#ffffff',power=3,amount=.35){
  const c=new T.Color(color).multiplyScalar(amount);
  mat.onBeforeCompile=s=>{s.uniforms.rimC={value:c};s.fragmentShader='uniform vec3 rimC;\n'+s.fragmentShader.replace('#include <opaque_fragment>','outgoingLight+=rimC*pow(1.-saturate(dot(normalize(vViewPosition),normal)),'+power.toFixed(1)+');\n#include <opaque_fragment>');};
  mat.customProgramCacheKey=()=>'rim'+power;return mat;
}
// 오래 걸리는 만들기는 조금씩 하고 내려놓는다(yield). 숫자를 내놓으면 지금까지 한 몫(0~1)이다.
// share는 큰 일의 from부터 to까지를 차지하는 작은 일을 이어서 한다.
function* share(from,to,steps){
  for(;;){const {done,value}=steps.next();if(done)return value;yield typeof value==='number'?from+(to-from)*value:value;}
}
return {T,TAU,mix,clamp,smooth,rnd,part,join,coarse,loft,lathe,tube,rounded,surface,blob,paint,rim,share,reseed(n){seed=n;}};
})(window.KartKit);
