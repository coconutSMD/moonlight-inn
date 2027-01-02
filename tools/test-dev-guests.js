// Run with node tools/test-dev-guests.js.
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');

const html = fs.readFileSync(path.join(__dirname, '../dev/index.html'), 'utf8');
const logic = html.match(/\/\/ ===== LOGIC START =====([\s\S]*?)\/\/ ===== LOGIC END =====/)[1];
const math = Object.create(Math);
let roll = 0.5;
let draws = 0;
let queuedRolls = [];
math.random = () => { draws++; return queuedRolls.length ? queuedRolls.shift() : roll; };
const createGame = new Function('Math', logic + `
  const GAME_VERSION=DEV_VERSION;
  return { secondStarLevel, guestLevelTotals, creditGuestGrowth, nextDodoringEvolution, TASTE_SLOTS, diningChoices, storePreparedDish, setDisplayedDish, takePreparedDish, learnedRecipes, dishSalesReport, recentDishSales, diningPortions, grantDevGold, setQuickWork, MERCHANT, MERCHANT_LEVELS, MERCHANT_UNIT_GOLD, adventureRankOpen, rewardUnlocked, roomRate, roomCap, merchantLevel, merchantGoods, merchantSchedule, stockMerchant, buyMerchantBundle, GUESTS, GUEST_ADVENTURES, GUEST_ADVENTURE_RULES, GUEST_VISIT_RANK_WEIGHTS, GUEST_GROWTH, INN_SERVICES, LODGING_SERVICE, HOT_SPRING, startHotSpringConstruction, SAUNA, startSaunaConstruction, formatTripReport, ATLAS_PLACES, visibleAtlasPlaces,
    resolveGuestLoot, checkIn, spawnGuest, extraServiceChance, serviceMood, completeGuestIntroduction, startGuestTrip, occupiedRooms, upgradeInn, startBoardConstruction, startRestaurantConstruction, DODORING_CARD_CUES, BAMI_CUES, HAEBA_CUES, PURU_CUES, DOR_CUES, giveDorMaterials, finishGuestDebut, settleAwayTime, resumeAwayBacklog, advance, formatElapsedTime, formatTripTime, activitiesFor, stayActivityAt,
    affinityTargetMs, recordGuestVisit, nextAffinityNotice, promoteAffinity, dismissAffinityNotice, GUEST_AFFINITY, GIFT_GRADE_WEIGHTS, GUEST_RARITIES, chooseTripGift, givePlayerItem, completeAffinityEvent, discoverPreference, updateGuestGrowth, nextVisitEvolution, finishDodoringEvolution,
    unreadEntry, markRead, recipeBookChoices, readRecipeBook, acknowledgeGuestNotice, visitBill, ITEM_CATALOG, RECIPE_CATALOG, startCooking, collectCookedDish, cookingStationCount, freeCookingStation, dishSpaceLeft, kstDay, attendanceStatus, claimAttendance, attendanceFrom, attendanceItemPool, ATTENDANCE_GOOD_CHANCES, ATTENDANCE_NORMAL, ATTENDANCE_GOOD, ATTENDANCE_DAYS, COOKING_ENHANCE_CHANCES, cookingEnhanceCost, enhanceBlock, cookedQuantity, nextEnhanceChance, canEnhanceCookedDish, enhanceCookedDish,
    buyInnTickets, canExchangePieceTicket, exchangePieceTicket, guestSkillAt, COSTUME_CATEGORIES, COSTUME_SLOTS, COSTUME_GRADES, COSTUME_DRAW_RULES, COSTUME_POOLS, COSTUME_WEIGHT, COSTUMES, KEEPER_HD,NEW_KEEPER_ART,newKeeperLayers,keeperBase,costumeArt,followPose, COSTUME_BY_ID, costumeCategory, keeperPaint, wornLayers, pickCostume, wearablePieces, newestTop, drawCollection, drawCostumes, rollCostume, applyCostume, exchangeCostumeTicket, exchangeRenameTicket, useRenameTicket, RENAME_TICKET, grantDevCostumes, wardrobeOpen,
    keeperFrom, keeperStats, keeperNeed, gainKeeperExp, keeperOpenDays, KEEPER_MAX_LEVEL, claimExamGift,
    regenKeeperHp, keeperHpNextMs, KEEPER_HP_REGEN_MS, startPlayerAdventure, finishPlayerAdventure, playerAdventureOpen, playerAdventurePlaces, minigameRound, MINIGAMES, PLAYER_ADVENTURE_GRADES, PLAYER_ADVENTURE_COST, PLAYER_ADVENTURE_EXP,
    scheduleFacilityDebut, hasDebutScene, SOLPANGU_CUES, merchantVisitLevel, merchantBundlePrice, merchantProgress,
    GUEST_CATALOG, compareGuestCards, guestSkillGrade, prepareRequests, deliverRequest, requestCard, REQUEST_CATALOG, REQUEST_GRADES, REQUEST_MAX_GRADE, REQUEST_WEIGHTS, exportCode,
    FARM_SEEDS, farmPeriod, innStayMinutes, startFarmConstruction, finishDueWork,
    grantDevFarmSeeds, grantDevRecipeBooks, plantFarm, farmGrowth, harvestFarm, keeperBonuses, ticketCost, spendTimeTickets,
    startCasinoConstruction, CASINO,
    classifyReturns() { queueReadyReturns(state); },
    start() { state = newState(); return state; },
    load(raw) { state = parseSave(raw); return state; }
  };`);
const game = createGame(math);
// 여관 7레벨과 한 칸 농장. 일반 재료와 희귀 재료는 서로 대신 쓸 수 없다.
{
  const hour=3600000, now=Date.UTC(2026,11,17);
  const farmRolls=[];
  const game=createGame(Object.assign(Object.create(Math),{random:()=>farmRolls.shift()??.5}));
  let s=game.start();
  s.inn=6;s.openingCue='';s.welcomeLevels=[2,3,5];
  s.dodoringLetter='read';s.guestWorld.merchantGuide='read';
  s.discovered=game.GUESTS.filter(g=>g.lodging.level<=6).map(g=>g.id);
  s.guestWorld.introduced=s.discovered.slice();
  delete s.farmLevel;delete s.farmBuildEnd;delete s.farmPlot;
  s.yardGuide='read';
  s=game.load(s);
  assert.equal(s.yardGuide,'');
  assert.deepEqual([s.farmLevel,s.farmBuildEnd,s.farmPlot],[0,0,null]);
  // 6→7레벨은 일반 재료만 쓴다. 예전 증축 재료가 있어도 부족한 수량을 대신하지 않는다.
  const oldMaterials={'twig:희귀':1,leather:2,'wolf-tooth':1};
  for(const [gold,twig,pebble,rope] of [[7999,4,2,2],[8000,3,2,2],[8000,4,1,2],[8000,4,2,1]]){
    s.gold=gold;s.guestWorld.items={twig,pebble,rope,...oldMaterials};
    assert.equal(game.upgradeInn(),false);
    assert.deepEqual([s.gold,s.guestWorld.items,s.buildEnd],[gold,{twig,pebble,rope,...oldMaterials},0]);
  }
  s.gold=8000;
  s.guestWorld.items={twig:4,pebble:2,rope:2};
  assert.equal(game.startFarmConstruction(),false);
  assert.equal(game.upgradeInn(),true);
  assert.equal(s.buildEnd-s.t,5*hour);
  assert.equal(s.gold,0);
  assert.deepEqual(s.guestWorld.items,{});
  s=game.load(JSON.stringify(s));
  assert.equal(s.buildEnd-s.t,5*hour);
  s.t=s.buildEnd;game.finishDueWork(s,s.t);
  assert.deepEqual([s.inn,game.roomCap(7),game.roomRate(7),game.innStayMinutes(7)],[7,6,10,[30,240]]);
  assert.equal(s.yardGuide,'');
  for(const [saved,expected] of [[undefined,''],[true,''],['welcome','welcome'],['read','read']]){
    s=game.load(JSON.stringify({...s,yardGuide:saved}));
    assert.equal(s.yardGuide,expected);
  }
  assert.equal(game.upgradeInn(),false);
  assert.equal(game.grantDevFarmSeeds(s),false);
  s.gold=3000;
  s.guestWorld.items={twig:3,rope:2,leather:1};
  assert.equal(game.startFarmConstruction(),true);
  assert.equal(s.farmBuildEnd-s.t,2*hour);
  s=game.load(JSON.stringify(s));
  assert.equal(s.gold,0);
  assert.deepEqual(s.guestWorld.items,{});
  assert.equal(game.startFarmConstruction(),false);
  s.t=s.farmBuildEnd;game.finishDueWork(s,s.t);
  assert.equal(s.farmLevel,1);
  assert.equal(game.startFarmConstruction(),false);
  assert.deepEqual(s.buildNotices,['inn:7','farm']);
  assert.deepEqual([0,419,420,989,990,1259,1260,1439].map(game.farmPeriod),[2,2,0,0,1,1,2,2]);
  assert.equal(game.plantFarm(s,'seed:일반',420,now),false);
  const crops=new Set(), icons=new Set();
  for(const [period,minute] of [420,990,1260].entries()){
    assert.ok(game.grantDevFarmSeeds(s));
    for(const [index,seed] of game.FARM_SEEDS.entries()){
      assert.ok(game.plantFarm(s,seed.id,minute,now));
      assert.equal(game.plantFarm(s,'seed:레전드',990,now),false);
      const {cropId,readyAt}=s.farmPlot;
      assert.equal(readyAt,now+(index+1)*hour);
      assert.equal(cropId,seed.pools[period][0].id);
      const crop=game.ITEM_CATALOG.get(cropId),half=(now+readyAt)/2;
      assert.deepEqual([crop.sheet,crop.column],[index,period]);
      assert.match(crop.art,/^img\/items\/crops\/[a-z-]+\.webp$/);
      assert.ok(fs.existsSync(path.join(__dirname,'../dev',crop.art)),crop.name);
      icons.add(crop.art);
      assert.deepEqual(game.farmGrowth(s.farmPlot,now),{stage:1,progress:0});
      assert.equal(game.farmGrowth(s.farmPlot,half-1).stage,1);
      assert.deepEqual(game.farmGrowth(s.farmPlot,half),{stage:2,progress:.5});
      assert.equal(game.farmGrowth(s.farmPlot,readyAt-1).stage,2);
      assert.deepEqual(game.farmGrowth(s.farmPlot,readyAt),{stage:3,progress:1});
      crops.add(cropId);
      assert.equal(game.harvestFarm(s,readyAt-1),null);
      s=game.load(JSON.stringify(s));
      assert.equal(s.farmPlot.cropId,cropId);
      assert.equal(game.farmGrowth(s.farmPlot,now+30*24*hour).stage,3);
      assert.equal(game.harvestFarm(s,now+30*24*hour).amount,1);
      assert.equal(s.guestWorld.items[cropId],1);
      assert.equal(game.harvestFarm(s,readyAt),null);
    }
  }
  assert.equal(crops.size,24);
  assert.equal(icons.size,crops.size);
  for(const [a,b,amount] of [[.5,.5,1],[.49,.5,2],[.49,.49,3]]){
    game.grantDevFarmSeeds(s);
    assert.ok(game.plantFarm(s,'seed:희귀',420,now));
    game.keeperBonuses.set(s.keeper,{hp:0,atk:0,luck:100});
    farmRolls.push(a,b);
    assert.equal(game.harvestFarm(s,now+2*hour).amount,amount);
    assert.equal(farmRolls.length,0);
  }
  assert.ok(game.plantFarm(s,'seed:일반',990,now));
  game.setQuickWork(true,s,now+hour/2);
  assert.equal(s.farmPlot.readyAt,now+hour/2+5000);
  s=game.load(JSON.stringify(s));
  game.setQuickWork(false,s,now+hour/2+2500);
  assert.equal(s.farmPlot.readyAt,now+hour*3/4+2500);
  s.farmPlot.cropId='crop:달빛 버섯';
  assert.equal(game.load(s).farmPlot,null);
  console.log('여관 7레벨, 농장 1레벨 건설·8등급 24작물·시간 경계·수확·저장 복원 검사 통과');
}

// 즉시 완료는 해당 타이머만 처리하고, 확인을 누른 시점의 장수를 한 번만 차감한다.
{
  const hour=3600000,now=Date.UTC(2026,11,17),sim=createGame(Math),s=sim.start();
  s.inn=6;s.innTickets=2;
  s.buildEnd=s.t+5*hour;
  const guestAt=s.nextGuest;
  assert.equal(sim.ticketCost(s,'inn'),3);
  assert.equal(sim.spendTimeTickets(s,'inn'),false);
  assert.equal(s.innTickets,2);
  assert.equal(sim.ticketCost(s,'guest'),0);
  assert.ok(!sim.spendTimeTickets(s,'guest'));
  s.t+=3*hour-1;
  assert.equal(sim.ticketCost(s,'inn'),2);
  s.t++;
  assert.equal(sim.ticketCost(s,'inn'),1);
  assert.ok(sim.spendTimeTickets(s,'inn'));
  assert.deepEqual([s.inn,s.innTickets,s.nextGuest],[7,1,guestAt]);
  assert.ok(!sim.spendTimeTickets(s,'inn'));
  s.innTickets=10;
  for(const [job,field] of [['board','boardBuildEnd'],['restaurant','restaurantBuildEnd'],['spring','hotSpringBuildEnd'],['farm','farmBuildEnd'],['cooking','cookingEnd']]){
    s[field]=s.t+hour;
    s.quickWorkBase[field]=hour;
    assert.ok(sim.spendTimeTickets(s,job));
    assert.equal(s[field],0);
    assert.ok(!(field in s.quickWorkBase));
    assert.ok(!sim.spendTimeTickets(s,job));
  }
  assert.deepEqual(s.buildNotices,['inn:7','board','restaurant','spring','farm']);
  assert.equal(s.innTickets,5);
  s.keeper.hp=1;
  assert.ok(sim.spendTimeTickets(s,'hp'));
  assert.deepEqual([s.keeper.hp,s.keeper.hpAt],[sim.keeperStats(s.keeper).hp,s.t]);
  assert.ok(!sim.spendTimeTickets(s,'hp'));
  sim.grantDevFarmSeeds(s);
  assert.ok(sim.plantFarm(s,'seed:레전드',420,now));
  assert.equal(sim.ticketCost(s,'crop',now),4);
  assert.ok(sim.spendTimeTickets(s,'crop',now+hour*2));
  assert.deepEqual(sim.farmGrowth(s.farmPlot,now+hour*2),{stage:3,progress:1});
  assert.ok(!sim.spendTimeTickets(s,'crop',now+hour*2));
  assert.equal(s.innTickets,1);
  assert.ok(sim.harvestFarm(s,now+hour*2));
  assert.ok(sim.plantFarm(s,'seed:일반',420,now));
  assert.ok(!sim.spendTimeTickets(s,'crop',now+hour));
  assert.equal(s.innTickets,1);
  console.log('공사 5종·요리·작물·체력 티켓 남은 시간 올림·자연 완료·중복 사용 방지 통과');
}

// 캐시의 여관 티켓은 골드로 구매하며 코스튬 뽑기권과 별개다.
{
  const old=game.start();
  delete old.innTickets;
  const s=game.load(old);
  assert.equal(s.innTickets,0);
  s.inn=2;s.gold=480000;s.costume.tickets=7;
  assert.equal(game.buyInnTickets(s,1),false);
  s.inn=3;s.welcomeLevels=[2,3];
  for(const n of [-1,0,2,1.5,'1',NaN,100])assert.equal(game.buyInnTickets(s,n),false);
  assert.deepEqual([s.gold,s.innTickets],[480000,0]);
  for(const n of [1,5,10,30,50]){
    const {gold,innTickets}=s;
    assert.ok(game.buyInnTickets(s,n));
    assert.deepEqual([s.gold,s.innTickets],[gold-n*5000,innTickets+n]);
  }
  const saved=game.load(JSON.stringify(s));
  assert.deepEqual([saved.gold,saved.innTickets,saved.costume.tickets],[0,96,7]);
  saved.gold=4999;
  assert.equal(game.buyInnTickets(saved,1),false);
  assert.deepEqual([saved.gold,saved.innTickets],[4999,96]);
}
// 닉네임 변경권은 티켓 1장으로 가방에 받고 유효한 변경마다 한 장씩 쓴다.
{
  const id=game.RENAME_TICKET.id;
  let s=game.start();
  s.inn=2;s.innTickets=2;s.innkeeper='솔잎';s.playerId='a'.repeat(32);
  s.challengeRecords.sweep={bestCs:1824,lastCs:2150};
  assert.equal(game.exchangeRenameTicket(s),false);
  s.inn=3;s.welcomeLevels=[2,3];s.costume.pieces=10;
  assert.equal(game.useRenameTicket(s,'달빛'),false);
  assert.ok(game.exchangeRenameTicket(s));
  assert.ok(game.exchangeRenameTicket(s));
  assert.equal(game.exchangeRenameTicket(s),false);
  s=game.load(JSON.stringify(s));
  assert.deepEqual([s.innTickets,s.guestWorld.items[id],s.costume.tickets,s.costume.pieces],[0,2,0,10]);
  assert.ok(s.guestWorld.bagUnlocked&&!s.guestWorld.discoveredItems.includes(id));
  for(const name of ['',null,'   ','\u200b','\u3164',' 솔잎 ','솔잎'.normalize('NFD'),'가나다라마바사아자차카']){
    assert.equal(game.useRenameTicket(s,name),false);
    assert.deepEqual([s.innkeeper,s.guestWorld.items[id]],['솔잎',2]);
  }
  assert.ok(game.useRenameTicket(s,' 달빛   여관 '));
  assert.equal(game.useRenameTicket(s,'달빛 여관'),false);
  s=game.load(JSON.stringify(s));
  assert.deepEqual([s.innkeeper,s.guestWorld.items[id],s.playerId],['달빛 여관',1,'a'.repeat(32)]);
  assert.deepEqual(s.challengeRecords.sweep,{bestCs:1824,lastCs:2150});
  assert.ok(game.useRenameTicket(s,'가나다라마바사아자차'));
  assert.equal(game.useRenameTicket(s,'다른 이름'),false);
  assert.equal(s.guestWorld.items[id],undefined);
  assert.equal(s.innkeeper,'가나다라마바사아자차');
  assert.equal(game.unreadEntry(s,'bag',id),false);
}
// 캐시 상점과 조각 교환은 같은 뽑기권을 지급하고 선택한 재화만 차감한다.
{
  let s=game.start();
  s.inn=2;s.gold=5000;s.innTickets=1;s.costume.pieces=10;
  assert.equal(game.exchangeCostumeTicket(s,'cash'),false);
  s.inn=3;s.welcomeLevels=[2,3];
  assert.equal(game.exchangeCostumeTicket(s,'ticket'),false);
  const balances=()=>[s.gold,s.innTickets,s.costume.pieces,s.costume.tickets];
  assert.deepEqual(balances(),[5000,1,10,0]);
  assert.ok(game.exchangeCostumeTicket(s,'cash'));
  assert.equal(game.exchangeCostumeTicket(s,'cash'),false);
  s=game.load(JSON.stringify(s));
  assert.deepEqual(balances(),[5000,0,10,1]);
  assert.ok(game.buyInnTickets(s,1));
  assert.ok(game.exchangeCostumeTicket(s,'piece'));
  assert.deepEqual(balances(),[0,1,0,2]);
  assert.ok(game.exchangeCostumeTicket(s,'cash'));
  assert.equal(game.drawCostumes(s,1,()=>0).length,1);
  assert.deepEqual(balances(),[0,0,0,2]);
  s.innTickets=1;s.costume.tickets=Number.MAX_SAFE_INTEGER;
  assert.equal(game.exchangeCostumeTicket(s,'cash'),false);
  assert.equal(s.innTickets,1);
}
// 조각으로 직접 사거나 여관 티켓을 거쳐도 뽑기권 1장의 가격은 10개다.
{
  let s=game.start();
  s.inn=2;s.costume.pieces=20;
  assert.equal(game.exchangePieceTicket(s),false);
  s.inn=3;s.welcomeLevels=[2,3];
  const balances=()=>[s.innTickets,s.costume.pieces,s.costume.tickets];
  assert.ok(game.exchangeCostumeTicket(s,'piece'));assert.deepEqual(balances(),[0,10,1]);
  assert.ok(game.exchangePieceTicket(s));assert.deepEqual(balances(),[1,0,1]);
  s=game.load(JSON.stringify(s));assert.deepEqual(balances(),[1,0,1]);
  assert.ok(game.exchangeCostumeTicket(s,'cash'));assert.deepEqual(balances(),[0,0,2]);
  for(const pieces of [7,9]){
    s.costume.pieces=pieces;
    assert.equal(game.exchangePieceTicket(s),false);
    assert.equal(game.exchangeCostumeTicket(s,'piece'),false);
    assert.deepEqual(balances(),[0,pieces,2]);
  }
  s.costume.pieces=10;s.innTickets=Number.MAX_SAFE_INTEGER;
  assert.equal(game.canExchangePieceTicket(s),false);assert.equal(s.costume.pieces,10);
}
// 손님 9명의 고유 스킬: 노션 '밸런스 수치' 7번 표의 1·2·3성 값과 발동 주기.
{
  const table={
    kamo:['꼬리 채찍',3,{damage:[180,270,360],hits:[2,2,2]}],
    ollu:['별길 읽기',undefined,{tripCutSeconds:[60,90,120]}],
    rangcho:['이슬 종소리',3,{heal:[15,22,30]}],
    sutkong:['톡톡 불씨',3,{damage:[120,180,240],hits:[3,3,3]}],
    jweri:['보급 상자',3,{heal:[15,22,30]}],mogu:['빵 먹자!',3,{heal:[15,22,30]}],
    solpangu:['단단해지는 갑옷',4,{damageReduction:[30,40,50]}],
    dulian:['가시 방패',4,{damageReduction:[30,45,60],reflect:[360,540,720]}],
    chamusae:['쪼기',3,{damage:[80,120,160],hits:[3,3,3]}],
    soongi:['단검 휘두르기',3,{damage:[200,300,400],critRate:[.2,.2,.2],critMultiplier:[2,2,2]}],
    hamtori:['질풍 찌르기',3,{damage:[90,135,180],hits:[4,4,4]}],
    'sleepy-duck':['번개 창',3,{damage:[360,540,720]}],miyo:['미끌미끌',undefined,{tripCutSeconds:[50,75,100]}]};
  assert.deepEqual(game.GUESTS.filter(g=>g.skill).map(g=>g.id).sort(),Object.keys(table).sort());
  for(const [id,[name,turns,values]] of Object.entries(table)){
    const guest=game.GUESTS.find(g=>g.id===id);
    for(const stars of [1,2,3]){
      const skill=game.guestSkillAt(guest,stars);
      assert.deepEqual([skill.name,skill.intervalTurns],[name,turns]);
      for(const [key,list] of Object.entries(values))assert.equal(skill[key],list[stars-1],name+' '+stars+'성 '+key);
      const text=skill.description().map(part=>part?.value??part).join('');
      for(const key of ['heal','damageReduction','reflect','damage','tripCutSeconds'])
        if(values[key])assert.ok(text.includes(String(values[key][stars-1])),name+' '+stars+'성 설명');
    }
  }
}
// 공통 8등급, 옷장 14부위. 등록 전인 부위도 시험 의상으로 동시 착용과 복원을 확인한다.
{
  assert.deepEqual(game.COSTUME_GRADES,[...game.GUEST_RARITIES]);
  assert.equal(game.COSTUME_GRADES.length,8);
  const odds=game.COSTUME_GRADES.map(grade=>game.COSTUME_DRAW_RULES[grade]);
  assert.deepEqual(odds.map(r=>r.rate),[397,280,170,90,30,20,10,3]);
  assert.deepEqual(odds.map(r=>r.pieces),[1,2,3,5,8,10,12,20]);
  // 사진으로 만든 티셔츠(photo3.py add)는 수시로 늘어나므로 정해 둔 벌 수에서 뺀다.
  const dyed=new Set(Object.values(JSON.parse(fs.readFileSync(path.join(__dirname,'../art/player/base3/wear.json'),'utf8'))).filter(w=>w.dye).map(w=>w.id));
  assert.deepEqual(game.COSTUME_POOLS.map(p=>[p.grade,p.rate,p.items.filter(i=>!dyed.has(i.id)).length,p.pieces]).filter(p=>p[2]),[['일반',397,28,1],['희귀',280,6,2],['레어',170,3,3],['고급',90,4,5],['영웅',30,13,8],['전설',20,7,10]]);
  assert.equal(game.COSTUME_WEIGHT,987);
  // 보상으로 주는 의상도 예외 없이 각 등급에 딱 한 번 들어간다.
  const ids=game.COSTUME_POOLS.flatMap(pool=>pool.items.map(item=>item.id));
  assert.deepEqual(ids.sort(),game.COSTUMES.map(item=>item.id).sort());
  assert.equal(new Set(ids).size,ids.length);
  assert.equal(game.newestTop(game.COSTUME_POOLS).id,'costume-058');
  assert.ok(game.COSTUMES.every(item=>game.COSTUME_GRADES.includes(item.grade)&&game.COSTUME_CATEGORIES[game.costumeCategory(item)]));
  assert.deepEqual(Object.values(game.COSTUME_CATEGORIES),['모자','얼굴','상의','하의','신발','장갑','등','배경','장식','효과']);
  const parts=game.COSTUME_SLOTS;
  assert.equal(new Set(parts).size,16);
  for(const slot of ['top','outer','onepiece'])assert.equal(game.costumeCategory({slot}),'top');
  for(const slot of ['accessory','hand','hair','ornament'])assert.equal(game.costumeCategory({slot}),'accessory');
  for(const slot of ['background','prop','floor'])assert.equal(game.costumeCategory({slot}),'background');
  const s=game.start(),look={};
  s.inn=3;
  for(const slot of [...parts,'outer']){
    const id='trial-'+slot;
    game.COSTUME_BY_ID.set(id,{id,slot});
    s.costume.owned.push(id);
    // 원피스는 상의·하의와 한자리라 아래에서 따로 시험한다.
    if(slot!=='onepiece')look[slot]=id;
  }
  assert.ok(game.applyCostume(s,look));
  assert.deepEqual(game.load(JSON.stringify(s)).costume.equipped,look);
  const layers=game.wornLayers(look).map(item=>item.slot);
  assert.ok(layers.includes('hair')&&layers.indexOf('hair')<layers.indexOf('hat')&&layers.indexOf('hat')<layers.indexOf('ornament'));
  // 원피스: 상의와 하의 자리를 함께 쓰고 외투와 나머지는 그대로 둔다. 머리 장식은 모자, 헤어, 페인트와 함께 쓴다.
  const it=slot=>game.COSTUME_BY_ID.get('trial-'+slot),{top,bottom,...rest}=look,dressed={...rest,onepiece:'trial-onepiece'};
  assert.equal(game.applyCostume(s,{...look,onepiece:'trial-onepiece'}),false);
  assert.deepEqual(s.costume.equipped,look);
  const mixed=JSON.parse(JSON.stringify(s));mixed.costume.equipped.onepiece='trial-onepiece';
  assert.deepEqual(game.load(JSON.stringify(mixed)).costume.equipped,dressed);
  assert.ok(game.applyCostume(s,dressed));
  assert.deepEqual(game.load(JSON.stringify(s)).costume.equipped,dressed);
  const over=game.wornLayers(dressed).map(item=>item.slot);
  assert.ok(over.indexOf('shoes')<over.indexOf('onepiece')&&over.indexOf('onepiece')<over.indexOf('outer'));
  // 옷장: 입어 보면 부딪히는 옷만 벗고, 다시 눌러 벗으면 벗어 둔 옷이 돌아온다.
  const at={...look},aside={},pick=slot=>game.pickCostume(at,aside,it(slot));
  pick('onepiece');assert.deepEqual(at,dressed);
  pick('onepiece');assert.deepEqual(at,look);
  pick('onepiece');pick('bottom');assert.deepEqual(at,look);
  pick('onepiece');pick('ornament');pick('onepiece');
  assert.deepEqual(at,(({ornament,...others})=>others)(look));
  const bare={onepiece:'trial-onepiece'},off={};
  game.pickCostume(bare,off,it('top'));assert.deepEqual(bare,{top:'trial-top'});
  game.pickCostume(bare,off,it('bottom'));assert.deepEqual(bare,{top:'trial-top',bottom:'trial-bottom'});
  game.pickCostume(bare,off,it('top'));assert.deepEqual(bare,{bottom:'trial-bottom'});
  game.pickCostume(bare,off,it('bottom'));assert.deepEqual(bare,{});
  for(const id of s.costume.owned)game.COSTUME_BY_ID.delete(id);
}
// 개발판에서 코스튬만 미리 지급해도 상점과 뽑기 조건은 유지한다.
{
  const s=game.start(),ids=game.COSTUMES.map(item=>item.id);
  s.inn=2;s.gold=10000;
  s.costume.tickets=5;s.costume.pieces=10;
  assert.equal(game.wardrobeOpen(s),false);
  game.grantDevCostumes(s);
  assert.equal(game.wardrobeOpen(s),true);
  assert.deepEqual(s.costume,{tickets:5,pieces:10,owned:ids,equipped:{}});
  assert.equal(game.drawCostumes(s,1),null);
  assert.equal(game.exchangeCostumeTicket(s),false);
  assert.equal(game.buyInnTickets(s,1),false);
  assert.ok(game.applyCostume(s,{top:ids[0],bottom:ids[2],accessory:ids[3]}));
  const full=JSON.stringify(s);
  game.grantDevCostumes(s);
  assert.equal(JSON.stringify(s),full);
  const loaded=game.load(full);
  assert.deepEqual(loaded.costume,s.costume);
  loaded.inn=6;
  loaded.costume.owned.splice(1,1);
  game.grantDevCostumes(loaded);
  assert.deepEqual(loaded.costume.owned,[ids[0],...ids.slice(2),ids[1]]);
  assert.deepEqual(loaded.costume.equipped,s.costume.equipped);
  assert.equal(loaded.costume.tickets,5);
  assert.equal(loaded.costume.pieces,10);
}
// 개발판 옷장. 가방에서 옮길 때, 아직 열리지 않은 여관도 보유량을 잃지 않는다.
{
  const old=game.start(),ticket='costume-gacha-ticket';
  delete old.costume;
  old.guestWorld.items[ticket]=6;
  old.guestWorld.itemNames[ticket]='코스튬 뽑기권';
  old.guestWorld.itemGrades[ticket]='일반';
  old.guestWorld.discoveredItems.push(ticket);
  old.guestWorld.unread.bag.push(ticket);
  let s=game.load(JSON.stringify(old));
  assert.deepEqual(s.costume,{tickets:6,pieces:0,owned:[],equipped:{}});
  for(const key of ['items','itemNames','itemGrades'])assert.ok(!(ticket in s.guestWorld[key]));
  assert.ok(!s.guestWorld.unread.bag.includes(ticket)&&!s.guestWorld.discoveredItems.includes(ticket));
  s=game.load(JSON.stringify(s));
  assert.equal(s.costume.tickets,6);
  s.inn=2;
  game.givePlayerItem(ticket,'뽑기권',1);
  assert.equal(s.costume.tickets,6);
  s.costume.pieces=10;
  assert.equal(game.drawCostumes(s,5),null);
  assert.equal(game.exchangeCostumeTicket(s),false);
  assert.equal(game.applyCostume(s,{}),false);
  s.inn=3;s.welcomeLevels=[2,3];
  s.costume.pieces=0;
  const before=JSON.stringify(s);
  for(const n of [0,-1,2,6,10,'1',NaN])assert.equal(game.drawCostumes(s,n),null);
  assert.equal(game.exchangeCostumeTicket(s),false);
  assert.equal(JSON.stringify(s),before);
  // 웰컴 이벤트 전용 애플북은 어떤 등급 난수가 나와도 뽑히지 않는다.
  assert.deepEqual(game.COSTUMES.map(item=>item.id),Array.from({length:61},(_,i)=>'costume-'+String(i+1).padStart(3,'0')));
  const [,shorts,skirt,paint]=game.COSTUMES;
  assert.deepEqual([shorts.number,shorts.name,shorts.grade,shorts.slot],[2,'검정 반바지','일반','bottom']);
  assert.deepEqual([skirt.number,skirt.name,skirt.grade,skirt.slot],[3,'올리브 롱 스커트','일반','bottom']);
  assert.deepEqual([paint.number,paint.name,paint.grade,paint.slot],[4,'살구색 페인트','일반','accessory']);
  const pale=game.COSTUME_BY_ID.get('costume-026');
  assert.deepEqual([pale.number,pale.name,pale.grade,pale.slot,pale.art],[26,'우윳빛 페인트','레어','accessory','paint']);
  assert.deepEqual(pale.bonus,{hp:1},'우윳빛 페인트의 능력치는 사용자가 정했다(2026-12-24)');
  assert.equal(game.keeperPaint({accessory:pale.id}),pale);
  assert.deepEqual(pale.tones[2],[255,233,226],'새 몸을 처음 그렸을 때의 피부색');
  const drawable=game.COSTUMES;
  const knit=game.COSTUME_BY_ID.get('costume-025');
  assert.deepEqual([knit.number,knit.name,knit.grade,knit.slot],[25,'플럼 니트','일반','top']);
  assert.ok(game.COSTUME_POOLS.find(pool=>pool.grade==='일반').items.includes(knit));
  // 고화질 몸과 옷: 모든 의상에 8방향·걷기·쓸기 그림이 있고, 무대에서 따로 띄우는 손장식만 춤과 활 당기는 그림이 없다.
  const hdPoses=['back','back-left','back-right','front','front-left','front-right','left','right','sweep','walk'];
  // 표정은 새 몸의 얼굴에만 맞아 예전 몸 그림이 없다. 공개판에는 새 몸과 함께 나간다.
  const fresh=game.COSTUMES.filter(item=>item.number>26),older=game.COSTUMES.filter(item=>!fresh.includes(item));
  assert.deepEqual(fresh.map(item=>item.number),Array.from({length:35},(_,i)=>27+i));
  const faces=fresh.slice(0,10);
  // 한 벌로 만든 네 가지(037~040): 머리, 안경 쓴 얼굴, 원피스, 부츠
  const outfit=fresh.slice(10,14);
  assert.deepEqual(outfit.map(item=>[item.slot,item.name,item.grade,item.bonus]),[['hair','땋은 고리 머리','고급',{hp:1}],['face','은테 안경 얼굴','고급',{hp:2}],
    ['onepiece','검은 매듭단추 원피스','레어',{hp:1}],['shoes','검은 앵클 부츠','레어',{hp:1}]],'이름, 등급, 능력치는 사용자가 정했다(2026-12-25)');
  for(const item of outfit)for(const pose of [...hdPoses,'dance','archer']){
    const seen=item.slot!=='face'||!pose.startsWith('back');
    assert.equal(game.newKeeperLayers({[item.slot]:item.id},pose).some(([src])=>src.includes('/'+game.KEEPER_HD.next.wear[item.id]+'/wear-')),seen,item.name+' '+pose);
  }
  {
    const one=game.start(),was=game.keeperStats(one.keeper);one.costume.owned.push(...outfit.map(item=>item.id));
    const worn=Object.fromEntries(outfit.map(item=>[item.slot,item.id]));
    assert.ok(game.applyCostume(one,worn));
    assert.deepEqual(one.costume.equipped,worn,'네 가지를 함께 입는다');
    assert.deepEqual(game.keeperStats(one.keeper),{...was,hp:was.hp+5},'네 가지를 모두 입으면 최대 체력 +5');
    assert.ok(game.applyCostume(one,{}));
    assert.deepEqual(game.keeperStats(one.keeper),was,'모두 벗으면 돌아온다');
  }
  // 진주빛 한 벌(046~051): 뽑기에서 얻은 부위를 착용할 때만 보너스가 더해진다.
  const pearl=fresh.slice(19,25);
  assert.deepEqual(game.drawCollection(pearl[5]),[pearl[5],...pearl.slice(0,5)]);
  assert.deepEqual(game.drawCollection(knit),[knit]);
  const slots=['hair','face','onepiece','shoes','gloves','accessory'];
  const gains=[[3,2],[3,1],[2,1],[2,0],[1,2],[4,0]];
  assert.deepEqual(pearl.map(item=>item.slot),slots);
  assert.deepEqual(pearl.map(item=>item.grade),['전설','전설','영웅','영웅','영웅','전설']);
  {
    const s=game.start(),base=game.keeperStats(s.keeper),initial=s.keeper.hp;
    s.inn=3;
    s.costume.tickets=pearl.length;
    for(const item of pearl){
      const {items}=game.COSTUME_POOLS.find(p=>p.grade===item.grade);
      const rolls=[(item.grade==='영웅'?937.5:967.5)/987,(items.indexOf(item)+.5)/items.length];
      const [result]=game.drawCostumes(s,1,()=>rolls.shift());
      assert.equal(result.item,item);
      assert.equal(result.pieces,0);
    }
    assert.equal(s.costume.tickets,0);
    for(let bits=0;bits<64;bits++){
      const look={},expected={...base};
      pearl.forEach(({slot,id},i)=>{
        if(bits&(1<<i)){
          look[slot]=id;
          expected.hp+=gains[i][0];expected.atk+=gains[i][1];
        }
      });
      assert.ok(game.applyCostume(s,look));
      assert.deepEqual(game.keeperStats(s.keeper),expected);
      const saved=game.load(JSON.stringify(s));
      assert.deepEqual(saved.costume.equipped,look);
      assert.deepEqual(game.keeperStats(saved.keeper),expected);
      assert.equal(saved.keeper.hp,initial+expected.hp-base.hp);
    }
    assert.deepEqual(game.keeperStats(s.keeper),{...base,hp:base.hp+15,atk:base.atk+6});
    for(const pose of [...hdPoses,'dance','archer']){
      const paths=look=>game.newKeeperLayers(look,pose).map(([src])=>src);
      const layers=paths(s.costume.equipped);
      for(const item of pearl){
        const dir=game.KEEPER_HD.next.wear[item.id]||game.KEEPER_HD.next.skin[item.id];
        assert.equal(layers.some(src=>src.includes('/'+dir+'/')),item.slot!=='face'||!pose.startsWith('back'),item.name+' '+pose);
      }
      const solo=paths({gloves:'costume-050',accessory:'costume-051'});
      const moving=['walk','sweep','dance','archer'].includes(pose);
      assert.ok(solo.some(src=>src.includes(moving?'/pearl/head-':'/pearl/body-')),pose);
      assert.ok(solo.some(src=>src.includes('/050-ivory-gloves/wear-')),pose);
      assert.ok(layers.some(src=>src.includes('/050-ivory-gloves/wear-')),pose);
    }
    assert.ok(game.applyCostume(s,{}));assert.deepEqual(game.keeperStats(s.keeper),base);
  }
  // 별빛 다섯 부위는 피부색과 관계없이 조합한다. 051번은 기존 페인트 한 개뿐이다.
  // 표정 15종은 같은 몸, 얼굴선, 머리를 쓴다. 표정을 입고 벗을 때 표정 한 겹만 달라야 한다.
  function checkFaceLayers(look,pose,stack,label){
    const next=game.KEEPER_HD.next;
    const angle=['walk','sweep','archer'].includes(pose)?'front-right':pose==='dance'?'front':pose;
    const base=game.newKeeperLayers({...look,face:undefined},pose);
    const tone=next.skin[look.accessory]||'charcoal',hair=next.wear[look.hair];
    const front=!pose.startsWith('back');
    const index=path=>base.findIndex(([src])=>src===next.art.get(path));
    const body=index(tone+(pose===angle?'/body-':'/head-')+angle);
    assert.ok(body>=0&&!stack.some(([src])=>src.includes('/portrait-')),label);
    if(hair&&front){
      const shade=index('face-shade/'+hair+'-'+angle),bangs=index(hair+'/wear-'+angle);
      assert.ok(body<shade&&shade<bangs,label);
      const reveal=angle.startsWith('front-')&&[23,37,46,57].includes(Number(hair.slice(0,3)));
      const ear=index('ear/'+tone+'-'+angle);
      assert.ok(reveal?ear>bangs:ear===-1,label);
    }else assert.ok(!base.some(([src])=>src.includes('/face-shade/')||src.includes('/ear/')),label);
    if(look.face&&front){
      const dir=next.wear[look.face];
      const native=angle.startsWith('front-')&&((tone==='pearl'&&dir==='047-pearl-eyes')||(tone==='pale'&&dir==='058-brown-eyes'));
      const face=next.art.get(dir+(native?'/original-'+tone+'-':'/wear-')+angle);
      const at=hair?index(hair+'/wear-'+angle):stack.findIndex(([src])=>src===face);
      assert.ok(at>body&&face,label);
      base.splice(at,0,[face]);
    }
    assert.deepEqual(stack,base,label);
  }
  const stars=fresh.slice(25,30);
  assert.deepEqual(game.drawCollection(stars[4]),[stars[4],...stars.slice(0,4)]);
  assert.deepEqual(stars.map(it=>it.slot),['hair','ornament','face','onepiece','effect']);
  assert.deepEqual(stars.map(it=>it.grade),['전설','영웅','전설','영웅','전설']);
  {
    const starSave=game.start(),base=game.keeperStats(starSave.keeper),stats=[[4,1],[1,1],[2,2],[2,1],[3,1],[4,0]];
    const pieces=[...stars,pearl[5]];
    starSave.inn=3;
    starSave.costume.owned=pieces.map(it=>it.id);
    for(let mask=0;mask<64;mask++){
      const look={},expected={...base};
      pieces.forEach(({slot,id},n)=>{
        if(mask&(1<<n)){look[slot]=id;expected.hp+=stats[n][0];expected.atk+=stats[n][1];}
      });
      assert.ok(game.applyCostume(starSave,look));
      const saved=game.load(JSON.stringify(starSave));
      assert.deepEqual(saved.costume.equipped,look);
      assert.deepEqual(game.keeperStats(saved.keeper),expected);
      for(const pose of [...hdPoses,'dance','archer']){
        const stack=game.newKeeperLayers(look,pose),layers=stack.map(([src])=>src);
        const moving=['walk','sweep','dance','archer'].includes(pose);
        const angle=moving?(pose==='dance'?'front':'front-right'):pose;
        const hasFace=look.face===stars[2].id&&!pose.startsWith('back');
        assert.equal(layers.some(src=>src.includes('/054-violet-eyes/wear-'+angle+'.webp')),hasFace,pose);
        checkFaceLayers(look,pose,stack,'표정과 공통 얼굴선을 같은 방향으로 입는다 '+pose);
        for(const it of stars){
          const dir=game.KEEPER_HD.next.wear[it.id];
          const on=look[it.slot]===it.id&&(it.slot!=='face'||!pose.startsWith('back'));
          assert.equal(layers.some(src=>src.includes('/'+dir+'/')),on,it.name+' '+pose);
        }
        if(look.effect){
          assert.ok(layers[0].includes('/056-star-halo/behind-'));
          assert.ok(layers.at(-1).includes('/056-star-halo/wear-'));
        }
      }
    }
    assert.deepEqual(game.keeperStats(starSave.keeper),{...base,hp:base.hp+16,atk:base.atk+6});
    assert.ok(game.applyCostume(starSave,{}));
    assert.deepEqual(game.keeperStats(starSave.keeper),base);
  }
  const track=fresh.slice(30);
  assert.deepEqual(game.drawCollection(game.newestTop(game.COSTUME_POOLS)),[track[1],track[0],...track.slice(2)]);
  assert.deepEqual(track.map(it=>[it.slot,it.grade]),[['hair','영웅'],['face','전설'],['top','영웅'],['bottom','영웅'],['shoes','영웅']]);
  {
    const sample=game.start(),base=game.keeperStats(sample.keeper),parts=[...track,pale];
    const buffs=[[2,1],[2,2],[1,2],[2,1],[2,0],[1,0]];
    sample.inn=3;
    sample.costume.owned=parts.map(i=>i.id);
    for(let mask=0;mask<64;mask++){
      const look={},expected={...base};
      parts.forEach(({slot,id},n)=>{
        if(mask&(1<<n)){look[slot]=id;expected.hp+=buffs[n][0];expected.atk+=buffs[n][1];}
      });
      assert.ok(game.applyCostume(sample,look));
      const saved=game.load(JSON.stringify(sample));
      assert.deepEqual(saved.costume.equipped,look);
      assert.deepEqual(game.keeperStats(saved.keeper),expected);
      for(const pose of [...hdPoses,'dance','archer']){
        const stack=game.newKeeperLayers(look,pose);
        for(const it of track){
          const key='/'+game.KEEPER_HD.next.wear[it.id]+'/';
          const on=look[it.slot]===it.id&&(it.slot!=='face'||!pose.startsWith('back'));
          assert.equal(stack.some(([src])=>src.includes(key)),on,it.name+' '+pose);
          if(it.slot==='face'){
            assert.equal(stack.some(([src])=>src.includes(key+'wear-')||src.includes(key+'original-pale-')),on);
            checkFaceLayers(look,pose,stack,'갈색 눈은 공통 얼굴선 위에 입는다 '+pose);
          }
        }
      }
    }
    assert.ok(game.applyCostume(sample,{}));
    assert.deepEqual(game.keeperStats(sample.keeper),base);
  }
  // 토끼 귀 한 벌(041~045): 머리띠, 머리, 얼굴, 외투, 원피스
  const bunny=fresh.slice(14,19);
  assert.deepEqual(bunny.map(item=>[item.slot,item.name,item.grade,item.bonus]),[['ornament','토끼 귀 리본 머리띠','고급',{hp:1}],['hair','긴 물결 머리','영웅',{hp:3}],
    ['face','메롱 얼굴','영웅',{hp:1,atk:2}],['outer','분홍 리본 케이프','영웅',{hp:2}],['onepiece','하얀 원피스','고급',{hp:2}]],'이름, 등급, 능력치는 사용자가 정했다(2026-12-25)');
  {
    const one=game.start(),was=game.keeperStats(one.keeper);one.costume.owned.push(...bunny.map(item=>item.id));
    const worn=Object.fromEntries(bunny.map(item=>[item.slot,item.id]));
    assert.ok(game.applyCostume(one,worn));
    assert.deepEqual(game.keeperStats(one.keeper),{...was,hp:was.hp+9,atk:was.atk+2},'다섯 가지를 모두 입으면 최대 체력 +9, 공격력 +2');
    const again=game.load(JSON.stringify(one));
    assert.deepEqual(again.costume.equipped,worn,'다섯 가지를 함께 입고 다시 불러온다');
    assert.deepEqual(game.keeperStats(again.keeper),{...was,hp:was.hp+9,atk:was.atk+2},'다시 불러와도 능력치가 그대로다');
    for(const pose of [...hdPoses,'dance','archer']){
      const layers=game.newKeeperLayers(worn,pose).map(([src])=>src),at=item=>layers.findIndex(src=>src.includes('/'+game.KEEPER_HD.next.wear[item.id]+'/wear-'));
      const [ears,hair,face,cape,dress]=bunny.map(at),back=pose.startsWith('back');
      assert.equal(face<0,back,'뒷모습에만 얼굴이 없다 '+pose);
      assert.ok(dress>=0&&dress<cape&&cape<hair&&hair<ears,'원피스 위에 케이프, 그 위에 머리와 머리띠 '+pose);
    }
  }
  // 표정의 등급과 능력치는 사용자가 정했다(2026-12-24). 앞의 여섯은 일반, 뒤의 넷은 희귀다.
  assert.deepEqual(faces.map(item=>[item.name,item.grade,item.bonus]),[['무심한 얼굴','일반',undefined],['화난 얼굴','일반',undefined],['당황한 얼굴','일반',undefined],['뽀뽀하는 얼굴','일반',undefined],
    ['우는 얼굴','일반',undefined],['찡그린 얼굴','일반',undefined],['웃는 얼굴','희귀',{atk:1}],['눈 감은 얼굴','희귀',{atk:1}],['뚱한 얼굴','희귀',{hp:1}],['윙크하는 얼굴','희귀',{hp:1}]]);
  for(const face of faces){
    const one=game.start(),was=game.keeperStats(one.keeper);
    one.costume.owned.push(face.id);
    assert.ok(game.applyCostume(one,{face:face.id}),face.name);
    const now=game.keeperStats(one.keeper);
    assert.deepEqual([now.hp-was.hp,now.atk-was.atk,now.luck-was.luck],[face.bonus?.hp||0,face.bonus?.atk||0,0],face.name);
    assert.ok(game.applyCostume(one,{}));
    assert.deepEqual(game.keeperStats(one.keeper),was,face.name+' 해제');
  }
  for(const face of faces)for(const pose of [...['front','front-left','front-right','left','right'],'walk','sweep','dance','archer'])
    assert.ok(game.newKeeperLayers({face:face.id},pose).some(([src])=>src.includes('/'+game.KEEPER_HD.next.wear[face.id]+'/wear-')),face.name+' '+pose);
  for(const pose of ['back','back-left','back-right'])assert.equal(game.newKeeperLayers({face:faces[0].id},pose).length,game.newKeeperLayers({},pose).length,'뒷모습에는 표정이 없다');
  assert.deepEqual(Object.keys(game.KEEPER_HD.wear).sort(),older.map(item=>item.id).sort());
  assert.deepEqual(Object.keys(game.KEEPER_HD.body).sort(),[...hdPoses,'dance','archer'].sort());
  for(const item of older){
    const art=game.KEEPER_HD.wear[item.id];
    assert.deepEqual(Object.keys(art).filter(key=>key!=='dance'&&key!=='archer').sort(),hdPoses,item.name);
    for(const act of ['dance','archer'])assert.equal(Boolean(art[act]),item.slot!=='hand',item.name+' '+act);
    for(const src of Object.values(art))assert.ok(fs.existsSync(path.join(__dirname,"..","dev",src.split("?")[0])),src);
  }
  // 자세마다 그림을 받은 옷은 새 몸과 함께만 쓰고, 예전 상의나 페인트와 입으면 예전 그림으로 돌아간다.
  const smooth=game.KEEPER_HD.smooth,denim=game.COSTUME_BY_ID.get('costume-012');
  for(const [outfit,on] of [[{top:'costume-025',bottom:'costume-012'},true],[{bottom:'costume-012'},true],[{top:'costume-001',bottom:'costume-012'},false],
    [{top:'costume-025',bottom:'costume-012',accessory:'costume-004'},false],[{},false]]){
    for(const pose of [...hdPoses,'dance']){
      assert.equal(game.keeperBase(outfit,pose)===smooth.body[pose],on,JSON.stringify(outfit)+pose);
      if(outfit.bottom)assert.equal(game.costumeArt(denim,pose,outfit),(on?smooth.wear:game.KEEPER_HD.wear)['costume-012'][pose]);
    }
  }
  // 천이 뒤따르는 장면에서 몸은 같은 순간의 춤 자세를 쓴다.
  assert.deepEqual([0,23,24,35,59,60,83].map(game.followPose),[11,47,10,0,24,0,0]);
  assert.equal(game.costumeArt(denim,'archer',{top:'costume-025',bottom:'costume-012'}),game.KEEPER_HD.wear['costume-012'].archer);
  for(const src of [denim.icon,...Object.values(smooth.wear['costume-012']),...Object.values(smooth.follow),...Object.values(smooth.body)])assert.ok(fs.existsSync(path.join(__dirname,"..","dev",src.split("?")[0])),src);
  // 옷을 바꿔도 같은 본판에서 겹만 바뀐다.
  const full={top:'costume-025',bottom:'costume-012',hair:'costume-024'},newPoses=[...hdPoses,'dance','archer'];
  for(const src of game.NEW_KEEPER_ART)assert.ok(fs.existsSync(path.join(__dirname,"..","dev",src.split("?")[0])),src);
  // Pages 배포 시 공개판과 공유하는 그림 주소에만 ../가 붙는다. 조회 이름은 그대로여야 한다.
  {
    const staged=logic.replace(/'img\/innkeeper\/(?=[\w/-]+\.webp\?h=)/g,"'../img/innkeeper/");
    const shared=new Function(staged+'\nreturn {KEEPER_HD,COSTUMES,newKeeperLayers};')();
    assert.equal(shared.KEEPER_HD.next.art.size,game.NEW_KEEPER_ART.length);
    for(const [name,src] of game.KEEPER_HD.next.art)assert.equal(shared.KEEPER_HD.next.art.get(name),'../'+src,name);
    for(const item of shared.COSTUMES){
      const icon=game.COSTUME_BY_ID.get(item.id).icon;
      assert.equal(item.icon,icon.startsWith('img/innkeeper/')?'../'+icon:icon,item.name);
    }
    for(const pose of newPoses){
      const look={...full,hand:'costume-010'};
      const expected=game.newKeeperLayers(look,pose).map(row=>row.map(src=>'../'+src));
      assert.deepEqual(shared.newKeeperLayers(look,pose),expected,pose);
    }
  }
  for(const pose of newPoses){
    const parts=outfit=>game.newKeeperLayers(outfit,pose)?.map(pair=>pair.map(src=>src?.split('?')[0].replace('img/innkeeper/','').replace(new RegExp('-(?:'+pose+'|front-right|front)\\.webp$'),'')));     // 머리는 동작에서도 서 있는 그림을 옮겨 쓴다
    assert.equal(parts({})[0][0],'charcoal/body',pose);
    assert.equal(parts({accessory:'costume-004'})[0][0],'light/body',pose);
    assert.equal(parts({accessory:'costume-026'})[0][0],'pale/body',pose);
    const worn=parts(full),at=name=>worn.findIndex(([src])=>src===name);
    assert.ok(at('charcoal/body')<at('012-wide-denim/wear')&&at('012-wide-denim/wear')<at('025-plum-knit/wear')&&at('025-plum-knit/wear')<at('024-black-bob/wear'),pose);
    assert.equal(worn[at('012-wide-denim/wear')][1],'025-plum-knit/cut',pose);
    const next=game.KEEPER_HD.next;
    assert.deepEqual(parts({...full,face:'unknown'}),worn,pose);
    assert.deepEqual(parts({...full,onepiece:'costume-045'}),parts({hair:full.hair,onepiece:'costume-045'}),pose);
    // 61종 단독 및 함께 입을 수 있는 모든 두 부위를 양쪽 순서로 입힌다.
    const moving=['walk','sweep','dance','archer'].includes(pose);
    for(const [i,a] of game.COSTUMES.entries()){
      for(const b of [null,...game.COSTUMES.slice(i+1)]){
        if(b&&(a.slot===b.slot||[a,b].some(it=>it.slot==='onepiece')&&[a,b].some(it=>['top','bottom'].includes(it.slot))))continue;
        const items=b?[a,b]:[a],look=Object.fromEntries(items.map(it=>[it.slot,it.id]));
        const stack=game.newKeeperLayers(look,pose),names=stack.map(([src])=>src);
        const label=items.map(it=>it.name).join(' + ')+' '+pose;
        if(b)assert.deepEqual(stack,game.newKeeperLayers({[b.slot]:b.id,[a.slot]:a.id},pose),label);
        const skin=next.skin[look.accessory]||'charcoal';
        assert.equal(names.filter(src=>src.includes('/body-')).length,1,label);
        assert.equal(stack.find(([src])=>src.includes('/body-')).length,1,'몸을 잘라 내는 판이 없어야 한다 '+label);
        assert.ok(names.some(src=>src.includes('/'+skin+'/body-'+pose+'.webp')),label);
        assert.equal(names.filter(src=>src.includes('/'+skin+'/head-')).length,moving?1:0,label);
        // 맨몸에는 그늘을 더하지 않고, 옷을 입을 때는 목과 손 위에 한 번만 올린다.
        const shade=names.indexOf(next.art.get('skin-shade/cast-'+pose));
        const torso=look.top||look.onepiece||look.outer;
        if(torso){
          const arms=names.indexOf(next.art.get(skin+'/arms-'+pose));
          assert.ok(shade>arms&&arms>=0&&shade<names.indexOf(next.art.get(next.wear[torso]+'/wear-'+pose)),label);
          assert.equal(names.filter(src=>src.includes('/skin-shade/')).length,1,label);
        }else assert.equal(shade,-1,label);
        for(const {id,slot} of items){
          const dir=next.wear[id]||next.skin[id];
          assert.ok(dir,id);
          const visible=!(slot==='face'&&pose.startsWith('back')||slot==='hand'&&moving);
          assert.equal(names.some(src=>src.includes('/'+dir+'/')),visible,label);
        }
        if(look.face||look.hair)checkFaceLayers(look,pose,stack,label);
        if(look.gloves&&!moving){
          const glove=stack.find(([src])=>src.includes('/'+next.wear[look.gloves]+'/'));
          for(const key of ['onepiece','outer','top'])if(look[key])
            assert.ok(glove.slice(1).some(src=>src.includes('/'+next.wear[look[key]]+'/wear-')),label);
        }
        if(look.hair&&look.back){
          const at=(slot,part)=>names.findIndex(src=>src.includes('/'+next.wear[look[slot]]+'/'+part+'-'));
          const tail=at('hair','behind'),pack=at('back','behind');
          if(tail>=0&&pack>=0)assert.ok(tail<pack,label);
          assert.equal(at('hair','wear')<at('back','wear'),pose.startsWith('back'),label);
        }
        if(look.hair&&look.hand&&!moving){
          const at=slot=>names.findIndex(src=>src.includes('/'+next.wear[look[slot]]+'/wear-'));
          assert.equal(at('hair')<at('hand'),pose.startsWith('front'),label);
        }
      }
    }
    // 새 부위: 모자는 솟은 머리카락을, 외투는 옆으로 나온 윗옷을 지우고 가장 위와 바깥에 놓인다. 표정은 머리와 머리카락 사이다
    const fake=['hat/wear','hat/cut','face/wear','bag/wear','bag/behind','coat/wear','coat/cut','shoe/wear','glove/wear'].map(name=>[name+'-'+pose,'img/innkeeper/'+name+'-'+pose+'.webp']);
    const fakeWear={'t-hat':'hat','t-face':'face','t-bag':'bag','t-coat':'coat','t-shoe':'shoe','t-glove':'glove'};
    for(const [name,src] of fake)next.art.set(name,src);
    Object.assign(next.wear,fakeWear);
    const all=parts({...full,hat:'t-hat',face:'t-face',back:'t-bag',outer:'t-coat',shoes:'t-shoe',gloves:'t-glove'}),spot=name=>all.findIndex(([src])=>src===name);
    const row=['bag/behind','charcoal/body','shoe/wear','012-wide-denim/wear','025-plum-knit/wear','coat/wear','bag/wear'],top=['face/wear','024-black-bob/wear','hat/wear'];
    for(const list of [row,top])for(let i=0;i<list.length;i++)assert.ok(spot(list[i])>=0&&(!i||spot(list[i-1])<spot(list[i])),list[i]+' '+pose);
    assert.ok(spot('glove/wear')>spot('coat/wear'),pose);
    assert.deepEqual(all[spot('024-black-bob/wear')].slice(1),['hat/cut'],pose);
    assert.deepEqual(all[spot('012-wide-denim/wear')].slice(1),['025-plum-knit/cut','coat/cut'],pose);
    // 원피스는 팔 다음, 외투 앞에 놓고 옆으로 나온 곳은 외투가 지운다. 머리 장식은 모자 위에 놓고 페인트와 함께 쓴다
    const extra=['dress/wear','dress/over','ribbon/wear','coat/over'].map(name=>name+'-'+pose);
    for(const name of extra)next.art.set(name,'img/innkeeper/'+name+'.webp');
    Object.assign(next.wear,{'t-dress':'dress','t-ribbon':'ribbon'});
    const gown=parts({hair:'costume-024',accessory:'costume-004',hat:'t-hat',ornament:'t-ribbon',outer:'t-coat',shoes:'t-shoe',onepiece:'t-dress'}),find=name=>gown.findIndex(([src])=>src===name);
    for(const list of [['light/body','shoe/wear','light/arms','dress/wear','coat/wear'],['024-black-bob/wear','hat/wear','ribbon/wear']])
      for(let i=0;i<list.length;i++)assert.ok(find(list[i])>=0&&(!i||find(list[i-1])<find(list[i])),list[i]+' '+pose);
    assert.deepEqual(gown[find('dress/wear')].slice(1),['coat/cut'],pose);
    if(pose==='dance')assert.ok(find('light/hands')<find('dress/over')&&find('dress/over')<find('coat/over'));
    for(const name of [...fake.map(([name])=>name),...extra])next.art.delete(name);
    for(const id of [...Object.keys(fakeWear),'t-dress','t-ribbon'])delete next.wear[id];
  }
  // 저장한 착장으로 다시 열 때도 페인트가 전용 몸보다 우선한다. 첫 화면과 모험에서 같은 그림 선택 함수를 쓴다.
  const hd=game.KEEPER_HD;
  for(const pose of Object.keys(hd.body)){
    for(const top of [undefined,game.COSTUMES[0].id,knit.id]){
      assert.equal(game.keeperBase({top,accessory:paint.id},pose),hd.wear[paint.id][pose],paint.name+' '+pose);
      const expected=top===knit.id?hd.smooth.body[pose]??hd.body[pose]:hd.body[pose];
      assert.equal(game.keeperBase({top},pose),expected,'기본 착장 또는 니트 '+pose);
    }
  }
  const common=drawable.filter(item=>item.grade==='일반'),rare=drawable.filter(item=>item.grade==='희귀'),scarce=drawable.filter(item=>item.grade==='레어'),fine=drawable.filter(item=>item.grade==='고급'),hero=drawable.filter(item=>item.grade==='영웅');
  assert.deepEqual(scarce,[pale,...outfit.slice(2)]);
  assert.deepEqual(fine,[...outfit.slice(0,2),bunny[0],bunny[4]]);
  assert.deepEqual(hero,[game.COSTUME_BY_ID.get('costume-010'),...bunny.slice(1,4),...pearl.slice(2,5),stars[1],stars[3],track[0],...track.slice(2)]);
  const legend=drawable.filter(item=>item.grade==='전설');
  assert.deepEqual(legend,[pearl[0],pearl[1],pearl[5],stars[0],stars[2],stars[4],track[1]]);
  assert.deepEqual(rare.map(item=>item.id),['costume-020','costume-022','costume-033','costume-034','costume-035','costume-036']);
  for(let i=0;i<game.COSTUME_WEIGHT;i++){
    const pool=i<397?common:i<677?rare:i<847?scarce:i<937?fine:i<967?hero:legend;
    for(let j=0;j<pool.length;j++){
      const rolls=[(i+.5)/game.COSTUME_WEIGHT,(j+.5)/pool.length];
      assert.equal(game.rollCostume(()=>rolls.shift()),pool[j]);
    }
  }
  const draws=game.drawCostumes(s,5,()=>0);
  assert.deepEqual(draws.map(r=>r.pieces),[0,1,1,1,1,1]);
  assert.equal(s.costume.tickets,1);
  assert.equal(s.costume.pieces,5);
  assert.equal(game.drawCostumes(s,5),null);
  const first=draws[0].item;
  assert.deepEqual([first.id,first.number,first.name,first.grade,first.slot],['costume-001',1,'흰 티','일반','top']);
  assert.equal(game.applyCostume(s,{hat:first.id}),false);
  assert.equal(game.applyCostume(s,{[first.slot]:first.id}),true);
  assert.equal(game.applyCostume(s,{hat:'not-owned'}),false);
  assert.deepEqual(s.costume.equipped,{[first.slot]:first.id});
  assert.equal(game.drawCostumes(s,1,()=>0)[0].pieces,1);
  assert.equal(game.drawCostumes(s,1),null);
  s=game.load(JSON.stringify(s));
  assert.deepEqual(s.costume,{tickets:0,pieces:6,owned:[first.id,'costume-010'],equipped:{[first.slot]:first.id}});
  assert.ok(game.applyCostume(s,{}));
  assert.deepEqual(s.costume.equipped,{});
  // 예전 착용 기록에서는 단종 의상만 제외한다.
  const legacy=game.start();
  legacy.inn=6;legacy.welcomeLevels=[2,3,5];
  legacy.costume={tickets:5,pieces:10,owned:['demo-crown',first.id,'demo-ocean'],equipped:{hat:'demo-crown',top:first.id}};
  const trial=game.load(JSON.stringify(legacy));
  assert.deepEqual(trial.costume,{tickets:5,pieces:10,owned:[first.id,'costume-010'],equipped:{top:first.id}});
  assert.equal(game.applyCostume(trial,{hat:'demo-crown'}),false);
  assert.deepEqual(game.drawCostumes(trial,5,()=>0.4).map(r=>r.pieces),[0,1,1,1,1,1]);
  assert.equal(trial.costume.tickets,0);
  assert.equal(trial.costume.pieces,15);
  assert.ok(game.exchangeCostumeTicket(trial));
  assert.equal(trial.costume.tickets,1);
  assert.equal(trial.costume.pieces,5);
  assert.deepEqual(trial.guestWorld.items,{});
  const dirty=JSON.parse(JSON.stringify(trial));
  Object.assign(dirty.costume,{tickets:-1,pieces:0.5,owned:['unknown',first.id,first.id],equipped:{hat:first.id,hand:'unknown'}});
  assert.deepEqual(game.load(dirty).costume,{tickets:0,pieces:0,owned:[first.id,'costume-010'],equipped:{}});
}
// 상의 한 분류에서 두 벌을 입는다. 시험용 외투는 조회용 목록에만 넣는다.
{
  const [tee,shorts,skirt]=game.COSTUMES,coat={id:'test-outer',slot:'outer'};
  game.COSTUME_BY_ID.set(coat.id,coat);
  assert.equal(game.costumeCategory(tee),'top');
  assert.equal(game.costumeCategory(coat),'top');
  const both={outer:coat.id,top:tee.id};
  assert.deepEqual(game.wornLayers(both),[tee,coat]);
  let s=game.start();
  s.inn=6;
  s.costume.owned=[tee.id];
  assert.equal(game.applyCostume(s,both),false);
  s.costume.owned.push(coat.id);
  assert.ok(game.applyCostume(s,both));
  s=game.load(JSON.stringify(s));
  assert.deepEqual(s.costume.equipped,both);
  assert.equal(game.applyCostume(s,{top:coat.id,outer:tee.id}),false);
  assert.deepEqual(s.costume.equipped,both);
  assert.equal(game.applyCostume(s,{bottom:shorts.id}),false);
  s.costume.owned.push(shorts.id);
  assert.ok(game.applyCostume(s,{...both,bottom:shorts.id}));
  s=game.load(JSON.stringify(s));
  assert.deepEqual(game.wornLayers(s.costume.equipped),[shorts,tee,coat]);
  assert.equal(game.applyCostume(s,{bottom:skirt.id}),false);
  s.costume.tickets=2;
  assert.equal(game.drawCostumes(s,1,()=>2.5/game.COSTUME_POOLS[0].items.length)[0].item,skirt);
  assert.equal(game.drawCostumes(s,1,()=>2.5/game.COSTUME_POOLS[0].items.length)[0].pieces,1);
  assert.ok(game.applyCostume(s,{...both,bottom:skirt.id}));
  s=game.load(JSON.stringify(s));
  assert.deepEqual(game.wornLayers(s.costume.equipped),[tee,skirt,coat]);
  for(const item of [coat,tee,shorts,skirt]){
    assert.ok(game.applyCostume(s,{[item.slot]:item.id}));
    s=game.load(JSON.stringify(s));
    assert.deepEqual(game.wornLayers(s.costume.equipped),[item]);
  }
  game.COSTUME_BY_ID.delete(coat.id);
}
// 페인트는 독립된 한 칸을 쓰고 옷을 벗거나 색을 빼도 나머지 착장은 유지한다.
{
  const [tee,,skirt,paint]=game.COSTUMES;
  const clothes={top:tee.id,bottom:skirt.id},look={...clothes,accessory:paint.id};
  let s=game.start();
  s.inn=6;
  s.costume.owned=[tee.id,skirt.id];
  assert.equal(game.applyCostume(s,look),false);
  s.costume.tickets=2;
  assert.equal(game.drawCostumes(s,1,()=>3.5/game.COSTUME_POOLS[0].items.length)[0].item,paint);
  assert.equal(game.drawCostumes(s,1,()=>3.5/game.COSTUME_POOLS[0].items.length)[0].pieces,1);
  assert.ok(game.applyCostume(s,look));
  s=game.load(JSON.stringify(s));
  assert.equal(game.keeperPaint(s.costume.equipped),paint);
  assert.deepEqual(game.wornLayers(s.costume.equipped),[tee,skirt]);
  assert.ok(game.applyCostume(s,clothes));
  assert.equal(game.keeperPaint(s.costume.equipped),null);
  assert.deepEqual(game.wornLayers(s.costume.equipped),[tee,skirt]);
}
const dodoring = game.GUESTS.find(g => g.id === 'dodoring');
const bami = game.GUESTS.find(g => g.id === 'bami');
const haeba = game.GUESTS.find(g => g.id === 'haeba');
const puru = game.GUESTS.find(g => g.id === 'puru');
const dor = game.GUESTS.find(g => g.id === 'dor');
const namuna = game.GUESTS.find(g => g.id === 'namuna');
const jinuk = game.GUESTS.find(g => g.id === 'jinuk');
const bosong = game.GUESTS.find(g => g.id === 'bosong');
const yeoul = game.GUESTS.find(g => g.id === 'yeoul');
const beoseo = game.GUESTS.find(g => g.id === 'beoseo');
const chamusae = game.GUESTS.find(g => g.id === 'chamusae');
const danhong = game.GUESTS.find(g => g.id === 'danhong');
const soongi = game.GUESTS.find(g => g.id === 'soongi');
const solpangu = game.GUESTS.find(g => g.id === 'solpangu');
const eunaeng = game.GUESTS.find(g => g.id === 'eunaeng');
const mogu = game.GUESTS.find(g => g.id === 'mogu');
const todok = game.GUESTS.find(g => g.id === 'todok');
const miyo = game.GUESTS.find(g => g.id === 'miyo');
const deokcheol = game.GUESTS.find(g => g.id === 'sleepy-duck');
const dulian = game.GUESTS.find(g => g.id === 'dulian');
const hamtori = game.GUESTS.find(g => g.id === 'hamtori');
const jweri = game.GUESTS.find(g => g.id === 'jweri');
const inn8Guests=['kamo','ollu','rangcho','sutkong'].map(id=>game.GUESTS.find(g=>g.id===id));
const [kamo,ollu,rangcho,sutkong]=inn8Guests;
for(const guest of game.GUESTS)assert.ok(guest.giftLine?.trim(),guest.name+' 선물 대사 누락');
assert.equal(new Set(game.GUESTS.map(g=>g.giftLine)).size,game.GUESTS.length,'손님별 선물 대사 중복');
// 노션 ‘손님 취향’의 순서대로 도감 두 줄을 확인한다. 비워 둔 칸은 채우지 않는다.
const tasteRows = {
  카모:['버서, 올루, 온천','도도링, 차무새, 찜질방'],
  올루:['으냉, 카모, 식당','차무새, 햄토리, 온천'],
  랑초:['해바, 나무나, 온천','둘이안, 차무새, 찜질방'],
  숯콩:['찜질방, 둘이안, 두더진','온천, 여울, 지눅'],
  도도링:['버서, 굴이, 식당','솔팡우, 으냉, 온천'],
  바미:['도르, 단홍, 온천','차무새, 미연, 식당'],
  푸루:['해바, 나무나, 온천','차무새, 숭이, 식당'],
  해바:['푸루, 으냉','온천, 두더진'],
  도르:['바미, 온천, 지눅','여울'],
  여울:['보송, 박쥐 날개 튀김','지눅, 온천, 도르'],
  버서:['도도링, 여울, 온천','도르, 해바'],
  나무나:['버서, 해바, 식당',''],
  지눅:['온천, 도르, 버서','해바, 여울'],
  보송:['뼈다귀 스프, 해바','도르, 온천, 지눅'],
  단홍:['도르, 바미, 온천','해바'],
  차무새:['나무나, 해바','온천, 박쥐 날개 튀김, 뼈다귀 스프'],
  숭이:['보송, 온천, 박쥐 날개 튀김','차무새, 뼈다귀 스프'],
  솔팡우:['차무새, 식당, 나무나','도도링, 온천'],
  으냉:['솔팡우, 여울, 식당','도르, 도도링, 온천'],
  굴이:['여울, 지눅, 차무새','해바'],
  두더진:['지눅, 숭이, 식당','해바, 도르'],
  미연:['여울, 보송','온천, 식당, 해바'],
  덕철이:['온천, 보송, 여울','해바, 차무새'],
  둘이안:['도르, 온천','보송, 바미'],
  햄토리:['해바, 보송, 식당','온천, 여울'],
  줴리:['식당, 두더진, 차무새','온천'],
};
const tasteNames = new Map([
  ...game.GUESTS.map(g=>['guest:'+g.id,g.name]),
  ...game.RECIPE_CATALOG.map(d=>['dish:'+d.id,d.name]),
  ...game.INN_SERVICES.map(s=>['service:'+s.id,s.name])
]);
assert.equal(Object.keys(tasteRows).length,game.GUESTS.length);

assert.equal(game.TASTE_SLOTS,3);
for(const guest of game.GUESTS){
  const rows=[guest.likes,guest.dislikes].map(keys=>keys.map(key=>tasteNames.get(key)).join(', '));
  assert.deepEqual(rows,tasteRows[guest.name],guest.name+' 취향');
  for(const [field,label] of [['likes','좋아하는 것'],['dislikes','싫어하는 것']]){
    const tastes=guest[field]||[];
    assert.ok(tastes.length<=game.TASTE_SLOTS,guest.name+' '+label+' 한도 초과 '+tastes.join(', '));
  }
}
const initialGuestStats = { dodoring: 1, bami: 1, haeba: 1, puru: 1, dor: 1, namuna: 1, jinuk: 1, bosong: 1, yeoul: 1, beoseo: 1, chamusae: 1, danhong: 1, soongi: 1, solpangu: 1, eunaeng: 1, mogu: 1, todok: 1, miyo: 1, 'sleepy-duck': 1, dulian: 1, hamtori: 1, jweri: 1, kamo: 1, ollu: 1, rangcho: 1, sutkong: 1 };
assert.deepEqual([jinuk.number, jinuk.name, jinuk.village], [7, '지눅', '네이처 마을']);
assert.equal(jinuk.adventureRank, 'F');
assert.equal(jinuk.firstVisitWhen({ hotSpringLevel: 0, hotSpringBuildEnd: 1 }), false);
assert.equal(jinuk.firstVisitWhen({ hotSpringLevel: 1 }), true);
const worldArt = JSON.parse(html.match(/const WORLD=(.*);\n\/\/ ===== WORLD DATA END/)[1]);
// 회전 도중에는 불투명도를 유지하고 인사 뒤에는 옆모습으로 되돌아가지 않는다.
{
  const source=html.slice(html.indexOf('const GUEST_FADE_MS='),html.indexOf('function playGuestWalks('));
  const {pose,fade}=new Function('WALK_CYCLE_MS',source+';return {pose:guestWalkPose,fade:GUEST_FADE_MS}')(800);
  for(const [id,art] of Object.entries(worldArt.guests)){
    const stride=art.sideWalk||art.walk;
    for(const entering of [true,false]){
      const turn=entering?art.arrive:art.depart;
      const start=entering?800:fade;
      for(const greetingPose of entering?[null,art.front]:[null]){
        const duration=800+540+fade+(greetingPose?1100:0);
        const walk={entering,stride,turn,walkMs:800,turnMs:540,greetingPose,duration};
        for(let n=0;n<turn.frames;n++){
          const step=pose(walk,start+n*540/turn.frames,false);
          assert.equal(step.sheet,turn,id);
          assert.deepEqual([step.frame,step.opacity,step.progress],[n,1,entering?1:0],id);
        }
        const edge=pose(walk,entering?duration-fade/2:fade/2,false);
        assert.equal(edge.opacity,.5,id);
        assert.equal(edge.sheet,greetingPose||turn,id);
        assert.equal(edge.frame,entering&&!greetingPose?turn.frames-1:0,id);
        assert.equal(pose(walk,entering?799:start+540,false).sheet,stride,id);
        if(greetingPose)assert.equal(pose(walk,start+540,false).greeting,true,id);
      }
    }
  }
  const turns=game.SOLPANGU_CUES.filter(c=>c.pose==='arrive');
  assert.equal(turns[0].frames.at(-1),turns[1].frame);
  assert.deepEqual([...turns[0].frames,...turns[2].frames],
    Array.from({length:worldArt.guests.solpangu.arrive.frames},(_,i)=>i));
}
const duckArt = ['sleepy-duck','sleepy-duck-2','sleepy-duck-3'];
for (const [idx,id] of duckArt.entries()) {
  const sheet = worldArt.guests[id].doze;
  assert.deepEqual([sheet.columns,sheet.frames],[4,[32,48,64][idx]]);
  assert.equal(sheet.src.split('?')[0], 'img/guests/'+id+'/doze.webp');
}
const hdArt = new Set();
for(const id of ['hamtori','soongi','chamusae','solpangu','namuna','haeba','jinuk','danhong','dor','beoseo','bosong','eunaeng','puru']){
  for(const [i,suffix] of ['','-2','-3'].entries()){
    const key=id+suffix;
    hdArt.add(key);
    const art=worldArt.guests[key];
    const poses=['front','portrait','blink','soakBlink','idle','walk','walkFront','walkBack','sideWalk','lookAround','doze','arrive','depart','turn'];
    if(id==='eunaeng'){
      poses.push('welcome');
      assert.equal(art.welcome.src.split('?')[0],'img/guests/'+key+'/lantern-lift.webp');
    }
    if(id==='puru'){
      poses.push('herbScent');
      assert.equal(art.herbScent.src.split('?')[0],'img/guests/'+key+'/herb-scent.webp');
    }
    if(id==='bosong'){
      poses.push('spinThread');
      assert.equal(art.spinThread.src.split('?')[0],'img/guests/'+key+'/spin-thread.webp');
    }
    if(id==='beoseo'){
      poses.push('guidePath');
      assert.equal(art.guidePath.src.split('?')[0],'img/guests/'+key+'/guide-path.webp');
    }
    if(id==='danhong'){
      poses.push('checkCloth');
      assert.equal(art.checkCloth.src.split('?')[0],'img/guests/'+key+'/check-cloth.webp');
    }
    for(const pose of poses){
      const {w,h,columns,frames,baseFrames}=art[pose];
      const grid=['front','portrait'].includes(pose)?[1,1,1]:
        ['blink','soakBlink'].includes(pose)?[6,12,4]:
        ['arrive','depart','turn'].includes(pose)?[6,24,pose==='turn'?4:6]:
        [12,96,pose==='doze'?[32,48,64][i]:12];
      const cell=id==='hamtori'?160:pose==='portrait'?768:256;
      assert.deepEqual([w,h,columns,frames,baseFrames??frames],[cell,cell,...grid],key+' '+pose);
    }
    const bath=worldArt.hotSpring.guests[key];
    assert.deepEqual([bath.columns,bath.frames,bath.baseFrames],[12,96,12],key);
  }
}
for(const id of new Set([...Object.keys(initialGuestStats),'dodoring-2','dodoring-3','bami-2','bami-3','mogu-2','mogu-3','todok-2','todok-3','miyo-2','miyo-3',...duckArt.slice(1),'dulian-2','dulian-3',...hdArt,'jweri-2','jweri-3'])){
  const pose=worldArt.restaurant.guests[id];
  if(hdArt.has(id)||inn8Guests.some(g=>g.id===id))assert.deepEqual([pose.columns,pose.frames,pose.baseFrames],[12,96,24],id);
  else assert.deepEqual([pose.columns,pose.frames],[1,24],id);
  assert.equal(pose.src.split('?')[0],'img/restaurant/dining/'+id+'.webp');
}
for(const id of ['dodoring-3','bami-2','bami-3','mogu','mogu-2','mogu-3','todok','todok-2','todok-3','miyo','miyo-2','miyo-3',...duckArt,'jweri',...hdArt,'jweri-2','jweri-3']){
  const art=worldArt.guests[id];
  for(const pose of ['front','portrait','idle','blink','walkFront','walkBack','lookAround','soakBlink'])
    assert.ok(art[pose].src.startsWith('img/guests/'+id+'/'),id+' '+pose);
  for(const pose of ['walk','sideWalk','arrive','depart','turn']){
    for(const dir of ['left','right'])assert.ok(art[pose][dir].includes('/'+id+'/') && art[pose][dir].includes('-'+dir+'.webp'));
  }
  assert.equal(worldArt.hotSpring.guests[id].src.split('?')[0],'img/hot-spring/soak-'+id+'.webp');
}
assert.equal(worldArt.guests['bami-3'].attack.frames,8);
assert.deepEqual([namuna.number,namuna.name,namuna.village,namuna.occupation,namuna.adventureRank,namuna.lodging.weight],
  [5,'나무나','네이처 마을','카페 주인','F',1]);
assert.equal(dor.number, 6);
assert.equal(dor.name, '도르');
assert.equal(dor.village, '네이처 마을');
assert.equal(dor.occupation, '베테랑 공사 인부');
assert.equal(dor.adventureRank, 'F');
assert.equal(dor.lodging.weight, dodoring.lodging.weight);
assert.equal(puru.number, 3);
assert.equal(puru.name, '푸루');
assert.equal(puru.village, '네이처 마을');
assert.equal(puru.occupation, '약초 채집꾼');
assert.equal(puru.adventureRank, 'F');
assert.equal(dodoring.number, 1);
assert.equal(bami.number, 2);
assert.equal(haeba.number, 4);
assert.equal(haeba.name, '해바');
assert.equal(haeba.village, '네이처 마을');
assert.equal(haeba.adventureRank, 'F');
assert.equal(haeba.occupation, '정원사');
assert.equal(dodoring.village, '네이처 마을');
assert.equal(bami.village, '네이처 마을');
assert.equal(bami.occupation, '수리공');
assert.ok(game.BAMI_CUES.find(cue => cue.id === 'trade').text.includes(bami.occupation));
const minute = 60000, hour = 60 * minute;
const firstStayMs = 10 * minute;
assert.equal(game.DODORING_CARD_CUES.filter(cue => cue.text).at(-1).text, '10분만 쉬었다가 갈게요.');

for (const [ms, expected] of [[0, '0초'], [1000, '1초'], [59999, '59초'], [minute, '1분'],
  [2 * minute - 1, '1분'], [2 * minute, '2분'], [hour - 1, '59분'], [hour, '1시간'], [hour + minute - 1, '1시간'],
  [hour + minute, '1시간 1분'], [2 * hour, '2시간'], [158 * minute, '2시간 38분'], [12 * hour - 1, '11시간 59분']]) {
  assert.equal(game.formatElapsedTime(ms), expected);
}

function finishedOpening(level = 1) {
  const state = game.start();
  state.inn = level;
  state.welcomeLevels = [2, 3, 5].filter(n=>n<=level);
  state.openingCue = '';
  return state;
}
function spawnRoom(rank = roll, member = roll) {
  const previous=roll;roll=0;queuedRolls=[];
  game.classifyReturns();
  roll=previous;
  queuedRolls = [rank, member];
  return game.spawnGuest();
}
function firstRoom(guest) { game.completeGuestIntroduction(guest, game.LODGING_SERVICE); }
// Selection tests start at the end of a trip. The travel tests below run the full journey.
function prepareReturn(state, guest, leftMs = 0) {
  if (!state.discovered.includes(guest.id)) state.discovered.push(guest.id);
  if (!state.guestWorld.introduced.includes(guest.id)) state.guestWorld.introduced.push(guest.id);
  state.guestJournals[guest.id].trip = { id: 'test-return', name: '검사용 여정', durationMs: Math.max(minute, leftMs), leftMs, xp: 0, items: {} };
}

// Menu data and tastes in these dining scenarios exist only in this test process.
{
  const fish={id:'test-fish',price:85},rice={id:'test-rice',price:30},soup={id:'test-soup',price:55};
  const originalLikes=bami.likes,originalDislikes=bami.dislikes,initialDraws=draws;
  const originalRoll=roll;
  const dining=game.INN_SERVICES.find(service=>service.id==='restaurant');
  const stock=(s,dish,n)=>game.storePreparedDish(s,dish.id,n);
  function diningInn(level){
    let s=finishedOpening(5);
    for(const guest of game.GUESTS)prepareReturn(s,guest,8*hour);
    s.dodoringLetter='read';s.newGuestNotice='';s.gangdamCue='';s.nextGuest=1e12;
    s.guestWorld.merchantGuide='read';
    s.restaurantBuilt=true;s.restaurantLevel=level;
    s=game.load(JSON.stringify(s));prepareReturn(s,bami);
    return s;
  }
  const pudding=game.RECIPE_CATALOG.find(r=>r.id==='slime-pudding');
  assert.deepEqual([pudding.name,pudding.category,pudding.price,pudding.gold,pudding.ms],['슬라임 푸딩','간식',530,100,15*minute]);
  const ingredients={'slime-jelly':1,leaf:2,twig:2};
  let kitchen=diningInn(1);
  prepareReturn(kitchen,bami,8*hour);
  kitchen.gold=100;kitchen.guestWorld.items={...ingredients};
  assert.deepEqual(game.learnedRecipes(kitchen),[]);
  assert.equal(game.startCooking(pudding.id),false);
  assert.deepEqual(kitchen.guestWorld.items,ingredients);assert.equal(kitchen.gold,100);
  game.givePlayerItem(pudding.recipeItem,'슬라임 푸딩 레시피',1);
  assert.deepEqual(game.learnedRecipes(kitchen),[pudding]);
  const stockedKitchen=JSON.stringify(kitchen);
  for(const id of Object.keys(ingredients)){
    kitchen.guestWorld.items[id]--;
    assert.equal(game.startCooking(pudding.id),false);
    assert.equal(kitchen.gold,100);
    kitchen.guestWorld.items[id]++;
  }
  kitchen.gold=99;assert.equal(game.startCooking(pudding.id),false);kitchen.gold=100;
  assert.ok(game.startCooking(pudding.id));assert.deepEqual(kitchen.guestWorld.items,{});assert.deepEqual(kitchen.guestWorld.recipes,[pudding.id]);
  assert.equal(kitchen.gold,0);assert.equal(kitchen.cookingEnd-kitchen.t,15*minute);
  assert.equal(game.startCooking(pudding.id),false);
  assert.equal(game.collectCookedDish(pudding.id),false);
  assert.equal(game.storePreparedDish(kitchen,'dev-sample-fish',4),false);
  game.advance(10*minute,true);kitchen=game.load(JSON.stringify(kitchen));
  assert.equal(kitchen.cookingEnd-kitchen.t,5*minute);
  game.advance(5*minute-1,true);assert.deepEqual(kitchen.preparedDishes,{});
  game.advance(1,true);kitchen=game.load(JSON.stringify(kitchen));
  assert.deepEqual(kitchen.preparedDishes,{});
  assert.deepEqual([kitchen.cookingRecipe,kitchen.cookingEnd],[pudding.id,0]);
  prepareReturn(kitchen,bami);assert.equal(game.checkIn(bami,dining),false);
  assert.equal(game.collectCookedDish('unknown'),false);
  assert.ok(game.collectCookedDish(pudding.id));
  assert.equal(game.collectCookedDish(pudding.id),false);
  kitchen=game.load(JSON.stringify(kitchen));
  assert.deepEqual(kitchen.preparedDishes,{[pudding.id]:1});
  assert.deepEqual([kitchen.cookingRecipe,kitchen.cookingEnd],['',0]);
  prepareReturn(kitchen,bami);assert.ok(game.checkIn(bami,dining));
  assert.equal(kitchen.gold,0);assert.deepEqual(kitchen.dishSales,[]);
  // Offline checkout just before Seoul midnight belongs to yesterday, even if the game reopened today.
  const midnight=Date.UTC(2026,11,7,15),reopened=midnight+minute;
  game.advance(12*minute,true,undefined,reopened);
  assert.equal(kitchen.gold,530);
  const week=game.dishSalesReport(kitchen,7,reopened);
  assert.deepEqual(week.rows,[{id:pudding.id,quantity:1,gold:530}]);
  assert.equal(week.buckets[5].gold,530);
  assert.equal(game.dishSalesReport(kitchen,1,reopened).quantity,0);
  assert.equal(game.dishSalesReport(kitchen,1,midnight-1).buckets[5].quantity,1);
  assert.deepEqual(game.recentDishSales(kitchen.dishSales,reopened),kitchen.dishSales);
  assert.deepEqual(game.recentDishSales(kitchen.dishSales,reopened+6*24*hour),[]);
  assert.deepEqual(game.recentDishSales(undefined,reopened),[]);
  kitchen=game.load(stockedKitchen);
  game.storePreparedDish(kitchen,pudding.id,998);
  assert.ok(game.startCooking(pudding.id));
  assert.equal(game.storePreparedDish(kitchen,pudding.id,1),false);
  game.setQuickWork(true);game.advance(4999,false);
  assert.equal(kitchen.preparedDishes[pudding.id],998);
  game.advance(1,false);assert.equal(kitchen.preparedDishes[pudding.id],998);
  assert.equal(game.storePreparedDish(kitchen,pudding.id,1),false);
  kitchen=game.load(JSON.stringify(kitchen));
  assert.ok(game.collectCookedDish(pudding.id));
  assert.equal(kitchen.preparedDishes[pudding.id],999);
  kitchen.gold=100;kitchen.guestWorld.items={...ingredients};
  assert.equal(game.startCooking(pudding.id),false);
  assert.deepEqual(kitchen.guestWorld.items,{...ingredients});assert.equal(kitchen.gold,100);
  kitchen=game.load(stockedKitchen);
  game.setQuickWork(true);assert.ok(game.startCooking(pudding.id));
  assert.equal(kitchen.cookingEnd-kitchen.t,5000);
  game.advance(2500,false);game.setQuickWork(false);
  assert.equal(kitchen.cookingEnd-kitchen.t,7.5*minute);
  game.setQuickWork(true);game.setQuickWork(false);
  assert.equal(kitchen.cookingEnd-kitchen.t,7.5*minute);
  // 요리 강화: 6단계 모두 성공 확률 50%. 실패 시 한 번만 수량 보존을 판정하고 강화가 끝난다.
  {
    const oldRoll=roll;
    const rates=Array(6).fill(0.5);
    assert.deepEqual(game.COOKING_ENHANCE_CHANCES,rates);
    const finished=(prepare)=>{
      kitchen=game.load(stockedKitchen);
      if(prepare)prepare(kitchen);
      assert.ok(game.startCooking(pudding.id));
      assert.deepEqual([kitchen.cookingQuantity,kitchen.cookingStep,kitchen.cookingEnhanceDone],[1,0,false]);
      assert.equal(game.canEnhanceCookedDish(),false);
      assert.equal(game.enhanceCookedDish(pudding.id),null);
      game.advance(15*minute,true);kitchen=game.load(JSON.stringify(kitchen));
      assert.equal(game.cookedQuantity(),1);
      kitchen.gold=100000;
      return kitchen;
    };
    // 각 단계에서 성공 확률과 같은 난수는 실패하고, 바로 아래 값은 성공한다.
    roll=0;queuedRolls=[];
    finished();
    for(const [step,chance] of rates.entries()){
      assert.equal(game.canEnhanceCookedDish(),true);
      assert.equal(game.nextEnhanceChance(),chance);
      const saved=JSON.stringify(kitchen);
      queuedRolls=[chance,.05];
      assert.deepEqual(game.enhanceCookedDish(pudding.id),{success:false,preserved:false,chance,cost:200,quantity:1,done:true});
      assert.equal(queuedRolls.length,0);
      // 첫 시도(1개)부터 마지막 시도(32개)까지 보존하면 직전 수량으로 종료한다.
      kitchen=game.load(saved);
      const gold=kitchen.gold,quantity=2**step;
      queuedRolls=[chance,.05-Number.EPSILON];
      assert.deepEqual(game.enhanceCookedDish(pudding.id),{success:false,preserved:true,chance,cost:200,quantity,done:true});
      kitchen=game.load(JSON.stringify(kitchen));
      assert.deepEqual([kitchen.gold,kitchen.cookingStep,kitchen.cookingPreserved,game.cookedQuantity()],[gold-200,step,true,quantity]);
      assert.deepEqual([game.nextEnhanceChance(),game.enhanceCookedDish(pudding.id)],[0,null]);
      assert.ok(game.collectCookedDish(pudding.id));
      assert.deepEqual(kitchen.preparedDishes,{[pudding.id]:quantity});
      assert.equal(kitchen.cookingPreserved,false);
      assert.equal(game.collectCookedDish(pudding.id),false);
      kitchen=game.load(saved);
      queuedRolls=[chance-Number.EPSILON,0];
      const result=game.enhanceCookedDish(pudding.id);
      assert.deepEqual(result,{success:true,preserved:false,chance,cost:200,quantity:2**(step+1),done:step===5});
      assert.deepEqual(queuedRolls,[0]); // 성공하면 보존 난수를 뽑지 않는다.
      queuedRolls=[];
    }
    // 전부 성공하면 64개가 되고 더는 강화할 수 없다.
    assert.deepEqual([game.cookedQuantity(),game.nextEnhanceChance(),game.canEnhanceCookedDish()],[64,0,false]);
    assert.equal(game.enhanceCookedDish(pudding.id),null);
    assert.equal(game.enhanceCookedDish('unknown'),null);
    kitchen=game.load(JSON.stringify(kitchen));
    assert.deepEqual([kitchen.cookingQuantity,kitchen.cookingStep,kitchen.cookingEnhanceDone],[64,6,true]);
    assert.ok(game.collectCookedDish(pudding.id));
    assert.deepEqual(kitchen.preparedDishes,{[pudding.id]:64});
    assert.deepEqual([kitchen.cookingQuantity,kitchen.cookingStep,kitchen.cookingEnhanceDone],[1,0,false]);
    // 운 1당 1%p, 최대 50%. 3회 성공 뒤 4회째 실패하면 보존 시 8개, 일반 실패 시 1개.
    for(const [luck,limit] of [[1,.06],[10,.15],[45,.5],[100,.5]]){
      for(const preserveRoll of [limit-Number.EPSILON,limit]){
        finished();
        game.keeperBonuses.set(kitchen.keeper,{hp:0,atk:0,luck});
        queuedRolls=[0,0,0,.5,preserveRoll];
        for(const quantity of [2,4,8])assert.equal(game.enhanceCookedDish(pudding.id).quantity,quantity);
        const result=game.enhanceCookedDish(pudding.id);
        assert.equal(result.preserved,preserveRoll<limit);
        assert.equal(result.quantity,preserveRoll<limit?8:1);
        assert.equal(queuedRolls.length,0);
      }
    }
    // 첫 시도에 실패하면 1개로 끝난다.
    for(const failRoll of [rates[0],0.99]){
      roll=failRoll;queuedRolls=[];
      finished();
      assert.deepEqual(game.enhanceCookedDish(pudding.id),{success:false,preserved:false,chance:rates[0],cost:200,quantity:1,done:true});
      assert.deepEqual([game.nextEnhanceChance(),game.canEnhanceCookedDish(),game.enhanceCookedDish(pudding.id)],[0,false,null]);
      assert.ok(game.collectCookedDish(pudding.id));
      assert.deepEqual(kitchen.preparedDishes,{[pudding.id]:1});
    }
    // 두 번 성공한 뒤 실패하면 모아 둔 수량도 잃고 1개가 된다. 저장하고 다시 열어도 이어진다.
    roll=.5;queuedRolls=[];
    finished();
    queuedRolls=[0.49,0.26];
    assert.equal(game.enhanceCookedDish(pudding.id).quantity,2);
    assert.equal(game.enhanceCookedDish(pudding.id).quantity,4);
    kitchen=game.load(JSON.stringify(kitchen));
    assert.deepEqual([kitchen.cookingQuantity,kitchen.cookingStep,kitchen.cookingEnhanceDone,game.nextEnhanceChance()],[4,2,false,rates[2]]);
    queuedRolls=[rates[2]];
    assert.deepEqual(game.enhanceCookedDish(pudding.id),{success:false,preserved:false,chance:rates[2],cost:200,quantity:1,done:true});
    kitchen=game.load(JSON.stringify(kitchen));
    assert.deepEqual([kitchen.cookingQuantity,kitchen.cookingEnhanceDone,game.canEnhanceCookedDish()],[1,true,false]);
    assert.ok(game.collectCookedDish(pudding.id));
    assert.deepEqual(kitchen.preparedDishes,{[pudding.id]:1});
    // 강화한 수량이 접시 한 칸(999개)에 다 담길 때만 강화할 수 있다.
    roll=0;queuedRolls=[];
    finished(k=>game.storePreparedDish(k,pudding.id,990));
    for(const quantity of [2,4,8])assert.equal(game.enhanceCookedDish(pudding.id).quantity,quantity);
    assert.deepEqual([game.canEnhanceCookedDish(),game.enhanceCookedDish(pudding.id)],[false,null]);
    assert.ok(game.collectCookedDish(pudding.id));
    assert.equal(kitchen.preparedDishes[pudding.id],998);
    // 슬라임 푸딩은 강화 시도마다 200골드를 낸다. 골드가 모자라면 아무것도 바뀌지 않는다.
    assert.equal(game.cookingEnhanceCost(pudding.id),200);
    roll=0;queuedRolls=[];
    finished();kitchen.gold=450;
    assert.equal(game.enhanceBlock(),'');
    assert.equal(game.enhanceCookedDish(pudding.id).cost,200);assert.equal(kitchen.gold,250);
    assert.equal(game.enhanceCookedDish(pudding.id).success,true);assert.equal(kitchen.gold,50);
    assert.deepEqual([game.canEnhanceCookedDish(),game.enhanceBlock()],[false,'gold']);
    {
      const before=JSON.stringify(kitchen),beforeDraws=draws;
      assert.equal(game.enhanceCookedDish(pudding.id),null);
      assert.equal(JSON.stringify(kitchen),before);assert.equal(draws,beforeDraws);
    }
    kitchen.gold=199;assert.equal(game.enhanceBlock(),'gold');
    kitchen.gold=200;assert.equal(game.enhanceBlock(),'');
    assert.ok(game.enhanceCookedDish(pudding.id));assert.equal(kitchen.gold,0);
    assert.ok(game.collectCookedDish(pudding.id));
    roll=0.99;queuedRolls=[];
    finished();kitchen.gold=200;
    assert.equal(game.enhanceCookedDish(pudding.id).success,false);assert.equal(kitchen.gold,0);
    assert.equal(game.enhanceBlock(),'none');
    assert.ok(game.collectCookedDish(pudding.id));
    // 접시 자리가 모자라면 골드는 그대로 두고 막힌다.
    roll=0;queuedRolls=[];
    finished(k=>game.storePreparedDish(k,pudding.id,998));kitchen.gold=1000;
    assert.deepEqual([game.enhanceBlock(),game.enhanceCookedDish(pudding.id),kitchen.gold],['space',null,1000]);
    assert.ok(game.collectCookedDish(pudding.id));
    // 옛 저장의 완성 요리는 1개·0단계로 시작하고, 잘못된 값은 범위 안으로 고쳐 읽는다.
    finished();
    const legacy=JSON.parse(JSON.stringify(kitchen));
    delete legacy.cookingQuantity;delete legacy.cookingStep;delete legacy.cookingEnhanceDone;delete legacy.cookingPreserved;
    kitchen=game.load(JSON.stringify(legacy));
    assert.equal(kitchen.cookingPreserved,false);
    assert.deepEqual([kitchen.cookingQuantity,kitchen.cookingStep,kitchen.cookingEnhanceDone,game.canEnhanceCookedDish()],[1,0,false,true]);
    for(const bad of [{cookingQuantity:9999,cookingStep:99,cookingEnhanceDone:false},{cookingQuantity:-3,cookingStep:'x',cookingEnhanceDone:'yes'},{cookingQuantity:64,cookingStep:1,cookingEnhanceDone:false}]){
      kitchen=game.load(JSON.stringify({...legacy,...bad}));
      assert.ok(kitchen.cookingQuantity>=1&&kitchen.cookingQuantity<=2**kitchen.cookingStep);
      assert.ok(kitchen.cookingStep>=0&&kitchen.cookingStep<=6);
      assert.equal(kitchen.cookingEnhanceDone,kitchen.cookingStep>=6);
    }
    kitchen=game.load(JSON.stringify({...legacy,cookingQuantity:9999,cookingStep:99}));
    assert.deepEqual([kitchen.cookingQuantity,kitchen.cookingStep,kitchen.cookingEnhanceDone],[64,6,true]);
    // 조리 중이거나 요리가 없으면 강화 기록은 남기지 않는다.
    kitchen=game.load(JSON.stringify({...legacy,cookingRecipe:'',cookingQuantity:8,cookingStep:3,cookingEnhanceDone:true}));
    assert.deepEqual([kitchen.cookingQuantity,kitchen.cookingStep,kitchen.cookingEnhanceDone],[1,0,false]);
    roll=oldRoll;queuedRolls=[];
    console.log('요리 강화(6단계 모두 50%·성공 시 2배·실패 시 운에 따른 수량 보존·접시 한도·저장 복원) 검사 통과');
  }
  // 도감에서 발견하기 전에도 좋아하는 요리를 먼저 주문하고, 싫어하는 요리는 재고에 남긴다.
  for(const [guest,id] of [[bosong,'bone-soup'],[soongi,'fried-bat-wings'],[yeoul,'fried-bat-wings']]){
    const inn=diningInn(2);
    prepareReturn(inn,guest);
    assert.ok(stock(inn,pudding,1)&&game.storePreparedDish(inn,id,1));
    assert.deepEqual(game.diningChoices(inn,guest).map(d=>d.id),[id]);
    roll=.99;
    assert.ok(game.checkIn(guest,dining));
    assert.deepEqual(inn.guests[0].meals.map(d=>d.id),[id]);
    assert.deepEqual(inn.preparedDishes,{[pudding.id]:1});
    assert.ok(game.load(JSON.stringify(inn)).guestJournals[guest.id].known.includes('dish:'+id));
  }
  for(const [guest,id] of [[soongi,'bone-soup'],[chamusae,'bone-soup'],[chamusae,'fried-bat-wings']]){
    const inn=diningInn(2);
    prepareReturn(inn,guest);
    assert.ok(game.storePreparedDish(inn,id,1));
    assert.equal(game.checkIn(guest,dining),false);
    assert.ok(stock(inn,pudding,1));
    assert.ok(game.checkIn(guest,dining));
    assert.deepEqual(inn.preparedDishes,{[id]:1});
  }
  roll=originalRoll;
  game.RECIPE_CATALOG.push(fish,rice,soup);
  bami.likes=['dish:test-fish'];bami.dislikes=['dish:test-soup'];
  const fishId=fish.id,soupId=soup.id;
  const legacyDishes=diningInn(2);
  delete legacyDishes.dishDisplay;
  legacyDishes.preparedDishes={[rice.id]:2,[fishId]:3};
  assert.deepEqual(game.load(JSON.stringify(legacyDishes)).dishDisplay,[rice.id,fishId]);
  for(const [slots,want] of [[[fishId,fishId],[fishId,'']],[['missing',rice.id,fishId],['',rice.id]]]){
    const saved=game.load(JSON.stringify({...legacyDishes,dishDisplay:slots}));
    assert.deepEqual(saved.dishDisplay,want);
    assert.deepEqual(saved.preparedDishes,legacyDishes.preparedDishes);
  }
  let fullShelf=diningInn(2);
  assert.ok(game.storePreparedDish(fullShelf,fishId,998));
  assert.ok(game.storePreparedDish(fullShelf,fishId,4));
  assert.equal(game.storePreparedDish(fullShelf,fishId,1),false);
  assert.ok(game.storePreparedDish(fullShelf,soupId,999));
  assert.deepEqual(fullShelf.preparedDishes,{[fishId]:999,[soupId]:999});
  // Earlier test builds allowed larger stacks. Apply the same limit on restore.
  fullShelf.preparedDishes[fishId]=1002;
  fullShelf=game.load(JSON.stringify(fullShelf));
  assert.deepEqual(fullShelf.preparedDishes,{[fishId]:999,[soupId]:999});
  prepareReturn(fullShelf,bami);roll=.99;
  assert.ok(game.checkIn(bami,dining));
  assert.deepEqual(fullShelf.preparedDishes,{[fishId]:998,[soupId]:999});
  assert.ok(game.storePreparedDish(fullShelf,fishId,4));
  assert.equal(fullShelf.preparedDishes[fishId],999);
  roll=originalRoll;
  // An old build already charged materials for the pudding and served one tasting to a guest.
  let legacy=diningInn(1);
  legacy.gold=0;legacy.quickTimers=true;
  legacy.preparedDishes={'dev-sample-fish':4,'dev-sample-soup':1};
  legacy.cookingRecipe=pudding.id;legacy.cookingEnd=legacy.t+5000;
  legacy.dishSales=[{id:'dev-sample-fish',hour:Math.floor(Date.now()/3600000),gold:85,quantity:1}];
  legacy.guestJournals[bami.id].trip=null;
  legacy.guests=[{id:1,characterId:bami.id,roomRate:0,total:minute,left:minute,extraRolls:0,wantsService:false,meals:[{id:'dev-sample-soup',price:55}]}];
  legacy=game.load(JSON.stringify(legacy));
  assert.deepEqual(legacy.preparedDishes,{});assert.deepEqual(legacy.dishSales,[]);
  assert.equal(legacy.guests[0].meals,undefined);assert.equal(game.visitBill(legacy.guests[0]).total,55);
  game.advance(5000,false);assert.deepEqual(legacy.preparedDishes,{});
  assert.ok(game.collectCookedDish(pudding.id));
  assert.deepEqual(legacy.preparedDishes,{[pudding.id]:1});
  assert.deepEqual(game.learnedRecipes(legacy),[]);assert.equal(game.startCooking(pudding.id),false);
  legacy=game.load(JSON.stringify(legacy));game.advance(minute,true);
  assert.equal(legacy.gold,55);assert.deepEqual(legacy.dishSales,[]);
  // Enough portions and rooms for three, but only one or two free stools.
  for(const level of [1,2]){
    let room=diningInn(level);roll=.99;
    assert.ok(stock(room,rice,10));
    assert.ok(game.checkIn(bami,dining));
    if(level===2){prepareReturn(room,dor);assert.ok(game.checkIn(dor,dining));}
    room=game.load(JSON.stringify(room));
    assert.equal(room.guests.filter(stay=>stay.service?.id===dining.id).length,level);
    const next=level===1?dor:namuna;
    prepareReturn(room,next);
    assert.equal(game.checkIn(next,dining),false);
    assert.equal(room.preparedDishes[rice.id],10-level);
    const doubleBooking=JSON.stringify({...room,restaurantLevel:1});
    game.advance(10*minute,false);
    assert.ok(game.checkIn(next,dining));
    assert.equal(room.preparedDishes[rice.id],9-level);
    if(level===2){
      // Old saves could hold two simultaneous level-1 orders. Both still settle once.
      room=game.load(doubleBooking);
      assert.equal(room.guests.filter(stay=>stay.service?.id===dining.id).length,1);
      room=game.load(JSON.stringify(room));
      game.advance(10*minute,true);
      assert.deepEqual([room.gold,room.preparedDishes[rice.id],game.dishSalesReport(room,7).quantity],[60,8,2]);
    }
  }
  roll=originalRoll;
  let s=diningInn(1);
  assert.equal(game.checkIn(bami,dining),false);
  assert.ok(stock(s,soup,6));assert.equal(game.checkIn(bami,dining),false);
  // 진열대가 가득 차도 보관할 수 있다. 좋아하는 음식이라도 진열하기 전에는 주문하지 않는다.
  assert.ok(stock(s,fish,1));
  assert.deepEqual(s.dishDisplay,[soupId]);
  assert.equal(game.checkIn(bami,dining),false);
  assert.ok(game.setDisplayedDish(s,0,fishId));
  assert.deepEqual(game.diningChoices(s,bami),[fish]);
  assert.ok(game.setDisplayedDish(s,0,''));
  assert.ok(stock(s,fish,1));
  s=game.load(JSON.stringify(s));
  assert.deepEqual(s.dishDisplay,['']);
  assert.equal(game.checkIn(bami,dining),false);
  assert.ok(game.setDisplayedDish(s,0,soupId));
  assert.ok(stock(s,soup,2));assert.deepEqual(s.preparedDishes,{'test-soup':8,'test-fish':2});
  s=diningInn(2);
  assert.ok(stock(s,rice,3)&&stock(s,fish,2)&&stock(s,soup,1));
  const quantities={...s.preparedDishes};
  assert.equal(game.setDisplayedDish(s,2,fishId),false);
  assert.equal(game.setDisplayedDish(s,0,pudding.id),false);
  assert.ok(game.setDisplayedDish(s,0,fishId));
  assert.deepEqual(s.dishDisplay,[fishId,rice.id]);
  assert.ok(game.setDisplayedDish(s,0,soupId));
  assert.deepEqual(s.preparedDishes,quantities);
  assert.deepEqual(game.diningChoices(s,bami),[rice]);
  assert.ok(game.takePreparedDish(s,soupId));
  s=game.load(JSON.stringify(s));
  assert.deepEqual(s.dishDisplay,['',rice.id]);
  assert.deepEqual(game.diningChoices(s,bami),[rice]);
  assert.ok(game.setDisplayedDish(s,0,fishId));
  assert.deepEqual(s.guestJournals.bami.known,[]);
  const initialGold=s.gold;
  roll=0;
  assert.ok(game.checkIn(bami,dining));
  assert.deepEqual(s.guests[0].meals,[fish,fish,rice,rice]);
  assert.equal(s.gold,initialGold);assert.deepEqual(s.preparedDishes,{[rice.id]:1});
  assert.equal(game.visitBill(s.guests[0]).total,230);
  // A second guest can only order the single portion still on the shelf.
  prepareReturn(s,dor);
  assert.ok(game.checkIn(dor,dining));
  assert.deepEqual(s.guests[1].meals,[rice]);assert.deepEqual(s.preparedDishes,{});
  prepareReturn(s,namuna);assert.equal(game.checkIn(namuna,dining),false);
  assert.ok(stock(s,soup,5));
  s=game.load(JSON.stringify(s));
  fish.price=999;
  assert.equal(game.visitBill(s.guests[0]).total,230);fish.price=85;
  // At the meal boundary another facility receives the guest. Pay both fees on departure.
  s.hotSpringLevel=2;roll=.99;
  for(const stay of s.guests)stay.wantsService=true;
  game.advance(Math.max(...s.guests.map(g=>g.left)),false);
  assert.ok(s.guests.every(stay=>stay.service?.id==='hot-spring'));
  assert.equal(s.gold,initialGold);assert.deepEqual(s.dishSales,[]);
  const totals=s.guests.map(stay=>game.visitBill({...stay,left:0}).total);
  assert.equal(totals.reduce((a,b)=>a+b,0),260+2*36);
  s=game.load(JSON.stringify(s));
  game.advance(Math.max(...s.guests.map(g=>g.left)),true);
  assert.equal(s.gold,initialGold+332);
  const sales=game.dishSalesReport(s,7);
  assert.deepEqual([sales.quantity,sales.gold],[5,260]); // The other 72 gold came from the spring.
  assert.deepEqual(sales.rows,[{id:rice.id,quantity:3,gold:90},{id:fish.id,quantity:2,gold:170}]);
  s=game.load(JSON.stringify(s));game.advance(1000,true);
  assert.equal(s.gold,initialGold+332);assert.deepEqual(game.dishSalesReport(s,7),sales);
  // Time and price follow the portions actually served. The seat frees at the deadline,
  // including after reopening a save mid-meal with the five-second work code active.
  for(const [draw,portions,minutes] of [[.5,1,10],[.12,2,15],[.04,3,20],[0,4,25]]){
    s=diningInn(1);stock(s,fish,4);game.setQuickWork(true);
    roll=draw;
    assert.ok(game.checkIn(bami,dining));
    assert.equal(s.guests[0].meals.length,portions);
    assert.equal(s.guests[0].service.until,minutes*minute);
    game.advance(minute,false);
    s=game.load(JSON.stringify(s));
    game.advance((minutes-1)*minute-1,true);
    assert.equal(s.guests[0].service.id,dining.id);assert.equal(s.gold,0);
    game.advance(1,true);
    assert.equal(s.guests.length,0);assert.equal(s.gold,85*portions);
  }
  // If a favorite companion arrives during dinner, the order keeps its original deadline.
  s=diningInn(1);stock(s,fish,1);roll=0;
  assert.ok(game.checkIn(bami,dining));
  bami.likes.push('guest:dor');
  prepareReturn(s,dor);roll=.99;
  assert.ok(game.checkIn(dor,game.LODGING_SERVICE));
  assert.equal(s.guests[0].company,'like');assert.equal(s.guests[0].left,10*minute);
  bami.likes.pop();
  // A resident with little time left can order only whole portions that fit.
  for(const [remaining,portions] of [[10*minute-1,0],[10*minute,1],[15*minute-1,1],[15*minute,2],[24*minute,3]]){
    s=diningInn(1);roll=.99;assert.ok(game.checkIn(bami,game.LODGING_SERVICE));
    const stay=s.guests[0];stay.left=remaining;stay.wantsService=true;
    stock(s,fish,4);roll=0;
    game.advance(1,false);
    assert.equal(stay.meals?.length||0,portions);
    assert.equal(s.preparedDishes[fish.id],4-portions);
    assert.equal(stay.left,remaining-1);
    if(portions)assert.equal(stay.service.until-(stay.total-remaining),(5+5*portions)*minute);
    else assert.equal(stay.service,undefined);
  }
  // A resident can dine during the room clock. The room and food share one final payment.
  s=diningInn(1);stock(s,fish,1);roll=0;
  assert.ok(game.checkIn(bami,game.LODGING_SERVICE));
  const resident=s.guests[0];
  assert.deepEqual(resident.meals,[fish]);assert.equal(resident.service.id,dining.id);
  const roomPrice=9*Math.ceil(resident.total/(10*minute));
  game.advance(resident.service.until,false);
  assert.equal(s.gold,0);assert.equal(resident.service,undefined);
  s=game.load(JSON.stringify(s));game.advance(s.guests[0].left,true);
  assert.equal(s.gold,85+roomPrice);
  const frequencies=[0,0,0,0];
  for(let i=0;i<100;i++)frequencies[game.diningPortions((i+.5)/100)-1]++;
  assert.deepEqual(frequencies,[75,20,4,1]);
  assert.deepEqual([0,.01,.05,.25,.999].map(game.diningPortions),[4,3,2,1,1]);
  // Hunger is capped per visit even if more portions are stocked before checkout.
  s=diningInn(1);stock(s,fish,12);roll=0;
  assert.ok(game.checkIn(bami,dining));
  game.advance(s.guests[0].left,true);
  assert.equal(s.guests.length,0);assert.equal(s.gold,340);assert.equal(s.preparedDishes[fish.id],8);
  draws=initialDraws;roll=originalRoll;queuedRolls=[];bami.likes=originalLikes;bami.dislikes=originalDislikes;
  game.RECIPE_CATALOG.splice(game.RECIPE_CATALOG.indexOf(fish),3);
  console.log('식당 레벨별 정원·접시·품절·요리 선호·최대 네 개·퇴장 합산 및 저장 복원 검사 통과');
}

// Registering artwork alone does not introduce a guest or start a trip.
const beforeHaebaDebut = finishedOpening(1);
assert.equal(bosong.name, '보송');
assert.equal(bosong.adventureRank, 'F');
assert.ok(!beforeHaebaDebut.discovered.includes(bosong.id));
game.startGuestTrip(bosong);
assert.equal(beforeHaebaDebut.guestJournals.bosong.trip, null);
assert.equal(game.checkIn(bosong, game.LODGING_SERVICE, true), false);
game.startGuestTrip(jinuk);
assert.equal(beforeHaebaDebut.guestJournals.jinuk.trip, null);
assert.equal(game.checkIn(jinuk, game.LODGING_SERVICE, true), false);
game.startGuestTrip(dor);
assert.equal(beforeHaebaDebut.guestJournals.dor.trip, null);
assert.equal(game.checkIn(dor, game.LODGING_SERVICE, true), false);
game.startGuestTrip(puru);
assert.equal(beforeHaebaDebut.guestJournals.puru.trip, null);
assert.equal(game.checkIn(puru, game.LODGING_SERVICE, true), false);
game.startGuestTrip(haeba);
assert.equal(beforeHaebaDebut.guestJournals.haeba.trip, null);
assert.equal(game.checkIn(haeba, game.LODGING_SERVICE, true), false);
assert.equal(game.spawnGuest(), false);
assert.deepEqual(beforeHaebaDebut.discovered, []);

const opening = game.start();
const afterOpeningSeed = draws;
assert.equal(opening.guestWorld.bagUnlocked,false);
assert.equal(opening.guestWorld.itemGuide,'');
assert.equal(opening.guestWorld.relicsUnlocked,false);
assert.deepEqual(opening.guestLevels, initialGuestStats);
assert.deepEqual(opening.affinity, initialGuestStats);
assert.deepEqual(opening.evolution, initialGuestStats);
game.advance(60000, true);
assert.equal(opening.guests.length, 0);
opening.discovered.push(dodoring.id);
opening.openingCue = 'card';
assert.equal(game.checkIn(dodoring), false);
assert.equal(game.spawnGuest(), false);
assert.equal(draws, afterOpeningSeed);

// 이미 기록한 대상은 새 취향으로 해석하되, 이용하지 않은 시설까지 미리 공개하지 않는다.
{
  const old=finishedOpening(7);
  old.hotSpringLevel=1;
  old.guestWorld.merchantGuide='read';
  for(const guest of [dodoring,bami])prepareReturn(old,guest,8*hour);
  for(const guest of [bosong,jinuk,soongi])prepareReturn(old,guest);
  old.guestWorld.waiting=[{id:'bosong',kind:'room'},{id:'jinuk',kind:'room'},{id:'soongi',kind:'service'}];
  old.guestJournals.bosong.known=['guest:jinuk','dish:bone-soup'];
  old.guestJournals.soongi.known=['service:restaurant'];
  const inn=game.load(JSON.stringify(old));
  assert.ok(game.checkIn(bosong,game.LODGING_SERVICE));
  assert.ok(game.checkIn(jinuk,game.LODGING_SERVICE));
  assert.equal(inn.guests.find(stay=>stay.characterId===bosong.id).company,'roomOnly');
  assert.deepEqual(inn.guestJournals.bosong.known,['guest:jinuk','dish:bone-soup']);
  assert.ok(!inn.guestJournals.soongi.known.includes('service:hot-spring'));
  assert.ok(game.checkIn(soongi,game.HOT_SPRING));
  const loaded=game.load(JSON.stringify(inn));
  assert.equal(game.serviceMood(loaded.guests.find(stay=>stay.characterId===soongi.id)),'기쁨');
  assert.ok(loaded.guestJournals.soongi.known.includes('service:hot-spring'));
}

// 여관 2레벨 완공 직후 보유한다. 주인 성장이나 공사 시작만으로는 지급하지 않는다.
for(const offline of [false,true]){
  let s=finishedOpening(1);
  s.gold=500;s.dodoringLetter='read';s.nextGuest=1e9;
  s.costume.tickets=3;s.costume.pieces=8;
  game.gainKeeperExp(s,150,()=>0);
  assert.equal(s.keeper.lv,2);
  assert.ok(game.upgradeInn());
  game.advance(minute-1,offline);
  s=game.load(JSON.stringify(s));
  assert.equal(game.wardrobeOpen(s),false);
  assert.equal(s.welcomeGiftPending,false);
  game.advance(1,offline);
  assert.equal(s.inn,2);
  assert.ok(game.wardrobeOpen(s));
  assert.equal(s.welcomeGiftPending,true);
  assert.equal(game.drawCostumes(s,1),null);
  assert.deepEqual(s.costume,{tickets:3,pieces:8,owned:['costume-010'],equipped:{}});
  s=game.load(JSON.stringify(s));
  assert.equal(s.welcomeGiftPending,true);
  assert.ok(game.applyCostume(s,{hand:'costume-010'}));
  assert.equal(s.keeper.hp,16);
  s.welcomeGiftPending=false;
  const restored=game.load(JSON.stringify(s));
  assert.deepEqual(restored.costume,s.costume);
  assert.equal(restored.welcomeGiftPending,false);
  assert.equal(restored.keeper.hp,16);
}
{
  const s=finishedOpening(1);
  s.gold=500;s.dodoringLetter='read';s.nextGuest=1e9;
  game.grantDevCostumes(s);
  assert.ok(game.applyCostume(s,{hand:'costume-010'}));
  const before=JSON.stringify(s.costume);
  assert.ok(game.upgradeInn());
  game.advance(minute,true);
  assert.equal(s.inn,2);
  assert.equal(s.welcomeGiftPending,true);
  assert.equal(JSON.stringify(s.costume),before);
}
// 상점 해금은 2레벨 애플북 보유와 별개다. 뽑기권을 쓴 뒤에도 같은 선물을 다시 받지 않는다.
for(const offline of [false,true]){
  let s=finishedOpening(2);
  s.nextGuest=1e9;s.gold=3000;s.dodoringLetter='read';
  s.costume.owned=['costume-010'];
  s.costume.tickets=offline?4:0;
  s.costume.pieces=7;s.innTickets=8;
  const before=s.costume.tickets;
  assert.ok(game.upgradeInn());
  game.advance(10*minute-1,offline);
  s=game.load(JSON.stringify(s));
  assert.deepEqual([s.inn,s.shopWelcomePending,s.costume.tickets],[2,false,before]);
  game.advance(1,offline);
  assert.deepEqual([s.inn,s.shopWelcomePending,s.welcomeGiftPending],[3,true,false]);
  assert.deepEqual([s.costume.tickets,s.costume.pieces,s.innTickets],[before+1,7,8]);
  assert.ok(!('costume-gacha-ticket' in s.guestWorld.items));
  s=game.load(JSON.stringify(s));
  assert.deepEqual([s.shopWelcomePending,s.costume.tickets],[true,before+1]);
  s.shopWelcomePending=false;
  assert.equal(game.drawCostumes(s,1,()=>0).length,1);
  s=game.load(JSON.stringify(s));
  assert.deepEqual([s.shopWelcomePending,s.costume.tickets],[false,before]);
  assert.ok(game.upgradeInn());
  game.advance(30*minute,offline);
  assert.deepEqual([s.inn,s.shopWelcomePending,s.costume.tickets],[4,false,before]);
}
{
  // 운영자 선물은 여관 레벨만 보고 받기 전까지 보류한다. 애플북 수령 이력과 별개다.
  for(const level of [1,2,6])for(const receivedGold of [false,true]){
    const old=finishedOpening(level);
    old.gold=200;
    if(receivedGold)old.examGiftClaimed=true;
    else delete old.examGiftClaimed;
    delete old.examGiftMaterialsClaimed;
    Object.assign(old.guestWorld.items,{twig:2,pebble:0,rope:4,'twig:희귀':1});
    const stock=s=>['twig','pebble','rope','twig:희귀'].map(id=>s.guestWorld.items[id]||0);
    const s=game.load(JSON.stringify(old));
    assert.deepEqual([s.examGiftClaimed,s.examGiftMaterialsClaimed,s.gold],[receivedGold,false,200]);
    assert.deepEqual(stock(s),[2,0,4,1]);
    assert.equal(game.claimExamGift(s),level>=2);
    assert.equal(game.claimExamGift(s),false);
    const restored=game.load(JSON.stringify(s));
    assert.equal(game.claimExamGift(restored),false);
    assert.deepEqual([restored.examGiftClaimed,restored.examGiftMaterialsClaimed,restored.gold],
      level>=2?[true,true,receivedGold?200:1200]:[receivedGold,false,200]);
    assert.deepEqual(stock(restored),level>=2?[5,3,7,1]:[2,0,4,1]);
  }
}
{
  // 아직 웰컴 이벤트가 없던 시절의 기록과 2·3·5레벨을 이미 지난 기록.
  const book='recipe-book:일반';
  for(const level of [1,2,3,4,5,6]){
    const old=finishedOpening(level);
    old.restaurantBuilt=level>=5;
    delete old.welcomeLevels;
    delete old.welcomeGiftPending;
    delete old.shopWelcomePending;
    delete old.recipeWelcomePending;
    old.costume.tickets=2;
    old.guestWorld.items[book]=3;
    let s=game.load(JSON.stringify(old));
    const eligible=[level>=2,level>=3,level>=5];
    const pending=()=>[s.welcomeGiftPending,s.shopWelcomePending,s.recipeWelcomePending];
    const amounts=()=>[s.costume.owned.length,s.costume.tickets,s.guestWorld.items[book]];
    const expected=[Number(level>=2),2+Number(level>=3),3+Number(level>=5)];
    assert.deepEqual(s.welcomeLevels,[2,3,5].filter(n=>n<=level));
    assert.deepEqual(pending(),eligible);
    assert.deepEqual(amounts(),expected);
    s=game.load(JSON.stringify(s));
    assert.deepEqual(pending(),eligible);
    assert.deepEqual(amounts(),expected);
    s.welcomeGiftPending=s.shopWelcomePending=s.recipeWelcomePending=false;
    s.costume.tickets=0;
    delete s.guestWorld.items[book];
    s=game.load(JSON.stringify(s));
    assert.deepEqual(pending(),[false,false,false]);
    assert.deepEqual(amounts(),[Number(level>=2),0,undefined]);
  }
  // v1.22의 false만으로는 조용히 넘어간 기록과 확인 완료를 구별할 수 없다.
  const previous=finishedOpening(6);
  previous.restaurantBuilt=true;
  delete previous.welcomeLevels;
  previous.costume.owned=['costume-010'];
  previous.costume.equipped={hand:'costume-010'};
  let migrated=game.load(JSON.stringify(previous));
  assert.ok(migrated.welcomeGiftPending&&migrated.shopWelcomePending&&migrated.recipeWelcomePending);
  assert.deepEqual(migrated.costume,previous.costume);
  assert.equal(migrated.guestWorld.items[book],undefined);
  migrated.welcomeGiftPending=false;
  migrated=game.load(JSON.stringify(migrated));
  assert.deepEqual([migrated.welcomeGiftPending,migrated.shopWelcomePending,migrated.recipeWelcomePending],[false,true,true]);
  assert.deepEqual(migrated.costume,previous.costume);
  assert.equal(migrated.guestWorld.items[book],undefined);
  // 구버전에서 지급 후 창을 닫지 않은 보상은 재지급하지 않는다.
  const waiting=finishedOpening(6);
  delete waiting.welcomeLevels;
  waiting.costume.owned=['costume-010'];
  waiting.costume.tickets=1;
  waiting.guestWorld.items[book]=1;
  waiting.shopWelcomePending=waiting.recipeWelcomePending=true;
  const restored=game.load(waiting);
  assert.deepEqual(restored.welcomeLevels,[2,3,5]);
  assert.deepEqual(restored.costume.owned,['costume-010']);
  assert.ok(restored.welcomeGiftPending&&restored.shopWelcomePending&&restored.recipeWelcomePending);
  assert.deepEqual([restored.costume.tickets,restored.guestWorld.items[book]],[1,1]);
}
// 페인트와 손장식은 독립적이다. 착용 조건과 체력 변화는 불러와도 같다.
{
  let s=game.start();
  s.inn=6;
  const tops=game.COSTUMES.filter(item=>item.art==='shirt'),paint=game.COSTUMES[3],book=game.COSTUMES[9];
  const cat=game.COSTUME_BY_ID.get('costume-011');
  const pants=['costume-012','costume-013','costume-014','costume-015','costume-016','costume-017','costume-018'].map(id=>game.COSTUME_BY_ID.get(id));
  assert.deepEqual(pants.map(item=>item.name),['진청 와이드 팬츠','버건디 커브드 팬츠','연청 워싱 팬츠','아이스 삼선 데님','블랙 카고 데님','카멜 워크 팬츠','버튼 롤업 데님']);
  assert.deepEqual([cat.name,cat.slot,cat.grade],['크림 고양이 맨투맨','top','일반']);
  assert.deepEqual(Object.keys(cat.overlay),['front','front-right','right','back-right','back','back-left','left','front-left','walk','sweep']);
  assert.deepEqual([book.number,book.name,book.grade,book.slot],[10,'애플북','영웅','hand']);
  assert.equal(game.costumeCategory(book),'accessory');
  assert.equal(game.applyCostume(s,{hand:book.id}),false);
  s=game.load(JSON.stringify(s));
  assert.deepEqual(s.costume.owned,[book.id]);
  assert.equal(s.welcomeGiftPending,true);
  const duplicate=game.load(JSON.stringify(s));
  duplicate.costume.tickets=1;
  const rollBook=[937.5/987,0];
  const [again]=game.drawCostumes(duplicate,1,()=>rollBook.shift());
  assert.equal(again.item,book);
  assert.equal(again.pieces,8);
  assert.equal(duplicate.costume.pieces,s.costume.pieces+8);
  assert.deepEqual(duplicate.costume.owned,[book.id]);
  s.costume.tickets=5+2*pants.length;
  const pool=game.COSTUME_POOLS[0].items;
  const commonRolls=item=>[0,(pool.indexOf(item)+.5)/pool.length];
  function pickCommon(item){
    const rolls=commonRolls(item);
    return ()=>rolls.shift();
  }
  const rolls=tops.flatMap(commonRolls);
  const draws=game.drawCostumes(s,5,()=>rolls.shift());
  assert.deepEqual(draws.map(r=>r.item),tops);
  assert.equal(draws.at(-1).item,cat);
  for(const item of pants){
    assert.deepEqual([item.slot,item.grade,item.art],['bottom','일반','pants']);
    assert.deepEqual(Object.keys(item.overlay),Object.keys(cat.overlay));
    assert.deepEqual(game.drawCostumes(s,1,pickCommon(item))[0],{item,pieces:0});
    assert.ok(game.applyCostume(s,{top:cat.id,bottom:item.id}));
    s=game.load(JSON.stringify(s));
    assert.deepEqual(game.wornLayers(s.costume.equipped),[item,cat]);
    assert.deepEqual(game.drawCostumes(s,1,pickCommon(item))[0],{item,pieces:1});
  }
  assert.deepEqual([s.costume.tickets,s.costume.pieces],[0,pants.length]);
  const pack=game.COSTUME_BY_ID.get('costume-019');
  assert.deepEqual([pack.name,pack.grade,game.costumeCategory(pack)],['블랙 트레킹 백팩','일반','back']);
  assert.deepEqual(Object.keys(pack.overlay),Object.keys(cat.overlay));
  assert.equal(game.applyCostume(s,{back:pack.id}),false);
  s.costume.tickets=2;
  assert.deepEqual(game.drawCostumes(s,1,pickCommon(pack))[0],{item:pack,pieces:0});
  assert.ok(game.applyCostume(s,{...s.costume.equipped,back:pack.id,hand:book.id}));
  s=game.load(JSON.stringify(s));
  assert.deepEqual(game.wornLayers(s.costume.equipped),[pants.at(-1),cat,pack,book]);
  assert.deepEqual(game.drawCostumes(s,1,pickCommon(pack))[0],{item:pack,pieces:1});
  assert.ok(game.applyCostume(s,{back:pack.id}));
  const stats=()=>[s.keeper.hp,...Object.values(game.keeperStats(s.keeper))];
  assert.deepEqual(stats(),[10,10,3,0]);
  const string=game.COSTUME_BY_ID.get('costume-020');
  assert.deepEqual([string.name,string.grade,string.slot,string.art],['블랙 스트링 백팩','희귀','back','backpack']);
  assert.deepEqual(Object.keys(string.overlay),Object.keys(pack.overlay));
  assert.equal(game.applyCostume(s,{back:string.id}),false);
  s.costume.tickets=5;
  const fur=game.COSTUME_BY_ID.get('costume-022');
  assert.deepEqual([fur.name,fur.grade,fur.slot,fur.art],['베이지 퍼 백팩','희귀','back','backpack']);
  assert.deepEqual(fur.bonus,{hp:2});
  assert.deepEqual(Object.keys(fur.overlay),Object.keys(pack.overlay));
  assert.equal(game.applyCostume(s,{back:fur.id}),false);
  const rareRolls=[.6,0,.6,.17,.6,.16,.6,.33,.6,.08,.6,.25];
  const rareDraws=game.drawCostumes(s,5,()=>rareRolls.shift());
  assert.deepEqual(rareDraws.map(r=>r.item),[string,fur,string,fur,string,fur]);
  assert.deepEqual(rareDraws.map(r=>r.pieces),[0,0,2,2,2,2]);
  assert.equal(s.costume.pieces,pants.length+9);
  assert.deepEqual(stats(),[10,10,3,0]);
  assert.ok(game.applyCostume(s,{back:string.id}));
  assert.deepEqual(stats(),[11,11,4,0]);
  assert.ok(game.applyCostume(s,{back:string.id,hand:book.id}));
  s=game.load(JSON.stringify(s));
  assert.deepEqual(game.wornLayers(s.costume.equipped),[string,book]);
  assert.deepEqual(stats(),[16,16,7,1]);
  s.keeper.hp=1;
  assert.ok(game.applyCostume(s,{back:pack.id,hand:book.id}));
  assert.deepEqual(stats(),[0,15,6,1]);
  assert.ok(game.applyCostume(s,{}));
  s=game.load(JSON.stringify(s));
  assert.ok(game.applyCostume(s,{back:string.id,hand:book.id}));
  assert.deepEqual(stats(),[1,16,7,1]);
  s.keeper.hp=16;
  assert.ok(game.applyCostume(s,{back:pack.id}));
  assert.deepEqual(stats(),[10,10,3,0]);
  const bungee=game.COSTUME_BY_ID.get('costume-021');
  assert.deepEqual([bungee.name,bungee.grade,bungee.slot,bungee.art],['블랙 번지 백팩','일반','back','backpack']);
  assert.deepEqual(Object.keys(bungee.overlay),Object.keys(pack.overlay));
  s.costume.tickets=2;
  assert.deepEqual(game.drawCostumes(s,1,pickCommon(bungee))[0],{item:bungee,pieces:0});
  assert.deepEqual(game.drawCostumes(s,1,pickCommon(bungee))[0],{item:bungee,pieces:1});
  assert.ok(game.applyCostume(s,{back:string.id}));
  assert.deepEqual(stats(),[11,11,4,0]);
  assert.ok(game.applyCostume(s,{back:bungee.id}));
  s=game.load(JSON.stringify(s));
  assert.deepEqual(game.wornLayers(s.costume.equipped),[bungee]);
  assert.deepEqual(stats(),[10,10,3,0]);
  assert.ok(game.applyCostume(s,{back:fur.id}));
  assert.deepEqual(stats(),[12,12,3,0]);
  assert.ok(game.applyCostume(s,{back:fur.id,hand:book.id}));
  s=game.load(JSON.stringify(s));
  assert.deepEqual(game.wornLayers(s.costume.equipped),[fur,book]);
  assert.deepEqual(stats(),[17,17,6,1]);
  assert.ok(game.applyCostume(s,{back:string.id}));
  assert.deepEqual(stats(),[11,11,4,0]);
  assert.ok(game.applyCostume(s,{back:fur.id}));
  s.keeper.hp=1;
  assert.ok(game.applyCostume(s,{back:bungee.id}));
  assert.deepEqual(stats(),[0,10,3,0]);
  s=game.load(JSON.stringify(s));
  assert.ok(game.applyCostume(s,{back:fur.id}));
  assert.deepEqual(stats(),[1,12,3,0]);
  s.keeper.hp=12;
  // 두 헤어스타일을 바꿔도 백팩과 손장식, 능력치는 유지된다.
  for(const [id,name] of [['costume-023','블랙 시스루 숏컷'],['costume-024','블랙 시스루 단발']]){
    const hair=game.COSTUME_BY_ID.get(id);
    assert.deepEqual([hair.name,hair.grade,hair.slot,game.costumeCategory(hair)],[name,'일반','hair','accessory']);
    assert.deepEqual(Object.keys(hair.overlay),Object.keys(cat.overlay));
    assert.equal(game.applyCostume(s,{hair:id}),false);
    s.costume.tickets=2;
    assert.deepEqual(game.drawCostumes(s,1,pickCommon(hair))[0],{item:hair,pieces:0});
    assert.deepEqual(game.drawCostumes(s,1,pickCommon(hair))[0],{item:hair,pieces:1});
    assert.ok(game.applyCostume(s,{back:fur.id,hair:id,hand:book.id}));
    s=game.load(JSON.stringify(s));
    assert.deepEqual(game.wornLayers(s.costume.equipped),[fur,hair,book]);
    assert.deepEqual(stats(),[17,17,6,1]);
  }
  game.grantDevCostumes(s);
  assert.equal(game.applyCostume(s,{accessory:book.id}),false);
  const pair={accessory:paint.id,hand:book.id};
  for(const top of tops){
    assert.deepEqual([top.grade,top.slot],['일반','top']);
    assert.ok(game.applyCostume(s,{top:top.id,...pair}));
    s=game.load(JSON.stringify(s));
    assert.deepEqual(game.wornLayers(s.costume.equipped),[top,book]);
    assert.equal(game.keeperPaint(s.costume.equipped),paint);
    assert.deepEqual(stats(),[15,15,6,1]);
  }
  assert.ok(game.applyCostume(s,{hand:book.id}));
  assert.equal(game.keeperPaint(s.costume.equipped),null);
  assert.deepEqual(stats(),[15,15,6,1]);
  s.boardBuilt=true;
  const run=game.startPlayerAdventure(s,'일반');
  assert.ok(run);
  game.finishPlayerAdventure(s,run,false);
  assert.deepEqual(stats(),[12,15,6,1]);
  assert.ok(game.applyCostume(s,{accessory:paint.id}));
  assert.deepEqual(stats(),[7,10,3,0]);
  assert.ok(game.applyCostume(s,pair));
  assert.deepEqual(stats(),[12,15,6,1]);
  game.gainKeeperExp(s,150,()=>0);
  assert.deepEqual(stats(),[16,16,7,1]);
  for(let hp=0;hp<=5;hp++){
    s.keeper.hp=hp;
    assert.ok(game.applyCostume(s,{}));
    assert.deepEqual(stats(),[0,11,4,0]);
    s=game.load(JSON.stringify(s));
    assert.ok(game.applyCostume(s,pair));
    assert.deepEqual(stats(),[hp,16,7,1]);
  }
  s.t+=game.KEEPER_HP_REGEN_MS;
  game.regenKeeperHp(s);
  assert.deepEqual(stats(),[6,16,7,1]);
}
console.log('여관 2레벨 웰컴 이벤트, 상·하의와 장식 동시 착용, 애플북 착용·해제·저장 및 체력 검사 통과');

// Development controls update the current inn, including work already paid for.
{
  const s = finishedOpening(4);
  const now = 10 * hour;
  s.gold = 37;
  game.grantDevGold();
  game.grantDevGold();
  assert.deepEqual([s.gold, s.stats.earned], [20037, 0]);
  firstRoom(dodoring);
  const stay = s.guests[0];
  stay.left -= minute;
  prepareReturn(s, bami, 20 * minute);
  s.t = minute;
  s.buildEnd = s.t + hour;
  s.hotSpringBuildEnd = s.t + 2000;
  s.nextGuest = s.t + minute;
  s.merchant.firstVisitAt = now - minute;
  s.merchant.visit = s.merchant.firstVisitAt;
  s.merchant.stock = ['twig'];
  s.merchant.sold = ['twig'];
  const trip=s.guestJournals.bami.trip;
  const party=s.parties[0];
  Object.assign(party,{running:true,dur:hour,end:s.t+hour});
  const shopBefore=JSON.stringify(s.merchant);
  const {visit}=game.merchantSchedule(s.merchant,now);
  game.setQuickWork(true);
  assert.deepEqual([s.buildEnd,s.hotSpringBuildEnd,s.nextGuest],[s.t+5000,s.t+2000,s.t+minute]);
  assert.deepEqual([stay.left,stay.total,trip.leftMs,trip.durationMs],[firstStayMs-minute,firstStayMs,20*minute,20*minute]);
  assert.deepEqual([party.dur,party.end],[hour,s.t+hour]);
  assert.equal(JSON.stringify(s.merchant),shopBefore);
  assert.equal(game.merchantSchedule(s.merchant,now+5000).visit,visit);
  assert.deepEqual(game.merchantSchedule(s.merchant,visit+hour),{visit:0,nextVisit:visit+5*hour});
  game.setQuickWork(true);
  assert.equal(s.hotSpringBuildEnd,s.t+2000);
  assert.ok(game.startBoardConstruction());
  assert.equal(s.boardBuildEnd,s.t+5000);
  const restored=game.load(JSON.stringify(s));
  assert.equal(restored.quickTimers,true);
  assert.equal(restored.guests[0].left,firstStayMs-minute);
  assert.equal(restored.guestJournals.bami.trip.leftMs,20*minute);
  assert.equal(restored.boardBuildEnd,s.t+5000);
  game.advance(1000,false);
  game.setQuickWork(false);
  assert.equal(restored.buildEnd-restored.t,hour*.8);
  assert.equal(restored.hotSpringBuildEnd-restored.t,1000);
  assert.equal(restored.boardBuildEnd-restored.t,minute*.8);
  assert.deepEqual(restored.quickWorkBase,{});
  assert.equal(game.load(JSON.stringify(restored)).quickTimers,false);
}
{
  const s=finishedOpening(7);
  s.restaurantBuilt=true;s.restaurantLevel=1;
  s.restaurantBuildEnd=s.t+2*hour;
  game.setQuickWork(true);game.advance(1250,false);game.setQuickWork(false);
  assert.equal(s.restaurantBuildEnd-s.t,90*minute);
  // Older quick-mode saves have a deadline but no record of the pre-toggle remainder.
  const legacy=game.load(JSON.stringify({...s,quickTimers:true,quickWorkBase:undefined,restaurantBuildEnd:s.t+2500}));
  game.setQuickWork(false);
  assert.equal(legacy.restaurantBuildEnd-legacy.t,2*hour);
}
{
  const s=finishedOpening(5);
  s.hotSpringLevel=1;
  s.gold=3000;
  s.guestWorld.items={twig:3,pebble:2};
  s.merchant.firstVisitAt=1;
  game.setQuickWork(true);
  assert.deepEqual(game.merchantSchedule(s.merchant,2*hour),{visit:0,nextVisit:1+5*hour});
  assert.ok(game.startRestaurantConstruction());
  assert.equal(s.restaurantBuildEnd,5000);
  assert.ok(game.startHotSpringConstruction());
  assert.equal(s.hotSpringBuildEnd,5000);
  firstRoom(dodoring);
  assert.equal(s.guests[0].left,firstStayMs);
  prepareReturn(s,bami);
  assert.ok(game.checkIn(bami,game.HOT_SPRING));
  const spring=s.guests.find(g=>g.characterId==='bami').service;
  assert.ok(spring.until>=10*minute&&spring.until<=hour);
  prepareReturn(s,puru);
  s.guestJournals.puru.trip=null;
  game.startGuestTrip(puru);
  const trip=s.guestJournals.puru.trip;
  assert.equal(trip.durationMs,game.GUEST_ADVENTURE_RULES.F[trip.rarity].minutes*minute);
}
{
  const s=finishedOpening(2);
  s.gold=1000;
  game.setQuickWork(true);
  assert.ok(game.upgradeInn());
  assert.equal(s.buildEnd,s.t+5000);
}

// The annex keeps four rooms. Reservations booked before completion keep their rate.
{
  let inn=finishedOpening(4);
  inn.dodoringLetter='read';
  inn.guestWorld.merchantGuide='read';
  inn.discovered=game.GUESTS.map(g=>g.id);
  inn.guestWorld.introduced=[...inn.discovered];
  inn.gold=3499;
  assert.equal(game.upgradeInn(),false);
  assert.equal(inn.gold,3499);
  inn.gold=3500;
  assert.ok(game.upgradeInn());
  assert.equal(inn.gold,0);
  assert.equal(inn.buildEnd-inn.t,hour);
  assert.equal(game.upgradeInn(),false);
  inn.nextGuest=1e12;
  inn=game.load(JSON.stringify(inn));
  game.advance(hour-1,true);
  assert.equal(inn.inn,4);
  prepareReturn(inn,dodoring);
  assert.ok(game.checkIn(dodoring));
  assert.equal(inn.guests[0].roomRate,8);
  game.advance(1,true);
  assert.equal(inn.inn,5);
  assert.ok(inn.buildNotices.includes('inn:5'));
  assert.equal(game.roomCap(),4);
  assert.equal(game.roomRate(),9);
  assert.equal(inn.guests[0].roomRate,8);
  assert.equal(game.upgradeInn(),false);
  const oldRoll=roll;
  roll=0;
  prepareReturn(inn,bami);
  assert.ok(game.checkIn(bami));
  assert.equal(inn.guests.at(-1).total,30*minute);
  assert.equal(inn.guests.at(-1).roomRate,9);
  roll=.999999;
  prepareReturn(inn,puru);
  assert.ok(game.checkIn(puru));
  assert.equal(inn.guests.at(-1).total,3*hour);
  roll=oldRoll;
}

// 여관 5레벨에서 식당 완공까지 웰컴 레시피북을 기다린다. 예전에 받은 책은 남긴다.
for(const offline of [false,true]){
  const book='recipe-book:일반';
  let s=finishedOpening(4);
  s.nextGuest=1e12;s.gold=5000;s.dodoringLetter='read';
  s.guestWorld.merchantGuide='read';
  s.discovered=game.GUESTS.map(g=>g.id);
  s.guestWorld.introduced=[...s.discovered];
  s.guestWorld.recipes=game.RECIPE_CATALOG.filter(r=>r.grade==='일반'&&r.id!=='fried-bat-wings').map(r=>r.id);
  const before=offline?2:0;
  if(before)s.guestWorld.items[book]=before;
  assert.ok(game.upgradeInn());
  game.advance(hour-1,offline);
  assert.deepEqual([s.inn,s.recipeWelcomePending,s.guestWorld.items[book]||0],[4,false,before]);
  game.advance(1,offline);
  assert.deepEqual([s.inn,s.recipeWelcomePending,s.guestWorld.items[book]||0],[5,false,before]);
  s=game.load(JSON.stringify(s));
  assert.deepEqual(s.welcomeLevels,[2,3]);
  assert.equal(game.readRecipeBook(book),null);
  assert.equal(s.guestWorld.items[book]||0,before);
  s.gold=2000;
  Object.assign(s.guestWorld.items,{twig:3,pebble:2});
  assert.ok(game.startRestaurantConstruction());
  game.advance(2*hour-1,offline);
  assert.equal(s.guestWorld.items[book]||0,before);
  game.advance(1,offline);
  assert.deepEqual(s.welcomeLevels,[2,3,5]);
  assert.deepEqual([s.inn,s.recipeWelcomePending,s.guestWorld.items[book]],[5,true,before+1]);
  assert.ok(s.guestWorld.bagUnlocked&&game.unreadEntry(s,'bag',book));
  assert.ok(!s.guestWorld.discoveredItems.includes(book));
  assert.equal(s.guestWorld.items['tutorial-recipe-book'],undefined);
  assert.equal(s.recipeGiftFrom,'');
  s=game.load(JSON.stringify(s));
  assert.deepEqual([s.recipeWelcomePending,s.guestWorld.items[book]],[true,before+1]);
  s.recipeWelcomePending=false;
  assert.equal(game.readRecipeBook(book).id,'fried-bat-wings');
  s=game.load(JSON.stringify(s));
  assert.deepEqual([s.recipeWelcomePending,s.guestWorld.items[book]||0],[false,before]);
  assert.equal(game.readRecipeBook(book),null);
  assert.equal(s.guestWorld.items[book]||0,before);
}
{
  const book='recipe-book:일반',original=finishedOpening(4);
  const overdue=JSON.parse(JSON.stringify(original));
  overdue.t=overdue.buildEnd=hour;
  delete overdue.recipeWelcomePending;
  const s=game.load(overdue);
  assert.equal(original.guestWorld.items[book],undefined);
  assert.equal(s.inn,5);
  assert.equal(s.guestWorld.items[book],undefined);
  assert.ok(!s.recipeWelcomePending&&!game.unreadEntry(s,'bag',book));
  const old=finishedOpening(5);
  old.restaurantBuilt=true;
  delete old.welcomeLevels;
  delete old.recipeWelcomePending;
  const loaded=game.load(JSON.stringify(old));
  assert.deepEqual([loaded.recipeWelcomePending,loaded.guestWorld.items[book]],[true,1]);
}
// 차무새를 먼저 만나도 선물은 식당을 완공한 뒤 한 번만 받는다.
for(const offline of [false,true]){
  let s=finishedOpening(5);
  s.welcomeLevels=[2,3];s.guestWorld.merchantGuide='read';
  prepareReturn(s,dodoring,8*hour);prepareReturn(s,bami,8*hour);
  s.nextGuest=1e12;s.dodoringLetter='read';
  firstRoom(chamusae);
  assert.ok(s.chamusaeGiftPending);
  assert.deepEqual(s.guestWorld.items,{});
  assert.equal(s.recipeGiftFrom,'');
  game.acknowledgeGuestNotice();
  s=game.load(JSON.stringify(s));
  assert.ok(s.chamusaeGiftPending);
  s.restaurantBuildEnd=s.t+1000;
  game.advance(1000,offline);
  assert.ok(s.restaurantBuilt&&!s.chamusaeGiftPending&&s.recipeWelcomePending);
  assert.equal(s.recipeGiftFrom,'chamusae');
  const gifts={'recipe-book:일반':1,'tutorial-recipe-book':1,'slime-jelly':1,leaf:2,twig:2};
  assert.deepEqual(s.guestWorld.items,gifts);
  s.recipeGiftFrom='';s.recipeWelcomePending=false;
  s=game.load(JSON.stringify(s));
  assert.deepEqual(s.guestWorld.items,gifts);
  assert.ok(!s.recipeGiftFrom&&!s.recipeWelcomePending&&!s.chamusaeGiftPending);
}
{
  const s=finishedOpening(5);
  s.guestWorld.items={'tutorial-recipe-book':1,'recipe-book:일반':2,'slime-jelly':2};
  s.costume.tickets=9;
  prepareReturn(s,chamusae,8*hour);prepareReturn(s,dodoring,8*hour);prepareReturn(s,bami,8*hour);
  s.guestWorld.merchantGuide='read';s.seen.차무새=1;
  s.restaurantBuildEnd=s.t+1000;
  const prior=game.load(JSON.stringify(s));
  game.advance(1000,true);
  assert.deepEqual(prior.guestWorld.items,s.guestWorld.items);
  assert.equal(prior.costume.tickets,9);
  assert.ok(!prior.chamusaeGiftPending&&!prior.recipeGiftFrom&&!prior.recipeWelcomePending);
}
console.log('식당 완공 전후 웰컴 레시피북·차무새 선물 지급, 복원과 사용 검사 통과');

// 5→6레벨: 4,500골드·나뭇가지 3·돌 1·밧줄 2, 3시간. 6레벨은 객실 5개, 숙박비는 5레벨과 같다.
{
  let inn=finishedOpening(5);
  inn.discovered=game.GUESTS.map(g=>g.id);
  inn.guestWorld.introduced=[...inn.discovered];
  inn.guestWorld.merchantGuide='read';
  inn.dodoringLetter='read';
  inn.nextGuest=1e12;
  for(const [gold,twig,pebble,rope] of [[4499,3,1,2],[4500,2,1,2],[4500,3,0,2],[4500,3,1,1]]){
    inn.gold=gold;inn.guestWorld.items={twig,pebble,rope};
    assert.equal(game.upgradeInn(),false);
    assert.deepEqual([inn.gold,inn.guestWorld.items,inn.buildEnd],[gold,{twig,pebble,rope},0]);
  }
  inn.gold=4600;inn.guestWorld.items={twig:3,pebble:2,rope:2};
  assert.ok(game.upgradeInn());
  assert.deepEqual([inn.gold,inn.guestWorld.items,inn.buildEnd-inn.t],[100,{pebble:1},3*hour]);
  inn=game.load(JSON.stringify(inn));
  game.advance(3*hour,true);
  assert.equal(inn.inn,6);
  assert.ok(inn.buildNotices.includes('inn:6'));
  assert.equal(inn.guestWorld.items['recipe-book:일반'],undefined);
  assert.equal(inn.recipeWelcomePending,false);
  assert.deepEqual([game.roomCap(),game.roomRate()],[5,9]);
  inn.gold=1e9;
  assert.equal(game.upgradeInn(),false);
  assert.equal(game.ITEM_CATALOG.get('pebble').name,'돌');
}

// A level-five plot charges inventory items once and survives a mid-build reload.
{
  let inn=finishedOpening(4);
  inn.discovered=game.GUESTS.map(g=>g.id);
  inn.guestWorld.introduced=[...inn.discovered];
  inn.guestWorld.merchantGuide='read';
  inn.dodoringLetter='read';
  inn.nextGuest=1e12;
  for(const [level,gold,twig,pebble] of [[4,2000,3,2],[5,1999,3,2],[5,2000,2,2],[5,2000,3,1]]){
    inn.inn=level;inn.gold=gold;inn.guestWorld.items={twig,pebble};
    assert.equal(game.startRestaurantConstruction(),false);
    assert.deepEqual([inn.gold,inn.guestWorld.items,inn.restaurantBuildEnd],[gold,{twig,pebble},0]);
  }
  inn.welcomeLevels=[2,3,5];
  inn.guestWorld.items={twig:4,pebble:2};
  assert.ok(game.startRestaurantConstruction());
  assert.deepEqual([inn.gold,inn.guestWorld.items,inn.restaurantBuildEnd-inn.t],[0,{twig:1},2*hour]);
  inn.gold=2000;inn.guestWorld.items={twig:3,pebble:2};
  assert.equal(game.startRestaurantConstruction(),false);
  game.advance(hour,true);
  inn=game.load(JSON.stringify(inn));
  game.advance(hour-1,true);
  assert.equal(inn.restaurantBuilt,false);
  game.advance(1,true);
  assert.ok(inn.restaurantBuilt);
  assert.equal(inn.restaurantBuildEnd,0);
  inn=game.load(JSON.stringify(inn));
  assert.deepEqual(inn.buildNotices.filter(key=>key==='restaurant'),['restaurant']);
  assert.equal(game.startRestaurantConstruction(),false);
  assert.deepEqual([inn.gold,inn.guestWorld.items],[2000,{twig:3,pebble:2}]);
}
// The second seat and plate open when the paid upgrade finishes, including while away.
{
  const dining=game.INN_SERVICES.find(service=>service.id==='restaurant');
  game.RECIPE_CATALOG.push({id:'test-second-dish',price:30});
  let inn=finishedOpening(7);
  inn.discovered=game.GUESTS.map(g=>g.id);inn.guestWorld.introduced=[...inn.discovered];
  inn.guestWorld.merchantGuide='read';inn.dodoringLetter='read';inn.nextGuest=1e12;
  inn.restaurantBuilt=true;inn.restaurantLevel=1;
  for(const [level,gold,twig,pebble,rope] of [[6,4000,3,3,2],[7,3999,3,3,2],[7,4000,2,3,2],[7,4000,3,2,2],[7,4000,3,3,1]]){
    inn.inn=level;inn.gold=gold;inn.guestWorld.items={twig,pebble,rope};
    assert.equal(game.startRestaurantConstruction(2),false);
    assert.deepEqual([inn.gold,inn.guestWorld.items,inn.restaurantBuildEnd],[gold,{twig,pebble,rope},0]);
  }
  inn.gold=4000;inn.guestWorld.items={twig:3,pebble:3,rope:2};
  assert.ok(game.storePreparedDish(inn,'slime-pudding',4));
  const before=JSON.stringify(inn);
  assert.equal(game.startRestaurantConstruction(1),false);
  assert.ok(game.startRestaurantConstruction(2));
  assert.deepEqual([inn.gold,inn.guestWorld.items,inn.restaurantBuildEnd-inn.t],[0,{},4*hour]);
  inn.gold=4000;inn.guestWorld.items={twig:3,pebble:3,rope:2};
  assert.equal(game.startRestaurantConstruction(2),false);
  game.advance(hour,true);
  inn=game.load(JSON.stringify(inn));
  assert.equal(inn.restaurantBuildEnd-inn.t,3*hour);
  game.advance(3*hour-1,true);
  assert.equal(inn.restaurantLevel,1);
  assert.equal(dining.capacity(inn),1);
  assert.equal(game.setDisplayedDish(inn,1,'slime-pudding'),false);
  game.advance(1,true);
  inn=game.load(JSON.stringify(inn));
  assert.deepEqual([inn.restaurantLevel,inn.restaurantBuildEnd,inn.preparedDishes,inn.buildNotices],
    [2,0,{'slime-pudding':4},['restaurant:2']]);
  assert.equal(dining.capacity(inn),2);
  assert.deepEqual(inn.dishDisplay,['slime-pudding','']);
  assert.ok(game.storePreparedDish(inn,'test-second-dish',1));
  assert.deepEqual(inn.dishDisplay,['slime-pudding','test-second-dish']);
  assert.equal(game.startRestaurantConstruction(),false);
  assert.deepEqual([inn.gold,inn.guestWorld.items],[4000,{twig:3,pebble:3,rope:2}]);
  inn=game.load(before);
  game.setQuickWork(true);
  assert.ok(game.startRestaurantConstruction(2));
  assert.equal(inn.restaurantBuildEnd-inn.t,5000);
  game.advance(5000,false);
  assert.equal(inn.restaurantLevel,2);
  // 식당 3레벨은 진열대와 좌석이 셋이고 조리대는 둘 그대로다.
  inn=game.load(JSON.stringify({...inn,inn:8,restaurantLevel:3,preparedDishes:{'slime-pudding':2,'mushroom-pudding':1,'bone-soup':3},
    dishDisplay:['slime-pudding','mushroom-pudding','bone-soup'],buildNotices:['restaurant:3']}));
  assert.deepEqual([inn.restaurantLevel,inn.dishDisplay,inn.buildNotices],[3,['slime-pudding','mushroom-pudding','bone-soup'],['restaurant:3']]);
  assert.equal(game.cookingStationCount(inn),2);
  assert.equal(game.setDisplayedDish(inn,3,'slime-pudding'),false);
  game.RECIPE_CATALOG.pop();
}
// Danhong enters the ordinary draw at level four and returns from an F-rank adventure.
{
  assert.deepEqual([danhong.number,danhong.adventureRank,danhong.village],[8,'F','네이처 마을']);
  const originalRoll=roll;
  let inn=finishedOpening(3);
  for(const guest of game.GUESTS.filter(g=>g!==danhong&&g!==chamusae&&g!==soongi))prepareReturn(inn,guest,8*hour);
  inn.dodoringLetter='read';inn.guestWorld.merchantGuide='read';
  inn.hotSpringLevel=1;inn.nextGuest=1e12;inn.gold=5000;
  roll=0.9;
  assert.equal(game.spawnGuest(),false);
  assert.ok(!inn.guestWorld.waiting.some(entry=>entry.id===danhong.id));
  game.setQuickWork(true);
  assert.ok(game.upgradeInn());
  game.advance(4999,false);
  assert.ok(!inn.guestWorld.waiting.some(entry=>entry.id===danhong.id));
  game.advance(1,false);
  const danhongEntries=()=>inn.guestWorld.waiting.filter(entry=>entry.id===danhong.id);
  assert.equal(inn.inn,4);
  assert.deepEqual(danhongEntries().map(entry=>entry.kind),['service']);
  assert.ok(!inn.guestWorld.waiting.some(entry=>entry.id===chamusae.id));
  inn=game.load(JSON.stringify(inn));
  assert.equal(danhongEntries().length,1);
  assert.ok(!inn.discovered.includes(danhong.id));
  for(const guest of [dor,bami]){
    prepareReturn(inn,guest);
    assert.ok(game.checkIn(guest,game.LODGING_SERVICE));
  }
  const walks=[];
  assert.ok(game.spawnGuest(walks));
  // 따로 연출이 없는 손님은 첫 입장 때 새 손님 알림을 먼저 띄우고, 확인하면 서비스를 이용한다.
  assert.equal(inn.newGuestNotice,danhong.id);
  const stay=inn.guests.find(g=>g.characterId===danhong.id);
  assert.equal(stay.welcome,'ready');
  game.acknowledgeGuestNotice();
  assert.equal(stay.service.id,game.HOT_SPRING.id);
  assert.equal(game.serviceMood(stay),'기쁨');
  assert.ok(danhong.likes.every(key=>inn.guestJournals.danhong.known.includes(key)));
  assert.ok(inn.discovered.includes(danhong.id));
  assert.equal(inn.newGuestNotice,'');
  assert.equal(inn.recipeGiftFrom,'');
  assert.ok(!inn.danhongCue);
  inn=game.load(JSON.stringify(inn));
  assert.equal(inn.seen.단홍,1);
  assert.ok(inn.guests.some(g=>g.characterId===danhong.id));
  assert.equal(danhongEntries().length,0);
  game.advance(inn.guests.find(g=>g.characterId===danhong.id).left,true);
  const firstTrip=inn.guestJournals.danhong.trip;
  assert.ok(firstTrip?.leftMs>0);
  assert.equal(firstTrip.pendingLoot.rank,'F');
  game.advance(firstTrip.leftMs,true);
  assert.equal(danhongEntries().length,1);
  assert.ok(game.spawnGuest());
  assert.equal(inn.seen.단홍,2);
  assert.equal(inn.guestJournals.danhong.recent[0].placeId,firstTrip.placeId);
  roll=originalRoll;
}

// 제작 체크리스트에서 고유 스킬을 확정할 때만 검사한다. 도감 공개 조건(skill.when)은 별개다.
const characterDocs=path.join(__dirname,'../docs/캐릭터');
for(const file of fs.readdirSync(characterDocs)){
  if(!file.endsWith('.md'))continue;
  const name=path.basename(file,'.md'),guest=game.GUESTS.find(g=>g.name===name);
  if(guest?.adventureRank==='F')continue;
  const doc=fs.readFileSync(path.join(characterDocs,file),'utf8');
  const skills=doc.split(/^(?=- \[[ xX]\] \d+\. )/m).filter(s=>/^- \[[ xX]\] 9\. \*\*고유 스킬\*\*/.test(s));
  if(guest?.skill)assert.ok(skills.length,name+' 고유 스킬 제작 항목 누락');
  for(const skill of skills){
    if(skill.startsWith('- [ ]')||(!guest&&/^.*\*\*고유 스킬\*\*\s*(?:F등급.*|해당 없음)/.test(skill)))continue;
    const turns=skill.match(/\*\*발동 주기\(턴\)\*\*[ \t]*([^\r\n·]*)/)?.[1].trim();
    const when=skill.match(/\*\*발동 조건\*\*[ \t]*([^\r\n·]*)/)?.[1].trim();
    const hasCondition=when&&!/^(미정|해당 없음|없음|-|〔.*〕)$/.test(when);
    assert.ok(/^[1-9]\d*$/.test(turns)||hasCondition,
      name+' 고유 스킬에 발동 주기(턴) 또는 전투 발동 조건을 정한 뒤 완료해 주세요.');
  }
}

// Chamusae's first admission reveals the north village and gives one tutorial book.
{
  assert.deepEqual([chamusae.number,chamusae.adventureRank,chamusae.village],[20,'E','애니모을']);
  assert.deepEqual([chamusae.skill.name,chamusae.skill.damage,chamusae.skill.hits],['쪼기',80,3]);
  assert.deepEqual({...chamusae.skill,damage:7,hits:4}.description(),
    ['차무새가 강한 부리로 상대의 이마를 4번 연속 쫀다. 한 번에 ',7,'의 피해를 입힌다.']);
  const place=game.ATLAS_PLACES.find(p=>p.name===chamusae.village);
  assert.ok(place.y<game.ATLAS_PLACES.find(p=>p.id==='nature').y);
  let inn=finishedOpening(4);
  for(const guest of game.GUESTS.filter(g=>g.village!==place.name))prepareReturn(inn,guest,8*hour);
  inn.dodoringLetter='read';inn.guestWorld.merchantGuide='read';
  const visible=()=>game.visibleAtlasPlaces(inn).includes(place);
  firstRoom(chamusae);
  assert.ok(!inn.discovered.includes(chamusae.id)&&!visible());
  assert.ok(!inn.guestJournals.chamusae.known.includes('skill'));
  inn.inn=5;inn.welcomeLevels=[2,3,5];
  assert.ok(!visible());
  const tutorialBook='tutorial-recipe-book';
  assert.equal(game.readRecipeBook(tutorialBook),null);
  game.givePlayerItem('leaf','나뭇잎',3);
  inn.restaurantBuilt=true;
  firstRoom(chamusae);
  assert.ok(visible());assert.equal(inn.recipeGiftFrom,chamusae.id);
  assert.deepEqual(inn.guestJournals.chamusae.known,['skill']);
  assert.deepEqual(inn.guestWorld.items,{'tutorial-recipe-book':1,'slime-jelly':1,leaf:5,twig:2});
  assert.equal(inn.guestWorld.itemNames[tutorialBook],'요리 레시피북');
  inn.guestWorld.itemNames[tutorialBook]='일반 레시피북';
  inn.guestJournals.chamusae.known=[]; // 스킬 추가 전 첫 방문을 마친 저장 기록
  inn=game.load(JSON.stringify(inn));
  assert.deepEqual(inn.guestJournals.chamusae.known,['skill']);
  assert.equal(inn.guestWorld.itemNames[tutorialBook],'요리 레시피북');
  assert.equal(inn.recipeGiftFrom,chamusae.id);assert.deepEqual(game.learnedRecipes(inn),[]);
  assert.ok(visible());assert.equal(game.readRecipeBook(tutorialBook).id,'slime-pudding');
  assert.equal(game.readRecipeBook(tutorialBook),null);
  assert.equal(inn.guestWorld.items['recipe-slime-pudding'],undefined,'레시피북을 쓰면 가방에 레시피가 남지 않아요');
  assert.equal(inn.guestWorld.items[tutorialBook],undefined,'쓴 레시피북은 사라져요');
  assert.equal(game.learnedRecipes(inn)[0].id,'slime-pudding');
  assert.ok(game.unreadEntry(inn,'recipes','slime-pudding'));
  inn.recipeGiftFrom='';inn.guests=[];
  prepareReturn(inn,chamusae);
  assert.ok(game.checkIn(chamusae,game.LODGING_SERVICE));
  inn=game.load(JSON.stringify(inn));
  assert.deepEqual(inn.guestWorld.items,{'slime-jelly':1,leaf:5,twig:2});assert.deepEqual(inn.guestWorld.recipes,['slime-pudding']);
  assert.equal(inn.recipeGiftFrom,'');assert.ok(visible());
}

// 같은 등급에서 작물을 쓰지 않는 요리만 뽑고, 완공 후에는 보관했던 책으로 작물 요리도 배운다.
{
  let s=finishedOpening(7);
  s.restaurantBuilt=true;s.restaurantLevel=1;
  const common='recipe-book:일반',rare='recipe-book:희귀',blue='recipe-book:레어';
  const choices=id=>game.recipeBookChoices(s,game.ITEM_CATALOG.get(id)).map(r=>r.id);
  const before=['mushroom-pudding','fried-bat-wings','bone-soup','mushroom-skewers'];
  assert.deepEqual(choices(common),before);
  assert.deepEqual(choices(rare),['boar-barbecue']);
  for(const grade of ['레어','고급','영웅','전설','유니크','레전드'])assert.deepEqual(choices('recipe-book:'+grade),[]);
  assert.equal(game.grantDevRecipeBooks(s),5);
  game.givePlayerItem(blue,'레어 레시피북',1,'레어');
  game.givePlayerItem('recipe-steamed-potato','찐 감자 레시피',1,'일반');
  assert.deepEqual(s.guestWorld.recipes,[]);
  queuedRolls=[.999];
  assert.equal(game.readRecipeBook(common).id,'mushroom-skewers');
  assert.equal(game.readRecipeBook(rare).id,'boar-barbecue');
  s.guestWorld.recipes.push('steamed-potato'); // 예전에 배운 요리는 유지한다.
  s.farmBuildEnd=s.t+5000;
  s=game.load(JSON.stringify(s));
  assert.ok(game.learnedRecipes(s).some(r=>r.id==='steamed-potato'));
  assert.equal(game.readRecipeBook(blue),null);
  assert.equal(s.guestWorld.items[blue],1);
  assert.deepEqual(choices(common),before.slice(0,3));
  s.t=s.farmBuildEnd;game.finishDueWork(s,s.t);
  assert.ok(choices(common).includes('carrot-sticks'));
  assert.ok(!choices(common).includes('steamed-potato'));
  assert.equal(choices(blue).length,6);
  assert.equal(game.readRecipeBook(blue).grade,'레어');
  assert.equal(s.guestWorld.items[blue],undefined);
}

// A recipe book is a draw ticket: using it removes the book and records the learned recipe, never a bag item.
{
  let inn=finishedOpening(7);
  inn.restaurantBuilt=true;inn.farmLevel=1;
  const book='recipe-book:일반',tutorial='tutorial-recipe-book';
  const menu=['mushroom-pudding','fried-bat-wings','bone-soup','steamed-potato','carrot-sticks','braised-radish',
    'mushroom-skewers','potato-mushroom-stir-fry','radish-bone-soup'];
  game.givePlayerItem(book,'일반 레시피북',menu.length+1,'일반');
  assert.equal(inn.guestWorld.items[book],menu.length+1);
  assert.ok(!inn.guestWorld.discoveredItems.includes(book),'레시피북은 아이템 도감에 등록하지 않아요');
  assert.ok(inn.guestWorld.bagUnlocked,'가방은 열려요');
  assert.deepEqual(game.recipeBookChoices(inn,game.ITEM_CATALOG.get(book)).map(r=>r.id),menu);
  queuedRolls=Array(menu.length-1).fill(0);
  assert.equal(game.readRecipeBook(book).id,'mushroom-pudding');
  assert.equal(inn.guestWorld.items[book],menu.length,'책은 한 권만 사라져요');
  assert.equal(inn.guestWorld.items['recipe-mushroom-pudding'],undefined);
  assert.deepEqual(inn.guestWorld.recipes,['mushroom-pudding']);
  assert.equal(game.readRecipeBook(book).id,'fried-bat-wings','이미 배운 요리는 나오지 않아요');
  for(const id of menu.slice(2))assert.equal(game.readRecipeBook(book).id,id);
  assert.deepEqual(inn.guestWorld.recipes,menu);
  assert.equal(game.readRecipeBook(book),null,'차무새의 요리만 남으면 일반 책은 쓰지 않아요');
  assert.equal(inn.guestWorld.items[book],1);
  inn=game.load(JSON.stringify(inn));
  assert.deepEqual(game.learnedRecipes(inn).map(r=>r.id),menu);
  firstRoom(chamusae);
  assert.equal(game.readRecipeBook(tutorial).id,'slime-pudding');
  assert.equal(game.readRecipeBook(tutorial),null);
  game.givePlayerItem('recipe-slime-pudding','슬라임 푸딩 레시피',1,'일반');
  assert.deepEqual(inn.guestWorld.recipes,[...menu,'slime-pudding'],'같은 레시피를 다시 받아도 한 번만 기록해요');
  assert.equal(inn.guestWorld.items['recipe-slime-pudding'],undefined);
  assert.equal(inn.guestWorld.items[book],1);
  // 예전 저장은 레시피를 가방 아이템으로 들고 있었다. 배운 레시피로 옮기고 가방·도감 기록에서 지운다.
  const legacy=JSON.parse(JSON.stringify(inn));
  legacy.guestWorld.recipes=undefined;
  legacy.guestWorld.items={leaf:2,'recipe-slime-pudding':1};
  legacy.guestWorld.itemNames={leaf:'나뭇잎','recipe-slime-pudding':'슬라임 푸딩 레시피'};
  legacy.guestWorld.itemGrades={'recipe-slime-pudding':'일반'};
  legacy.guestWorld.discoveredItems=['leaf','recipe-slime-pudding','recipe-book:일반','tutorial-recipe-book'];
  legacy.guestWorld.items['recipe-book:일반']=1;
  const moved=game.load(JSON.stringify(legacy));
  assert.deepEqual(moved.guestWorld.items,{leaf:2,'recipe-book:일반':1});
  assert.deepEqual(moved.guestWorld.recipes,['slime-pudding']);
  assert.equal(moved.guestWorld.itemNames['recipe-slime-pudding'],undefined);
  assert.ok(!moved.guestWorld.discoveredItems.includes('recipe-slime-pudding'));
  assert.deepEqual(moved.guestWorld.discoveredItems.filter(id=>/recipe/.test(id)),[],'예전 저장의 레시피북도 아이템 도감에서 빠져요');
  assert.equal(moved.guestWorld.items['recipe-book:일반'],1,'레시피북은 가방에 남아요');
  assert.ok(!game.unreadEntry(moved,'items','recipe-book:일반'));  assert.deepEqual(game.learnedRecipes(moved).map(r=>r.id),['slime-pudding']);
}

// Full catalog order is independent of discovery order and visit selection.
{
  const expected=[dodoring,bami,puru,haeba,namuna,dor,jinuk,danhong,beoseo,bosong,yeoul,eunaeng,solpangu,miyo,rangcho,dulian,sutkong,todok,soongi,chamusae,mogu,jweri,deokcheol,hamtori,ollu,kamo];
  assert.deepEqual(game.GUEST_CATALOG,expected);
  expected.forEach((guest,i)=>assert.equal(guest.number,i+1));
  assert.deepEqual([...expected].reverse().sort(game.compareGuestCards),expected);
  assert.ok(game.compareGuestCards(solpangu,{...dodoring,village:'애니모을'})<0);
  assert.ok(game.compareGuestCards(yeoul,{...dodoring,adventureRank:'E'})<0);
  assert.ok(game.compareGuestCards({...bami,name:'하'},puru)>0);
}
// 8레벨 증축과 찜질방 준공을 나눠 검증한다. 이전 저장은 신규 손님의 기록이 없다.
for(const guest of inn8Guests){
  const {id}=guest,bath=guest===sutkong;
  assert.equal(guest.lodging.level,8);
  assert.equal(guest.firstVisitWhen({inn:7,saunaLevel:1}),false);
  assert.equal(guest.firstVisitWhen({inn:8,saunaLevel:0}),!bath);
  assert.ok(guest.firstVisitWhen({inn:8,saunaLevel:1}));
  assert.ok(html.includes('<symbol id="book-icon-'+guest.skill.icon+'"'));
  for(const key of [id,id+'-2',id+'-3']){
    const a=worldArt.guests[key],d=worldArt.restaurant.guests[key],b=worldArt.hotSpring.guests[key];
    assert.equal(a.portrait.w,768);assert.equal(a.front.w,256);
    assert.ok(a.arrive.left&&a.depart.right&&a.sideWalk.left&&a.sideWalk.right&&a.idle.src);
    for(const pose of [a.idle,a.sideWalk,b,d])
      assert.deepEqual([pose.columns,pose.frames,pose.baseFrames],[12,96,pose===d?24:12],key);
    for(const pose of [a.arrive,a.depart])
      assert.deepEqual([pose.columns,pose.frames,pose.baseFrames],[6,24,6],key);
    assert.deepEqual([a.soakBlink.columns,a.soakBlink.frames,a.soakBlink.baseFrames],[6,12,4],key);
  }
  for(const existing of [false,true]){
    let s=finishedOpening(existing?8:7);
    s.dodoringLetter='read';s.guestWorld.merchantGuide='read';s.nextGuest=1e12;
    if(existing&&bath)s.saunaLevel=1;
    for(const other of game.GUESTS)if(other!==guest)prepareReturn(s,other,8*hour);
    for(const table of ['guestJournals','guestLevels','affinity','evolution'])delete s[table][id];
    s.evolution.dodoring=3;s.guestLevels.dodoring=160;
    s=game.load(JSON.stringify(s));
    const pending=()=>s.guestWorld.waiting.filter(row=>row.id===id);
    if(!existing){
      assert.equal(pending().length,0);
      s.buildEnd=s.t+1000;game.advance(1000,true);
      assert.equal(s.inn,8);
      if(bath){
        assert.equal(pending().length,0);assert.equal(game.spawnGuest(),false);
        s.saunaBuildEnd=s.t+1000;game.advance(1000,true);
        assert.equal(s.saunaLevel,1);
      }
    }
    assert.equal(pending().length,1,id);
    assert.equal(s.discovered.includes(id),false);
    s=game.load(JSON.stringify(s));
    assert.equal(s.evolution.dodoring,3);
    assert.equal(pending().length,1);
    assert.equal(pending()[0].kind,bath?'service':'room');
    assert.ok(game.spawnGuest([]),id);
    if(bath)assert.equal(s.guests[0].service.id,'sauna');
    assert.equal(s.newGuestNotice,id);game.acknowledgeGuestNotice();
    s=game.load(JSON.stringify(s));
    assert.ok(s.guestJournals[id].known.includes('skill'));
    assert.equal(pending().length,0);
    game.advance(s.guests[0].left,true);
    const trip=s.guestJournals[id].trip;
    assert.equal(trip.pendingLoot.rank,guest.adventureRank);
    assert.equal(trip.durationMs,game.GUEST_ADVENTURE_RULES[guest.adventureRank][trip.rarity].minutes*minute-(guest===ollu?60000:0));
    assert.deepEqual(game.load(JSON.stringify(s)).guestJournals[id].trip,trip);
  }
}
// 증축 완료와 기존 저장 양쪽에서 7레벨 손님이 처음 해금되는지 확인한다.
{
  const {id,skill}=deokcheol;
  assert.deepEqual([deokcheol.name,deokcheol.village,deokcheol.occupation,deokcheol.adventureRank],['덕철이','애니모을','마법사','D']);
  assert.deepEqual([game.hasDebutScene(deokcheol),deokcheol.affinityEvents],[false,undefined]);
  assert.deepEqual([game.guestSkillGrade(deokcheol),skill.name,skill.target,skill.damage],['일반','번개 창','line',360]);
  assert.deepEqual({...skill,damage:75}.description(),['일직선으로 번개를 쏘아 ',75,'의 데미지를 입힌다.']);
  // 둘이안(노션 '둘이안'): 네이처 마을 D등급 대장장이, 첫 만남 대본 없음, 여관 7레벨부터.
  assert.deepEqual([dulian.name,dulian.village,dulian.occupation,dulian.adventureRank,dulian.lodging.level],['둘이안','네이처 마을','대장장이','D',7]);
  assert.deepEqual([game.hasDebutScene(dulian),dulian.affinityEvents],[false,undefined]);
  assert.deepEqual([game.guestSkillGrade(dulian),dulian.skill.name,dulian.skill.icon],['일반','가시 방패','thorn-shield']);
  assert.ok(html.includes('<symbol id="book-icon-'+dulian.skill.icon+'"'));
  assert.equal(dulian.skill.description().map(p=>p?.value??p).join(''),'다음에 받는 피해를 1번 30 줄이고, 때린 몬스터에게 360의 피해를 되돌려 준다.');
  assert.equal(dulian.skill.description()[1].unit,'%');
  assert.equal(dulian.giftLine,'냄새는 안 뱄을 거예요. 아마도요!');
  assert.deepEqual(dulian.stayActivities.slice(-3),['망치 손잡이 감는 중','냄새 빼려고 창문 여는 중','이불에 걸린 가시 떼는 중']);
  assert.equal(dulian.guide.unlock,'여관 7레벨부터 찾아오는 둘이안을 만난다.');
  const dulianCards=game.REQUEST_CATALOG.filter(card=>card.guestId==='dulian');
  assert.deepEqual(dulianCards.map(card=>card.id),Array.from({length:12},(_,i)=>'Q21'+String(i+1).padStart(2,'0')));
  assert.deepEqual(['일반','희귀','레어','고급'].map(g=>dulianCards.filter(card=>card.grade===g).length),[4,3,3,2]);
  for(const key of ['dulian','dulian-2','dulian-3']){
    const art=worldArt.guests[key];
    assert.ok(art.front&&art.portrait&&art.walk&&art.doze&&worldArt.hotSpring.guests[key]&&worldArt.restaurant.guests[key],key);
    assert.equal(art.doze.frames,{dulian:32,'dulian-2':48,'dulian-3':64}[key]);
  }
  assert.deepEqual([hamtori.name,hamtori.village,hamtori.occupation,hamtori.adventureRank,hamtori.lodging.level],
    ['햄토리','애니모을','펜서','D',7]);
  assert.deepEqual([game.hasDebutScene(hamtori),hamtori.affinityEvents],[false,undefined]);
  assert.equal(hamtori.guide.intro,'애니모을의 날쌘 펜서.\n망토를 휘날리며 찌르고 빠진다.\n볼 주머니에 해바라기씨를 숨겨 다닌다.');
  assert.equal(hamtori.guide.unlock,'여관 7레벨부터 찾아오는 햄토리를 만난다.');
  assert.deepEqual(hamtori.stayActivities.slice(-3),['볼 주머니 정리하는 중','방 안을 쳇바퀴처럼 도는 중','레이피어 끝을 닦는 중']);
  assert.equal(hamtori.giftLine,'빨리 주고 빨리 갈게요! …아, 이거 선물이에요!');
  assert.deepEqual([game.guestSkillGrade(hamtori),hamtori.skill.name,hamtori.skill.icon],['일반','질풍 찌르기','gale-thrust']);
  assert.deepEqual([hamtori.skill.hits,hamtori.skill.damage,hamtori.skill.intervalTurns],[4,90,3]);
  assert.ok(html.includes('<symbol id="book-icon-'+hamtori.skill.icon+'"'));
  assert.equal(hamtori.skill.description().join(''),'눈에 안 보이게 4번 찌른다. 한 번에 90의 피해.');
  assert.deepEqual([jweri.name,jweri.village,jweri.occupation,jweri.adventureRank,jweri.lodging.level],
    ['줴리','애니모을','보급관','E',7]);
  assert.equal(jweri.guide.intro,'애니모을의 보급관.\n모험지에서 거둔 음식과 재료를 마을로 실어 나른다.\n장부는 꼼꼼한데, 수레의 치즈가 자꾸 한 조각씩 사라진다.\n아 줴줴리야~');
  assert.equal(jweri.guide.unlock,'여관 7레벨부터 찾아오는 줴리를 만난다.');
  assert.deepEqual(jweri.stayActivities.slice(-3),['장부 숫자 맞추는 중','수레바퀴에 기름 칠하는 중','몰래 치즈 갉아 먹는 중']);
  assert.equal(jweri.giftLine,'장부에는 없는 거예요. 쉿!');
  assert.deepEqual([game.guestSkillGrade(jweri),jweri.skill.name,jweri.skill.icon],['일반','보급 상자','supply-box']);
  assert.deepEqual([jweri.skill.target,jweri.skill.heal,jweri.skill.intervalTurns],['keeper',15,3]);
  assert.ok(html.includes('<symbol id="book-icon-'+jweri.skill.icon+'"'));
  assert.equal(jweri.skill.description().join(''),'수레에서 비상식량을 꺼내 주인의 체력을 15 회복한다.');
  assert.deepEqual(['jweri','jweri-2','jweri-3'].map(key=>worldArt.guests[key].doze.frames),[32,48,64]);
  for(const guest of [deokcheol,dulian,hamtori,jweri])for(const level of [6,7]){
    const {id}=guest;
    let inn=finishedOpening(level);
    inn.dodoringLetter='read';inn.guestWorld.merchantGuide='read';inn.nextGuest=1e12;
    for(const g of game.GUESTS)if(g!==guest)prepareReturn(inn,g,8*hour);
    for(const key of ['guestJournals','guestLevels','affinity','evolution'])delete inn[key][id];
    inn=game.load(JSON.stringify(inn));
    const waiting=()=>inn.guestWorld.waiting.filter(row=>row.id===id);
    if(level===6){
      assert.equal(game.spawnGuest(),false);
      assert.equal(waiting().length,0);
      inn.buildEnd=inn.t+1000;
      game.advance(1000,true);
    }
    assert.equal(inn.inn,7);
    assert.equal(waiting().length,1);
    assert.ok(!inn.discovered.includes(id));
    assert.deepEqual(inn.guestJournals[id].known,[]);
    inn=game.load(JSON.stringify(inn));
    assert.equal(waiting().length,1);
    const walks=[];
    assert.ok(game.spawnGuest(walks));
    assert.deepEqual([walks,inn.newGuestNotice,inn.guests[0].characterId],[[],id,id]);
    assert.ok(inn.discovered.includes(id));
    game.acknowledgeGuestNotice();
    inn=game.load(JSON.stringify(inn));
    assert.deepEqual(inn.guestJournals[id].known,['skill']);
    assert.equal(inn.seen[guest.name],1);
    assert.equal(waiting().length,0);
    const hp=inn.keeper.hp;
    game.advance(inn.guests[0].left,true);
    const trip=inn.guestJournals[id].trip;
    assert.equal(trip.pendingLoot.rank,guest.adventureRank);
    assert.equal(game.GUEST_ADVENTURES.find(a=>a.id===trip.id).rank,guest.adventureRank);
    const rule=game.GUEST_ADVENTURE_RULES[guest.adventureRank][trip.rarity];
    assert.equal(trip.durationMs,rule.minutes*minute);
    inn=game.load(JSON.stringify(inn));
    const journal=inn.guestJournals[id];
    assert.deepEqual(journal.trip,trip);
    game.advance(trip.leftMs,true);
    assert.equal(journal.trip.leftMs,0);
    assert.equal(journal.xp,Math.floor(rule.xp/10));
    assert.deepEqual(journal.items,journal.trip.items);
    assert.equal(inn.keeper.hp,hp);
    assert.ok(game.checkIn(guest,inn.guestWorld.waiting.find(row=>row.id===id).kind==='room'?game.LODGING_SERVICE:game.HOT_SPRING));
    assert.equal(journal.recent[0].placeId,trip.id);
    assert.equal(journal.recent[0].xp,Math.floor(rule.xp/10));
  }
}
// 세 손님은 6레벨 공사를 마치거나 이미 6레벨인 기록을 열면 방문 후보가 된다.
{
  assert.deepEqual([miyo.name,miyo.village,miyo.occupation,miyo.adventureRank],['미연','네이처 마을','탱커 + 딜러','E']);
  assert.match(miyo.guide.intro,/장난꾸러기/);
  assert.equal(game.hasDebutScene(miyo),false);
  for(const key of ['miyo','miyo-2','miyo-3']){
    const art=worldArt.guests[key];
    assert.deepEqual([art.front.w,art.portrait.w,art.soakBlink.frames,worldArt.hotSpring.guests[key].frames],[256,256,4,12]);
  }
}
{
  assert.deepEqual([todok.name,todok.village,todok.occupation,todok.adventureRank],['굴이','애니모을','모험지 배달 전문가','F']);
  assert.deepEqual([game.hasDebutScene(todok),game.guestSkillGrade(todok)],[false,null]);
  for(const key of ['todok','todok-2','todok-3']){
    const art=worldArt.guests[key];
    assert.deepEqual([art.front.w,art.portrait.w,art.letterServe.frames,art.soakBlink.frames,
      worldArt.hotSpring.guests[key].frames],[256,256,16,4,12]);
  }
  const inn=finishedOpening(6);
  firstRoom(todok);
  assert.ok(game.visibleAtlasPlaces(inn).some(p=>p.name===todok.village));
  inn.guestGrowthSeed=12345;
  for(const [xp,hearts,stars] of [[153003,5,1],[153004,1,2],[424591,4,2],[424592,1,3]]){
    inn.guestJournals.todok.xp=xp;
    inn.affinity.todok=hearts;
    assertEvolutionGate(inn,todok,stars);
  }
}
{
  assert.deepEqual([mogu.name,mogu.village,mogu.occupation,mogu.adventureRank],['두더진','애니모을','제빵사','E']);
  assert.equal(game.hasDebutScene(mogu),false);
  for(const guest of game.GUESTS.filter(g=>g.adventureRank==='E'))assert.equal(game.guestSkillGrade(guest),'일반',guest.name);
  assert.equal(game.guestSkillGrade({...mogu,skill:{grade:'레어'}}),'일반');
  assert.equal(game.guestSkillGrade({...mogu,adventureRank:'F'}),null);
  assert.equal(game.guestSkillGrade({...mogu,adventureRank:'D',skill:{grade:'희귀'}}),'희귀');
  assert.deepEqual([mogu.skill.name,mogu.skill.heal],['빵 먹자!',15]);
  assert.deepEqual({...mogu.skill,heal:25}.description(),['같은 팀 1명에게 자신이 만든 빵을 건네주어 체력을 ',25,' 회복시켜 준다.']);
  for(const key of ['mogu','mogu-2','mogu-3']){
    const art=worldArt.guests[key];
    assert.deepEqual([art.front.w,art.portrait.w,art.healServe.frames,art.soakBlink.frames,
      worldArt.hotSpring.guests[key].frames],[256,256,12,4,12]);
  }
  for(const candidate of [mogu,todok,miyo])for(const level of [5,6]){
    const {id,adventureRank}=candidate,known=candidate!==todok?['skill']:[];
    let inn=finishedOpening(level);
    inn.dodoringLetter='read';inn.guestWorld.merchantGuide='read';inn.nextGuest=1e12;
    for(const guest of game.GUESTS)if(guest!==candidate)prepareReturn(inn,guest,8*hour);
    const waiting=()=>inn.guestWorld.waiting.filter(row=>row.id===id);
    if(level===5){
      assert.equal(game.spawnGuest(),false);
      assert.equal(waiting().length,0);
      inn.buildEnd=inn.t+1000;
      game.advance(1000,true);
    }else{
      for(const key of ['guestJournals','guestLevels','affinity','evolution'])delete inn[key][id];
      inn=game.load(JSON.stringify(inn));
    }
    assert.equal(inn.inn,6);
    assert.equal(waiting().length,1);
    assert.ok(!inn.discovered.includes(id));
    assert.deepEqual(inn.guestJournals[id].known,[]);
    inn=game.load(JSON.stringify(inn));
    assert.equal(waiting().length,1);
    const walks=[];
    assert.ok(game.spawnGuest(walks));
    assert.deepEqual([walks,inn.newGuestNotice,inn.guests[0].welcome],[[],id,'ready']);
    game.acknowledgeGuestNotice();
    game.advance(inn.guests[0].left,true);
    assert.equal(inn.guestJournals[id].trip.pendingLoot.rank,adventureRank);
    assert.deepEqual(inn.guestJournals[id].known,known);
    assert.deepEqual(game.load(JSON.stringify(inn)).guestJournals[id].known,known);
    assert.equal(inn.seen[candidate.name],1);
    assert.equal(waiting().length,0);
  }
  const inn=finishedOpening(6);
  const village=game.ATLAS_PLACES.find(p=>p.name===mogu.village);
  assert.ok(!game.visibleAtlasPlaces(inn).includes(village));
  firstRoom(mogu);
  assert.ok(game.visibleAtlasPlaces(inn).includes(village));
  inn.guestJournals.mogu.known=[];
  assert.deepEqual(game.load(JSON.stringify(inn)).guestJournals.mogu.known,['skill'],'이미 두더진을 만난 기록에도 스킬을 표시한다');
  firstRoom(miyo);
  for(const guest of [mogu,miyo]){
    const {id}=guest;
    inn.guestGrowthSeed=12345;
    const [second,third]=guest===mogu?[99717,635824]:[60784,653969];
    for(const [xp,hearts,stars] of [[second-1,5,1],[second,1,2],[third-1,4,2],[third,1,3]]){
      inn.guestJournals[id].xp=xp;
      inn.affinity[id]=hearts;
      assertEvolutionGate(inn,guest,stars);
    }
  }
}
// 으냉은 여관 5레벨부터 일반 방문 추첨에 들어가고, 첫 퇴실 뒤 F등급 모험을 떠난다.
{
  assert.deepEqual([eunaeng.name,eunaeng.village,eunaeng.occupation,eunaeng.adventureRank],['으냉','네이처 마을','등불지기','F']);
  let inn=finishedOpening(4);
  inn.dodoringLetter='read';inn.guestWorld.merchantGuide='read';inn.nextGuest=1e12;
  for(const guest of game.GUESTS)if(guest!==eunaeng)prepareReturn(inn,guest,8*hour);
  const waiting=()=>inn.guestWorld.waiting.filter(row=>row.id===eunaeng.id);
  assert.equal(game.spawnGuest(),false);
  assert.equal(waiting().length,0);
  inn.buildEnd=inn.t+1000;
  game.advance(1000,true);
  assert.equal(inn.inn,5);
  assert.equal(waiting().length,1);
  assert.ok(!inn.discovered.includes(eunaeng.id));
  inn=game.load(JSON.stringify(inn));
  assert.equal(waiting().length,1);
  assert.ok(game.spawnGuest());
  assert.equal(inn.newGuestNotice,eunaeng.id);
  assert.equal(inn.guests[0].welcome,'ready','으냉의 첫 방문은 바로 알림을 띄워요');
  assert.equal(inn.recipeGiftFrom,'');
  // 기존 입장 연출 도중 저장된 기록도 입장 대기 없이 알림을 띄운다.
  inn.guests[0].welcome='arriving';
  inn=game.load(JSON.stringify(inn));
  assert.equal(inn.guests[0].welcome,'ready');
  inn=game.load(JSON.stringify(inn));
  assert.equal(inn.newGuestNotice,eunaeng.id);
  assert.equal(inn.guests[0].welcome,'ready');
  assert.equal(inn.discovered.filter(id=>id===eunaeng.id).length,1);
  game.acknowledgeGuestNotice();
  inn=game.load(JSON.stringify(inn));
  assert.equal(inn.seen.으냉,1);
  assert.equal(inn.newGuestNotice,'');
  assert.equal(waiting().length,0);
  game.advance(inn.guests[0].left,true);
  assert.equal(inn.guestJournals.eunaeng.trip.pendingLoot.rank,'F');
}
// 으냉·햄토리·줴리의 취향은 해당 동료나 시설을 직접 접한 뒤에만 기록한다.
for(const [guest,liked,disliked] of [[eunaeng,[solpangu,yeoul],[dor,dodoring]],[hamtori,[haeba,bosong],[yeoul]],[jweri,[mogu,chamusae],[]]]){
  const initial=guest===eunaeng?[]:['skill'];
  for(const other of [...liked,...disliked]){
    const s=finishedOpening(guest.lodging.level);
    s.dodoringLetter='read';
    if(other!==dodoring)prepareReturn(s,dodoring,8*hour);
    prepareReturn(s,guest);
    prepareReturn(s,other);
    assert.ok(game.checkIn(guest));
    assert.deepEqual(s.guestJournals[guest.id].known,initial);
    assert.ok(game.checkIn(other));
    const restored=game.load(JSON.stringify(s));
    assert.deepEqual(restored.guestJournals[guest.id].known,[...initial,'guest:'+other.id]);
    assert.equal(restored.guests[0].company,disliked.includes(other)?'roomOnly':'like');
  }
  for(const [id,mood] of [['restaurant','기쁨'],['hot-spring','불만']]){
    const s=finishedOpening(guest.lodging.level);
    s.hotSpringLevel=2;s.restaurantBuilt=true;s.restaurantLevel=1;assert.ok(game.storePreparedDish(s,'slime-pudding',1));
    prepareReturn(s,guest);
    assert.ok(game.checkIn(guest,game.INN_SERVICES.find(service=>service.id===id)));
    assert.deepEqual(s.guestJournals[guest.id].known,[...initial,'service:'+id]);
    assert.equal(game.serviceMood(s.guests[0]),mood);
  }
}
function meetAffinityTime(s,guest,hearts){
  Object.assign(s.guestJournals[guest.id],{affinityMs:game.affinityTargetMs(s,guest,hearts),affinityAt:Date.now()});
}
// 두 조건을 넘긴 다음 방문에만 이야기를 열고, 대사 저장과 유물 승급을 확인한다.
for(const [visits,hearts] of [[7,2],[50,3],[70,4]]){
  let s=finishedOpening(5);
  s.dodoringLetter='read';s.guestWorld.merchantGuide='read';s.nextGuest=1e12;
  prepareReturn(s,dodoring,8*hour);
  prepareReturn(s,eunaeng);
  s.seen.으냉=visits-1;s.affinity.eunaeng=hearts-1;
  meetAffinityTime(s,eunaeng,hearts);
  for(let i=2;i<hearts;i++)s.guestJournals.eunaeng.known.push('affinity:'+i);
  assert.ok(game.checkIn(eunaeng));
  assert.equal(game.nextAffinityNotice(s),undefined);
  game.advance(s.guests[0].left,true);
  prepareReturn(s,eunaeng);
  assert.ok(game.checkIn(eunaeng));
  const story=eunaeng.affinityEvents[hearts];
  assert.equal(new Set(story.cues.map(c=>c.id)).size,story.cues.length);
  for(const cue of story.cues){
    assert.ok(worldArt.guests.eunaeng[cue.walk?'sideWalk':cue.pose]);
    game.nextAffinityNotice(s).cue=cue.id;
    s=game.load(JSON.stringify(s));
    assert.equal(game.nextAffinityNotice(s).cue,cue.id);
    assert.equal(game.promoteAffinity(eunaeng,game.nextAffinityNotice(s)),false);
  }
  game.completeAffinityEvent(eunaeng,hearts);
  game.completeAffinityEvent(eunaeng,hearts);
  assert.ok(game.promoteAffinity(eunaeng,game.nextAffinityNotice(s)));
  game.dismissAffinityNotice(eunaeng,hearts);
  s=game.load(JSON.stringify(s));
  assert.equal(s.seen.으냉,visits+1);
  assert.equal(s.affinity.eunaeng,hearts);
  assert.equal(s.guestWorld.relics.eunaeng||0,hearts-2);
  assert.equal(s.guestJournals.eunaeng.known.filter(k=>k==='affinity:'+hearts).length,1);
  assert.equal(game.nextAffinityNotice(s),undefined);
}
// Soongi joins the level-five queue without a gift or event.
{
  assert.deepEqual([soongi.name,soongi.village,soongi.occupation,soongi.adventureRank],['숭이','애니모을','초보 모험가','E']);
  assert.deepEqual([soongi.skill.name,soongi.skill.damage,soongi.skill.canCrit],['단검 휘두르기',200,true]);
  assert.deepEqual({...soongi.skill,damage:20,canCrit:false}.description().join(''),'작은 목검으로 있는 힘껏 내리쳐 20의 피해를 입힌다.');
  assert.equal(soongi.lodging.weight,1);
  assert.equal(soongi.guide.intro,'다른 모험가들에게 보호를 받는 모험가이다.\n너무 순하고 착해서 가끔 속이는 모험가들도 있다.');
  assert.equal(chamusae.guide.intro,'모험가들의 긴급 편지를 전달해 주는 의뢰를 주로 맡는다.\n자신이 언젠가는 용이 될 것이라고 믿는다.');
  assert.equal(soongi.stayActivities.length,danhong.stayActivities.length-3+5);
  assert.deepEqual(soongi.stayActivities.slice(0,26),danhong.stayActivities.slice(0,26));
  assert.equal(new Set(soongi.stayActivities).size,soongi.stayActivities.length);
  assert.equal(soongi.firstVisitWhen({inn:4}),false);
  assert.equal(soongi.firstVisitWhen({inn:5}),true);
  assert.ok(worldArt.guests.soongi.portrait&&worldArt.hotSpring.guests.soongi&&worldArt.restaurant.guests.soongi);
  let inn=finishedOpening(5);
  for(const guest of game.GUESTS.filter(g=>g.village!==soongi.village))prepareReturn(inn,guest,8*hour);
  inn.dodoringLetter='read';inn.guestWorld.merchantGuide='read';
  const itemsBefore=JSON.stringify(inn.guestWorld.items);
  assert.ok(!inn.guestJournals.soongi.known.includes('skill'));
  firstRoom(soongi);
  assert.ok(inn.discovered.includes(soongi.id));
  assert.deepEqual(inn.guestJournals.soongi.known,['skill']);
  assert.equal(inn.recipeGiftFrom,'');
  assert.equal(JSON.stringify(inn.guestWorld.items),itemsBefore);
  inn.guestJournals.soongi.known=[]; // 스킬이 없던 시점의 저장 기록
  inn=game.load(JSON.stringify(inn));
  assert.ok(inn.discovered.includes(soongi.id)&&inn.guestJournals.soongi);
  assert.deepEqual(inn.guestJournals.soongi.known,['skill']);
}

// v1.21에서 일반 책으로 푸딩을 배운 뒤 차무새를 만났거나 아직 만나지 않은 기록.
for(const alreadyVisited of [false,true]){
  const tutorial='tutorial-recipe-book',book='recipe-book:일반';
  let inn=finishedOpening(5);
  inn.restaurantBuilt=true;
  if(alreadyVisited)firstRoom(chamusae);
  game.givePlayerItem(book,'일반 레시피북',1,'일반');
  inn.guestWorld.recipes=['slime-pudding'];
  inn=game.load(JSON.stringify(inn));
  if(!alreadyVisited)firstRoom(chamusae);
  for(let i=0;i<2;i++){
    inn=game.load(JSON.stringify(inn));
    assert.equal(inn.guestWorld.items[tutorial],undefined);
    assert.equal(inn.guestWorld.items[book],2);
    assert.equal(inn.guestWorld.items['slime-jelly'],1);
    assert.ok(!game.unreadEntry(inn,'bag',tutorial));
    assert.deepEqual(inn.guestWorld.recipes,['slime-pudding']);
  }
  const learned=new Set([game.readRecipeBook(book).id,game.readRecipeBook(book).id]);
  assert.equal(learned.size,2);
  assert.ok([...learned].every(id=>game.RECIPE_CATALOG.some(r=>r.id===id&&r.grade==='일반'&&r.id!=='slime-pudding')));
}

// Graded books choose evenly from unlearned recipes and are kept if the pool is empty.
{
  const pudding=game.RECIPE_CATALOG.find(recipe=>recipe.id==='slime-pudding');
  const otherRecipes=game.RECIPE_CATALOG.filter(r=>r!==pudding).map(r=>r.id);
  const [soup,pie,stew]=[
    {id:'test-soup',name:'수프',recipeItem:'recipe-test-soup',grade:'일반'},
    {id:'test-pie',name:'파이',recipeItem:'recipe-test-pie',grade:'일반'},
    {id:'test-stew',name:'스튜',recipeItem:'recipe-test-stew',grade:'희귀'}
  ];
  const fixtures=[soup,pie,stew];
  game.RECIPE_CATALOG.push(...fixtures);
  for(const recipe of fixtures){
    game.ITEM_CATALOG.set(recipe.recipeItem,{id:recipe.recipeItem,name:recipe.name+' 레시피',grade:recipe.grade,kind:'recipe'});
  }
  const common=game.ITEM_CATALOG.get('recipe-book:일반'),rare=game.ITEM_CATALOG.get('recipe-book:희귀');
  for(const [value,expected] of [[0,soup],[0.499,soup],[0.5,pie],[0.999,pie]]){
    const inn=finishedOpening(5);inn.restaurantBuilt=true;inn.guestWorld.recipes.push(...otherRecipes);
    game.givePlayerItem(common.id,common.name,1,common.grade);
    assert.deepEqual(game.recipeBookChoices(inn,common),[soup,pie]);
    queuedRolls=[value];
    assert.equal(game.readRecipeBook(common.id),expected);
    assert.equal(inn.guestWorld.items[common.id],undefined);
  }
  let inn=finishedOpening(5);inn.restaurantBuilt=true;inn.guestWorld.recipes.push(...otherRecipes);
  game.givePlayerItem(common.id,common.name,3,common.grade);
  game.givePlayerItem(rare.id,rare.name,1,rare.grade);
  game.givePlayerItem('tutorial-recipe-book','요리 레시피북',1,'일반');
  assert.equal(game.readRecipeBook('tutorial-recipe-book'),pudding);
  inn=game.load(JSON.stringify(inn));
  assert.deepEqual(game.recipeBookChoices(inn,common),[soup,pie]);
  queuedRolls=[0.5];
  assert.equal(game.readRecipeBook(common.id),pie);
  assert.deepEqual(game.recipeBookChoices(inn,common),[soup]);
  assert.equal(game.readRecipeBook(common.id),soup);
  assert.equal(game.readRecipeBook(common.id),null);
  assert.equal(inn.guestWorld.items[common.id],1);
  assert.equal(game.readRecipeBook(rare.id),stew);
  assert.equal(inn.guestWorld.items[pudding.recipeItem],undefined);assert.ok(game.learnedRecipes(inn).includes(pudding));
  game.givePlayerItem('tutorial-recipe-book','요리 레시피북',1,'일반');
  assert.equal(game.readRecipeBook('tutorial-recipe-book'),null);
  assert.equal(inn.guestWorld.items['tutorial-recipe-book'],1);
  for(const recipe of fixtures)game.ITEM_CATALOG.delete(recipe.recipeItem);
  game.RECIPE_CATALOG.splice(-fixtures.length);
}

// E-rank adventures: 21 places, gold is one draw slot, and 희귀 materials carry their own grade.
{
  const ready=finishedOpening(4);
  prepareReturn(ready,solpangu);
  const eRoutes=game.GUEST_ADVENTURES.filter(a=>a.rank==='E');
  assert.equal(eRoutes.length,21);
  const order=['일반','희귀','레어','고급','영웅'];
  assert.deepEqual(order.map(r=>eRoutes.filter(a=>a.rarity===r).length),[5,5,4,4,3]);
  const rules=game.GUEST_ADVENTURE_RULES.E;
  assert.deepEqual(order.map(r=>rules[r].chance),[50,26,14,7,3]);
  assert.deepEqual(order.map(r=>[rules[r].minutes,rules[r].xp]),[[20,200],[40,250],[60,300],[70,350],[90,400]]);
  assert.deepEqual(order.map(r=>rules[r].itemRanges['일반']),[[0,2],[0,3],[1,3],[1,4],[2,4]]);
  const goldOf=id=>eRoutes.find(a=>a.id===id).loot['일반'].find(row=>row.id==='gold').amount;
  assert.deepEqual(['sort-loot','deliver-food','count-guild-stock','first-commission'].map(goldOf),[100,200,300,500]);
  const rareA=new Set(['twig','leaf','pebble','leather','bone','gravel','rope']);
  for(const route of eRoutes){
    for(const row of route.loot['일반']){
      if(row.id==='gold')continue;
      const item=game.ITEM_CATALOG.get(row.id);
      assert.ok(item?.description?.trim(),route.id+' '+row.id);
      if(row.grade){
        assert.ok(row.grade==='희귀'&&rareA.has(row.baseId)&&row.id!==row.baseId,route.id+' '+row.id);
        assert.equal(item.description,game.ITEM_CATALOG.get(row.baseId).description,row.id);
      }
    }
  }
  const countOf=id=>eRoutes.filter(a=>a.loot['일반'].some(row=>row.id===id)).length;
  assert.deepEqual(['wolf-tooth','bat-wing','spider-silk','broken-arrow','worn-glove','wild-mushroom','slime-jelly'].map(countOf),[5,3,3,3,3,4,3]);
  // Gold-only place: F pays a bundle even with zero draws, E pays nothing with zero draws and gold once otherwise.
  const goldOnly=[{id:'gold',name:'골드',amount:200,weight:1}];
  const resolve=(rank,rarity,rolls)=>{queuedRolls=[...rolls];const trip={rarity,pendingLoot:{rank,table:{일반:goldOnly}}};game.resolveGuestLoot(trip);return trip;};
  assert.deepEqual(resolve('F','일반',[0]).items,{gold:200});
  assert.deepEqual(resolve('E','일반',[0]).items,{});
  assert.equal(resolve('E','일반',[0]).xp,200);
  assert.deepEqual(resolve('E','일반',[0.99,0,0]).items,{gold:200});
  // Rolled loot keeps the grade of each item.
  const route=eRoutes.find(a=>a.id==='first-commission');
  for(let i=0;i<60;i++){
    queuedRolls=Array.from({length:40},()=>Math.random());
    const trip={rarity:route.rarity,pendingLoot:{rank:'E',table:route.loot}};
    game.resolveGuestLoot(trip);
    assert.ok(Object.keys(trip.items).length>=1&&trip.xp===400);
    for(const id of Object.keys(trip.items)){
      if(id==='gold')continue;
      const row=route.loot['일반'].find(r=>r.id===id);
      assert.equal(trip.itemGrades[id],row.grade||'일반',id);
    }
  }
  queuedRolls=[];
}

// D 모험의 한 칸은 골드 한 묶음 또는 등급이 고정된 재료 하나다.
{
  const routes=game.GUEST_ADVENTURES.filter(a=>a.rank==='D');
  const rules=game.GUEST_ADVENTURE_RULES.D,grades=['일반','희귀','레어','고급','영웅','전설'];
  assert.equal(new Set(routes.map(a=>a.id)).size,24);
  assert.deepEqual(grades.map(g=>routes.filter(a=>a.rarity===g).length),[5,5,4,4,3,3]);
  assert.deepEqual(grades.map(g=>rules[g].chance),[44,26,15,8,5,2]);
  assert.deepEqual(grades.map(g=>[rules[g].minutes,rules[g].xp,...rules[g].itemRanges.일반]),
    [[25,250,0,2],[50,300,0,3],[70,350,1,3],[90,400,1,4],[120,450,2,4],[150,500,2,5]]);
  assert.deepEqual(routes.map(r=>r.loot.일반.find(x=>x.id==='gold').amount),
    [200,200,250,250,400,300,300,300,300,500,400,400,400,600,500,500,500,500,700,700,700,1000,1000,1000]);
  assert.deepEqual(routes.filter(r=>r.loot.일반.some(x=>x.id==='rusty-key')).map(r=>r.name),
    ['던전 2층 길 뚫기 돕기','던전 3층 함정 해제 돕기','보스방 문 앞 지키기']);
  const locked=[...game.ITEM_CATALOG.values()].filter(m=>m.rank&&game.MERCHANT_UNIT_GOLD[m.rank][m.grade]===200);
  assert.deepEqual(['D','E','F'].map(r=>locked.filter(m=>m.rank===r).length),[7,7,7]);
  // 세 손님을 각각 첫 D등급 손님으로 맞이한다.
  for(const guest of [deokcheol,dulian,hamtori]){
    const inn=finishedOpening(7);
    prepareReturn(inn,solpangu);
    assert.ok(!game.visibleAtlasPlaces(inn).some(p=>p.id==='animoeul'));
    assert.equal(game.adventureRankOpen(inn,'D'),false);
    assert.ok(locked.every(m=>!game.rewardUnlocked(inn,m.id)));
    assert.ok(game.checkIn(guest,game.LODGING_SERVICE,true));
    assert.equal(inn.newGuestNotice,guest.id);
    assert.equal(game.adventureRankOpen(inn,'D'),true);
    assert.ok(locked.every(m=>game.rewardUnlocked(inn,m.id)));
    const restored=game.load(JSON.stringify(inn));
    assert.equal(game.adventureRankOpen(restored,'D'),true);
    assert.equal(game.visibleAtlasPlaces(restored).some(p=>p.id==='animoeul'),guest.village==='애니모을');
    assert.ok(locked.every(m=>game.rewardUnlocked(restored,m.id)));
  }
  const s=finishedOpening(7),id=deokcheol.id;
  prepareReturn(s,solpangu);
  s.discovered.push(id);
  game.startGuestTrip(deokcheol);
  assert.equal(s.guestJournals[id].trip,null);
  for(const m of locked){
    assert.ok(!game.rewardUnlocked(s,m.id));
    game.givePlayerItem(m.baseId||m.id,m.name,1,m.grade);
    assert.equal(s.guestWorld.items[m.id],undefined);
    assert.ok(!game.attendanceItemPool(s).includes(m));
  }
  s.guestWorld.introduced.push(id);
  const shop=game.merchantGoods(2,s);
  const attendance=game.attendanceItemPool(s);
  for(const m of locked){
    assert.ok(game.rewardUnlocked(s,m.id)&&!shop.has(m.id)&&m.description);
    assert.equal(attendance.includes(m),m.rank==='D'&&m.id!=='boar-meat');
    assert.ok(fs.existsSync(path.join(__dirname,'../dev/img/items/',(m.baseId||m.id)+'.webp')));
  }
  // 고정 난수로 모든 칸을 첫 추첨에서 한 번씩 선택한다. 0번 추첨은 골드 전용 모험도 빈손이다.
  for(const r of routes){
    const pool=r.loot.일반;
    const draw=(first,slot)=>{
      queuedRolls=[first,slot,0,0,0,0];
      const trip={rarity:r.rarity,pendingLoot:{rank:'D',table:r.loot}};
      game.resolveGuestLoot(trip,s);
      queuedRolls=[];
      assert.equal(trip.xp,rules[r.rarity].xp);
      return trip;
    };
    if(!rules[r.rarity].itemRanges.일반[0])assert.deepEqual(draw(0,0).items,{});
    for(const [i,m] of pool.entries()){
      const trip=draw(.999,(i+.5)/pool.length);
      if(m.id==='gold')assert.equal(trip.items.gold,m.amount);
      else{
        assert.ok(trip.items[m.id]>0);
        assert.equal(trip.itemGrades[m.id],m.grade);
        assert.equal(trip.itemNames[m.id],m.name);
      }
    }
  }
  for(const [grade,n] of [['일반',1],['희귀',2],['레어',3]])game.givePlayerItem('twig','나뭇가지',n,grade);
  game.givePlayerItem('wolf-tooth','늑대 이빨',4,'희귀');
  const restored=game.load(JSON.stringify(s));
  assert.deepEqual(restored.guestWorld.items,{twig:1,'twig:희귀':2,'twig:레어':3,'wolf-tooth:희귀':4});
  console.log('D 모험지 24곳 · 첫 D등급 손님 입장 시 즉시 해금 · 재료 21종 · 모든 보상 칸과 등급별 저장 검사 통과');
}

// 손님마다 각 희귀도의 모든 목적지를 골라 본다. 지도 발견과 모험지 해금 기록은 없다.
for(const guest of game.GUESTS){
  const rank=guest.adventureRank,s=finishedOpening(guest.lodging.level);
  s.discovered=[guest.id];
  s.guestWorld.introduced=[guest.id];
  assert.deepEqual(s.guestWorld.unlocks,[]);
  const journal=s.guestJournals[guest.id];
  for(const rarity of Object.keys(game.GUEST_ADVENTURE_RULES[rank])){
    const places=game.GUEST_ADVENTURES.filter(route=>route.rank===rank&&route.rarity===rarity&&!route.event);
    assert.ok(places.length);
    for(const [index,route] of places.entries()){
      journal.trip=null;
      journal.departureRarity=rarity;
      queuedRolls=[(index+.5)/places.length,0];
      game.startGuestTrip(guest);
      assert.equal(journal.trip?.id,route.id,guest.name+' → '+route.name);
      assert.equal(journal.trip.pendingLoot.rank,rank);
      assert.deepEqual(queuedRolls,[]);
    }
  }
}

// 온천 2레벨 완공 후 솔팡우의 첫 방문은 일반 방문 추첨과 별개로 한 번만 열린다.
{
  assert.deepEqual([solpangu.number,solpangu.name,solpangu.village,solpangu.occupation,solpangu.adventureRank],
    [13,'솔팡우','네이처 마을','치안 담당관','E']);
  assert.deepEqual([solpangu.skill.name,solpangu.skill.damageReduction,solpangu.skill.unit],['단단해지는 갑옷',30,'%']);
  assert.equal({...solpangu.skill,damageReduction:15}.description()[1],15);
  assert.equal(worldArt.guests.solpangu.portrait.w,768);
  assert.equal(worldArt.hotSpring.guests.solpangu.frames,96);
  assert.equal(worldArt.guests.solpangu.soakBlink.frames,12);
  assert.deepEqual(game.SOLPANGU_CUES.filter(c=>c.text).map(c=>c.text),[
    '아니, 이런 곳에 여관이?','이거 신고는 되어 있는 겁니까?',
    '흠… 불법이면 저 솔팡우가 가만히 두지 않을 겁니다!','그래도 되게 아늑해 보이는군요.',
    '오늘은 의뢰 2개를 하고 와서 좀 피곤하네요.','오…늘…만… 쉬고 갈게요…'
  ]);
  let s=finishedOpening(4);
  s.dodoringLetter='read';s.guestWorld.merchantGuide='read';s.hotSpringLevel=1;s.gold=1000;s.nextGuest=1e12;
  for(const g of game.GUESTS.filter(g=>g.adventureRank==='F'))prepareReturn(s,g,8*hour);
  assert.equal(solpangu.firstVisitWhen({inn:3,hotSpringLevel:2}),false);
  assert.ok(game.startHotSpringConstruction(2));
  game.advance(90*minute-1,true);
  assert.equal(game.scheduleFacilityDebut(s),false);
  game.advance(1,true);
  assert.deepEqual(s.buildNotices,['spring:2']);
  s.gangdamCue='walk-in';
  assert.equal(game.scheduleFacilityDebut(s),false);
  game.finishGuestDebut('gangdam');
  assert.equal(s.guestWorld.merchantGuide,'visits');
  s.newGuestNotice='dor';
  s=game.load(JSON.stringify(s));
  assert.equal(s.newGuestNotice,'dor');
  assert.equal(game.spawnGuest(),false);
  assert.ok(game.scheduleFacilityDebut(s));
  assert.equal(s.solpanguCue,'walk-to-spring');
  for(const cue of game.SOLPANGU_CUES){
    s.solpanguCue=cue.id;
    s=game.load(JSON.stringify(s));
    assert.equal(s.solpanguCue,cue.id);
    assert.equal(game.advance(minute,true).ms,0);
    assert.ok(!s.discovered.includes(solpangu.id));
    assert.ok(!s.guestJournals.solpangu.known.includes('skill'));
    assert.equal(game.scheduleFacilityDebut(s),false);
  }
  game.finishGuestDebut(solpangu.id);
  game.finishGuestDebut(solpangu.id);
  s=game.load(JSON.stringify(s));
  assert.deepEqual(s.buildNotices,['spring:2']);
  assert.equal(s.guestWorld.merchantGuide,'visits');
  assert.deepEqual([s.newGuestNotice,s.guestNoticeQueue],['dor',['solpangu']]);
  s.buildNotices.shift();
  s.guestWorld.merchantGuide='read';
  game.acknowledgeGuestNotice();
  assert.deepEqual([s.seen.솔팡우,s.newGuestNotice,s.recipeGiftFrom],[1,'solpangu','']);
  assert.equal(s.guestJournals.solpangu.trip,null);
  assert.deepEqual(s.guests.map(g=>[g.characterId,g.roomRate]),[['solpangu',8]]);
  assert.deepEqual(s.guestJournals.solpangu.known,['skill']);
  game.acknowledgeGuestNotice();
  s.guestJournals.solpangu.known=[]; // 스킬이 추가되기 전에 첫 만남을 마친 저장 기록
  s=game.load(JSON.stringify(s));
  assert.deepEqual(s.guestJournals.solpangu.known,['skill']);
  assert.equal(game.scheduleFacilityDebut(s),false);
  assert.deepEqual(game.visibleAtlasPlaces(s).map(p=>p.id),['inn','nature','forest_gate']);
  game.advance(s.guests[0].left,true);
  assert.equal(s.inn,4);
  const journal=s.guestJournals.solpangu,trip=journal.trip;
  assert.equal(game.GUEST_ADVENTURES.find(a=>a.id===trip.id).rank,'E');
  assert.equal(trip.pendingLoot.rank,'E');
  game.advance(trip.leftMs,true);
  assert.equal(trip.leftMs,0);
  assert.equal(journal.xp,Math.floor(game.GUEST_ADVENTURE_RULES.E[trip.rarity].xp/10));
  assert.ok(game.checkIn(solpangu,game.HOT_SPRING));
  assert.equal(journal.recent[0].placeId,trip.placeId);
  assert.equal(s.seen.솔팡우,2);
  prepareReturn(s,dodoring);
  assert.ok(game.checkIn(dodoring));
  assert.ok(s.guestJournals.solpangu.known.includes('guest:dodoring'));
  s.inn=5;
  prepareReturn(s,chamusae);
  assert.ok(game.checkIn(chamusae));
  assert.ok(s.guestJournals.solpangu.known.includes('guest:chamusae'));
  assert.ok(!s.guestJournals.solpangu.known.includes('service:restaurant'));
  s=finishedOpening(5);
  s.guestWorld.merchantGuide='read';s.hotSpringLevel=2;
  s.restaurantBuilt=true;s.restaurantLevel=1;assert.ok(game.storePreparedDish(s,'slime-pudding',1));
  prepareReturn(s,solpangu);
  const dining=game.INN_SERVICES.find(service=>service.id==='restaurant');
  assert.ok(game.checkIn(solpangu,dining));
  assert.ok(s.guestJournals.solpangu.known.includes('service:restaurant'));
  assert.equal(game.serviceMood(s.guests[0]),'기쁨');
}

// 만실에도 첫 만남과 도감 등록은 즉시 한다. 첫 빈자리에 숙박하고 한 번만 집계한다.
{
  let s=finishedOpening(4);
  s.dodoringLetter='read';s.guestWorld.merchantGuide='read';s.hotSpringLevel=2;
  for(const g of game.GUESTS.filter(g=>g.adventureRank==='F'))prepareReturn(s,g,8*hour);
  for(const g of [bami,haeba,puru,dor]){
    prepareReturn(s,g);
    assert.ok(game.checkIn(g));
  }
  assert.ok(game.scheduleFacilityDebut(s));
  s.solpanguCue='look-around';
  s=game.load(JSON.stringify(s));
  assert.equal(s.solpanguCue,'look-around');
  game.finishGuestDebut('solpangu');
  game.acknowledgeGuestNotice();
  s.guests[0].left=2000;
  s.nextGuest=s.t+1000;
  s=game.load(JSON.stringify(s));
  assert.deepEqual([s.seen.솔팡우,game.occupiedRooms(),s.discovered.includes('solpangu')],[1,4,true]);
  assert.equal(game.scheduleFacilityDebut(s),false);
  game.advance(1000,true);
  assert.equal(s.guestJournals.solpangu.trip,null);
  assert.ok(!s.guests.some(g=>g.characterId==='solpangu'));
  s=game.load(JSON.stringify(s));
  game.advance(1000,true);
  assert.equal(game.occupiedRooms(),4);
  assert.equal(s.guests.find(g=>g.characterId==='solpangu').roomRate,8);
  assert.ok(!s.guestWorld.waiting.some(row=>row.id==='solpangu'));
  assert.deepEqual([s.seen.솔팡우,s.newGuestNotice,s.solpanguCue,s.guestJournals.solpangu.trip],[1,'','',null]);
}

// Every guest without a dedicated debut scene announces the first appearance with the welcome notice.
{
  // A new character must either have its own debut scene or use the facility flow that shows the notice.
  assert.deepEqual(game.GUESTS.filter(game.hasDebutScene).map(g=>g.id),['dodoring','bami','haeba','puru','dor','solpangu']);
  for(const guest of game.GUESTS.filter(g=>!game.hasDebutScene(g))){
    let inn=finishedOpening(8);
    inn.restaurantBuilt=true;
    inn.dodoringLetter='read';inn.guestWorld.merchantGuide='read';inn.hotSpringLevel=1;inn.saunaLevel=1;
    for(const other of game.GUESTS)if(other!==guest)prepareReturn(inn,other,8*hour);
    const service=guest.firstVisitService?game.INN_SERVICES.find(s=>s.id===guest.firstVisitService):game.LODGING_SERVICE;
    const walks=[];
    assert.ok(game.checkIn(guest,service,true,walks),guest.id);
    assert.deepEqual(walks,[],guest.id+'의 첫 방문에는 입장 연출이 없어요');
    assert.equal(inn.newGuestNotice,guest.id,guest.id+'의 첫 등장 알림');
    const stay=inn.guests.find(s=>s.characterId===guest.id);
    assert.equal(stay.welcome,'ready',guest.id);
    assert.equal(inn.recipeGiftFrom,guest===chamusae?'chamusae':'');
    inn=game.load(JSON.stringify(inn));
    assert.equal(inn.newGuestNotice,guest.id,'저장해도 첫 등장 알림이 남아요');
    assert.equal(inn.guests.find(s=>s.characterId===guest.id).welcome,'ready',guest.id);
    game.acknowledgeGuestNotice();
    assert.equal(inn.newGuestNotice,'');
    assert.equal(inn.recipeGiftFrom,'','새 손님 알림 뒤에 별도 선물 창을 띄우지 않아요');
    if(guest===chamusae)assert.equal(inn.guestWorld.items['tutorial-recipe-book'],1);
    assert.equal(inn.guests.find(s=>s.characterId===guest.id).welcome,undefined);
    inn=game.load(JSON.stringify(inn));
    assert.equal(inn.seen[guest.name],1);
    assert.equal(inn.newGuestNotice,'');
    assert.equal(inn.recipeGiftFrom,'');
  }
}

// 미연이 출발할 때의 별로 한 번만 단축되고, 재접속이나 다른 손님의 출발에는 영향을 주지 않는다.
for(const [stars,seconds] of [[1,50],[2,75],[3,100]]){
  const inn=finishedOpening(6);
  prepareReturn(inn,miyo);
  const journal=inn.guestJournals.miyo;
  journal.trip=null;
  inn.evolution.miyo=stars;
  game.startGuestTrip(miyo);
  const trip=journal.trip,route=game.GUEST_ADVENTURES.find(a=>a.id===trip.id);
  const normal=game.GUEST_ADVENTURE_RULES.E[trip.rarity].minutes*minute;
  assert.equal(route.rank,'E');
  assert.equal(trip.durationMs,normal-seconds*1000);
  assert.equal(trip.leftMs,trip.durationMs);
  trip.leftMs-=13000;
  const restored=game.load(JSON.stringify(inn));
  game.startGuestTrip(miyo);
  const saved=restored.guestJournals.miyo.trip;
  assert.deepEqual([saved.durationMs,saved.leftMs],[trip.durationMs,trip.leftMs]);
  assert.equal(saved.pendingLoot.rank,'E');
}

// E-rank guests go to E-rank places and bring back items of that table.
{
  const inn=finishedOpening(5);
  inn.dodoringLetter='read';inn.guestWorld.merchantGuide='read';
  for(const guest of game.GUESTS)prepareReturn(inn,guest,guest===soongi?0:8*hour);
  inn.guestJournals.soongi.trip=null;
  queuedRolls=[0.4];
  game.startGuestTrip(soongi);
  const trip=inn.guestJournals.soongi.trip;
  assert.ok(trip,'숭이도 모험을 떠나요');
  const route=game.GUEST_ADVENTURES.find(a=>a.id===trip.id);
  assert.equal(route.rank,'E');assert.equal(trip.pendingLoot.rank,'E');
  assert.equal(trip.durationMs,game.GUEST_ADVENTURE_RULES.E[trip.rarity].minutes*60000);
  queuedRolls=Array.from({length:30},()=>Math.random());
  game.advance(trip.durationMs+1,true);
  assert.equal(inn.guestJournals.soongi.xp,Math.floor(game.GUEST_ADVENTURE_RULES.E[route.rarity].xp/10));
  queuedRolls=[];
}

// 여덟 등급의 요리, 레시피북, 재료 차감, 조리 중 저장과 판매가에 따른 강화 비용.
{
  const grades=['일반','희귀','레어','고급','영웅','전설','유니크','레전드'];
  const recipes=game.RECIPE_CATALOG;
  assert.equal(new Set(recipes.map(r=>r.id)).size,50);
  assert.equal(new Set(recipes.map(r=>r.art)).size,50);
  assert.deepEqual(grades.map(g=>recipes.filter(r=>r.grade===g).length),[10,7,6,6,6,5,5,5]);
  assert.deepEqual(['간식','고기류','채소류','국물류','음료'].map(c=>recipes.filter(r=>r.category===c).length),[17,5,14,9,5]);
  const foods=m=>m.id.startsWith('crop:')||['wild-mushroom','slime-jelly','bat-wing','bone','boar-meat'].includes(m.id);
  assert.equal(recipes.filter(r=>r.materials.filter(foods).length===1).length,30);
  assert.equal(recipes.filter(r=>r.materials.filter(foods).length>=2).length,20);
  assert.equal(new Set(recipes.flatMap(r=>r.materials.map(m=>m.id)).filter(id=>id.startsWith('crop:'))).size,24);
  let s=finishedOpening(7);
  assert.equal(game.grantDevRecipeBooks(s),0);
  s.restaurantLevel=2;s.restaurantBuilt=true;s.farmLevel=1;
  s.guestWorld.recipes=['slime-pudding','mushroom-pudding','fried-bat-wings','bone-soup'];
  s.guestWorld.items['recipe-book:일반']=1;
  assert.equal(game.grantDevRecipeBooks(s),45);
  assert.equal(game.grantDevRecipeBooks(s),0);
  for(const grade of grades){
    const id='recipe-book:'+grade;
    while(s.guestWorld.items[id])assert.equal(game.readRecipeBook(id).grade,grade);
  }
  s=game.load(JSON.stringify(s));
  assert.equal(game.learnedRecipes(s).length,50);
  assert.equal(game.grantDevRecipeBooks(s),0);
  const saved=JSON.stringify(s);
  for(const r of recipes){
    assert.ok(fs.existsSync(path.join(__dirname,'../dev',r.art.split('?')[0])),r.name);
    for(const m of r.materials)assert.equal(game.ITEM_CATALOG.get(m.id)?.name,m.name);
    s=game.load(saved);
    s.guestWorld.items=Object.fromEntries(r.materials.map(m=>[m.id,m.amount]));
    s.gold=r.gold;
    assert.ok(game.startCooking(r.id),r.name);
    assert.deepEqual([s.gold,s.guestWorld.items,s.cookingEnd-s.t],[0,{},r.ms]);
    s=game.load(JSON.stringify(s));
    assert.equal(s.cookingRecipe,r.id);
    game.finishDueWork(s,s.cookingEnd);
    const cost=Math.max(100,Math.round(r.price*40/10000)*100);
    s.gold=cost-1;
    assert.equal(game.enhanceBlock(),'gold');
    s.gold=cost;
    queuedRolls=[0];
    assert.equal(game.enhanceCookedDish(r.id).cost,cost);
    assert.equal(s.gold,0);
    assert.ok(game.collectCookedDish(r.id));
    assert.equal(game.load(JSON.stringify(s)).preparedDishes[r.id],2);
  }
  assert.deepEqual(['steamed-potato','strawberry-skewers','popcorn','lotus-set'].map(game.cookingEnhanceCost),[200,500,5900,7200]);
  console.log('요리 50종 · 8등급 레시피북 · 조리·강화·저장 검사 통과');
}

// Mushroom pudding: a general-grade dish made from a wild mushroom and two slime jellies.
{
  const mush=game.RECIPE_CATALOG.find(r=>r.id==='mushroom-pudding');
  assert.deepEqual([mush.name,mush.grade,mush.category,mush.price,mush.gold,mush.ms],['버섯 푸딩','일반','간식',450,100,20*minute]);
  assert.deepEqual(mush.materials.map(m=>[m.id,m.amount]),[['wild-mushroom',1],['slime-jelly',2]]);
  let kitchen=diningInn(1);
  kitchen.gold=100;kitchen.guestWorld.items={'wild-mushroom':1,'slime-jelly':2};
  assert.equal(game.startCooking(mush.id),false,'레시피를 배우기 전에는 만들 수 없어요');
  game.givePlayerItem(mush.recipeItem,'버섯 푸딩 레시피',1);
  kitchen.guestWorld.items['slime-jelly']=1;
  assert.equal(game.startCooking(mush.id),false,'슬라임 젤리가 모자라면 만들 수 없어요');
  kitchen.guestWorld.items['slime-jelly']=2;
  assert.ok(game.startCooking(mush.id));
  assert.deepEqual(kitchen.guestWorld.items,{});
  assert.equal(kitchen.gold,0);assert.equal(kitchen.cookingEnd-kitchen.t,20*minute);
  game.advance(20*minute,true);kitchen=game.load(JSON.stringify(kitchen));
  assert.equal(game.cookedQuantity(),1);
}

// 식당 2레벨 조리대 2개(노션 '식당 2레벨'): 두 요리를 동시에 만들고 완성·강화·받기는 조리대마다 따로 한다.
{
  const pudding=game.RECIPE_CATALOG.find(r=>r.id==='slime-pudding');
  const mush=game.RECIPE_CATALOG.find(r=>r.id==='mushroom-pudding');
  const kitchenAt=level=>{
    let s=finishedOpening(7);
    for(const guest of game.GUESTS)prepareReturn(s,guest,8*hour);
    s.dodoringLetter='read';s.newGuestNotice='';s.gangdamCue='';s.nextGuest=1e12;s.guestWorld.merchantGuide='read';
    s.restaurantBuilt=true;s.restaurantLevel=level;
    s=game.load(JSON.stringify(s));
    game.givePlayerItem(pudding.recipeItem,'슬라임 푸딩 레시피',1);
    game.givePlayerItem(mush.recipeItem,'버섯 푸딩 레시피',1);
    s.gold=10000;
    s.guestWorld.items={'slime-jelly':9,leaf:9,twig:9,'wild-mushroom':3};
    return s;
  };
  let s=kitchenAt(1);
  assert.equal(game.cookingStationCount(s),1);
  assert.ok(game.startCooking(pudding.id));
  assert.equal(game.freeCookingStation(s),-1);
  assert.equal(game.startCooking(mush.id),false,'1레벨은 조리대가 하나뿐이에요');
  s=kitchenAt(2);
  assert.equal(game.cookingStationCount(s),2);
  assert.ok(game.startCooking(pudding.id));
  assert.equal(game.freeCookingStation(s),1);
  assert.ok(game.startCooking(mush.id),'2레벨은 남은 조리대에서 바로 시작해요');
  assert.deepEqual([s.cookingRecipe,s.cookingEnd-s.t,s.cookingRecipe2,s.cookingEnd2-s.t],[pudding.id,15*minute,mush.id,20*minute]);
  assert.equal(game.startCooking(pudding.id),false);
  // 조리 중인 종류의 수량만 미리 뺀다. 진열할 자리가 없어도 다른 종류를 보관할 수 있다.
  assert.equal(game.dishSpaceLeft(s,'fried-bat-wings'),999);
  assert.equal(game.dishSpaceLeft(s,pudding.id),998);
  s=game.load(JSON.stringify(s));
  assert.deepEqual([s.cookingRecipe,s.cookingEnd-s.t,s.cookingRecipe2,s.cookingEnd2-s.t],[pudding.id,15*minute,mush.id,20*minute],'다시 열어도 두 조리대가 이어져요');
  game.advance(15*minute,true);
  assert.deepEqual([s.cookingEnd,s.cookingEnd2-s.t],[0,5*minute],'1번만 먼저 완성돼요');
  assert.equal(game.collectCookedDish(mush.id,1),false,'조리 중인 2번은 받을 수 없어요');
  assert.equal(game.collectCookedDish(pudding.id,1),false);
  game.advance(5*minute,true);
  assert.equal(s.cookingEnd2,0);
  // 2번만 강화하면 1번 수량은 그대로다.
  const random=math.random;
  math.random=()=>0;
  try{assert.ok(game.enhanceCookedDish(mush.id,1).success);}finally{math.random=random;}
  assert.deepEqual([game.cookedQuantity(s,0),game.cookedQuantity(s,1),s.cookingStep,s.cookingStep2],[1,2,0,1]);
  s=game.load(JSON.stringify(s));
  assert.deepEqual([game.cookedQuantity(s,0),game.cookedQuantity(s,1)],[1,2]);
  assert.ok(game.collectCookedDish(mush.id,1));
  assert.deepEqual([s.preparedDishes,s.cookingRecipe,s.cookingRecipe2],[{[mush.id]:2},pudding.id,'']);
  assert.ok(game.startCooking(mush.id,1),'받은 조리대에서 다시 만들 수 있어요');
  assert.ok(game.collectCookedDish(pudding.id,0));
  assert.deepEqual(s.preparedDishes,{[mush.id]:2,[pudding.id]:1});
  // 여관 티켓으로 2번만 바로 끝낸다.
  s.innTickets=5;
  assert.equal(game.ticketCost(s,'cooking2'),1);
  assert.ok(game.spendTimeTickets(s,'cooking2'));
  assert.deepEqual([s.cookingRecipe2,s.cookingEnd2,s.innTickets],[mush.id,0,4]);
  // 1레벨 저장에 남은 2번 조리대 기록은 버린다.
  const legacy=JSON.parse(JSON.stringify(s));
  legacy.restaurantLevel=1;
  s=game.load(JSON.stringify(legacy));
  assert.deepEqual([s.cookingRecipe2,s.cookingEnd2,s.cookingQuantity2],['',0,1]);
  console.log('식당 2레벨 조리대 2개 · 따로 완성·강화·받기·티켓·저장 검사 통과');
}

// 고기류는 일반 재료만 쓰고, 손님이 떠날 때 한 접시 값을 정산한다.
for(const [id,name,cost,price,minutes,materials] of [
  ['fried-bat-wings','박쥐 날개 튀김',120,510,10,{'bat-wing':2,rope:1,leaf:1}],
  ['bone-soup','뼈다귀 스프',80,390,30,{bone:3,twig:1}]
]){
  const dish=game.RECIPE_CATALOG.find(r=>r.id===id);
  assert.deepEqual([dish.name,dish.grade,dish.category,dish.gold,dish.price,dish.ms],[name,'일반','고기류',cost,price,minutes*minute]);
  assert.deepEqual(dish.materials.map(m=>[m.id,m.amount]),Object.entries(materials));
  let kitchen=diningInn(1);
  prepareReturn(kitchen,bami,8*hour);
  game.givePlayerItem(dish.recipeItem,name+' 레시피',1);
  const rare=Object.fromEntries(Object.entries(materials).map(([key,count])=>[key+':희귀',count]));
  kitchen.gold=cost;
  for(const key of Object.keys(materials)){
    const short={...materials,...rare,[key]:materials[key]-1};
    kitchen.guestWorld.items={...short};
    assert.equal(game.startCooking(id),false);
    assert.deepEqual(kitchen.guestWorld.items,short);
    assert.equal(kitchen.gold,cost);
  }
  kitchen.guestWorld.items={...materials,...rare};
  kitchen.gold=cost-1;
  assert.equal(game.startCooking(id),false);
  assert.deepEqual(kitchen.guestWorld.items,{...materials,...rare});
  assert.equal(kitchen.gold,cost-1);
  kitchen.gold=cost;
  assert.ok(game.startCooking(id));
  assert.deepEqual(kitchen.guestWorld.items,rare);
  assert.equal(kitchen.gold,0);
  game.advance(minutes*minute-1,true);
  kitchen=game.load(JSON.stringify(kitchen));
  assert.equal(game.collectCookedDish(id),false);
  game.advance(1,true);
  assert.ok(game.collectCookedDish(id));
  assert.deepEqual(kitchen.preparedDishes,{[id]:1});
  prepareReturn(kitchen,bami);
  assert.ok(game.checkIn(bami,game.INN_SERVICES.find(s=>s.id==='restaurant')));
  assert.deepEqual(kitchen.preparedDishes,{});
  game.advance(kitchen.guests[0].left,true);
  assert.equal(kitchen.gold,price);
  assert.deepEqual(game.dishSalesReport(kitchen,7).rows,[{id,quantity:1,gold:price}]);
}

// Gangdam uses calendar visits and never takes a guest slot or earns guest experience.
const gangdam = game.MERCHANT;
assert.ok(!game.GUESTS.some(g => g.id === gangdam.id));
const rankThree = finishedOpening(3);
rankThree.discovered = game.GUESTS.filter(g=>g.adventureRank!=='E').map(g=>g.id);
rankThree.guestWorld.introduced = [...rankThree.discovered];
rankThree.gold = 50000;
assert.ok(game.upgradeInn());
const remainingBuild = rankThree.buildEnd - rankThree.t;
assert.equal(rankThree.gold,48000);
assert.equal(remainingBuild,30*minute);
game.advance(remainingBuild + 2 * hour, true);
assert.equal(rankThree.inn, 4);
assert.equal(game.roomCap(4),4);
assert.equal(game.roomRate(4),8);
const preMerchantSave=JSON.parse(JSON.stringify(rankThree));
delete preMerchantSave.merchant;delete preMerchantSave.gangdamCue;
preMerchantSave.dodoringLetter='read';preMerchantSave.guestJournals={};
preMerchantSave.guests=[dodoring,bami,haeba,puru,dor].map((g,i)=>({id:i+1,characterId:g.id,total:hour,left:hour,roomRate:6}));
let oldBookings=game.load(preMerchantSave);
oldBookings=game.load(JSON.stringify(oldBookings));
assert.equal(game.occupiedRooms(),5);
assert.ok(oldBookings.guests.every(stay=>stay.roomRate===6));
game.load(JSON.stringify(rankThree));
assert.equal(rankThree.buildNotices[0], 'inn:4');
assert.equal(rankThree.gangdamCue, 'walk-in');
assert.equal(game.spawnGuest(), false);
rankThree.gangdamCue = 'trade';
let merchantState = game.load(JSON.stringify(rankThree));
assert.equal(merchantState.gangdamCue, 'trade');
game.finishGuestDebut(gangdam.id);
assert.equal(merchantState.guestWorld.merchantGuide, 'visits');
assert.equal(merchantState.guestJournals[gangdam.id], undefined);
assert.ok(!merchantState.discovered.includes(gangdam.id));
assert.deepEqual(game.merchantSchedule(merchantState.merchant, Date.now()), {visit:0, nextVisit:0});
merchantState.guestWorld.merchantGuide = 'read';
const firstVisit = Date.UTC(2026,11,3,6,37,12,450),cycle=5*hour,secondVisit=firstVisit+cycle;
merchantState.merchant.firstVisitAt=firstVisit;
for (const [time,visit,nextVisit] of [
  [firstVisit-1,0,firstVisit], [firstVisit,firstVisit,0], [firstVisit+hour-1,firstVisit,0],
  [firstVisit+hour,0,secondVisit], [secondVisit-1,0,secondVisit], [secondVisit,secondVisit,0],
  [firstVisit+31*cycle+hour-1,firstVisit+31*cycle,0], [firstVisit+31*cycle+hour,0,firstVisit+32*cycle]
]) {
  assert.deepEqual(game.merchantSchedule(merchantState.merchant,time),{visit,nextVisit});
}
const basics=['twig','leaf','pebble','leather','bone','gravel','rope'];
const eMaterials=['slime-jelly','wolf-tooth','bat-wing','spider-silk','broken-arrow','worn-glove','wild-mushroom'];
const firstGoods=game.merchantGoods(1),cartGoods=game.merchantGoods(2);
assert.deepEqual([...firstGoods.keys()],basics);
// 2레벨부터 일반 작물 3종(200골드/개)이 재료와 같은 칸을 두고 진열된다. 농장 전에는 진열하지 않는다.
assert.equal(cartGoods.size,24);
for(const name of ['감자','당근','무'])assert.deepEqual([cartGoods.get('crop:'+name).grade,cartGoods.get('crop:'+name).unit],['일반',200]);
assert.equal(game.MERCHANT_LEVELS[1].slots,4);
for(const [ids,rank,grade,unit] of [[basics,'F','일반',100],[basics,'F','희귀',150],[eMaterials,'E','일반',150]]){
  for(const id of ids){
    const key=grade==='일반'?id:id+':'+grade;
    const row=cartGoods.get(key);
    assert.deepEqual([row.id,row.rank,row.grade,row.unit],[key,rank,grade,unit]);
    assert.equal(game.ITEM_CATALOG.get(key).grade,grade);
    assert.equal(game.merchantBundlePrice(row,10),5*unit);
    if(firstGoods.has(key))assert.deepEqual(firstGoods.get(key),row);
  }
}
for(const [rank,grade,firstLevel] of [['E','일반',2],['D','희귀',0],['C','일반',0],['F','레어',0]]){
  const id='new-merchant-loot';
  game.GUEST_ADVENTURES.push({rank,loot:{[grade]:[{id,name:'시험 전리품',unitGold:200}]}});
  for(const level of [1,2])assert.equal([...game.merchantGoods(level).values()].some(it=>it.id===id),firstLevel>0&&level>=firstLevel);
  game.GUEST_ADVENTURES.pop();
}
assert.ok(game.stockMerchant(merchantState,firstVisit));
let merchandise = merchantState.merchant;
const firstStock = merchandise.stock.slice();
assert.equal(new Set(firstStock).size, 3);
assert.ok(!firstStock.includes('gold'));
const buy = (id,visit,now=visit) => game.buyMerchantBundle(id,visit,now);
merchantState.gold = 499;
assert.equal(buy(firstStock[0],firstVisit),false);
assert.equal(merchandise.purchases,0);
merchantState.gold = 6000;
assert.ok(buy(firstStock[0],firstVisit));
assert.equal(merchantState.gold,5500);
assert.equal(merchantState.guestWorld.items[firstStock[0]],5);
assert.ok(merchantState.guestWorld.discoveredItems.includes(firstStock[0]));
assert.equal(merchantState.guestWorld.itemGuide,'bag');
assert.equal(buy(firstStock[0],firstVisit),false);
assert.equal(buy(firstStock[1],firstVisit,firstVisit+hour),false);
assert.equal(buy(firstStock[1],firstVisit,secondVisit),false);
merchantState = game.load(JSON.stringify(merchantState));
merchandise = merchantState.merchant;
assert.equal(merchantState.gangdamCue,'');
assert.equal(merchantState.guestWorld.merchantGuide,'read');
assert.equal(game.stockMerchant(merchantState,firstVisit),false);
assert.deepEqual(merchandise.stock,firstStock);
assert.deepEqual(merchandise.sold,[firstStock[0]]);
assert.equal(game.stockMerchant(merchantState,firstVisit+hour),false);
const legacyMerchant=JSON.parse(JSON.stringify(merchantState));
delete legacyMerchant.merchant.firstVisitAt;
merchantState=game.load(legacyMerchant);
merchandise=merchantState.merchant;
assert.equal(merchandise.firstVisitAt,firstVisit);
assert.deepEqual(merchandise.sold,[firstStock[0]]);
assert.equal(merchandise.purchases,1);
assert.equal(buy(firstStock[0],firstVisit),false);
assert.ok(game.stockMerchant(merchantState,secondVisit));
assert.notDeepEqual([...merchandise.stock].sort(),[...firstStock].sort());
assert.equal(merchandise.sold.length,0);
assert.deepEqual(game.merchantSchedule(merchandise,firstVisit),{visit:0,nextVisit:secondVisit});
assert.equal(game.stockMerchant(merchantState,firstVisit),false);
for(const visit of [secondVisit,firstVisit+2*cycle,firstVisit+3*cycle]){
  game.stockMerchant(merchantState,visit);
  for(const id of merchandise.stock)assert.ok(buy(id,visit));
}
assert.equal(merchandise.purchases,10);
assert.equal(game.merchantLevel(merchandise.purchases),2);
for(const [total,level,points,goal] of [
  [0,1,0,10],[9,1,9,10],[10,2,0,20],[11,2,1,20],[20,2,10,20],
  [29,2,19,20],[30,2,20,20],[31,2,20,20],[100,2,20,20]
]){
  assert.deepEqual(game.merchantProgress(total),{level,points,goal});
}
assert.equal(merchandise.stockLevel,1);
assert.ok(merchandise.stock.every(key=>firstGoods.has(key)));
const nextVisit = firstVisit+4*cycle;
// The tenth bundle changes the counter immediately, but the cart comes on the next visit.
assert.equal(game.merchantVisitLevel(merchandise,merchandise.visit+minute),1);
merchantState=game.load(JSON.stringify(merchantState));
merchandise=merchantState.merchant;
assert.equal(game.merchantVisitLevel(merchandise,merchandise.visit+hour),1);
assert.equal(game.merchantVisitLevel(merchandise,nextVisit-1),1);
assert.equal(game.merchantVisitLevel(merchandise,nextVisit),2);
assert.equal(game.merchantVisitLevel(merchandise,nextVisit+cycle+hour),2);
// 강담의 레벨과 별개로 E등급 손님을 만나기 전에는 E 모험 전용 재료가 나오지 않는다.
assert.deepEqual([...game.merchantGoods(2,merchantState).keys()],basics);
const oldCart=JSON.parse(JSON.stringify(merchantState));
Object.assign(oldCart.merchant,{stockLevel:2,visit:nextVisit,stock:['leaf','twig:희귀','slime-jelly'],sold:['leaf']});
const fixedCart=game.load(oldCart);
assert.equal(fixedCart.merchant.stock.length,3);
assert.equal(new Set(fixedCart.merchant.stock).size,3);
assert.ok(fixedCart.merchant.stock.every(id=>basics.includes(id)));
assert.deepEqual(fixedCart.merchant.sold,['leaf']);
assert.deepEqual(game.load(JSON.stringify(fixedCart)).merchant,fixedCart.merchant);
const lockedCart=game.load(JSON.stringify(fixedCart));
lockedCart.merchant.stock[1]='slime-jelly';
lockedCart.gold=750;
assert.equal(buy('slime-jelly',nextVisit),false);
assert.equal(lockedCart.gold,750);
merchantState=game.load(JSON.stringify(merchantState));
merchandise=merchantState.merchant;
prepareReturn(merchantState,solpangu,8*hour);
assert.equal(game.merchantGoods(2,merchantState).size,21);
assert.equal(game.merchantGoods(2,{...merchantState,farmLevel:1}).size,24);
assert.ok(game.stockMerchant(merchantState,nextVisit));
assert.equal(merchandise.stockLevel,2);
assert.equal(game.merchantVisitLevel(merchandise,nextVisit+hour),2);
assert.equal(merchandise.stock.length,4);
const beforePurchase = merchantState.gold;
assert.ok(buy(merchandise.stock[0],nextVisit));
assert.equal(beforePurchase-merchantState.gold,cartGoods.get(merchandise.stock[0]).unit*5);
// No future balance is shipped. Exercise the configurable fields against an isolated test offer.
const savedTerms=game.MERCHANT_LEVELS[1];
game.MERCHANT_LEVELS[1]={...savedTerms,ranks:['F','E','D'],slots:4,discount:10};
game.GUEST_ADVENTURES.push({rank:'D',loot:{희귀:[{id:'test-shop-drop',unitGold:150}]}});
assert.equal(game.merchantGoods(1).has('test-shop-drop'),false);
assert.ok(game.merchantGoods(2).has('test-shop-drop'));
const futureVisit=firstVisit+5*cycle;
assert.ok(game.stockMerchant(merchantState,futureVisit));
assert.equal(merchandise.stock.length,4);
const discountedKey=merchandise.stock[0];
const discountedItem=game.merchantGoods(2).get(discountedKey);
merchantState.gold=1000;
assert.ok(buy(discountedKey,futureVisit));
assert.equal(merchantState.gold,1000-Math.ceil(discountedItem.unit*5*.9));
game.GUEST_ADVENTURES.pop();
game.MERCHANT_LEVELS[1]=savedTerms;
// Rotate every possible first pick. Each grade is a distinct item.
{
  const savedRoll=roll,seen=new Set();
  // 농장이 없으면 작물 3종은 빠지고 재료 21종만 진열된다.
  const shelf=game.merchantGoods(2,merchantState).size;
  assert.equal(shelf,21);
  for(let i=0;i<shelf;i++){
    roll=(i+.5)/shelf;
    const time=futureVisit+(i+1)*cycle;
    assert.ok(game.stockMerchant(merchantState,time));
    const keys=merchandise.stock;
    assert.equal(new Set(keys.map(key=>cartGoods.get(key).id)).size,4);
    const key=keys[0],item=cartGoods.get(key);
    seen.add(key);
    const amount=merchantState.guestWorld.items[item.id]||0;
    const purchases=merchandise.purchases;
    merchantState.gold=item.unit*5-1;
    assert.equal(buy(key,time),false);
    assert.equal(merchandise.purchases,purchases);
    merchantState.gold++;
    assert.ok(buy(key,time));
    assert.equal(merchantState.gold,0);
    assert.equal(merchantState.guestWorld.items[item.id],amount+5);
    assert.ok(merchantState.guestWorld.discoveredItems.includes(item.id));
    merchantState=game.load(JSON.stringify(merchantState));
    merchandise=merchantState.merchant;
    assert.equal(merchandise.purchases,purchases+1);
    assert.equal(merchandise.stockLevel,2);
    assert.deepEqual(game.merchantProgress(merchandise.purchases),{level:2,points:Math.min(20,purchases+1-10),goal:20});
    assert.equal(merchantState.guestWorld.itemGrades[key],item.grade);
    assert.deepEqual(merchandise.stock,keys);
    assert.deepEqual(merchandise.sold,[key]);
    merchantState.gold=5000;
    assert.equal(buy(key,time),false);
  }
  assert.equal(seen.size,21);
  roll=savedRoll;
}
// Buying one grade must leave the other grade on the shelf after a reload.
{
  const {visit}=merchandise;
  Object.assign(merchandise,{stock:['twig','twig:희귀','slime-jelly'],sold:[]});
  const {twig:common,'twig:희귀':rare}=merchantState.guestWorld.items;
  merchantState.gold=1250;
  assert.ok(buy('twig:희귀',visit));
  assert.equal(merchantState.gold,500);
  merchantState=game.load(JSON.stringify(merchantState));
  assert.deepEqual(merchantState.merchant.sold,['twig:희귀']);
  assert.equal(merchantState.guestWorld.items.twig,common);
  assert.ok(buy('twig',visit));
  assert.equal(merchantState.gold,0);
  assert.equal(merchantState.guestWorld.items.twig,common+5);
  assert.equal(merchantState.guestWorld.items['twig:희귀'],rare+5);
}
{
  const old=game.start();
  Object.assign(old.guestWorld,{items:{twig:4},itemGrades:{twig:'희귀'},itemNames:{twig:'나뭇가지'},discoveredItems:['twig']});
  old.guestWorld.unread.bag=['twig'];
  old.guestWorld.readCatalog.items=['twig'];
  let restored=game.load(JSON.stringify(old));
  assert.deepEqual(restored.guestWorld.items,{'twig:희귀':4});
  assert.deepEqual(restored.guestWorld.discoveredItems,['twig:희귀']);
  assert.ok(game.unreadEntry(restored,'bag','twig:희귀'));
  assert.ok(!game.unreadEntry(restored,'items','twig:희귀'));
  prepareReturn(restored,solpangu);
  game.givePlayerItem('twig','나뭇가지',2,'일반');
  game.givePlayerItem('twig','나뭇가지',1,'희귀');
  game.givePlayerItem('pebble','돌',2,'일반');
  restored=game.load(JSON.stringify(restored));
  assert.deepEqual(restored.guestWorld.items,{'twig:희귀':5,twig:2,pebble:2});
  assert.deepEqual(restored.guestWorld.itemGrades,{'twig:희귀':'희귀',twig:'일반',pebble:'일반'});
  assert.ok(game.unreadEntry(restored,'items','twig'));
  assert.ok(!game.unreadEntry(restored,'items','twig:희귀'));
  const spring=finishedOpening(3);
  spring.gold=1000;
  spring.guestWorld.items['twig:희귀']=5; // 이전에 받은 재료
  game.givePlayerItem('pebble','돌',2,'일반');
  assert.equal(game.startHotSpringConstruction(),false);
  game.givePlayerItem('twig','나뭇가지',2,'일반');
  assert.ok(game.startHotSpringConstruction());
  assert.deepEqual(spring.guestWorld.items,{'twig:희귀':5});
}
// A v2.17 player who read the guide but never saw an open shop gets a full first visit.
delete legacyMerchant.merchant;
const beforeMigration=Date.now();
const migratedShop=game.load(legacyMerchant).merchant;
assert.ok(migratedShop.firstVisitAt>=beforeMigration&&migratedShop.firstVisitAt<=Date.now());
assert.deepEqual(game.merchantSchedule(migratedShop,Date.now()),{visit:migratedShop.firstVisitAt,nextVisit:0});
console.log('방랑 상인의 완공 첫 만남, 방문 시간 경계, 저장·품절, 묶음 구매와 상인 성장 검사 통과');

// Completing the board makes Haeba eligible for the ordinary F-rank draw.
function boardVisitors() {
  const s = finishedOpening(2);
  for (const guest of [dodoring, bami]) prepareReturn(s, guest);
  s.boardBuilt = true;
  return s;
}
for (const [choice, winner] of [[0, dodoring], [.34, bami], [.62, haeba], [.99, puru]]) {
  const s = boardVisitors();
  assert.equal(spawnRoom(0, choice), true);
  assert.equal(s.haebaCue, winner === haeba ? 'walk-to-board' : '');
  assert.equal(s.puruCue, winner === puru ? 'seek-herbs' : '');
  assert.deepEqual(s.guests.map(g => g.characterId), s.haebaCue || s.puruCue ? [] : [winner.id]);
  assert.ok(!s.discovered.includes(haeba.id));
}
// Losing the last vacancy counts towards Haeba's priority. Only her first visit can happen at a full inn.
{
  let inn = boardVisitors();
  assert.ok(game.checkIn(dodoring));
  inn.guestWorld.waiting.push({id:'haeba',kind:'debut',misses:19});
  assert.ok(spawnRoom(0, 0)); // Bami wins the last room.
  inn = game.load(JSON.stringify(inn));
  assert.deepEqual(inn.guestWorld.waiting.find(entry => entry.id === 'haeba'), {id:'haeba',kind:'debut',misses:20});
  assert.equal(game.occupiedRooms(), 2);
  assert.equal(game.spawnGuest(undefined, false), false); // A vacancy check is not a scheduled visit.
  assert.ok(game.spawnGuest());
  assert.equal(inn.haebaCue, 'walk-to-board');
  game.finishGuestDebut('haeba');
  assert.deepEqual(inn.guests.map(stay => stay.characterId), ['dodoring','bami']);
  inn.newGuestNotice = '';
  inn.guestJournals.haeba.trip.leftMs = 0;
  assert.equal(game.spawnGuest(), false);
  assert.equal(inn.guestWorld.waiting.find(entry => entry.id === 'haeba').kind, 'room');
}

let firstBoard = boardVisitors();
firstBoard.boardBuilt = false;
firstBoard.boardBuildEnd = 1000;
firstBoard.nextGuest = 3000;
game.completeGuestIntroduction(haeba);
assert.ok(!firstBoard.discovered.includes(haeba.id));
game.advance(1000, false);
assert.ok(firstBoard.boardBuilt);
assert.equal(firstBoard.haebaCue, '');
queuedRolls = [0, .62];
game.advance(minute, true);
assert.equal(firstBoard.t, 3000); // A visit drawn offline waits for the player.
assert.equal(firstBoard.haebaCue, 'walk-to-board');
assert.equal(firstBoard.seen[haeba.name], undefined);
for (const cue of game.HAEBA_CUES) {
  firstBoard.haebaCue = cue.id;
  firstBoard = game.load(JSON.stringify(firstBoard));
  assert.equal(firstBoard.haebaCue, cue.id);
  assert.ok(!firstBoard.discovered.includes(haeba.id));
  assert.equal(firstBoard.guestJournals.haeba.trip, null);
  assert.equal(game.advance(hour, true).ms, 0);
}
game.finishGuestDebut('haeba');
assert.ok(firstBoard.discovered.includes(haeba.id) && firstBoard.guestWorld.introduced.includes(haeba.id));
const firstTrip = firstBoard.guestJournals.haeba.trip;
assert.ok(firstTrip.leftMs > 0 && firstTrip.pendingLoot.rank === 'F');
assert.deepEqual([firstBoard.seen[haeba.name],firstBoard.haebaCue,firstBoard.newGuestNotice,firstBoard.guests.length],[1,'','haeba',0]);
game.finishGuestDebut('haeba');
assert.equal(firstBoard.guestJournals.haeba.trip, firstTrip);
assert.equal(firstBoard.seen[haeba.name], 1);
firstBoard.newGuestNotice = '';
firstTrip.leftMs = 0;
assert.ok(game.checkIn(haeba));
assert.equal(firstBoard.seen[haeba.name], 2);
assert.equal(firstBoard.haebaCue, '');

// The first eligible scheduled draw after level three prioritizes Dor.
{
  let inn=finishedOpening(2);
  for(const g of [bami,puru])prepareReturn(inn,g,hour);
  prepareReturn(inn,dodoring);
  inn.gold=300;inn.dodoringLetter='read';
  inn.buildEnd=1000;inn.nextGuest=3000;
  assert.ok(!dor.firstVisitWhen(inn));
  game.advance(1000,false);
  assert.equal(inn.inn,3);
  assert.equal(inn.dorCue,'');
  assert.equal(inn.hotSpringLevel,0);
  assert.ok(spawnRoom(0,0));
  assert.equal(inn.dorCue,'walk-to-spring');
  assert.ok(!inn.guestWorld.waiting.some(w=>w.id==='dor'));
  const beforeGift=JSON.stringify(inn);
  const last=worldArt.guests.dor.depart.frames-1;
  assert.equal(game.DOR_CUES.find(c=>c.id==='notice-inn').frame,last);
  assert.deepEqual([...game.DOR_CUES.find(c=>c.id==='face-player').frames],Array.from({length:last+1},(_,i)=>last-i));
  for(const cue of game.DOR_CUES){
    inn.dorCue=cue.id;
    if(cue.handoff)game.giveDorMaterials();
    inn=game.load(JSON.stringify(inn));
    assert.equal(inn.dorCue,cue.id);
    assert.equal(game.advance(hour,true).ms,0);
    assert.ok(!inn.discovered.includes('dor'));
    assert.equal(inn.guestJournals.dor.trip,null);
  }
  game.finishGuestDebut('dor');
  game.finishGuestDebut('dor');
  inn=game.load(JSON.stringify(inn));
  assert.deepEqual([inn.dorCue,inn.newGuestNotice,inn.seen.도르,inn.gold],['','dor',1,300]);
  assert.ok(inn.guestWorld.introduced.includes('dor')&&inn.discovered.includes('dor'));
  assert.ok(inn.guestJournals.dor.trip.leftMs>0&&inn.guestJournals.dor.trip.pendingLoot.rank==='F');
  assert.ok(!inn.guests.some(g=>g.characterId==='dor'));
  assert.deepEqual(inn.guestWorld.items,{pebble:2,twig:2});
  assert.equal(inn.guestWorld.itemGuide,'bag');
  assert.equal(game.startHotSpringConstruction(), false);
  inn.gold=700;
  assert.ok(game.startHotSpringConstruction());
  inn=game.load(JSON.stringify(inn));
  game.giveDorMaterials();
  assert.deepEqual(inn.guestWorld.items,{});
  assert.equal(inn.gold,0);
  inn.newGuestNotice='';
  inn.guestJournals.dor.trip.leftMs=0;
  assert.ok(spawnRoom(0,0)); // Dor's next visit uses the normal draw.
  assert.equal(inn.guests[0].characterId,'dodoring');
  assert.ok(spawnRoom(0,0));
  assert.ok(inn.guests.some(g=>g.characterId==='dor'));
  assert.equal(inn.seen.도르,2);
  assert.equal(inn.dorCue,'');
  assert.deepEqual(inn.guestWorld.items,{});

  inn=game.load(beforeGift);
  game.givePlayerItem('twig','나뭇가지',3,'일반');
  game.finishGuestDebut('dor'); // Skipping before the handoff still gives both materials once.
  inn=game.load(JSON.stringify(inn));
  assert.deepEqual(inn.guestWorld.items,{twig:5,pebble:2});
  assert.equal(inn.gold,300);
}

// Three occupied rooms and an unbuilt spring do not delay the materials scene.
{
  const inn=finishedOpening(3);
  for(const guest of [dodoring,bami,puru]){
    prepareReturn(inn,guest);
    assert.ok(game.checkIn(guest));
  }
  assert.equal(inn.guests.length,3);
  assert.ok(spawnRoom(0,0));
  assert.equal(inn.dorCue,'walk-to-spring');
  assert.equal(inn.guests.length,3);
}

// Existing level-three saves remain eligible, including when the spring is already built.
{
  let inn=finishedOpening(3);
  inn.hotSpringLevel=1;
  for(const g of [dodoring,bami])prepareReturn(inn,g);
  prepareReturn(inn,puru,hour);
  prepareReturn(inn,namuna,hour);
  delete inn.dorCue;delete inn.dorMaterialsGiven;
  inn.guestWorld.waiting.push({id:'dor',kind:'debut',misses:0},{id:'dodoring',kind:'room',misses:20});
  inn=game.load(JSON.stringify(inn));
  assert.ok(spawnRoom(0,0));
  assert.equal(inn.guests[0].characterId,'dodoring');
  inn=game.load(JSON.stringify(inn));
  assert.equal(inn.guestWorld.waiting.find(w=>w.id==='dor').misses,1);
  assert.ok(spawnRoom(0,0));
  assert.equal(inn.dorCue,'walk-to-spring');
}

// Level-four guests register on admission, and every one of them announces the first appearance.
for(const newcomer of [bosong,yeoul,beoseo]){
  let inn=finishedOpening(3);
  inn.guestWorld.merchantGuide='read';
  for(const guest of game.GUESTS.filter(g=>g!==newcomer))prepareReturn(inn,guest,hour);
  assert.equal(game.spawnGuest(),false);
  assert.ok(!inn.guestWorld.waiting.some(entry=>entry.id===newcomer.id));
  inn.inn=4;
  prepareReturn(inn,dodoring);
  assert.ok(spawnRoom(0,0));
  assert.ok(!inn.discovered.includes(newcomer.id));
  assert.equal(inn.guestWorld.waiting.find(entry=>entry.id===newcomer.id).misses,1);
  inn=game.load(JSON.stringify(inn));
  assert.equal(inn.seen[newcomer.name],undefined);
  assert.ok(game.spawnGuest());
  assert.equal(inn.seen[newcomer.name],1);
  assert.equal(inn.newGuestNotice,newcomer.id);
  assert.ok(inn.discovered.includes(newcomer.id));
}

// Yeoul joins the waiting list at construction completion, before any visit draw.
{
  let inn=finishedOpening(3);
  for(const guest of game.GUESTS.filter(g=>g!==yeoul))prepareReturn(inn,guest,hour);
  inn.dodoringLetter='read';
  inn.gold=50000;
  inn.nextGuest=1e12;
  assert.ok(game.upgradeInn());
  game.advance(inn.buildEnd-inn.t,true);
  const waiting=()=>inn.guestWorld.waiting.filter(entry=>entry.id===yeoul.id);
  assert.equal(inn.inn,4);
  assert.equal(waiting().length,1);
  assert.ok(!inn.discovered.includes(yeoul.id));
  inn.guestWorld.waiting=[]; // Existing level-four save from before auto-queueing.
  inn=game.load(JSON.stringify(inn));
  assert.equal(waiting().length,1);
  const entry={...waiting()[0]};
  inn=game.load(JSON.stringify(inn));
  assert.deepEqual(waiting(),[entry]);
}

// Namuna draws a facility on her first turn. The welcome reserves only her time and seat.
{
  const previousRoll=roll;
  function readyInn(level,spring=0){
    const inn=finishedOpening(level);
    inn.hotSpringLevel=spring;inn.dodoringLetter='read';inn.nextGuest=1e12;
    for(const g of [dodoring,bami,haeba,puru,dor])prepareReturn(inn,g,minute);
    if(spring)prepareReturn(inn,jinuk,8*hour);
    return inn;
  }
  let inn=readyInn(2);
  game.startGuestTrip(namuna);
  assert.ok(!game.spawnGuest());
  assert.ok(!inn.discovered.includes(namuna.id));
  delete inn.guestJournals.namuna;
  inn=game.load(JSON.stringify(inn));
  inn.inn=3;
  prepareReturn(inn,dodoring);
  roll=0;
  assert.ok(game.spawnGuest());
  assert.equal(inn.guests[0].characterId,'dodoring');
  const queue=inn.guestWorld.waiting.find(row=>row.id==='namuna');
  assert.deepEqual(queue,{id:'namuna',kind:'room',misses:1});
  queue.misses=20;
  inn=game.load(JSON.stringify(inn));
  assert.ok(game.spawnGuest());
  assert.equal(inn.newGuestNotice,'namuna');
  assert.equal(game.occupiedRooms(),2);
  assert.equal(inn.seen.나무나,1);
  assert.ok(game.unreadEntry(inn,'notes','namuna'));
  let stay=inn.guests.find(g=>g.characterId==='namuna');
  const other=inn.guests.find(g=>g.characterId==='dodoring'),before=other.left;
  assert.equal(stay.welcome,'ready');
  game.advance(minute,true);
  assert.equal(stay.left,stay.total);
  assert.equal(other.left,before-minute);
  inn=game.load(JSON.stringify(inn));
  stay=inn.guests.find(g=>g.characterId==='namuna');
  assert.equal(stay.welcome,'ready');
  assert.equal(inn.guestJournals.namuna.trip,null);
  game.acknowledgeGuestNotice();
  game.acknowledgeGuestNotice();
  const exit=[];
  game.advance(stay.total,false,exit);
  assert.equal(exit.filter(w=>w.stay.characterId==='namuna'&&!w.entering).length,1);
  assert.equal(inn.guestJournals.namuna.trip.pendingLoot.rank,'F');
  game.advance(inn.guestJournals.namuna.trip.leftMs,true);
  assert.ok(game.checkIn(namuna));
  assert.deepEqual([inn.newGuestNotice,inn.seen.나무나],['',2]);

  inn=readyInn(3,1);
  roll=.99;
  for(const g of [dodoring,bami]){
    prepareReturn(inn,g);
    assert.ok(game.checkIn(g));
  }
  prepareReturn(inn,haeba);
  assert.ok(game.checkIn(haeba,game.HOT_SPRING));
  assert.ok(!game.spawnGuest());
  assert.ok(!inn.discovered.includes('namuna'));
  inn=game.load(JSON.stringify(inn));
  assert.deepEqual(inn.guestWorld.waiting.find(r=>r.id==='namuna'),
    {id:'namuna',kind:'service',misses:0,awaitingSeat:true});
  const departing=inn.guests.find(g=>g.characterId==='haeba');
  const otherRooms=inn.guests.filter(g=>g.kind!=='service').map(g=>g.id);
  game.advance(departing.left,false);
  stay=inn.guests.find(g=>g.characterId==='namuna');
  assert.deepEqual([stay.kind,stay.service.id,stay.welcome],['service','hot-spring','ready']);
  assert.deepEqual(inn.guests.filter(g=>g.kind!=='service').map(g=>g.id),otherRooms);
  game.advance(65*minute,true);
  assert.equal(stay.left,stay.total);
  game.acknowledgeGuestNotice();
  const gold=inn.gold;
  game.advance(stay.left,false);
  assert.equal(inn.gold-gold,5*Math.ceil(stay.total/(10*minute)));
  assert.equal(inn.seen.나무나,1);
  assert.ok(inn.guestJournals.namuna.trip.leftMs>0);
  queuedRolls=[];roll=previousRoll;
}

// Jinuk joins the regular draw after completion. His first seat is always the spring.
{
  const savedRoll=roll;
  roll=.7;
  let inn=finishedOpening(3);
  inn.dodoringLetter='read';inn.nextGuest=1e12;
  for(const guest of [dodoring,bami,haeba,puru,dor,namuna])prepareReturn(inn,guest,8*hour);
  delete inn.guestJournals.jinuk; // Pre-Jinuk save.
  inn=game.load(JSON.stringify(inn));
  assert.equal(game.spawnGuest(),false);
  assert.ok(!inn.guestWorld.waiting.some(e=>e.id==='jinuk'));
  inn.hotSpringLevel=1;
  prepareReturn(inn,bami);
  assert.ok(game.checkIn(bami,game.HOT_SPRING));
  game.INN_SERVICES.push({id:'another-service',capacity:1,durationMs:minute});
  assert.equal(game.checkIn(jinuk,game.LODGING_SERVICE,true),false);
  assert.equal(game.spawnGuest(),false);
  assert.deepEqual(inn.guestWorld.waiting.find(e=>e.id==='jinuk'),{id:'jinuk',kind:'service',misses:0,awaitingSeat:true});
  game.advance(inn.guests[0].left,false);
  game.INN_SERVICES.pop();
  assert.equal(inn.newGuestNotice,'jinuk');
  assert.equal(game.occupiedRooms(),1);
  let stay=inn.guests.find(g=>g.characterId==='jinuk');
  assert.equal(stay.service.id,'hot-spring');
  assert.equal(stay.welcome,'ready');
  assert.deepEqual(inn.guestJournals.jinuk.known,[]);
  game.advance(minute,true);
  assert.equal(stay.left,stay.total);
  inn=game.load(JSON.stringify(inn));
  stay=inn.guests.find(g=>g.characterId==='jinuk');
  assert.deepEqual(inn.guestJournals.jinuk.known,[]);
  game.acknowledgeGuestNotice();
  assert.deepEqual(inn.guestJournals.jinuk.known,['service:hot-spring']);
  assert.equal(game.serviceMood(stay),'기쁨');
  game.acknowledgeGuestNotice();
  assert.equal(stay.extraRolls,1);
  game.advance(stay.left,false);
  assert.equal(inn.guestJournals.jinuk.trip.pendingLoot.rank,'F');
  inn.guestJournals.jinuk.trip.leftMs=0;
  assert.ok(game.checkIn(jinuk,game.LODGING_SERVICE));
  assert.equal(inn.newGuestNotice,'');
  assert.equal(inn.seen.지눅,2);
  roll=savedRoll;
}

// The inn limit is shared even when both the spring and the restaurant have empty seats.
{
  const previousRoll=roll;
  roll=.99;queuedRolls=[];
  let inn=finishedOpening(5);
  inn.dodoringLetter='read';inn.nextGuest=1e12;inn.guestWorld.merchantGuide='read';
  inn.hotSpringLevel=1;inn.restaurantBuilt=true;inn.restaurantLevel=1;assert.ok(game.storePreparedDish(inn,'slime-pudding',2));
  for(const guest of game.GUESTS.filter(g=>g!==jinuk))prepareReturn(inn,guest,8*hour);
  for(const guest of [dodoring,bami,haeba,puru]){
    prepareReturn(inn,guest);
    assert.ok(game.checkIn(guest));
  }
  inn.guests[0].left=1000;
  prepareReturn(inn,namuna);
  const restaurant=game.INN_SERVICES.find(service=>service.id==='restaurant');
  assert.equal(game.checkIn(namuna,restaurant),false);
  assert.deepEqual(inn.preparedDishes,{'slime-pudding':2});
  inn.guestJournals.namuna.trip.leftMs=8*hour;
  assert.equal(game.checkIn(jinuk,game.HOT_SPRING,true),false);
  assert.equal(game.spawnGuest(),false);
  assert.deepEqual(inn.guestWorld.waiting,[{id:jinuk.id,kind:'service',misses:0,awaitingSeat:true}]);
  inn=game.load(JSON.stringify(inn));
  assert.equal(game.occupiedRooms(),4);
  assert.ok(!inn.discovered.includes(jinuk.id));
  game.advance(1000,false);
  const bath=inn.guests.find(stay=>stay.characterId===jinuk.id);
  assert.deepEqual([game.occupiedRooms(),bath.kind,bath.service.id],[4,'service','hot-spring']);
  assert.equal(inn.guests.filter(stay=>stay.kind!=='service').length,3);
  game.acknowledgeGuestNotice();
  assert.equal(game.visitBill(bath).room,0);
  queuedRolls=[];roll=previousRoll;
}

// The first lodging draw reserves a real vacancy. A free service alone cannot start Puru's scene.
{
  let inn = finishedOpening(2);
  inn.nextGuest = Number.MAX_SAFE_INTEGER;
  for (const guest of [dodoring, bami]) {
    prepareReturn(inn, guest);
    assert.ok(game.checkIn(guest));
  }
  game.INN_SERVICES.push({id:'test-seat',capacity:1,durationMs:minute});
  assert.equal(game.spawnGuest(), false);
  game.INN_SERVICES.pop();
  assert.deepEqual(inn.guestWorld.waiting, [{id:'puru',kind:'room',misses:0,awaitingSeat:true}]);
  inn.guests[0].left = 475;
  inn.boardBuildEnd = inn.t + 750;
  const beforeVacancy = JSON.stringify(inn);
  inn = game.load(beforeVacancy);
  game.advance(14 * hour, true);
  assert.equal(inn.puruCue, 'seek-herbs');
  assert.equal(inn.boardBuildEnd - inn.t, 275);
  inn = game.load(beforeVacancy);
  const otherLeft = inn.guests[1].left;
  assert.equal(game.advance(minute, true).ms, 475);
  assert.equal(inn.puruCue, 'seek-herbs');
  assert.equal(inn.guests[0].left, otherLeft - 475);
  assert.equal(inn.boardBuildEnd - inn.t, 275);
  for (const cue of game.PURU_CUES) {
    inn.puruCue = cue.id;
    inn = game.load(JSON.stringify(inn));
    assert.equal(inn.puruCue, cue.id);
    assert.equal(game.advance(hour, true).ms, 0);
    assert.ok(!inn.discovered.includes(puru.id));
    assert.equal(inn.guestJournals.puru.trip, null);
  }
  game.finishGuestDebut('puru');
  game.finishGuestDebut('puru');
  inn = game.load(JSON.stringify(inn));
  const stay = inn.guests.find(g => g.characterId === puru.id);
  assert.ok(stay.total >= 30*minute && stay.total <= 90*minute);
  assert.equal(stay.roomRate, 6);
  assert.deepEqual([inn.puruCue, inn.newGuestNotice, inn.seen.푸루, game.occupiedRooms()], ['', 'puru', 1, 2]);
  assert.ok(inn.guestWorld.introduced.includes(puru.id) && inn.discovered.includes(puru.id));
  assert.equal(inn.guestJournals.puru.trip, null);
  assert.ok(!inn.guestWorld.waiting.some(entry => entry.id === puru.id));
  inn.newGuestNotice = '';
  game.advance(stay.left, true);
  assert.ok(inn.guestJournals.puru.trip);
  inn.guestJournals.puru.trip.leftMs = 0;
  assert.ok(spawnRoom(0, .99));
  assert.ok(inn.guests.some(guest => guest.characterId === puru.id));
  assert.equal(inn.seen.푸루, 2);
  assert.equal(inn.puruCue, '');
}

// A new lodger's 20th loss survives reload and wins the next eligible draw.
{
  let inn = finishedOpening(2);
  prepareReturn(inn, dodoring);
  prepareReturn(inn, bami);
  inn.guestWorld.waiting.push({id:'puru',kind:'room',misses:19});
  assert.ok(spawnRoom(0, 0));
  assert.equal(inn.guests[0].characterId, 'dodoring');
  inn = game.load(JSON.stringify(inn));
  assert.equal(inn.guestWorld.waiting.find(entry => entry.id === puru.id).misses, 20);
  assert.ok(spawnRoom(0, 0)); // Bami would win this roll without Puru's priority.
  assert.equal(inn.puruCue, 'seek-herbs');
}

// A full inn makes no draw, even when the next arrival is due.
const single = finishedOpening();
firstRoom(dodoring);
firstRoom(dodoring);
assert.deepEqual(single.guestWorld.introduced, ['dodoring']);
const before = draws;
single.nextGuest = 0;
game.advance(5000, false);
assert.equal(game.spawnGuest(), false);
assert.equal(draws, before);
assert.equal(single.guests.length, 1);
const stay = single.guests[0];
assert.equal(stay.total, firstStayMs);
assert.equal(stay.total - stay.left, 5000);
assert.equal(single.seen[dodoring.name], 1);

// Earlier saves keep the time already spent in the tutorial room.
const legacy = { ...stay, total: 18000, left: 13000, pay: 0 };
delete legacy.roomRate;
delete legacy.characterId;
delete legacy.extraRolls;
delete legacy.wantsService;
const oldSave = { ...single, guests: [legacy, stay] };
oldSave.guestWorld = { ...single.guestWorld };
delete oldSave.guestWorld.introduced;
delete oldSave.guestLevels;
delete oldSave.affinity;
delete oldSave.evolution;
delete oldSave.dodoringLetter;
const saved = game.load(JSON.stringify(oldSave));
assert.deepEqual(saved.guestWorld.introduced, ['dodoring']);
assert.equal(saved.guests.length, 1);
assert.equal(saved.guests[0].total, firstStayMs);
assert.equal(saved.guests[0].left, firstStayMs - 5000);
assert.deepEqual(saved.guestLevels, initialGuestStats);
assert.deepEqual(saved.affinity, initialGuestStats);
assert.deepEqual(saved.evolution, initialGuestStats);
saved.nextGuest = saved.t + saved.guests[0].left + 1000;
game.advance(saved.guests[0].left, true);
assert.equal(saved.guests.length, 0);
assert.equal(saved.stats.guests, 1);
assert.equal(saved.gold, 500); // This legacy booking had a flat fee of zero.
assert.equal(saved.dodoringLetter, 'unread');
assert.equal(saved.food, 20);
saved.nextGuest = saved.t;
roll = 0;
game.advance(1000, false);
assert.equal(saved.guests.length, 0);
assert.ok(saved.guestJournals.dodoring.trip.leftMs > 0);
assert.equal(saved.affinity.dodoring, 1);

// An in-progress one-hour tutorial booking uses the new checkout time after reload.
for (const [elapsed, remaining] of [[7 * minute, 3 * minute], [10 * minute, 0], [25 * minute, 0]]) {
  const previous = { ...single, guests: [{ ...stay, total: hour, left: hour - elapsed }] };
  const resumed = game.load(JSON.stringify(previous));
  assert.deepEqual([resumed.guests[0].total, resumed.guests[0].left], [firstStayMs, remaining]);
  game.advance(Math.max(1, remaining), true);
  assert.deepEqual([resumed.guests.length, resumed.gold, resumed.dodoringLetter], [0, 500, 'unread']);
}

// First checkout delivers the investment once. The timer and the unread letter both survive reloads.
let tutorial = finishedOpening();
tutorial.nextGuest = Number.MAX_SAFE_INTEGER;
firstRoom(dodoring);
game.advance(firstStayMs - 1, true);
assert.deepEqual([tutorial.gold, tutorial.dodoringLetter, tutorial.guests[0].left], [0, 'staying', 1]);
tutorial = game.load(JSON.stringify(tutorial));
const checkoutWalks = [];
const checkout = game.advance(1, false, checkoutWalks);
assert.deepEqual([checkout.visits, checkout.guests], [0, 1]);
assert.deepEqual(checkoutWalks.map(w => [w.stay.characterId, w.entering]), [['dodoring', false]]);
assert.deepEqual([tutorial.gold, tutorial.stats.earned, tutorial.stats.guests, tutorial.dodoringLetter], [500, 0, 1, 'unread']);
tutorial = game.load(JSON.stringify(tutorial));
assert.deepEqual([tutorial.gold, tutorial.dodoringLetter], [500, 'unread']);
prepareReturn(tutorial, dodoring);
assert.ok(game.checkIn(dodoring));
const revisit = tutorial.guests[0].total;
assert.ok(revisit >= 30 * minute && revisit <= hour);
game.advance(revisit, true);
assert.equal(tutorial.gold, 500 + Math.ceil(revisit / (10 * minute)) * 5);

// Migrate an overdue first booking and a pre-letter save whose first guest already left.
const overdue = { ...single, guests: [{ ...stay, total: 6 * hour, left: 4 * hour, serviceFees: 17 }] };
delete overdue.dodoringLetter;
let migratedLetter = game.load(JSON.stringify(overdue));
assert.equal(migratedLetter.guests[0].left, 0);
migratedLetter = game.load(JSON.stringify(migratedLetter));
game.advance(1, true);
assert.deepEqual([migratedLetter.gold, migratedLetter.dodoringLetter], [500, 'unread']);
const alreadyLeft = { ...overdue, guests: [], gold: 73 }; // Preserve previously earned money.
migratedLetter = game.load(JSON.stringify(alreadyLeft));
assert.deepEqual([migratedLetter.gold, migratedLetter.dodoringLetter], [573, 'unread']);
migratedLetter.dodoringLetter = 'read';
assert.equal(game.load(JSON.stringify(migratedLetter)).gold, 573);

// Resume either tap after folding the letter. Starting construction spends the reward once.
const foldedLetter = { ...tutorial, gold: 500, dodoringLetter: 'read' };
delete foldedLetter.upgradeGuide;
for (const step of [undefined, 'inn', 'upgrade']) {
  const guided = game.load(JSON.stringify({ ...foldedLetter, upgradeGuide: step }));
  assert.equal(guided.upgradeGuide, step === 'upgrade' ? 'upgrade' : 'inn');
  assert.equal(game.upgradeInn(), true);
  assert.deepEqual([guided.gold, guided.buildEnd - guided.t, guided.upgradeGuide], [0, minute, '']);
  assert.equal(game.upgradeInn(), false);
  assert.equal(game.load(JSON.stringify(guided)).upgradeGuide, '');
}
for (const overrides of [{ dodoringLetter: 'unread' }, { gold: 499 }, { buildEnd: foldedLetter.t + 1000 }, { inn: 2 }]) {
  const bypass = game.load(JSON.stringify({ ...foldedLetter, upgradeGuide: 'upgrade', ...overrides }));
  assert.equal(bypass.upgradeGuide, '');
}

// A twelve-hour booking from a previous save keeps its deadline, even beyond the 8-hour simulation limit.
let long = finishedOpening();
long.nextGuest = Number.MAX_SAFE_INTEGER;
roll = .999999;
long.dodoringLetter = 'read';
prepareReturn(long, dodoring);
assert.equal(game.checkIn(dodoring), true);
long.guests[0].total = long.guests[0].left = 12 * hour;
long = game.load(JSON.stringify(long));
assert.equal(long.guests[0].total, 12 * hour);
game.advance(10 * hour, true);
assert.equal(long.t, 8 * hour);
assert.equal(long.guests[0].left, 2 * hour);
game.advance(2 * hour - 1, true);
assert.equal(long.guests.length, 1);
game.advance(1, true);
assert.equal(long.guests.length, 0);
assert.equal(long.stats.guests, 1);
assert.equal(long.gold, 360);

// Follow both F guests from the level-two meeting with no extra services at the inn.
const configuredServices = game.INN_SERVICES.splice(0);
roll = .99; // Previously both returning guests would choose a service and wait forever.
const roomsOnly = finishedOpening();
firstRoom(dodoring);
game.advance(firstStayMs, true);
roomsOnly.dodoringLetter = 'read';
assert.ok(game.upgradeInn());
game.advance(minute, true);
game.finishGuestDebut('bami');
const afterMeeting = JSON.stringify(roomsOnly);
const firstReturn = Math.min(...[dodoring, bami].map(guest => roomsOnly.guestJournals[guest.id].trip.leftMs));
game.advance(firstReturn - 1, true);
assert.equal(game.occupiedRooms(), 0);
const returnWalks = [];
game.advance(20000, false, returnWalks);
assert.deepEqual(roomsOnly.guests.map(g => g.characterId), [dodoring.id]);
assert.ok(roomsOnly.guestJournals.bami.trip.leftMs > 0);
game.advance(minute, false, returnWalks);
assert.deepEqual(returnWalks.map(w => [w.stay.characterId, w.entering]), [[dodoring.id, true], [bami.id, true]]);
assert.equal(game.occupiedRooms(), 2);
assert.deepEqual(roomsOnly.guestWorld.waiting, []);

// An existing save can already have both visitors in the impossible service queue.
const oldQueue = game.load(afterMeeting);
oldQueue.nextGuest = Number.MAX_SAFE_INTEGER;
game.advance(hour, true);
const queueOrder = [bami.id, dodoring.id];
oldQueue.guestWorld.waiting = queueOrder.map(id => ({id, kind:'service'}));
const recovered = game.load(JSON.stringify(oldQueue));
game.advance(1000, false);
assert.deepEqual(recovered.guests.map(g => g.characterId), queueOrder);
assert.equal(game.occupiedRooms(), 2);
assert.deepEqual(recovered.guestWorld.waiting, []);
const reopened = game.load(JSON.stringify(recovered));
game.advance(1000, true);
for (const id of queueOrder) {
  const completed = oldQueue.guestJournals[id], returned = reopened.guestJournals[id];
  assert.deepEqual(returned.recent.map(trip => trip.name), [completed.trip.name]);
  assert.equal(returned.xp, completed.xp);
  assert.deepEqual(returned.items, completed.items);
}
game.INN_SERVICES.push(...configuredServices);

// Both F guests have the same weight once their individual events and journeys are complete.
for (const [value, expected] of [[0, dodoring], [0.4999, dodoring], [0.5, bami], [0.9999, bami]]) {
  roll = value;
  const one = finishedOpening();
  prepareReturn(one, dodoring);
  prepareReturn(one, bami);
  assert.equal(spawnRoom(), true);
  assert.equal(one.guests[0].characterId, expected.id);
  assert.equal(game.checkIn(bami), false);
  assert.equal(one.guestJournals[expected.id].trip, null);
}

// At level 2 a vacancy beside Dodoring is available to Bami. Reload and revisit keep one guide entry.
const pair = finishedOpening(2);
firstRoom(dodoring);
prepareReturn(pair, bami);
pair.newGuestNotice = 'bami'; // This two-guest scenario precedes dismissal of Bami's notice.
assert.equal(spawnRoom(), true);
assert.deepEqual(pair.guests.map(g => g.characterId), ['dodoring', 'bami']);
const beforeFull = draws;
assert.equal(game.spawnGuest(), false);
assert.equal(draws, beforeFull);
pair.nextGuest = Number.MAX_SAFE_INTEGER;
game.advance(minute, false);
pair.affinity.bami = 5;
const beforeStars = game.load(JSON.stringify({ ...pair, evolution: undefined }));
assert.equal(beforeStars.affinity.bami, 5);
assert.deepEqual(beforeStars.evolution, initialGuestStats);
pair.evolution.dodoring = 3;
pair.evolution.bami = 2;
pair.guestLevels.bami = 12;
const restored = game.load(JSON.stringify(pair));
assert.deepEqual(restored.discovered, ['dodoring', 'bami']);
assert.deepEqual(restored.guestLevels, { ...initialGuestStats, bami: 12 });
assert.deepEqual(restored.affinity, { ...initialGuestStats, bami: 5 });
assert.deepEqual(restored.evolution, { ...initialGuestStats, dodoring: 3, bami: 2 });
assert.deepEqual(restored.guests, pair.guests);
assert.equal(restored.guests[1].total - restored.guests[1].left, minute);
game.advance(Math.max(...restored.guests.map(g => g.left)), true);
assert.equal(restored.guests.length, 0);
assert.equal(game.checkIn(bami), false);
prepareReturn(restored, bami);
assert.equal(game.checkIn(bami), true);
assert.equal(restored.seen[bami.name], 2);
// Dodoring left first and finished a one-hour advanced adventure during Bami's stay.
assert.equal(restored.guestJournals.dodoring.xp, 30);
assert.deepEqual(restored.guestLevels, { ...initialGuestStats, bami: 12 });
assert.deepEqual(restored.discovered, ['dodoring', 'bami']);
assert.equal(restored.affinity.bami, 5);
assert.equal(restored.evolution.bami, 2);

const outsideRange = game.load(JSON.stringify({
  ...pair, guestLevels: { dodoring: 0, bami: 12.5 },
  affinity: { dodoring: -1, bami: 8 }, evolution: { dodoring: 7, bami: 0 }
}));
assert.deepEqual(outsideRange.guestLevels, { ...initialGuestStats, bami: 12 });
assert.deepEqual(outsideRange.affinity, { ...initialGuestStats, bami: 5 });
assert.deepEqual(outsideRange.evolution, { ...initialGuestStats, dodoring: 3 });

const other = { id: 'test-guest', name: '테스트 손님', adventureRank: 'F',
  lodging: { ...dodoring.lodging, level: 2, weight: 3 } };
game.GUESTS.push(other, { ...other, id: 'disabled', lodging: { ...other.lodging, weight: 0 } });
const expandedRoster = game.load(JSON.stringify(pair));
assert.equal(expandedRoster.guestLevels[other.id], 1);
assert.equal(expandedRoster.guestLevels.bami, 12);
const common = game.activitiesFor(other.id);
for(const guest of [jinuk,chamusae,solpangu,eunaeng,mogu,todok,miyo]){
  const rows=game.activitiesFor(guest.id);
  assert.deepEqual(rows.slice(0,common.length),common);
  assert.equal(rows.length,common.length+(guest===eunaeng?4:3));
  assert.equal(new Set(rows).size,rows.length);
}
{
  const plain=game.activitiesFor(eunaeng.id);
  const stay={characterId:eunaeng.id,seed:plain.indexOf('지도 접다가 헤매는 중')};
  expandedRoster.guests.push({characterId:solpangu.id});
  assert.equal(game.stayActivityAt(stay,0),'솔팡우와 순찰길 짚는 중');
  assert.equal(game.stayActivityAt(stay,5*minute),plain[stay.seed+1]);
  expandedRoster.guests.pop();
  assert.equal(game.stayActivityAt(stay,0),plain[stay.seed]);
}
{
  const alone=game.activitiesFor(bosong.id);
  assert.deepEqual(alone,[...common,'단추로 웃는 얼굴 만드는 중','천 조각으로 만든 콧수염을 대 보는 중']);
  const stay={characterId:bosong.id,seed:alone.indexOf('망토에 단추 다는 중')};
  expandedRoster.guests.push({characterId:jinuk.id});
  const ring='실로 지눅 손가락에 맞을 반지 만드는 중';
  assert.deepEqual(game.activitiesFor(bosong.id),alone.map(text=>text==='망토에 단추 다는 중'?ring:text));
  assert.equal(game.stayActivityAt(stay,5*minute-1),ring);
  assert.equal(game.stayActivityAt(stay,5*minute),alone[stay.seed+1]);
  expandedRoster.guests.pop();
  assert.equal(game.stayActivityAt(stay,5*minute-1),'망토에 단추 다는 중');
}
assert.deepEqual(game.activitiesFor(bami.id).filter(line => !common.includes(line)), [
  '렌치 닦는 중', '나사 조이는 중', '부품 정리 중'
]);
const dodoringActivities = game.activitiesFor(dodoring.id);
assert.deepEqual(dodoringActivities.filter(line => !common.includes(line)), [
  '기사 제목 고민 중', '수첩에 소문 적는 중', '귀에 꽂은 연필 찾는 중', '명함 모서리 펴는 중', '인터뷰 질문 고르는 중'
]);
assert.deepEqual(game.activitiesFor(haeba.id), [
  ...common, '씨앗 봉투에 이름 적는 중', '물뿌리개 닦는 중', '오늘 주운 씨앗을 분류하는 중'
]);
assert.deepEqual(game.activitiesFor(puru.id), [
  ...common, '뿌리에 묻은 흙을 터는 중', '약초 다발을 묶는 중', '잎을 비벼 향을 맡는 중', '수첩에 잎맥을 그리는 중'
]);
assert.deepEqual(game.activitiesFor(dor.id), [
  ...common, '장갑에 낀 돌가루를 터는 중', '끌 끝을 다듬는 중', '디딤돌을 몇 개 놓을지 세는 중'
]);
assert.deepEqual(game.activitiesFor(namuna.id), [
  ...common, '단골에게 줄 찻잎 고르는 중', '안부 쪽지에 작은 잎사귀 그리는 중', '찻잔 손잡이에 목도리 둘러 주는 중'
]);
for (const guest of [dodoring, bami, haeba, puru, dor, namuna]) {
  const activities = game.activitiesFor(guest.id);
  const stay = { characterId: guest.id, seed: activities.length - 1 };
  for (const elapsed of [0, 5000, 5 * minute - 1]) {
    assert.equal(game.stayActivityAt(stay, elapsed), activities[stay.seed]);
  }
  assert.equal(game.stayActivityAt(stay, 5 * minute), activities[0]);
  assert.equal(game.stayActivityAt(stay, 10 * minute - 1), activities[0]);
  assert.equal(game.stayActivityAt(stay, 10 * minute), activities[1]);
}
roll = 0.99;
const locked = finishedOpening();
prepareReturn(locked, dodoring);
locked.discovered.length = 0;
assert.equal(game.checkIn(dodoring), false);
assert.equal(game.checkIn(other), false);
locked.discovered.push(dodoring.id);
assert.equal(game.checkIn(dodoring), true);
assert.equal(locked.guests[0].characterId, dodoring.id);
assert.equal(locked.guests[0].seed, dodoringActivities.length - 1);

// Weights 1 and 3 split the draw at 0.25. An occupied character is excluded.
for (const [value, expected] of [[0, dodoring], [0.2499, dodoring], [0.25, other], [0.9999, other]]) {
  roll = value;
  const two = finishedOpening(3);
  firstRoom(bami);
  prepareReturn(two, puru, minute);
  prepareReturn(two, dor, minute);
  prepareReturn(two, namuna, minute);
  prepareReturn(two, dodoring);
  prepareReturn(two, other);
  assert.equal(spawnRoom(), true);
  assert.equal(two.guests[1].characterId, expected.id);
  assert.equal(spawnRoom(), true);
  assert.deepEqual(new Set(two.guests.map(g => g.characterId)), new Set([bami.id, dodoring.id, other.id]));
  assert.equal(game.spawnGuest(), false);
}

// An extra F guest must not change a rank's probability. An empty rank takes no weight.
other.adventureRank = 'test-rank';
game.GUEST_VISIT_RANK_WEIGHTS[other.adventureRank] = 3;
for (const [rankRoll, guestRoll, expected] of [[.249999, 0, dodoring], [.249999, .5, bami], [.25, 0, other]]) {
  const state = finishedOpening(2);
  prepareReturn(state, puru, minute);
  for (const guest of [dodoring, bami, other]) prepareReturn(state, guest);
  assert.equal(spawnRoom(rankRoll, guestRoll), true);
  assert.equal(state.guests[0].characterId, expected.id);
}
const onlyF = finishedOpening(2);
prepareReturn(onlyF, puru, minute);
prepareReturn(onlyF, dodoring);
prepareReturn(onlyF, other, 1);
roll = .999;
assert.equal(spawnRoom(), true);
assert.equal(onlyF.guests[0].characterId, dodoring.id);
delete game.GUEST_VISIT_RANK_WEIGHTS[other.adventureRank];
console.log('개발판 손님 방문 검사 통과');

game.GUESTS.splice(game.GUESTS.indexOf(other));
for (const guest of [dodoring, bami]) {
  assert.equal(guest.adventureRank, 'F');
  guest.likes = [];
  guest.dislikes = [];
}
// Check the real destinations before substituting the test catalogues below.
const supplyDelivery=game.GUEST_ADVENTURES.find(r=>r.id==='deliver-adventurer-supplies');
const newDestinations = {
  레어: [
    ['모험가들의 생필품 배달', ['가죽', '나뭇가지', '돌', 100]],
    ['입구에 있는 강아지 돌봐주기', ['뼈다귀', '돌', 100]],
    ['모험을 마친 파티 사진찍어주기', ['가죽', 150]],
    ['영웅들의 이야기를 들어주기', [200]]
  ],
  고급: [
    ['길 구멍 메우기', ['돌', '나뭇가지', '자갈돌', '나뭇잎', '밧줄', 200]],
    ['입구로 오는 늑대 쫓아내기', ['가죽', '뼈다귀', '나뭇가지', 200]],
    ['현장체험학습 온 아이들 가이드하기', [300, '나뭇가지', '돌', '밧줄']],
    ['몬스터 시체 치우기', ['가죽', '뼈다귀', '나뭇잎', '나뭇가지', '밧줄', 300]]
  ]
};
for (const [rarity, places] of Object.entries(newDestinations)) {
  const gradeRoll = rarity === '레어' ? .90 : .99;
  assert.equal(game.GUEST_ADVENTURES.filter(p => p.rank === 'F' && p.rarity === rarity).length, places.length);
  for (const [index, [name, drops]] of places.entries()) {
    for (const edge of [.000001, .999999]) {
      const trip = depart(bami, [gradeRoll, (index + edge) / places.length, 0]);
      assert.equal(trip.placeName, name);
      const table = trip.pendingLoot.table;
      assert.deepEqual(Object.keys(table), ['일반']);
      assert.deepEqual(table.일반.map(item => item.id === 'gold' ? item.amount : item.name), drops);
      assert.ok(table.일반.every(item => item.weight === 1));
    }
  }
}
for (const [rarity, gradeRoll, name, rewardRolls, expected] of [
  ['일반', 0, '숲길 청소', [.99, 0, .99], '나뭇가지, 30골드를 획득했다.'],
  ['일반', 0, '모험가 배웅하기', [0, .5], '50골드를 획득했다.'],
  ['희귀', .68, '지친 모험가 물과 음식 사다주기', [.99, .5], '100골드를 획득했다.'],
  ['희귀', .68, '새로 온 모험가 길 안내하기', [0, .5], '100골드를 획득했다.'],
  ['레어', .90, '영웅들의 이야기를 들어주기', [.99, .5], '200골드를 획득했다.'],
  ['레어', .90, '모험을 마친 파티 사진찍어주기', [.99, .99, .99, .99], '가죽 2개, 150골드를 획득했다.'],
  ['레어', .90, '입구에 있는 강아지 돌봐주기', [.99, 0, 0, .99], '뼈다귀 2개, 100골드를 획득했다.'],
  ['고급', .99, '길 구멍 메우기', [.99, .4, .4, .72, .99], '자갈돌 2개, 밧줄, 200골드를 획득했다.'],
  ['고급', .99, '현장체험학습 온 아이들 가이드하기', [.99, 0, 0, .5, .99], '나뭇가지, 돌, 밧줄, 300골드를 획득했다.']
]) {
  const places = game.GUEST_ADVENTURES.filter(route => route.rank === 'F' && route.rarity === rarity);
  const index = places.findIndex(route => route.placeName === name);
  assert.notEqual(index, -1, name);
  const state = quietInn();
  const trip = depart(dodoring, [gradeRoll, (index + .5) / places.length, 0], state);
  assert.equal(trip.placeName, name);
  queuedRolls = rewardRolls.slice();
  game.advance(trip.durationMs, true);
  assert.deepEqual(queuedRolls, [], name);
  assert.deepEqual(state.guestLevels, initialGuestStats);
  assert.equal(game.checkIn(dodoring), true);
  const [record] = state.guestJournals.dodoring.recent;
  const title = name + '(' + rarity + ')';
  assert.equal(game.formatTripReport(record), title + ' - ' + expected);
  assert.deepEqual(game.formatTripReport(record, undefined, (place, result) => [place, result]), [title, expected]);
}

// A saved guest waiting for a retired grade can set off as soon as the next visit check runs.
for (const rarity of ['영웅', '전설', '유니크', '레전드']) {
  const waiting = quietInn();
  prepareReturn(waiting, dodoring);
  Object.assign(waiting.guestJournals.dodoring, { trip: null, departureRarity: rarity });
  waiting.nextGuest = waiting.t + 1000;
  const loaded = game.load(JSON.stringify(waiting));
  queuedRolls = [.99, 0, 0];
  game.advance(1000, false);
  assert.equal(loaded.guestJournals.dodoring.trip.rarity, '고급');
  assert.equal(loaded.guestJournals.dodoring.departureRarity, undefined);
}

// Older saves already hold lifetime XP for each guest. It carries between levels and reloads.
const veteran = finishedOpening();
veteran.guestGrowthSeed=12345;
veteran.guestJournals.bami.xp = 200;
for (const [xp, level] of [[149, 1], [150, 2], [304, 2], [305, 3], [9554, 39], [9555, 40],
  [13229,49], [13230,50], [13636,50], [13637,51], [68144,99], [68145,100],
  [235720,154], [235721,155], [426682,199], [426683,200], [500000,200]]) {
  veteran.guestJournals.dodoring.xp = xp;
  const loaded = game.load(JSON.stringify(veteran));
  assert.deepEqual(loaded.guestLevels, { ...initialGuestStats, dodoring: level, bami: 2 });
  assert.equal(loaded.evolution.dodoring, 1); // Reloading cannot start Dodoring’s return scene.
  assert.equal(loaded.guestJournals.dodoring.xp, xp);
  assert.deepEqual(game.load(JSON.stringify(loaded)).guestLevels, loaded.guestLevels);
}
veteran.guestLevels.bami = 205;
assert.equal(game.load(JSON.stringify(veteran)).guestLevels.bami, 200);

// E·D등급은 이전 저장의 누적 경험치와 돌아올 때 받은 경험치에 같은 성장표를 쓴다.
for(const guest of [solpangu,soongi,chamusae,mogu,miyo,deokcheol,dulian,hamtori,jweri]){
  const s=finishedOpening(Math.max(5,guest.lodging.level));
  prepareReturn(s,guest,8*hour);prepareReturn(s,dodoring,8*hour);prepareReturn(s,bami,8*hour);
  s.guestWorld.merchantGuide='read';
  const isD=guest.adventureRank==='D';
  const thresholds=isD
    ? [[749,1],[750,2],[1524,2],[1525,3],[2324,3],[2325,4],[66149,49],[66150,50]]
    : [[419,1],[420,2],[853,2],[854,3],[1301,3],[1302,4],[37043,49],[37044,50]];
  for(const [xp,lv] of thresholds){
    s.guestJournals[guest.id].xp=xp;
    const loaded=game.load(JSON.stringify(s));
    assert.equal(loaded.guestLevels[guest.id],lv,guest.name+' '+xp);
    assert.equal(loaded.guestJournals[guest.id].xp,xp);
    assert.equal(game.load(JSON.stringify(loaded)).guestLevels[guest.id],lv);
  }
  const journal=s.guestJournals[guest.id];
  journal.xp=isD?725:400;journal.trip.leftMs=1000;journal.trip.xp=isD?250:200;
  const loaded=game.load(JSON.stringify(s));
  game.advance(1000,true);
  assert.equal(loaded.guestLevels[guest.id],2);
  assert.equal(loaded.guestJournals[guest.id].xp,isD?750:420);
}
// Loading restores only earned stars. Check both thresholds without simulating a visit.
function assertEvolutionGate(inn,guest,expected){
  const saved=JSON.stringify(inn),loaded=game.load(saved);
  assert.equal(loaded.evolution[guest.id],1);
  assert.deepEqual(loaded.starlightNotices,[]);
  for(const stage of [1,2]){
    loaded.evolution[guest.id]=stage;
    assert.equal(game.nextVisitEvolution(loaded,guest),expected>stage?stage+1:undefined,guest.name+' '+stage);
  }
}
// V3 이관은 누적 경험치로 레벨을 다시 구하고, 부족한 별과 그 장면만 회수한다.
{
  const old=finishedOpening(7);
  delete old.guestGrowthSeed;
  old.playerId='00003039'+'f'.repeat(24);
  old.guestWorld.merchantGuide='read';
  old.dodoringLetter='read';
  old.dodoringEvolutionCue='3-editor';
  for(const g of game.GUESTS){
    prepareReturn(old,g);
    old.guestLevels[g.id]=100;
    old.evolution[g.id]=3;
    old.affinity[g.id]=5;
    old.guestJournals[g.id].xp=22080;
    old.guestJournals[g.id].known=['affinity:2','affinity:3','affinity:4','affinity:5'];
    old.starlightNotices.push({guestId:g.id,target:3});
  }
  old.evolution.dodoring=2;
  old.guestJournals.chamusae.xp=37044;
  old.guestJournals.soongi.xp=641872;
  old.guestJournals.jweri.xp=641872;
  old.evolution.jweri=1; // No free promotion when the save loads.
  old.starlightNotices.push({guestId:'chamusae',target:2});
  const raw=JSON.stringify(old);
  let s=game.load(raw);
  assert.equal(s.guestGrowthSeed,12345);
  assert.equal(s.dodoringEvolutionCue,'');
  assert.deepEqual(s.starlightNotices,[{guestId:'soongi',target:3},{guestId:'chamusae',target:2}]);
  assert.deepEqual([s.guestLevels.dodoring,s.evolution.dodoring,s.guestLevels.bami,s.evolution.bami],[65,2,65,1]);
  assert.deepEqual([s.evolution.chamusae,s.evolution.soongi,s.evolution.jweri],[2,3,1]);
  assert.deepEqual(s.affinity,old.affinity);
  for(const g of game.GUESTS){
    const {id}=g,table=game.guestLevelTotals(s,g);
    assert.equal(s.guestJournals[id].xp,old.guestJournals[id].xp);
    assert.equal(s.guestLevels[id],table.findLastIndex(x=>x<=s.guestJournals[id].xp));
    assert.ok(table.slice(2).every((x,i)=>x>table[i+1]));
    assert.ok([19,50,65,80,95,110].includes(game.secondStarLevel(s,id)));
  }
  assert.equal(game.secondStarLevel(s,'chamusae'),50);
  assert.equal(game.secondStarLevel(s,'bami'),80);
  assert.deepEqual(game.load(raw).guestLevels,s.guestLevels);
  const next=game.load(JSON.stringify(s));
  assert.deepEqual(next.evolution,s.evolution);
  assert.deepEqual(next.guestLevels,s.guestLevels);
  assert.equal(next.guestGrowthSeed,12345);
  next.starlightNotices=[];
  next.guestJournals.bami.xp=35613;
  game.updateGuestGrowth(next,bami);
  assert.ok(game.checkIn(bami));
  assert.deepEqual(next.starlightNotices,[{guestId:'bami',target:2}]);
  next.guestJournals.dodoring.xp=235721;
  game.updateGuestGrowth(next,dodoring);
  assert.ok(game.checkIn(dodoring));
  assert.equal(next.dodoringEvolutionCue,'3-approach');
}
// 첫 정산, 소수 이월, 같은 시각·역행, 시간 상한과 재접속을 함께 확인한다.
for(const [g,rate] of [[bami,30],[chamusae,49],[hamtori,70]]){
  let s=finishedOpening(7);
  const now=1800000000000;
  const credit=(ms,xp=159)=>{
    const trip={xp};
    game.creditGuestGrowth(s.guestJournals[g.id],g,trip,now+ms);
    return trip.xp;
  };
  assert.equal(credit(0),15);
  assert.equal(credit(hour/2,0),0);
  assert.equal(credit(hour/2),15+Math.floor(rate/2));
  s=game.load(JSON.stringify(s));
  assert.equal(credit(hour),15+Math.ceil(rate/2));
  assert.equal(credit(hour),15);
  assert.equal(credit(50*hour),15+24*rate);
  assert.equal(credit(48*hour),15);
  assert.equal(credit(50*hour),15);
  assert.equal(s.guestJournals[g.id].xp,7*15+25*rate);
}
for(const guest of game.GUESTS.filter(g=>g.id!=='dodoring')){
  const s=finishedOpening(7);
  const costs=game.guestLevelTotals(s,guest);
  const second=costs[game.secondStarLevel(s,guest.id)];
  for(const [xp,hearts,stars] of [[second-1,5,1],[second,1,2],[costs[155]-1,5,2],[costs[155],1,3]]){
    s.guestJournals[guest.id].xp=xp;
    s.affinity[guest.id]=hearts;
    assertEvolutionGate(s,guest,stars);
  }
}

// Every ordinary guest evolves on admission, including guests without separate art.
for(const guest of game.GUESTS.filter(g=>g.id!=='dodoring')){
  for(const service of [game.LODGING_SERVICE, game.HOT_SPRING]){
    let s=finishedOpening(8);
    s.dodoringLetter='read';
    s.hotSpringLevel=1;
    s.guestWorld.merchantGuide='read';
    for(const other of game.GUESTS)prepareReturn(s,other,hour);
    s.seen[guest.name]=75;
    s.affinity[guest.id]=4;
    s.guestJournals[guest.id].xp=game.guestLevelTotals(s,guest)[155];
    s.guestJournals[guest.id].known.push("affinity:2","affinity:3","affinity:4");
    game.updateGuestGrowth(s,guest);
    assert.equal(s.evolution[guest.id],1);
    assert.equal(game.checkIn(guest,service),false);
    assert.deepEqual(s.starlightNotices,[]);
    const expected=[];
    for(const stage of [2,3,3]){
      prepareReturn(s,guest);
      const walks=[],before=s.evolution[guest.id];
      assert.equal(game.checkIn(guest,service,false,walks),true,guest.name+' '+service.id);
      assert.equal(s.evolution[guest.id],stage);
      if(before!==stage){
        expected.push({guestId:guest.id,target:stage});
        assert.equal(walks[0].arrivalStage,before);
      }
      assert.deepEqual(s.starlightNotices,expected);
      assert.equal(game.checkIn(guest,service),false);
      s.guests=[];
    }
    s.starlightNotices.push(null,expected[0],{guestId:'dodoring',target:2},{guestId:'unknown',target:2},{guestId:guest.id,target:4});
    s=game.load(JSON.stringify(s));
    assert.deepEqual(s.starlightNotices,expected);
    s.starlightNotices=[];
    assert.deepEqual(game.load(JSON.stringify(s)).starlightNotices,[]);
  }
}

// A return with authored dialogue takes priority over the common scene.
{
  const s=finishedOpening(7);
  prepareReturn(s,eunaeng);
  s.seen[eunaeng.name]=31;
  s.affinity.eunaeng=2;
  s.guestLevels.eunaeng=game.secondStarLevel(s,'eunaeng');
  assert.ok(game.checkIn(eunaeng));
  assert.equal(s.evolution.eunaeng,2);
  assert.ok(s.affinityNotices.some(n=>n.guestId===eunaeng.id&&n.eventOnly));
  assert.deepEqual(s.starlightNotices,[]);
}
// A full facility does not spend an eligible visit or advance the star.
{
  const s=finishedOpening(7);
  s.hotSpringLevel=1;
  prepareReturn(s,bami);
  prepareReturn(s,haeba);
  s.guestLevels.bami=game.secondStarLevel(s,'bami');
  s.affinity.bami=2;
  assert.ok(game.checkIn(haeba,game.HOT_SPRING));
  assert.equal(game.checkIn(bami,game.HOT_SPRING),false);
  assert.equal(s.evolution.bami,1);
  assert.deepEqual(s.starlightNotices,[]);
  assert.ok(game.checkIn(bami));
  assert.deepEqual(s.starlightNotices,[{guestId:'bami',target:2}]);
}

// Only a successful post-level-five return queues Dodoring's second star.
for (const service of [game.LODGING_SERVICE, game.HOT_SPRING]) {
  let s = finishedOpening(5);
  s.dodoringLetter = 'read';
  s.hotSpringLevel = 1;
  s.guestWorld.merchantGuide = 'read';
  s.seen[dodoring.name] = 20;
  for (const guest of game.GUESTS) {
    s.discovered.push(guest.id);
    s.guestWorld.introduced.push(guest.id);
  }
  game.startGuestTrip(dodoring);
  s.guestJournals.dodoring.xp = 3465; // Exactly enough for level 19 in the F table.
  game.updateGuestGrowth(s, dodoring);
  assert.equal(s.guestLevels.dodoring, 19);
  assert.equal(game.checkIn(dodoring, service), false); // Still on the adventure.
  assert.equal(s.dodoringEvolutionCue, '');
  prepareReturn(s, dodoring);
  if (service === game.HOT_SPRING) {
    prepareReturn(s, bami);
    assert.ok(game.checkIn(bami, service));
    assert.equal(game.checkIn(dodoring, service), false); // The only seat is occupied.
    assert.equal(s.dodoringEvolutionCue, '');
    s.guests = [];
  }
  const walks = [];
  assert.ok(game.checkIn(dodoring, service, false, walks));
  assert.equal(walks.length, 0); // The scene plays its own entrance.
  assert.deepEqual(s.starlightNotices,[]);
  assert.equal(s.dodoringEvolutionCue, 'approach');
  assert.equal(s.evolution.dodoring, 1);
  assert.equal(game.advance(hour, true).ms, 0);
  for (const cue of ['arrive', 'before', 'reporter', 'new-hat', 'shine', 'sprout', 'observe', 'smile', 'evolved']) {
    s.dodoringEvolutionCue = cue;
    s = game.load(JSON.stringify(s));
    assert.equal(s.dodoringEvolutionCue, cue);
    assert.equal(s.evolution.dodoring, 1);
  }
  game.finishDodoringEvolution();
  game.finishDodoringEvolution();
  assert.deepEqual([s.evolution.dodoring, s.guestLevels.dodoring, s.affinity.dodoring, dodoring.adventureRank], [2, 19, 1, 'F']);
  assert.equal(s.guestJournals.dodoring.xp, 3465);
  assert.ok(game.unreadEntry(s, 'notes', 'dodoring'));
  s = game.load(JSON.stringify(s));
  assert.deepEqual([s.evolution.dodoring, s.dodoringEvolutionCue], [2, '']);
  s.guests = [];
  prepareReturn(s, dodoring);
  assert.ok(game.checkIn(dodoring, service));
  assert.equal(s.dodoringEvolutionCue, '');
}

// A previous second-star save is still a reporter until the editor scene is confirmed.
for(const [xp,hearts,ready] of [[235720,5,false],[235721,1,true],[235721,4,true]]){
  let s=finishedOpening(5);
  s.dodoringLetter='read';
  s.guestWorld.merchantGuide='read';
  s.guestWorld.introduced=game.GUESTS.map(g=>g.id);
  s.discovered=[...s.guestWorld.introduced];
  s.guestGrowthSeed=12345;
  s.seen[dodoring.name]=hearts===4?71:20;
  s.guestJournals.dodoring.known=['affinity:2'];
  s.guestJournals.dodoring.xp=xp;
  s.affinity.dodoring=hearts;
  s.evolution.dodoring=2;
  s.dodoringEvolutionCue='evolved'; // Stale 1 → 2 result.
  s=game.load(JSON.stringify(s));
  assert.deepEqual([s.evolution.dodoring,s.dodoringEvolutionCue],[2,'']);
  prepareReturn(s,dodoring);
  const walks=[];
  assert.ok(game.checkIn(dodoring,game.LODGING_SERVICE,false,walks));
  assert.equal(walks.length,ready?0:1);
  assert.equal(s.dodoringEvolutionCue,ready?'3-approach':'');
  if(!ready)continue;
  assert.equal(game.advance(hour,true).ms,0);
  for(const cue of ['3-arrive','3-editor','3-scoop','3-promise','3-shine','3-sprout','3-observe','3-smile','3-evolved']){
    s.dodoringEvolutionCue=cue;
    s=game.load(JSON.stringify(s));
    assert.deepEqual([s.evolution.dodoring,s.dodoringEvolutionCue],[2,cue]);
  }
  game.finishDodoringEvolution();
  game.finishDodoringEvolution();
  assert.deepEqual([s.evolution.dodoring,s.dodoringEvolutionCue,s.seen[dodoring.name]],[3,'',hearts===4?72:21]);
  assert.deepEqual([s.guestJournals.dodoring.xp,s.affinity.dodoring],[xp,hearts]);
  assert.ok(game.unreadEntry(s,'notes','dodoring'));
  s.dodoringEvolutionCue='3-scoop';
  s=game.load(JSON.stringify(s));
  assert.deepEqual([s.evolution.dodoring,s.dodoringEvolutionCue],[3,'']);
}

// A stray cue from an older save must never replay a completed evolution or lower its star count.
for (const stars of [2, 3]) {
  let s = finishedOpening(5);
  s.dodoringLetter = 'read';
  s.seen[dodoring.name] = 20;
  s.guestWorld.merchantGuide = 'read';
  s.discovered = game.GUESTS.map(guest => guest.id);
  s.guestWorld.introduced = [...s.discovered];
  s.guestJournals.dodoring.xp = stars === 2 ? 3465 : game.guestLevelTotals(s,dodoring)[155];
  s.affinity.dodoring = stars === 2 ? 1 : 4;
  s.evolution.dodoring = stars;
  s.dodoringEvolutionCue = 'before';
  s = game.load(JSON.stringify(s));
  assert.equal(s.dodoringEvolutionCue, '');
  prepareReturn(s, dodoring);
  assert.ok(game.checkIn(dodoring));
  assert.deepEqual([s.evolution.dodoring, s.dodoringEvolutionCue], [stars, '']);
}

for (const [inn, level] of [[4, 70], [5, 18]]) {
  const s = finishedOpening(inn);
  s.dodoringLetter = 'read';
  s.guestLevels.dodoring = level;
  prepareReturn(s, dodoring);
  assert.ok(game.checkIn(dodoring));
  assert.equal(s.dodoringEvolutionCue, '');
  s.inn = 5;
  s.guestLevels.dodoring = 19;
  game.updateGuestGrowth(s, dodoring);
  assert.equal(s.evolution.dodoring, 1);
  assert.equal(game.checkIn(dodoring), false); // Already staying when the conditions change.
  assert.equal(game.load(JSON.stringify(s)).dodoringEvolutionCue, '');
}

{
  const s = finishedOpening(5);
  s.dodoringLetter = 'read';
  s.guestLevels.dodoring = 19;
  s.seen[dodoring.name] = 30;
  s.affinityNotices = [{guestId:'dodoring', hearts:2, afterVisit:30}];
  prepareReturn(s, dodoring);
  assert.ok(game.checkIn(dodoring));
  assert.equal(s.dodoringEvolutionCue, 'before'); // A single entrance for both stories.
  assert.equal(game.nextAffinityNotice(s).hearts, 2);
  assert.equal(s.evolution.dodoring, 1);
}

// 7→8레벨 증축. 재료가 모자라면 차감하지 않고, 입실 시 정한 요금은 증축 후에도 유지한다.
{
  let s=finishedOpening(7);
  s.dodoringLetter='read';s.guestWorld.merchantGuide='read';s.yardGuide='read';
  s.discovered=game.GUESTS.filter(g=>g.lodging).map(g=>g.id);
  s.guestWorld.introduced=s.discovered.slice();s.nextGuest=1e12;
  s.gold=10000;
  const materials={twig:5,leather:3,pebble:3,rope:2};
  s.guestWorld.items={...materials,'leather:희귀':3};
  s=game.load(JSON.stringify(s));
  for(const key of ['gold',...Object.keys(materials)]){
    const stock=key==='gold'?s:s.guestWorld.items;
    stock[key]--;
    const before=JSON.stringify(s);
    assert.equal(game.upgradeInn(),false);
    assert.equal(JSON.stringify(s),before);
    stock[key]++;
  }
  assert.ok(game.upgradeInn());
  assert.deepEqual([s.gold,s.guestWorld.items,s.buildEnd-s.t],[0,{'leather:희귀':3},6*hour]);
  assert.equal(game.upgradeInn(),false);
  const pending=JSON.stringify(s);
  s.innTickets=3;
  assert.equal(game.ticketCost(s,'inn'),3);
  assert.ok(game.spendTimeTickets(s,'inn'));
  assert.deepEqual([s.inn,s.innTickets,s.buildNotices],[8,0,['inn:8']]);
  s=game.load(pending);
  s.t=s.buildEnd-minute;
  game.finishDueWork(s,s.t);
  assert.equal(s.inn,7);
  const guest=game.GUESTS.find(g=>g.id==='bami');
  prepareReturn(s,guest);
  assert.ok(game.checkIn(guest,game.LODGING_SERVICE));
  s=game.load(JSON.stringify(s));
  assert.equal(s.buildEnd-s.t,minute);
  s.t=s.buildEnd;game.finishDueWork(s,s.t);
  s=game.load(JSON.stringify(s));
  assert.deepEqual([s.inn,s.buildEnd,s.buildNotices,s.yardGuide],[8,0,['inn:8'],'read']);
  assert.deepEqual([game.roomCap(8),game.roomRate(8),game.innStayMinutes(8)],[7,11,[30,300]]);
  assert.equal(s.guests[0].roomRate,10);
  const newcomer=game.GUESTS.find(g=>g.id==='puru');
  prepareReturn(s,newcomer);
  assert.ok(game.checkIn(newcomer,game.LODGING_SERVICE));
  assert.equal(s.guests[1].roomRate,11);
  assert.equal(game.visitBill({...s.guests[1],left:s.guests[1].total-11*minute}).room,22);
  s.gold=99999;s.guestWorld.items=materials;
  assert.equal(game.upgradeInn(),false,'9레벨 재료가 모자라다');
  assert.ok(game.startSaunaConstruction());
  console.log('여관 8레벨 재료·시간·단축·재접속·숙박비·찜질방 해금 검사 통과');
}

// 8→9레벨 증축과 9레벨에서 열리는 시설(개발판). 재료가 하나라도 모자라면 아무것도 차감하지 않는다.
{
  let s=finishedOpening(8);
  s.dodoringLetter='read';s.guestWorld.merchantGuide='read';s.yardGuide='read';
  s.discovered=game.GUESTS.filter(g=>g.lodging).map(g=>g.id);
  s.guestWorld.introduced=s.discovered.slice();s.nextGuest=1e12;
  Object.assign(s,{hotSpringLevel:3,saunaLevel:2,restaurantBuilt:true,restaurantLevel:2,farmLevel:1,casinoLevel:1});
  s=game.load(JSON.stringify(s));
  const jobs=[
    ['여관',()=>game.upgradeInn(),'buildEnd','inn',20000,8,{twig:6,leather:4,pebble:4,rope:3}],
    ['농장',()=>game.startFarmConstruction(),'farmBuildEnd','farmLevel',6000,4,{twig:4,rope:3,leather:2}],
    ['온천',()=>game.startHotSpringConstruction(),'hotSpringBuildEnd','hotSpringLevel',5000,3,{pebble:4,twig:2}],
    ['식당',()=>game.startRestaurantConstruction(),'restaurantBuildEnd','restaurantLevel',7000,6,{twig:4,pebble:4,rope:3}],
    ['카지노',()=>game.startCasinoConstruction(),'casinoBuildEnd','casinoLevel',7000,5,{twig:4,pebble:4,rope:3}]
  ];
  s.gold=1e6;s.guestWorld.items={twig:99,leather:99,pebble:99,rope:99};
  for(const [name,start] of jobs.slice(1))assert.equal(start(),false,name+'은 여관 9레벨부터');
  for(const [name,start,end,level,gold,hours,items] of jobs){
    const from=s[level];
    s.gold=gold;s.guestWorld.items={...items};
    for(const [id,count] of Object.entries({...items,gold})){
      const bag=id==='gold'?s:s.guestWorld.items;
      bag[id]=count-1;
      const before=JSON.stringify(s);
      assert.equal(start(),false,name);
      assert.equal(JSON.stringify(s),before);
      bag[id]=count;
    }
    assert.ok(start(),name);
    assert.equal(start(),false,name);
    assert.deepEqual([s.gold,s.guestWorld.items,s[end]-s.t],[0,{},hours*hour],name);
    s=game.load(JSON.stringify(s));
    s.t=s[end]-1;game.finishDueWork(s,s.t);
    assert.equal(s[level],from,name);
    s=game.load(JSON.stringify(s));
    s.t=s[end];game.finishDueWork(s,s.t);
    s=game.load(JSON.stringify(s));
    assert.deepEqual([s[level],s[end]],[from+1,0],name);
  }
  assert.deepEqual([game.roomCap(),game.roomRate(),game.innStayMinutes()],[8,12,[30,360]]);
  assert.deepEqual([game.HOT_SPRING.capacity(s),game.HOT_SPRING.ratePerBlock(s)],[4,8]);
  assert.deepEqual([game.CASINO.capacity(s),game.CASINO.ratePerBlock(s)],[3,9]);
  assert.deepEqual([game.cookingStationCount(s),s.dishDisplay.length,game.INN_SERVICES.find(x=>x.id==='restaurant').capacity(s)],[2,3,3]);
  assert.deepEqual(s.buildNotices,['inn:9','farm:2','spring:4','restaurant:3','casino:2']);
  s.gold=1e6;s.guestWorld.items={twig:99,leather:99,pebble:99,rope:99};
  for(const [name,start] of jobs)assert.equal(start(),false,name+' 최고 레벨');
  // 두 밭은 따로 심고, 따로 앞당기고, 따로 거둔다.
  const now=Date.now();
  s.guestWorld.items={'seed:일반':1,'seed:희귀':1};s.innTickets=5;
  assert.ok(game.plantFarm(s,'seed:일반',500,now));
  assert.equal(game.plantFarm(s,'seed:희귀',500,now),false,'심은 밭에는 더 심지 못한다');
  assert.ok(game.plantFarm(s,'seed:희귀',500,now,1));
  assert.equal(game.plantFarm(s,'seed:희귀',500,now,2),false);
  s=game.load(JSON.stringify(s));
  assert.deepEqual([s.farmPlot.seedId,s.farmPlot2.seedId],['seed:일반','seed:희귀']);
  assert.ok(game.spendTimeTickets(s,'crop2',now));
  assert.equal(game.ticketCost(s,'crop2',now),0);
  assert.ok(game.ticketCost(s,'crop',now)>0);
  assert.equal(game.harvestFarm(s,now),null);
  assert.ok(game.harvestFarm(s,now,1));
  assert.ok(s.farmPlot&&s.farmPlot2===null);
  // 작업 시간 5초는 두 밭에 함께 적용된다.
  s.guestWorld.items['seed:희귀']=1;
  assert.ok(game.plantFarm(s,'seed:희귀',500,now,1));
  const usual=[s.farmPlot.readyAt,s.farmPlot2.readyAt];
  game.setQuickWork(true,s,now);
  assert.deepEqual([s.farmPlot.readyAt,s.farmPlot2.readyAt],[now+5000,now+5000]);
  game.setQuickWork(false,s,now);
  assert.deepEqual([s.farmPlot.readyAt,s.farmPlot2.readyAt],usual);
  // 한 칸 농장의 저장에 남은 둘째 밭은 버린다.
  const single=game.load(JSON.stringify({...s,farmLevel:1}));
  assert.ok(single.farmPlot);assert.equal(single.farmPlot2,null);
  console.log('여관 9레벨 증축과 시설 네 곳, 두 칸 밭 검사 통과');
}

// 찜질방 1·2레벨은 여관 8레벨에서, 3레벨은 9레벨에서 짓는다.
{
  let s=finishedOpening(7);
  s.dodoringLetter='read';s.guestWorld.merchantGuide='read';s.yardGuide='read';
  s.discovered=game.GUESTS.filter(g=>g.lodging).map(g=>g.id);
  s.guestWorld.introduced=s.discovered.slice();s.nextGuest=1e12;
  delete s.saunaLevel;delete s.saunaBuildEnd;
  s=game.load(s);
  assert.deepEqual([s.saunaLevel,s.saunaBuildEnd],[0,0]);
  s.gold=9000;s.guestWorld.items={twig:6,rope:4,bone:1,pebble:3,'twig:희귀':8};
  assert.equal(game.startSaunaConstruction(),false);
  assert.equal(game.SAUNA.unlocked(s),false);
  const steps=[
    [8,2000,60,{twig:2,rope:1}],
    [8,3000,90,{twig:2,rope:2,bone:1}],
    [9,4000,120,{twig:2,pebble:3,rope:1}]
  ];
  for(const [i,[inn,gold,minutes,items]] of steps.entries()){
    const level=i+1;
    if(level===3)assert.equal(game.startSaunaConstruction(),false);
    s.inn=inn;
    assert.equal(game.startSaunaConstruction(level+1),false);
    const before=JSON.stringify(s);
    for(const [id,count] of Object.entries({...items,gold})){
      const bag=id==='gold'?s:s.guestWorld.items,held=bag[id];
      bag[id]=count-1;
      assert.equal(game.startSaunaConstruction(),false);
      bag[id]=held;
      assert.equal(JSON.stringify(s),before);
    }
    const remaining={...s.guestWorld.items},balance=s.gold;
    for(const [id,count] of Object.entries(items))if(!(remaining[id]-=count))delete remaining[id];
    assert.equal(game.startSaunaConstruction(level),true);
    assert.equal(game.startSaunaConstruction(level),false);
    assert.deepEqual([s.gold,s.guestWorld.items,s.saunaBuildEnd-s.t],[balance-gold,remaining,minutes*minute]);
    const saved=JSON.stringify(s);
    s.innTickets=1;
    assert.equal(game.spendTimeTickets(s,'sauna'),true);
    assert.equal(game.spendTimeTickets(s,'sauna'),false);
    assert.equal(s.saunaLevel,level);
    s=game.load(saved);
    game.advance((minutes-1)*minute,true);
    s=game.load(JSON.stringify(s));
    assert.deepEqual([s.saunaLevel,s.saunaBuildEnd-s.t],[i,minute]);
    game.advance(minute,true);
    assert.deepEqual([s.saunaLevel,s.saunaBuildEnd,game.SAUNA.capacity(s)],[level,0,level]);
    assert.equal(game.SAUNA.ratePerBlock(s),level+4);
    assert.equal(game.HOT_SPRING.ratePerBlock({...s,hotSpringLevel:level}),level+4);
  }
  assert.deepEqual([s.gold,s.guestWorld.items],[0,{'twig:희귀':8}]);
  assert.equal(game.startSaunaConstruction(),false);
  s=game.load(JSON.stringify(s));
  assert.deepEqual(s.buildNotices.filter(key=>key.startsWith('sauna:')),['sauna:1','sauna:2','sauna:3']);
  s.hotSpringLevel=2;s.saunaLevel=1;
  for(const guest of [bami,haeba,puru,jinuk,dor])prepareReturn(s,guest);
  for(const [guest,level] of [[bami,1],[haeba,2],[puru,3]]){
    s.saunaLevel=level;
    queuedRolls=[.2,.7,.95,.95];
    assert.ok(game.checkIn(guest,game.SAUNA));
    assert.equal(game.checkIn(jinuk,game.SAUNA),false);
    const stay=s.guests.at(-1);
    assert.ok(stay.total>=10*minute&&stay.total<=60*minute);
    assert.equal(game.visitBill({...stay,left:stay.total-11*minute}).services,2*(level+4));
  }
  assert.ok(game.checkIn(jinuk,game.HOT_SPRING));
  s.guests.at(-1).service.ratePerBlock=5; // 이전 요금으로 입장한 온천 손님
  assert.ok(game.checkIn(dor,game.HOT_SPRING));
  s=game.load(JSON.stringify(s));
  assert.deepEqual(s.guests.map(g=>g.service.ratePerBlock),[5,6,7,5,6]);
  assert.equal(s.guests.filter(g=>g.service.id==='sauna').length,3);
  queuedRolls=[];
  console.log('찜질방 단계별 해금·비용·공사·정원과 온천·찜질방 입장 요금 복원 통과');
}

// A third bath seat opens at inn level 7. Rates are fixed at entry, not at checkout.
{
  let s=finishedOpening(6);
  s.dodoringLetter='read';s.guestWorld.merchantGuide='read';s.hotSpringLevel=2;
  s.discovered=game.GUESTS.filter(g=>g.lodging).map(g=>g.id);
  s.guestWorld.introduced=s.discovered.slice();
  s.nextGuest=1e12;s.gold=2500;s.guestWorld.items={pebble:2,'pebble:희귀':3};
  assert.equal(game.startHotSpringConstruction(3),false);
  assert.deepEqual([s.gold,s.guestWorld.items.pebble,s.hotSpringBuildEnd],[2500,2,0]);
  s.inn=7;
  for(const [gold,pebble] of [[2499,2],[2500,1]]){
    s.gold=gold;s.guestWorld.items.pebble=pebble;
    assert.equal(game.startHotSpringConstruction(3),false);
    assert.deepEqual([s.gold,s.guestWorld.items.pebble,s.hotSpringBuildEnd],[gold,pebble,0]);
  }
  s.guestWorld.items.pebble=2;
  assert.ok(game.startHotSpringConstruction(3));
  assert.deepEqual([s.gold,s.guestWorld.items,s.hotSpringBuildEnd-s.t],[0,{'pebble:희귀':3},2*hour]);
  assert.equal(game.startHotSpringConstruction(3),false);
  assert.equal(game.ticketCost(s,'spring'),1);
  const building=JSON.stringify(s);
  game.advance(119*minute,true);
  s=game.load(JSON.stringify(s));
  assert.equal(s.hotSpringBuildEnd-s.t,minute);
  for(const guest of [bami,haeba,puru,jinuk])prepareReturn(s,guest);
  for(const guest of [bami,haeba]){
    queuedRolls=[.25,.95,.99];
    assert.ok(game.checkIn(guest,game.HOT_SPRING));
  }
  assert.equal(game.checkIn(puru,game.HOT_SPRING),false);
  game.advance(minute,true);
  assert.deepEqual([s.hotSpringLevel,s.hotSpringBuildEnd,game.HOT_SPRING.capacity(s)],[3,0,3]);
  queuedRolls=[.25,.95,.99];
  assert.ok(game.checkIn(puru,game.HOT_SPRING));
  assert.equal(game.checkIn(jinuk,game.HOT_SPRING),false);
  s=game.load(JSON.stringify(s));
  assert.deepEqual(s.guests.map(g=>g.service.ratePerBlock),[6,6,7]);
  assert.deepEqual(s.buildNotices.filter(k=>k==='spring:3'),['spring:3']);
  const third=s.guests[2];
  for(const [elapsed,fee] of [[10,7],[11,14]]){
    const stay={...third,left:third.total-elapsed*minute};
    assert.equal(game.visitBill(stay).services,fee);
    assert.deepEqual(game.visitBill({...stay,kind:'room',roomRate:10}),{room:Math.ceil(elapsed/10)*10,services:fee,total:Math.ceil(elapsed/10)*17});
  }
  assert.equal(game.startHotSpringConstruction(),false);
  s=game.load(building);s.innTickets=1;
  assert.ok(game.spendTimeTickets(s,'spring'));
  assert.deepEqual([s.hotSpringLevel,s.hotSpringBuildEnd,s.innTickets],[3,0,0]);
  assert.equal(game.spendTimeTickets(s,'spring'),false);
}

// Pay for two independent builds, restore each clock, and open exactly one bath seat.
{
  let inn = finishedOpening(2);
  inn.dodoringLetter = 'read';
  for (const guest of [dodoring, bami, haeba]) {
    inn.discovered.push(guest.id);
    inn.guestWorld.introduced.push(guest.id);
  }
  inn.nextGuest = Number.MAX_SAFE_INTEGER;
  inn.guestWorld.items = {pebble:2,twig:3,leaf:1};
  inn.guestWorld.bagUnlocked = true;
  inn.wood = inn.ore = 0;
  inn.gold = 999;
  assert.equal(game.upgradeInn(), false);
  inn.gold = 1700;
  assert.equal(game.startHotSpringConstruction(), false);
  assert.ok(game.upgradeInn());
  assert.deepEqual([inn.inn,inn.gold,inn.buildEnd-inn.t],[2,700,10*minute]);
  assert.equal(game.upgradeInn(), false);
  game.advance(5*minute, true);
  inn = game.load(JSON.stringify(inn));
  game.advance(5*minute-1, true);
  assert.equal(inn.inn, 2);
  assert.equal(game.startHotSpringConstruction(), false);
  game.advance(1, false);
  assert.deepEqual([inn.inn,inn.hotSpringLevel,inn.buildEnd],[3,0,0]);
  inn.wood = inn.ore = 100;
  for (const [gold, pebble, twig] of [[699,2,3],[700,1,3],[700,2,1]]) {
    inn.gold=gold; Object.assign(inn.guestWorld.items,{pebble,twig});
    assert.equal(game.startHotSpringConstruction(), false);
    assert.deepEqual([inn.gold,inn.guestWorld.items.pebble,inn.guestWorld.items.twig],[gold,pebble,twig]);
  }
  inn.guestWorld.items.twig=3;
  assert.ok(game.startHotSpringConstruction());
  assert.deepEqual([inn.gold,inn.guestWorld.items,inn.ore,inn.wood],[0,{twig:1,leaf:1},100,100]);
  assert.equal(inn.hotSpringBuildEnd-inn.t, 30*minute);
  assert.equal(game.startHotSpringConstruction(), false);
  prepareReturn(inn,bami);
  assert.equal(game.checkIn(bami,game.HOT_SPRING), false);
  inn.guestJournals.bami.trip=null;
  game.advance(7*minute, true);
  const unfinished=JSON.stringify(inn);
  inn=game.load(unfinished);
  game.advance(23*minute-1,true);
  assert.equal(inn.hotSpringLevel, 0);
  game.advance(1,false);
  assert.deepEqual([inn.hotSpringLevel,inn.hotSpringBuildEnd,inn.boardBuilt],[1,0,false]);
  const opened=JSON.stringify(inn);
  for (const [minutes,fee] of [[10,5],[11,10],[60,30]]) {
    inn=game.load(opened);
    prepareReturn(inn,bami);prepareReturn(inn,haeba);
    queuedRolls=[.25,(minutes-10+.1)/51,.99];
    assert.ok(game.checkIn(bami,game.HOT_SPRING));
    assert.equal(inn.guests[0].left, minutes*minute);
    assert.equal(game.occupiedRooms(), 1);
    assert.equal(game.checkIn(haeba,game.HOT_SPRING), false);
    inn.guestJournals.haeba.trip=null;
    game.advance(4*minute,true);
    inn=game.load(JSON.stringify(inn));
    assert.equal(inn.gold, 0);
    game.advance((minutes-4)*minute,true);
    assert.deepEqual([inn.gold,inn.guests.length],[fee,0]);
    inn=game.load(JSON.stringify(inn));
    game.advance(1000,false);
    assert.equal(inn.gold, fee);
  }
  inn=game.load(opened);
  // A ninety-minute room stay adds its eleven-minute bath to the bill once at checkout.
  prepareReturn(inn,haeba);
  queuedRolls=[durationRollFor(90,3),.25,0,0,1.1/51,.99];
  assert.ok(game.checkIn(haeba));
  assert.equal(inn.guests[0].total, 90*minute);
  assert.equal(inn.guests[0].service.until, 11*minute);
  game.advance(7*minute,true);
  inn=game.load(JSON.stringify(inn));
  game.advance(4*minute,true);
  assert.deepEqual([inn.gold,inn.guests[0].serviceFees,game.occupiedRooms()],[0,10,1]);
  game.advance(79*minute,true);
  assert.equal(inn.gold, 63+10);
  inn=game.load(unfinished);
  game.advance(8*hour,true);
  assert.deepEqual([inn.hotSpringLevel,inn.hotSpringBuildEnd,inn.gold],[1,0,0]);
  // The second tier uses gold alone. The existing seat stays bookable right up to completion.
  let upgrade=game.load(opened);
  upgrade.gold=1000;
  assert.equal(game.startHotSpringConstruction(),false);
  upgrade.inn=4;upgrade.guestWorld.merchantGuide='read';upgrade.gold=999;
  upgrade.guestWorld.items={leaf:3};
  assert.equal(game.startHotSpringConstruction(),false);
  upgrade.gold=1000;
  assert.ok(game.startHotSpringConstruction(2));
  assert.deepEqual([upgrade.gold,upgrade.hotSpringLevel,upgrade.hotSpringBuildEnd-upgrade.t],[0,1,90*minute]);
  assert.deepEqual(upgrade.guestWorld.items,{leaf:3});
  assert.equal(game.startHotSpringConstruction(),false);
  game.advance(70*minute,true);
  upgrade=game.load(JSON.stringify(upgrade));
  assert.equal(upgrade.hotSpringBuildEnd-upgrade.t,20*minute);
  prepareReturn(upgrade,bami);prepareReturn(upgrade,haeba);prepareReturn(upgrade,puru);
  queuedRolls=[.25,.97,.99];
  assert.ok(game.checkIn(bami,game.HOT_SPRING));
  assert.equal(game.checkIn(haeba,game.HOT_SPRING),false);
  const reservation={...upgrade.guests[0].service};
  game.advance(20*minute-1,true);
  assert.equal(upgrade.hotSpringLevel,1);
  game.advance(1,true);
  assert.deepEqual([upgrade.hotSpringLevel,upgrade.hotSpringBuildEnd],[2,0]);
  assert.deepEqual(upgrade.guests[0].service,reservation);
  assert.ok(game.checkIn(haeba,game.HOT_SPRING));
  assert.equal(game.checkIn(puru,game.HOT_SPRING),false);
  upgrade=game.load(JSON.stringify(upgrade));
  assert.equal(upgrade.guests.filter(g=>g.service?.id==='hot-spring').length,2);
  assert.equal(upgrade.buildNotices.filter(key=>key==='spring:2').length,1);
  assert.equal(upgrade.hotSpringLevel,2);
  assert.deepEqual(upgrade.guestWorld.items,{leaf:3});
  upgrade.gold=1000;
  assert.equal(game.startHotSpringConstruction(),false);
  assert.equal(upgrade.gold,1000);
  // A seat request is not a discovery. The first bath is booked at the neutral duration.
  inn=game.load(opened);
  prepareReturn(inn,bami);prepareReturn(inn,haeba);
  queuedRolls=[.25,.9,.99];
  assert.ok(game.checkIn(bami,game.HOT_SPRING));
  assert.equal(game.checkIn(haeba,game.HOT_SPRING),false);
  assert.deepEqual(inn.guestJournals.haeba.known,[]);
  assert.equal(inn.guestWorld.preferenceGuide,'');
  inn=game.load(opened);
  prepareReturn(inn,haeba);
  queuedRolls=[.25,.6,.99];
  assert.ok(game.checkIn(haeba,game.HOT_SPRING));
  assert.equal(inn.guests[0].left,40*minute);
  assert.equal(game.serviceMood(inn.guests[0]),'불만');
  assert.deepEqual(inn.guestJournals.haeba.known,['service:hot-spring']);
  assert.equal(inn.guestWorld.preferenceGuide,'discovery');
  inn=game.load(JSON.stringify(inn));
  assert.equal(inn.guests[0].left,40*minute);
  inn.guestWorld.preferenceGuide='avoidance';
  game.advance(40*minute,true);
  prepareReturn(inn,haeba);
  queuedRolls=[.25,.6,.99];
  assert.ok(game.checkIn(haeba,game.HOT_SPRING));
  assert.equal(inn.guests[0].left,20*minute);
  assert.equal(inn.guestWorld.preferenceGuide,'avoidance');
  // A bath and a room count as a meeting in either arrival order. Reopening must not extend the bath twice.
  for (const [bather, lodger] of [[puru, haeba], [haeba, puru]]) {
    inn = game.load(opened);
    prepareReturn(inn, bather);
    prepareReturn(inn, lodger);
    queuedRolls = [.25, 10.1 / 51, .99];
    assert.ok(game.checkIn(bather, game.HOT_SPRING));
    assert.equal(inn.guests[0].left, 20 * minute);
    assert.ok(!inn.guestJournals[bather.id].known.includes('guest:' + lodger.id));
    assert.ok(!inn.guestJournals[lodger.id].known.includes('guest:' + bather.id));
    queuedRolls = [.5, .25, .99];
    assert.ok(game.checkIn(lodger));
    assert.deepEqual(inn.guests.map(stay => stay.company), ['like', 'like']);
    assert.equal(inn.guests[0].left, 30 * minute);
    inn = game.load(JSON.stringify(inn));
    assert.ok(inn.guestJournals.haeba.known.includes('guest:puru'));
    assert.ok(inn.guestJournals.puru.known.includes('guest:haeba'));
    assert.equal(inn.guests[0].left, 30 * minute);
  }
  // Dor discovers the bath and Bami separately. Only his own preferences extend his visit.
  inn=game.load(opened);
  prepareReturn(inn,dor);
  assert.deepEqual(inn.guestJournals.dor.known,[]);
  queuedRolls=[.25,10.1/51,.99];
  assert.ok(game.checkIn(dor,game.HOT_SPRING));
  assert.equal(inn.guests[0].left,20*minute);
  assert.equal(game.serviceMood(inn.guests[0]),'기쁨');
  assert.deepEqual(inn.guestJournals.dor.known,['service:hot-spring']);
  game.advance(20*minute,true);
  prepareReturn(inn,dor);
  queuedRolls=[.25,10.1/51,.99];
  assert.ok(game.checkIn(dor,game.HOT_SPRING));
  assert.equal(inn.guests[0].left,30*minute);
  prepareReturn(inn,bami);
  queuedRolls=[.5,.25,.99];
  assert.ok(game.checkIn(bami));
  inn=game.load(JSON.stringify(inn));
  assert.deepEqual(inn.guestJournals.dor.known,['service:hot-spring','guest:bami']);
  assert.ok(!inn.guestJournals.bami.known.includes('guest:dor'));
  assert.equal(inn.guests[0].left,45*minute);
  console.log('여관 3레벨·온천 공사, 재료 차감, 입욕 정원·시간·합산 요금과 저장 복원 검사 통과');
}

game.GUEST_ADVENTURES.length = 0;
game.INN_SERVICES.length = 0;
function quietInn(level = 1) {
  const state = finishedOpening(level);
  state.nextGuest = Number.MAX_SAFE_INTEGER;
  return state;
}
const emptyCatalog = quietInn();
firstRoom(dodoring);
game.advance(emptyCatalog.guests[0].left, false);
assert.equal(game.checkIn(dodoring), false);
assert.equal(game.spawnGuest(), false);
const {affinityAt:firstAffinityAt,...emptyJournal}=emptyCatalog.guestJournals.dodoring;
assert.ok(Number.isSafeInteger(firstAffinityAt)&&firstAffinityAt>0);
assert.deepEqual(emptyJournal, { xp: 0, items: {}, known: [], recent: [], trip: null, affinityMs:0 });
for (const [ms, text] of [[15000, '1분 미만'], [42 * minute, '42분'], [hour, '1시간'], [2 * hour + 15 * minute, '2시간 15분']]) {
  assert.equal(game.formatTripTime(ms), text);
}

// Rank selects rarity first. Each item grade rolls its own number of reward slots at completion.
const tiers = [
  ['일반', 58, 15, 150, {}, { 일반: 2 }],
  ['희귀', 25, 30, 200, {}, { 일반: 3 }],
  ['레어', 12, 50, 250, { 일반: 1 }, { 일반: 3 }],
  ['고급', 5, 60, 300, { 일반: 1 }, { 일반: 4 }]
];
assert.deepEqual(Object.keys(game.GUEST_ADVENTURE_RULES.F), tiers.map(([rarity]) => rarity));
const samples = {
  일반: { id: 'common-sample', name: '일반 시험품' },
  희귀: { id: 'rare-sample', name: '희귀 시험품' },
  레어: { id: 'extra-sample', name: '레어 시험품' }
};
const sampleLoot = Object.fromEntries(Object.entries(samples).map(([grade, item]) => [grade, [item]]));
function expectedItems(counts) {
  return Object.fromEntries(Object.entries(counts).map(([grade, n]) => [samples[grade].id, n]));
}
for (const [rarity] of tiers) {
  game.GUEST_ADVENTURES.push({ id: 'a-' + rarity, name: '검사용 모험 ' + rarity, rank: 'F',
    regionId: 'a', placeId: 'a-' + rarity, rarity, loot: sampleLoot });
}
const firstPlace = game.GUEST_ADVENTURES[0];
firstPlace.placeWeight = 2;
const allTiers = { id: 'b-all', name: '검사용 공통 모험', rank: 'F', regionId: 'b', placeId: 'b1', loot: sampleLoot };
game.GUEST_ADVENTURES.push(
  { ...firstPlace, id: 'another-mission' }, { ...firstPlace, id: 'another-place', placeId: 'a2', placeWeight: 1 },
  ...tiers.map(([rarity]) => ({ ...allTiers, rarity })),
  { ...allTiers, regionId: 'other', rank: 'other', rarity: '일반' },
  { ...allTiers, placeId: 'disabled', rarity: '일반', placeWeight: 0 }, { ...allTiers, placeId: 'unassigned' }
);
function depart(guest, rolls, state = quietInn()) {
  firstRoom(guest);
  assert.equal(state.guests[0].characterId, guest.id);
  queuedRolls = rolls.slice();
  const before = draws;
  game.advance(state.guests[0].left, false);
  assert.equal(draws - before, rolls.length, '퇴실할 때는 모험만 추첨한다');
  return state.guestJournals[guest.id].trip;
}
let lower = 0;
for (const [rarity, chance, minutes, xp, minItems, maxItems] of tiers) {
  const upper = lower + chance;
  for (const [guest, gradeRoll, placeRoll, qtyRoll, counts, placeId] of [
    [dodoring, (lower + .000001) / 100, 0, 0, minItems, 'a-' + rarity],
    [bami, (upper - .000001) / 100, .999999, .999999, maxItems, 'b1']
  ]) {
    const state = quietInn();
    const trip = depart(guest, [gradeRoll, placeRoll, 0], state);
    assert.deepEqual([trip.placeId, trip.rarity, trip.durationMs, trip.xp, trip.items],
      [placeId, rarity, minutes * minute, undefined, undefined]);
    const before = draws;
    queuedRolls = Object.keys(maxItems).map(() => qtyRoll);
    game.advance(trip.durationMs, true);
    assert.equal(draws - before, Object.keys(maxItems).length + Object.values(counts).reduce((a, b) => a + b, 0));
    assert.deepEqual([trip.xp, trip.items, state.guestJournals[guest.id].xp], [Math.floor(xp/10), expectedItems(counts), Math.floor(xp/10)]);
  }
  lower = upper;
}
assert.equal(lower, 100);
// The two missions at one place share that place's weight. The three common places have weights 2:1:1.
assert.equal(depart(dodoring, [0, .499999, .499999]).id, firstPlace.id);
assert.equal(depart(dodoring, [0, .499999, .5]).id, 'another-mission');
assert.equal(depart(dodoring, [0, .5, 0]).id, 'another-place');
assert.equal(depart(dodoring, [0, .75, 0]).id, allTiers.id);
// 예전 장소 조건이 남아 있어도 동급 모험지는 처음부터 선택할 수 있다.
game.GUEST_ADVENTURES.push({ ...firstPlace, id: 'extra', placeId: 'extra', requires: ['place:extra'] });
assert.equal(depart(bami, [0, .999999, 0]).placeId, 'extra');
game.GUEST_ADVENTURES.pop();

// Items can repeat. After the first gold bundle the remaining slots use only item weights.
firstPlace.placeName = '모험지이름';
firstPlace.loot = { 일반: [{ id: 'item-a', name: '아이템a', weight: 1 }, { id: 'gold', amount: 70, weight: 3 },
  { id: 'unused', weight: 0 }, { id: 'gold' }], 희귀: [{ id: 'wrong-grade', name: '희귀 시험품' }] };
for (const [slotRoll, drops, expected, expectedLine] of [
  [.999, [.249999, .249999], { 'item-a': 2 }, '아이템a 2개를 획득했다.'],
  [.999, [.25, .999], { gold: 70, 'item-a': 1 }, '아이템a, 70골드를 획득했다.'],
  [.999, [.249999, .999], { 'item-a': 1, gold: 70 }, '아이템a, 70골드를 획득했다.'],
  [.5, [.249999], { 'item-a': 1 }, '아이템a 1개를 획득했다.'],
  [0, [], {}, '경험치 15점을 획득했다.']
]) {
  const state = quietInn();
  const trip = depart(dodoring, [0, 0, 0], state);
  const goldAfterCheckout = state.gold;
  queuedRolls = [slotRoll, ...drops];
  game.advance(trip.durationMs, false);
  assert.deepEqual(queuedRolls, []);
  assert.deepEqual(trip.items, expected);
  assert.deepEqual(state.guestJournals.dodoring.recent, []);
  assert.equal(state.gold, goldAfterCheckout);
  assert.equal(game.checkIn(dodoring), true);
  const record = game.load(JSON.stringify(state)).guestJournals.dodoring.recent[0];
  assert.deepEqual(record.items, expected);
  const iconIds = [];
  const report = game.formatTripReport(record, (label, id) => {
    if (id) iconIds.push(id);
    return label;
  });
  const expectedIcons = Object.keys(expected).filter(id => id !== 'gold');
  if (expected.gold) expectedIcons.push('gold');
  assert.deepEqual(iconIds, expectedIcons);
  assert.equal(report, '모험지이름(일반) - ' + expectedLine);
}

// No eligible destination for the rolled rarity. An empty item pool also cannot produce a made-up item.
const incomplete = { ...firstPlace, loot: {} };
const originalRoutes = game.GUEST_ADVENTURES.splice(0, game.GUEST_ADVENTURES.length, incomplete);
let awaitingPlace = quietInn();
assert.equal(depart(bami, [.68], awaitingPlace), null);
awaitingPlace = game.load(JSON.stringify(awaitingPlace));
assert.equal(awaitingPlace.guestJournals.bami.departureRarity, '희귀');
const beforeRetry = draws;
game.startGuestTrip(bami);
assert.equal(draws, beforeRetry);
assert.equal(game.spawnGuest(), false);
game.GUEST_ADVENTURES.push({ ...incomplete, rarity: '희귀' });
game.startGuestTrip(bami);
assert.equal(awaitingPlace.guestJournals.bami.trip.rarity, '희귀');
assert.equal(awaitingPlace.guestJournals.bami.departureRarity, undefined);
assert.equal(draws - beforeRetry, 2); // The destination and mission were selected; the rarity was retained.
game.GUEST_ADVENTURES.pop();
const withoutLoot = quietInn();
const noLoot = depart(bami, [0, 0, 0], withoutLoot);
queuedRolls = [.99];
game.advance(noLoot.durationMs, true);
assert.deepEqual([noLoot.xp, noLoot.items], [15, {}]);
game.GUEST_ADVENTURES.splice(0, 1, ...originalRoutes);

// Already-departed guests keep their destination and candidate list when a catalogue entry is edited.
const beforeEdit = quietInn();
const inFlight = depart(bami, [0, 0, 0], beforeEdit);
const savedLoot = firstPlace.loot;
firstPlace.loot = {};
const afterEdit = game.load(JSON.stringify(beforeEdit));
queuedRolls = [.999, .999, .999];
game.advance(inFlight.durationMs, false);
assert.deepEqual(afterEdit.guestJournals.bami.items, { gold: 70, 'item-a': 1 });
firstPlace.loot = savedLoot;

// A legacy eight-hour F trip spans the offline cap and multiple reloads. Completion and return are separate.
let travel = quietInn();
const legend = depart(dodoring, [.9995, .99999, 0], travel);
Object.assign(legend, { rarity: '레전드', durationMs: 8 * hour, leftMs: 8 * hour });
const goldBeforeAdventure = travel.gold;
travel = game.load(JSON.stringify(travel));
assert.deepEqual(travel.guestJournals.dodoring.trip, legend);
const beforeCompletion = draws;
game.advance(8 * hour - 1, true);
travel = game.load(JSON.stringify(travel));
assert.equal(draws, beforeCompletion);
assert.equal(travel.guestJournals.dodoring.trip.leftMs, 1);
assert.equal(travel.guestJournals.dodoring.xp, 0);
assert.deepEqual(travel.guestJournals.dodoring.items, {});
assert.equal(game.checkIn(dodoring), false);
queuedRolls = [.99999, .5, 0];
game.advance(1, true);
const afterCompletion = draws;
travel = game.load(JSON.stringify(travel));
game.advance(minute, false);
assert.equal(draws, afterCompletion);
assert.equal(travel.guestJournals.dodoring.xp, 100);
const legendItems = expectedItems({ 일반: 6, 희귀: 2 });
assert.deepEqual(travel.guestJournals.dodoring.items, legendItems);
assert.deepEqual(travel.guestJournals.dodoring.recent, []);
assert.equal(travel.guestJournals.bami.xp, 0);
assert.deepEqual(travel.guestWorld.items, {});
assert.equal(travel.gold, goldBeforeAdventure);
assert.equal(game.checkIn(dodoring), true);
assert.deepEqual(game.load(JSON.stringify(travel)).guestJournals.dodoring.recent,
  [{ name: allTiers.name, durationMs: 8 * hour, regionId: 'b', placeId: 'b1', rarity: '레전드', xp: 100,
    items: legendItems, itemNames: { 'common-sample': '일반 시험품', 'rare-sample': '희귀 시험품' },
    itemGrades: { 'common-sample': '일반', 'rare-sample': '희귀' } }]);

// A trip from an older save keeps the duration and rewards set when it started.
for (const metadata of [{}, { placeId: 'b1', rarity: '레전드' }]) {
  const old = quietInn();
  prepareReturn(old, dodoring);
  const oldTrip = { id: allTiers.id, name: allTiers.name, durationMs: minute, leftMs: minute, xp: 8, items: { gold: 9 }, ...metadata };
  old.guestJournals.dodoring.trip = oldTrip;
  const priorRecord = { name: '이전 모험', durationMs: minute, ...metadata };
  old.guestJournals.dodoring.recent = [priorRecord];
  const loaded = game.load(JSON.stringify(old));
  assert.deepEqual(loaded.guestJournals.dodoring.trip, oldTrip);
  assert.deepEqual(loaded.guestJournals.dodoring.recent, [priorRecord]);
  const title = '이전 모험' + (metadata.rarity ? '(레전드)' : '');
  assert.equal(game.formatTripReport(priorRecord), title);
  assert.deepEqual(game.formatTripReport(priorRecord, undefined, (place, result) => [place, result]), [title, '']);
  game.advance(minute, false);
  assert.equal(loaded.guestJournals.dodoring.xp, 0);
  assert.deepEqual(loaded.guestJournals.dodoring.items, { gold: 9 });
}
game.GUEST_ADVENTURES.push({ id: 'f-event', name: '검사용 이벤트', rank: 'F', durationMs: minute, xp: 7,
  items: { token: 1 }, event: s => s.guestWorld.unlocks.includes('event:test') });
const withEvent = quietInn();
withEvent.guestWorld.unlocks.push('event:test');
const special = depart(bami, [0], withEvent);
assert.deepEqual([special.id, special.durationMs, special.xp, special.items], ['f-event', minute, 7, { token: 1 }]);
game.GUEST_ADVENTURES.length = 0;

// A separate rank exercises custom quest rewards, return gifts and invitations.
const fixtureRank = 'test-rank';
game.GUEST_GROWTH[fixtureRank] = { coefficient: 10, perHour: 0 };
const customRule = { chance: 100, minutes: 135, xp: 191100, itemRanges: { 일반: [1, 1], 희귀: [2, 2] } };
game.GUEST_ADVENTURE_RULES[fixtureRank] = { 일반: customRule };
game.GUEST_VISIT_RANK_WEIGHTS[fixtureRank] = 1;
for (const guest of [dodoring, bami]) guest.adventureRank = fixtureRank;
const invitee = { id: 'test-companion', name: '검사용 동료', adventureRank: fixtureRank,
  lodging: { ...bami.lodging, byInvitation: true } };
game.GUESTS.push(invitee);
const outing = {
  id: 'test-trip', name: '검사용 모험', rank: fixtureRank, placeId: 'test-place', rarity: '일반', durationMs: 2 * hour + 15 * minute,
  xp: customRule.xp, items: { gold: 8, souvenir: 2 },
  loot: { 일반: [{ id: 'gold', amount: 8 }], 희귀: [{ id: 'gold', amount: 80 }, { id: 'souvenir', name: '기념품' }] },
  gifts: [{ item: 'gold', amount: 3, chanceByHeart: [0, 1] }],
  onReturn: ['country', 'place', 'guest'].map(kind => ({
    kind, id: kind === 'guest' ? invitee.id : 'test', name: '검사용 소식',
    when: (s, guest) => guest.id === dodoring.id && s.affinity[guest.id] >= 2
  }))
};
const otherRankEvent = { ...outing, id: 'other-event', rank: 'test-other', event: () => true };
const eventTrip = { ...outing, id: 'test-event', event: s => s.guestWorld.unlocks.includes('country:test') };
game.ATLAS_PLACES.push({ id: 'test', name: '검사용 마을', x: 130, y: 85, area: 'M120 80h20v10h-20z' });
game.GUEST_ADVENTURES.push(otherRankEvent, { ...outing, id: 'wrong-rank', rank: 'test-other' }, eventTrip, outing);
let journey = quietInn();
assert.deepEqual(game.visibleAtlasPlaces(journey).map(p => p.name), ['모량여관', '네이처 마을', '숲 입구']);
const otherUnlocks = { ...journey, guestWorld: { ...journey.guestWorld, unlocks: ['place:test', 'guest:test'] } };
assert.deepEqual(game.visibleAtlasPlaces(otherUnlocks).map(p => p.id), ['inn', 'nature', 'forest_gate']);
assert.equal(game.checkIn(invitee), false);
firstRoom(dodoring);
game.advance(journey.guests[0].left, false);
const firstRoomIncome = journey.gold;
assert.equal(journey.guestJournals.dodoring.trip.id, outing.id);
assert.equal(game.checkIn(dodoring), false);
game.advance(outing.durationMs - 1, true);
journey = game.load(JSON.stringify(journey));
assert.equal(journey.guestJournals.dodoring.xp, 0);
assert.equal(journey.guestJournals.dodoring.trip.leftMs, 1);
firstRoom(bami);
// Even a second grade offering its own gold amount must spend both of its slots on souvenirs.
queuedRolls = [0, 0, 0, 0, 0];
game.advance(1, false);
assert.equal(journey.guestLevels.dodoring, 40);
assert.equal(journey.evolution.dodoring, 1);
assert.deepEqual(journey.guestJournals.dodoring.items, outing.items);
assert.deepEqual(journey.guestJournals.dodoring.recent, []);
assert.equal(game.checkIn(dodoring), false);
assert.equal(journey.gold, firstRoomIncome);
game.advance(journey.guests[0].left, false);
const roomIncome = journey.gold;
const beforeReturn = JSON.stringify(journey);
assert.equal(game.checkIn(dodoring), true); // The low-affinity return brings no presents or unlocks.
assert.equal(journey.gold, roomIncome);
assert.deepEqual(journey.guestWorld.unlocks, []);

journey = game.load(beforeReturn);
journey.affinity.dodoring = 2;
roll = 0.49;
assert.equal(spawnRoom(), true);
assert.equal(journey.evolution.dodoring, 1);
assert.deepEqual(journey.guestJournals.dodoring.recent, [{ name: outing.name, durationMs: outing.durationMs, placeId: outing.placeId, rarity: outing.rarity,
  xp: customRule.xp/10, items: { gold: 8, souvenir: 2 }, itemNames: { souvenir: '기념품' }, itemGrades: { souvenir: '희귀' }, gift: 'souvenir' }]);
assert.deepEqual(journey.guestJournals.dodoring.items, { gold: 5, souvenir: 1 });
assert.equal(journey.gold, roomIncome + 3);
assert.deepEqual(journey.guestWorld.items, { souvenir: 1 });
assert.deepEqual(journey.guestWorld.itemGrades, { souvenir: '희귀' });
roll = 0.5;
assert.deepEqual(journey.guestWorld.unlocks, ['country:test', 'place:test', 'guest:test-companion']);
assert.deepEqual(game.visibleAtlasPlaces(journey).map(p => p.id), ['inn', 'nature', 'forest_gate', 'test']);
assert.deepEqual(journey.guests.map(g => g.characterId), ['dodoring']);
assert.deepEqual(journey.guestWorld.invitations, [invitee.id]);
journey = game.load(JSON.stringify(journey));
assert.deepEqual(game.visibleAtlasPlaces(journey).map(p => p.id), ['inn', 'nature', 'forest_gate', 'test']);
game.ATLAS_PLACES.pop();
assert.equal(game.checkIn(dodoring), false);
assert.equal(journey.gold, roomIncome + 3);
game.advance(journey.guests[0].left, false);
assert.equal(journey.guestJournals.dodoring.trip.id, eventTrip.id);
const remainingTrip = journey.guestJournals.bami.trip.leftMs;
assert.ok(remainingTrip > 0);
assert.equal(game.spawnGuest(), false);
game.advance(remainingTrip, false);
assert.equal(game.spawnGuest(), true);
assert.deepEqual(journey.guests.map(g => g.characterId), [bami.id]);
assert.equal(game.spawnGuest(), false);
assert.equal(journey.discovered.includes(invitee.id), false);
game.startGuestTrip(invitee);
assert.equal(journey.guestJournals[invitee.id].trip, null);
game.advance(journey.guests[0].left, true);
firstRoom(invitee); // The companion's own event has now finished.
assert.deepEqual(journey.guests.map(g => g.characterId), [invitee.id]);
assert.deepEqual(journey.guestWorld.invitations, []);
journey = game.load(beforeReturn);
journey.inn = 2;
journey.affinity.dodoring = 2;
assert.equal(spawnRoom(0, 0), true);
assert.deepEqual(journey.guests.map(g => g.characterId), [dodoring.id]);
assert.deepEqual(journey.guestWorld.invitations, [invitee.id]);

// Four genuine round trips, including an absence longer than the inn's offline simulation cap.
customRule.minutes = 480;
customRule.xp = 1500000;
const frequent = quietInn();
for (let i = 1; i <= 4; i++) {
  const route = { ...outing, id: 'loop-' + i, name: '검사용 기록 ' + i, durationMs: 8 * hour };
  game.GUEST_ADVENTURES.splice(0, game.GUEST_ADVENTURES.length, route);
  if (i === 1) firstRoom(dodoring);
  game.advance(frequent.guests[0].left + 8 * hour, true);
  assert.equal(game.checkIn(dodoring), true);
}
assert.deepEqual(frequent.guestJournals.dodoring.recent.map(r => r.name), ['검사용 기록 4', '검사용 기록 3', '검사용 기록 2']);
assert.ok(frequent.guestJournals.dodoring.recent.every(r => r.durationMs === 8 * hour));
assert.equal(frequent.guestJournals.dodoring.xp, 4 * customRule.xp/10);
assert.ok(frequent.guestLevels.dodoring >= 155);
assert.equal(frequent.evolution.dodoring, 1);
frequent.affinity.dodoring = 4;
game.advance(1000, false);
assert.equal(frequent.evolution.dodoring, 1);
frequent.evolution.dodoring = 2; // An earned second star still uses the common third-star gate.
game.advance(1000, false);
assert.equal(frequent.evolution.dodoring, 2); // No silent promotion in the middle of a stay.
assert.equal(frequent.dodoringEvolutionCue, '');
assert.deepEqual(frequent.guestJournals.bami.recent, []);
const previousItems = { ...frequent.guestJournals.dodoring.items };
customRule.minutes = 1;
customRule.itemRanges = {};
game.GUEST_ADVENTURES.splice(0, 1, { ...outing, items: {}, durationMs: minute, onReturn: [],
  gifts: outing.gifts.map(gift => ({ ...gift, chanceByHeart: [1, 1, 1, 1, 1] })) });
game.advance(frequent.guests[0].left + minute, false);
const beforeGift = frequent.gold;
game.checkIn(dodoring);
assert.equal(frequent.dodoringEvolutionCue, '3-approach');
game.finishDodoringEvolution();
assert.equal(frequent.evolution.dodoring, 3);
assert.equal(frequent.stats.adv, 5);
assert.equal(frequent.gold, beforeGift + 3);
assert.equal(frequent.guestJournals.dodoring.items.gold, previousItems.gold - 3);
assert.equal(frequent.guestJournals.dodoring.items.souvenir, previousItems.souvenir);
assert.deepEqual(frequent.guestWorld.items, {});
game.GUEST_ADVENTURES.length = 0;
delete game.GUEST_ADVENTURE_RULES[fixtureRank];
delete game.GUEST_VISIT_RANK_WEIGHTS[fixtureRank];
delete game.GUEST_GROWTH[fixtureRank];
for (const guest of [dodoring, bami]) guest.adventureRank = 'F';

// A card, an invitation and visits from an old save cannot stand in for the guest's debut.
const testEvent = { id: 'gate-trip', name: '검사용 여정', rank: 'F', durationMs: minute, xp: 3, items: {}, event: () => true };
game.GUEST_ADVENTURES.push(testEvent);
for (const [eventDone, registered] of [[false, false], [false, true], [true, false]]) {
  const blocked = quietInn();
  prepareReturn(blocked, bami);
  if (!eventDone) blocked.guestWorld.introduced = [];
  if (!registered) blocked.discovered = [];
  blocked.guestWorld.introduced.push(dodoring.id);
  blocked.discovered.push(dodoring.id);
  blocked.seen[bami.name] = 4;
  blocked.guestWorld.unlocks.push('guest:bami');
  blocked.guestWorld.invitations.push(bami.id);
  const loaded = game.load(JSON.stringify(blocked));
  assert.equal(loaded.openingCue, '');
  const before = draws;
  assert.equal(game.spawnGuest(), false);
  assert.equal(game.checkIn(bami), false);
  loaded.guestJournals.bami.trip.leftMs = 1;
  game.advance(1, true);
  assert.equal(loaded.guestJournals.bami.trip.leftMs, 1);
  loaded.guestJournals.bami.trip = null;
  game.startGuestTrip(bami);
  assert.equal(loaded.guestJournals.bami.trip, null);
  assert.equal(draws, before);
}
const legacyRoster = quietInn();
legacyRoster.discovered.push(dodoring.id, bami.id);
legacyRoster.seen = { 도도링: 2, 바미: 7 };
delete legacyRoster.guestWorld.introduced;
for (const [openingCue, introduced] of [['card', []], ['offer-news', []], ['short-rest', []], ['', [dodoring.id]]]) {
  const loaded = game.load(JSON.stringify({ ...legacyRoster, openingCue }));
  assert.equal(loaded.openingCue, openingCue);
  assert.deepEqual(loaded.guestWorld.introduced, introduced);
  assert.equal(loaded.seen[bami.name], 7);
  assert.ok(loaded.discovered.includes(bami.id));
}
const partialOpening = game.load(JSON.stringify({ ...legacyRoster, guestWorld: { introduced: [] } }));
assert.equal(partialOpening.openingCue, 'card');
assert.deepEqual(partialOpening.guestWorld.introduced, []);
const oldBamiStay = { id: 7, name: bami.name, total: 5 * minute, left: minute, seed: 1 };
const oldBami = game.load(JSON.stringify({ ...legacyRoster, guests: [oldBamiStay] }));
assert.equal(oldBami.guests[0].left, minute);
game.advance(minute, true);
assert.equal(oldBami.guestJournals.bami.trip, null);
assert.ok(!oldBami.guestWorld.introduced.includes(bami.id));
const debut = quietInn();
game.completeGuestIntroduction(bami); // An authored event may end outside the inn.
assert.deepEqual(debut.discovered, [bami.id]);
assert.deepEqual(debut.guestWorld.introduced, [bami.id]);
assert.equal(debut.guestJournals.bami.trip.id, testEvent.id);
assert.equal(game.spawnGuest(), false);
game.advance(minute, false);
assert.equal(spawnRoom(), true);
assert.equal(debut.guestJournals.bami.recent.length, 1);
game.GUEST_ADVENTURES.length = 0;

// Visit scenarios use temporary services and tastes only in this test process.
const third = { id: 'queue-fixture', name: '검사용 손님', adventureRank: 'F', lodging: { ...bami.lodging } };
game.GUESTS.push(third);
function hotel(rooms = 2, count = 1) {
  queuedRolls = []; roll = .99;
  for (const guest of [dodoring, bami, third]) {
    guest.likes = []; guest.dislikes = []; guest.lodging.food = 2;
  }
  const services = 'abcde'.slice(0, count).split('').map((id, index) => ({
    id, name: '검사용 ' + id, capacity: 1, durationMs: 10000, price: 17 + index
  }));
  game.INN_SERVICES.splice(0, game.INN_SERVICES.length, ...services);
  const state = quietInn(rooms);
  state.dodoringLetter = 'read'; // These scenarios exercise regular return visits.
  state.discovered.push(dodoring.id); state.guestWorld.introduced.push(dodoring.id);
  if (rooms >= 2) {
    game.completeGuestIntroduction(bami);
    game.completeGuestIntroduction(puru);
  }
  return state;
}
const load = state => game.load(JSON.stringify(state));
function lodge(state, guest, durationRoll = 0, firstExtra = .99, ...otherRolls) {
  prepareReturn(state, guest);
  queuedRolls = [durationRoll, .99, firstExtra, ...otherRolls];
  assert.equal(game.checkIn(guest), true);
  return state.guests.find(stay => stay.characterId === guest.id);
}
function dayVisit(state, guest, service, nextRoll) {
  prepareReturn(state, guest);
  queuedRolls = [.99, nextRoll];
  assert.equal(game.checkIn(guest, service), true);
  return state.guests.find(stay => stay.characterId === guest.id);
}

// Return reports stay visible without adding a guestbook dot. Legacy flags can include trip alerts.
{
  let inn = hotel();
  lodge(inn, dodoring);
  assert.equal(inn.guestJournals.dodoring.recent.length, 1);
  assert.equal(game.unreadEntry(inn, 'notes', dodoring.id), false);
  assert.equal(game.unreadEntry(inn, 'notes', bami.id), true);

  delete inn.guestWorld.notesWithoutTrips;
  inn.guestWorld.unread.notes.push(dodoring.id);
  inn = load(inn);
  assert.equal(inn.guestJournals.dodoring.recent.length, 1);
  assert.equal(game.unreadEntry(inn, 'notes', dodoring.id), false);
  assert.equal(game.unreadEntry(inn, 'notes', bami.id), true);

  dodoring.likes = ['service:a'];
  game.discoverPreference(dodoring, 'service:a', inn);
  assert.equal(game.unreadEntry(load(inn), 'notes', dodoring.id), true);
}

// The level-two meeting interrupts the real construction deadline online and after a long absence.
for (const absence of [1, 13 * hour]) {
  let s = hotel(1);
  const stay = lodge(s, dodoring);
  const service = game.INN_SERVICES[0];
  service.durationMs = 3 * minute;
  // An older save could already have admitted a service guest at level one.
  s.discovered.push(third.id);
  s.guestWorld.introduced.push(third.id);
  s.guests.push({id:s.gid++,characterId:third.id,kind:'service',total:service.durationMs,left:service.durationMs,
    extraRolls:1,wantsService:false,service:{id:service.id,until:service.durationMs}});
  s.gold = 500;
  assert.ok(game.upgradeInn());
  game.advance(minute - 1, false);
  assert.deepEqual([s.inn, s.bamiCue, s.discovered.includes(bami.id)], [1, '', false]);
  assert.equal(game.advance(absence, absence > 1).ms, 1);
  assert.deepEqual([s.inn, s.t, s.buildEnd, s.bamiCue, s.newGuestNotice], [2, minute, 0, 'walk-in', '']);
  assert.deepEqual(s.guests.map(g => g.left), [stay.total - minute, 2 * minute]);
  const paused = JSON.stringify(s);
  assert.equal(game.advance(24 * hour, true).ms, 0);
  assert.equal(JSON.stringify(s), paused);
  for (const cue of game.BAMI_CUES) {
    s.bamiCue = cue.id;
    s = load(s);
    assert.equal(s.bamiCue, cue.id);
    assert.equal(s.discovered.includes(bami.id), false);
    assert.deepEqual(s.guests.map(g => g.left), [stay.total - minute, 2 * minute]);
    assert.equal(game.advance(minute, false).ms, 0);
  }
  game.GUEST_ADVENTURES.push(testEvent);
  game.finishGuestDebut('bami');
  assert.deepEqual([s.bamiCue, s.newGuestNotice, s.guests.length, s.seen[bami.name], s.gold], ['', 'bami', 2, 1, 0]);
  assert.deepEqual(s.discovered.filter(id => id === bami.id), [bami.id]);
  assert.deepEqual(s.guestWorld.introduced.filter(id => id === bami.id), [bami.id]);
  assert.equal(s.guestJournals.bami.trip.id, testEvent.id);
  s = load(s);
  assert.equal(s.newGuestNotice, 'bami');
  game.advance(1000, false);
  assert.equal(s.guestJournals.bami.trip.leftMs, minute - 1000);
  s.newGuestNotice = '';
  game.finishGuestDebut('bami');
  assert.deepEqual([s.bamiCue, s.newGuestNotice, s.guestJournals.bami.trip.leftMs], ['', '', minute - 1000]);
  game.GUEST_ADVENTURES.length = 0;
}

// A checkout due at completion settles once, while a journey that is still underway stays frozen.
let boundary = hotel(1);
const stayAtExpansion = lodge(boundary, dodoring, .999999);
stayAtExpansion.left = minute;
prepareReturn(boundary, third, 3 * minute);
boundary.guestJournals[third.id].trip.durationMs = 3 * minute;
boundary.gold = 500;
assert.ok(game.upgradeInn());
game.advance(2 * minute, false);
assert.deepEqual([boundary.gold, boundary.stats.guests, boundary.guests.length, boundary.guestJournals[third.id].trip.leftMs], [30, 1, 0, 2 * minute]);
boundary = load(boundary);
game.advance(8 * hour, true);
assert.equal(boundary.guestJournals[third.id].trip.leftMs, 2 * minute);
game.finishGuestDebut('bami');
game.advance(minute, false);
assert.deepEqual([boundary.gold, boundary.stats.guests, boundary.guestJournals[third.id].trip.leftMs], [30, 1, minute]);

// A former save that has passed the expansion gets the debut once, even if it owned an early card.
const earlier = hotel(1);
earlier.discovered.push(bami.id);
earlier.inn = 3;
delete earlier.bamiCue;
delete earlier.newGuestNotice;
let migrated = load(earlier);
assert.deepEqual([migrated.bamiCue, migrated.newGuestNotice], ['walk-in', '']);
game.finishGuestDebut('bami');
migrated.newGuestNotice = '';
migrated = load(migrated);
assert.deepEqual([migrated.bamiCue, migrated.newGuestNotice, migrated.discovered.filter(id=>id===bami.id).length], ['', '', 1]);

// The bulletin board has its own purchase and deadline, including on pre-construction saves.
const lockedSite = hotel(1);
lockedSite.gold = 800;
assert.equal(game.startBoardConstruction(), false);
assert.equal(game.upgradeInn(), true);
game.advance(minute, false);
assert.equal(lockedSite.gold, 300);
assert.equal(game.startBoardConstruction(), false); // Bami owns the scene.
game.finishGuestDebut('bami');
const oldSite = hotel(2);
oldSite.gold = 0;
delete oldSite.boardBuilt;
delete oldSite.boardBuildEnd;
let site = load(oldSite);
assert.deepEqual([site.boardBuilt, site.boardBuildEnd], [false, 0]);
assert.equal(game.startBoardConstruction(), true);
assert.deepEqual([site.gold, site.boardBuildEnd - site.t, site.buildEnd], [0, minute, 0]);
site.gold = 350;
assert.equal(game.startBoardConstruction(), false);
const paidSite = JSON.stringify(site);
game.advance(35000, false);
site = load(site);
assert.equal(site.boardBuildEnd - site.t, 25000);
game.advance(25000 - 1, true);
assert.equal(site.boardBuilt, false);
game.advance(1, false);
site = load(site);
assert.deepEqual([site.boardBuilt, site.boardBuildEnd, site.inn, site.gold], [true, 0, 2, 350]);
assert.equal(game.startBoardConstruction(), false);
site = game.load(paidSite);
game.advance(12 * hour, true);
assert.deepEqual([site.boardBuilt, site.boardBuildEnd, site.gold], [true, 0, 350]);
assert.equal(site.log.filter(entry => entry.text === '마을 게시판이 완공됐어요.').length, 1);
assert.deepEqual(site.buildNotices, ['board']);

// Restoring overdue work also records its completion, in deadline order, exactly once.
const overdueConstruction = hotel(2);
Object.assign(overdueConstruction, {t:hour, boardBuilt:false, boardBuildEnd:hour-1, buildEnd:hour});
delete overdueConstruction.buildNotices;
let restoredBuildings = load(overdueConstruction);
assert.deepEqual(restoredBuildings.buildNotices, ['board','inn:3']);
assert.equal(restoredBuildings.inn, 3);
assert.deepEqual([restoredBuildings.shopWelcomePending,restoredBuildings.costume.tickets],[true,1]);
restoredBuildings = load(restoredBuildings);
assert.deepEqual([restoredBuildings.shopWelcomePending,restoredBuildings.costume.tickets],[true,1]);
assert.deepEqual(restoredBuildings.buildNotices, ['board','inn:3']);
restoredBuildings.buildNotices = ['inn:3','spring','inn:80','inn:3'];
assert.deepEqual(load(restoredBuildings).buildNotices, ['inn:3']);
delete restoredBuildings.buildNotices;
assert.deepEqual(load(restoredBuildings).buildNotices, []);

// Round the whole room stay once and collect only at checkout, even across reloads.
{
  const s = hotel(2);
  const stay = lodge(s, bami);
  const due = elapsed => game.visitBill({...stay, left: stay.total - elapsed});
  assert.deepEqual(due(0), {room:0, services:0, total:0});
  assert.deepEqual(due(10*minute), {room:6, services:0, total:6});
  assert.deepEqual(due(10*minute+1), {room:12, services:0, total:12});
  s.inn = 3;
  stay.left = stay.total - 20*minute;
  stay.serviceFees = 5;
  stay.service = {id:'hot-spring', started:10*minute, until:40*minute, ratePerBlock:5};
  assert.deepEqual(game.visitBill(stay), {room:12, services:10, total:22});
  const later = due(20*minute+1);
  assert.deepEqual(later, {room:18, services:15, total:33});
  const longerStay = {...stay, total:stay.total+hour, left:stay.left+hour-1,
    service:{...stay.service, until:50*minute}};
  assert.deepEqual(game.visitBill(longerStay), later);
  assert.deepEqual(game.visitBill({...stay, kind:'service', service:null, wantsService:true}),
    {room:0, services:5, total:5});
  assert.deepEqual(game.visitBill({...stay, kind:'service'}), {room:0, services:10, total:10});
  assert.deepEqual(game.visitBill({...stay, service:{id:'flat', until:40*minute}, serviceFees:17}),
    {room:12, services:17, total:29});
  s.dodoringLetter='staying';
  assert.deepEqual(game.visitBill({...stay, characterId:'dodoring'}), {room:0, services:0, total:0});
  assert.equal(s.gold, 0);
}
function durationRollFor(minutes, level) {
  const maxMinutes = 30 * (level + 1);
  return (minutes - 30 + .5) / (maxMinutes - 30 + 1);
}
for (const [level, minutes, bill] of [[1, 30, 15], [1, 31, 20], [1, 37, 20], [1, 40, 20],
  [1, 41, 25], [1, 60, 30], [2, 67, 42], [2, 90, 54], [3, 107, 77], [3, 120, 84],
  [4, 60, 48], [4, 67, 56], [4, 150, 120], [5, 180, 162], [6, 210, 189]]) {
  let s = hotel(level);
  if (level >= 4) s.guestWorld.merchantGuide = 'read';
  const stay = lodge(s, dodoring, durationRollFor(minutes, level));
  assert.equal(stay.total, minutes * minute);
  game.advance(stay.total - 1, true);
  assert.deepEqual([s.gold, s.stats.earned], [0, 0]);
  s = load(s);
  game.advance(1, false);
  assert.deepEqual([s.gold, s.stats.earned, s.stats.guests], [bill, bill, 1]);
  s = load(s);
  game.advance(minute, true);
  assert.deepEqual([s.gold, s.stats.earned, s.stats.guests], [bill, bill, 1]);
}

// The second guest waits for construction. Only the guest entering the new room pays six.
let expanding = hotel(1);
lodge(expanding, dodoring, durationRollFor(47, 1));
prepareReturn(expanding, bami);
assert.equal(spawnRoom(0, 0), false);
expanding.gold = 500;
assert.ok(game.upgradeInn());
expanding = load(expanding);
game.advance(minute - 1, false);
assert.equal(game.occupiedRooms(), 1);
assert.deepEqual(expanding.guestWorld.waiting, [{id:bami.id,kind:'room',misses:0,awaitingSeat:true}]);
queuedRolls = [0,0,durationRollFor(47, 2), .99, .99];
game.advance(1, false);
assert.equal(expanding.inn, 2);
assert.equal(game.occupiedRooms(), 2);
assert.deepEqual(expanding.guests.map(g => [g.characterId, g.roomRate]), [[dodoring.id, 5], [bami.id, 6]]);
expanding = load(expanding);
game.advance(expanding.guests[0].left, true);
assert.deepEqual([expanding.gold, expanding.guests[0].left], [25, minute]);
game.advance(minute, true);
assert.deepEqual([expanding.gold, expanding.stats.earned, expanding.stats.guests], [55, 55, 2]);

// At completion only new arrivals can draw a two-hour stay and pay the level-three rate.
{
  let inn = hotel(2, 0);
  lodge(inn, dodoring, .999999);
  lodge(inn, bami, .999999);
  inn.gold = 1000;
  assert.ok(game.upgradeInn());
  game.advance(10 * minute, true);
  lodge(inn, puru, .999999);
  inn = load(inn);
  assert.deepEqual(inn.guests.map(stay => [stay.roomRate, stay.total, stay.left]),
    [[6, 90*minute, 80*minute], [6, 90*minute, 80*minute], [7, 2*hour, 2*hour]]);
  prepareReturn(inn, dor);
  assert.equal(game.checkIn(dor), false);
  game.advance(80*minute, true);
  assert.deepEqual([inn.gold, game.occupiedRooms()], [108, 1]);
  assert.ok(game.checkIn(dor));
}

// Five valid reservations from an earlier level-three save survive reload and settle once.
{
  let inn = hotel(3, 0);
  const guests = [dodoring, bami, puru, haeba, dor];
  inn.discovered = guests.map(guest => guest.id);
  inn.guestWorld.introduced = [...inn.discovered];
  inn.guests = guests.map((guest, index) => ({
    characterId:guest.id, total:3*hour, left:(index+1)*minute, roomRate:6
  }));
  const newRateBookings = inn.guests.map(stay => ({...stay, roomRate:7}));
  assert.equal(load({...inn, guests:newRateBookings}).guests.length, 3);
  inn = load(inn);
  assert.equal(game.occupiedRooms(), 5);
  game.advance(minute, true);
  inn = load(inn);
  assert.equal(game.occupiedRooms(), 4);
  prepareReturn(inn, dodoring);
  assert.equal(game.checkIn(dodoring), false);
  game.advance(minute, true);
  assert.equal(game.occupiedRooms(), 3);
  assert.equal(game.checkIn(dodoring), false);
  game.advance(minute, true);
  assert.ok(game.checkIn(dodoring));
  assert.equal(inn.guests.find(stay => stay.characterId===dodoring.id).roomRate, 7);
  game.advance(2 * minute, true);
  assert.deepEqual([inn.gold, inn.stats.guests, game.occupiedRooms()], [5*108, 5, 1]);
}

// A waiting guest can take the first room just before construction finishes in the same tick.
const earlyAdmission = hotel(1);
const departing = lodge(earlyAdmission, dodoring);
game.advance(departing.left - (minute - 1), true);
prepareReturn(earlyAdmission, bami);
assert.equal(spawnRoom(0, 0), false);
earlyAdmission.gold = 500;
assert.ok(game.upgradeInn());
const roomWalks = [];
game.advance(minute, false, roomWalks);
assert.deepEqual(roomWalks.map(({stay, entering}) => [stay.characterId, entering]), [[dodoring.id, false], [bami.id, true]]);
assert.equal(earlyAdmission.inn, 2);
assert.deepEqual(earlyAdmission.guests.map(g => [g.characterId, g.roomRate]), [[bami.id, 5]]);

// Both rooms turn over and settle once during an absence longer than the simulation cap.
const away = hotel(1);
lodge(away, dodoring, .999999);
prepareReturn(away, bami);
assert.equal(spawnRoom(0, 0), false);
away.gold = 500;
assert.ok(game.upgradeInn());
queuedRolls = [0,0,.999999, .99, .99];
const offlineWalks = [];
game.advance(7 * hour, true, offlineWalks);
assert.deepEqual(offlineWalks, []);
assert.deepEqual([away.guests.length, away.stats.guests, away.gold], [0, 2, 30+54]);

// A booking saved before timed rates keeps its flat price and its accumulated service charges.
let flat = hotel(2);
const flatStay = lodge(flat, bami);
delete flatStay.roomRate;
flatStay.pay = 23;
flatStay.serviceFees = 17;
flat = load(flat);
assert.deepEqual(game.visitBill(flat.guests[0]), {room:23, services:17, total:40});
game.advance(flat.guests[0].left, true);
assert.deepEqual([flat.gold, flat.stats.earned], [40, 40]);

// Room seekers keep their purpose; waiting for a full room never counts as a missed draw.
let line = hotel(1);
const host = lodge(line, dodoring);
for (const guest of [bami, third]) {
  prepareReturn(line, guest);
  queuedRolls = [0, 0, .499999];
  assert.equal(game.spawnGuest(), false);
}
assert.deepEqual(line.guestWorld.waiting, [bami,third].map(g=>({id:g.id,kind:'room',misses:0,awaitingSeat:true})));
assert.equal(line.seen[bami.name], undefined);
assert.equal(line.guestJournals.bami.recent.length, 0);
const beforeWaiting = draws;
line = load(line);
assert.equal(game.spawnGuest(), false);
assert.equal(draws, beforeWaiting);
queuedRolls=[0,0];
game.advance(host.left, true);
assert.deepEqual(line.guests.map(stay=>stay.characterId), [bami.id]);
assert.deepEqual(line.guestWorld.waiting, [{id:third.id,kind:'room',misses:1,awaitingSeat:true}]);
assert.equal(line.guestJournals.bami.recent.length, 1);

// A day visitor waits for an available facility even while there is room in the inn.
let splitLine = hotel();
const shop = game.INN_SERVICES[0];
let open = false;
shop.available = () => open;
prepareReturn(splitLine, bami); queuedRolls = [.5];
assert.equal(game.spawnGuest(), false);
assert.equal(game.occupiedRooms(), 0);
prepareReturn(splitLine, dodoring);
assert.equal(spawnRoom(), true);
assert.deepEqual(splitLine.guestWorld.waiting, [{id:bami.id,kind:'service',misses:0,awaitingSeat:true}]);
splitLine = load(splitLine);
open = true; game.advance(1, false);
assert.equal(splitLine.guests[1].service.id, shop.id);
assert.equal(game.occupiedRooms(), 2);
assert.deepEqual(splitLine.guestWorld.waiting, []);
assert.equal(splitLine.guestJournals.bami.recent.length, 1);

// With many finished adventurers, the 21st eligible draw is guaranteed, including after reload.
{
  const crowd=Array.from({length:23},(_,i)=>({id:'visitor-'+i,name:'손님 '+i,adventureRank:'F',lodging:{...bami.lodging}}));
  game.GUESTS.push(...crowd);
  let inn=hotel(1);
  const service=game.INN_SERVICES[0];
  service.durationMs=1;
  for(const guest of crowd)prepareReturn(inn,guest,1);
  game.advance(1,false);
  assert.equal(inn.guestWorld.waiting.length,23);
  assert.ok(inn.guestWorld.waiting.every(entry=>entry.kind==='service'&&entry.misses===0));
  assert.equal(inn.guests.length,0);
  for(let turn=0;turn<19;turn++){
    queuedRolls=[0,0,0,.99,.99];
    assert.ok(game.spawnGuest());
    assert.equal(inn.guests[0].characterId,crowd[turn].id);
    assert.ok(inn.guestWorld.waiting.every(entry=>entry.misses===turn+1));
    game.advance(1,false);
  }
  const beforePromotion=JSON.stringify(inn);
  for(const [tieA,tieB,first] of [[.99,.99,20],[0,0,21],[0,.99,22]]){
    inn=game.load(beforePromotion);
    queuedRolls=[0,0,0,.99,.99,tieA,tieB];
    assert.ok(game.spawnGuest());
    assert.equal(inn.guests[0].characterId,crowd[19].id);
    game.advance(1,false);
    const newcomers=[bami,dodoring];
    for(const guest of newcomers)prepareReturn(inn,guest);
    queuedRolls=[];roll=.99;game.classifyReturns();
    // One more guest becomes guaranteed on the following draw and must stay behind the earlier ties.
    inn.guestWorld.waiting.find(entry=>entry.id===bami.id).misses=19;
    inn=load(inn);
    assert.equal(inn.guestWorld.waiting.filter(entry=>entry.misses===20).length,3);
    queuedRolls=[0,.99,.99];
    assert.ok(game.spawnGuest());
    assert.equal(inn.guests[0].characterId,crowd[first].id);
    assert.equal(inn.guestWorld.waiting.find(row=>row.id===bami.id).misses,20);
    assert.equal(inn.guestWorld.waiting.find(row=>row.id===dodoring.id).misses,1);
    for(let i=0;i<10;i++)assert.equal(game.spawnGuest(),false);
    assert.equal(inn.guestWorld.waiting.find(row=>row.id===dodoring.id).misses,1);
    game.advance(1,false); // A just-released seat is also awarded to a guaranteed visitor.
    assert.ok(crowd.slice(20).some(g=>g.id===inn.guests[0]?.characterId));
    assert.notEqual(inn.guests[0].characterId,crowd[first].id);
  }
  game.GUESTS.splice(game.GUESTS.indexOf(crowd[0]),crowd.length);
}

// A full service never blocks a free room, even when the service seeker has reached 20 misses.
{
  const inn=hotel(2);
  const service=game.INN_SERVICES[0];
  dayVisit(inn,third,service,.99);
  prepareReturn(inn,bami);prepareReturn(inn,dodoring);
  inn.guestWorld.waiting.push({id:bami.id,kind:'service',misses:20},{id:dodoring.id,kind:'room',misses:0});
  assert.ok(game.spawnGuest());
  assert.ok(inn.guests.some(stay=>stay.characterId===dodoring.id&&stay.kind!=='service'));
  assert.equal(inn.guestWorld.waiting[0].misses,20);
  bami.dislikes=['service:a'];inn.guestJournals.bami.known.push('service:a');
  game.advance(service.durationMs,false);
  assert.equal(inn.guests.find(stay=>stay.characterId===bami.id).service.id,'a');
}
console.log('모험 완료 시 방문 목적 결정, 20회 미선발 우선 방문·동률 무작위·빈자리별 추첨 검사 통과');

// Two short services can fit in one tick. Only crossing the inn door creates a walk.
const quickVisit = hotel(), serviceWalks = [];
game.INN_SERVICES[0].durationMs = 200;
prepareReturn(quickVisit, bami);
quickVisit.guestWorld.waiting.push({id:bami.id,kind:'service',misses:0,awaitingSeat:true});
queuedRolls = [0,0,0,0,0,.99,.99];
const dayVisitChanges = game.advance(1000, false, serviceWalks);
assert.deepEqual([dayVisitChanges.visits, dayVisitChanges.guests], [1, 1]);
assert.deepEqual(serviceWalks.map(({stay, entering}) => [stay.characterId, stay.id, entering]), [[bami.id, 1, true], [bami.id, 1, false]]);
assert.deepEqual([quickVisit.guests.length, quickVisit.stats.guests, quickVisit.gold], [0, 1, 34]);
assert.equal(splitLine.guests[1].serviceFees, 17);

// Two authored but undiscovered tastes still use neutral weights. Each becomes effective independently.
for (const [unlocked, cases] of [
  [[], [[0,'a'],[.199999,'a'],[.2,'b'],[.4,'c'],[.6,'d'],[.8,'e']]],
  [['service:a','service:b'], [[0,'a'],[.299999,'a'],[.3,'b'],[.399999,'b'],[.4,'c'],[.599999,'c'],[.6,'d'],[.8,'e']]],
  [['service:a'], [[.26,'a'],[.28,'b']]]
]) {
  for (const [sample, expected] of cases) {
    const s = hotel(2,5);
    bami.likes = ['service:a']; bami.dislikes = ['service:b'];
    s.guestJournals.bami.known.push(...unlocked);
    prepareReturn(s, bami); queuedRolls = [.5,0,0,sample,.9,.9];
    assert.equal(game.spawnGuest(), true);
    assert.equal(s.guests[0].service.id, expected);
    assert.equal(s.guests[0].kind, 'service');
    assert.equal(s.guests[0].wantsService, false);
    assert.deepEqual(s.guestJournals.bami.known,[...new Set([...unlocked,...('ab'.includes(expected)?['service:'+expected]:[])])]);
  }
}

// Complete a chain at every boundary, including the 10-fold tail, and settle the accumulated bill only once.
const odds = [.1,.05,.025,.01,.001,.0001,.00001,.000001,.0000001];
odds.forEach((chance, step) => assert.ok(Math.abs(game.extraServiceChance(step)-chance)<chance*1e-12));
let chain = hotel();
const repeat = game.INN_SERVICES[0];
dayVisit(chain, bami, repeat, .099999);
for (let step = 1; step < odds.length; step++) {
  assert.equal(chain.guests[0].wantsService, true);
  const before = draws;
  chain = load(chain);
  assert.equal(draws, before);
  queuedRolls = [0, step === odds.length-1 ? game.extraServiceChance(step) : odds[step]*.99];
  game.advance(chain.guests[0].left, true);
  assert.equal(chain.guests[0].extraRolls, step+1);
  assert.equal(chain.guests[0].serviceFees, 17*(step+1));
  assert.equal(chain.gold, 0);
}
assert.equal(chain.guests[0].wantsService, false);
game.advance(chain.guests[0].left, false);
assert.deepEqual([chain.gold,chain.stats.earned,chain.stats.guests,chain.food], [odds.length*17,odds.length*17,1,20]);
chain = load(chain); game.advance(1, false);
assert.equal(chain.gold, odds.length*17);

// An approved day visitor can wait inside between sessions. No choice or fee is repeated while waiting.
let between = hotel();
const facility = game.INN_SERVICES[0];
let seatOpen = true;
facility.available = () => seatOpen;
dayVisit(between, bami, facility, .01);
seatOpen = false;
game.advance(15000, false);
assert.deepEqual([between.guests[0].service, between.guests[0].total, between.guests[0].left], [undefined, 15000, 0]);
assert.equal(game.serviceMood(between.guests[0]), null);
const waitingDraws = draws;
between = load(between);
game.advance(5000, true);
assert.equal(draws, waitingDraws);
assert.equal(between.guests[0].serviceFees, 17);
seatOpen = true;
game.advance(1, false);
assert.equal(between.guests[0].total - between.guests[0].left, 20001);
assert.equal(between.guests[0].serviceFees, 34);
game.advance(between.guests[0].left, true);
assert.deepEqual([between.gold, between.stats.guests], [34, 1]);

// A disliked service halves only the next roll; the ordinary 5% step resumes after a neutral second service.
for (const [sample, pass] of [[.049999,true],[.05,false]]) {
  const s=hotel(2,2);
  bami.dislikes = ['service:a'];
  const stay=dayVisit(s,bami,game.INN_SERVICES[0],sample);
  assert.equal(game.serviceMood(stay),'불만');
  assert.equal(stay.wantsService, pass);
  if(pass){
    queuedRolls=[.9,.04];
    game.advance(stay.left,false);
    assert.equal(stay.service.id,'b');
    assert.equal(game.serviceMood(stay),null);
    assert.equal(stay.wantsService,true);
  }
}

// A room guest reacts while using a facility. Returning to the room ends the reaction.
for(const [taste,mood] of [['likes','기쁨'],['dislikes','불만']]){
  const inn=hotel();
  bami.likes=['service:lodging'];
  bami[taste].push('service:a');
  const stay=lodge(inn,bami,0,0,0,.99);
  assert.equal(game.serviceMood(stay),mood);
  game.advance(stay.service.until,false);
  assert.equal(stay.service,undefined);
  assert.equal(game.serviceMood(stay),null);
}

// A lodging decision is made once even when all services are closed; the room clock always runs.
for (const level of [1,2,3,4,5,6]) for (const [durationRoll,minutes] of [
  [0,30], [.5,30+level*15], [.999999,30+level*30]
]) {
  let s=hotel(level);
  // Avoid unrelated visit-purpose rolls for newly unlocked guests during reload.
  if (level >= 4) s.guestWorld.merchantGuide = 'read';
  for (const guest of game.GUESTS.filter(g => g.joinsQueueOnUnlock)) game.completeGuestIntroduction(guest);
  game.INN_SERVICES[0].available=()=>false;
  const room=lodge(s,bami,durationRoll,.10);
  assert.equal(room.total,minutes*minute);
  assert.equal(room.wantsService,false);
  const before = draws;
  game.INN_SERVICES[0].available=()=>true;
  roll=0;
  game.advance(15*minute,true); s=load(s); game.advance(1000,false);
  assert.equal(draws,before);
  assert.deepEqual([s.guests[0].total,s.guests[0].left,s.guests[0].serviceFees], [minutes*minute,(minutes-15)*minute-1000,undefined]);
}
let timed=hotel(1,2);
let servicesOpen=false;
for(const service of game.INN_SERVICES)service.available=()=>servicesOpen;
const room=lodge(timed,dodoring,.999999,.099999);
assert.equal(room.wantsService,true);
game.advance(hour-25000,true);
timed=load(timed); servicesOpen=true;
queuedRolls=[0,.049999];
game.advance(4000,false);
assert.equal(timed.guests[0].total,hour);
assert.equal(timed.guests[0].left,21000);
assert.equal(timed.guests[0].service.id,'a');
game.INN_SERVICES[1].durationMs=minute;
game.INN_SERVICES[0].price=99;
timed=load(timed);
queuedRolls=[.99,.99];
game.advance(7000,true);
assert.equal(timed.guests[0].service.id,'b');
assert.equal(timed.guests[0].service.until,hour);
assert.equal(timed.guests[0].serviceFees,17+18);
game.advance(14000,true);
assert.deepEqual([timed.guests.length,timed.gold,timed.stats.earned,timed.food], [0,65,65,18]);

// A disliked visitor overrides a success. Lodgers finish their service and return to their own room;
// day visitors finish the current service and leave. Neither loses the time already booked on that service.
for(const lodging of [false,true]){
  let s=hotel();
  bami.dislikes=['guest:dodoring'];
  const stay=lodging?lodge(s,bami,0,0,0,0):dayVisit(s,bami,game.INN_SERVICES[0],0);
  assert.ok(stay.wantsService);
  game.advance(3000,false);
  lodge(s,dodoring);
  assert.equal(stay.service.until,10000);
  assert.equal(stay.wantsService,false);
  assert.equal(stay.company,lodging?'roomOnly':'lastService');
  assert.equal(game.serviceMood(stay),null);
  if(lodging)assert.equal(stay.total,30*minute);
  s=load(s);
  game.advance(6999,false);
  assert.equal(s.guests[0].service.id,'a');
  game.advance(1,false);
  if(lodging){
    assert.equal(s.guests[0].service,undefined);
    assert.equal(game.occupiedRooms(),2);
    assert.equal(s.guests[0].left,30*minute-10000);
    assert.equal(s.gold,0);
    game.advance(s.guests[0].left,true);
    assert.deepEqual([s.gold,s.stats.guests], [18+17,1]);
  }else{
    assert.deepEqual(s.guests.map(g=>g.characterId),[dodoring.id]);
    assert.deepEqual([s.gold,s.stats.guests],[17,1]);
  }
}
const blockedRoom=hotel();
let available=false;
game.INN_SERVICES[0].available=()=>available;
bami.dislikes=['guest:dodoring'];
const resting=lodge(blockedRoom,bami,.5,.01);
assert.equal(resting.wantsService,true);
lodge(blockedRoom,dodoring);
available=true; roll=0; game.advance(30*minute,true);
assert.deepEqual([resting.company,resting.service,resting.serviceFees,resting.total],['roomOnly',undefined,undefined,hour]);

const simultaneous = hotel();
bami.dislikes = ['guest:dodoring'];
dayVisit(simultaneous, bami, game.INN_SERVICES[0], .01);
prepareReturn(simultaneous, dodoring);
simultaneous.nextGuest = simultaneous.t + 10000;
queuedRolls = [0, 0, .2, 0, .99, .99];
game.advance(10000, false);
assert.deepEqual(simultaneous.guests.map(stay => stay.characterId), [dodoring.id]);
assert.equal(simultaneous.gold, 17);

// The same restriction applies if the disliked guest is already there when the visitor enters.
for (const lodging of [true, false]) {
  const s = hotel();
  lodge(s, dodoring);
  bami.dislikes = ['guest:dodoring'];
  const visit = lodging ? lodge(s, bami, .5, 0) : dayVisit(s, bami, game.INN_SERVICES[0], 0);
  assert.equal(visit.wantsService, false);
  assert.ok(s.guestJournals.bami.known.includes('guest:dodoring'));
  if (lodging) {
    assert.equal(visit.service, undefined);
    assert.equal(visit.left, hour);
  } else {
    assert.equal(visit.service.id, 'a');
    game.advance(visit.left, false);
    assert.deepEqual(s.guests.map(stay => stay.characterId), [dodoring.id]);
    assert.equal(s.gold, 17);
  }
}

// A liked companion can affect a room guest's extra chance (15% on step one) but cannot change the room clock.
const friends=hotel();
lodge(friends,dodoring);
bami.likes=['guest:dodoring'];
const friendly=lodge(friends,bami,.5,.149999,0,.99);
assert.equal(friendly.service.id,'a');
assert.equal(friendly.total,hour);
game.advance(friendly.service.until,true);
assert.equal(friendly.service,undefined);
assert.equal(friendly.total,hour);

// Already charged service prices and the current session also survive removal of a catalogue entry.
let reserved=hotel();
dayVisit(reserved,bami,game.INN_SERVICES[0],.99);
game.INN_SERVICES.length=0;
reserved=load(reserved);
assert.equal(reserved.guests[0].service.id,'a');
game.advance(reserved.guests[0].left,true);
assert.deepEqual([reserved.gold,reserved.stats.earned,reserved.food],[17,17,20]);
console.log('개발판 숙박 선택·대기·고정 시간·단계별 서비스 확률·취향·요금 검사 통과');

// 실시간·누적 방문 모두 필요하다. 무한 반복, 시계 되돌리기와 장기 부재는 건너뛰기가 아니다.
{
  const day=86400000,epoch=Date.UTC(2026,11,29);
  let s=hotel();
  for(let i=0;i<300;i++)game.recordGuestVisit(dodoring,epoch);
  assert.deepEqual(s.affinityNotices,[]);
  assert.equal(s.guestJournals.dodoring.affinityMs,0);
  game.recordGuestVisit(dodoring,epoch+180*day);
  game.recordGuestVisit(dodoring,epoch);
  game.recordGuestVisit(dodoring,epoch+180*day);
  s=load(s);
  assert.equal(s.guestJournals.dodoring.affinityMs,3*day);
  assert.equal(s.guestJournals.dodoring.affinityAt,epoch+180*day);
  assert.deepEqual(s.affinityNotices,[]);
  assert.equal(s.guestJournals.bami.affinityMs,0);
  assert.equal(game.GUEST_AFFINITY.finalItemId,null);
  for(const guest of game.GUESTS){
    for(const [i,d] of [7,45,90,180].entries()){
      assert.ok(Math.abs(game.affinityTargetMs(s,guest,i+2)/day-d)<=(i===0?0:2));
    }
  }
  // 매일 한 번씩 만나면 일주일 뒤의 첫 재방문에 인사한다.
  s=hotel();
  for(let i=0;i<7;i++)game.recordGuestVisit(dodoring,epoch+i*day);
  assert.deepEqual(s.affinityNotices,[]);
  game.recordGuestVisit(dodoring,epoch+7*day-1);
  assert.deepEqual(s.affinityNotices,[]);
  s=load(s);
  game.recordGuestVisit(dodoring,epoch+7*day);
  assert.deepEqual(game.nextAffinityNotice(s),{guestId:'dodoring',hearts:2,afterVisit:8});
  assert.equal(s.affinity.dodoring,1);
  assert.equal(load(s).affinityNotices.length,1);
  // 개발판 1.6에서 기간은 채웠지만 30회를 기다리던 손님은 다음 방문에 인사한다.
  s=hotel();
  s.seen.도도링=11;
  Object.assign(s.guestJournals.dodoring,{affinityMs:8*day,affinityAt:epoch});
  s=load(s);
  assert.deepEqual(s.affinityNotices,[{guestId:'dodoring',hearts:2,afterVisit:11}]);
  assert.equal(game.nextAffinityNotice(s),undefined);
  game.recordGuestVisit(dodoring,epoch+1);
  assert.equal(game.nextAffinityNotice(s).hearts,2);
  // 실제 입실 시각 기준으로 하루 여러 번 찾아오는 손님도 여섯 달에 걸쳐 단계별로 한 번씩 오른다.
  s=hotel();
  for(let tick=0;tick<=185*4;tick++){
    const at=epoch+tick*day/4;
    prepareReturn(s,dodoring);
    assert.ok(game.checkIn(dodoring,game.LODGING_SERVICE,false,undefined,at));
    const next=game.nextAffinityNotice(s);
    if(next){
      assert.equal(tick,game.affinityTargetMs(s,dodoring,next.hearts)*4/day+(next.hearts===2?0:1));
      if(next.hearts===2)game.completeAffinityEvent(dodoring,2);
      assert.ok(game.promoteAffinity(dodoring,next));
      game.dismissAffinityNotice(dodoring,next.hearts);
    }
    s.guests=[];
    if(tick%17===0)s=load(s);
  }
  assert.equal(s.affinity.dodoring,5);
  assert.equal(s.guestWorld.relics.dodoring,3);
  assert.deepEqual(s.affinityNotices,[]);
}
// 옛 하트 2개의 진행률과 하트 4개의 혜택을 유지한다. 여러 번 복원해도 진행량이 늘지 않는다.
{
  let s=hotel();
  s.seen.도도링=40;s.affinity.dodoring=2;
  s.seen.바미=700;s.affinity.bami=4;
  delete s.guestJournals.bami.affinityAt;
  s=load(s);
  const half=(game.affinityTargetMs(s,dodoring,2)+game.affinityTargetMs(s,dodoring,3))/2;
  assert.equal(s.guestJournals.dodoring.affinityMs,half);
  assert.equal(s.guestJournals.bami.affinityMs,game.affinityTargetMs(s,bami,4));
  assert.equal(s.affinity.bami,4);
  assert.deepEqual(s.affinityNotices,[]);
  const again=load(s);
  assert.equal(again.guestJournals.dodoring.affinityMs,half);
  assert.equal(again.guestJournals.bami.affinityAt,s.guestJournals.bami.affinityAt);
}
// Booking or a day visit qualifies the guest. Only this guest's next arrival can promote them.
for (const [visits, hearts, level, stars] of [[7, 2, 40, 1], [50, 3, 50, 2], [70, 4, 70, 2]]) {
  let s = hotel();
  s.seen[dodoring.name] = visits - 1;
  s.affinity.dodoring = hearts - 1;
  meetAffinityTime(s,dodoring,hearts);
  if (hearts > 2) s.evolution.dodoring = 2;
  if(hearts>2)s.guestJournals.dodoring.known.push('affinity:2');
  s.guestLevels.dodoring = level;
  const service = game.INN_SERVICES[0];
  dodoring.likes = ['service:' + service.id];
  const stay = visits === 50 ? lodge(s, dodoring, 0, 0, 0, .99) : dayVisit(s, dodoring, service, 0);
  const milestone = {guestId: dodoring.id, hearts, afterVisit: visits};
  assert.equal(s.seen[dodoring.name], visits);
  assert.equal(s.affinity.dodoring, hearts-1);
  assert.equal(s.evolution.dodoring, hearts===2?1:2);
  assert.equal(game.promoteAffinity(dodoring,s.affinityNotices[0]),false);
  assert.deepEqual(s.affinityNotices, [milestone]);
  assert.equal(game.checkIn(dodoring, service), false);
  lodge(s, bami);
  assert.equal(game.nextAffinityNotice(s), undefined);
  game.advance(service.durationMs, true);
  assert.equal(s.seen[dodoring.name], visits);
  game.advance(visits === 50 ? stay.left : 2 * minute, true);
  assert.ok(!s.guests.some(g => g.characterId === dodoring.id));
  s = load(s);
  assert.deepEqual(s.affinityNotices, [milestone]);
  assert.equal(game.nextAffinityNotice(s), undefined);
  prepareReturn(s, dodoring);
  const walks = [];
  assert.ok(game.checkIn(dodoring, service, false, walks));
  if(hearts===2)assert.equal(walks.length,0); // The scene supplies the arrival.
  else assert.equal(walks[0].greeting,null);
  assert.equal(s.seen[dodoring.name], visits + 1);
  s=load(s);
  let notice=game.nextAffinityNotice(s);
  assert.deepEqual(notice,milestone);
  assert.equal(s.affinity.dodoring,hearts-1);
  assert.equal(game.promoteAffinity(bami,notice),false);
  if(hearts===2){
    assert.equal(game.promoteAffinity(dodoring,notice),false);
    s.seen[bami.name]=31;
    s.affinity.bami=2;
    s.affinityNotices.unshift({guestId:bami.id,hearts:2,afterVisit:30,shown:true});
    assert.equal(game.nextAffinityNotice(s).guestId,bami.id);
    assert.equal(game.advance(12*hour,true).ms,0);
    game.dismissAffinityNotice(bami,2);
    notice.cue='article-our-inn';
    game.settleAwayTime(game.advance(2000,true),2000);
    s=load(s);
    notice=game.nextAffinityNotice(s);
    assert.equal(notice.cue,'article-our-inn');
    assert.equal(game.resumeAwayBacklog(),false);
    assert.equal(s.awayBacklog.ms,2000);
    assert.equal(game.advance(12*hour,true).ms,0);
    game.completeAffinityEvent(dodoring,hearts);
    assert.equal(notice.cue,undefined);
  }
  assert.ok(game.promoteAffinity(dodoring,notice));
  if(hearts===2){
    const pausedAt=s.t;
    assert.ok(game.resumeAwayBacklog());
    assert.equal(s.t,pausedAt+2000);
    assert.equal(game.resumeAwayBacklog(),false);
  }
  assert.equal(s.affinity.dodoring,hearts);
  assert.equal(s.evolution.dodoring,Math.min(stars,2));
  assert.equal(s.guestWorld.relics.dodoring||0,hearts-2);
  s=load(s);
  assert.ok(game.nextAffinityNotice(s).shown);
  game.dismissAffinityNotice(dodoring,hearts);
  assert.equal(s.dodoringEvolutionCue,''); // 친밀도 보상으로 진화하지 않는다.
  assert.equal(s.evolution.dodoring,stars);
  assert.equal(game.nextAffinityNotice(s),undefined);
}

// Old saves had already counted booked visits, but did not count Bami's outside debut.
let oldAffinity = hotel();
oldAffinity.seen = {도도링:50, 바미:29};
delete oldAffinity.affinityNotices;
delete oldAffinity.guestJournals.bami.affinityAt;
oldAffinity = load(oldAffinity);
assert.deepEqual(oldAffinity.seen, {도도링:50, 바미:30});
assert.equal(oldAffinity.affinity.dodoring, 1);
assert.equal(oldAffinity.affinity.bami, 1);
assert.deepEqual(oldAffinity.affinityNotices,[{guestId:'dodoring',hearts:2,afterVisit:50},{guestId:'bami',hearts:2,afterVisit:30}]);
assert.equal(game.nextAffinityNotice(oldAffinity), undefined);
assert.deepEqual(load(oldAffinity).affinityNotices, oldAffinity.affinityNotices);
assert.deepEqual(load(oldAffinity).seen, oldAffinity.seen);

bami.affinityEvents={2:{}};
for(const guest of [dodoring,bami,haeba,puru,dor]){
  let s=hotel(3);
  s.seen[guest.name]=6;
  meetAffinityTime(s,guest,2);
  const stay=lodge(s,guest);
  assert.equal(s.affinity[guest.id],1);
  game.advance(stay.left,true);
  s=load(s);
  assert.equal(game.nextAffinityNotice(s),undefined);
  dayVisit(s,guest,game.INN_SERVICES[0],.99);
  const notice=game.nextAffinityNotice(s);
  assert.equal(notice.guestId,guest.id);
  if(guest===dodoring)game.completeAffinityEvent(guest,2);
  assert.ok(game.promoteAffinity(guest,notice));
  assert.equal(s.affinity[guest.id],2);
}
delete bami.affinityEvents;

// 지정 아이템이 따로 설정된 경우에만 가방까지 확인한다.
game.GUEST_AFFINITY.finalItemId = 'test-keepsake';
let finalHeart = hotel();
meetAffinityTime(finalHeart,dodoring,5);
finalHeart.seen[dodoring.name] = 99;
finalHeart.affinity.dodoring = 4;
finalHeart.guestJournals.dodoring.known.push('affinity:2');
finalHeart.guestWorld.items.twig = 2;
dayVisit(finalHeart, dodoring, game.INN_SERVICES[0], .99);
assert.equal(finalHeart.affinity.dodoring, 4);
assert.deepEqual(finalHeart.affinityNotices, []);
finalHeart = load(finalHeart);
assert.equal(finalHeart.affinity.dodoring, 4);
// An authored possession condition can be met after the hundredth visit.
finalHeart.guestJournals.dodoring.items['test-keepsake'] = 1;
game.advance(1, false);
assert.equal(finalHeart.affinity.dodoring, 4);
finalHeart.guestWorld.items['test-keepsake'] = 1;
game.advance(1, false);
assert.equal(finalHeart.affinity.dodoring, 4);
assert.equal(finalHeart.guestWorld.items['test-keepsake'], 1);
assert.equal(game.nextAffinityNotice(finalHeart), undefined);
assert.deepEqual(finalHeart.affinityNotices, [{guestId:'dodoring',hearts:5,afterVisit:100}]);
game.advance(finalHeart.guests[0].left,true);
dayVisit(finalHeart,dodoring,game.INN_SERVICES[0],.99);
assert.ok(game.promoteAffinity(dodoring,game.nextAffinityNotice(finalHeart)));
assert.equal(finalHeart.affinity.dodoring,5);
assert.equal(finalHeart.guestWorld.relics.dodoring,3);

// A gift entering the player's bag can satisfy the condition on the hundredth arrival itself.
const keepsakeInn = hotel();
meetAffinityTime(keepsakeInn,dodoring,5);
keepsakeInn.seen[dodoring.name] = 99;
keepsakeInn.affinity.dodoring = 4;
keepsakeInn.guestJournals.dodoring.known.push('affinity:2');
prepareReturn(keepsakeInn, dodoring);
const journal = keepsakeInn.guestJournals.dodoring;
journal.items['test-keepsake'] = 1;
journal.trip.items = {'test-keepsake':1};
journal.trip.itemGrades = {'test-keepsake':'일반'};
roll = 0.1;
queuedRolls = [];
assert.ok(game.checkIn(dodoring));
assert.equal(keepsakeInn.affinity.dodoring, 4);
assert.equal(keepsakeInn.guestWorld.items['test-keepsake'], 1);
assert.equal(game.nextAffinityNotice(keepsakeInn), undefined);
game.GUEST_AFFINITY.finalItemId=null;
console.log('손님 누적 방문·친밀도·다음 방문 인사·기존 저장 복원 검사 통과');

// Exercise every basis point, including the single Legend outcome in the two-heart table.
const giftGrades=[...game.GUEST_RARITIES];
const itemGrades=Object.fromEntries(giftGrades.map((grade,i)=>['item-'+i,grade]));
const allLoot=Object.fromEntries(Object.keys(itemGrades).map(id=>[id,1]));
const fullTrip={items:{...allLoot,gold:200},itemGrades};
for(const hearts of [2,3,4,5]){
  const totals=Array(8).fill(0);
  for(let bp=0;bp<10000;bp++){
    queuedRolls=[0,(bp+.5)/10000,0];
    const id=game.chooseTripGift(fullTrip,allLoot,hearts);
    totals[giftGrades.indexOf(itemGrades[id])]++;
  }
  assert.deepEqual(totals,game.GIFT_GRADE_WEIGHTS[Math.min(hearts,4)]);
}
assert.deepEqual(game.GIFT_GRADE_WEIGHTS[2],[5000,3500,1000,300,170,20,9,1]);
assert.deepEqual(game.GIFT_GRADE_WEIGHTS[3],[4500,3600,1200,400,240,40,17,3]);
assert.deepEqual(game.GIFT_GRADE_WEIGHTS[4],[3700,3600,1500,650,400,100,40,10]);
for(const hearts of [3,4]){
  for(let i=1;i<giftGrades.length;i++){
    const upper=(h)=>game.GIFT_GRADE_WEIGHTS[h].slice(i).reduce((sum,weight)=>sum+weight,0);
    assert.ok(upper(hearts)>upper(hearts-1));
  }
}
for(const [hearts,rollValue,gifts] of [[1,0,false],[2,.49999,true],[2,.5,false],[3,.5,false],[4,.5,false],[5,.59999,true],[5,.6,false]]){
  queuedRolls=[rollValue,0,0];
  assert.equal(Boolean(game.chooseTripGift(fullTrip,allLoot,hearts)),gifts);
}
const limited={items:{'item-3':1,gold:100},itemGrades};
queuedRolls=[0,0,0];
assert.equal(game.chooseTripGift(limited,allLoot,3),'item-3');
assert.equal(game.chooseTripGift(limited,{'item-0':5},3),undefined);
assert.equal(game.chooseTripGift({items:{gold:100}},allLoot,5),undefined);
assert.equal(game.chooseTripGift({items:{}},allLoot,5),undefined);
const split={items:{'item-0':1,'item-2':1},itemGrades};
for(const [value,expected] of [[.83,'item-0'],[.84,'item-2']]){
  queuedRolls=[.1,value,0];
  assert.equal(game.chooseTripGift(split,allLoot,2),expected);
}

// An old resolved rare adventure still gives a common twig. Heart two needs a week and seven visits.
game.GUEST_ADVENTURES.splice(0,game.GUEST_ADVENTURES.length,supplyDelivery);
let visits=hotel();
visits.seen[dodoring.name]=6;
meetAffinityTime(visits,dodoring,2);
for(const visit of [7,8]){
  prepareReturn(visits,dodoring);
  const j=visits.guestJournals.dodoring;
  j.items={twig:5,gold:100,leaf:12};
  Object.assign(j.trip,{id:supplyDelivery.id,name:supplyDelivery.name,placeId:supplyDelivery.placeId,rarity:supplyDelivery.rarity,
    items:{gold:100,twig:1},itemNames:{twig:'나뭇가지'}});
  queuedRolls=[.9]; // The completed trip joins the service queue before the gift roll.
  visits=load(visits);
  assert.deepEqual(visits.guestJournals.dodoring.trip.itemGrades,{twig:'일반'});
  roll=.1;queuedRolls=[];
  assert.ok(game.checkIn(dodoring,game.INN_SERVICES[0]));
  assert.equal(visits.seen[dodoring.name],visit);
  const gift=visit===8;
  assert.deepEqual(visits.guestWorld.items,{});
  assert.equal(visits.guestWorld.bagUnlocked,false);
  assert.equal(visits.guestJournals.dodoring.recent[0].gift,undefined);
  if(gift){
    visits=load(visits);
    assert.equal(visits.affinity.dodoring,1);
    assert.equal(game.promoteAffinity(dodoring,game.nextAffinityNotice(visits)),false);
    game.completeAffinityEvent(dodoring,2);
    assert.ok(game.promoteAffinity(dodoring,game.nextAffinityNotice(visits)));
    visits=load(visits);
    assert.ok(game.promoteAffinity(dodoring,game.nextAffinityNotice(visits)));
  }
  assert.deepEqual(visits.guestWorld.items,gift?{twig:1}:{});
  assert.deepEqual(visits.guestWorld.discoveredItems,gift?['twig']:[]);
  assert.equal(visits.guestWorld.bagUnlocked,gift);
  assert.equal(visits.guestWorld.itemGuide,gift?'bag':'');
  assert.equal(visits.guestWorld.relicsUnlocked,false);
  assert.equal(visits.guestJournals.dodoring.recent[0].gift,gift?'twig':undefined);
  assert.deepEqual(visits.guestJournals.dodoring.items,{twig:gift?4:5,gold:100,leaf:12});
  visits=load(visits);
  assert.equal(game.checkIn(dodoring),false);
  game.advance(visits.guests[0].left,true);
}
// Once opened, using the last ordinary item keeps the bag. An old recorded gift proves receipt too.
visits.guestWorld.items={};
assert.equal(load(visits).guestWorld.bagUnlocked,true);
assert.equal(load(visits).guestWorld.itemGuide,'bag');
delete visits.guestWorld.bagUnlocked;
delete visits.guestWorld.itemGuide;
delete visits.guestWorld.discoveredItems;
delete visits.guestWorld.itemNames;
assert.equal(load(visits).guestWorld.bagUnlocked,true);
assert.equal(load(visits).guestWorld.itemGuide,'read');
assert.deepEqual(load(visits).guestWorld.discoveredItems,['twig']);
const oldInventory=hotel();
delete oldInventory.guestWorld.bagUnlocked;
oldInventory.guestWorld.items={gold:30,twig:0};
oldInventory.guestJournals.dodoring.items={twig:2};
assert.equal(load(oldInventory).guestWorld.bagUnlocked,false);
assert.equal(load(oldInventory).guestWorld.itemGuide,'');
assert.deepEqual(load(oldInventory).guestWorld.discoveredItems,[]);
assert.equal(load({...oldInventory,guestWorld:{itemNames:'twig'}}).guestWorld.bagUnlocked,false);
oldInventory.guestWorld.items.leaf=1;
assert.equal(load(oldInventory).guestWorld.bagUnlocked,true);
assert.equal(load(oldInventory).guestWorld.itemGuide,'read');
assert.deepEqual(load(oldInventory).guestWorld.discoveredItems,['leaf']);
// Paying for an existing spring also proves receipt if the old inventory and gift history are empty.
for(const spring of [{hotSpringLevel:1},{hotSpringBuildEnd:60000}]){
  const oldSpring=Object.assign(hotel(),{inn:3},spring);
  delete oldSpring.guestWorld.discoveredItems;
  const restored=load(oldSpring).guestWorld;
  assert.deepEqual([...restored.discoveredItems].sort(),['pebble','twig']);
  assert.deepEqual(restored.items,{});
  assert.equal(restored.itemGuide,'read');
}

// Gold, zero items and relics never start the bag lesson. Later gifts preserve its progress.
let firstItem=hotel();
game.givePlayerItem('gold','골드',30);
game.givePlayerItem('twig','나뭇가지',0,'일반');
assert.equal(firstItem.guestWorld.bagUnlocked,false);
assert.equal(firstItem.guestWorld.itemGuide,'');
assert.deepEqual(firstItem.guestWorld.discoveredItems,[]);
game.givePlayerItem('twig','나뭇가지',1,'일반');
assert.equal(firstItem.guestWorld.itemGuide,'bag');
assert.deepEqual(firstItem.guestWorld.discoveredItems,['twig']);
for(const page of ['bag','items','shop','read']){
  firstItem.guestWorld.itemGuide=page;
  game.givePlayerItem('leaf','나뭇잎',1,'일반');
  assert.equal(firstItem.guestWorld.itemGuide,page);
  firstItem=load(firstItem);
  assert.equal(firstItem.guestWorld.itemGuide,page);
  assert.deepEqual(firstItem.guestWorld.discoveredItems,['twig','leaf']);
}

// Save upgrades restore exactly one relic per eligible guest; the same relic gains its stars.
let bonds=hotel();
bonds.seen[dodoring.name]=50;
bonds.seen[bami.name]=70;
bonds.affinity.dodoring=3;
bonds.affinity.bami=4;
delete bonds.guestWorld.relics;
bonds=load(bonds);
assert.deepEqual(bonds.guestWorld.relics,{dodoring:1,bami:2});
assert.equal(bonds.guestWorld.relicsUnlocked,true);
assert.equal(bonds.guestWorld.bagUnlocked,false);
assert.equal(bonds.guestWorld.itemGuide,'');
bonds.seen[dodoring.name]=100;
bonds.affinity.dodoring=5;
bonds.guestWorld.items['test-keepsake']=1;
bonds=load(bonds);
assert.deepEqual(bonds.guestWorld.relics,{dodoring:3,bami:2});
assert.deepEqual(load(bonds).guestWorld.relics,bonds.guestWorld.relics);

// A scene added after the original milestone is presented on the owner's next actual visit.
// Closing it both registers the introduced companion and grants its authored item exactly once.
let scene=hotel();
scene.seen[dodoring.name]=50;
scene.affinity.dodoring=3;
const dodoringEvents=dodoring.affinityEvents;
dodoring.affinityEvents={3:{title:'검사',line:'테스트 대사',item:{id:'event-token',name:'표식',grade:'희귀',amount:2},companion:third.id,staffRequest:true}};
game.completeAffinityEvent(dodoring,3);
prepareReturn(scene,dodoring);
const arrivals=[];
assert.ok(game.checkIn(dodoring,game.LODGING_SERVICE,false,arrivals));
assert.deepEqual(arrivals.map(w=>w.stay.characterId),[dodoring.id,third.id]);
assert.ok(!scene.guestWorld.introduced.includes(third.id));
assert.equal(scene.guestWorld.items['event-token'],undefined);
assert.deepEqual(game.nextAffinityNotice(scene),{guestId:dodoring.id,hearts:3,afterVisit:50,eventOnly:true});
scene=load(scene);
assert.equal(game.completeAffinityEvent(bami,3),undefined);
assert.equal(game.completeAffinityEvent(dodoring,3),third);
scene=load(scene);
game.completeAffinityEvent(dodoring,3);
assert.deepEqual(scene.guestWorld.items,{'event-token':2});
assert.equal(scene.guestWorld.bagUnlocked,true);
assert.equal(scene.guestWorld.itemGuide,'bag');
assert.equal(scene.guestWorld.itemGrades['event-token'],'희귀');
assert.equal(scene.guestWorld.itemNames['event-token'],'표식');
assert.equal(scene.seen[third.name],1);
assert.ok(scene.guestWorld.unlocks.includes('guest:'+third.id));
assert.ok(scene.guestJournals.dodoring.known.includes('staff-request'));
assert.ok(scene.guestJournals.dodoring.known.includes('affinity:3'));
assert.ok(!scene.guestJournals.bami.known.includes('affinity:3'));
assert.equal(scene.affinityNotices.length,0);
dodoring.affinityEvents=dodoringEvents;

// Returning players see the new article once, with their existing hearts and rewards intact.
let reader=hotel();
reader.affinity.dodoring=2;
reader.seen[dodoring.name]=37;
reader=load(reader);
assert.equal(game.nextAffinityNotice(reader),undefined);
dayVisit(reader,dodoring,game.INN_SERVICES[0],.99);
assert.deepEqual(game.nextAffinityNotice(reader),{guestId:'dodoring',hearts:2,afterVisit:37,eventOnly:true});
reader.affinityNotices[0].cue='article-investor';
reader=load(reader);
assert.equal(game.nextAffinityNotice(reader).cue,'article-shy');
reader.affinityNotices[0].cue='invalid';
reader=load(reader);
assert.equal(game.nextAffinityNotice(reader).cue,undefined);
game.completeAffinityEvent(dodoring,2);
assert.equal(game.nextAffinityNotice(reader),undefined);
assert.equal(reader.affinity.dodoring,2);
assert.deepEqual(reader.guestWorld.items,{});
game.advance(reader.guests[0].left,true);
dayVisit(reader,dodoring,game.INN_SERVICES[0],.99);
assert.equal(game.nextAffinityNotice(reader),undefined);

// A custom discovery condition gates both the journal and the effects.
const tastes=hotel();
bami.likes=['service:a'];
bami.preferenceDiscoveries={'service:a':{when:s=>Boolean(s.guestWorld.items.pass)}};
assert.equal(game.discoverPreference(bami,'service:a',tastes),'neutral');
assert.ok(!tastes.guestJournals.bami.known.includes('service:a'));
assert.ok(!game.unreadEntry(tastes,'bonds','bami'));
assert.equal(tastes.guestWorld.preferenceGuide,'');
tastes.guestWorld.items.pass=1;
game.discoverPreference(bami,'service:a',tastes);
assert.ok(load(tastes).guestJournals.bami.known.includes('service:a'));
bami.skill={name:'검사용 스킬',when:s=>s.inn>=2};
game.updateGuestGrowth(tastes,bami);
assert.ok(!tastes.guestJournals.bami.known.includes('skill'));
const formerBamiRank=bami.adventureRank;
bami.adventureRank='E';
game.updateGuestGrowth(tastes,bami);
assert.ok(load(tastes).guestJournals.bami.known.includes('skill'));
bami.adventureRank=formerBamiRank;
assert.ok(game.unreadEntry(tastes,'notes','bami'));
assert.ok(!game.unreadEntry(tastes,'bonds','bami'));
console.log('재방문 선물 확률·유물 성장·단계별 이벤트 일회 지급·도감 발견 검사 통과');

let inventory=hotel(3);
game.givePlayerItem('gold','골드',30);
game.givePlayerItem('twig','나뭇가지',0);
assert.ok(!game.unreadEntry(inventory,'bag')&&!game.unreadEntry(inventory,'items'));
game.givePlayerItem('twig','나뭇가지',2);
game.givePlayerItem('pebble','돌',2);
assert.ok(game.markRead(inventory,'items','twig'));
assert.ok(game.markRead(inventory,'bag','twig'));
game.givePlayerItem('twig','나뭇가지',1);
inventory=load(inventory);
assert.ok(game.unreadEntry(inventory,'bag','twig')&&!game.unreadEntry(inventory,'items','twig'));
assert.ok(game.unreadEntry(inventory,'bag','pebble')&&game.unreadEntry(inventory,'items','pebble'));
inventory.gold=700;
assert.ok(game.startHotSpringConstruction());
assert.ok(!game.unreadEntry(inventory,'bag','pebble')&&game.unreadEntry(inventory,'items','pebble'));
assert.ok(game.unreadEntry(inventory,'bag','twig'));
// An older unlocked collection starts quiet. A newly illustrated resource or published entry can appear later.
delete inventory.guestWorld.unread;delete inventory.guestWorld.readCatalog;
inventory=load(inventory);
assert.ok(!game.unreadEntry(inventory,'items')&&!game.unreadEntry(inventory,'bag'));
const leafEntry=game.ITEM_CATALOG.get('leaf');
assert.equal(leafEntry.name,'나뭇잎');
game.ITEM_CATALOG.delete('leaf');
game.givePlayerItem('leaf','나뭇잎',1);
assert.ok(!game.unreadEntry(inventory,'items','leaf'));
game.ITEM_CATALOG.set('leaf',leafEntry);
game.RECIPE_CATALOG.push({id:'example',recipeItem:'recipe-example'});
assert.ok(!game.unreadEntry(inventory,'recipes','example'));
game.givePlayerItem('recipe-example','검사용 레시피',1);
inventory=load(inventory);
assert.ok(game.unreadEntry(inventory,'items','leaf')&&game.unreadEntry(inventory,'recipes','example'));
assert.ok(game.markRead(inventory,'recipes','example')&&!game.unreadEntry(inventory,'recipes'));
game.RECIPE_CATALOG.pop();
console.log('재획득·최초 발견·재료 소모·기존 저장·새 도감 항목의 빨간 점 검사 통과');

// 강담 첫 만남을 전후해 새로고침해도 12시간 부재 중 여관 운영과 체력 회복은 합쳐서 8시간.
{
  let inn=finishedOpening(3);
  inn.discovered=game.GUESTS.map(g=>g.id);
  inn.guestWorld.introduced=inn.discovered.slice();
  inn.dodoringLetter='read';
  inn.keeper=game.keeperFrom({lv:45,hp:0,hpAt:inn.t});
  inn.gold=50000;
  inn.nextGuest=1e12;
  assert.ok(game.upgradeInn());
  game.settleAwayTime(game.advance(12*hour,true),12*hour);
  assert.deepEqual([inn.t,inn.keeper.hp,inn.awayBacklog.ms],[30*minute,3,12*hour-30*minute]);
  inn=load(inn);
  assert.equal(inn.awayBacklog.operatedMs,30*minute);
  assert.equal(game.resumeAwayBacklog(),false);
  game.finishGuestDebut(gangdam.id);
  inn.guestWorld.merchantGuide='read';
  assert.equal(game.resumeAwayBacklog(),true);
  assert.deepEqual([inn.t,inn.keeper.hp,inn.awayBacklog.ms],[8*hour,48,0]);
  assert.equal(game.resumeAwayBacklog(),false);
}

// Away time held back by a first meeting is simulated after the scene instead of being lost.
{
  let inn = finishedOpening(2);
  inn.dodoringLetter = 'read';
  inn.nextGuest = Number.MAX_SAFE_INTEGER;
  inn.puruCue = game.PURU_CUES[0].id;
  const t0 = inn.t, away = 6 * hour;
  const held = game.advance(away, true);
  assert.deepEqual([held.ms, held.heldMs], [0, away]);
  game.settleAwayTime(held, away);
  assert.deepEqual(inn.awayBacklog, { ms: away, elapsedMs: away });
  assert.equal(inn.awayReceipt, null);
  assert.equal(game.resumeAwayBacklog(), false); // The scene is still waiting.
  game.finishGuestDebut('puru');
  queuedRolls = [];
  assert.equal(game.resumeAwayBacklog(), true);
  assert.equal(inn.t, t0 + away);
  assert.deepEqual(inn.awayBacklog, { ms: 0, elapsedMs: 0 });
  assert.ok(inn.gold > 0);
  assert.equal(inn.awayReceipt.elapsedMs, away);
  // 자리를 비운 동안 창: 방문·숙박·서비스 이용 횟수를 함께 기록한다.
  for (const k of ['visits', 'stays', 'services']) assert.ok(Number.isSafeInteger(inn.awayReceipt[k]) && inn.awayReceipt[k] >= 0, k);
  assert.ok(inn.awayReceipt.stays > 0); // 이미 묵던 손님이 퇴실했다.
  assert.ok(inn.stats.stays >= inn.awayReceipt.stays && inn.stats.services >= inn.awayReceipt.services);
  assert.equal(game.resumeAwayBacklog(), false);
  inn.awayBacklog = { ms: 5000, elapsedMs: 7000 };
  inn = load(inn);
  assert.deepEqual(inn.awayBacklog, { ms: 5000, elapsedMs: 7000 });
  // 이 기능 전의 저장은 숙박·서비스 이용 횟수를 0부터 센다.
  { const old = JSON.parse(JSON.stringify(inn)); delete old.stats.stays; delete old.stats.services;
    const restored = load(old); assert.deepEqual([restored.stats.stays, restored.stats.services], [0, 0]); inn = restored; }
  // Old saves start with nothing held.
  delete inn.awayBacklog;
  assert.deepEqual(load(inn).awayBacklog, { ms: 0, elapsedMs: 0 });
}
console.log('첫 만남 때문에 멈춘 자리 비운 시간 이어 계산 검사 통과');

// 출석 이벤트: 한국 시간 0시에 하루가 바뀌고, 7일 한 바퀴이며, 빠진 날은 빈 칸으로 남는다.
// 출석하면 보상을 뽑는다. 연속 출석할수록 좋은 보상 확률이 오르고, 연속이 끊기거나 좋은 보상이 나오면 처음으로 돌아간다.
{
  const hourMs = 60 * minute, dayMs = 24 * hourMs;
  // 2026-12-10 00:00 한국 시간 = 2026-12-09 15:00 UTC
  const midnight = Date.UTC(2026, 11, 9, 15);
  const at = (day, hour = 1) => midnight + day * dayMs + hour * hourMs;
  const originalRoll = roll;
  // claim은 난수를 차례로 쓴다: ① 좋은 보상인지 ② 줄 안의 항목 ③ (재료일 때) 재료 종류
  const claim = (day, ...rolls) => { roll = 0.5; queuedRolls = [...rolls]; return game.claimAttendance(at(day)); };
  const fresh = () => { const s = game.start(); s.gold = 0; return s; };
  const NOT_GOOD = 0.9999, GOOD = 0;
  assert.equal(game.kstDay(midnight - 1), game.kstDay(midnight) - 1);
  assert.equal(game.kstDay(midnight + dayMs - 1), game.kstDay(midnight));
  assert.equal(game.ATTENDANCE_DAYS, 7);
  assert.deepEqual(game.ATTENDANCE_GOOD_CHANCES, [0.05, 0.15, 0.25, 0.4, 0.55, 0.75, 1]);
  assert.deepEqual(game.ATTENDANCE_NORMAL, [{ item: 1 }, { item: 2 }, { item: 3 }, { gold: 100 }, { gold: 300 }, { gold: 500 }, { seed: 'normal' }]);
  assert.deepEqual(game.ATTENDANCE_GOOD, [{ item: 5 }, { gold: 1000 }, { book: 'recipe-book:일반' }, { id: 'costume-gacha-ticket' }, { seed: 'good' }]);
  // 뽑을 수 있는 아이템은 일반 등급 재료뿐이다(레시피와 레시피북은 제외).
  const locked=fresh();
  const pool=game.attendanceItemPool(locked);
  assert.deepEqual(new Set(pool.map(it=>it.id)),new Set(basics));
  locked.inn=6;
  assert.deepEqual(game.attendanceItemPool(locked),pool);
  const trial={items:{'wolf-tooth':1,twig:1},itemGrades:{'wolf-tooth':'일반',twig:'일반'}};
  queuedRolls=[0,0,.01];
  assert.equal(game.chooseTripGift(trial,trial.items,2),'twig');
  const trip={rarity:'일반',pendingLoot:{rank:'F',table:{일반:[{id:'wolf-tooth'},{id:'twig'},{id:'recipe-book:일반'}]}}};
  queuedRolls=[.99,0,.99];
  game.resolveGuestLoot(trip);
  assert.deepEqual(Object.keys(trip.items),['twig']);
  prepareReturn(locked,solpangu);
  assert.deepEqual(new Set(game.attendanceItemPool(locked).map(it=>it.id)),new Set([...basics,...eMaterials]));
  queuedRolls=[0,0,.01];
  assert.equal(game.chooseTripGift(trial,trial.items,2),'wolf-tooth');

  // 첫 출석: 1일차, 좋은 보상 확률 5%. 같은 날 두 번 받을 수 없다.
  let s = fresh();
  let status = game.attendanceStatus(s, at(0));
  assert.deepEqual([status.index, status.chance, status.streak, status.canClaim, status.stamps], [0, 0.05, 0, true, [0, 0, 0, 0, 0, 0, 0]]);
  const first = claim(0, NOT_GOOD, 0, 0);          // 일반 줄 첫 항목(재료 1개), 첫 재료
  assert.deepEqual([first.index, first.good, first.chance], [0, false, 0.05]);
  assert.deepEqual(first.prize, { g: 0, id: pool[0].id, n: 1 });
  assert.equal(s.guestWorld.items[pool[0].id], 1);
  assert.deepEqual([s.attendance.streak, s.attendance.tier, s.attendance.stamps[0]], [1, 1, 1]);
  assert.equal(game.claimAttendance(at(0, 20)), null);
  status = game.attendanceStatus(s, at(0, 20));
  assert.deepEqual([status.claimedToday, status.chance, status.streak], [true, 0.15, 1]); // 오늘 칸의 chance는 내일의 확률
  // 한국 시간 0시를 넘기는 순간 다시 받을 수 있다.
  assert.equal(game.attendanceStatus(s, midnight + dayMs - 1).canClaim, false);
  assert.equal(game.attendanceStatus(s, midnight + dayMs).canClaim, true);

  // 일반 보상 줄은 여섯 항목이 같은 확률이다.
  const seen = [];
  for (let i = 0; i < 6; i++) {
    s = fresh();
    const result = claim(0, NOT_GOOD, (i + 0.5) / 6, 0.5);
    seen.push(result.prize.gold ? 'gold' + result.prize.gold : 'item' + result.prize.n);
  }
  assert.deepEqual(seen, ['item1', 'item2', 'item3', 'gold100', 'gold300', 'gold500']);
  // 골드는 바로 들어온다.
  s = fresh();
  claim(0, NOT_GOOD, 0.99, 0.5);
  assert.equal(s.gold, 500);

  // 상점이 열리기 전에는 뽑기권을 제외한 후보에서 고른다.
  s = fresh();
  s.inn = 2;
  assert.deepEqual(claim(0, GOOD, 0.999).prize, {g:1,gold:1000});
  assert.equal(s.costume.tickets, 0);
  // 좋은 보상 줄: 재료 5개 · 1,000골드 · 일반 레시피북 · 코스튬 뽑기권.
  s = fresh(); s.inn = 6;
  assert.deepEqual(claim(0, GOOD, 0, 0.5).prize, { g: 1, id: pool[Math.floor(0.5 * pool.length)].id, n: 5 });
  s = fresh(); s.inn = 6; s.restaurantBuilt = true;
  assert.deepEqual(claim(0, GOOD, 0.4).prize, { g: 1, gold: 1000 });
  assert.equal(s.gold, 1000);
  s = fresh(); s.inn = 6;
  assert.equal(claim(0, GOOD, 0.6).prize.gold,1000);
  s = fresh(); s.inn = 6; s.restaurantBuilt = true;
  assert.deepEqual(claim(0, GOOD, 0.6).prize, { g: 1, id: 'recipe-book:일반', n: 1 });
  assert.equal(s.guestWorld.items['recipe-book:일반'], 1);
  // 코스튬 뽑기권은 재화로만 쌓이며 가방을 열지 않는다.
  s = fresh(); s.inn = 3; s.welcomeLevels = [2, 3];
  assert.deepEqual(claim(0, GOOD, 0.9).prize, { g: 1, id: 'costume-gacha-ticket', n: 1 });
  assert.equal(s.guestWorld.items['costume-gacha-ticket'], undefined);
  assert.equal(s.costume.tickets, 1);
  assert.equal(s.guestWorld.bagUnlocked, false);
  s = game.load(JSON.stringify(s));
  assert.equal(s.attendance.prizes[0].id, 'costume-gacha-ticket');
  assert.equal(s.costume.tickets, 1);
  assert.ok(!s.guestWorld.discoveredItems.includes('costume-gacha-ticket'));
  // 차무새의 요리만 남았거나 모두 배웠으면 일반 책이 출석 보상에 섞이지 않는다.
  s = fresh(); s.inn = 6; s.restaurantBuilt = true;
  s.guestWorld.recipes = game.RECIPE_CATALOG.filter(r=>r.grade==='일반'&&r.id!=='slime-pudding').map(r=>r.id);
  assert.deepEqual(claim(0, GOOD, 0.5).prize, { g: 1, gold: 1000 });
  s = fresh(); s.inn = 6; s.restaurantBuilt = true;
  s.guestWorld.recipes = game.RECIPE_CATALOG.filter(r=>r.grade==='일반').map(r=>r.id);
  assert.deepEqual(claim(0, GOOD, 0.5).prize, { g: 1, gold: 1000 });
  assert.equal(s.guestWorld.items['recipe-book:일반'] ?? 0, 0);

  // 연속으로 출석하면 확률이 5→15→25→40→55→75→100%로 오르고, 7일째에는 좋은 보상이 확정이다.
  s = fresh();
  const chances = [];
  for (let day = 0; day < 7; day++) {
    const result = claim(day, NOT_GOOD, 0.5, 0.5);
    chances.push(result.chance);
    assert.equal(result.index, day);
    assert.equal(s.attendance.streak, day + 1);
  }
  assert.deepEqual(chances, [0.05, 0.15, 0.25, 0.4, 0.55, 0.75, 1]);
  assert.equal(s.attendance.stamps.join(''), '1111111');
  assert.ok(s.attendance.prizes[6].g === 1, '7일째는 좋은 보상');
  // 좋은 보상을 받으면 확률은 처음으로 돌아가고 연속 일수는 이어진다. 7일이 지나면 새 달력이다.
  assert.equal(s.attendance.tier, 0);
  status = game.attendanceStatus(s, at(7));
  assert.deepEqual([status.cycle, status.index, status.stamps, status.chance, status.streak], [1, 0, [0, 0, 0, 0, 0, 0, 0], 0.05, 7]);
  const eighth = claim(7, NOT_GOOD, 0.5, 0.5);
  assert.deepEqual([eighth.cycle, eighth.index, eighth.chance], [1, 0, 0.05]);
  assert.deepEqual(s.attendance.stamps, [1, 0, 0, 0, 0, 0, 0]);
  assert.equal(s.attendance.streak, 8);

  // 도중에 좋은 보상이 나와도 확률만 처음으로 돌아가고 연속은 끊기지 않는다.
  s = fresh();
  claim(0, NOT_GOOD, 0.5, 0.5);
  const goodAtTwo = claim(1, GOOD, 0.4);
  assert.deepEqual([goodAtTwo.good, goodAtTwo.chance, s.attendance.tier, s.attendance.streak], [true, 0.15, 0, 2]);
  assert.equal(claim(2, NOT_GOOD, 0.5, 0.5).chance, 0.05);

  // 하루를 빠뜨리면 연속이 끊겨 확률이 처음으로 돌아가고, 빠진 칸은 비어 있다.
  s = fresh();
  claim(0, NOT_GOOD, 0.5, 0.5);
  claim(1, NOT_GOOD, 0.5, 0.5);
  assert.equal(s.attendance.tier, 2);
  status = game.attendanceStatus(s, at(3));
  assert.deepEqual([status.streak, status.chance, status.index], [0, 0.05, 3]);
  const afterBreak = claim(3, NOT_GOOD, 0.5, 0.5);
  assert.deepEqual([afterBreak.index, afterBreak.chance, s.attendance.streak, s.attendance.tier], [3, 0.05, 1, 1]);
  assert.deepEqual(s.attendance.stamps, [1, 1, 0, 1, 0, 0, 0]);

  // 기기 시계를 과거로 돌리면 출석할 수 없고 아무것도 바뀌지 않는다.
  const snapshot = JSON.stringify(s.attendance), gold = s.gold;
  assert.equal(game.attendanceStatus(s, at(1)).rewound, true);
  assert.equal(game.attendanceStatus(s, at(1)).canClaim, false);
  assert.equal(game.claimAttendance(at(1)), null);
  assert.equal(JSON.stringify(s.attendance), snapshot);
  assert.equal(s.gold, gold);

  // 저장과 복원: 뽑은 보상까지 이어지고, 이상한 값은 고쳐 읽는다.
  s = fresh();
  claim(0, NOT_GOOD, 0.99, 0.5);
  claim(1, GOOD, 0.9);
  const loaded = game.load(JSON.stringify(s));
  assert.deepEqual(loaded.attendance, s.attendance);
  const empty = { first: 0, cycle: 0, stamps: [0, 0, 0, 0, 0, 0, 0], prizes: [null, null, null, null, null, null, null], last: 0, streak: 0, tier: 0 };
  assert.deepEqual(game.attendanceFrom(undefined), empty);
  assert.deepEqual(game.attendanceFrom({ first: 'x', cycle: 5, stamps: [1, 1], last: 9 }), empty);
  const messy = game.attendanceFrom({ first: 100, cycle: -1, last: 110, streak: 99, tier: 99,
    prizes: [{ g: 1, gold: 1000 }, { gold: -5 }, { id: 'nope', n: 3 }, { id: 'twig', n: 0 }, { id: 'twig', n: 2 }, 'x', null, { gold: 1 }] });
  assert.deepEqual(messy.prizes, [{ g: 1, gold: 1000 }, null, null, null, { g: 0, id: 'twig', n: 2 }, null, null]);
  assert.deepEqual(messy.stamps, [1, 0, 0, 0, 1, 0, 0]);
  assert.deepEqual([messy.cycle, messy.streak, messy.tier], [0, 99, 6]);
  const old = JSON.parse(JSON.stringify(s));
  delete old.attendance;
  assert.deepEqual(game.load(JSON.stringify(old)).attendance, empty);
  roll = originalRoll; queuedRolls = [];
}
console.log('출석 이벤트(한국 시간 0시·7일 한 바퀴·보상 뽑기·연속 확률·빠진 날·시계 되돌리기·저장 복원) 검사 통과');

{
  // 여관 주인 성장: Lv 1 체력 10·공격력 3·운 0, 레벨마다 체력 +1~2·공격력 +1, 필요 경험치 150·225·300…
  const s = game.start();
  assert.deepEqual({ lv: s.keeper.lv, exp: s.keeper.exp, hpUps: s.keeper.hpUps }, { lv: 1, exp: 0, hpUps: '' });
  assert.equal(s.keeper.since, game.kstDay());
  assert.deepEqual(game.keeperStats(s.keeper), { hp: 10, atk: 3, luck: 0 });
  assert.deepEqual([1, 2, 3, 9, 11].map(game.keeperNeed), [150, 225, 300, 750, 900]);
  const rolls = [0.1, 0.9];
  let i = 0;
  assert.equal(game.gainKeeperExp(s, 149, () => rolls[i++ % 2]), 0);
  assert.equal(game.gainKeeperExp(s, 1 + 225 + 5, () => rolls[i++ % 2]), 2);
  assert.deepEqual({ lv: s.keeper.lv, exp: s.keeper.exp, hpUps: s.keeper.hpUps }, { lv: 3, exp: 5, hpUps: '12' });
  assert.deepEqual(game.keeperStats(s.keeper), { hp: 13, atk: 5, luck: 0 });
  // Lv 10까지 누적 4,050, Lv 12까지 5,775.
  const t = game.start();
  game.gainKeeperExp(t, 4049); assert.equal(t.keeper.lv, 9);
  game.gainKeeperExp(t, 1); assert.equal(t.keeper.lv, 10);
  game.gainKeeperExp(t, 1725); assert.deepEqual([t.keeper.lv, t.keeper.exp, t.keeper.hpUps.length], [12, 0, 11]);
  const st = game.keeperStats(t.keeper);
  assert.equal(st.atk, 14); assert.ok(st.hp >= 21 && st.hp <= 32); assert.equal(st.luck, 0);
  // 저장 복원: 망가진 값은 고치고, 이 기능 전의 저장은 첫 출석일(없으면 오늘)을 개업일로 삼는다.
  const saved = JSON.parse(JSON.stringify(t));
  const restored = game.load(JSON.stringify(saved)).keeper;
  assert.deepEqual(restored, t.keeper);
  delete saved.keeper; saved.attendance = { first: game.kstDay() - 4 };
  const old = game.load(JSON.stringify(saved));
  assert.deepEqual({ lv: old.keeper.lv, exp: old.keeper.exp }, { lv: 1, exp: 0 });
  assert.equal(game.keeperOpenDays(old), 5);
  assert.deepEqual(game.keeperFrom({ lv: 4, exp: 9999, hpUps: 'x2', expScale: 2 }), game.keeperFrom({ lv: 4, exp: 374, hpUps: '212', expScale: 2 }));
  // 옛 눈금(필요 경험치 20, 30…)의 저장: 경험치를 7.5배로 옮긴다. 50/70 → 375/450.
  assert.deepEqual([game.keeperFrom({ lv: 6, exp: 50 }).exp, game.keeperNeed(6)], [375, 525]);
  assert.equal(game.keeperFrom({ lv: 6, exp: 375, expScale: 2 }).exp, 375);
  assert.equal(game.keeperFrom({ lv: 6, exp: 69 }).exp, 517);
  // 최고 200레벨. 예전 상한 99에서 멈춘 기록은 0부터 이어서 오른다. 필요 경험치 식은 그대로다.
  assert.equal(game.KEEPER_MAX_LEVEL, 200);
  const needTo = lv => Array.from({ length: lv - 1 }, (_, i) => game.keeperNeed(i + 1)).reduce((a, b) => a + b, 0);
  assert.deepEqual([15, 30, 45, 65, 100, 200].map(needTo), [8925, 34800, 77550, 160800, 378675, 1507425]);
  const stuck = game.start(); stuck.keeper = game.keeperFrom({ lv: 99, exp: 0, hpUps: '1'.repeat(98), expScale: 2 });
  assert.equal(game.gainKeeperExp(stuck, game.keeperNeed(99)), 1);
  assert.deepEqual([stuck.keeper.lv, stuck.keeper.exp, stuck.keeper.hpUps.length], [100, 0, 99]);
  assert.equal(game.load(JSON.stringify(stuck)).keeper.lv, 100);
  assert.equal(game.keeperFrom({ lv: 250 }).lv, 200);
  const top = game.keeperFrom({ lv: game.KEEPER_MAX_LEVEL });
  const maxed = { keeper: top };
  assert.equal(game.gainKeeperExp(maxed, 1000), 0); assert.equal(top.exp, 0);
}
console.log('여관 주인 레벨·경험치·스탯·개업 일수·저장 복원 검사 통과');

{
  // 여관 주인 체력: 처음엔 가득, 10분에 1씩 찬다. 오프라인은 8시간까지만(게임 시간 state.t 기준).
  const s = game.start();
  assert.equal(s.keeper.hp, 10);
  s.keeper.hp = 2; s.keeper.hpAt = s.t;
  s.t += game.KEEPER_HP_REGEN_MS * 3 + 5000; game.regenKeeperHp(s);
  assert.equal(s.keeper.hp, 5);
  assert.equal(game.keeperHpNextMs(s), game.KEEPER_HP_REGEN_MS - 5000);
  s.t += game.KEEPER_HP_REGEN_MS * 100; game.regenKeeperHp(s);
  assert.equal(s.keeper.hp, 10); assert.equal(s.keeper.hpAt, s.t);
  // 가득 찬 동안은 회복이 쌓이지 않는다.
  s.t += game.KEEPER_HP_REGEN_MS * 5; game.regenKeeperHp(s);
  s.keeper.hp -= 3; s.t += game.KEEPER_HP_REGEN_MS - 1; game.regenKeeperHp(s);
  assert.equal(s.keeper.hp, 7);
  // 10레벨까지는 레벨이 오르면 체력이 가득 찬다. 오르지 않으면 그대로다.
  game.gainKeeperExp(s, 149, () => 0.9);
  assert.equal(s.keeper.hp, 7);
  game.gainKeeperExp(s, 1, () => 0.9);
  assert.deepEqual([s.keeper.hp, s.keeper.hpAt, game.keeperStats(s.keeper).hp], [12, s.t, 12]);
  // 그 뒤로는 늘어난 최대 체력만큼만 오른다. 한 번에 여러 레벨이 올라도 같다.
  for (const [lv, levels, hp] of [[9, 1, 'full'], [10, 1, 5], [9, 2, 'full']]) {
    const k = game.start(); k.keeper = game.keeperFrom({ lv, hpUps: '2'.repeat(lv - 1), expScale: 2 }); k.keeper.hp = 3;
    game.gainKeeperExp(k, levels === 1 ? game.keeperNeed(lv) : game.keeperNeed(lv) + game.keeperNeed(lv + 1), () => 0.9);
    assert.deepEqual([k.keeper.lv, k.keeper.hp], [lv + levels, hp === 'full' ? game.keeperStats(k.keeper).hp : hp]);
  }
  // 앱을 닫은 동안: advance는 최대 8시간까지만 게임 시간을 흘린다.
  const o = game.start();
  o.keeper.hp = 0; o.keeper.hpAt = o.t;
  game.advance(30 * 3600 * 1000, true);
  assert.equal(o.keeper.hp, 10);
  const p = game.start();
  p.openingCue = ''; p.keeper = game.keeperFrom({ lv: 30 }); p.keeper.hp = 0; p.keeper.hpAt = p.t;
  game.advance(30 * 3600 * 1000, true);
  assert.equal(p.keeper.hp, 48, '8시간이면 48 회복');
}
// 앞 시험들이 GUEST_ADVENTURES를 바꿔 두었으므로 원래 목록을 쓰는 새 인스턴스에서 확인한다.
const pg = new Function('Math', logic + `
  return { startPlayerAdventure, finishPlayerAdventure, playerAdventureOpen, playerAdventurePlaces, minigameRound, minigameLives, MINIGAMES, scalePlayerReward, dealMemoryCards, dancePractice, danceFrames, DANCE_FRAME_MS,
    PLAYER_ADVENTURE_GRADES, PLAYER_ADVENTURE_COST, PLAYER_ADVENTURE_EXP, keeperNeed, GUEST_ADVENTURES, resolveGuestLoot,
    refundInterruptedAdventure, playerAdventureLoot, keeperStats, minigameClock, clearTimeText,
    start() { state = newState(); return state; } };`)(Math);
{
  // 게시판 완공 후 2레벨은 일반·희귀, 3레벨은 전 등급. 잠긴 등급은 체력을 쓰지 않는다.
  const s = pg.start();
  s.inn = 2;
  assert.equal(pg.startPlayerAdventure(s, '일반'), null);
  s.boardBuilt = true; s.inn = 1;
  assert.equal(pg.playerAdventureOpen(s), false);
  s.inn = 2;
  assert.equal(pg.playerAdventureOpen(s), true);
  assert.deepEqual(pg.PLAYER_ADVENTURE_GRADES.map(g => pg.playerAdventureOpen(s, g)), [true, true, false, false]);
  for (const grade of ['레어', '고급']) assert.equal(pg.startPlayerAdventure(s, grade), null);
  assert.equal(s.keeper.hp, 10);
  assert.equal(s.adventureRun, null);
  for (const grade of ['일반', '희귀']) {
    assert.equal(pg.startPlayerAdventure(s, grade).grade, grade);
    assert.equal(pg.refundInterruptedAdventure(s), pg.PLAYER_ADVENTURE_COST[grade]);
  }
  s.inn = 3;
  assert.ok(pg.PLAYER_ADVENTURE_GRADES.every(g => pg.playerAdventureOpen(s, g)));
  assert.deepEqual(pg.PLAYER_ADVENTURE_GRADES.map(g => pg.PLAYER_ADVENTURE_COST[g]), [3, 5, 7, 9]);
  assert.deepEqual(pg.PLAYER_ADVENTURE_GRADES.map(g => pg.PLAYER_ADVENTURE_EXP[g]), [150, 200, 250, 300]);
  for (const g of pg.PLAYER_ADVENTURE_GRADES) {
    assert.ok(pg.playerAdventurePlaces(g).length >= 4, g);
    for (const m of pg.MINIGAMES) assert.ok(m.levels[g], m.id + ' ' + g);
  }
  assert.equal(pg.startPlayerAdventure(s, '전설'), null);
  s.keeper.hp=8;
  assert.equal(pg.startPlayerAdventure(s, '고급'),null);
  s.keeper=game.keeperFrom({lv:10,hp:10});
  assert.equal(pg.startPlayerAdventure(s, '고급').grade, '고급');
  assert.equal(s.keeper.hp, 1);
  assert.equal(pg.startPlayerAdventure(s, '일반'), null, '체력이 모자라면 못 떠난다');
  assert.equal(s.keeper.hp, 1);
  s.keeper.hp = 10;
  const run = pg.startPlayerAdventure(s, '레어');
  assert.equal(s.keeper.hp, 3);
  const place = pg.playerAdventurePlaces('레어').find(a => a.id === run.placeId);
  assert.ok(place && run.placeName === place.placeName && pg.MINIGAMES.some(m => m.id === run.gameId));
  // 실패: 보상 없음.
  const gold = s.gold, exp = s.keeper.exp;
  assert.equal(pg.finishPlayerAdventure(s, run, false), null);
  assert.deepEqual([s.gold, s.keeper.exp], [gold, exp]);
  // 직접 모험의 기본 배율은 1.5배다. 고급 골드만 2배로 지급한다.
  { const seen = new Set(); for (let i = 0; i < 200; i++) seen.add(pg.scalePlayerReward('leaf', 1)); assert.deepEqual([...seen].sort(), [1, 2]); }
  assert.equal(pg.scalePlayerReward('gold', 30), 45);
  assert.equal(pg.scalePlayerReward('gold', 50), 75);
  assert.equal(pg.scalePlayerReward('leaf', 2), 3);
  for (const grade of ['일반', '희귀', '레어']) assert.equal(pg.scalePlayerReward('gold', 200, grade), 300);
  assert.equal(pg.scalePlayerReward('gold', 200, '고급'), 400);
  assert.equal(pg.scalePlayerReward('leaf', 2, '고급'), 3);
  // 성공: 모험지 보상(재료는 1개씩 센다)과 경험치.
  for (let i = 0; i < 40; i++) {
    const r = { grade: '고급', gameId: 'sweep', placeId: 'fill-road-holes', placeName: '길 구멍 메우기' };
    const before = { ...s.guestWorld.items }, goldBefore = s.gold, expBefore = s.keeper.exp + pg.keeperNeed(s.keeper.lv) * 0;
    const reward = pg.finishPlayerAdventure(s, r, true);
    assert.equal(reward.exp, 300);
    assert.ok(reward.items.length >= 1);
    for (const it of reward.items) {
      assert.ok(Number.isSafeInteger(it.amount) && it.amount > 0, JSON.stringify(it));
      if (it.id === 'gold') assert.equal(s.gold - goldBefore, it.amount);
      else assert.equal((s.guestWorld.items[it.id] || 0) - (before[it.id] || 0), it.amount);
    }
  }
}
{
  // 현장체험학습 보상표의 첫 칸(골드 300)을 한 번 뽑아 손님과 직접 모험을 비교한다.
  const fixed = Object.create(Math), g = createGame(fixed), s = g.start();
  s.inn = 3;
  const route = g.playerAdventurePlaces('고급').find(a => a.id === 'guide-field-trip');
  fixed.random = () => 0;
  const trip = { rarity: '고급', pendingLoot: { rank: 'F', table: route.loot } };
  g.resolveGuestLoot(trip, s);
  assert.equal(trip.items.gold, 300);
  const gold = s.gold, earned = s.stats.earned;
  const result = g.finishPlayerAdventure(s, { grade: '고급', placeId: route.id }, true);
  assert.equal(result.items.find(it => it.id === 'gold').amount, 600);
  assert.deepEqual([s.gold - gold, s.stats.earned - earned, result.exp], [600, 600, 300]);
}
{
  // 미니게임 난이도: 등급이 오를수록, 라운드가 갈수록 빡빡해진다.
  const sweep = pg.MINIGAMES.find(m => m.id === 'sweep');
  const grades0 = pg.PLAYER_ADVENTURE_GRADES;
  assert.deepEqual([sweep.rounds, sweep.lives], [5, 2]);
  assert.deepEqual(pg.minigameRound(sweep, '일반', 0), { seconds: 7, targets: 3, sprouts: 0, passers: 0, walkMs: 1600 });
  assert.deepEqual(pg.minigameRound(sweep, '고급', 4), { seconds: 3.4, targets: 9, sprouts: 4, passers: 2, walkMs: 800 });
  assert.deepEqual(grades0.map(g => pg.minigameLives(sweep, g)), [3, 2, 2, 2]);
  const heroRounds = Array.from({length:sweep.rounds}, (_,i) => pg.minigameRound(sweep, '영웅', i));
  assert.deepEqual(heroRounds.map(r => r.targets), [8, 9, 10, 10, 11]);
  assert.deepEqual(heroRounds.map(r => r.seconds), [4, 3.8, 3.5, 3.3, 3]);
  assert.deepEqual(heroRounds.map(r => r.sprouts), [5, 5, 6, 6, 6]);
  const grades = [...pg.PLAYER_ADVENTURE_GRADES, '영웅'];
  for (let round = 0; round < sweep.rounds; round++) {
    const rate = grades.map(g => { const r = pg.minigameRound(sweep, g, round); return r.targets / r.seconds; });
    for (let i = 1; i < rate.length; i++) assert.ok(rate[i] > rate[i - 1], 'round ' + round);
  }
  for (const g of grades) {
    const first = pg.minigameRound(sweep, g, 0), last = pg.minigameRound(sweep, g, 4);
    assert.ok(last.seconds < first.seconds && last.targets >= first.targets, g);
  }
}
{
  // 손님 F등급 모험의 재료 칸에는 개수가 없다. 뽑히면 1개로 센다.
  const route = pg.GUEST_ADVENTURES.find(a => a.id === 'clear-monster-remains');
  for (let i = 0; i < 30; i++) {
    queuedRolls = Array.from({ length: 20 }, () => Math.random());
    const trip = { rarity: '고급', pendingLoot: { rank: 'F', table: route.loot } };
    pg.resolveGuestLoot(trip);
    for (const n of Object.values(trip.items)) assert.ok(Number.isSafeInteger(n) && n > 0);
  }
  queuedRolls = [];
}
{
  // 로딩 후부터 성공까지 잰다. 설명서와 탭 전환이 겹쳐도 두 번 재지 않는다.
  let now=0;
  const clock=pg.minigameClock(()=>now);
  now+=5000;clock.play(true);
  now+=1000;clock.pause(true);now+=800;clock.hide(true);
  now+=2500;clock.pause(false);now+=2000;clock.hide(false);
  now+=3234;clock.penalty(5);clock.play(false);now+=700;
  assert.equal(clock.read(),923);
  assert.equal(pg.clearTimeText(clock.read()),'9.23초');
  assert.equal(pg.clearTimeText(600),'6.00초');
  const s=pg.start();
  assert.deepEqual(s.challengeRecords,{});
  s.boardBuilt=true;s.inn=2;
  assert.equal(pg.startPlayerAdventure(s,'영웅','cards'),null);
  s.inn=3;
  assert.equal(pg.startPlayerAdventure(s,'영웅'),null);
  assert.equal(pg.startPlayerAdventure(s,'영웅','bad'),null);
  assert.equal(pg.startPlayerAdventure(s,'고급','cards'),null);
  assert.equal(s.keeper.hp,10);
  s.keeper=game.keeperFrom({lv:10,hp:19});
  const normal=pg.startPlayerAdventure(s,'고급');
  assert.equal(pg.finishPlayerAdventure(s,normal,true,100).record,null);
  assert.deepEqual(s.challengeRecords,{});
  s.keeper.hp=10;
  const first=pg.startPlayerAdventure(s,'영웅','shisen');
  assert.equal(s.keeper.hp,0);
  assert.equal(pg.startPlayerAdventure(s,'영웅','dance'),null);
  const resumed=game.load(JSON.stringify(s));
  assert.equal(pg.refundInterruptedAdventure(resumed),10);
  assert.equal(pg.refundInterruptedAdventure(resumed),0);
  assert.equal(pg.finishPlayerAdventure(s,first,false,1),null);
  assert.equal(s.keeper.hp,0);
  assert.deepEqual(s.challengeRecords,{});
  for(const {id,levels} of pg.MINIGAMES){
    assert.ok(levels.영웅);
    function clear(cs){
      s.keeper.hp=10;
      const run=pg.startPlayerAdventure(s,'영웅',id);
      assert.equal(run.gameId,id);
      assert.equal(run.grade,'영웅');
      assert.ok(pg.playerAdventurePlaces('고급').some(a=>a.id===run.placeId));
      const result=pg.finishPlayerAdventure(s,run,true,cs);
      assert.equal(result.exp,300);
      assert.ok(result.items.length);
      assert.equal(s.adventureRun,null);
      return result.record;
    }
    assert.equal(clear(623).improved,true);
    assert.equal(clear(623).improved,false);
    assert.equal(clear(620).improved,true);
    assert.equal(clear(812).improved,false);
    assert.equal(clear(-1),null);
    assert.deepEqual(s.challengeRecords[id],{bestCs:620,lastCs:812});
  }
  for(const [grade,cost,previous] of [['일반',3,3],['희귀',5,5],['레어',7,8],['고급',9,18],['영웅',10,16]]){
    for(const paid of [undefined,previous,cost]){
      const raw={...s,keeper:game.keeperFrom({lv:30,hp:1}),adventureRun:{grade,cost:paid}};
      const old=game.load(JSON.stringify(raw)),refund=paid??cost;
      assert.equal(pg.refundInterruptedAdventure(old),refund,grade);
      assert.equal(old.keeper.hp,1+refund);
      assert.equal(pg.refundInterruptedAdventure(old),0);
    }
  }
  // 더 빠른 일반 모험으로는 게임별 최고 기록과 직전 기록 모두 바뀌지 않는다.
  const before=JSON.stringify(s.challengeRecords);
  for(const grade of ['일반','희귀','레어','고급']){
    s.keeper.hp=18;
    const run=pg.startPlayerAdventure(s,grade);
    assert.equal(pg.finishPlayerAdventure(s,run,true,100).record,null);
    assert.equal(JSON.stringify(s.challengeRecords),before);
  }
  assert.deepEqual(game.load(JSON.stringify(s)).challengeRecords,s.challengeRecords);
  delete s.challengeRecords;
  assert.deepEqual(game.load(JSON.stringify(s)).challengeRecords,{});
  s.challengeRecords={shisen:{bestCs:2250,lastCs:null}};
  assert.deepEqual(game.load(JSON.stringify(s)).challengeRecords,s.challengeRecords,'서버 최고 기록 복구 시 직전 기록은 비워 둔다');
  s.challengeRecords={other:{bestCs:1},sweep:{bestCs:0},shisen:{bestCs:'1'},dance:{bestCs:0.5},cards:{bestCs:567,lastCs:300}};
  assert.deepEqual(game.load(JSON.stringify(s)).challengeRecords,{cards:{bestCs:567,lastCs:567}});
}
{
  // 미니게임 첫 플레이 설명서를 본 기록: 새 게임은 비어 있고, 옛 저장·이상한 값은 정리한다.
  assert.deepEqual(game.start().minigameGuides, {});
  const raw = JSON.parse(JSON.stringify(game.start()));
  delete raw.minigameGuides;
  assert.deepEqual(game.load(JSON.stringify(raw)).minigameGuides, {});
  raw.minigameGuides = { sweep: true, bad: 'x' };
  assert.deepEqual(game.load(JSON.stringify(raw)).minigameGuides, { sweep: true });
}
{
  // 카드 수, 목표 짝 수, 기회, 외우는 시간과 짝을 맞추는 시간(초)을 각각 검사한다.
  const cards = pg.MINIGAMES.find(m => m.id === 'cards');
  const want = {
    일반: [12, 3, 3, 5, 25],
    희귀: [16, 4, 3, 4, 20],
    레어: [20, 5, 3, 3.5, 17],
    고급: [24, 6, 3, 3, 13], 영웅: [24, 8, 3, 2.8, 10]
  };
  for (const g of Object.keys(want)) {
    const lv = cards.levels[g];
    assert.deepEqual([lv.cols * lv.rows, lv.goal, pg.minigameLives(cards, g), lv.showSec, lv.seconds], want[g], g);
    const faces = Array.from({ length: 20 }, (_, i) => ({ id: 'f' + i }));
    const deck = pg.dealMemoryCards(lv, faces);
    assert.equal(deck.length, lv.cols * lv.rows);
    const counts = {};
    for (const f of deck) counts[f.id] = (counts[f.id] || 0) + 1;
    assert.ok(Object.values(counts).every(n => n === 2), g + ' 모두 짝');
    assert.equal(pg.dealMemoryCards(lv, faces.slice(0, lv.cols * lv.rows / 2 - 1)), null, '그림이 모자라면 null');
  }
}
{
  // 댄스 연습은 일반 모험 네 등급과 영웅 챌린지에 있다. 각 라운드마다 동작이 늘고 시간이 줄어든다.
  const dance = pg.MINIGAMES.find(m => m.id === 'dance');
  assert.equal(dance.rounds, 3);
  assert.equal(dance.lives, 3);
  // 완성된 자세와 중간 그림 모두 같은 팔 길이를 쓴다. 만세도 다음 박자 전에 두 발이 돌아온다.
  const distance = (a, b) => Math.hypot(a[0]-b[0], a[1]-b[1]);
  const ankleY = f => f.legs.map(l => f.waistY + l.ankleY);
  const shortestDemo = Math.min(...Object.values(dance.levels).flat().map(l => l.beatMs)) * .74;
  for (let p = 0; p <= 4; p++) {
    const frames = pg.danceFrames(p, true);
    assert.deepEqual(pg.danceFrames(p, false), [frames.at(-1)], '동작 줄이기는 마지막 자세만 표시');
    assert.ok((frames.length-1) * pg.DANCE_FRAME_MS < shortestDemo);
    for (const frame of frames) {
      for (const [shoulder, elbow, hand] of frame.arms) {
        assert.ok(Math.abs(distance(shoulder, elbow)-7.5) < 1e-6);
        assert.ok(Math.abs(distance(elbow, hand)-7) < 1e-6);
        assert.ok(distance(shoulder, hand) >= 6, '팔꿈치가 접혀 위팔과 아래팔이 겹치지 않는다');
      }
      assert.ok(Math.max(...ankleY(frame)) <= 115.5 + 1e-6);
    }
    assert.equal(frames.some(f => Math.max(...ankleY(f)) < 115), p === 4);
    assert.ok(Math.abs(Math.max(...ankleY(frames.at(-1)))-115.5) < 1e-6);
  }

  const danceSeconds = {일반:[15,13,11], 희귀:[13,11,9], 레어:[11,9,7], 고급:[9,7,6], 영웅:[8,6,5]};
  for (const [i, grade] of Object.keys(danceSeconds).entries()) {
    const rounds = dance.levels[grade];
    assert.equal(rounds.length, dance.rounds);
    assert.deepEqual(rounds.map(r => r.count), grade === '영웅' ? [7, 8, 9] : [2+i, 3+i, 4+i]);
    if (grade === '영웅') assert.deepEqual(rounds.map(r => r.beatMs), [700, 600, 500]);
    assert.deepEqual(rounds.map(r => r.inputMs / 1000), danceSeconds[grade]);
    for (const [j, r] of rounds.entries()) {
      if (j) assert.equal(r.beatMs, rounds[j-1].beatMs - 100);
      if (i) assert.ok(r.beatMs < dance.levels[pg.PLAYER_ADVENTURE_GRADES[i-1]][j].beatMs);
    }
  }
  function watch(d) {
    assert.equal(d.phase, 'ready');
    assert.equal(d.press(1), false);
    d.advance(700);
    for (const pose of d.sequence) {
      assert.equal(d.phase, 'demo');
      assert.equal(d.pose, pose);
      assert.equal(d.press(pose), false);
      d.advance(d.beat-1);
      assert.equal(d.pose, 0, '이어지는 동작 사이에 잠깐 쉰다');
      assert.equal(d.press(pose), false);
      d.advance(1);
    }
    assert.equal(d.phase, 'play');
    assert.equal(d.elapsed, 0);
    assert.equal(d.step, 0);
  }
  for (const levels of Object.values(dance.levels)) {
    const d = pg.dancePractice(levels, dance.lives - 1, () => 0);
    for (const [round, level] of levels.entries()) {
      if (round) d.advance(750);
      assert.equal(d.round, round);
      assert.equal(d.sequence.length, level.count);
      assert.equal(d.limit, level.inputMs);
      assert.notEqual(d.sequence[0], d.sequence[1]);
      assert.ok(d.sequence.every((p,i,a) => p>=1 && p<=4 && (i<2 || p!==a[i-1] || p!==a[i-2])));
      watch(d);
      if (round === 1 || round === 2) {
        const original = [...d.sequence];
        if (round === 1) d.press(d.sequence[0]%4+1);
        else d.advance(d.limit);
        assert.equal(d.phase, 'retry');
        assert.equal(d.error, round === 1 ? 'order' : 'time');
        assert.equal(d.retries, round === 1 ? 1 : 0);
        assert.equal(d.press(d.sequence[0]), false);
        d.advance(950);
        watch(d);
        assert.deepEqual(d.sequence, original);
      }
      d.advance(d.limit-1);
      for (const pose of d.sequence) assert.equal(d.press(pose), true);
      assert.equal(d.phase, round === 2 ? 'won' : 'clear');
      assert.equal(d.press(1), false);
    }
    d.advance(10000);
    assert.equal(d.phase, 'won');
    assert.equal(d.round, 2);
  }
  for (const error of ['time', 'order']) {
    const failed = pg.dancePractice(dance.levels.일반, 0, () => .99);
    watch(failed);
    if (error === 'time') failed.advance(failed.limit);
    else failed.press(failed.sequence[0]%4+1);
    failed.advance(10000);
    assert.equal(failed.phase, 'lost');
    assert.equal(failed.error, error);
    assert.equal(failed.press(failed.sequence[0]), false);
  }
}
{
  // 직접 떠나는 모험은 성공하면 재료(골드 아닌 아이템)를 반드시 하나 이상 받는다. 보장 재료는 그 등급 보상 목록에 있는 것이다.
  for (const g of pg.PLAYER_ADVENTURE_GRADES) {
    const allowed = new Set(pg.playerAdventureLoot(g).map(it => it.id));
    for (let i = 0; i < 400; i++) {
      const s = pg.start(); s.boardBuilt = true; s.inn = 3; s.keeper = game.keeperFrom({lv:30});
      const run = pg.startPlayerAdventure(s, g);
      const reward = pg.finishPlayerAdventure(s, run, true);
      const mats = reward.items.filter(it => it.id !== 'gold' && it.amount > 0);
      assert.ok(mats.length >= 1, g + ' 재료 보장');
      for (const it of reward.items) assert.ok(allowed.has(it.id), g + ' 목록 밖 보상 ' + it.id);
      for (const it of mats) assert.ok(countOfItem(s, it.id) >= it.amount, g + ' 가방에 들어감 ' + it.id);
    }
  }
  function countOfItem(s, id) { const v = s.guestWorld.items[id]; return typeof v === 'number' ? v : (v && v.count) || 0; }
}
{
  // 진행 중인 판: 시작하면 표시가 남고, 끝나면(성공·실패) 지워진다. 끝나지 않은 채 다시 열면 체력을 최대 체력까지 돌려준다.
  const s = pg.start(); s.boardBuilt = true; s.inn = 3; s.keeper.hp = 10;
  const run = pg.startPlayerAdventure(s, '희귀');
  assert.deepEqual(s.adventureRun, { grade: '희귀', cost:5 });
  assert.equal(s.keeper.hp, 5);
  assert.equal(pg.refundInterruptedAdventure(s), 5);
  assert.equal(s.keeper.hp, 10);
  assert.equal(s.adventureRun, null);
  assert.equal(pg.refundInterruptedAdventure(s), 0, '두 번 돌려주지 않는다');
  pg.startPlayerAdventure(s, '일반');
  pg.finishPlayerAdventure(s, run, false);
  assert.equal(s.adventureRun, null, '실패해도 표시를 지운다');
  assert.equal(pg.refundInterruptedAdventure(s), 0);
  pg.startPlayerAdventure(s, '일반');
  s.keeper.hp = pg.keeperStats(s.keeper).hp - 1;
  assert.equal(pg.refundInterruptedAdventure(s), 1, '최대 체력을 넘지 않는다');
  // 저장 복원: 이상한 값은 지우고, 올바른 등급만 남긴다.
  const raw = JSON.parse(JSON.stringify(game.start()));
  raw.adventureRun = { grade: '전설', cost: 99 };
  assert.equal(game.load(JSON.stringify(raw)).adventureRun, null);
  raw.adventureRun = { grade: '레어', cost: 99 };
  assert.deepEqual(game.load(JSON.stringify(raw)).adventureRun, { grade: '레어', cost:7 });
  raw.keeper=game.keeperFrom({lv:10,hp:0});
  raw.adventureRun={grade:'고급'};
  assert.equal(pg.refundInterruptedAdventure(game.load(JSON.stringify(raw))),9);
  delete raw.adventureRun;
  assert.equal(game.load(JSON.stringify(raw)).adventureRun, null);
}
console.log('여관 주인 체력 회복·오프라인 한도, 플레이어 모험 출발·보상·재료 보장·중단 판 환불, 미니게임 난이도·카드 짝 맞추기·댄스 연습·설명서 기록, 모험 재료 개수 검사 통과');

// 의뢰서는 도감에서 만난 손님의 고정된 원본만 사용한다.
{
  const midnight=Date.parse('2026-12-15T00:00:00+09:00'),dayMs=86400000;
  // 앞의 손님 시나리오는 임시 모험지와 재료를 쓰므로 원본 데이터에서 시작한다.
  const game=createGame(math);
  const ids=game.GUEST_CATALOG.map(g=>g.id);
  const f=game.GUEST_CATALOG.filter(g=>g.adventureRank==='F').map(g=>g.id);
  const duck='sleepy-duck',dRank=[duck,'hamtori','dulian','kamo','ollu','sutkong'];
  function fixture(known,level=Math.max(6,...game.GUESTS.filter(g=>known.includes(g.id)).map(g=>g.lodging.level))){
    const s=game.start();
    s.inn=level;s.openingCue='';s.boardBuilt=true;
    s.discovered=known.slice();
    s.guestWorld.introduced=known.slice();
    return s;
  }
  assert.deepEqual(game.REQUEST_GRADES,['일반','희귀','레어','고급','영웅','전설','유니크','레전드']);
  assert.deepEqual(Object.values(game.REQUEST_MAX_GRADE),game.REQUEST_GRADES.slice(1));
  assert.deepEqual(Object.keys(game.REQUEST_WEIGHTS),game.REQUEST_GRADES);
  assert.equal(Object.values(game.REQUEST_WEIGHTS).reduce((a,b)=>a+b),100);
  const catalog=game.REQUEST_CATALOG;
  assert.equal(catalog.length,246);
  assert.equal(new Set(catalog.map(c=>c.id)).size,catalog.length);
  for(const [guestId,first,length] of [['mogu',1601,10],['todok',1701,8],['miyo',1801,10],[duck,1901,12],['hamtori',2001,12],['dulian',2101,12],['jweri',2201,10],['kamo',2301,12],['ollu',2401,12],['rangcho',2501,10],['sutkong',2601,12]]){
    assert.deepEqual(catalog.filter(c=>c.guestId===guestId).map(c=>c.id),
      Array.from({length},(_,i)=>'Q'+(first+i)));
  }
  for(const id of ids){
    const list=catalog.filter(c=>c.guestId===id);
    assert.deepEqual(game.REQUEST_GRADES.map(g=>list.filter(c=>c.grade===g).length),
      f.includes(id)?[4,4,0,0,0,0,0,0]:[4,3,3,dRank.includes(id)?2:0,0,0,0,0]);
  }
  for(const c of catalog){
    assert.match(c.id,/^Q\d{4}$/);
    assert.ok(c.title&&c.story&&!c.story.includes('〔'));
    assert.equal(new Set(c.materials.map(m=>m.id)).size,c.materials.length);
    let total=0,value=0;
    for(const {id,amount} of c.materials){
      assert.ok(Number.isSafeInteger(amount)&&amount>0);
      const item=game.ITEM_CATALOG.get(id),unit=game.MERCHANT_UNIT_GOLD[item.rank][item.grade];
      if(dRank.includes(c.guestId))assert.ok([150,200].includes(unit),c.id);
      else assert.equal(unit,f.includes(c.guestId)?100:150,c.id);
      total+=amount;value+=unit*amount;
    }
    assert.equal(c.gold,value*7/10,c.id);
    const counts=dRank.includes(c.guestId)?{일반:[3,4],희귀:[4,5],레어:[6],고급:[7,8]}:{일반:[3,4],희귀:[5,6],레어:[7]};
    assert.ok(counts[c.grade].includes(total),c.id);
    const s=fixture([c.guestId]),day=game.kstDay(midnight);
    // 등급과 같은 등급 내 순번의 중간값으로 원본 한 장씩 실제 추첨한다.
    const pool=catalog.filter(card=>card.guestId===c.guestId);
    const grades=game.REQUEST_GRADES.filter(g=>pool.some(card=>card.grade===g));
    const weight=gs=>gs.reduce((sum,g)=>sum+game.REQUEST_WEIGHTS[g],0);
    const offset=weight(grades.slice(0,grades.indexOf(c.grade)));
    const sameGrade=pool.filter(card=>card.grade===c.grade);
    queuedRolls.push((offset+game.REQUEST_WEIGHTS[c.grade]/2)/weight(grades),(sameGrade.indexOf(c)+.5)/sameGrade.length);
    assert.ok(game.prepareRequests(s,midnight),c.id);
    assert.deepEqual(s.requests,{day,cards:[{id:c.id,solved:false}]});
    s.guestWorld.items=Object.fromEntries(c.materials.map(m=>[m.id,m.amount]));
    const gold=s.gold;
    assert.ok(game.deliverRequest(s,day,0,midnight));
    assert.equal(s.gold,gold+c.gold);
    assert.deepEqual(s.guestWorld.items,{});
    assert.ok(!game.deliverRequest(s,day,0,midnight));
    const restored=game.load(JSON.stringify(s));
    assert.deepEqual(restored.requests,{day,cards:[{id:c.id,solved:true}]});
    restored.guestWorld.items=Object.fromEntries(c.materials.map(m=>[m.id,m.amount]));
    assert.ok(!game.deliverRequest(restored,day,0,midnight));
    assert.equal(restored.gold,gold+c.gold);
  }
  assert.equal(game.prepareRequests(fixture([]),midnight),false);
  // 새 손님을 만나도 오늘의 의뢰판은 유지하고 다음 날부터 후보에 넣는다.
  for(const newcomer of ['hamtori','jweri','kamo','ollu','rangcho','sutkong']){
    const known=['dodoring','mogu','todok','miyo',duck,newcomer],visits=fixture(known);
    visits.guestWorld.introduced=['dodoring'];
    assert.ok(game.prepareRequests(visits,midnight));
    assert.deepEqual(visits.requests.cards.map(c=>game.requestCard(c).guestId),['dodoring']);
    visits.guestWorld.introduced=known.slice();
    assert.equal(game.prepareRequests(visits,midnight+1),false);
    assert.deepEqual(game.load(JSON.stringify(visits)).requests,visits.requests);
    assert.ok(game.prepareRequests(visits,midnight+dayMs));
    assert.deepEqual(visits.requests.cards.map(c=>game.requestCard(c).guestId).sort(),known.slice().sort());
    assert.deepEqual(game.load(JSON.stringify(visits)).requests,visits.requests);
  }
  let s=fixture(['dodoring','bami','namuna'],3);
  assert.equal(game.prepareRequests(s,midnight),false);
  s.inn=4;s.boardBuilt=false;
  assert.equal(game.prepareRequests(s,midnight),false);
  s.boardBuilt=true;
  s.guestWorld.introduced.pop();
  assert.ok(game.prepareRequests(s,midnight));
  assert.equal(s.requests.cards.length,2);
  assert.deepEqual(new Set(s.requests.cards.map(c=>game.requestCard(c).guestId)),new Set(['dodoring','bami']));
  s.guestWorld.introduced.push('namuna');
  for(const level of [4,5,6]){
    const restored=game.load(JSON.stringify({...s,inn:level}));
    assert.deepEqual(restored.requests,s.requests);
    assert.equal(game.prepareRequests(restored,midnight),false);
  }
  const originalRandom=math.random;
  try{
    let seed=42142;
    math.random=()=>((seed=(Math.imul(1664525,seed)+1013904223)>>>0)/4294967296);
    for(const known of [f,[...f,'solpangu'],ids]){
      const seen=new Set(),grades={일반:0,희귀:0,레어:0,고급:0},days=10000;
      let totalGold=0,units=0;
      s=fixture(known);
      for(let d=0;d<days;d++){
        const now=midnight+d*dayMs;
        assert.ok(game.prepareRequests(s,now));
        const cards=s.requests.cards.map(game.requestCard);
        assert.equal(cards.length,6);
        assert.equal(new Set(cards.map(c=>c.guestId)).size,6);
        grades[cards[0].grade]++;
        for(const c of cards){
          assert.ok(known.includes(c.guestId)&&!c.solved);
          seen.add(c.id);
          totalGold+=c.gold;
          units+=c.materials.reduce((sum,m)=>sum+m.amount,0);
        }
        const before=seed;
        assert.equal(game.prepareRequests(s,now),false);
        assert.equal(seed,before);
      }
      assert.equal(seen.size,catalog.filter(c=>known.includes(c.guestId)).length);
      const expected=known===f?[2/3,1/3,0,0]:known===ids?[54/94,27/94,9/94,4/94]:[.6,.3,.1,0];
      Object.values(grades).forEach((n,i)=>assert.ok(Math.abs(n/days-expected[i])<.02));
      console.log(known.length,'명, 1만일 첫 장',grades,'모두 납품 시 하루 평균',totalGold/days,'골드, 재료',units/days,'개');
    }
  }finally{math.random=originalRandom;}
  // E 손님 한 명의 마지막 레어 후보를 쓰면 나머지는 F 손님만 후보가 된다.
  queuedRolls=Array(12).fill(.999);
  s=fixture([...f,'solpangu']);
  assert.ok(game.prepareRequests(s,midnight));
  assert.deepEqual(s.requests.cards.map(c=>game.requestCard(c).grade),['레어',...Array(5).fill('희귀')]);
  queuedRolls=[];
  const orig=structuredClone(s.requests);
  s.requests.cards[2]={id:'Q9999',solved:true};
  s=game.load(s);
  assert.notEqual(s.requests.cards[2].id,'Q9999');
  assert.ok(s.requests.cards[2].solved);
  assert.equal(new Set(s.requests.cards.map(c=>game.requestCard(c).guestId)).size,6);
  for(const i of [0,1,3,4,5])assert.deepEqual(s.requests.cards[i],orig.cards[i]);
  for(const rewardVersion of [undefined,2]){
    const old=fixture(f);
    old.requests={day:orig.day,rewardVersion,cards:orig.cards.map((slot,i)=>({...game.requestCard(slot),id:undefined,solved:i%2===1}))};
    const migrated=game.load(JSON.stringify(old));
    assert.equal(migrated.requests.cards.filter(c=>c.solved).length,3);
    assert.ok(migrated.requests.cards.every(c=>c.id&&Object.keys(c).length===2));
    assert.equal(game.prepareRequests(migrated,midnight),false);
  }
  s=fixture(ids);
  const day=game.kstDay(midnight-1);
  s.requests={day,cards:[{id:'Q1301',solved:false},{id:'Q0101',solved:false}]};
  const world=s.guestWorld;
  world.items={twig:12,'leaf:희귀':2,'pebble:희귀':3};
  const before=JSON.stringify(s);
  for(const index of [0,1])assert.equal(game.deliverRequest(s,day,index,midnight-1),false);
  assert.equal(JSON.stringify(s),before);
  world.items['twig:희귀']=1;
  assert.equal(game.deliverRequest(s,day,0,midnight),false);
  assert.equal(game.deliverRequest(s,day+1,0,midnight-1),false);
  assert.ok(game.deliverRequest(s,day,0,midnight-1));
  assert.deepEqual(world.items,{twig:12,'pebble:희귀':3});
  assert.equal(s.gold,315);
  s.requestGuideSeen=true;
  const backup=JSON.parse(Buffer.from(game.exportCode(),'base64').toString()).save;
  const restored=game.load(JSON.stringify(backup));
  assert.deepEqual(restored.requests,s.requests);
  assert.equal(restored.requestGuideSeen,true);
  assert.equal(game.prepareRequests(restored,midnight-dayMs-1),false);
  assert.equal(game.deliverRequest(restored,day,0,midnight-1),false);
  assert.equal(restored.gold,315);
  assert.ok(game.prepareRequests(restored,midnight));
  assert.equal(restored.requests.day,day+1);
  assert.ok(restored.requests.cards.every(c=>!c.solved));
  assert.equal(game.deliverRequest(restored,day,0,midnight),false);
  backup.requests.cards[0].gold=99999;
  assert.equal(game.load(backup).requests,null);
}
console.log('고정 의뢰 246장·3만일 추첨·해금·품질 구분·자정·중복 수령 방지·저장 이관 검사 통과');
