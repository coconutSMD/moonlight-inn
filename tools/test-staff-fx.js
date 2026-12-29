// 직원 스킬 이펙트: 그림과 목록, 보기 차례, 놓는 자리, 공개판 제외. 실행: node tools/test-staff-fx.js
const assert = require('node:assert/strict');
const crypto = require('node:crypto');
const fs = require('node:fs');
const path = require('node:path');

const root = path.join(__dirname, '..');
const html = fs.readFileSync(path.join(root, 'dev/index.html'), 'utf8');
const part = html.match(/function placeStaffFx[\s\S]*?(?=\nfunction staffFxBody)/)[0];
const shows = html.match(/const STAFF_FX_SHOWS=\[[\s\S]*?\n\];/)[0];
const plan = html.match(/function staffFxPlan[\s\S]*?\n\}\n/)[0];
const {place, SHOWS, staffFxPlan} = new Function(`${part}\n${shows}\n${plan}
  return {place:placeStaffFx,SHOWS:STAFF_FX_SHOWS,staffFxPlan};`)();
const folder = path.join(root, 'dev/img/staff-fx');
const {clips, foes} = JSON.parse(fs.readFileSync(path.join(folder, 'clips.json'), 'utf8'));

// 목록의 그림이 빠짐없이 있고 지문과 칸 수가 맞는다. 목록에 없는 그림은 두지 않는다.
const files = new Set(fs.readdirSync(folder).filter(name => name.endsWith('.webp')));
for (const [name, clip] of Object.entries(clips)) {
  assert(['foe', 'owner'].includes(clip.target) && ['center', 'feet', 'badge', 'count'].includes(clip.anchor), name);
  assert(!clip.next || clips[clip.next], name + ' → ' + clip.next);
  for (const star of [1, 2, 3]) {
    const file = `${name}_star${star}.webp`;
    assert(files.delete(file), file);
    const hash = crypto.createHash('sha256').update(fs.readFileSync(path.join(folder, file))).digest('hex');
    assert(hash.startsWith(clip.h[star - 1]), file + ' 지문');
    const length = clip.frames[star - 1] * 1000 / clip.fps;
    assert(clip.frames[star - 1] > 0 && clip.hit[star - 1].every(ms => ms >= 0 && ms < length), file + ' 맞는 순간');
  }
}
assert.deepEqual([...files], []);
assert.equal(foes.length, 44);
assert(foes.every(([l, t, r, b]) => l >= 0 && t >= 0 && l < r && t < b && r <= 256 && b <= 256));

// 보기에서 모든 이펙트를 한 번은 볼 수 있고, 한 장면이 너무 길지 않다.
const seen = new Set();
for (const [grade, staff, skill, line] of SHOWS) for (const star of [1, 2, 3]) {
  const {list, length} = staffFxPlan(clips, line, star);
  assert(length > 300 && length < 15000, `${grade} ${staff} ${skill} ${length}`);
  for (const {name, at, ms} of list) {
    assert(at >= 0 && ms > 0 && at + ms <= length + 1, name);
    for (let next = name; next; next = clips[next].next) seen.add(next);
  }
}
assert.deepEqual(Object.keys(clips).filter(name => !seen.has(name)), []);
assert.equal(new Set(SHOWS.filter(show => show[0] !== '함께').map(show => show[1])).size, 21);

for (const [id, name] of [['hero3', '맹구'], ['hero4', '굼바']]) {
  const scenes = SHOWS.filter(row => row[3].startsWith(id + '-'));
  assert.deepEqual(scenes.map(row => row[1]), [name, name]);
}

// 직원 전투에서 알림이 뜨는 스킬마다 장면이 있다. 전용 그림이 없는 스킬만 빠진다.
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
    assert.deepEqual(held({aid}).map(row=>row.name),[id==='knight'?'knight-shield-hold':'bear-body-hold']);
  }
  const said = new Set([...rules.matchAll(/(?:strike|heal|say|staffStrike|staffHeal)\((?:[^;\n]*?,)?'([^']+)'/g)].map(hit => hit[1]));
  const noArt = ['잎날 가르기', '덩쿨 채찍', '광합성', '크루시오', '빙의 +1', '임페리오'];
  assert(said.size > 30, String(said.size));
  assert.deepEqual([...said].filter(title => !cues.has(title) && !noArt.includes(title)), []);
  assert.deepEqual([...cues.keys()].filter(title => !said.has(title)), []);
  for (const {title, id, plan} of cues.values()) {
    assert(rules.includes('p.' + id), title);
    for (const name of plan.split(/[>&!]/)) assert(!name || clips[name], title + ' ' + name);
  }

  // 실제 전투 문구로 말한 직원만 고른다. 별도 그림이 없는 스킬과 효과 수치도 포함한다.
  const logic=html.match(/\/\/ ===== LOGIC START =====([\s\S]*?)\/\/ ===== LOGIC END =====/)[1];
  const staff=new Function(logic+'\nreturn STAFF_BY_ID;')();
  const methods=html.slice(html.indexOf('    showStaffStep('),html.indexOf('/* DEV_ONLY_END */\n    allyShelf('));
  const signals=html.slice(html.indexOf('const STAFF_FX_GUARDS='),html.indexOf('const STAFF_FX_SHOWS='));
  const {Slots,owner,lines,narrate,row,paper,wrap,round}=new Function('STAFF_FX_CUES','STAFF_BY_ID',signals+
    'const v={},battleView=v,clamp=(x,l,r)=>Math.max(l,Math.min(r,x));return {owner:staffNoticeOwner,lines:STAFF_LINES,'+
    'narrate:staffNarration,row:staffBubbleRow,paper:staffPaperBox,wrap:staffPaperLines,round:staffFxRound,Slots:class{'+methods+'}};')(cues,staff);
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
  const slot=()=>({y:100,side:60,pic:{y:100},glow:{visible:false,
    setVisible(x){this.visible=x;return this;},setAlpha(a){this.alpha=a;}}});
  // 실제로 쓰는 타이머를 한 번씩 마친다. 다른 직원이나 적은 그 전에는 시작할 수 없다.
  for(const motion of [true,false]){
    const scene=new Slots(),one=slot(),two=slot(),spare=slot(),shown=[],playing=new Set();
    let enemy=0;
    Object.assign(scene,{
      page:'fight',motion,live:{},b:{phase:'player'},actionNotice:{removeAll(){}},
      allowed:()=>true,stats(){},updateTools(){},
      showActionNotice(text){shown.push([text,this.live.textContent]);},
      staffFx:{clips,update(){},play(name){playing.add(name);return {stop:()=>playing.delete(name)};}},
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
      }
      scene.advanceStaffStep(start+step.duration-1);
      assert.equal(scene.staffStep,step);
      scene.advanceStaffStep(start+step.duration+10);
    }
    assert.equal(enemy,1);
    assert.equal(playing.size,0);
    assert.equal(scene.staffSignals.size,0);
    assert(!scene.staffStep);
    for(const {pic,glow,y} of scene.allySlots.values())assert(!glow.visible&&pic.y===y);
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
}

// 공개판에는 그림도 코드도 없다.
const open = html.replace(/^[^\S\n]*(?:\/\*|<!--) DEV_ONLY_START (?:\*\/|-->)\n[\s\S]*?^[^\S\n]*(?:\/\*|<!--) DEV_ONLY_END (?:\*\/|-->)\n/gm, '');
const leaked=open.match(/staff-?fx|btLab|allyGlow|staffSignals|lightStaffNotes|staffBubble|staffSpeech|STAFF_LINES|staffNarration/i);
assert(!leaked, '공개판에 남은 직원 연출 '+leaked?.[0]);
assert(!fs.existsSync(path.join(root, 'img/staff-fx')) && !/staff-?fx/i.test(fs.readFileSync(path.join(root, 'index.html'), 'utf8')));
assert(!/img\/staff-fx/.test(html.match(/const ASSET_HASH=[\s\S]*?\n/)[0]));
// 만료되면 방어 연출을 재생하지 않고, 이미 떠 있는 표시와 이번에 생긴 약화 표시도 지운다.
{
  const code = html.slice(html.indexOf('const STAFF_FX_CUES='),html.indexOf('const STAFF_FX_SHOWS='));
  const {round,play} = new Function(code + 'return {round:staffFxRound,play:playStaffFxCues};')();
  for(const motion of [true,false]){
    const played=[],removed=[];
    const held=['knight-shield-hold','bear-body-hold','hero4-stomp-guard-hold','status-weakened','badge-weakened',
      'status-snotty','badge-snotty','status-vulnerable'];
    const scene={b:{phase:'player'},motion,staffFx:{clips,play:name=>played.push(name)},
      staffHeld:new Map(held.map(name=>[name+'/1/0',{stop:()=>removed.push(name)}])),
      current:{enemy:true,action:{noStrike:true,blocked:0,hit:0,assist:'낡은 방패 · 졸린 몸통 · 갈고리 걸기 · 콧물 발사'},clips:[],hits:[110]}};
    const aid={team:Object.fromEntries(['knight','bear','hero4','pirate','hero3'].map(id=>[id,{star:1}])),turn:20,enemy:{}};
    const steps=round(scene,aid,0);
    assert.deepEqual(steps.map(s=>s.notes),[['갈고리 걸기'],['콧물 발사']]);
    assert.deepEqual(played,[]);
    if(motion)for(const step of steps)play(scene.staffFx,step.cues);
    assert.deepEqual(removed,held.slice(0,-1));assert.equal(scene.staffHeld.size,1);
    assert(!played.some(n=>/block|guard|shield|bear-body|snotty|weakened/.test(n)));
    assert.equal(scene.current.still,true);
    if(motion){
      assert(played.includes('pirate-hook')&&played.includes('hero3-snot-shot'));
      scene.current={enemy:true,action:{assist:'낡은 방패 · 졸린 몸통 · 대신 밟히기'},clips:[],hits:[110]};
      for(const step of round(scene,aid,0))play(scene.staffFx,step.cues);
      for(const base of ['knight-shield','bear-body','hero4-stomp-guard'])assert(played.includes(base+'-block'));
    }
  }
}
console.log(`직원 이펙트 OK (${Object.keys(clips).length}종, ${SHOWS.length}장면)`);
