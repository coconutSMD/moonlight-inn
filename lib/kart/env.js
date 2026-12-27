// 반짝이는 표면에 비칠 하늘과 땅
window.kartEnv=function(renderer){
  const T=window.KartKit,s=new T.Scene(),add=(geo,color,at,k=1)=>{const m=new T.Mesh(geo,new T.MeshBasicMaterial({color:new T.Color(color).multiplyScalar(k),side:T.DoubleSide}));m.position.set(...at);m.lookAt(0,0,0);s.add(m);return m;};
  const dome=new T.SphereGeometry(50,32,20),c=[],p=dome.attributes.position,a=new T.Color('#4aa3e6'),b=new T.Color('#eaf7ff'),g=new T.Color('#8f9a63'),o=new T.Color();
  for(let i=0;i<p.count;i++){const y=p.getY(i)/50;if(y<-.03)o.copy(g).multiplyScalar(.55+.3*(1+y));else o.copy(b).lerp(a,Math.min(1,y*1.7));c.push(o.r,o.g,o.b);}
  dome.setAttribute('color',new T.Float32BufferAttribute(c,3));s.add(new T.Mesh(dome,new T.MeshBasicMaterial({vertexColors:true,side:T.BackSide})));
  add(new T.PlaneGeometry(26,12),'#ffffff',[-22,30,-18],6);add(new T.PlaneGeometry(14,30),'#ffffff',[34,18,10],2.4);add(new T.CircleGeometry(7,24),'#fff2d0',[10,38,24],5);
  const gen=new T.PMREMGenerator(renderer),t=gen.fromScene(s,.03).texture;gen.dispose();return t;
};
