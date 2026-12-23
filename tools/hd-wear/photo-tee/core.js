// 사진 한 장을 티셔츠 코스튬으로 바꾸는 계산. 화면(page.html)과 게임 도구(photo3.py)가 이 파일을 함께 쓴다.
// DOM을 쓰지 않는다. 그림은 {w,h,d} 꼴이고 d는 RGBA 바이트다.
(function(root){
'use strict';
// 무늬판: 가로 48칸, 세로 54칸. 한 칸이 게임 도트 하나다. 가로 가운데가 가슴 한가운데, 세로 0이 어깨 높이.
const GW=48,GH=54,ZONE={body:1,left:2,right:3,collar:4,cuff:5,hem:6};
const VIEW={top:8,h:36,w:34};                                          // 머리와 소매에 가리지 않는 가슴
const hex=c=>'#'+c.map(v=>Math.max(0,Math.min(255,Math.round(v))).toString(16).padStart(2,'0')).join('');
const rgb=h=>[1,3,5].map(i=>parseInt(h.slice(i,i+2),16));
const lin=v=>{v/=255;return v<=.04045?v/12.92:((v+.055)/1.055)**2.4};
const LIN=Float32Array.from({length:256},(_,i)=>lin(i));
function lab(r,g,b){
  r=LIN[r|0];g=LIN[g|0];b=LIN[b|0];
  const f=t=>t>.008856?Math.cbrt(t):7.787*t+16/116;
  const x=f((.4124*r+.3576*g+.1805*b)/.9505),y=f(.2126*r+.7152*g+.0722*b),z=f((.0193*r+.1192*g+.9505*b)/1.089);
  return [116*y-16,500*(x-y),200*(y-z)];
}
const lum=c=>.3*c[0]+.59*c[1]+.11*c[2];
// 두 색의 차이. 주름과 그림자는 밝기만 바꾸므로 밝기 차이는 덜 센다
const gap=(p,q,k=.55)=>Math.hypot((p[0]-q[0])*k,p[1]-q[1],p[2]-q[2]);
const mid=a=>{a=a.slice().sort((x,y)=>x-y);return a[a.length>>1]};

function shrink(im,max=360){
  const s=Math.min(1,max/Math.max(im.w,im.h)),w=Math.max(1,Math.round(im.w*s)),h=Math.max(1,Math.round(im.h*s)),d=new Uint8ClampedArray(w*h*4);
  for(let y=0;y<h;y++)for(let x=0;x<w;x++){
    const x0=Math.floor(x/s),x1=Math.max(x0+1,Math.min(im.w,Math.floor((x+1)/s))),y0=Math.floor(y/s),y1=Math.max(y0+1,Math.min(im.h,Math.floor((y+1)/s)));
    let r=0,g=0,b=0,a=0,n=0;
    for(let j=y0;j<y1;j++)for(let i=x0;i<x1;i++){const k=(j*im.w+i)*4,v=im.d[k+3];r+=im.d[k]*v;g+=im.d[k+1]*v;b+=im.d[k+2]*v;a+=v;n++}
    const o=(y*w+x)*4;if(a){d[o]=r/a;d[o+1]=g/a;d[o+2]=b/a}d[o+3]=a/n;
  }
  return {w,h,d};
}
function labs(im){const o=new Float32Array(im.w*im.h*3);for(let i=0;i<im.w*im.h;i++){const p=lab(im.d[i*4],im.d[i*4+1],im.d[i*4+2]);o.set(p,i*3)}return o}
// 가장 많은 색부터 k개. 비슷한 색은 하나로 센다
function modes(L,list,k=4,near=11){
  const box=new Map();
  for(const i of list){const key=(L[i*3]/6|0)*10000+((L[i*3+1]+128)/7|0)*100+((L[i*3+2]+128)/7|0);let b=box.get(key);if(!b)box.set(key,b=[0,0,0,0]);b[0]++;b[1]+=L[i*3];b[2]+=L[i*3+1];b[3]+=L[i*3+2]}
  const all=[...box.values()].sort((a,b)=>b[0]-a[0]).slice(0,80).map(b=>({n:b[0],c:[b[1]/b[0],b[2]/b[0],b[3]/b[0]]})),out=[];
  for(const b of all){const m=out.find(o=>gap(o.c,b.c)<near);if(m)m.n+=b.n;else if(out.length<k*3)out.push(b)}
  return out.sort((a,b)=>b.n-a.n).slice(0,k);
}
function parts(on,w,h){
  const z=new Int32Array(w*h),box=[null],q=new Int32Array(w*h);let n=0;
  for(let s=0;s<w*h;s++)if(on[s]&&!z[s]){
    let a=0,b=0,m=0,x0=w,x1=0,y0=h,y1=0;q[b++]=s;z[s]=++n;
    while(a<b){const i=q[a++],x=i%w,y=i/w|0;m++;x0=Math.min(x0,x);x1=Math.max(x1,x);y0=Math.min(y0,y);y1=Math.max(y1,y);
      if(x&&on[i-1]&&!z[i-1])z[q[b++]=i-1]=n;if(x<w-1&&on[i+1]&&!z[i+1])z[q[b++]=i+1]=n;if(y&&on[i-w]&&!z[i-w])z[q[b++]=i-w]=n;if(y<h-1&&on[i+w]&&!z[i+w])z[q[b++]=i+w]=n}
    box.push({n:m,x0,x1,y0,y1});
  }
  return {z,box};
}
// 배경을 빼고 옷만 남긴다. 테두리 색에서 이어진 곳을 배경으로 본다
function cut(im,L){
  const {w,h}=im,N=w*h;let clear=0;for(let i=0;i<N;i++)if(im.d[i*4+3]<100)clear++;
  if(clear>N*.03){const on=new Uint8Array(N);for(let i=0;i<N;i++)on[i]=im.d[i*4+3]>=100?1:0;return biggest(on,w,h)}
  const rim=[];for(let x=0;x<w;x++)for(let y=0;y<Math.max(2,h*.03);y++)rim.push(y*w+x,(h-1-y)*w+x);for(let y=0;y<h;y++)for(let x=0;x<Math.max(2,w*.03);x++)rim.push(y*w+x,y*w+w-1-x);
  const bg=modes(L,rim,3,8).filter((m,i)=>!i||m.n>rim.length*.12);
  // 나무 바닥이나 이불처럼 배경이 고르지 않으면 색의 짜임으로 가른다
  const calm=modes(L,rim,3,8).slice(0,2);if(rim.filter(i=>calm.some(b=>gap(b.c,[L[i*3],L[i*3+1],L[i*3+2]],.9)<4)).length<rim.length*.9){const m=sorted(L,w,h);if(m)return m}
  // 좁은 기준부터 넓혀 간다. 흰 배경 위의 흰 티처럼 색 차이가 작은 옷도 통째로 남는다
  const tries=[];let first=-1;
  for(const T of [1.6,2.4,3.4,4.8,6.5,9,13]){
    const back=new Uint8Array(N),q=[];const is=i=>{const p=[L[i*3],L[i*3+1],L[i*3+2]];return bg.some(b=>gap(b.c,p,.9)<T)};
    for(const i of rim)if(!back[i]&&is(i)){back[i]=1;q.push(i)}
    while(q.length){const i=q.pop(),x=i%w;for(const j of [x?i-1:-1,x<w-1?i+1:-1,i-w,i+w])if(j>=0&&j<N&&!back[j]&&is(j)){back[j]=1;q.push(j)}}
    const m=biggest(back.map(v=>1-v),w,h),a=m.n/N;let touch=0;for(let x=0;x<w;x++)touch+=m.on[x]+m.on[(h-1)*w+x];for(let y=0;y<h;y++)touch+=m.on[y*w]+m.on[y*w+w-1];
    m.good=a>.08&&a<.92&&touch<(w+h)*2*.06&&m.x1-m.x0>w*.25&&m.y1-m.y0>h*.25&&m.n>(m.x1-m.x0)*(m.y1-m.y0)*.42;tries.push(m);if(m.good&&first<0)first=tries.length-1;
  }
  if(first>=0){let k=first;while(k+1<tries.length&&tries[k+1].good&&tries[k+1].n>tries[first].n*.93)k++;return Object.assign(tries[k],{sure:true})}      // 그림자만 더 걷히는 동안은 기준을 넓힌다
  const some=tries.filter(m=>m.n>N*.1&&m.n<N*.88);
  return some.length?Object.assign(some[some.length-1],{sure:false}):{on:new Uint8Array(N).fill(1),n:N,x0:Math.round(w*.08),x1:Math.round(w*.92),y0:Math.round(h*.08),y1:Math.round(h*.92),sure:false,none:true};
}
// 사진 가장자리에 많은 색은 배경, 가운데에 많은 색은 옷으로 보고 몇 번 되풀이해 가른다
function sorted(L,w,h){
  const N=w*h,bin=new Int32Array(N),Z=16*34*34;for(let i=0;i<N;i++)bin[i]=((L[i*3]/7|0)*34+Math.max(0,Math.min(33,(L[i*3+1]+100)/6|0)))*34+Math.max(0,Math.min(33,(L[i*3+2]+100)/6|0));
  const pad=Math.round(Math.min(w,h)*.05),edge=i=>{const x=i%w,y=i/w|0;return x<pad||y<pad||x>=w-pad||y>=h-pad};
  let on=new Uint8Array(N);for(let i=0;i<N;i++){const x=i%w/w,y=(i/w|0)/h;on[i]=x>.33&&x<.67&&y>.28&&y<.74?1:edge(i)?0:2}
  const soft=H=>{for(const d of [1,34,34*34]){const o=H.slice();for(let i=d;i<Z-d;i++)H[i]=(o[i]*2+o[i-d]+o[i+d])/4}return H},blur=(a,r)=>{const o=new Float32Array(N);for(let y=0;y<h;y++){let t=0;for(let x=-r;x<w;x++){if(x+r<w)t+=a[y*w+x+r];if(x-r-1>=0)t-=a[y*w+x-r-1];if(x>=0)o[y*w+x]=t/(2*r+1)}}const q=new Float32Array(N);for(let x=0;x<w;x++){let t=0;for(let y=-r;y<h;y++){if(y+r<h)t+=o[(y+r)*w+x];if(y-r-1>=0)t-=o[(y-r-1)*w+x];if(y>=0)q[y*w+x]=t/(2*r+1)}}return q};
  let got=null;
  for(let t=0;t<7;t++){
    const F=new Float32Array(Z),B=new Float32Array(Z);let f=0,b=0;for(let i=0;i<N;i++){if(on[i]===1){F[bin[i]]++;f++}else if(on[i]===0){const k=edge(i)?2:1;B[bin[i]]+=k;b+=k}}if(!f||!b)return null;soft(F);soft(B);
    const o=new Float32Array(N);for(let i=0;i<N;i++){const x=i%w/w-.5,y=(i/w|0)/h-.5;o[i]=Math.max(-3,Math.min(3,Math.log((F[bin[i]]/f+2e-5)/(B[bin[i]]/b+2e-5))))+.5-3*(x*x+y*y)}
    const s=blur(o,2);const m=new Uint8Array(N);for(let i=0;i<N;i++)m[i]=s[i]>0&&!(edge(i)&&s[i]<1.5)?1:0;
    const thin=blur(m,2),core=new Uint8Array(N);for(let i=0;i<N;i++)core[i]=thin[i]>.96?1:0;                                 // 가는 다리로 이어진 바닥 무늬를 끊는다
    got=biggest(core,w,h);const wide=blur(got.on,3);for(let i=0;i<N;i++)got.on[i]=wide[i]>.02&&m[i]?1:0;got=biggest(got.on,w,h);on=got.on.slice();
  }
  const a=got.n/N,W=got.x1-got.x0,H=got.y1-got.y0;return a>.08&&a<.85&&W>w*.25&&H>h*.25?Object.assign(got,{sure:got.n>W*H*.42&&a<.75}):null;
}
function biggest(on,w,h){
  const {z,box}=parts(on,w,h);let k=0;for(let i=1;i<box.length;i++)if(!k||box[i].n>box[k].n)k=i;
  const o=new Uint8Array(w*h);if(k)for(let i=0;i<w*h;i++)o[i]=z[i]===k?1:0;
  // 옷 안쪽의 구멍(배경과 색이 같은 무늬)을 메운다
  const hole=parts(o.map(v=>1-v),w,h);for(let i=0;i<w*h;i++){const b=hole.z[i]&&hole.box[hole.z[i]];if(b&&b.x0>0&&b.y0>0&&b.x1<w-1&&b.y1<h-1)o[i]=1}
  return {on:o,...(box[k]||{n:0,x0:0,x1:w-1,y0:0,y1:h-1})};
}
// 몸판의 네모: 소매를 빼고 어깨에서 밑단까지. 0~1 사이의 비율로 돌려준다
function bodyBox(m,w,h){
  if(m.none)return [.22,.12,.78,.92];
  const c0=Math.round((m.x0+m.x1)/2),row=y=>{if(!m.on[y*w+c0])return [-1,-1];let a=c0,b=c0;while(a>m.x0&&m.on[y*w+a-1])a--;while(b<m.x1&&m.on[y*w+b+1])b++;return [a,b]};     // 떨어져 있는 소매는 세지 않는다
  const H=m.y1-m.y0,W=m.x1-m.x0,l=[],r=[];
  for(let y=Math.round(m.y0+H*.6);y<=m.y0+H*.93;y++){const [a,b]=row(y);if(a>=0){l.push(a);r.push(b)}}
  if(l.length<4)return [m.x0+W*.2,m.y0+H*.015,m.x1-W*.2,m.y1].map((v,i)=>v/(i%2?h:w));
  let x0=mid(l),x1=mid(r);
  // 긴팔이 옆에 붙어 있으면 아래쪽 줄도 넓다. 가운데 세로 길이로 다시 잰다
  const col=x=>{let n=0;for(let y=m.y0;y<=m.y1;y++)n+=m.on[y*w+x];return n};
  if(x1-x0>W*.86&&W>H*.95){const top=Math.max(...Array.from({length:Math.round(W*.3)},(_,i)=>col(Math.round(m.x0+W*.35)+i)));for(let x=m.x0;x<m.x0+W/2;x++)if(col(x)>top*.8){x0=x;break}for(let x=m.x1;x>m.x0+W/2;x--)if(col(x)>top*.8){x1=x;break}}
  return [x0/w,(m.y0+H*.015)/h,(x1+1)/w,(m.y1+1)/h].map(v=>Math.max(0,Math.min(1,v)));
}
// 사진 속 흰 옷은 늘 조금 회색으로 찍힌다
const whiten=c=>{const p=lab(...c),t=Math.max(0,Math.min(1,(p[0]-84)/8))*(Math.hypot(p[1],p[2])<6?1:0);return c.map((v,i)=>v+([247,245,250][i]-v)*t)};
const shade=(c,b,tol=.13)=>{const k=c.map((v,i)=>(v+4)/(b[i]+4)),m=(k[0]+k[1]+k[2])/3,q=lab(...b);return m<.97&&(m>.38||Math.hypot(q[1],q[2])>25)&&Math.max(...k)-Math.min(...k)<tol};     // c가 b에 그늘이 진 색인지
const median=(im,list)=>[0,1,2].map(c=>mid(list.map(i=>im.d[i*4+c])));
function colourOf(im,L,list,seed){                                   // 그 색에 가까운 점들의 가운데 값. 그늘진 쪽은 덜 본다
  const near=list.filter(i=>gap([L[i*3],L[i*3+1],L[i*3+2]],seed,.55)<9);if(!near.length)return [200,200,200];
  const l=near.map(i=>L[i*3]).sort((a,b)=>a-b),lo=l[l.length*.35|0];return median(im,near.filter(i=>L[i*3]>=lo));
}
function analyze(photo){
  const im=shrink(photo),L=labs(im),m=cut(im,L);return {im,L,m,box:bodyBox(m,im.w,im.h),sure:!!m.sure};
}
// 옷 색을 읽는다. 사진에서 무늬가 아무리 커도 바탕이 목 아래와 밑단 쪽에 남는다
function colours(A,box){
  const {im,L,m}=A,{w,h}=im,[x0,y0,x1,y1]=[box[0]*w,box[1]*h,box[2]*w,box[3]*h],W=x1-x0,H=y1-y0,inside=[],rim=[];
  for(let y=Math.ceil(y0+H*.14);y<y1-H*.04;y++)for(let x=Math.ceil(x0+W*.05);x<x1-W*.05;x++){const i=y*w+x;if(!m.on[i])continue;inside.push(i);const u=(x-x0)/W,v=(y-y0)/H;if(u<.2||u>.8||v>.8)rim.push(i)}
  if(!inside.length)return {body:'#f6f4fa'};
  const all=modes(L,inside,4),edge=modes(L,rim,3),base=(edge[0]&&all.find(a=>gap(a.c,edge[0].c)<11)||all[0]).c,out={body:hex(colourOf(im,L,inside,base))};
  // 소매: 네모 바깥에 있는 옷
  const arm=[];for(let y=Math.ceil(y0+H*.1);y<y0+H*.5;y++)for(let x=m.x0;x<=m.x1;x++)if((x<x0-W*.05||x>x1+W*.05)&&m.on[y*w+x])arm.push(y*w+x);
  if(m.sure&&arm.length>W*H*.02){const s=modes(L,arm,2)[0];if(gap(s.c,base)>15&&s.n>arm.length*.45)out.sleeve=hex(colourOf(im,L,arm,s.c))}
  // 목깃: 목둘레에서 가장 아래에 있는 가는 띠. 옆으로 매끄럽게 이어져야 하고(글자는 들쭉날쭉하다), 목 안쪽의 그늘은 목깃이 아니다
  if(m.sure){const neck=[],run=Math.max(3,Math.round(H*.02)),main=all.filter(a=>a.n>inside.length*.14||a.c===base),far=i=>main.every(a=>gap([L[i*3],L[i*3+1],L[i*3+2]],a.c,.4)>14);let tried=0,hit=0,jump=0,old=-1;
    for(let x=Math.round(x0+W*.4);x<x0+W*.6;x++){tried++;let y=m.y0;while(y<y0+H*.2&&!m.on[y*w+x])y++;y+=2;let end=-1;for(let q=y;q<m.y0+H*.15;q++)if(far(q*w+x)&&far((q-1)*w+x))end=q;
      if(end<0)continue;let still=0;for(let k=1;k<=run;k++)still+=!far((end+k)*w+x);if(still<run)continue;hit++;if(old>=0)jump+=Math.min(9,Math.abs(end-old));old=end;for(let k=1;k<Math.max(3,H*.03)&&far((end-k)*w+x);k++)neck.push((end-k)*w+x)}
    if(hit>tried*.7&&jump<hit*1.3&&neck.length>hit){const s=modes(L,neck,2)[0],c=colourOf(im,L,neck,s.c);if(s.n>neck.length*.55&&!shade(c,colourOf(im,L,inside,base)))out.collar=hex(c)}}
  out.body=hex(whiten(rgb(out.body)));for(const k of ['sleeve','collar'])if(out[k])out[k]=hex(whiten(rgb(out[k])));
  if(m.sure&&arm.length>W*H*.02){const s=modes(L,arm,1)[0];if(s.n>arm.length*.8)out.arm=out.sleeve||hex(whiten(colourOf(im,L,arm,s.c)))}
  return out;
}
const blank=()=>new Int16Array(GW*GH).fill(-1);
// 무늬를 게임 도트 판으로 옮긴다. o: size 크기(1이 사진 그대로), dx·dy 옮김(도트), thick 굵기(0.2~0.8), n 색 수, full 옷 전체 무늬
function print(photo,A,box,body,o={}){
  const {size=1,dx=0,dy=0,thick=.42,n=6,full=false,sense=15}=o,base=lab(...rgb(body)),im=photo,[bx0,by0,bx1,by1]=[box[0]*im.w,box[1]*im.h,box[2]*im.w,box[3]*im.h],W=bx1-bx0,H=by1-by0,cells=[];
  // 먼저 어디까지가 무늬인지 작은 그림에서 찾는다
  const s=A.im,[x0,y0,x1,y1]=[box[0]*s.w,box[1]*s.h,box[2]*s.w,box[3]*s.h],bw=x1-x0,bh=y1-y0,on=new Uint8Array(s.w*s.h);
  for(let y=Math.ceil(y0);y<y1;y++)for(let x=Math.ceil(x0);x<x1;x++){
    const u=(x-x0)/bw,v=(y-y0)/bh,i=y*s.w+x;if(u<0||v<0||!A.m.on[i])continue;
    if(!full&&(u<.05||u>.95||v>.955||v<.07+.1*Math.max(0,1-((u-.5)/.27)**2)))continue;                 // 목둘레와 가장자리
    if(gap([A.L[i*3],A.L[i*3+1],A.L[i*3+2]],base)>sense)on[i]=1;
  }
  const {z,box:bs}=parts(on,s.w,s.h),keep=bs.map(b=>b&&b.n>bw*bh*.00035);
  if(!full&&!o.sense){                                                  // 바탕색이 어두워지기만 한 작은 조각은 주름이다
    const cs=bs.map(()=>[]);for(let i=0;i<s.w*s.h;i++)if(keep[z[i]])cs[z[i]].push(i);
    cs.forEach((l,i)=>{if(!keep[i])return;const b=bs[i],side=b.x0<x0+bw*.1||b.x1>x1-bw*.1;if(shade(median(s,l),rgb(body))&&(l.length<bw*bh*.03||side&&l.length<bw*bh*.1&&(b.x1-b.x0<bw*.35||l.length<(b.x1-b.x0+1)*(b.y1-b.y0+1)*.35))||side&&l.length<bw*bh*(b.x1-b.x0<bw*.2?.012:.002))keep[i]=false});
  }let px0=1e9,px1=-1,py0=1e9,py1=-1,area=0;
  for(let i=1;i<bs.length;i++)if(keep[i]){const b=bs[i];px0=Math.min(px0,b.x0);px1=Math.max(px1,b.x1+1);py0=Math.min(py0,b.y0);py1=Math.max(py1,b.y1+1);area+=b.n}
  // 옷 곳곳에 고루 퍼져 있으면 전체 무늬다
  let spread=0;for(let j=0;j<6;j++)for(let i=0;i<6;i++){let n=0,t=0;for(let y=Math.ceil(y0+bh*(.16+j*.13));y<y0+bh*(.16+j*.13+.13);y++)for(let x=Math.ceil(x0+bw*(.08+i*.14));x<x0+bw*(.08+i*.14+.14);x++){t++;n+=on[y*s.w+x]||0}if(n>t*.06)spread++}
  if(px1<0)return {pal:[],d:blank(),cover:0};
  const cx=full?.5:((px0+px1)/2-x0)/bw,cy=full?.5:((py0+py1)/2-y0)/bh,tall=(py1-py0)/bw*GW,wide=(px1-px0)/bw*GW,k=GW/W*size*(full?1:Math.min(1,VIEW.h/tall,VIEW.w/wide)),ky=full?GH/H*size:k;
  // 그림이 목둘레나 밑단에 가려지지 않게 보이는 가슴 안으로 옮긴다
  const half=tall*k*W/GW/2,CX=cx*GW+dx,CY=(full?cy*GH:Math.max(VIEW.top+half,Math.min(VIEW.top+VIEW.h+2-half,cy*GH)))+dy,PX=bx0+cx*W,PY=by0+cy*H;
  const sx=s.w/im.w,sy=s.h/im.h,picked=[];
  for(let r=0;r<GH;r++)for(let c=0;c<GW;c++){
    const a0=PX+(c-CX)/k,a1=PX+(c+1-CX)/k,b0=PY+(r-CY)/ky,b1=PY+(r+1-CY)/ky,list=[];let all=0;const Q=7;
    for(let j=0;j<Q;j++)for(let i=0;i<Q;i++){
      const x=a0+(a1-a0)*(i+.5)/Q,y=b0+(b1-b0)*(j+.5)/Q;if(x<bx0||y<by0||x>=bx1||y>=by1)continue;all++;
      const q=((y|0)*im.w+(x|0))*4,e=(Math.min(s.h-1,y*sy|0))*s.w+Math.min(s.w-1,x*sx|0);if(!full&&!near(z,keep,e,s.w,s.h))continue;if(full&&!A.m.on[e])continue;
      const p=lab(im.d[q],im.d[q+1],im.d[q+2]);if(gap(p,base)>sense)list.push([im.d[q],im.d[q+1],im.d[q+2]]);
    }
    if(all>Q&&list.length>all*thick){                                  // 한 칸 안에서 가장 많은 색 쪽을 고른다(섞인 색이 생기지 않는다)
      const m=[0,1,2].map(t=>mid(list.map(v=>v[t])));let best=list[0],bd=1e9;for(const v of list){const d=Math.abs(v[0]-m[0])+Math.abs(v[1]-m[1])+Math.abs(v[2]-m[2]);if(d<bd){bd=d;best=v}}
      picked.push([r*GW+c,best]);
    }
  }
  const {pal,at}=reduce(picked.map(p=>p[1]),n,body),d=blank();picked.forEach((p,i)=>d[p[0]]=at[i]);
  return {pal,d,cover:area/(bw*bh),spread:spread/36,span:[(px1-px0)/bw,(py1-py0)/bh]};
}
function near(z,keep,i,w,h){if(keep[z[i]]&&z[i])return true;const x=i%w,y=i/w|0;return !!(x&&z[i-1]&&keep[z[i-1]]||x<w-1&&z[i+1]&&keep[z[i+1]]||y&&z[i-w]&&keep[z[i-w]]||y<h-1&&z[i+w]&&keep[z[i+w]])}
// 색을 n개로 모은다. 같은 사진이면 늘 같은 결과가 나온다
function reduce(list,n,body){
  if(!list.length)return {pal:[],at:[]};
  const P=list.map(c=>lab(...c)),C=[];let far=0;
  const mean=[0,1,2].map(k=>P.reduce((a,p)=>a+p[k],0)/P.length);let first=0,b=1e9;P.forEach((p,i)=>{const d=gap(p,mean,1);if(d<b){b=d;first=i}});C.push(P[first].slice());
  while(C.length<n){let pick=-1,bd=0;P.forEach((p,i)=>{const d=Math.min(...C.map(c=>gap(p,c,1)));if(d>bd){bd=d;pick=i}});if(bd<9)break;C.push(P[pick].slice())}
  let at=[];
  for(let t=0;t<14;t++){at=P.map(p=>{let k=0,d=1e9;C.forEach((c,i)=>{const e=gap(p,c,1);if(e<d){d=e;k=i}});return k});C.forEach((c,i)=>{const m=P.filter((_,j)=>at[j]===i);if(m.length)[0,1,2].forEach(k=>c[k]=m.reduce((a,p)=>a+p[k],0)/m.length)})}
  // 두 색의 경계가 섞여 생긴 색은 없앤다(도트 그림이 흐려 보인다)
  const all=[...C,lab(...rgb(body))];for(const i of C.map((_,i)=>i).sort((a,b)=>at.filter(v=>v===a).length-at.filter(v=>v===b).length)){
    if(at.filter(a=>a===i).length>at.length*.1||!all[i])continue;let hit=-1,far=10;
    for(let a=0;a<all.length;a++)for(let b=a+1;b<all.length;b++){if(a===i||b===i||!all[a]||!all[b])continue;const u=all[a],v=all[b],n=gap(u,v,1)||1,t=[0,1,2].reduce((x,k)=>x+(C[i][k]-u[k])*(v[k]-u[k]),0)/n/n;if(t<.12||t>.88)continue;const d=gap(C[i],u.map((q,k)=>q+(v[k]-q)*t),1);if(d<far){far=d;hit=t<.5?a:b}}
    if(hit<0)continue;at=at.map(a=>a===i?hit:a);all[i]=null;
  }
  const bare=at.map(a=>a===C.length);at=at.map(a=>a===C.length?-1:a);
  const used=C.map((_,i)=>at.filter(a=>a===i).length),ids=C.map((_,i)=>i).filter(i=>used[i]),pal=ids.map(i=>{                                                     // 그 무리에 실제로 있는 색 하나. 여러 색을 섞으면 탁해진다
    let m=P.map((_,j)=>j).filter(j=>at[j]===i);if(m.length>160){const k=m.length/160;m=Array.from({length:160},(_,q)=>m[q*k|0])}
    let best=m[0],bd=1e9;for(const a of m){let d=0;for(const b of m)d+=Math.min(30,gap(P[a],P[b],1));if(d<bd){bd=d;best=a}}return hex(list[best]);
  });
  return {pal,at:at.map((a,i)=>bare[i]?-1:ids.indexOf(a))};
}
// 가로 줄무늬를 가운데 세로줄에서 읽는다. 게임 도트로 두 칸보다 가는 줄은 줄 수를 줄여 두 칸으로 굵게 한다
function stripes(A,box,base,o={}){
  const {im,L,m}=A,[x0,y0,x1,y1]=[box[0]*im.w,box[1]*im.h,box[2]*im.w,box[3]*im.h],W=x1-x0,H=y1-y0,all=[];
  for(let y=Math.ceil(y0+H*.2);y<y1-H*.05;y++)for(let x=Math.ceil(x0+W*.38);x<x0+W*.62;x++)if(m.on[y*im.w+x])all.push(y*im.w+x);
  const mixed=(c,l)=>l.some(a=>l.some(b=>{if(a===b||a===c||b===c||a.n<c.n||b.n<c.n)return false;const n=gap(a.c,b.c,1)||1,t=[0,1,2].reduce((s,k)=>s+(c.c[k]-a.c[k])*(b.c[k]-a.c[k]),0)/n/n;return t>.15&&t<.85&&gap(c.c,a.c.map((v,k)=>v+(b.c[k]-v)*t),1)<11}));
  let C=modes(L,all,o.n||3).filter(c=>c.n>all.length*.06);C=C.filter(c=>c.n>all.length*.24||!mixed(c,C));if(C.length<2)return null;
  const near=i=>{let k=0,d=1e9;C.forEach((c,j)=>{const e=gap([L[i*3],L[i*3+1],L[i*3+2]],c.c,.8);if(e<d){d=e;k=j}});return k},seen=[];let even=0;
  for(let y=Math.ceil(y0+H*.2);y<y1-H*.05;y++){const n=C.map(()=>0);let t=0;for(let x=Math.ceil(x0+W*.38);x<x0+W*.62;x++)if(m.on[y*im.w+x]){n[near(y*im.w+x)]++;t++}const b=Math.max(...n);if(b>t*.7)even++;seen.push(n.indexOf(b))}
  // 가슴 그림과 헷갈리지 않게, 양옆에서도 색이 여러 번 바뀌어야 한다
  for(const [a,b] of [[.1,.24],[.76,.9]]){let last=-1,n=0;for(let y=Math.ceil(y0+H*.3);y<y1-H*.06;y++){const c=C.map(()=>0);let t=0;for(let x=Math.ceil(x0+W*a);x<x0+W*b;x++)if(m.on[y*im.w+x]){c[near(y*im.w+x)]++;t++}const k=c.indexOf(Math.max(...c));if(t&&c[k]>t*.6&&k!==last){n++;last=k}}if(n<5)return null}
  const runs=[];for(const k of seen){const e=runs[runs.length-1];if(e&&e.k===k)e.n++;else runs.push({k,n:1})}
  if(C.length===2&&(p=>shade(p[0],p[1],.18)||shade(p[1],p[0],.18))(C.map((c,k)=>median(im,all.filter(i=>near(i)===k))))){const n=runs.filter(r=>r.n>2).map(r=>r.n),a=n.reduce((x,y)=>x+y,0)/n.length;if(Math.sqrt(n.reduce((x,y)=>x+(y-a)**2,0)/n.length)>a*.5)return null}   // 천의 윤기나 주름은 간격이 고르지 않다
  const u=H/GH,body=runs.slice(1,-1).filter(r=>r.n>=Math.max(2,u*.35));if(body.length<5||even<seen.length*.62)return null;                       // 색이 바뀌는 얇은 경계는 뺀다
  const joined=[];for(const r of body){const e=joined[joined.length-1];if(e&&e.k===r.k)e.n+=r.n;else joined.push({...r})}if(joined.length<5)return null;
  const thin=mid(joined.map(r=>r.n))/u,f=(o.size||1)*(thin<2?2/thin:1),len=joined.map(r=>Math.max(1,Math.round(r.n/u*f))),d=blank(),lists=C.map((_,k)=>all.filter(i=>near(i)===k)),pal=C.map((c,k)=>hex(whiten(colourOf(im,L,lists[k],c.c))));
  let y=(o.dy||0)%8-8,q=0;while(y<GH){for(let r=0;r<len[q%len.length];r++,y++)if(y>=0&&y<GH)for(let x=0;x<GW;x++)d[y*GW+x]=joined[q%joined.length].k;q++}
  // 바탕색 줄은 비워 둔다. 몸판 색을 바꾸면 그 줄의 색도 함께 바뀐다
  const b=lab(...rgb(base)),e=pal.map(h=>gap(lab(...rgb(h)),b)),i=e.indexOf(Math.min(...e));if(e[i]<16){pal.splice(i,1);for(let q=0;q<d.length;q++)d[q]=d[q]===i?-1:d[q]>i?d[q]-1:d[q]}
  return {pal,d,cover:1,span:[1,1]};
}
// 줄마다 몸판 양옆의 색. 등과 옆모습은 이 색으로 이어진다
const EDGE=[...Array(9).keys()].flatMap(i=>[4+i,GW-5-i]);
function rowsOf(p){const o=[];for(let r=0;r<GH;r++){const c=new Map();for(const x of EDGE){const v=p.d[r*GW+x];c.set(v,(c.get(v)||0)+1)}o.push([...c].sort((a,b)=>b[1]-a[1])[0])}
  for(let r=1;r<GH;){let e=r;while(e<GH&&o[e][0]===o[r][0])e++;if(e<GH&&e-r<=6&&o[r-1][0]===o[e][0]&&o.slice(r,e).some(v=>v[1]<EDGE.length))for(let q=r;q<e;q++)o[q]=o[r-1];r=e}      // 띠 위의 글자가 옆까지 온 줄
  return o.map(v=>v[0])}
// 빛 때문에 둘로 갈린 같은 색을 합친다(색 띠에서만 쓴다)
function calm(p,body){
  const n=p.pal.map((_,i)=>p.d.reduce((a,v)=>a+(v===i),0)),to=p.pal.map((_,i)=>i),same=(a,b)=>{const x=rgb(a),y=rgb(b),r=(lum(x)+4)/(lum(y)+4);return r>.72&&r<1.39&&(shade(x,y,.11)||shade(y,x,.11))};
  [...to].sort((a,b)=>n[a]-n[b]).forEach(i=>{if(same(p.pal[i],body)&&n[i]<GW*GH*.1){to[i]=-1;return}const j=to.filter((v,k)=>v===k&&k!==i&&n[k]>=n[i]&&same(p.pal[i],p.pal[k])).sort((a,b)=>n[b]-n[a])[0];if(j!==undefined)to[i]=j});
  const go=i=>{while(i>=0&&to[i]!==i)i=to[i];return i},ids=[...new Set(to.map((_,i)=>go(i)))].filter(i=>i>=0),d=p.d.map(v=>v<0?-1:ids.indexOf(go(v)));for(let r=GH-2;r<GH;r++)for(let c=0;c<GW;c++)d[r*GW+c]=d[(GH-3)*GW+c];
  return {...p,pal:ids.map(i=>p.pal[i]),d};
}
// 가슴이나 밑동을 가로지르는 넓은 색 띠인지
function blocks(p){
  if(!p.pal.length)return false;let even=0,rows=0;for(let r=5;r<GH-2;r++){const c=new Map();for(const x of EDGE){const v=p.d[r*GW+x];c.set(v,(c.get(v)||0)+1)}rows++;if(Math.max(...c.values())>=EDGE.length*.72)even++}
  const o=rowsOf(p).slice(5,GH-2),own=o.filter(v=>v>=0).length;let flips=0;for(let i=1;i<o.length;i++)flips+=o[i]!==o[i-1];return even>rows*.8&&own>=4&&own<=o.length*.92&&flips<=8;
}
// 사진 한 장 → 코스튬 설계(design)
const MODES=['none','chest','band','stripe','full'];
function design(photo,o={}){
  const A=o.A||analyze(photo),box=o.box||A.box,read=colours(A,box),arm=read.arm;delete read.arm;const base=o.base||read.body,c={...read,...(o.base?{body:hex(whiten(rgb(o.base)))}:{}),...o.colours},empty={pal:[],d:blank()},whole=()=>print(photo,A,box,base,{...o.print,full:true});
  let mode=o.mode,p=empty;
  if(!mode){
    if(p=stripes(A,box,base,o.print))mode='stripe';
    else{p=print(photo,A,box,base,{...o.print});mode=p.pal.length&&p.cover>.004?'chest':'none';if(mode==='none')p=empty;
      if(p.spread>.9){mode='full';p=whole()}else if(p.span&&p.span[0]>.8){const f=calm(whole(),base);if(blocks(f)){mode='band';p=f}else if(p.span[1]>.72&&p.cover>.18){mode='full';p=whole()}}}
  }else if(mode==='chest')p=print(photo,A,box,base,{...o.print});else if(mode==='stripe'){p=stripes(A,box,base,o.print)||calm(whole(),base)}else if(mode==='band')p=calm(whole(),base);else if(mode!=='none')p=whole();
  const band={band:1,stripe:1,full:2}[mode]||0;if(band===1&&!c.sleeve&&arm&&!(o.colours&&'sleeve' in o.colours))c.sleeve=arm;
  return {A,box,mode,design:{base:'tee',body:c.body,sleeve:c.sleeve||null,collar:c.collar||null,cuff:c.cuff||null,hem:c.hem||null,front:p.pal.length?{pal:p.pal,d:p.d}:null,back:null,band}};
}
// ---- 물들이기 ----
const mix=(a,b,t)=>a.map((v,i)=>v+(b[i]-v)*t);
// 옷본의 여덟 단계(0 외곽선 … 7 밝은 면)에 맞춘 색. 흰 티 원본의 단계별 색을 그대로 비율로 쓴다
function ramp(h,tones){
  const c=rgb(h),base=tones[tones.length-2],L=lum(base),y=lum(c)/255;
  const tint=t=>{
    const r=lum(t)/L;
    if(r<.45){const k=mix(mix([26,18,34],c,.16),mix(c,[14,10,20],.72),Math.min(1,Math.max(0,(.42-y)/.3)));return mix(k,c,Math.max(0,r-.17)*.5)}   // 외곽선: 그 색을 아주 어둡게
    if(r>=1.01)return mix(c,[255,255,255],y>.8?.35:.13);
    if(t===base)return c;
    const f=t.map((v,i)=>v/base[i]),deep=y<.25?1.5:1.12;return c.map((v,i)=>v*f[i]**deep);
  };
  return tones.map(t=>tint(t).map(v=>Math.max(0,Math.min(255,Math.round(v)))));
}
function painter(d,T){
  const R={};for(const k of ['body','sleeve','collar','cuff','hem'])R[k]=ramp(d[k]||(k==='cuff'?d.sleeve:null)||d.body,T.tones);
  const zone=[null,R.body,R.sleeve,R.sleeve,R.collar,R.cuff,R.hem],face={};
  for(const s of ['front','back'])if(d[s])face[s]={d:d[s].d,pal:d[s].pal.map(h=>ramp(h,T.tones))};
  const src=face.front,rows=d.band===1&&src?rowsOf(src):null,all=d.band===2&&src;
  const cell=(f,u,v)=>{const x=Math.floor(u)+GW/2,y=Math.floor(v);return x<0||y<0||x>=GW||y>=GH?-1:f.d[y*GW+x]};
  const turn=u=>{u=((Math.floor(u)+20)%80+80)%80;return (u<40?u:79-u)-20};   // 무늬판 바깥은 거울처럼 이어 붙인다
  return function(code,frame,x,y){                                       // code: 단계 + 구역*16
    const tone=code&15,z=code>>4,own=zone[z]||R.body;
    if(tone<T.ink)return own[tone];                                      // 외곽선과 깊은 주름은 무늬가 가리지 않는다
    if(all&&(z===1||z===6&&!d.hem||z===4&&!d.collar||(z===2||z===3)&&!d.sleeve||z===5&&!d.cuff&&!d.sleeve)){
      const e=frame.edge,v=Math.max(3,Math.min(GH-4,Math.floor(frame.v[0]*x+frame.v[1]*y+frame.v[2]))),u=e?(x-e.front)/e.f*.55+18:frame.u[0]*x+frame.u[1]*y+frame.u[2];
      if(!(frame.side==='back'&&face.back)){const k=cell(src,turn(u),v);return k>=0?src.pal[k][tone]:own[tone]}
    }
    if(z===1||z===6&&!d.hem||z===4&&!d.collar&&d.band){
      const u=frame.u[0]*x+frame.u[1]*y+frame.u[2],v=frame.v[0]*x+frame.v[1]*y+frame.v[2];let k=-1,f=src;
      if(frame.side==='front'){if(src)k=cell(src,rows?Math.max(-20,Math.min(19,u)):u,v)}
      else if(frame.side==='back'){f=face.back;if(f)k=cell(f,u,v);else if(rows){f=src;k=rows[Math.max(0,Math.min(GH-1,Math.floor(v)))]}}
      else if(rows){k=rows[Math.max(0,Math.min(GH-1,Math.floor(v)))]}
      else if(frame.edge){const e=frame.edge,a=(x-e.front)/e.f,b=(x-e.back)/e.f;                          // 옆모습에서 살짝 보이는 앞무늬와 등무늬
        if(src&&a*e.dir<=0&&a*e.dir>-22)k=cell(src,a-(e.dir>0?.01:0),v);else if(face.back&&b*e.dir>=0&&b*e.dir<22){f=face.back;k=cell(f,b,v)}}
      if(k>=0)return f.pal[k][tone];
    }
    if(rows&&(z===2||z===3||z===5&&!d.cuff)&&!d.sleeve){const s=frame.s[z===5?(frame.side==='side'?0:x<frame.cx?0:1):z-2],h=Math.floor(s[0]*x+s[1]*y+s[2]),k=rows[Math.max(0,Math.min(GH-1,h))];if(k>=0)return src.pal[k][tone]}
    return own[tone];
  };
}
// 한 장면을 칠한다. codes는 {x,y,w,h,d}, 255는 빈 곳. out은 RGBA, 너비 W, 장면의 왼쪽 위 (ox,oy)
function paint(T,name,d,out,W,ox=0,oy=0,ink=painter(d,T)){
  // T.px가 있으면 받은 그림 크기의 판이다. 무늬 좌표는 언제나 256칸 도트로 센다
  const f=T.frames[name],X=T.px?x=>(x+.5-256)/T.px+127.5:x=>x,Y=T.px?y=>(y+.5-484)/T.px+239.5:y=>y;for(let j=0;j<f.h;j++)for(let i=0;i<f.w;i++){const c=f.d[j*f.w+i];if(c===255)continue;const p=ink(c,f,X(f.x+i),Y(f.y+j)),o=((oy+f.y+j)*W+ox+f.x+i)*4;out[o]=p[0];out[o+1]=p[1];out[o+2]=p[2];out[o+3]=255}
}
// ---- 저장 ----
const B64='ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789-_';
function pack(d){let s='',i=0;while(i<d.length){let n=1;while(i+n<d.length&&d[i+n]===d[i]&&n<64)n++;s+=B64[d[i]+1]+B64[n-1];i+=n}return s}
function open(s){const d=blank();let k=0;for(let i=0;i+1<s.length;i+=2){const v=B64.indexOf(s[i])-1,n=B64.indexOf(s[i+1])+1;for(let j=0;j<n&&k<d.length;j++)d[k++]=v}return d}
const sum=s=>{let h=2166136261;for(let i=0;i<s.length;i++){h^=s.charCodeAt(i);h=Math.imul(h,16777619)}return (h>>>0).toString(36)};
const KEYS=['body','sleeve','collar','cuff','hem'];
function encode(d,name=''){
  const f=p=>p?p.pal.map(h=>h.slice(1)).join('')+'.'+pack(p.d):'',s=['티1',encodeURIComponent(name),KEYS.map(k=>d[k]?d[k].slice(1):'').join('.'),d.band|0,f(d.front),f(d.back)].join('|');return s+'|'+sum(s);
}
function decode(text){
  const m=String(text).replace(/\s+/g,'').match(/티1\|[^|]*\|[^|]*\|[012]\|[^|]*\|[^|]*\|[0-9a-z]+/);if(!m)throw new Error('옷 코드가 아니에요');
  const i=m[0].lastIndexOf('|'),s=m[0].slice(0,i);if(sum(s)!==m[0].slice(i+1))throw new Error('옷 코드가 중간에 잘렸거나 바뀌었어요');
  const q=s.split('|'),c=q[2].split('.'),f=t=>{if(!t)return null;const [p,d]=t.split('.');return {pal:p.match(/.{6}/g).map(h=>'#'+h),d:open(d)}},o={base:'tee'};KEYS.forEach((k,i)=>o[k]=c[i]?'#'+c[i]:null);o.band=+q[3];o.front=f(q[4]);o.back=f(q[5]);return {name:decodeURIComponent(q[1]),design:o};
}
// 옷본 풀기: 이어진 같은 값을 (값, 길이) 두 바이트로 접어 base64로 담았다
function unfold(b,size){const raw=typeof Buffer!=='undefined'?Buffer.from(b,'base64'):Uint8Array.from(atob(b),c=>c.charCodeAt(0)),o=new Uint8Array(size);let k=0;for(let i=0;i<raw.length;i+=2)for(let j=0;j<raw[i+1];j++)o[k++]=raw[i];return o}
function load(T){for(const f of Object.values(T.frames)){if(typeof f.d==='string')f.d=unfold(f.d,f.w*f.h);if(typeof f.top==='string')f.top=unfold(f.top,f.w*f.h)}return T}
const api={GW,GH,ZONE,hex,rgb,lab,gap,shrink,analyze,colours,print,stripes,blocks,MODES,design,painter,paint,ramp,encode,decode,load,unfold,blank};
if(typeof module!=='undefined'&&module.exports)module.exports=api;else root.TeeCore=api;
})(typeof globalThis!=='undefined'?globalThis:this);
