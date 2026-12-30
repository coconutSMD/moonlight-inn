// 직원 스킬 이펙트: 그림과 목록, 보기 차례, 놓는 자리, 공개판 제외. 실행: node tools/test-staff-fx.js
const assert = require('node:assert/strict');
const crypto = require('node:crypto');
const fs = require('node:fs');
const path = require('node:path');

const root = path.join(__dirname, '..');
const html = fs.readFileSync(path.join(root, 'dev/index.html'), 'utf8');
const part = html.match(/function placeStaffFx[\s\S]*?(?=\nfunction staffFxBody)/)[0];
const buffs = html.match(/const STAFF_FX_BUFFS=\[[\s\S]*?\n\];/)[0];
const shows = html.match(/const STAFF_FX_SHOWS=\[[\s\S]*?\n\];/)[0];
const plan = html.match(/function staffFxPlan[\s\S]*?\n\}\n/)[0];
const {place, SHOWS, staffFxPlan} = new Function(`${part}\n${buffs}\n${shows}\n${plan}
  return {place:placeStaffFx,SHOWS:STAFF_FX_SHOWS,staffFxPlan};`)();
const logic=html.match(/\/\/ ===== LOGIC START =====([\s\S]*?)\/\/ ===== LOGIC END =====/)[1];
const folder = path.join(root, 'dev/img/staff-fx');
const {clips, foes} = JSON.parse(fs.readFileSync(path.join(folder, 'clips.json'), 'utf8'));

// 목록의 그림이 빠짐없이 있고 지문과 칸 수가 맞는다. 목록에 없는 그림은 두지 않는다.
const files = new Set(fs.readdirSync(folder).filter(name => name.endsWith('.webp')));
for (const [name, clip] of Object.entries(clips)) {
  assert(['foe', 'owner'].includes(clip.target) && ['center', 'feet', 'badge', 'count'].includes(clip.anchor), name);
  assert(!clip.next && !name.startsWith('status-') && !name.endsWith('-hold'), name);
  for (const star of clip.frames.keys()) {
    const file = `${name}_star${star + 1}.webp`;
    assert(files.delete(file), file);
    const hash = crypto.createHash('sha256').update(fs.readFileSync(path.join(folder, file))).digest('hex');
    assert(hash.startsWith(clip.h[star]), file + ' 지문');
    const length = clip.frames[star] * 1000 / clip.fps;
    assert(clip.frames[star] > 0 && clip.hit[star].every(ms => ms >= 0 && ms < length), file + ' 맞는 순간');
  }
}
assert.deepEqual([...files], []);
assert.equal(Object.keys(clips).length,85);
assert.equal(Object.values(clips).reduce((n,c)=>n+c.frames.length,0),221);
assert.equal(foes.length, 44);
assert(foes.every(([l, t, r, b]) => l >= 0 && t >= 0 && l < r && t < b && r <= 256 && b <= 256));

// 보기에서 모든 이펙트를 한 번은 볼 수 있고, 한 장면이 너무 길지 않다.
const seen = new Set();
for (const [grade, staff, skill, line] of SHOWS) for (const star of [1, 2, 3]) {
  const {list, length} = staffFxPlan(clips, line, star);
  assert(length > 300 && length < 15000, `${grade} ${staff} ${skill} ${length}`);
  for (const {name, star:grade, at, ms} of list) {
    assert(at >= 0 && ms > 0 && at + ms <= length + 1, name);
    assert(grade > 0 && grade <= clips[name].frames.length);
    seen.add(name);
  }
}
assert.deepEqual(Object.keys(clips).filter(name => !seen.has(name)), []);
assert.equal(new Set(SHOWS.filter(show => !['함께','효과'].includes(show[0])).map(show => show[1])).size, 22);

for (const [id, name] of [['hero3', '맹구'], ['hero4', '굼바']]) {
  const scenes = SHOWS.filter(row => row[3].startsWith(id + '-'));
  assert.deepEqual(scenes.map(row => row[1]), [name, name]);
}

// 실제 직원 스킬 이름과 연출이 누락 없이 일치한다.
{
  const cues = new Function(html.match(/const STAFF_FX_CUES=new Map\(\[[\s\S]*?\]\)\);/)[0] + 'return STAFF_FX_CUES;')();
  const rules = html.match(/function staffStart\(s\)[\s\S]*?(?=\n\/\* DEV_ONLY_END \*\/)/)[0];
  const play = new Function('STAFF_FX_CUES', html.match(/function staffFxCues\([\s\S]*?\n\}/)[0] + 'return staffFxCues;')(cues);
  const held = new Function(html.match(/function staffFxHeld\([\s\S]*?\n\}/)[0] + 'return staffFxHeld;')();
  for(const [title,id,turn] of [['덫 놓기','hunter',4],['대신 밟히기','hero4',7]]){
    const aid={team:{[id]:{star:2}},turn};
    assert.ok(play([title],aid)[0].first);
    aid.turn--;assert.equal(play([title],aid)[0].first,'');
  }
  for(const [block,id] of [[10,'knight'],[15,'bear']]){
    const aid={block,enemy:{},team:{knight:{hp:100},bear:{hp:100}}};
    assert.deepEqual(held({aid}).map(row=>row.name),[id==='knight'?'badge-shielded':'badge-pillowed']);
  }
  const said = new Set([...rules.matchAll(/(?:strike|heal|say|staffStrike|staffHeal)\((?:[^;\n]*?,)?'([^']+)'/g)].map(hit => hit[1].replace(/ [−+]\d+$/, '')));
  assert(said.size > 30, String(said.size));
  assert.deepEqual([...said].filter(title => !cues.has(title)), []);
  assert.deepEqual([...cues.keys()].filter(title => !said.has(title)), []);
  for (const {title, id, plan} of cues.values()) {
    assert(rules.includes('p.' + id), title);
    for (const name of plan.split(/[>&!]/)) assert(!name || clips[name], title + ' ' + name);
  }

  // 실제 전투 문구로 말한 직원만 고른다. 효과 수치가 붙은 문구도 포함한다.
  const staff=new Function(logic+'\nreturn STAFF_BY_ID;')();
  const sheets=new Function('STAFF_FX_CUES',logic+'\n'+html.match(/function staffFxSheets\([\s\S]*?\n\}/)[0]+
    'return staffFxSheets;')(cues);
  for(const [lv,star] of [[1,1],[39,3],[40,1],[59,2],[60,1],[99,2],[100,1],[100,2],[100,3]]){
    const list=sheets({team:{dusk:{lv,star}}});
    const expected=['dusk-possession'];
    if(lv>=40)expected.push('dusk-crucio','badge-tormented','dusk-crucio-tick');
    if(lv>=60)expected.push('dusk-imperio','dusk-imperio-hit');
    if(lv>=100&&star>=2)expected.push('dusk-eclipse');
    assert.deepEqual(list.map(s=>s.name).sort(),expected.sort());
    assert(list.every(s=>s.star===star));
  }
  assert.equal(play(['빙의 +1'],{team:{dusk:{star:1}}})[0].first,'dusk-possession');
  const methods=html.slice(html.indexOf('    paintAllyLight('),html.indexOf('/* DEV_ONLY_END */\n    allyShelf('));
  const signals=html.slice(html.indexOf('const STAFF_FX_GUARDS='),html.indexOf('const STAFF_FX_SHOWS='));
  const {Slots,owner,lines,narrate,row,paper,wrap,round,pace}=new Function('STAFF_FX_CUES','STAFF_BY_ID',signals+
    'const v={},battleView=v,clamp=(x,l,r)=>Math.max(l,Math.min(r,x));return {owner:staffNoticeOwner,lines:STAFF_LINES,'+
    'narrate:staffNarration,row:staffBubbleRow,paper:staffPaperBox,wrap:staffPaperLines,round:staffFxRound,pace:STAFF_PACE,Slots:class{'+methods+'}};')(cues,staff);
  const team=Object.fromEntries([...staff.keys()].map(id=>[id,{star:3}]));
  for(const note of said)assert.ok(owner(note,team),note);
  assert.equal(owner('깜빡한 주문 −255',team),'wizard');
  assert.equal(owner('바다가 흔들렸어!',team),'pirate');
  assert.equal(owner('광합성 +15',team),'bloom');
  assert.equal(owner('빙의 +1',team),'dusk');
  assert(!owner('빙결 +10칸',team));
  assert(!owner('응원가',{pirate:team.pirate}));
  for(const note of said)assert.ok(lines[note.replace(/ [−+]\d+$/,'')],note);
  assert.equal(narrate('바다가 흔들렸어! · 갈고리 걸기 −51'),'낡은 대포 · 빗나감 · 갈고리 걸기 −51');
  assert.equal(narrate('여긴 내가 맡을게 · 빙결 +10칸'),'대신 방어 · 빙결 +10칸');
  assert.equal(narrate('깜빡한 주문 −255 · 응원가'),'깜빡한 주문 −255 · 응원가');
  const long='깜빡한 주문 −187 · 붙는 자신감 −154 · 대신 방어';
  assert.equal(wrap(long).replace('\n',' · '),long);
  assert.equal(wrap('낡은 방패'),'낡은 방패');

  // 실제 직원칸의 크기와 간격. 늦게 말하기 시작해도 자리와 꼬리가 겹치지 않는다.
  const placement=new Set();
  for(const [split,side,font,bottom,ground] of [[464,37,15,283,238],[550,60,22,586,485],[704,66,23,630,526]]){
    for(const roster of [[0],[1],[0,1],[0,1,2]]){
      const members=roster.map(i=>({x:.04*split+(26+43*i)*side/37,side,width:font*9}));
      const boxes=row(members,split,font);
      let right=0;
      boxes.forEach(({start,w,tip},i)=>{
        assert(start>right&&w>0&&tip>0&&tip<w);
        assert(Math.abs(start+tip-members[i].x)<side/2);
        right=start+w;
      });
      const h=2*Math.round(font*1.05)+Math.round(font*.55)+2;
      for(const width of [120,split*.6,split*.92]){
        const ph=2*font,box=paper(split,bottom,right+Math.ceil(font*.45),h,width,ph,ground);
        const actual=box.wrap||width*box.scale;
        assert(box.x-actual/2>0&&box.x+actual/2<split);
        assert(box.y<=bottom&&box.y-(box.wrap?h:ph*box.scale)>=ground);
        assert(box.x-actual/2>right||box.y<bottom-h);
        placement.add(box.wrap?'wrap':box.y<bottom-h?'above':'beside');
      }
    }
  }
  assert.equal(placement.size,3);
  // 도는 빛은 그린 점만 모은다. 테두리 밖으로 벗어나지 않고 시간이 지나면 자리를 옮긴다.
  const light=()=>({dots:[],frame:0,clear(){this.dots=[];this.frame=0;return this;},setAlpha(a){this.alpha=a;return this;},
    fillStyle(){return this;},fillCircle(x,y){this.dots.push([x,y]);return this;},
    lineStyle(){return this;},strokeRect(){this.frame++;return this;}});
  const slot=()=>({y:100,side:60,pic:{y:100},light:light(),glow:{visible:false,
    setVisible(x){this.visible=x;return this;},setAlpha(a){this.alpha=a;}}});
  assert(pace>0&&pace<1);
  // 실제로 쓰는 타이머를 한 번씩 마친다. 다른 직원이나 적은 그 전에는 시작할 수 없다.
  for(const motion of [true,false]){
    const scene=new Slots(),one=slot(),two=slot(),spare=slot(),shown=[],playing=new Set();
    let enemy=0;
    Object.assign(scene,{
      page:'fight',motion,live:{},b:{phase:'player'},actionNotice:{removeAll(){}},
      allowed:()=>true,stats(){},updateTools(){},
      showActionNotice(text){shown.push([text,this.live.textContent]);},
      staffFx:{clips,update(){},has:()=>true,play(name){playing.add(name);return {stop:()=>playing.delete(name)};}},
      allySlots:new Map([['wizard',one],['hero1',two],['pirate',spare]])
    });
    const notes=['깜빡한 주문 −255','붙는 자신감 −15','여긴 내가 맡을게','바다가 흔들렸어!'];
    const a={team:{wizard:team.wizard,hero1:team.hero1,pirate:team.pirate},stacks:1,turn:5,enemy:{}};
    const staff={notes,hp:60,foeHp:730,enemyText:'빙결 +10칸',skip:false};
    const view={hp:60,foe:{hp:1000}};
    scene.current={enemy:true,action:{staff},clips:[]};
    const steps=round(scene,a,0);
    assert.deepEqual(steps.map(s=>s.id),['wizard','hero1','pirate']);
    scene.runStaffTurns(steps,a,view,()=>enemy++);
    for(const [i,[target,voice,hp]] of [[one,'생각났다!',745],[two,'여긴 내가 맡을게!',730],[spare,'바다가 흔들렸어!',730]].entries()){
      assert.equal(enemy,0);
      const step=scene.staffStep;
      assert(step.duration>=1000);
      assert.equal(playing.size>0,motion);
      const start=step.at;scene.advanceStaffStep(start+180);
      assert.equal(scene.staffSignals.size,1);
      assert.equal(shown.length,i+1);
      assert.equal(shown[i][1].split('“').length,2);
      assert(shown[i][1].includes(voice)&&!shown[i][1].includes('빙결'));
      assert.equal(view.foe.hp,hp);
      for(const slot of scene.allySlots.values()){
        assert.equal(slot.glow.visible,slot===target);
        assert.equal(slot.pic.y<slot.y,motion&&slot===target);
        assert.equal(slot.light.dots.length>0,motion&&slot===target);
        assert.equal(slot.light.frame>0,!motion&&slot===target);
        for(const [x,y] of slot.light.dots)assert(Math.abs(Math.max(Math.abs(x),Math.abs(y))-slot.side/2)<1e-6);
      }
      const before=target.light.dots.at(-1);scene.advanceStaffStep(start+260);
      if(motion)assert.notDeepEqual(target.light.dots.at(-1),before);
      // 화면에서는 그림의 원래 길이보다 천천히 끝난다.
      const end=start+step.duration/pace;
      scene.advanceStaffStep(start+step.duration+10);
      assert.equal(scene.staffStep,step);
      scene.advanceStaffStep(end-1);
      assert.equal(scene.staffStep,step);
      scene.advanceStaffStep(end+10);
    }
    assert.equal(enemy,1);
    assert.equal(playing.size,0);
    assert.equal(scene.staffSignals.size,0);
    assert(!scene.staffStep);
    for(const {pic,glow,light,y} of scene.allySlots.values())assert(!glow.visible&&pic.y===y&&!light.dots.length&&!light.frame);
    for(const skip of [true,false]){
      scene.current={enemy:true,action:{staff:{...staff,notes:[],skip,enemyText:''}},clips:[]};
      assert.equal(round(scene,a,0).length,0);
      assert.equal(scene.current.skipEnemy,skip);
    }
  }
}

// 자리: 몸 가운데, 발밑, 배지 줄(체력 칸 아래), 발밑 표시 줄.
const body = {x: 100, top: 80, width: 90, height: 130};
const pick = name => ({name, clip: clips[name]});
const put = (names, roof) => place(names.map(pick), body, roof);
{
  const [center] = put(['thug-first-punch']);
  assert.deepEqual(center, {x: 100, y: 145, w: 192, h: 192});
  const badges = ['badge-weakened', 'badge-vulnerable', 'badge-burning', 'badge-shutdown', 'badge-snotty'];
  const row = put(badges);
  assert.deepEqual(row.map(at => Math.round(at.x)), [20, 60, 100, 140, 180]);
  assert(row.every(at => at.y === 53));
  assert(put(badges, 60).every(at => at.y === 82), '배지가 체력 칸을 덮지 않는다');
  assert.deepEqual(put(['hero1-confidence-count', 'hero3-stone-count']).map(at => [at.x, at.y]), [[59, 225], [141, 225]]);
  // 같은 상태가 두 번 걸려도 배지는 한 자리다.
  assert.equal(new Set(put(['badge-weakened', 'badge-weakened']).map(at => at.x)).size, 1);
  const packed=put([...badges,'badge-pillowed','badge-doped','badge-focused']);
  assert(packed.every(p=>p.w===23&&p.h===23));
  assert(packed.every((p,i)=>!i||p.x-p.w/2>packed[i-1].x+packed[i-1].w/2));

}

// 공개판에는 그림도 코드도 없다.
const open = html.replace(/^[^\S\n]*(?:\/\*|<!--) DEV_ONLY_START (?:\*\/|-->)\n[\s\S]*?^[^\S\n]*(?:\/\*|<!--) DEV_ONLY_END (?:\*\/|-->)\n/gm, '');
const leaked=open.match(/staff-?fx|btLab|allyGlow|paintAllyLight|STAFF_PACE|staffSignals|lightStaffNotes|staffBubble|staffSpeech|STAFF_LINES|staffNarration/i);
assert(!leaked, '공개판에 남은 직원 연출 '+leaked?.[0]);
assert(!fs.existsSync(path.join(root, 'img/staff-fx')) && !/staff-?fx/i.test(fs.readFileSync(path.join(root, 'index.html'), 'utf8')));
assert(!/img\/staff-fx/.test(html.match(/const ASSET_HASH=[\s\S]*?\n/)[0]));
// 발동과 지속 표시의 수명이 다르다. 재그리기에서는 한 번 나온 기술을 되풀이하지 않는다.
{
  const signals=html.slice(html.indexOf('const STAFF_FX_CUES='),html.indexOf('const STAFF_FX_SHOWS='));
  const staffRound=new Function(logic+'\nreturn staffRound;')();
  const {round,plan,impact,mark,sync,held,buffs,applyBuffs}=new Function(signals+
    'return {round:staffFxRound,plan:playStaffFxCues,impact:staffFxImpact,mark:staffFxMark,sync:staffFxSync,'+
    'held:staffFxHeld,buffs:STAFF_FX_BUFFS,applyBuffs:staffFxBuffs};')();
  for(const motion of [true,false]){
    const played=[],stopped=[];
    const scene={b:{phase:'player',hp:90},motion,staffFx:{clips,has:()=>true,
      play(name,star,options){played.push({name,star,options});return {stop:()=>stopped.push(name)};}}};
    const team=Object.fromEntries(['knight','bear','hunter','pirate','hero3','hero4','hero2','granny','chemist','idol'].map(id=>[id,{star:2,lv:60}]));
    const aid=scene.b.aid={team,turn:4,max:100,enemy:{},notes:[]};
    const turn=(text,extra={})=>scene.current={enemy:true,action:{assist:text,...extra},clips:[],hits:[110]};
    turn('굶주린 오크의 허겁지겁 먹기!',{noStrike:true,hit:0,blocked:0,foeHeal:150});
    assert.deepEqual(round(scene,null,0),[]);assert.equal(scene.current.still,true);
    const cast=step=>{
      const timing=plan(scene,step.cues);
      for(const e of timing.events)mark(scene,e.name,e.star);
      timing.stop();
      return timing;
    };
    turn('낡은 방패 · 졸린 몸통 · 갈고리 걸기');
    const steps=round(scene,aid,0);
    const shield=cast(steps[0]).events[0];
    assert.equal(shield.at,clips['knight-shield-cast'].frames[1]*1000/clips['knight-shield-cast'].fps*.7);
    assert(scene.staffHeld.has('badge-shielded'));
    cast(steps[1]);cast(steps[2]);
    assert.deepEqual([...scene.staffHeld.keys()],['badge-shielded','badge-pillowed','badge-weakened']);
    assert.equal(played.filter(p=>p.name.endsWith('-block')).length,0);
    scene.b.hp=45;
    impact(scene,scene.current,90);impact(scene,scene.current,90);
    assert.deepEqual([...scene.staffHeld.keys()],['badge-brave']);
    assert.equal(played.filter(p=>p.name.endsWith('-block')).length,motion?2:0);
    assert.equal(played.filter(p=>p.name==='hero2-no-fear').length,motion?1:0);
    sync(scene,held(scene.b),()=>true);sync(scene,held(scene.b),()=>true);
    assert.equal(played.filter(p=>p.name==='badge-brave').length,1);
    scene.staffHeld.clear();played.length=0;
    sync(scene,held(JSON.parse(JSON.stringify(scene.b))),()=>true);
    assert.deepEqual(played.map(p=>p.name),['badge-brave','hero3-stone-count']);
    mark(scene,'badge-weakened',1);mark(scene,'badge-focused',1);mark(scene,'badge-weakened',3);
    assert.equal(scene.staffHeld.get('badge-weakened').star,3);
    assert.deepEqual([...scene.staffHeld.keys()],['badge-brave','hero3-stone-count','badge-weakened','badge-focused']);
    turn('낡은 방패 · 졸린 몸통 · 갈고리 걸기',{noStrike:true});
    mark(scene,'badge-shielded',1);played.length=0;
    for(const step of round(scene,aid,0))cast(step);
    impact(scene,scene.current,45);
    assert(!scene.staffHeld.has('badge-shielded')&&!scene.staffHeld.has('badge-weakened'));
    assert(!played.some(p=>p.name.endsWith('-block')));
    turn('덫 놓기');const trap=cast(round(scene,aid,0)[0]);
    assert(trap.events[1].at-trap.events[0].at>=450);
    if(motion)assert.equal(played.find(p=>p.name==='hunter-trap-snap').options.at,trap.events[1].at);
    assert(!scene.staffHeld.has('badge-trapped'));
    for(const [markValue,marks] of [[0,[]],[.2,['badge-vulnerable']]]){
      aid.enemy.mark=markValue;turn('걸쭉한 한마디');
      assert.deepEqual(round(scene,aid,0)[0].cues[0].marks,marks);
    }
    aid.enemy.poison=2;turn('매운 가루 · 응원가');
    assert.deepEqual(round(scene,aid,0).filter(s=>s.notes.length).map(s=>s.cues[0].marks),[['badge-burning'],['badge-cheered']]);
    aid.enemy.poison=1;
    assert.equal(round(scene,aid,0)[0].cues[0].first,'sesame-spice-tick');
    // 실제 전투 계산이 낸 5·6·7턴 문구로 배지를 한 번만 켜고 마지막 타격에서 끈다.
    scene.staffHeld.clear();played.length=0;
    const dusk={star:1,lv:60,atk:100,hp:200};
    const fight=scene.b={phase:'player',stage:5,hp:500,shield:0,foe:{hp:5000},
      aid:{team:{dusk},enemy:{full:5000,dot:0},max:500,block:0}};
    let active;
    for(const t of [5,6,7]){
      const a=fight.aid;
      a.turn=t;a.notes=[];
      staffRound(fight,20,()=>1);
      assert.deepEqual(a.notes,['크루시오 −50']);
      assert.equal(a.enemy.dot,7-t);
      turn(a.notes[0]);
      const [step]=round(scene,a,0);
      const name=t===5?'dusk-crucio':'dusk-crucio-tick';
      assert.equal(step.cues[0].first,name);
      const {events}=cast(step);
      const marks=events.filter(e=>e.name==='badge-tormented');
      if(t===5){
        assert.equal(marks.length,1);assert.equal(marks[0].at,32*1000/30*.7);
        active=scene.staffHeld.get('badge-tormented');
        assert(active?.run);
      }else if(t===6){
        assert.equal(marks.length,0);
        assert.equal(scene.staffHeld.get('badge-tormented'),active);
      }else{
        assert.deepEqual(marks,[{at:130,name:'badge-tormented',star:0}]);
        assert(!scene.staffHeld.has('badge-tormented'));
      }
      impact(scene,scene.current,500);
      const restore=held(JSON.parse(JSON.stringify(fight)));
      assert.deepEqual(restore.map(e=>e.name),a.enemy.dot?['badge-tormented']:[]);
      sync(scene,restore,()=>true);
      if(a.enemy.dot)assert.equal(scene.staffHeld.get('badge-tormented'),active);
    }
    assert.deepEqual(played.map(p=>p.name),motion?
      ['dusk-crucio','badge-tormented','dusk-crucio-tick','dusk-crucio-tick']:['badge-tormented']);
    played.length=0;turn('빙의 +1 · 임페리오 −20');
    const reflect=round(scene,fight.aid,0)[0];
    cast(reflect);
    if(motion){
      assert.deepEqual(played.map(p=>p.name),['dusk-possession','dusk-imperio','dusk-imperio-hit']);
      assert.equal(played[2].options.at-played[1].options.at,520);
    }
    // F등급, 직원이 없는 E등급, 쓰러진 직원과 함께한 E등급.
    for(const fixture of [{},{effects:{}},{effects:{},aid:{fallen:true,team:{}}}]){
      const b=scene.b=fixture;
      scene.staffHeld.clear();played.length=0;
      b.doping=1;b.focus=30;
      b.skills=['opening'];
      if(b.effects)Object.assign(b.effects,{timed:Object.fromEntries(['drain','brace','thorns','wound','glare','expose'].map(id=>[id,{left:2,value:1}])),opened:true,charge:[1],breathLeft:2,will:1,shadow:2,weak:10,burnLeft:2,rage:1,ward:10});
      applyBuffs(scene,b);applyBuffs(scene,b);
      const expected=b.effects?buffs.map(x=>x[0]):['badge-doped','badge-focused'];
      assert.deepEqual([...scene.staffHeld.keys()],expected);
      assert.deepEqual(played.map(p=>p.name),expected);
      assert(played.every(p=>p.star===1));
      applyBuffs(scene,{});
      assert.equal(scene.staffHeld.size,0);
    }
  }
  assert(open.includes("b.doping?'도핑! +'+b.doping")&&open.includes("b.focus?'정신 집중 '+b.focus"));
}
console.log(`직원 이펙트 OK (${Object.keys(clips).length}종, ${SHOWS.length}장면)`);
