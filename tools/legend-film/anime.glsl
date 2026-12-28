// 원화 한 장으로 만드는 만화 영화 컷. 좌표는 원화(1920x1200, 위가 0)를 쓴다.
uniform sampler2D uTex2; // uTex0 원화 두 배, uTex1 (앞뒤, 사람, 뱀), uTex2 문
#define CAM uK[0]   // 가운데 x,y, 한 화면 너비, 기울기
#define MOVE uK[1]  // 앞뒤 어긋남 x,y, 확대 번짐, 어둠(그림자 몸)
#define EYES uK[2]  // 사람 눈이 드러난 정도, 눈빛, 뱀 눈이 드러난 정도, 뱀 눈빛
#define FX uK[3]    // 지팡이 빛, 번개, 집중선, 먹선
#define DOOR uK[4]  // 문 있음, 열린 정도, 새는 빛, 흔들림
#define LOOK uK[5]  // 밝기, 색 뒤집기, 물든 정도, 섬광
#define WIPE uK[6]  // 다음 컷이 갈라 들어온 정도, 기울기, 불티, 안개
#define FACE uK[7]  // 얼굴 위쪽에 진 그늘
vec3 lin(vec3 c){return pow(c,vec3(2.2));}
vec3 undo(vec3 y){y=min(y,vec3(.985));vec3 a=2.43*y-2.51,b=.59*y-.03,c=.14*y;return (-b-sqrt(max(b*b-4.*a*c,0.)))/(2.*a)/.8;} // 마지막 색 보정을 거꾸로 풀어 원화 색을 지킨다
vec2 uv(vec2 p){return vec2(p.x/1920.,1.-p.y/1200.);}
vec3 art(vec2 p){return texture(uTex0,uv(p)).rgb;}
float lum(vec3 c){return dot(c,vec3(.3,.59,.11));}
float bolt(vec2 p,float sd){float x=0.,a=.13,f=3.;for(int i=0;i<4;i++){x+=a*(vn2(vec2(p.x*f+sd*9.,floor(uT*15.)*3.7+sd+float(i)*3.))-.5)*2.;a*=.55;f*=2.2;}return abs(p.y-x*smoothstep(0.,.15,p.x));}
float oval(vec2 p,vec2 c,vec2 r,float a){vec2 q=(p-c)*rot(a);return smoothstep(1.12,.72,length(q/r));}
vec3 paint(vec2 p,out vec3 m){
 vec2 o=vec2(0);for(int i=0;i<4;i++){float d=textureLod(uTex1,uv(p+o),1.).r;o=MOVE.xy*(d-.55);}p+=o;m=texture(uTex1,uv(p)).rgb;
 // 옷자락과 망령이 조금씩 흔들린다
 float w=1.-smoothstep(.0,.5,m.g+m.b);p+=w*3.2*vec2(sin(p.y*.021+uT*3.1),cos(p.x*.017+uT*2.3));p.y+=m.g*smoothstep(560.,900.,p.y)*2.2*sin(p.x*.02+uT*2.6);p.y+=m.b*2.*sin(uT*2.2+p.x*.004);
 vec3 c=art(p);
 return c;}
void main(){
 rs=pcg(uint(gl_FragCoord.x)+pcg(uint(gl_FragCoord.y)+pcg(uint(uSeed)*9781u+17u)));vec2 j=vec2(rnd(),rnd())-.5;
 vec2 s=(gl_FragCoord.xy+j-.5*uRes)/uRes.x;s.y=-s.y;vec2 s0=s; // 화면 -.5~.5
 float tw=floor(uT*12.);                                       // 만화처럼 초당 12번만 바뀌는 것들
 if(MOVE.z!=0.)s*=1.-MOVE.z*rnd();                             // 확대하며 번지는 느낌
 float ci=cos(CAM.w),si=sin(CAM.w);vec2 p=CAM.xy+mat2(ci,si,-si,ci)*s*CAM.z,p0=p;
 float px=CAM.z/uRes.x;vec3 m,c=paint(p,m);float fig=max(m.g,m.b);
 // 그림자 몸: 어두운 데는 먹으로 가라앉고 빛을 받은 가장자리만 남는다
 {float l=lum(c);vec3 dk=mix(vec3(.004,.018,.022),vec3(.10,.95,.62),smoothstep(.42,.80,l)*.75)*mix(1.,.55,smoothstep(.25,.05,c.g-c.r));vec3 raw=c;c=mix(c,mix(c*vec3(.35,.6,.55),dk,fig),MOVE.w);
  // 뱀의 눈은 어둠 속에서 혼자 켜진다
  float se=oval(p,vec2(1437,111),vec2(42,34),0.);c=mix(c,raw*mix(.03,1.12,EYES.z),se*max(1.-EYES.z,step(.01,MOVE.w)));
  // 얼굴 위쪽 그늘. 눈만 따로 드러난다
  if(FACE.x>0.){float sh=max(m.g,oval(p,vec2(1172,440),vec2(52,66),0.))*smoothstep(26.,-22.,p.y-(470.-.07*(p.x-880.)+.0009*(p.x-985.)*(p.x-985.)))*smoothstep(1290.,1230.,p.x);c=mix(c,raw*vec3(.05,.085,.10)+vec3(.0,.012,.014),sh*FACE.x);
   float e=max(oval(p,vec2(893,450),vec2(50,30),-.18),oval(p,vec2(1055,411),vec2(56,33),.5));c=mix(c,raw*1.1,e*EYES.x*FACE.x);}}
 // 눈빛
 if(EYES.y>0.)for(int i=0;i<2;i++){vec2 q=p-(i==0?vec2(896,451):vec2(1053,417));q*=rot(i==0?-.1:.35);float r=length(q*vec2(1.,1.35));float I=EYES.y;c+=vec3(.25,1.,.75)*(exp(-r*.055)*.55+exp(-r*r*.006)*.9)*I;c+=vec3(.55,1.,.85)*exp(-abs(q.y)*.34)*exp(-abs(q.x)*.011)*max(I-.35,0.)*1.1;}
 if(EYES.w>0.){vec2 q=p-vec2(1437,111);float r=length(q);c+=vec3(1.,.66,.12)*(exp(-r*.03)*.40+exp(-abs(q.y)*.30)*exp(-abs(q.x)*.010)*.9)*EYES.w;}
 // 지팡이 끝
 {vec2 q=p-vec2(176,106);float r=length(q),I=FX.x;c+=vec3(.20,1.,.62)*(exp(-r*.0075)*.40+exp(-r*.03)*.9)*I+vec3(.9,1.,.95)*exp(-r*.085/max(.35,I*.6))*I*1.3;float st=max(exp(-abs(q.x)*.16)*exp(-abs(q.y)*.012),exp(-abs(q.y)*.16)*exp(-abs(q.x)*.008));c+=vec3(.7,1.,.9)*st*I*.9;
  if(FX.y>0.)for(int e=0;e<6;e++){float an=float(e)*1.05+h11(tw+float(e)*3.)*1.3;vec2 v=q/430.*rot(an);if(v.x>0.&&v.x<1.){float b=bolt(v,float(e)+tw*.31);float wd=.010*(1.-v.x);c=mix(c,vec3(.92,1.,.96),smoothstep(wd+.006,wd,b)*FX.y);c+=vec3(.1,1.,.55)*exp(-b*38.)*(1.-v.x)*.55*FX.y;}}}
 // 먹선 컷: 두 가지 색으로만 남긴다
 if(FX.w>0.){float e=0.;vec2 h=vec2(max(px*1.6,1.6),0.);float l=lum(art(p));e=abs(lum(art(p+h.xy))-lum(art(p-h.xy)))+abs(lum(art(p+h.yx))-lum(art(p-h.yx)));vec3 ink=mix(vec3(.0,.03,.035),vec3(.40,1.,.72),smoothstep(.36,.40,l));ink=mix(ink,vec3(.94,1.,.97),smoothstep(.62,.66,l));ink=mix(ink,l>.38?vec3(0,.03,.03):vec3(.5,1.,.8),smoothstep(.16,.24,e));c=mix(c,ink,FX.w);}
 // 바탕 안개
 if(WIPE.w>0.){float n=fbm2(s*vec2(3.,5.)+vec2(uT*.35,-uT*.1)+fbm2(s*4.-uT*.2));c=mix(c,vec3(.03,.42,.30)*(.35+1.1*n),smoothstep(.35,.8,n+s.y*.9)*WIPE.w);}
 // 집중선: 끝이 뾰족한 쐐기
 if(FX.z>0.){float a=atan(s0.y,s0.x)/6.2832*120.,k=floor(a),h=h11(k*1.7+tw*7.3),r=length(s0*vec2(1.,1.25));float in_=mix(.62,.27,h)*mix(1.4,1.,FX.z),wd=(r-in_)*1.3;float l=h>.45?smoothstep(.05,-.05,abs(fract(a)-.5)-wd):0.;c=mix(c,h>.75?vec3(.85,1.,.95):vec3(.0,.05,.05),l*FX.z);}
 // 불티: 마름모 조각
 for(int i=0;i<34;i++){float f=float(i),h=h11(f+.3),h2=h11(f*1.9+7.),z=.5+1.6*h2*h2;vec2 v=vec2(mod(h*9.7+uT*(.10+.16*h2)*z,1.2)-.6,.42-mod(h2*7.3+uT*(.10+.22*h)*z,.84));v.x+=.02*sin(uT*3.+f);vec2 e=(s0-v)*rot(h*6.+uT*3.*(h2-.5));float d=abs(e.x)*2.2+abs(e.y);c+=(h2>.86?vec3(1.,.72,.2):vec3(.45,1.,.75))*smoothstep(.0052*z,.0022*z,d)*WIPE.z;}
 c*=LOOK.x;
 // 문: 게임의 여관 문이 양쪽으로 열린다
 if(DOOR.x>0.){vec2 q=s0;float z=1.+.10*DOOR.y;q=q/z+vec2(0.,DOOR.w*.012);float sd=q.x<0.?-1.:1.,a=DOOR.y*1.45,hx=.402; // 돌쩌귀 자리
  float xx=hx-abs(q.x);                     // 돌쩌귀에서 잰 화면 거리
  float D=1.15,X=xx*D/(D*cos(a)-xx*sin(a)); // 원근으로 접힌 문에서의 위치
  float k=1.+X*sin(a)/D*1.;vec3 dr=vec3(0);float cover=0.;
  if(xx<0.){dr=texture(uTex2,uv(vec2(960,600)+q*1920.)).rgb;cover=1.;}
  else if(X>=0.&&X<=hx){vec2 t=vec2(sd*(hx-X),q.y/k);dr=texture(uTex2,uv(vec2(960,600)+t*1920.)).rgb*mix(1.,.45,sin(a));cover=1.;dr+=vec3(.1,.9,.55)*exp(-(hx-X)*26.)*DOOR.z*.6;}
  float seam=exp(-abs(q.x)*mix(260.,60.,sat(DOOR.z)))*(1.-smoothstep(.0,.3,DOOR.y));vec3 inside=c+vec3(.10,.85,.55)*exp(-abs(q.x)*6.)*(1.-smoothstep(.2,1.,DOOR.y))*.9;
  c=mix(inside,dr*(.62+.5*DOOR.z),cover);c+=vec3(.35,1.,.75)*seam*DOOR.z*1.6;
  float ray=vn2(vec2(atan(q.y,q.x)*9.,uT*1.2));c+=vec3(.10,.9,.55)*ray*exp(-length(q)*3.2)*DOOR.z*.55*(1.-smoothstep(.5,1.,DOOR.y));}
 if(LOOK.z>0.)c=mix(c,vec3(.12,1.,.65)*lum(c)*1.35,LOOK.z);
 // 비스듬히 갈라 들어오는 띠
 if(WIPE.x>0.){float x=s0.x+s0.y*.55*WIPE.y,e=(1.6-3.2*WIPE.x*.5)-.8;float d=x-e;c=mix(c,vec3(.0,.02,.025),smoothstep(-.004,.004,d));c=mix(c,vec3(.55,1.,.8),smoothstep(.007,.004,abs(d)));c+=vec3(.1,1.,.55)*exp(-abs(d)*24.)*.5;}
 c=mix(c,1.-c.grb,LOOK.y);c=mix(c,vec3(.93,1.,.97),sat(LOOK.w));
 outColor=vec4(undo(lin(sat(c))),1);}
