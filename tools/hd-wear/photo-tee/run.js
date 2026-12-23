// photo3.py가 부르는 창구. node run.js <일> <JSON>
const fs=require('fs'),path=require('path'),C=require('./core.js'),[,,job,arg]=process.argv,o=JSON.parse(arg),say=v=>process.stdout.write(JSON.stringify(v));
try{
  if(job==='photo'){
    const b=fs.readFileSync(o.file),r=C.design({w:o.w,h:o.h,d:new Uint8ClampedArray(b.buffer,b.byteOffset,b.length)},{box:o.box||undefined,mode:o.mode||undefined,colours:o.colours,print:o.print}),d=r.design;
    say({sure:r.A.sure,box:r.box.map(v=>+v.toFixed(3)),mode:r.mode,body:d.body,sleeve:d.sleeve,collar:d.collar,pal:d.front&&d.front.pal,code:C.encode(d,o.name||'')});
  }else if(job==='check'){const r=C.decode(o.code);say({name:r.name,code:C.encode(r.design,r.name)})}
  else if(job==='paint'){
    const T=C.load(JSON.parse(fs.readFileSync(path.join(__dirname,(o.kit||'base')+'.json'),'utf8'))),d=C.decode(o.code).design,ink=C.painter(d,T),group={},sheets={};
    for(const n of Object.keys(T.frames)){const m=n.match(/^(.+)-(\d+)$/);(group[m?m[1]:n]||=[]).push(n)}
    for(const [p,names] of Object.entries(group)){
      const cols=T.sheets?.[p]?.[1]||names.length,W=cols*256,H=Math.ceil(names.length/cols)*256,out=new Uint8Array(W*H*4);
      names.forEach((n,k)=>C.paint(T,n,d,out,W,k%cols*256,Math.floor(k/cols)*256,ink));fs.writeFileSync(path.join(o.out,p+'.rgba'),out);sheets[p]=[W,H]}
    say({sheets});
  }else if(job==='dye'){
    const T=C.load(JSON.parse(fs.readFileSync(o.kit,'utf8'))),d=C.decode(o.code).design,ink=C.painter(d,T);
    Object.keys(T.frames).forEach((n,k)=>{const out=new Uint8Array(512*512*4);C.paint(T,n,d,out,512,0,0,ink);fs.writeFileSync(path.join(o.out,k+'.rgba'),out)});say({});
  }else throw new Error('모르는 일: '+job);
}catch(e){console.error(e.message);process.exit(1)}
