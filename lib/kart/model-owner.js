// 여관 주인: 모량여관의 코스튬 그림(여덟 방향)에서 부피를 뽑아 둥근 인형으로 빚고, 보는 쪽의 그림을 그대로 입힌다.
// own: 자리마다 그림 폴더 이름. {skin:'light',top:'025-plum-knit',bottom:…,hair:…,back:…}
// draw(g,폴더,조각,방향): 512칸 그림을 g에 그리고, 그렸으면 true. 새 코스튬이 생겨도 그림만 있으면 그대로 입는다.
window.KartOwner=(function(){
'use strict';
const {T,TAU,mix,clamp,smooth}=window.KartShapes,HALF=Math.SQRT1_2;
const POSES=['front','front-right','right','back-right','back','back-left','left','front-left'];
// 그 방향 그림의 오른쪽이 몸에서 가리키는 쪽. x는 왼손 쪽, z는 앞쪽
const SIDE=[[1,0],[HALF,HALF],[0,1],[-HALF,HALF],[-1,0],[-HALF,-HALF],[0,-1],[HALF,-HALF]];
const X0=40,Y0=-6,W=432,H=476,AX=256-X0,CZ=-12; // 512칸에서 쓰는 자리와 몸의 가운데
const row=y=>y-Y0,NECK=row(300),HIP=row(412),PALM=row(398),UNIT=.0054; // 그림 한 칸의 실제 크기(m)
const pad=(w,h)=>Object.assign(document.createElement('canvas'),{width:w,height:h}).getContext('2d',{willReadFrequently:true});
let g=null,q=null;

// ---- 그림 겹치기 ----
// rows: [폴더, 조각, ...[가림 방법, 폴더, 조각]]. 'in'은 그 그림이 있는 곳만, 'out'은 없는 곳만, 'chin'은 턱 위만, 'sleeve'는 팔을 덮은 소매만 남긴다. 'ink'는 먹선을 옅게 한다.
function lay(draw,v,rows,clip){
  g||=pad(W,H);q||=pad(W,H);let any=false;
  const wipe=c=>{c.setTransform(1,0,0,1,0,0);c.globalCompositeOperation='source-over';c.clearRect(0,0,W,H);},put=(folder,part)=>{q.setTransform(1,0,0,1,-X0,-Y0);return !!folder&&draw(q,folder,part,POSES[v]);};
  wipe(g);
  for(const [folder,part,...masks] of rows){
    wipe(q);if(!put(folder,part))continue;any=true;
    for(const [how,other,mask] of masks){if(how==='chin'){q.setTransform(1,0,0,1,0,0);q.clearRect(0,row(296),W,H);continue;}if(how==='ink'){fade();continue;}if(how==='sleeve'){const cloth=q.getImageData(0,0,W,H);wipe(q);if(put(other,mask))sleeve(cloth,q.getImageData(0,0,W,H).data);q.putImageData(cloth,0,0);continue;}q.globalCompositeOperation=how==='in'?'destination-in':'destination-out';put(other,mask);}
    g.drawImage(q.canvas,0,0);
  }
  if(!any)return null;clip?.(g,v);return g.getImageData(0,0,W,H);
}
// 어깨부터 팔을 거의 다 덮은 줄까지가 소매다. 팔 옆으로 부푼 만큼만 남기고 나머지 옷은 지운다.
function sleeve(cloth,arm){
  const c=cloth.data;let on=true,seen=false;
  for(let y=0;y<H;y++){const side=[[W,-1,0,0],[W,-1,0,0]];for(let x=0;x<W;x++){const i=(y*W+x)*4;if(arm[i+3]<=120)continue;const s=side[x<AX?0:1];if(x<s[0])s[0]=x;if(x>s[1])s[1]=x;s[2]++;if(c[i+3]>120)s[3]++;}
    const all=side[0][2]+side[1][2],worn=side[0][3]+side[1][3];if(all){seen=true;if(worn<all*.6)on=false;}
    const both=side[0][2]&&side[1][2]&&side[1][0]-side[0][1]>6; // 앞뒤에서는 양팔이 나뉘어 보인다
    for(let x=0;x<W;x++){const keep=on&&seen&&(both?x>=side[0][0]-16&&x<=side[0][1]+2||x>=side[1][0]-2&&x<=side[1][1]+16:all>0&&x>=Math.min(side[0][0],side[1][0])-12&&x<=Math.max(side[0][1],side[1][1])+12);if(!keep)c[(y*W+x)*4+3]=0;}}
}
// 둘레의 밝은 색을 섞어 먹선만 옅게 한다.
function fade(){
  const p=q.getImageData(0,0,W,H),d=p.data,box=frame(d);if(!box)return;const src=new Uint8ClampedArray(d);
  for(let y=box[1];y<=box[3];y++)for(let x=box[0];x<=box[2];x++){const i=(y*W+x)*4;if(!d[i+3]||src[i]+src[i+1]*2+src[i+2]>=400)continue;let r=0,gr=0,b=0,n=0;
    for(let v=Math.max(0,y-4);v<=Math.min(H-1,y+4);v++)for(let u=Math.max(0,x-4);u<=Math.min(W-1,x+4);u++){const j=(v*W+u)*4;if(src[j+3]>120&&src[j]+src[j+1]*2+src[j+2]>=400){r+=src[j];gr+=src[j+1];b+=src[j+2];n++;}}
    if(n){d[i]=mix(src[i],r/n,.62);d[i+1]=mix(src[i+1],gr/n,.62);d[i+2]=mix(src[i+2],b/n,.62);}}
  q.putImageData(p,0,0);
}
// ---- 그림 다듬기: 부스러기를 버리고, 줄마다 좌우 끝을 재고, 먹선과 빈틈을 가까운 안쪽 색으로 채운다 ----
// 쓰는 칸은 그림이 있는 네모 안뿐이라, 큰 판은 한 번만 만들어 두고 돌려쓴다.
const CELLS=W*H,DEEP=new Uint8Array(CELLS),INNER=new Uint8Array(CELLS),MARK=new Uint8Array(CELLS),SURE=new Uint8Array(CELLS),FROM=new Int32Array(CELLS),BEST=new Int32Array(CELLS),STACK=new Int32Array(CELLS);
// 그림이 있는 네모
function frame(d){const o=new Uint32Array(d.buffer,d.byteOffset,CELLS);let x0=W,x1=-1,y0=-1,y1=-1;for(let y=0;y<H;y++){let a=y*W;const e=a+W;while(a<e&&!(o[a]>>>25))a++;if(a===e)continue;let b=e-1;while(!(o[b]>>>25))b--;if(y0<0)y0=y;y1=y;x0=Math.min(x0,a-y*W);x1=Math.max(x1,b-y*W);}return y0<0?null:[x0,y0,x1,y1];}
// 그림 밖까지의 거리(3배)
function depth(d,deep,[x0,y0,x1,y1]){
  for(let y=y0;y<=y1;y++)for(let i=y*W+x0,e=y*W+x1;i<=e;i++)deep[i]=d[i*4+3]>120?120:0;
  for(let y=y0+1;y<=y1;y++)for(let i=y*W+x0+1,e=y*W+x1;i<e;i++)if(deep[i]){const u=i-W,m=Math.min(deep[i-1],deep[u])+3,k=Math.min(deep[u-1],deep[u+1])+4,v=m<k?m:k;if(v<deep[i])deep[i]=v;}
  for(let y=y1-1;y>=y0;y--)for(let i=y*W+x1-1,e=y*W+x0;i>e;i--)if(deep[i]){const u=i+W,m=Math.min(deep[i+1],deep[u])+3,k=Math.min(deep[u-1],deep[u+1])+4,v=m<k?m:k;if(v<deep[i])deep[i]=v;}
  return deep;
}
// shape를 주면 모양은 그 그림에서 재고, 색만 img에서 가져온다. far는 색을 얼마나 먼 곳에서 가져왔는지(거리의 제곱)
// seam을 주면 팔을 떼어 낸 자리에 남은 굵은 먹 자국도 버린다. soft는 채운 자리를 뭉개는 폭
function tidy(img,{ink=6,even=2,shape=null,far=false,seam=false,soft=5,bare=null}={}){
  if(!img)return null;const d=img.data,A=frame(d),B=shape?frame(shape.data):A;if(!A||!B)return null;
  const box=[Math.max(1,Math.min(A[0],B[0])-14),Math.max(1,Math.min(A[1],B[1])-10),Math.min(W-2,Math.max(A[2],B[2])+14),Math.min(H-2,Math.max(A[3],B[3])+10)],[x0,a,x1,b]=box;
  const inner=depth(d,INNER,box),deep=shape?depth(shape.data,DEEP,box):inner,L=new Float32Array(H).fill(-1),R=new Float32Array(H).fill(-1);
  for(let y=a;y<=b;y++){const i=y*W;MARK.fill(0,i+x0,i+x1+1);FROM.fill(-1,i+x0,i+x1+1);BEST.fill(1e9,i+x0,i+x1+1);}
  // 두께가 있는 덩어리만 남긴다.
  const size=[0],stack=STACK;let kind=0,most=0;
  for(let y=a+1;y<b;y++)for(let i=y*W+x0+1,e=y*W+x1;i<e;i++)if(deep[i]>7&&!MARK[i]&&kind<250){kind++;let top=0,c=0;stack[top++]=i;MARK[i]=kind;while(top){const j=stack[--top];c++;if(deep[j-1]>7&&!MARK[j-1]){MARK[j-1]=kind;stack[top++]=j-1;}if(deep[j+1]>7&&!MARK[j+1]){MARK[j+1]=kind;stack[top++]=j+1;}if(deep[j-W]>7&&!MARK[j-W]){MARK[j-W]=kind;stack[top++]=j-W;}if(deep[j+W]>7&&!MARK[j+W]){MARK[j+W]=kind;stack[top++]=j+W;}}size.push(c);most=Math.max(most,c);}
  if(!most)return null;const kept=size.map(c=>c>most*.12);kept[0]=false;let y0=H,y1=0;
  for(let y=a;y<=b;y++)for(let x=x0;x<=x1;x++)if(kept[MARK[y*W+x]]){if(L[y]<0)L[y]=x-2.3;R[y]=x+2.3;if(y<y0)y0=y;y1=y;}
  for(const need of [ink*3,9,0]){let c=0;for(let y=a;y<=b;y++)for(let i=y*W+x0,e=y*W+x1;i<=e;i++)if(kept[MARK[i]]&&inner[i]>need){FROM[i]=i;BEST[i]=0;c++;}if(c>most*.12)break;}
  // 줄마다 가운데 밝기를 재서, 가장자리 가까이에서 유난히 어두운 점은 먹선으로 본다. 줄 전체가 어두운 밑단이나 검은 옷은 그대로 둔다.
  if(seam)for(let y=a;y<=b;y++){const tone=[];for(let i=y*W+x0,e=y*W+x1;i<=e;i++)if(FROM[i]>=0)tone.push(d[i*4]+d[i*4+1]*2+d[i*4+2]);if(tone.length<12)continue;tone.sort((m,n)=>m-n);const low=tone[tone.length>>1]*.66;
    for(let i=y*W+x0,e=y*W+x1;i<=e;i++)if(FROM[i]>=0&&inner[i]<54&&d[i*4]+d[i*4+1]*2+d[i*4+2]<low){FROM[i]=-1;BEST[i]=1e9;MARK[i]=255;}}
  for(let y=a;y<=b;y++)for(let i=y*W+x0,e=y*W+x1;i<=e;i++)SURE[i]=FROM[i]>=0?1:0;
  const near=(x,y,i,j)=>{const s=FROM[j];if(s<0)return;const v=(s/W)|0,dx=x-s+v*W,dy=y-v,k=dx*dx+dy*dy;if(k<BEST[i]){BEST[i]=k;FROM[i]=s;}},xa=x0+1,xb=x1-1;
  for(let y=a+1;y<=b;y++){const o=y*W;for(let x=xa;x<=xb;x++){const i=o+x;if(!BEST[i])continue;near(x,y,i,i-1);near(x,y,i,i-W);near(x,y,i,i-W-1);near(x,y,i,i-W+1);}for(let x=xb;x>=xa;x--){const i=o+x;if(BEST[i])near(x,y,i,i+1);}}
  for(let y=b-1;y>=a;y--){const o=y*W;for(let x=xb;x>=xa;x--){const i=o+x;if(!BEST[i])continue;near(x,y,i,i+1);near(x,y,i,i+W);near(x,y,i,i+W+1);near(x,y,i,i+W-1);}for(let x=xa;x<=xb;x++){const i=o+x;if(BEST[i])near(x,y,i,i-1);}}
  const out=new ImageData(W,H),D=out.data,o=new Uint32Array(D.buffer),s=new Uint32Array(d.buffer,d.byteOffset,CELLS);for(let y=a;y<=b;y++)for(let i=y*W+x0,e=y*W+x1;i<=e;i++)if(FROM[i]>=0)o[i]=s[FROM[i]]&0xffffff|(bare&&bare[FROM[i]*4+3]<250?0x80000000:0xff000000);
  // 채운 자리를 두 번 뭉개 결이 튀지 않게 한다
  const r=soft,w=x1-x0+1,hh=b-a+1,line=new Float32Array(Math.max(w,hh)+1),pass=new Float32Array(w*hh);
  for(let turn=0;turn<2;turn++)for(let c=0;c<3;c++){
    for(let y=0;y<hh;y++){const q=((y+a)*W+x0)*4+c;line[0]=0;for(let x=0;x<w;x++)line[x+1]=line[x]+D[q+x*4];for(let x=0;x<w;x++){const m=x>r?x-r:0,n=x+r+1<w?x+r+1:w;pass[y*w+x]=(line[n]-line[m])/(n-m);}}
    for(let x=0;x<w;x++){line[0]=0;for(let y=0;y<hh;y++)line[y+1]=line[y]+pass[y*w+x];for(let y=0;y<hh;y++){const i=(y+a)*W+x+x0;if(SURE[i])continue;const m=y>r?y-r:0,n=y+r+1<hh?y+r+1:hh;D[i*4+c]=(line[n]-line[m])/(n-m);}}}
  // 좌우 끝은 위아래로 고르게 한다
  const calm=row=>{const v=row.slice();for(let y=y0;y<=y1;y++){if(v[y]<0)continue;let sum=0,k=0;for(let d=-3*even;d<=3*even;d++){const p=v[y+d],q=v[y-d];if(p===undefined||q===undefined||p<0||q<0)continue;const g=Math.exp(-d*d/(2*even*even));sum+=p*g;k+=g;}row[y]=sum/k;}};calm(L);calm(R);
  // 버린 먹 자국 자리는 '먼 곳에서 빌린 색'으로 적어 두어 앞뒤 그림에서 다시 가져오게 한다
  if(!far)return {img:out,L,R,y0,y1,far:null};const long=BEST.slice();if(seam)for(let y=a;y<=b;y++)for(let i=y*W+x0,e=y*W+x1;i<=e;i++)if(MARK[i]===255&&long[i]<200)long[i]=200;
  return {img:out,L,R,y0,y1,far:long};
}
const span=V=>[Math.min(...V.filter(Boolean).map(v=>v.y0)),Math.max(...V.filter(Boolean).map(v=>v.y1))];

// ---- 부피: 줄마다 여덟 방향의 폭에 맞는 매끈한 볼록 단면 ----
// 반폭(각) = A + B cos2 + C sin2 + D cos4, 가운데 = (cx, cz)
function sections(V,y0,y1,soft=1.6){
  const n=y1-y0+1,hw=[0,1,2,3].map(()=>new Float32Array(n).fill(NaN)),mid=[0,1,2,3].map(()=>new Float32Array(n).fill(NaN));
  for(let i=0;i<n;i++)for(let k=0;k<4;k++){let c=0,a=0,b=0;for(const [v,s] of [[k,1],[k+4,-1]]){const e=V[v],y=y0+i;if(!e||e.L[y]<0)continue;a+=(e.R[y]-e.L[y]+1)/2;b+=s*((e.R[y]+e.L[y])/2-AX);c++;}if(c){hw[k][i]=a/c;mid[k][i]=b/c;}}
  // 빈 줄은 위아래에서 잇고, 아예 없는 방향은 옆 방향의 평균으로 채운다.
  const whole=list=>{for(const r of list){let last=-1;for(let i=0;i<n;i++)if(!Number.isNaN(r[i])){for(let j=last+1;j<i;j++)r[j]=last<0?r[i]:mix(r[last],r[i],(j-last)/(i-last));last=i;}r.none=last<0;if(last>=0)for(let j=last+1;j<n;j++)r[j]=r[last];}};
  whole(hw);whole(mid);for(let k=0;k<4;k++)if(hw[k].none){const a=hw[(k+1)%4],b=hw[(k+3)%4],c=mid[(k+1)%4],d=mid[(k+3)%4];for(let i=0;i<n;i++){hw[k][i]=Math.sqrt((a[i]**2+b[i]**2)/2);mid[k][i]=(c[i]*(k===3?-1:1)+d[i]*(k===0?-1:1))*HALF;}}
  const raw=[0,1,2,3,4,5].map(()=>new Float32Array(n));
  for(let i=0;i<n;i++){const [a,b,c,d]=hw.map(r=>r[i]),[p,r,s,t]=mid.map(m=>m[i]);raw[0][i]=(a+b+c+d)/4;raw[1][i]=(a-c)/2;raw[2][i]=(b-d)/2;raw[3][i]=(a+c-b-d)/4;raw[4][i]=(p+(r-t)*HALF)/2;raw[5][i]=(s+(r+t)*HALF)/2;}
  const out=raw.map(r=>{const o=new Float32Array(n);for(let i=0;i<n;i++){let sum=0,w=0;for(let j=Math.max(0,i-6);j<=Math.min(n-1,i+6);j++){const k=Math.exp(-(((i-j)/soft)**2)/2);sum+=r[j]*k;w+=k;}o[i]=sum/w;}return o;});
  for(let i=0;i<n;i++){const a=out[0][i],bend=Math.hypot(out[1][i],out[2][i]),most=a*.31,k=bend>most?most/bend:1;out[1][i]*=k;out[2][i]*=k;const room=Math.max(0,a-3*Math.min(bend,most))/15*.9;out[3][i]=clamp(out[3][i],-room,room);}
  return {y0,y1,out};
}
const cut=(S,y)=>{const t=clamp(y-S.y0,0,S.y1-S.y0),i=Math.floor(t),j=Math.min(S.y1-S.y0,i+1),f=t-i;return S.out.map(r=>mix(r[i],r[j],f));};
const half=(c,a)=>c[0]+c[1]*Math.cos(2*a)+c[2]*Math.sin(2*a)+c[3]*Math.cos(4*a);
const point=(c,a,o)=>{const C=Math.cos(a),N=Math.sin(a),h=c[4]*C+c[5]*N+half(c,a),k=-c[4]*N+c[5]*C-2*c[1]*Math.sin(2*a)+2*c[2]*Math.cos(2*a)-4*c[3]*Math.sin(4*a);o[0]=h*C-k*N;o[1]=h*N+k*C;return o;};
// 몸통처럼 팔에 가리는 부위: 앞뒤와 옆에서 부피를 재고, 비스듬한 그림에서는 몸 밖으로 나온 건너편 팔을 걷어 낸다.
// 팔에 가려 그림에 없는 자리는 같은 곳을 본 앞뒤 그림에서 가져온다.
// 여덟 방향의 그림을 한 장씩 만든다
function* each(make){const out=[];for(let v=0;v<POSES.length;v++){out.push(make(v));yield;}return out;}
function* trunk(paint,shape,y0,y1){
  const V=yield* each(v=>v%2?null:tidy(paint(v),{shape:shape(v),far:v%4===2,seam:v%4===2})),S=sections(V,y0,y1),turn=v=>v*Math.PI/4;
  for(const v of [1,3,5,7]){yield;const img=paint(v),form=shape(v);if(!img)continue;for(let y=0;y<H;y++){if(y<y0-1||y>y1+1){img.data.fill(0,y*W*4,(y+1)*W*4);form.data.fill(0,y*W*4,(y+1)*W*4);continue;}const c=cut(S,y),m=AX+c[4]*SIDE[v][0]+c[5]*SIDE[v][1],h=half(c,turn(v))*1.05+2;for(let x=0;x<W;x++)if(Math.abs(x-m)>h)form.data[(y*W+x)*4+3]=img.data[(y*W+x)*4+3]=0;}V[v]=tidy(img,{shape:form,far:true,seam:v===3||v===5});}
  if(V[0]&&V[4])for(const v of [1,2,3,5,6,7]){const e=V[v];if(!e)continue;const o=e.img.data,C=Math.cos(turn(v)),N=Math.sin(turn(v));
    for(let y=e.y0;y<=e.y1;y++){if(e.L[y]<0)continue;const mid=(e.L[y]+e.R[y])/2,h=Math.max(1,(e.R[y]-e.L[y])/2);
      for(let x=Math.max(1,Math.floor(e.L[y])),xe=Math.min(W-2,Math.ceil(e.R[y]));x<=xe;x++){const i=y*W+x,w=smooth(6,40,e.far[i]);if(!w)continue;const t=clamp((x-mid)/h,-1,1),q=Math.sqrt(1-t*t),nx=C*t-N*q,nz=N*t+C*q,f=V[nz>=0?0:4];if(f.L[y]<0)continue;
        const k=(y*W+Math.round((f.L[y]+f.R[y])/2+(nz>=0?nx:-nx)*(f.R[y]-f.L[y])/2))*4;for(let c=0;c<3;c++)o[i*4+c]=mix(o[i*4+c],f.img.data[k+c],w);}}}
  return V;
}
// 겉면을 따라 고르게 줄을 고른다. 정수리처럼 빨리 넓어지는 곳에 줄이 모인다.
function pickRows(S,count){const n=S.y1-S.y0+1,len=[0];for(let i=1;i<n;i++)len.push(len[i-1]+Math.hypot(1,S.out[0][i]-S.out[0][i-1]));const ys=[];let j=0;for(let k=0;k<count;k++){const want=len[n-1]*k/(count-1);while(j<n-2&&len[j+1]<want)j++;ys.push(S.y0+j+clamp((want-len[j])/Math.max(1e-6,len[j+1]-len[j])));}return ys;}
// 그림의 좌우 끝에 겉면의 좌우 끝을 맞춘다. 방향마다 조금씩 어긋나게 그린 것도 이렇게 맞는다.
function fit(V,v,y,s,c){
  const e=V[v]||V[(v+4)%8]||V.find(Boolean),a=v*Math.PI/4,m=c[4]*SIDE[v][0]+c[5]*SIDE[v][1],t=clamp((s-m)/Math.max(1,half(c,a)),-1,1);let r=clamp(Math.round(y),0,H-1);
  if(e.L[r]<0){let k=1;const has=i=>i>=0&&i<H&&e.L[i]>=0;while(k<H&&!has(r-k)&&!has(r+k))k++;r=has(r-k)?r-k:r+k;}
  return (e.L[r]+e.R[r]+1)/2+t*(e.R[r]-e.L[r])/2;
}
// 겉면 그물. put(꼭짓점의 y,x,z,단면,각)로 꼭짓점마다 그림 자리를 적는다.
function shell(S,{rows,seg,origin,top=0,put}){
  const ys=pickRows(S,rows),pos=[],index=[],p=[0,0],w=seg+1,line=[],add=(x,y,z,c,a)=>{pos.push(x*UNIT,(origin-y)*UNIT,(z-CZ)*UNIT);line.push([y,c[4],c[5]]);put(y,x,z,c,a);};
  if(top){ys.unshift(ys[0]-top);rows++;}
  for(const y of ys){const c=cut(S,y);for(let i=0;i<=seg;i++){point(c,i/seg*TAU,p);add(p[0],y,p[1],c,i/seg);}}
  for(let j=0;j<rows-1;j++)for(let i=0;i<seg;i++){const a=j*w+i;index.push(a,a+1,a+w,a+1,a+w+1,a+w);}
  for(const [j,d] of [[0,-1.2],[rows-1,1.2]]){const c=cut(S,ys[j]),k=pos.length/3;add(c[4],ys[j]+d,c[5],c,.25);for(let i=0;i<seg;i++){const a=j*w+i;d<0?index.push(k,a+1,a):index.push(k,a,a+1);}}
  const geo=new T.BufferGeometry();geo.setAttribute('position',new T.Float32BufferAttribute(pos,3));geo.setIndex(index);geo.computeVertexNormals();
  const n=geo.attributes.normal;for(let j=0;j<rows;j++){const a=j*w,b=a+seg,x=n.getX(a)+n.getX(b),y=n.getY(a)+n.getY(b),z=n.getZ(a)+n.getZ(b),l=Math.hypot(x,y,z)||1;for(const i of [a,b])n.setXYZ(i,x/l,y/l,z/l);}
  geo.computeBoundingSphere();return {geo,line};
}
// ---- 재질: 빛은 은은하게만 받아 그림의 색이 그대로 보인다 ----
const LIT=new T.Color(.27,.26,.25),SELF=.74;
const plain=map=>new T.MeshLambertMaterial({map,color:LIT,emissive:'#ffffff',emissiveMap:map,emissiveIntensity:SELF,toneMapped:false});
// 카메라가 여덟 방향 가운데 어디쯤에 있는지(0~8)
function looking(){const eye=new T.Vector3(),back=new T.Matrix4();return (mesh,camera)=>{eye.setFromMatrixPosition(camera.matrixWorld).applyMatrix4(back.copy(mesh.matrixWorld).invert());return (Math.atan2(-eye.x,eye.z)/(Math.PI/4)+8)%8;};}
// 카메라가 있는 쪽과 가장 가까운 두 방향의 그림을 골라 부드럽게 잇는다.
// skin: 머리에만 준다. 정면 표정 한 장을 살이 드러난 자리에 붙여, 어느 쪽에서 보아도 눈, 코, 입이 제자리에 있다. 옆으로 돌수록 보는 쪽으로 조금 끌어온다(lean).
// 이마 가운데와 앞머리는 옆 그림이 늘어나는 곳이라 정면 그림을 쓴다(brow). 그림의 투명도는 살이면 1, 머리카락이면 반이다.
function facing(map,skin){
  const u={art:{value:map},A0:{value:[0,0,0,0]},A1:{value:[0,0,0,0]},B0:{value:[0,0,0,0]},B1:{value:[0,0,0,0]},blend:{value:0}},mat=new T.MeshLambertMaterial({color:LIT,toneMapped:false}),look=looking();
  mat.onBeforeCompile=s=>{Object.assign(s.uniforms,u);
    s.vertexShader='attribute vec4 q0,q1,q2,q3;uniform vec4 A0,A1,B0,B1;varying vec4 spot;\n#define PICK(p,q) (q0.xy*p.x+q0.zw*p.y+q1.xy*p.z+q1.zw*p.w+q2.xy*q.x+q2.zw*q.y+q3.xy*q.z+q3.zw*q.w)\n'+s.vertexShader.replace('#include <begin_vertex>','#include <begin_vertex>\nspot=vec4(PICK(A0,A1),PICK(B0,B1));');
    s.fragmentShader='uniform sampler2D art;uniform float blend;varying vec4 spot;\n'+s.fragmentShader.replace('#include <color_fragment>','vec3 cloth=mix(texture2D(art,spot.xy).rgb,texture2D(art,spot.zw).rgb,blend);diffuseColor.rgb*=cloth;').replace('#include <emissivemap_fragment>','totalEmissiveRadiance+=cloth*'+SELF.toFixed(3)+';');};
  if(skin){const plainly=mat.onBeforeCompile;u.skin={value:skin};u.lean={value:0};mat.customProgramCacheKey=()=>'face';mat.onBeforeCompile=s=>{plainly(s);
    s.vertexShader='attribute vec4 near;attribute vec2 brow;uniform float lean;varying vec4 bang;varying vec3 look;\n'+s.vertexShader.replace('#include <begin_vertex>','#include <begin_vertex>\nbang=vec4(q0.xy,brow);float s=sin(lean),c=cos(lean);look=vec3((near.x*c+near.y*s)*near.w+near.z,q0.y*2.,near.y*c-near.x*s);');
    s.fragmentShader='uniform sampler2D skin;varying vec4 bang;varying vec3 look;\n'+s.fragmentShader.replace(/vec3 cloth=.*?;/,'vec4 worn=mix(texture2D(art,spot.xy),texture2D(art,spot.zw),blend),plain=texture2D(art,bang.xy),mood=texture2D(skin,look.xy);float bare=smoothstep(.55,.75,worn.a),both=smoothstep(.97,1.,min(worn.a,plain.a));worn=mix(worn,plain,max(mix(bang.z,smoothstep(.75,1.,bang.z),bare*(1.-both)),bang.w*both));vec3 cloth=mix(worn.rgb,mood.rgb,mood.a*smoothstep(.5,.64,look.z)*smoothstep(.6,.9,worn.a));');};}
  const LEAN=Math.PI/4*.22,pick=(v,a,b)=>{for(let i=0;i<4;i++)a[i]=b[i]=0;(v<4?a:b)[v%4]=1;};
  return {mat,aim(mesh){mesh.onBeforeRender=(r,s,camera)=>{const k=look(mesh,camera),i=Math.floor(k)%8;pick(i,u.A0.value,u.A1.value);pick((i+1)%8,u.B0.value,u.B1.value);const at=k-i,edge=skin&&(k<2||k>6)?.02:.05;u.blend.value=smooth(.5-edge,.5+edge,at);if(skin)u.lean.value=(k>4?k-8:k)*LEAN;};}};
}
const picture=c=>{const t=new T.CanvasTexture(c.canvas);t.colorSpace=T.SRGBColorSpace;t.anisotropy=8;t.flipY=false;return t;};

// ---- 보는 쪽에 맞춰 그림을 갈아 끼우는 덩어리(머리, 몸통, 가방) ----
function lively(V,{rows,seg,origin,top,y0,y1,shape=V,face,trim}){
  const [a,b]=span(shape);y0??=a;y1??=b;const S=sections(shape,y0,y1),from=Math.max(0,y0-8),h=Math.min(H,y1+9)-from,c=pad(W*4,h*2),tex=[],near=[],brow=[];
  V.forEach((e,v)=>{e=e||V[(8-v)%8]||V[(v+4)%8];if(e)c.putImageData(e.img,v%4*W,(v>>2)*h-from,0,from,W,h);});
  const {geo}=shell(S,{rows,seg,origin,top,put:(y,x,z,k,a)=>{const n=Math.sin(a*TAU);if(face){const l=fit(V,0,y,-1e4,k),e=fit(V,0,y,1e4,k),m=(l+e)/2,h=(e-l)/2,u=fit(V,0,y,x,k);near.push((u-m)/h,n,(m+.5)/W,h/W);{const w=smooth(row(286),row(262),y)*trim(u,y);brow.push(smooth(.84,.95,n)*w,smooth(.7,.85,n)*w);}}for(let v=0;v<8;v++)tex.push((v%4*W+clamp(fit(V,v,y,x*SIDE[v][0]+z*SIDE[v][1],k)+.5,1,W-1))/(W*4),((v>>2)*h+clamp(y-from+.5,1,h-1))/(h*2));}});
  const count=tex.length/16;for(let k=0;k<4;k++){const part=new Float32Array(count*4);for(let i=0;i<count;i++)for(let m=0;m<4;m++)part[i*4+m]=tex[i*16+k*4+m];geo.setAttribute('q'+k,new T.BufferAttribute(part,4));}
  let skin;if(face){skin=picture({canvas:new ImageData(face.slice(from*W*4,(from+h)*W*4),W,h)});geo.setAttribute('near',new T.Float32BufferAttribute(near,4));geo.setAttribute('brow',new T.Float32BufferAttribute(brow,2));}
  const map=picture(c),mid=cut(S,(y0+y1)/2);return {geo,map,skin,mid:[mid[4],mid[5]],...facing(map,skin)};
}
// ---- 휘어지는 덩어리(팔, 무릎): 여러 방향을 둘레 한 장에 펴 바른다 ----
function* bendy(V,{rows,seg,y0,y1,wide=96,round=0}){
  const [a,b]=span(V);y0??=a;y1??=b;const S=sections(V,y0,y1,1.2),h=y1-y0+1,c=pad(wide,h),out=c.createImageData(wide,h),p=[0,0],uv=[];
  for(let i=0;i<round;i++)for(let k=0;k<4;k++)S.out[k][i]*=Math.max(.1,Math.sqrt(1-(1-i/round)**2)); // 어깨 끝을 둥글린다
  for(let j=0;j<h;j++){if(j%16===0)yield;const k=cut(S,y0+j);for(let i=0;i<wide;i++){const t=(i+.5)/wide*TAU;point(k,t,p);let r=0,gr=0,bl=0,sum=0;
    for(let v=0;v<8;v++){const e=V[v];if(!e)continue;const f=Math.max(.02,Math.cos(t)*-Math.sin(v*Math.PI/4)+Math.sin(t)*Math.cos(v*Math.PI/4))**7,x=clamp(Math.floor(fit(V,v,y0+j,p[0]*SIDE[v][0]+p[1]*SIDE[v][1],k)),1,W-2);let y=y0+j;while(y<H&&!e.img.data[(y*W+x)*4+3]&&y<e.y0)y++;while(y>0&&!e.img.data[(y*W+x)*4+3])y--;const q=(y*W+x)*4;r+=e.img.data[q]*f;gr+=e.img.data[q+1]*f;bl+=e.img.data[q+2]*f;sum+=f;}
    const q=(j*wide+i)*4;out.data[q]=r/sum;out.data[q+1]=gr/sum;out.data[q+2]=bl/sum;out.data[q+3]=255;}}
  c.putImageData(out,0,0);
  const {geo,line}=shell(S,{rows,seg,origin:0,put:(y,x,z,k,t)=>uv.push(t,(clamp(y-y0,0,h-1)+.5)/h)});geo.setAttribute('uv',new T.Float32BufferAttribute(uv,2));
  const map=picture(c);map.wrapS=T.RepeatWrapping;const p0=geo.attributes.position,n0=geo.attributes.normal,rest=new Float64Array(line.flatMap(([y,x,z],i)=>[y,p0.getX(i)-x*UNIT,p0.getZ(i)-(z-CZ)*UNIT,n0.getX(i),n0.getY(i),n0.getZ(i)]));
  const at=new T.Vector3(),way=new T.Vector3(),down=new T.Vector3(0,-1,0),turn=new T.Quaternion(),o=new T.Vector3(),mid=new T.Vector3();
  // 쉬고 있는 팔을 어깨 A, 팔꿈치 C, 손 B를 지나는 곡선에 얹는다. 줄 last가 손의 한가운데다.
  const bend=(geo,A,C,B,last)=>{const P=geo.attributes.position,N=geo.attributes.normal;mid.copy(C).multiplyScalar(2).addScaledVector(A,-.5).addScaledVector(B,-.5);let was=NaN;
    for(let i=0,j=0;j<rest.length;i++,j+=6){const y=rest[j]; // 매 장면 도는 곳이라 새 배열을 만들지 않는다
      if(y!==was){was=y;const t=(y-y0)/(last-y0),u=clamp(t),v=1-u;at.set(0,0,0).addScaledVector(A,v*v).addScaledVector(mid,2*u*v).addScaledVector(B,u*u);way.set(0,0,0).addScaledVector(A,-v).addScaledVector(mid,v-u).addScaledVector(B,u).normalize();if(t!==u)at.addScaledVector(way,(y-(t<0?y0:last))*UNIT);turn.setFromUnitVectors(down,way);}
      o.set(rest[j+1],0,rest[j+2]).applyQuaternion(turn).add(at);P.setXYZ(i,o.x,o.y,o.z);o.set(rest[j+3],rest[j+4],rest[j+5]).applyQuaternion(turn);N.setXYZ(i,o.x,o.y,o.z);}
    P.needsUpdate=N.needsUpdate=true;};
  return {map,mat:plain(map),limb(){const own=geo.clone();own.boundingSphere=new T.Sphere(new T.Vector3(0,.4,.2),1.8);return {geo:own,bend:(A,C,B,last)=>bend(own,A,C,B,last)};}};
}
// ---- 머리에서 가늘게 뻗은 것(고리, 땋은 머리)과 머리 장식: 부피로 채우지 않고, 보는 쪽의 그림을 머리에 세운다 ----
// 자리(on)까지의 거리(3배)를 BEST에 적는다
function away(on,[x0,y0,x1,y1]){
  const w=BEST;for(let y=y0;y<=y1;y++)for(let i=y*W+x0,e=y*W+x1;i<=e;i++)w[i]=on(i)?0:9999;
  for(let y=y0+1;y<=y1;y++)for(let i=y*W+x0+1,e=y*W+x1;i<e;i++)if(w[i]){const u=i-W;w[i]=Math.min(w[i],w[i-1]+3,w[u]+3,w[u-1]+4,w[u+1]+4);}
  for(let y=y1-1;y>=y0;y--)for(let i=y*W+x1-1,e=y*W+x0;i>e;i--)if(w[i]){const u=i+W;w[i]=Math.min(w[i],w[i+1]+3,w[u]+3,w[u-1]+4,w[u+1]+4);}
  return w;
}
const NONE=new Uint8Array(CELLS*4),THIN=14,REACH=8,LEAST=240; // 이보다 가늘고(반폭) 길게 뻗은 것 가운데 너무 작지 않은 것을 뗀다
// bare: 장식이 없는 머리, full: 장식까지 그린 머리. 부피를 잴 모양(shape)과 따로 세울 자리(out)로 나눈다.
function split(bare,full){
  if(!full)return null;const a=bare?.data||full.data,d=full.data,f=frame(d),box=[Math.max(1,f[0]-9),Math.max(1,f[1]-9),Math.min(W-2,f[2]+9),Math.min(H-2,f[3]+9)],[x0,y0,x1,y1]=box,out=new Uint8Array(CELLS);
  const deep=depth(a,DEEP,box),gap=away(i=>deep[i]>THIN*3,box),stack=STACK,open=THIN*3+2;for(let y=y0;y<=y1;y++)MARK.fill(0,y*W+x0,y*W+x1+1);
  for(let y=y0+1;y<y1;y++)for(let i=y*W+x0+1,e=y*W+x1;i<e;i++){if(MARK[i]||!deep[i]||gap[i]<=open)continue;
    let top=0,far=0;const list=[];stack[top++]=i;MARK[i]=1;while(top){const j=stack[--top];list.push(j);if(gap[j]>far)far=gap[j];for(const k of [j-1,j+1,j-W,j+W])if(!MARK[k]&&deep[k]&&gap[k]>open){MARK[k]=1;stack[top++]=k;}}
    if(far>(THIN+REACH)*3&&list.length>LEAST)for(const j of list)out[j]=1;}
  const shape=new ImageData(new Uint8ClampedArray(a),W,H);for(let i=0;i<CELLS;i++)if(out[i])shape.data[i*4+3]=0;
  if(full!==bare)for(let y=y0;y<=y1;y++)for(let i=y*W+x0,e=y*W+x1;i<=e;i++)if(d[i*4+3]>120&&a[i*4+3]<=120)out[i]=2;
  return {shape,out,box,a,d};
}
// 위아래 끝은 다섯 방향 넘게 함께 보이는 곳까지만 부피로 남긴다. 한두 방향에서만 굵어 보이는 것(옆에서 본 고리, 겹친 땋은 머리)도 뗀다.
function level(list){
  const ends=list.filter(Boolean).map(e=>{const f=frame(e.shape.data)||[0,H,0,0];return [f[1],f[3]];});if(ends.length<5)return;
  const top=ends.map(e=>e[0]).sort((m,n)=>m-n)[4],low=Math.max(row(296),ends.map(e=>e[1]).sort((m,n)=>n-m)[4]);
  for(const e of list){const f=e&&frame(e.shape.data);if(!f)continue;const up=top-f[1]>12,down=f[3]-low>12;for(let y=f[1];y<=f[3];y++)if(up&&y<top||down&&y>low)for(let i=y*W,end=i+W;i<end;i++)if(e.shape.data[i*4+3]>120){e.shape.data[i*4+3]=0;e.out[i]=1;}}
}
// 따로 세울 그림: 뿌리는 머리 안에 조금 묻고 둘레는 매끈하게 한다
function sprig({out,box,a,d}){
  let x0=W,y0=H,x1=0,y1=0;for(let y=box[1];y<=box[3];y++)for(let x=box[0];x<=box[2];x++)if(out[y*W+x]){if(x<x0)x0=x;if(x>x1)x1=x;if(y<y0)y0=y;y1=y;}
  if(x1<x0)return null;x0=Math.max(1,x0-26);y0=Math.max(1,y0-26);x1=Math.min(W-2,x1+26);y1=Math.min(H-2,y1+26);
  const root=away(i=>out[i]>0,[x0,y0,x1,y1]),card=new ImageData(W,H),c=card.data,keep=new Float32Array(CELLS),pass=new Float32Array(CELLS);let edge=[];
  for(let y=y0;y<=y1;y++)for(let i=y*W+x0,e=y*W+x1;i<=e;i++){const k=i*4,worn=d[k]!==a[k]||d[k+1]!==a[k+1]||d[k+2]!==a[k+2];if(d[k+3]>120&&root[i]<=(worn?48:21)){keep[i]=1;c[k]=d[k];c[k+1]=d[k+1];c[k+2]=d[k+2];c[k+3]=255;edge.push(i);}}
  // 매끈하게 깎을 때 색이 비지 않게 둘레로 몇 칸 번지게 한다
  for(let step=0;step<8;step++){const next=[];for(const i of edge)for(const j of [i-1,i+1,i-W,i+W]){const k=j*4;if(j<0||j>=CELLS||c[k+3])continue;c[k]=c[i*4];c[k+1]=c[i*4+1];c[k+2]=c[i*4+2];c[k+3]=255;next.push(j);}edge=next;}
  const blur=(from,to,s)=>{for(let y=y0+3;y<=y1-3;y++)for(let i=y*W+x0+3,e=y*W+x1-3;i<=e;i++)to[i]=(from[i-3*s]+from[i-2*s]+from[i-s]+from[i]+from[i+s]+from[i+2*s]+from[i+3*s])/7;};for(let turn=0;turn<2;turn++){blur(keep,pass,1);blur(pass,keep,W);}
  for(let i=0;i<CELLS;i++)if(c[i*4+3])c[i*4+3]=Math.round(keep[i]*255);return card;
}
// 여덟 방향의 그림을 저마다의 각도로 세워 두고, 카메라에서 가장 가까운 한 장만 그린다.
function standing(cards,origin,[cx,cz]){
  const box=cards.map(c=>c&&frame(c.data)).filter(Boolean);if(!box.length)return null;
  const x0=Math.min(...box.map(b=>b[0]))-3,y0=Math.min(...box.map(b=>b[1]))-3,w=Math.max(...box.map(b=>b[2]))+4-x0,h=Math.max(...box.map(b=>b[3]))+4-y0,c=pad(w*4,h*2),pos=[],uv=[],index=[];
  cards.forEach((e,v)=>{if(e)c.putImageData(e,v%4*w-x0,(v>>2)*h-y0,x0,y0,w,h);const side=SIDE[v],deep=SIDE[(v+2)%8],z=cx*deep[0]+cz*deep[1],n=pos.length/3;
    for(const [i,j] of [[0,0],[1,0],[0,1],[1,1]]){const x=x0+i*w-AX;pos.push((x*side[0]+z*deep[0])*UNIT,(origin-y0-j*h)*UNIT,(x*side[1]+z*deep[1]-CZ)*UNIT);uv.push((v%4+i)/4,((v>>2)+j)/2);}index.push(n,n+2,n+1,n+1,n+2,n+3);});
  const geo=new T.BufferGeometry();geo.setAttribute('position',new T.Float32BufferAttribute(pos,3));geo.setAttribute('normal',new T.Float32BufferAttribute(pos.map((_,i)=>i%3===1?1:0),3));geo.setAttribute('uv',new T.Float32BufferAttribute(uv,2));geo.setIndex(index);geo.computeBoundingSphere();
  const map=picture(c),mat=plain(map);mat.side=T.DoubleSide;mat.alphaTest=.42;mat.alphaToCoverage=true;const look=looking();
  return {geo,map,mat,aim(mesh){mesh.onBeforeRender=(r,s,camera)=>geo.setDrawRange(Math.round(look(mesh,camera))%8*6,6);}};
}
// ---- 부위 ----
// 정면 표정: 눈, 코, 입, 볼만 남긴다. 턱선 가까이에서는 옅게 하고, 투명한 둘레에는 가까운 색을 번지게 둔다.
function mood(face,bald){
  const o=face?face.data:new Uint8ClampedArray(CELLS*4);if(!face||!bald)return o;const b=bald.data,gap=away(i=>b[i*4+3]<120,[1,1,W-2,H-2]);let edge=[];
  for(let i=0;i<CELLS;i++){const k=i*4+3;if(o[k]>8)edge.push(i);o[k]*=smooth(12,60,gap[i]);}
  const seen=new Uint8Array(CELLS);for(const i of edge)seen[i]=1;
  for(let step=0;step<10;step++){const next=[];for(const i of edge)for(const j of [i-1,i+1,i-W,i+W]){if(j<0||j>=CELLS||seen[j])continue;seen[j]=1;for(let c=0;c<3;c++)o[j*4+c]=o[i*4+c];next.push(j);}edge=next;}
  return o;
}
function* build(own,draw){
  const all=(rows,clip,views)=>each(v=>views.includes(v)?tidy(lay(draw,v,rows,clip&&(c=>clip(c,v)))):null),{skin,top,bottom,outer,onepiece,back,hair,hat}=own,has=(folder,part)=>!!folder&&draw(pad(1,1),folder,part,'front'),sleeves=folder=>[folder,'wear',has(folder,'trunk')?['out',folder,'trunk']:['sleeve',skin,'arms']];
  const below=(c,v)=>{c.clearRect(0,0,W,row(303));q.setTransform(1,0,0,1,0,0);q.globalCompositeOperation='source-over';q.clearRect(0,0,W,H);q.setTransform(1,0,0,1,-X0,-Y0);draw(q,skin,'body',POSES[v]);for(let y=row(286);y<row(303);y++)c.drawImage(q.canvas,0,row(302),W,1,0,y,W,1);};
  // 머리: 턱 위의 살, 표정, 머리카락, 모자
  const headRows=[[hair,'behind',['out',hat,'cut']],[skin,'body',['chin']],[hair,'wear',['out',hat,'cut']],[hat,'wear']];
  const bits=yield* each(v=>{const bare=lay(draw,v,headRows);return split(bare,own.ornament?lay(draw,v,[...headRows,[own.ornament,'wear',['ink']]]):bare);});level(bits);
  const skins=yield* each(v=>v>2&&v<6?null:lay(draw,v,[[skin,'body',['chin'],['out',hair,'wear'],['out',hat,'wear'],['out',own.ornament,'wear']]])),face=mood(lay(draw,0,[[own.face,'wear']]),lay(draw,0,[[skin,'body',['chin']]])),bow=lay(draw,0,[[own.ornament,'wear']])?.data,gap=bow&&away(i=>bow[i*4+3]>60,[1,1,W-2,H-2]).slice(),trim=(x,y)=>gap?smooth(20,60,gap[clamp(Math.round(y),1,H-2)*W+clamp(Math.round(x),1,W-2)]):1;
  yield;const heads=yield* each(v=>bits[v]&&tidy({data:bits[v].d},{even:5,soft:1,shape:bits[v].shape,bare:skins[v]?.data||NONE})),head=lively(heads,{rows:34,seg:44,origin:NECK,face,trim}),crest=standing(yield* each(v=>bits[v]&&sprig(bits[v])),NECK,head.mid);yield .4;
  // 몸통: 소매와 팔을 뺀 나머지
  const waist=has(bottom,'waist'),shirt=waist?[top,'wear',['in',top,'trunk'],['out',bottom,'waist'],['out',bottom,'wear'],['out',outer,'cut']]:[top,'wear',['in',top,'trunk'],['out',outer,'cut']],trousers=waist?[bottom,'wear',['out',skin,'arms'],['out',outer,'wear']]:[bottom,'wear',['out',skin,'arms'],['out',top,'cut'],['out',top,'wear'],['out',outer,'wear']];
  const layers=[[skin,'body',['out',skin,'arms'],['out',bottom,'cut'],['out',top,'wear'],['out',onepiece,'wear'],['out',outer,'wear']],trousers,shirt,[onepiece,'wear',['in',onepiece,'trunk']],[outer,'wear',['in',outer,'trunk']]];
  const form=[[skin,'body',['out',skin,'arms'],['out',bottom,'cut']],...layers.slice(1)];
  const trunks=yield* trunk(v=>lay(draw,v,layers,below),v=>lay(draw,v,form,below),row(289),row(424));
  if(back)for(const v of [0,1,2,6,7]){const e=trunks[v];if(!e)continue;const hold=pad(W,H);hold.putImageData(e.img,0,0);hold.globalCompositeOperation='source-atop';hold.setTransform(1,0,0,1,-X0,-Y0);draw(hold,back,'wear',POSES[v]);e.img=hold.getImageData(0,0,W,H);}
  yield .7;const torso=lively(trunks,{rows:24,seg:36,origin:HIP,y0:row(289),y1:row(424)});
  // 무릎: 아래옷을 앞으로 접어 앉힌다
  const hips=v=>lay(draw,v,[[skin,'body',['out',skin,'arms'],['out',bottom,'cut']],trousers,[onepiece,'wear',['in',onepiece,'trunk']]],c=>{c.clearRect(0,0,W,row(392));c.clearRect(0,row(448),W,H);}),lap=yield* bendy((yield* trunk(hips,hips,row(400),row(466))).map((e,v)=>v%2?null:e),{rows:14,seg:28,y0:row(400),y1:row(466),wide:160});
  // 팔: 한쪽씩, 그 팔이 보이는 다섯 방향만 쓴다
  const arms={};for(const s of [-1,1]){const seen=s<0?{0:-1,1:-1,2:0,3:1,4:1}:{0:1,7:1,6:0,5:-1,4:-1};
    arms[s]=yield* bendy(yield* all([[skin,'arms'],sleeves(top),sleeves(onepiece),sleeves(outer),[own.gloves,'wear']],(c,v)=>{const k=seen[v];if(k<0)c.clearRect(AX-8,0,W,H);if(k>0)c.clearRect(0,0,AX+8,H);},Object.keys(seen).map(Number)),{rows:22,seg:16,round:14});}
  // 가방: 뒤에서 본 폭과 옆에서 본 두께로 부피를 잡는다
  let pack=null;if(back){const V=yield* each(v=>v===2||v===6?tidy(lay(draw,v,[[back,'behind']])):v>2&&v<6?tidy(lay(draw,v,[[back,'wear']])):null);if(V[4])pack=lively(V,{rows:16,seg:28,origin:HIP,shape:V.map((e,v)=>v===3||v===5?null:e)});}
  const parts={head,crest,torso,lap,arms,pack};parts.dispose=()=>{for(const p of [head,crest,torso,pack])if(p){p.geo.dispose();p.map.dispose();p.skin?.dispose();p.mat.dispose();}for(const p of [lap,arms[-1],arms[1]]){p.map.dispose();p.mat.dispose();}};return parts;
}
return {POSES,SIDE,UNIT,W,H,NECK,HIP,PALM,CZ,AX,row,lay,tidy,sections,lively,bendy,build};
})();
