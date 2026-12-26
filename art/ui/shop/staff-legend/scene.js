  // 레전드는 가까이 훑는 대신 그 직원의 세계를 보여 준다. 어떤 그림을 쓸지는 STAFF_WORLDS에 적는다.
  // 달빛 과수원: 밤에 핀 연꽃에 영혼 나비가 닿자 시들어 재가 되고, 재가 모여 달을 등진 그림자가 된다. 발을 디디면 시든 밭이 세 배로 되살아난다.
  const world=art.world&&(()=>{
    const {naturalWidth:w,naturalHeight:h}=art.world,k=light?.5:1;
    // 그림의 빛깔을 빼고 어둡게 눌러 시든 모습을 만든다.
    const wither=(image,width,height,tint,shadow)=>{
      const c=sheet(width,height),x=c.getContext('2d');
      x.drawImage(image,0,0,width,height);
      for(const [mode,color] of [['color',tint],['multiply',shadow]]){x.globalCompositeOperation=mode;x.fillStyle=color;x.fillRect(0,0,width,height);}
      x.globalCompositeOperation='destination-in';x.drawImage(image,0,0,width,height);return c;
    };
    // 시트의 세 번째 열이 밤에 심는 작물이다. [싹, 자라는 중, 다 자람, 시듦]
    const crops=[art.lotus,art.pumpkin].map(image=>{
      const size=image.naturalWidth/3,stages=[0,1,2].map(row=>{const c=sheet(256,256);c.getContext('2d').drawImage(image,size*2,size*row,size,size,0,0,256,256);return c;});
      return [...stages,wither(stages[2],256,256,'#6a6880','#8a86a0')];
    });
    // 재로 흩어질 조각. 그림이 있는 칸만 모아 둔다.
    const grains=(image,count)=>{
      const size=max(1,Math.ceil(image.width/(light?count/2:count))),p=image.getContext('2d').getImageData(0,0,image.width,image.height).data,list=[];
      for(let y=0;y<image.height;y+=size)for(let x=0;x<image.width;x+=size)
        if(p[(min(image.height-1,y+(size>>1))*image.width+min(image.width-1,x+(size>>1)))*4+3]>60)list.push([x,y,random()]);
      return {image,size,list};
    };
    const shadow=flat(body,'#0b0619'),rim=flat(body,'#bba6ff');
    return {night:['#150b30','#7b52ff','#bba6ff','#f4eeff'],soul:['#06222e','#2fc9d6','#8ff2ee','#ecfffd'],dead:wither(art.world,round(w*k),round(h*k),'#4a4f74','#747aa0'),
      crops,ash:grains(crops[0][3],42),shadow,rim,form:grains(shadow,36)};
  })();
  // 과수원 그림의 (px, py)를 화면의 (x, y)에 맞춘다. 달이 이름표 쪽에 오도록 좌우를 뒤집어 쓴다.
  function scenery(image,px,py,x,y,k){g.save();g.translate(x,y);g.scale(-k,k);g.drawImage(image,-px,-py,1774,887);g.restore();}
  // u가 0이면 온전한 그림, 1이면 모두 재가 되어 바람에 날아갔다.
  function scatter({image,size,list},x,y,w,h,u,drift){
    const kx=w/image.width,ky=h/image.height;
    for(const [px,py,n] of list){
      const v=clamp(u*1.75-py/image.height*.5-n*.25);
      if(v>=1)continue;
      const s=1-.55*v;
      g.globalAlpha=1-v*v;g.drawImage(image,px,py,size,size,x+px*kx+drift*v*v*(.35+n)+sin(v*7+n*20)*16*v,y+py*ky-abs(drift)*(.25+.6*n)*v**1.5,size*kx*s+.7,size*ky*s+.7);
    }
    g.globalAlpha=1;
  }
  // 작물 하나. 시들어 누워 있다가 age가 0이 되면 싹부터 단숨에 다시 자란다.
  function plant(kind,x,y,size,age,lean){
    const stages=world.crops[kind];
    g.save();g.translate(x,y);
    if(age<0){g.rotate(lean);g.scale(1.04,.6);g.drawImage(stages[3],-size/2,-size*.87,size,size);}
    else{
      const grow=min(2.999,age/.1),pop=age<.3?.42*sin(PI*(grow%1)):.24*cos((age-.3)*24)*exp(-7*(age-.3));
      g.scale(1-.4*pop,1+pop);g.drawImage(stages[floor(grow)],-size/2,-size*.87,size,size);
    }
    g.restore();
    if(age>=0&&age<.6){glow(x,y-size*.35,size*(.5+age),world.night[2],.42*(1-age/.6));embers(x,y-size*.2,age,world.night,{count:7,speed:size*4,life:.6,fall:320,size:3,from:-PI*.9,to:-PI*.1,salt:round(abs(x))%50});}
  }
  // 시든 작물 하나가 세 그루로 되살아난다.
  function patch(kind,x,y,size,age,lean){
    if(age>0)for(const side of [-1,1])plant(1-kind,x+side*size*.52,y-size*.05,size*.68,age-.12-.07*side,0);
    plant(kind,x,y,size,age,lean);
  }
  // 영혼 나비
  function butterfly(x,y,size,beat,[,low,mid,top],alpha,turn=0){
    if(alpha<=.01)return;
    glow(x,y,size*2,low,.6*alpha);
    g.save();g.translate(x,y);g.rotate(turn);g.globalAlpha=min(1,alpha);
    for(const side of [-1,1]){
      g.save();g.scale(side*(.22+.78*abs(sin(beat))),1);
      g.fillStyle=low;g.beginPath();g.moveTo(0,0);g.quadraticCurveTo(size*.95,-size*.02,size*.62,size*.68);g.quadraticCurveTo(size*.2,size*.7,0,size*.1);g.fill();
      g.fillStyle=mid;g.beginPath();g.moveTo(0,size*.05);g.quadraticCurveTo(size*.16,-size*.95,size*.98,-size*.82);g.quadraticCurveTo(size*1.02,-size*.08,0,size*.1);g.fill();
      g.fillStyle=top;g.beginPath();g.moveTo(size*.1,-size*.06);g.quadraticCurveTo(size*.3,-size*.62,size*.74,-size*.62);g.quadraticCurveTo(size*.7,-size*.2,size*.1,-size*.06);g.fill();
      g.restore();
    }
    g.fillStyle=top;g.fillRect(-size*.05,-size*.3,size*.1,size*.6);g.restore();g.globalAlpha=1;
  }
  // 등지고 선 그림자. 가장자리에만 달빛이 걸린다.
  function figure(x,floorY,h,edge,squash=0){
    const w=h*ratio;
    g.save();g.translate(x,floorY);g.scale(1+.6*squash,1-squash);
    g.globalAlpha=edge;g.drawImage(world.rim,-w*foot*1.03-1,-h*1.022,w*1.03+2,h*1.03);
    g.globalAlpha=1;g.drawImage(world.shadow,-w*foot,-h,w,h);g.restore();
  }
  function orchard(t){(t<T.rise?lotus:t<T.wide?moonrise:t<T.close?harvest:closeup)(t);}
  // 검은 물 위에 핀 연꽃 한 송이. 나비가 내려앉자 위에서부터 빛깔을 잃고 재가 된다.
  function lotus(t){
    const {night,soul,crops:[flower],ash}=world,a=t-T.face,k=t-T.touch,cx=W/2,floorY=530,size=440,x=cx-size/2,y=floorY-size*.87,tip=y+size*.2;
    const die=soft(k,.02,.5),gone=part(k,.34,1.2),gather=part(t,T.heart,T.rise),alive=1-die,hy=floorY-size*.42,zoom=1+.17*soft(a,0,1.7)+.55*gather**3;
    g.fillStyle='#04030c';g.fillRect(-40,-40,W+80,H+80);
    g.save();g.translate(cx,hy);g.scale(zoom,zoom);g.translate(-cx,-hy);
    glow(cx,hy,620,night[1],.42*alive+.07);
    pillar(cx,floorY+6,210,night,.34*alive*soft(a,.1,.7));
    if(!light)for(let i=0;i<5;i++)mist(cx+((i*.27+t*.03)%1.3-.65)*W,floorY+34+14*sin(t+i*2),380,70,'#4a3f86',.5-.2*die,i%2);
    // 물에 비친 빛과 잔물결. 닿는 순간 큰 물결이 퍼진다.
    glow(cx,floorY,430,night[2],.55*alive+.06,44);
    for(let i=0;i<3;i++){const life=(a*.3+i/3)%1;shock(cx,floorY,110+420*life,(110+420*life)*.15,night,.34*sin(PI*life)*alive);}
    if(k>0)for(const wait of [0,.16,.34]){const u=out(k,wait,wait+1.1);shock(cx,floorY,50+820*u,(50+820*u)*.15,soul,.9*(1-part(k,wait,wait+1.1))**1.4*(k>wait));}
    g.save();g.translate(0,floorY*2-6);g.scale(1,-1);g.globalAlpha=.24*(1-gone);g.drawImage(die>.5?flower[3]:flower[2],x,y,size,size);g.restore();g.globalAlpha=1;
    if(gone)scatter(ash,x,y,size,size,gone,420);
    else{
      g.drawImage(flower[2],x,y,size,size);
      if(die)g.drawImage(flower[3],0,0,256,256*die,x,y,size,size*die);
    }
    if(alive)glow(cx,y+size*.42,size*.5,night[2],(.34+.1*sin(t*3))*alive);
    if(die>0&&die<1)glow(cx,y+size*die,size*.5,soul[2],.8*sin(PI*die),16);
    // 떠도는 빛 알갱이
    dots.slice(0,light?14:34).forEach(([p,q,r,o])=>{const life=(a*(.1+.12*q)+p)%1;glow(cx+(r-.5)*W*.9+sin(t+o*9)*20,floorY+20-life*430,4+6*o,o>.6?soul[2]:night[2],.7*sin(PI*life)*(.25+.75*alive));});
    // 나비는 꼬리를 남기며 휘돌아 내려앉는다.
    const path=v=>{const e=out(v,0,1);return [mix(cx+W*.42,cx+4,e)+sin(v*8.5)*92*(1-v)**.8,mix(70,tip-8,e**1.25)+cos(v*7)*44*(1-v)];},v=part(t,T.face+.1,T.touch),shown=soft(a,.1,.35)*(1-part(k,.12,.5));
    const [bx,by]=path(v),[px]=path(max(0,v-.02));
    for(let i=1;i<=20;i++){const [qx,qy]=path(max(0,v-i*.022));spark(qx+sin(i*9)*5,qy+i*1.6,1.5+4*(1-i/20),i%3?soul[2]:soul[3],(1-i/20)*shown*(k<0));}
    butterfly(bx,by-10*max(0,k),30,t*(k<0?15:5),soul,shown,clamp((px-bx)*.04+.5)*-.5);
    if(k>0)flare(cx,tip,560,soul[2],exp(-7*k));
    // 재가 사라진 자리에 남은 빛 하나. 주위의 어둠을 빨아들인다.
    const left=soft(k,.55,1);
    glow(cx,hy,40+150*gather,night[1],left);glow(cx,hy,14+60*gather,night[3],left);
    beams(cx,hy,200+620*gather,night[2],16,t*.8,1.3*gather);
    g.restore();
    dash(cx,hy,-t*1.8,night[2],.9*gather,light?20:46);
    rush(1.8*gather**3,cx,hy);
    veil('#04020c',1-soft(a,.02,.4));
    flash(.9*soft(t,T.rise-.05,T.rise),night);
  }
  // 커다란 달 앞. 재가 모여 사람 그림자가 되고, 시든 밭에서 영혼이 떠오른다. 발을 디디면 밭이 발밑에서부터 되살아난다.
  const FIELD=[[-.97,0,176],[-.76,1,142],[-.56,0,120],[-.37,1,100],[-.21,0,82],[.21,1,84],[.36,0,104],[.54,1,122],[.75,0,146],[.96,1,180]];
  function moonrise(t){
    const {night,soul,dead,form}=world,a=t-T.rise,b=t-T.step,cx=W/2,my=286,crest=556,sh=340,sw=sh*ratio,hit=after(t,T.step,3.4),live=b>0?out(b,0,.75):0;
    const k=2.2*(1+1.1*(1-out(a,0,.75))+.05*a+.04*live),formed=part(a,.12,1),lift=(1-out(a,0,.8))*240,hill=x=>crest+84*((x-cx)/(W*.5))**2+lift;
    scenery(dead,435,220,cx,my,k);veil('#080418',.34*(1-live));
    if(live){
      g.save();g.beginPath();g.ellipse(cx,crest,W*1.05*live,H*1.25*live,0,0,TAU);g.clip();scenery(art.world,435,220,cx,my,k);g.restore();
    }
    glow(cx,my,560,live?'#c9a2ff':'#a9b6e8',.3-.2*live+.12*hit);if(live&&live<1)shock(cx,crest,W*1.05*live,H*1.25*live,night,.9*(1-live)**.6);
    beams(cx,crest-150,W*.8,night[1],24,t*.09,.14*formed+.12*live+.5*hit);
    if(b>0)beams(cx,crest-150,W*.6,soul[1],16,-t*.12,.1*live+.25*hit);
    // 떠오르는 영혼. 그림자 둘레를 감돌며 모였다가, 발을 디디는 순간 사방으로 흩어진다.
    const souls=light?10:24,gather=soft(a,.3,1.5);
    for(let i=0;i<souls;i++){
      const [p,q,r,o]=dots[i*3%dots.length],life=clamp((a-.15-p*.5)/(1.05+.4*q)),from=cx+(r-.5)*W*1.05,angle=t*(1.6+q)+i*2.4;
      const at=s=>{const e=s*s*(3-2*s);return [mix(from,cx+(90+90*o)*cos(angle-(life-s)*2),e)+(b>0?cos(i*2.4)*1300*live*(.4+q):0),mix(hill(from)-20,crest-170+(46+70*o)*sin(angle-(life-s)*2),e)+(b>0?sin(i*2.4)*560*live*(.4+q):0)];};
      if(life<=0)continue;
      const alpha=min(1,life*5)*(1-soft(b,.15,.7));
      for(let j=0;j<7;j++){const [x,y]=at(max(0,life-j*.03));glow(x,y,(17+9*o)*(1-j/9),j?soul[1]:soul[3],alpha*(.75-j*.09));}
    }
    // 언덕과 밭
    g.fillStyle='#080413';g.beginPath();g.moveTo(-60,H+60);for(let i=0;i<=24;i++)g.lineTo(-60+(W+120)*i/24,hill(-60+(W+120)*i/24));g.lineTo(W+60,H+60);g.fill();
    g.globalCompositeOperation='lighter';g.strokeStyle=live?night[2]:'#6f78a8';g.lineWidth=2.5+3*hit;g.globalAlpha=.35+.5*live;g.beginPath();for(let i=0;i<=24;i++){const x=-60+(W+120)*i/24;g[i?'lineTo':'moveTo'](x,hill(x));}g.stroke();g.globalAlpha=1;g.globalCompositeOperation='source-over';
    glow(cx,crest+lift,420*(1+live),live?night[1]:'#5d6aa8',.3*formed+.1*live,60);
    for(const [i,[at,kind,size]] of FIELD.entries()){const x=cx+at*W*.5;patch(kind,x,hill(x)+12,size,b<0?-1:b-abs(at)*.42,(at<0?-1:1)*(.16+.1*sin(i*5)));}
    if(!light)for(let i=0;i<4;i++)mist(cx+((i*.31+t*.05)%1.3-.65)*W,hill(cx)+76,420,64,live?night[1]:'#59608c',.42,i%2);
    const ready=soft(t,T.step-.34,T.step-.02)*(b<0?1:exp(-14*b)),feet=crest+lift+4;
    // 발밑에서 퍼지는 물결은 그림자 뒤로 지나간다.
    if(b>0){
      for(const wait of [0,.12,.28]){const u=out(b,wait,wait+.9);shock(cx,feet,40+W*.95*u,(40+W*.95*u)*.13,wait?night:soul,(1-part(b,wait,wait+.9))**1.3*(b>wait));}
      flare(cx,feet-10,1000,night[2],exp(-5*b));
      embers(cx,feet-10,b,night,{count:light?36:84,speed:1500,life:1.2,fall:380,size:4.5,from:-PI,to:0,salt:17});
    }
    if(formed<1){scatter(form,cx-sw*foot,feet-sh,sw,sh,1-formed,-380);glow(cx,feet-sh*.5,sh*.7,night[1],.5*sin(PI*formed));}
    else{
      glow(cx,feet-sh*.5,sh*.8,night[1],.24-.06*live+.4*ready);
      figure(cx,feet,sh,.55+.45*max(live,ready),.07*ready-.05*(b>0?cos(b*18)*exp(-6*b):0));
    }
    rush(1.3*(1-out(a,0,.5))+.7*exp(-9*max(0,b))*(b>0),cx,crest-150);
    flash(.9*(1-soft(a,.002,.07)),night);flash(b>0?.36*exp(-24*b):0,night);
    flash(.55*soft(t,T.wide-.06,T.wide),night);
  }
  // 과수원 전체. 되살아나는 물결이 돌 위의 그림자에서 화면 끝까지 달려간다.
  const ORCHARD=[[1560,800,150,0],[1395,770,120,1],[640,768,120,0],[470,790,132,1],[300,812,150,0],[1660,842,190,1],[1330,846,164,0],[1130,852,150,1],[850,850,156,0],[600,846,170,1],[360,850,184,0],[110,838,190,1]];
  function harvest(t){
    const {night,soul,dead}=world,a=t-T.wide,pull=1-out(a,0,.6),cx=W/2,full=max(H/887,W/1774)*1.06,k=full*(1+1.15*pull)*(1+.03*a),px=mix(887,1008,pull),py=mix(452,650,pull),y=mix(H/2,430,pull);
    const at=(x,v)=>[cx-(x-px)*k,y+(v-py)*k],[sx,sy]=at(1008,706),wave=part(a,.06,.86)**.8,reach=150+W*1.5*wave;
    scenery(dead,px,py,cx,y,k);veil('#080418',.2*(1-wave));
    g.save();g.beginPath();g.ellipse(sx,sy,reach,reach*.62,0,0,TAU);g.clip();scenery(art.world,px,py,cx,y,k);g.restore();
    const [mx,moonY]=at(435,220);glow(mx,moonY,330*k,'#ffe9b8',.05);
    beams(sx,sy-90*k,W*.8,night[2],22,t*.1,.7*(1-.5*wave));
    shock(sx,sy,reach,reach*.62,soul,.8*(1-wave)**.7);shock(sx,sy,reach*.72,reach*.45,night,.7*(1-wave)**.7);
    glow(sx,sy-90*k,190*k,night[1],.8);figure(sx,sy,196*k,1);
    for(const [x,v,size,kind] of ORCHARD){const [qx,qy]=at(x,v),far=Math.hypot((qx-sx),(qy-sy)/.62);patch(kind,qx,qy,size*k,reach>far?a-.06-.8*(max(0,far-150)/(W*1.5))**1.25:-1,.18*(x>1008?1:-1));}
    for(let i=0;i<(light?6:14);i++){const [p,q,r]=dots[i*5%dots.length],angle=-PI*(.08+.84*(i+p)/14),d=(220+560*q)*out(a,0,.9);butterfly(sx+d*cos(angle)*1.3,sy-90*k+d*sin(angle)*.8,11+17*r,t*16+i,i%3?soul:night,soft(a,0,.12)*(1-.4*part(a,.5,.85)),cos(angle)*.6);}
    rush(1.7*pull**1.5,sx,sy-90*k);dash(sx,sy-90*k,t*2,night[3],.7*pull,light?20:40);
    flash(.55*(1-soft(a,.002,.07)),night);
    veil('#04020c',soft(t,T.close-.07,T.close));
  }
  // 달을 등진 얼굴. 그림자에 잠겨 있다가 되살아난 밭의 빛이 아래에서부터 차오른다. 마지막에는 캄캄해진다.
  function closeup(t){
    const {night,soul,shadow,rim}=world,a=t-T.close,u=part(t,T.close,T.hero),cx=W/2,whip=1-out(a,0,.36),sh=900*(1+.08*u+.55*whip**2),sw=sh*ratio,x=cx-sw/2,y=H*.54-sh*.36,line=mix(H+60,-60,soft(a,.14,.68)),k=2.75+.2*u+.7*whip;
    scenery(art.world,435,220,cx,300,k);veil('#0a0520',.3);
    glow(cx,300,600,'#ffe2a6',.55);
    beams(cx,320,W*.85,night[2],24,t*.12,.55+.5*whip);beams(cx,320,W*.6,night[3],14,-t*.1,.3);
    g.imageSmoothingQuality='high';
    g.globalAlpha=.9;g.drawImage(rim,x-6,y-5,sw+12,sh+10);g.globalAlpha=1;g.drawImage(shadow,x,y,sw,sh);
    if(line<H){
      g.save();g.beginPath();g.rect(-40,line,W+80,H+80-line);g.clip();g.drawImage(body,x,y,sw,sh);g.restore();
      glow(cx,line,W*.5,night[2],.85*sin(PI*part(a,.14,.68)),46);glow(cx,line,W*.3,night[3],.8*sin(PI*part(a,.14,.68)),14);
    }
    gleam(part(a,.66,1.1),x,y,sw,sh);
    // 앞을 스치는 연꽃잎과 나비
    dots.slice(0,light?12:30).forEach(([p,q,r,o])=>{
      const life=(p+a*(.22+.3*q))%1,s=9+17*o,px=mix(-60,W+60,(r+life*.6)%1),py=H+50-life*(H+110);
      g.save();g.translate(px,py);g.rotate(a*(1.4+q)+p*9);g.scale(1,.4+.5*abs(sin(a*2.4+p*7)));g.globalAlpha=.85*sin(PI*life);g.fillStyle=o>.55?night[2]:night[3];
      g.beginPath();g.moveTo(0,-s);g.quadraticCurveTo(s*.9,0,0,s);g.quadraticCurveTo(-s*.9,0,0,-s);g.fill();g.restore();
    });
    g.globalAlpha=1;
    for(const [i,[from,high,size]] of [[-.42,250,34],[.4,190,26],[.33,470,40]].entries())butterfly(cx+from*W+sin(t*1.7+i*2)*36,high-a*50+cos(t*2+i)*18,size,t*13+i,soul,1-whip,.3*sin(t+i));
    glow(cx,H+40,W*.6,night[1],.5+.3*part(a,.3,1),170);
    rush(1.6*whip,cx,300);
    veil('#04020c',(1-soft(a,0,.08))+soft(t,T.hero-.16,T.hero-.02));
  }
