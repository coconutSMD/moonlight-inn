// 입체 손님 열여섯. 받은 디자인 소스(카트 아트 01)를 그대로 옮겼다. 공통 도구는 model-guests.js에 있다. 앞은 +z, 발밑이 0.
/* 단홍 • danhong */
window.InnRacers.register('danhong','단홍',function({K,T,PI,TAU,cos,sin,sides,lite,pivot,put,ball,box,line,torus,drop,boot,arm,bag,scarf,face,meta,gold,honey,cocoa,ink,cream,white,rose}){
  pivot('head',[0,1.14,-.04]);boot(.224,.185,1.05);
  // 앞뒤가 불룩한 하나의 단풍잎. 둥근 가장자리와 솟은 잎맥.
  const Y=1.57,Z=-.122,D=.483;
  const pts=[[0,1.23],[-.208,.904],[-.232,.68],[-.574,.886],[-.538,.548],[-.423,.302],[-.793,.491],[-1.181,.512],[-1.069,.16],[-.762,-.118],[-1.005,-.376],[-.522,-.473],[-.352,-.49],[0,-.555]];
  let ring=pts.concat(pts.slice(1,-1).reverse().map(([x,y])=>[-x,y]));
  for(let n=0;n<(lite?1:2);n++){
    ring=ring.flatMap(([x,y],i)=>[.22,.78].map(t=>[K.mix(x,ring[(i+1)%ring.length][0],t),K.mix(y,ring[(i+1)%ring.length][1],t)]));
  }
  const count=ring.length, rows=lite?12:26;
  const leaf=K.surface(count,rows,(u,v)=>{
    const [x,y]=ring[Math.round(u*count)%count],r=sin(v*PI)**.75;
    return [x*r,Y+y*r,Z+D*Math.sign(cos(v*PI))*Math.abs(cos(v*PI))**.64];
  });
  const normal=leaf.attributes.normal;
  for(let j=0;j<=rows;j++){
    const i=j*(count+1);for(let n=i;n<=i+count;n++){
      let t=new T.Vector3().fromBufferAttribute(normal,n),s=sin(j/rows*PI);
      if(n===i||n===i+count)t.add(new T.Vector3().fromBufferAttribute(normal,n===i?i+count:i));
      t.normalize().lerp(new T.Vector3(0,0,j<rows/2?1:-1),1-K.smooth(.05,.78,s)).normalize();normal.setXYZ(n,t.x,t.y,t.z);
    }
  }
  put('head',leaf,'#ee2229',[0,0,0],1,[0,0,0],'satin',(c,x,y,z)=>{
    c.lerp(new T.Color('#ff5420'),K.smooth(1.36,2.7,y)).lerp(new T.Color('#b71932'),1-K.smooth(1.0,1.54,y));
    c.multiplyScalar(.86+.14*K.smooth(.0,.22,Math.abs(z-Z)));
  });
  const vertices=leaf.attributes.position.array,idx=leaf.index.array;
  function front(px,py){
    let z=-Infinity;
    for(let j=0;j<idx.length;j+=3){
      const a=idx[j]*3,b=idx[j+1]*3,d=idx[j+2]*3,ax=vertices[a],ay=vertices[a+1],
        dx=px-ax,dy=py-ay,ux=vertices[b]-ax,uy=vertices[b+1]-ay,vx=vertices[d]-ax,vy=vertices[d+1]-ay,det=ux*vy-uy*vx;
      if(Math.abs(det)<1e-8)continue;
      const m=(dx*vy-dy*vx)/det,n=(dy*ux-dx*uy)/det;
      if(m>=-.001&&n>=-.001&&n+m<=1.001)z=Math.max(z,(1-m-n)*vertices[a+2]+m*vertices[b+2]+n*vertices[d+2]);
    }
    return z===-Infinity?Z:z;
  }
  for(let i of [0,3,7,10,16,19,23]){
    let [x,y]=i<14?pts[i]:[-pts[26-i][0],pts[26-i][1]];
    let start=i===0?.245:Math.abs(y)<.7?.54:.39;
    let x1=x*.874,y1=y*.874;
    put('head',K.surface(4,9,(u,v)=>{
      const r=K.mix(start,.91,v),t=(u-.5)*(.061-.047*v);
      const px=x1*r-y1*t,py=Y+y1*r+x1*t;
      return [px,py,front(px,py)+.009+.009*sin(u*PI)];
    }),'#ff9732');
  }
  face({y:1.563,z:.357,g:.221,r:.105,my:1.42,mz:.367,cy:1.414,cz:.347,blush:'#ff883a'});
  put('root',K.lathe([[0,.301],[.453,.30],[.51,.343],[.508,.411],[.435,.89],[.39,1.11],[0,1.135]],lite?18:40),'#ffedc4',[0,0,0],1,[0,0,0],'cloth',
    (c,x,y,z)=>c.multiplyScalar(.78+.22*K.smooth(.30,.82,y)));
  torus('root',0,.386,0,.502,.018,'#e89336');
  torus('root',0,.94,0,.431,.043,'#ef9322');
  box('root',0,.644,.471,.291,.233,.074,.035,honey,[-.126,0,0]);
  box('root',0,.649,.488,.272,.224,.068,.03,'#fff7de',[-.126,0,0],'cloth');
  if(!lite)for(let j=-2;j<=2;j++)box('root',j*.047,.71,.52,.028,.011,.012,.003,honey);
  for(const s of sides){
    torus('root',-.248+s*.07,.926,.404+s*.041,.056,.022,gold,[0,-.45,s*.45],'brass',[1.38,.82,1]);
    line('root',[[-.25,.923,.428],[-.244+s*.05,.815,.426+s*.036],[-.25+s*.083,.726,.437+s*.043]],.021,'#ec9625');
  }
  ball('root',-.245,.923,.458,.054,.053,.045,gold,0,'brass');
  for(const s of [-1,0,1])ball('root',.259+.035*s,.518-.021*Math.abs(s),.422-.018*s,.027,.063,.022,rose,[0,.5,-s*.79]);
  arm(-1,[-.382,.91,.13],[-.564,.796,.446],'#c4192f','#f1292a',.137,{grip:true});
  arm(1,[.371,.928,.131],[.583,.841,.518],'#c4192f','#f1292a',.139);
  pivot('book',[.507,.823,.427],'right');
  for(const t of [-1,1])box('book',.427,.937,.448+t*.081,.417,.485,.059,.027,'#263968',[-.1,.19,.21],'cloth');
  box('book',.429,.952,.451,.363,.432,.129,.033,'#ffe4aa',[-.1,.19,.21]);
  box('book',.242,.898,.487,.073,.488,.203,.034,'#324579',[-.1,.19,.21]);
  box('book',.404,1.049,.574,.167,.038,.022,.009,gold,[-.10,.19,.21],'brass');
  box('book',.51,.692,.44,.054,.137,.024,.007,rose,[0,.19,.21]);
  return (b,{amp,a,open,y,still})=>{
    b.left.rotation.z=-open*1.45;b.left.rotation.x=.88*open;
    b.right.rotation.z=.12*amp*(1+a);b.book.rotation.z=still?0:y*.046+.12*open;
  };
});
/* 바미 • bami */
window.InnRacers.register('bami','바미',function({K,T,PI,TAU,cos,sin,sides,lite,pivot,put,ball,box,line,torus,drop,boot,arm,bag,scarf,face,meta,gold,honey,cocoa,ink,cream,white,rose}){
  pivot('head',[0,1.10,.06]);boot(.245,.161,1.0);
  ball('root',0,.894,-.08,.85,.754,.711,'#945217',0,'cloth',1);
  const chest=(c,x,y,z)=>{c.lerp(new T.Color('#ff8933'),K.smooth(1.3,2.21,y));if(y<1.258)c.lerp(new T.Color('#ffcb7a'),K.smooth(1.26,1.22,y))};
  put('head',K.lathe([[0,.898],[.37,.951],[.555,1.11],[.611,1.336],[.587,1.589],[.516,1.74],[.38,1.889],[.146,2.037],[.023,2.19],[0,2.202]],lite?20:40),'#ad3214',[0,0,.193],1,[0,0,0],'glaze',chest);
  face({g:.241,y:1.515,z:.741,mz:.813,r:.105,cz:.661,base:'plain',blush:'#ff5344'});
  const n=lite?31:63;
  for(let i=0;i<n;i++){
    const a=i*2.39996,u=1-2*(i+.5)/n,q=Math.sqrt(1-u*u),x=q*sin(a),z=q*cos(a);
    if(u<-.75||u>.19&&z>.055&&x<.74||u>.55&&x<.25)continue;
    drop('root',.745*x,.924+u*.69,-.05+z*.604,.15,.393,.146,['#f4981f','#ffbb3b','#d57714'][i%3],[Math.acos(u),Math.atan2(x,z),0]);
  }
  for(const s of sides)line('root',[[0,.691,.822],[s*.45,.931,.788],[s*.68,1.292,.42],[s*.596,1.58,.14],[s*.52,s<0?1.625:2.016,-.01]],.063,cream,'cloth',16);
  for(let j=0;j<7;j++)drop('root',.13+j*.079,1.485+.116*cos(j*.44),-.077,.161,.59,.145,j%2?'#e68819':'#ffba2b',[0,0,-.14-.092*j]);
  arm(-1,[-.61,1,.214],[-.817,.915,.697],'#c37a2e','#ad3515',.142,{grip:true});
  arm(1,[.534,.904,.327],[.634,.641,.775],'#cb6021','#af3918',.143);
  pivot('tool',[.634,.641,.81],'right');
  line('tool',[[.542,.377,.848],[.762,.926,.848]],.064,'#98d1eb','brass');
  line('tool',[[.541,.398,.87],[.631,.615,.87]],.048,'#148591');
  line('tool',[[.668,1.112,.85],[.641,.981,.85],[.76,.902,.85],[.903,.923,.85],[.952,1.022,.85]],.053,'#c4e8f0','brass',12);
  return (b,{open,a,amp})=>{b.right.rotation.z=.44*open;b.tool.rotation.z=.22*a*amp;b.head.rotation.z*=.5};
});
/* 솔팡우 • solpangu */
window.InnRacers.register('solpangu','솔팡우',function({K,T,PI,TAU,cos,sin,sides,lite,pivot,put,ball,box,line,torus,drop,boot,arm,bag,scarf,face,meta,gold,honey,cocoa,ink,cream,white,rose}){
  boot(.185,.14,.88);
  ball('root',0,.605,0,.43,.496,.346,cocoa,0,'satin',1);
  pivot('cape',[0,.96,-.155]);
  drop('cape',0,.134,-.316,.569,1.035,.31,'#527f3d',[0,0,.07],'cloth');
  for(let i=0;i<3;i++)for(let j=-1;j<=1;j++)
    drop('root',j*.207,.35+i*.183,.315-Math.abs(j)*.063,.142,.227,.069,i%2?'#a65325':'#c5762a',[0,0,.025]);
  torus('root',0,.554,0,.422,.049,cocoa,[PI/2,0,0],'cloth',[1,.91,1]);
  box('root',0,.551,.429,.137,.114,.041,.019,gold);
  scarf(.935,.396,'#659742',gold,.82);
  pivot('head',[0,1.113,0]);
  ball('head',0,1.557,-.068,.555,.684,.494,'#783819',0,'satin',1);
  ball('head',0,1.29,.175,.443,.375,.361,'#ffca7f',0,'satin',1);
  for(let row=0;row<5;row++){
    let n=[9,9,8,6,4][row],r=[.507,.505,.417,.302,.162][row];
    for(let j=0;j<n;j++){
      const a=(j+(row%2?.5:0))*TAU/n;if(row<2&&cos(a)>.49)continue;
      box('head',sin(a)*r,1.198+row*.238,cos(a)*r-.052,.363,.365,.237,.108,['#a45420','#bb5b24','#cf732b'][row%3],[.1,a,.785]);
    }
  }
  box('head',0,2.337,-.055,.274,.262,.285,.097,'#e68639',[0,0,.785]);
  face({y:1.303,g:.166,z:.51,mz:.528,r:.089,base:'stern',brow:true,cz:.46,cy:1.208});
  arm(-1,[-.345,.825,.069],[-.5,.691,.246],'#749633','#af571f',.119);
  arm(1,[.346,.812,.057],[.486,.685,.259],'#749633','#af571f',.112);
  pivot('sword',[-.511,.683,.274],'left');
  drop('sword',-.525,.657,.273,.093,.552,.049,'#e79438',[0,0,PI-.55]);
  box('sword',-.535,.637,.285,.309,.081,.121,.039,gold,[0,0,-.55],'brass');
  pivot('shield',[.456,.713,.313],'right');
  for(let i=0;i<2;i++)box('shield',.489,.72,.34+i*.078,.487-i*.093,.515-i*.095,.121,.06,i?cocoa:gold,[0,.29,PI/4],i?'cloth':'brass');
  ball('shield',.526,.72,.478,.08,.081,.064,gold,0,'brass');
  return (b,{amp,a,open})=>{b.cape.rotation.x=.18*open;b.left.rotation.z=-1.59*open;b.sword.rotation.z=amp*a*.28;b.right.rotation.z=.33*open};
});
/* 푸루 • puru */
window.InnRacers.register('puru','푸루',function({K,T,PI,TAU,cos,sin,sides,lite,pivot,put,ball,box,line,torus,drop,boot,arm,bag,scarf,face,meta,gold,honey,cocoa,ink,cream,white,rose}){
  boot(.196,.139,.85);ball('root',0,.532,0,.462,.464,.388,'#cd8139',0,'cloth',1);
  pivot('head',[0,.965,0]);ball('head',0,1.27,-.095,.643,.545,.47,'#779328',0,'satin',1);
  ball('head',0,1.259,.109,.507,.429,.424,'#ffbc5e',0,'satin',1);
  for(const s of sides){
    for(let j=0;j<3;j++)drop('head',s*(.286+j*.04),1.71-j*.293,.135-j*.087,.209,.803-j*.055,.167,['#bbce33','#91b329','#719025'][j],[0,0,PI+s*.486]);
    ball('head',.192*s,1.665,.205,.339,.101,.26,s>0?'#94b328':'#c6d92d',-s*.227);
    arm(s,[.338,.628,.068].map((x,i)=>i?x:s*x),[s*.496,.518,.257],'#ba712b','#ffbe62',.134,{grip:s<0});
  }
  face({y:1.293,g:.199,r:.094,z:.506,mz:.526,cz:.429,cy:1.166,blush:'#f37b31'});scarf(.893,.419,'#f14426','#ff5828');
  pivot('grain',[.19,1.693,.026],'head');
  line('grain',[[.19,1.645,0],[.523,1.943,0],[.518,2.38,0],[.216,2.582,0]],.052,'#83a521');
  for(let j=0;j<10;j++){
    const q=j/9,x=.442-1.249*q,y=2.453-.513*q*q+.342*q;
    for(let s of [-1,1]){
      const a=1.1+q*.716+(s===1?-.49:.59);
      drop('grain',x,y,.013+j*.012,.125,.447,.106,s<0?'#f5931a':'#ffd248',[0,0,a]);
    }
  }
  return (b,{amp,open,a,t,still})=>{b.grain.rotation.z=still?0:.06*sin(t*2.5)+.208*amp*a;b.left.rotation.z=-1.29*open;b.right.rotation.z=open};
});
/* 으냉 • ginkgo */
window.InnRacers.register('ginkgo','으냉',function({K,T,PI,TAU,cos,sin,sides,lite,pivot,put,ball,box,line,torus,drop,boot,arm,bag,scarf,face,meta,gold,honey,cocoa,ink,cream,white,rose}){
  boot(.179,.143,.89);
  put('root',K.lathe([[0,.243],[.419,.247],[.43,.312],[.348,.759],[.309,.961],[0,1.05]],24),'#106360',[0,0,0],1,[0,0,0],'cloth');
  line('root',[[0,.263,.433],[0,.67,.37],[0,.973,.307]],.014,'#064346');
  for(const y of [.696,.825]){line('root',[[-.092,y,.367],[.092,y,.367]],.018,gold,'brass');for(const s of sides)ball('root',.092*s,y,.37,.034,.034,.034,gold,0,'brass')}
  torus('root',0,.58,0,.39,.029,'#c5662a');
  box('root',-.223,.393,.352,.127,.117,.035,.014,gold,[0,-.44,.79]);
  pivot('head',[0,1.112,0]);
  const nut=K.lathe([[0,1.001],[.28,1.04],[.463,1.154],[.547,1.35],[.564,1.565],[.517,1.824],[.421,2.017],[.3,2.175],[.155,2.258],[.061,2.282],[0,2.286]],lite?19:40);
  const p=nut.attributes.position;
  for(let i=0;i<p.count;i++)p.setX(i,p.getX(i)+.361*(p.getY(i)-1.45)**2-.041);nut.computeVertexNormals();
  put('head',nut,'#ffb417',[0,0,0],1,[0,0,0],'glaze',(c,x,y)=>c.lerp(new T.Color('#ffdd42'),K.smooth(1.39,2.3,y)));
  face({x:-.045,y:1.476,z:.536,g:.203,r:.102,mz:.546,my:1.323,base:'o',cz:.45,cy:1.387,blush:'#ff752f'});
  torus('root',0,1.036,0,.395,.109,cream,[PI/2,-.08,-.12],'cloth');
  pivot('ribbon',[-.279,1.026,-.12]);
  ball('ribbon',-.938,.823,-.24,.105,.093,.099,cream);line('ribbon',[[-.312,1.019,-.113],[-.636,.983,-.196],[-.786,.829,-.268],[-.941,.826,-.241]],.093,cream,'cloth');
  arm(-1,[-.294,.874,0],[-.485,.626,.271],'#17615a','#ffa653',.129,{grip:true});
  arm(1,[.284,.884,.014],[.534,.964,.357],'#17615a','#ffa653',.128);
  pivot('lantern',[.534,.963,.357],'right');
  torus('lantern',.534,.854,.376,.112,.026,cocoa,[0,0,0],'brass');
  for(const y of [.32,.75])box('lantern',.534,y,.38,.415,.075,.318,.033,'#99431a',[0,0,0],'brass');
  box('lantern',.534,.533,.38,.325,.415,.257,.054,'#ffae23',[0,0,0],'bright');
  for(let s of sides)for(let j of sides)line('lantern',[[.534+s*.15,.323,.38+j*.113],[.534+s*.15,.733,.38+j*.113]],.025,cocoa);
  box('lantern',.534,.529,.519,.176,.176,.02,.009,'#fff7a4',[0,0,PI/4],'bright');
  ball('lantern',.534,.251,.38,.046,.096,.044,gold);
  return (b,{amp,t,a,still,mode,open})=>{b.right.rotation.z=.168*open;b.ribbon.rotation.y=still?0:.35*sin(t*4);b.lantern.rotation.z=still?0:sin(t*5)*(.13+amp*.146);b.left.rotation.z=-.89*open};
});
/* 도도링 • acorn */
window.InnRacers.register('acorn','도도링',function({K,T,PI,TAU,cos,sin,sides,lite,pivot,put,ball,box,line,torus,drop,boot,arm,bag,scarf,face,meta,gold,honey,cocoa,ink,cream,white,rose}){
  boot(.28,.133,1);pivot('head',[0,.48,0]);
  ball('head',0,.919,0,.813,.798,.766,'#ba6b32',0,'satin',1,(c,x,y,z)=>c.multiplyScalar(.92+.08*sin(17*Math.atan2(x,z)+y*2)));
  face({y:1.059,z:.712,g:.273,r:.123,mz:.772,my:.904,blush:null,base:'plain'});
  for(let j=0;j<2;j++)ball('head',.43+j*.08,.966+.061*j,.659-.06*j,.026,.028,.023,cocoa);
  pivot('cap',[0,1.447,0],'head');
  for(let j=0;j<3;j++){
    const u=1-j*.221;
    ball('cap',0,1.435+j*.191,0,.956*u,.225,.917*u,['#613525','#864f2d','#a66735'][j],0,'satin',1);
    torus('cap',0,1.411+j*.191,0,.902*u,.058,'#754422');
  }
  line('cap',[[0,1.898,0],[.065,2.134,0],[.188,2.241,0],[.278,2.224,0]],.074,cocoa);
  for(let j of [-1,0,1])ball('cap',j*.458,j?1.765:2.0,j?.335:.212,.157,.074,.128,'#87a72e');
  line('head',Array.from({length:33},(_,i)=>{
    const a=i*TAU/32,y=.689-.295*sin(a),r=Math.sqrt(1-((y-.919)/.798)**2);
    return [.819*r*sin(a),y,.779*r*cos(a)];
  }),.063,'#d54025','cloth',36);
  box('head',-.215,.767,.758,.222,.18,.048,.024,gold,[0,-.15,-.3],'brass');
  box('head',-.215,.767,.788,.129,.083,.034,.014,cocoa,[0,-.15,-.3]);
  pivot('journal',[.525,.633,.522],'head');
  bag('journal',.562,.559,.555,1.014,'#ac2b21');
  box('journal',.503,.829,.554,.183,.22,.07,.018,'#a7b645',[0,.18,-.23]);box('journal',.667,.807,.561,.089,.299,.085,.02,cream,[0,.18,-.24]);
  line('journal',[[.543,.723,.615],[.563,.989,.618]],.026,'#ffb425');
  arm(-1,[-.641,.787,.22],[-.794,.701,.42],'#9b4d24','#d07d3d',.132,{grip:true});
  return (b,{a,amp,open})=>{b.cap.rotation.z=a*amp*.126;b.journal.rotation.z=.17*open;b.left.rotation.z=-open*.68};
});
/* 해바 • sunflower */
window.InnRacers.register('sunflower','해바',function({K,T,PI,TAU,cos,sin,sides,lite,pivot,put,ball,box,line,torus,drop,boot,arm,bag,scarf,face,meta,gold,honey,cocoa,ink,cream,white,rose}){
  boot(.177,.128,.803);
  ball('root',0,.532,0,.355,.411,.296,'#80a02c',0,'satin',1);
  put('root',K.lathe([[.34,.249],[.387,.272],[.32,.592],[.278,.819]],20),'#db7929',[0,0,0],1,[0,0,0],'cloth');
  box('root',0,.436,.359,.219,.158,.043,.019,'#fdab45',[-.15,0,0]);
  pivot('head',[0,1.21,0]);const y=1.706;
  for(let i=0;i<17;i++){
    let a=i/17*TAU;
    drop('head',.391*sin(a),y+.391*cos(a),.016,.156,.543,.128,i%2?'#ff9c12':'#ffca14',[.091,0,-a-.239]);
  }
  ball('head',0,y,.04,.568,.565,.299,'#793713',0,'satin',1);
  ball('head',0,y,.156,.476,.476,.266,'#ca641d',0,'satin',1);
  for(let i=0;i<28;i++){let a=i/28*TAU;ball('head',.483*sin(a),y+.483*cos(a),.21,.039,.045,.034,'#9c4716',0,'satin',2)}
  face({y:y+.03,g:.181,r:.08,z:.411,mz:.424,cz:.352,blush:'#f47c37'});
  for(let s of sides){
    drop('root',0,1.045,-.06,.216,.682,.137,'#608a25',[0,0,s*2.19]);
    arm(s,[.265*s,.679,.045],[s*.446,.553,.212],'#689a22','#8aba2f',.104)
  }
  pivot('pot',[.472,.538,.274],'right');
  torus('pot',.491,.449,.289,.121,.028,gold,[0,0,0],'brass');
  box('pot',.489,.294,.276,.34,.279,.281,.067,'#298285');
  line('pot',[[.574,.255,.283],[.718,.336,.293],[.851,.5,.265]],.055,'#237177');
  ball('pot',.844,.489,.265,.079,.051,.068,gold,-.726,'brass');
  return (b,{open,a,amp})=>{b.pot.rotation.z=-.52*open;b.left.rotation.z=-1.1*open;b.head.rotation.z-=.17*amp*a};
});
/* 덕철이 • duck */
window.InnRacers.register('duck','덕철이',function({K,T,PI,TAU,cos,sin,sides,lite,pivot,put,ball,box,line,torus,drop,boot,arm,bag,scarf,face,meta,gold,honey,cocoa,ink,cream,white,rose}){
  for(let s of sides)ball('root',s*.232,.109,.064,.211,.114,.247,'#ffae19');
  ball('root',0,.71,-.01,.636,.641,.578,'#fffcf4',0,'cloth',1);
  pivot('head',[0,1.04,0]);ball('head',0,1.369,.063,.704,.648,.648,'#fffbf4',0,'satin',1);
  line('head',[[0,1.919,.114],[-.038,2.061,.08],[.114,2.169,.026],[.132,2.254,0]],.065,white);
  ball('head',.13,2.243,0,.067,.077,.066,white);
  face({base:'sleepy',g:.253,y:1.418,z:.668,mz:.712,my:1.285,r:.119,cz:.592,cy:1.287,blush:'#ff8c76',beak:'duck'});
  for(let s of sides){
    const k=s===-1?'left':'right';
    pivot(k,[s*.483,.929,.08]);ball(k,s*.591,.734,.26,.194,.342,.184,white,s*.364,'satin',1);
    if(s===-1)meta.grip={k,at:[-.68,.718,.367]};
  }
  bag('root',.58,.652,-.18,1.78);
  line('root',[[.747,.601,.15],[.738,1.04,.124],[.483,1.069,.238],[.423,.675,.423],[.672,.385,.298],[.826,.559,.138]],.066,'#95421c','cloth',19);
  return (b,{open,a,amp})=>{b.left.rotation.z=-open*1.82;b.right.rotation.z=.16*amp*a;b.head.rotation.y*=1.46};
});
/* 햄토리 • hamster */
window.InnRacers.register('hamster','햄토리',function({K,T,PI,TAU,cos,sin,sides,lite,pivot,put,ball,box,line,torus,drop,boot,arm,bag,scarf,face,meta,gold,honey,cocoa,ink,cream,white,rose}){
  for(const s of sides)ball('root',s*.219,.073,.095,.145,.079,.139,'#ed8761');
  ball('root',0,.454,0,.427,.439,.363,'#ffb033',0,'satin',1);
  ball('root',0,.429,.113,.343,.351,.311,cream,0,'satin',1);
  pivot('cape',[0,.806,-.096]);ball('cape',0,.547,-.238,.513,.383,.194,'#56751f');
  scarf(.715,.369,'#648126',gold,.965);
  pivot('head',[0,.927,0]);ball('head',0,1.302,.025,.721,.604,.568,'#ffa12b',0,'satin',1);
  ball('head',0,1.114,.178,.626,.381,.413,cream,0,'satin',1);
  for(let s of sides){
    ball('head',s*.547,1.784,.052,.261,.264,.155,'#ffa531',0,'satin',1);
    ball('head',s*.547,1.784,.119,.194,.193,.119,'#ff9180');
    for(let i of sides)line('head',[[s*.409,1.194,.532],[s*.612,1.196+.062*i,.421]],.013,cocoa);
    arm(s,[s*.333,.574,.129],[s*.457,.479,.303],'#ec8424','#fba074',.105,{grip:s>0});
  }
  box('head',0,1.641,.502,.175,.175,.076,.037,cream,[-.37,0,.785]);
  drop('head',-.062,1.758,.04,.112,.348,.13,'#ffb021',[0,0,-.45]);
  face({y:1.351,g:.26,r:.15,z:.572,mz:.598,my:1.132,blush:null});
  ball('head',0,1.203,.602,.052,.041,.032,'#dd5a52');
  pivot('foil',[-.474,.456,.319],'left');
  ball('foil',-.536,.531,.355,.133,.089,.133,gold,.692,'brass');
  line('foil',[[-.52,.501,.355],[-.986,1.182,.381]],.02,'#d0e8f0','brass');
  ball('foil',-.986,1.182,.381,.036,.036,.036,gold);
  return (b,{amp,open,a})=>{b.left.rotation.z=-.27*open;b.right.rotation.z=open;b.foil.rotation.z=-.28*amp*a;b.cape.rotation.x=.26*open};
});
/* 버서 • mushroom */
window.InnRacers.register('mushroom','버서',function({K,T,PI,TAU,cos,sin,sides,lite,pivot,put,ball,box,line,torus,drop,boot,arm,bag,scarf,face,meta,gold,honey,cocoa,ink,cream,white,rose}){
  boot(.22,.125,.879);
  pivot('head',[0,.594,0]);
  ball('head',0,.731,0,.502,.653,.469,'#ffe4ac',0,'satin',1);
  scarf(.56,.451,'#86a82d','#819831',.764);
  pivot('cap',[0,1.17,-.029],'head');
  const hat=K.lathe([[0,-.127],[.585,-.124],[.947,-.053],[1.031,.027],[1.02,.159],[.939,.336],[.793,.484],[.616,.608],[.389,.676],[0,.71]],lite?19:45);
  put('cap',hat,'#a74f21',[0,1.23,0],1,[0,0,.191],'satin',(c,x,y,z)=>{if(y<1.268+.182*x)c.set('#faaf64')});
  const rim=Array.from({length:48},(_,i)=>[1.016*cos(.191)*cos(i*TAU/47),1.242+1.016*sin(.191)*cos(i*TAU/47),1.016*sin(i*TAU/47)]);
  line('cap',rim,.043,'#713618','satin',54);
  for(let j=0;j<7;j++){
    let a=j*TAU/7+.28;
    const coords=[[.058,.72],[.43,.689],[.621,.619],[.818,.513],[.94,.365],[1.036,.224]];
    line('cap',coords.map(([r,h],i)=>{let x=r*sin(a+(i%2?.059:-.061));return [x*.982-h*.19,1.23+h*.982+x*.19,r*cos(a+(i%2?.059:-.061))]}),.021,'#ffdf94','cloth',12);
  }
  face({y:.901,g:.201,r:.097,z:.421,mz:.471,my:.757,cz:.369,cy:.773,blush:'#f89e64'});
  bag('root',-.336,.583,-.324,1.17);
  for(let s of sides)arm(s,[s*.357,.61,.147],[s*.535,.496,.375],cream,'#ffdd99',.12,{grip:s<0});
  pivot('scroll',[.518,.5,.391],'right');
  box('scroll',.523,.474,.468,.416,.541,.058,.026,'#ffdf89',[0,.13,-.263]);
  line('scroll',[[.417,.774,.469],[.786,.671,.436]],.057,'#f6bb50');
  line('scroll',[[.389,.327,.547],[.557,.463,.535],[.64,.572,.511]],.013,cocoa);
  for(let s of sides)line('scroll',[[.42+s*.061,.298,.552],[.42-s*.061,.394,.552]],.015,rose);
  return (b,{amp,a,open})=>{b.left.rotation.z=-.576*open;b.right.rotation.z=.167*open;b.cap.rotation.z=amp*a*.094};
});
/* 여울 • lily */
window.InnRacers.register('lily','여울',function({K,T,PI,TAU,cos,sin,sides,lite,pivot,put,ball,box,line,torus,drop,boot,arm,bag,scarf,face,meta,gold,honey,cocoa,ink,cream,white,rose}){
  for(let s of sides)ball('root',s*.346,.084,.164,.18,.086,.183,'#ffc329');
  pivot('head',[0,.47,0]);ball('head',0,.611,0,.809,.543,.583,'#b1cf55',0,'satin',1);
  for(let s of sides)for(let j=0;j<2;j++)ball('head',s*(.557+j*.08),.635-j*.138,.429-j*.074,.077,.081,.027,'#779638',[0,s*.42,0]);
  face({y:.673,z:.562,g:.233,r:.083,mz:.591,my:.555,cz:.504,cy:.59,blush:'#ff9951'});
  pivot('pad',[0,.961,-.26],'head');
  line('pad',[[0,.961,-.26],[0,1.286,-.169]],.082,'#43862a');
  const R=.997,f=(a,r)=>[R*r*sin(a),1.22+.205*r+.258*r*sin(a)-.363*r*cos(a),R*r*cos(a)-.06];
  put('pad',K.surface(42,6,(u,v)=>f(.31+u*(TAU-.486),v)),'#88b52b');
  let rim=Array.from({length:36},(_,i)=>f(.31+(TAU-.486)*i/35,1));rim.push(f(0,0),rim[0]);
  line('pad',rim,.033,'#bcd74c','satin',50);
  for(let i=0;i<9;i++){let a=.31+(TAU-.486)*i/8;line('pad',[f(a,.036),f(a,.931)],.018,'#d4ea68')}
  pivot('oar',[0,.377,.641]);
  line('oar',[[-.733,.361,.665],[.712,.389,.662]],.041,'#b26524');
  box('oar',.831,.388,.653,.559,.173,.088,.043,'#df913b',[0,0,.035]);
  for(let s of sides)ball('oar',s*.292,.395,.614,.113,.113,.118,'#accb39');
  return (b,{a,amp,open})=>{b.pad.rotation.z=.084*a*amp;b.oar.rotation.z=.341*amp*a;b.oar.position.y+=.092*open};
});
/* 보송 • peach */
window.InnRacers.register('peach','보송',function({K,T,PI,TAU,cos,sin,sides,lite,pivot,put,ball,box,line,torus,drop,boot,arm,bag,scarf,face,meta,gold,honey,cocoa,ink,cream,white,rose}){
  pivot('head',[0,.418,.05]);
  ball('head',0,.917,0,.705,.697,.661,'#ffb08a',0,'satin',1);
  pivot('sprout',[0,1.58,0],'head');
  drop('sprout',0,1.569,.046,.101,.359,.087,'#905124',[0,0,-.68]);
  face({y:.972,z:.628,r:.116,g:.264,mz:.672,my:.811,cz:.565,cy:.838,base:'o',blush:'#ff8173'});
  ball('root',0,.25,0,1.05,.249,.932,cream,0,'cloth',1);
  for(let j=0;j<15;j++){
    const a=j*TAU/15;
    ball('root',.901*sin(a),.273+.053*cos(j*2.3),.723*cos(a),.313,.188,.207,j%2?white:'#ffefd8',[.02,a,.222],'cloth');
  }
  for(let s of sides){
    arm(s,[.387*s,.589,.393],[s*.43,.522,.705],'#ff9774','#ffb08a',.135,{grip:s<0});
    drop('root',s*.89,.234,0,.112,.444,.165,white,[0,0,-s*.738],'cloth');
  }
  return (b,{a,amp,open})=>{b.sprout.rotation.z=.46*a*amp;b.left.rotation.z=-.47*open;b.right.rotation.z=.55*open;b.head.position.y+=.115*open};
});
/* 미연 • miyo */
window.InnRacers.register('miyo','미연',function({K,T,PI,TAU,cos,sin,sides,lite,pivot,put,ball,box,line,torus,drop,boot,arm,bag,scarf,face,meta,gold,honey,cocoa,ink,cream,white,rose}){
  pivot('head',[0,.25,.578]);ball('head',0,.408,.616,.431,.353,.248,'#ffd033',0,'glaze',1);
  face({y:.416,z:.851,r:.064,g:.144,my:.328,mz:.867,cz:.795,blush:'#ffa337'});
  for(const s of sides)ball('root',s*.213,.087,.787,.158,.092,.159,'#ffd138');
  ball('root',0,.447,-.098,1.03,.443,.736,'#758116',0,'glaze',1);
  for(let j=0;j<3;j++){
    let k='kelp'+j;
    pivot(k,[0,.169,.23-j*.32]);
    function frill(u,v){
      let p=u*PI,q=sin(p);
      return [(1.002+j*.116-.22*v)*cos(p),.129+(.672+j*.358)*q**1.08*(.88+.10*cos(u*10*PI+j*.73)-.71*v*v)+.081*cos(u*8*PI+v*2.4),(.852-j*.346-.78*v)-.121*cos(u*10*PI+j*.73)+.018*q];
    }
    put(k,K.surface(lite?24:44,5,(u,v)=>{
      let [x,y,z]=frill(u,0);return [x*(1-.082*v),y*(1-.39*v)+.057*v,z-.24*v];
    }),['#c6bd13','#a6a914','#879607'][j]);
    put(k,K.surface(lite?22:44,9,frill),['#b4b117','#908e13','#79810d'][j]);
    line(k,Array.from({length:34},(_,i)=>frill(i/33,0)),.043,'#ffbc12','glaze',lite?23:48);
    for(let s of sides)ball(k,s*(.94+.109*j),.17,.752-j*.336,.168,.144,.297,j===1?'#959512':'#afb518');
  }
  return (b,{a,amp,t,still,open})=>{for(let j=0;j<3;j++)b['kelp'+j].rotation.z=still?0:(.028+.102*amp)*sin(4*t+j*.8);b.head.position.y+=.087*open};
});
/* 차무새 • chamusae */
window.InnRacers.register('chamusae','차무새',function({K,T,PI,TAU,cos,sin,sides,lite,pivot,put,ball,box,line,torus,drop,boot,arm,bag,scarf,face,meta,gold,honey,cocoa,ink,cream,white,rose}){
  for(let s of sides){
    line('root',[[s*.188,.305,.082],[s*.188,.068,.032]],.041,cocoa);
    for(let j of [-1,0,1])line('root',[[s*.188,.061,.039],[s*.188+.088*j,.03,.241]],.024,'#d77c33')
  }
  ball('root',0,.687,-.051,.558,.60,.493,'#af5c23',0,'satin',1);
  ball('root',0,.693,.108,.486,.544,.431,'#ffe1a1',0,'satin',1);
  scarf(.986,.452,'#4b9294','#54afb1',.851);
  pivot('head',[0,1.115,.083]);
  ball('head',0,1.447,.06,.573,.53,.534,'#944621',0,'satin',1);
  ball('head',0,1.296,.164,.532,.348,.469,cream,0,'satin',1);
  for(let s of sides){
    ball('head',s*.376,1.278,.492,.079,.067,.043,cocoa,[0,s*.38,0]);
    const k=s===-1?'left':'right';pivot(k,[s*.431,.821,.026]);
    ball(k,s*.472,.667,-.051,.179,.381,.386,'#90401c',[.621,0,s*.247]);
    for(let j=0;j<3;j++)ball(k,s*(.495+.038*j),.725-.102*j,.164-.048*j,.129,.187,.123,j===1?'#f6b363':'#ba602b',s*.384);
    drop('root',0,.559,-.278,.136,.681,.151,cocoa,[-1.682,0,s*.248]);
  }
  meta.grip={k:'left',at:[-.548,.59,.198]};
  face({y:1.461,z:.572,g:.197,r:.097,beak:'sparrow',blush:null,mz:.635,my:1.33});
  line('root',[[.248,1.012,.312],[.401,.919,.41],[.565,1.006,.395]],.045,'#378284','cloth');
  return (b,{a,amp,open})=>{b.head.rotation.z+=.131;b.left.rotation.z=-open*1.543;b.right.rotation.z=open*1.543};
});
/* 지눅 • jinuk */
window.InnRacers.register('jinuk','지눅',function({K,T,PI,TAU,cos,sin,sides,lite,pivot,put,ball,box,line,torus,drop,boot,arm,bag,scarf,face,meta,gold,honey,cocoa,ink,cream,white,rose}){
  ball('root',0,.137,0,1.342,.136,.818,'#986254',0,'glaze',1);
  pivot('head',[0,.269,0]);const mud=new T.SphereGeometry(1,lite?16:30,lite?12:20),p=mud.attributes.position;
  for(let i=0;i<p.count;i++)if(p.getY(i)<0)p.setY(i,p.getY(i)*.53);
  mud.computeVertexNormals();put('head',mud,'#b87d70',[0,.338,-.035],[.972,.569,.773],[0,0,0],'glaze');
  for(let s of sides){
    ball('root',s*.772,.249,.076,.403,.285,.446,'#a7695b',0,'glaze');
    let k=s<0?'left':'right';pivot(k,[.671*s,.237,.32]);
    ball(k,.599*s,.202,.674,.267,.172,.224,'#ba7f72',0,'glaze');
    for(let j of [-1,0,1])ball(k,.598*s+.147*j,.168,.793-.044*Math.abs(j),.113,.116,.152,'#bf877b');
  }
  face({y:.431,z:.694,g:.31,r:.128,mz:.753,my:.289,cz:.671,cy:.322,base:'sleepy',blush:'#fa8972'});
  pivot('towel',[0,.838,0],'head');
  for(let i of [-1,1])box('towel',0,.939+i*.057,0,.794,.174,.472,.079,'#fff0d1',[0,-.096,.058],'cloth');
  return (b,{amp,open,a})=>{b.head.scale.y=1+.074*open;b.towel.rotation.z=.128*amp*a;b.left.position.y+=.058*open;b.right.position.y+=.058*(amp-open)};
});
/* 굴이 • todok */
window.InnRacers.register('todok','굴이',function({K,T,PI,TAU,cos,sin,sides,lite,pivot,put,ball,box,line,torus,drop,boot,arm,bag,scarf,face,meta,gold,honey,cocoa,ink,cream,white,rose}){
  const green='#8bc928';
  ball('root',0,.829,.012,.389,.497,.334,green,0,'satin',1);
  ball('root',0,.823,.083,.336,.429,.308,'#fff3a4',0,'satin',1);
  pivot('head',[0,1.278,0]);
  ball('head',0,1.588,.037,.703,.449,.562,green,0,'satin',1);
  ball('head',0,1.522,.222,.584,.308,.418,'#fff2a4',0,'satin',1);
  for(let s of sides){
    ball('head',s*.338,1.934,.169,.288,.306,.292,green,0,'satin',1);
    ball('head',s*.338,1.94,.285,.234,.244,.199,'#ffb624',0,'glaze',1);
    ball('head',s*.078,1.697,.607,.022,.022,.025,'#4d7b18');
    ball('head',s*.539,1.69,.402,.068,.05,.026,'#589222',[0,s*.46,0]);
    arm(s,[s*.387,.949,.011],[s*.559,.621,.274],green,'#96ce23',.121,{grip:s<0});
    line('root',[[s*.24,.591,.016],[s*.371,.424,.133],[s*.207,.244,.083],[s*.268,.071,.031]],.096,green);
    for(let j of [-1,0,1]){
      line('root',[[s*.268,.09,.041],[s*.311+j*.147,.061,.272]],.056,green);
      ball('root',s*.311+j*.147,.061,.272,.075,.061,.076,'#a4cc28');
    }
  }
  face({y:1.953,g:.338,z:.479,r:.15,mz:.649,my:1.527,blush:null});
  pivot('cape',[0,1.223,-.127]);
  put('cape',K.lathe([[.558,.891],[.541,.955],[.386,1.183],[.294,1.221]],24),'#ffbb12',[0,0,-.131],1,[0,0,0],'cloth');
  scarf(1.175,.436,'#ffa618',gold,.874);
  line('root',[[-.236,1.105,.398],[.03,.918,.433],[.341,.676,.313]],.043,cocoa,'cloth');
  bag('root',.314,.612,.357,.897);
  return (b,{open,a,amp})=>{b.cape.rotation.x=.112*open;b.left.rotation.z=-1.12*open;b.right.rotation.z=.81*(amp-open*.72)};
});
