// 달리는 화면에 얹는 판: 시계, 지도, 부스터, 속도, 화면 버튼의 모양.
// 크기는 모두 --u(놀이 칸 짧은 변의 100분의 1쯤)에 맞춘다. 기기가 달라도 배치와 비율이 같다.
// 색은 먹색 #231d2b, 흰색, 금색 #ffc83d만 쓴다. 붉은색은 부스터와 내 자리, 붓자국, 각도 눈금의 너무 깊은 곳에, 푸른색은 순간 부스터에만 쓴다.
window.KartHud=(function(){
'use strict';
// 각도 눈금(도): line부터 버튼을 떼도 이어지고(race-logic.js의 dragAngle), deep부터는 속도를 크게 잃는다. end가 눈금 끝, turn은 화면에서 위아래로 벌어진 각.
const LEAN={line:38,deep:54,end:70,turn:46};
const CSS=`
.adv-field.kart{container-type:size;background:#231d2b}
.kt-view,.kt{position:absolute;inset:0;width:100%;height:100%}
.kt{z-index:1;overflow:hidden;--top:var(--kt-head,0px);--base:calc(min(100cqh,50cqw)/100);--u:var(--base);--big:KartBig,Jua,sans-serif;color:#fff6e2;font:17px/1.5 Jua,"Apple SD Gothic Neo","Malgun Gothic",sans-serif;
  -webkit-user-select:none;user-select:none;-webkit-touch-callout:none;touch-action:none}
.kt,.kt *{box-sizing:border-box;min-width:0}
.kt [hidden]{display:none!important}
.kt-key{cursor:pointer;touch-action:none;-webkit-tap-highlight-color:transparent}
.kt-rush{position:absolute;inset:-10%;pointer-events:none;opacity:0;
  background:repeating-conic-gradient(from 0deg,#fff0 0 2.4deg,var(--w,#fffd) 2.7deg 2.9deg,#fff0 3.4deg 5.3deg,#fff9 5.5deg 5.6deg,#fff0 6deg 9deg);
 -webkit-mask:radial-gradient(closest-side,#0000 60%,#000 100%);mask:radial-gradient(closest-side,#0000 60%,#000 100%)}
/* 달리는 중: 크기는 모두 --u에 맞춰 기기가 달라도 비율이 같다 */
.kt-hud{position:absolute;inset:0;pointer-events:none;font-variant-numeric:tabular-nums;--line:#231d2b;
  --edge:.055em 0 0 var(--line),-.055em 0 0 var(--line),0 .055em 0 var(--line),0 -.055em 0 var(--line),.04em .04em 0 var(--line),-.04em .04em 0 var(--line),.04em -.04em 0 var(--line),-.04em -.04em 0 var(--line),0 .11em 0 var(--line)}
.kt-hud .kt-num i{display:inline-block;width:.58em;font-style:normal;text-align:center}
.kt-hud .kt-num i.kt-point{width:.3em}
.kt-clock{position:absolute;left:calc(var(--u)*5.4);top:calc(var(--top) + var(--u)*2.2);display:grid;gap:calc(var(--u)*1.1);justify-items:start;transform:skewX(-9deg);transform-origin:0 0}
.kt-time{position:relative;height:1.16em;padding:0 .5em 0 .42em;font:clamp(34px,calc(var(--u)*9),78px)/1.2 var(--big);letter-spacing:.01em;color:#fff;text-shadow:var(--edge);white-space:nowrap}
.kt-time::before{content:"";position:absolute;z-index:-1;left:0;right:-.5em;top:.1em;bottom:-.02em;border-left:.09em solid #ffc83d;background:linear-gradient(90deg,#231d2bd9,#231d2b8c 60%,#231d2b00)}
.kt-best{padding:.12em .9em .08em .7em;font-size:clamp(15px,calc(var(--u)*3.3),27px);line-height:1.35;background:#231d2bb8;border-left:.3em solid #ffffff80;color:#ffffff;text-shadow:0 1px 0 #0008}
.kt-best:empty{display:none}
.kt-best.ahead{color:#ffd86a;border-color:#ffc83d}
.kt-side{position:absolute;right:calc(var(--u)*3);top:calc(var(--top) + var(--u)*4.4);display:flex;flex-direction:column;align-items:flex-end;gap:calc(var(--u)*1.8)}
/* 지도: 기와지붕을 얹은 작은 판 */
.kt-map{--mw:clamp(112px,calc(var(--u)*33),250px);--b:calc(var(--mw)/178);position:relative;width:var(--mw);height:calc(var(--mw)*.7027);border-radius:0 0 calc(var(--b)*12) calc(var(--b)*12);background:#231d2b5c}
.kt-map::before,.kt-map::after{content:"";position:absolute}
.kt-map::before{left:calc(var(--b)*-7);right:calc(var(--b)*-7);top:calc(var(--b)*-5);height:calc(var(--b)*4);background:#ffc83d}
.kt-map::after{left:calc(var(--b)*-14);right:calc(var(--b)*-14);top:calc(var(--b)*-17);height:calc(var(--b)*12);background:repeating-linear-gradient(90deg,#2a2f42 0 calc(var(--b)*1.2),#5c6480 calc(var(--b)*3.5),#3a4058 calc(var(--b)*6),#2a2f42 calc(var(--b)*9));clip-path:polygon(7% 0,93% 0,100% 100%,0 100%)}
.kt-map-line{position:absolute;inset:0;width:100%;height:100%}
.kt-map .kt-dot{position:absolute;left:0;top:0;width:calc(var(--b)*20);height:calc(var(--b)*20);margin:calc(var(--b)*-10) 0 0 calc(var(--b)*-10)}
.kt-map .kt-dot svg{display:block;width:100%;height:100%;overflow:visible}
.kt-me{margin:0;width:calc(var(--b)*26)!important;height:calc(var(--b)*26)!important;margin:calc(var(--b)*-13) 0 0 calc(var(--b)*-13)!important}
.kt-tools{display:flex;gap:calc(var(--u)*1.8);pointer-events:auto}
.kt-tools .kt-key{position:relative;width:max(44px,calc(var(--u)*8.6));height:max(44px,calc(var(--u)*8.6));padding:0;border-radius:50%;display:grid;place-items:center;border:max(1.5px,calc(var(--u)*.36)) solid #ffffffb8;background:#231d2b94}
.kt-tools .kt-key:active{transform:scale(.92)}
.kt-tools svg{width:50%}
.kt-sound.off .kt-wave{display:none}
.kt-dash{position:absolute;left:50%;bottom:0;transform:translateX(-50%);display:flex;align-items:flex-end;gap:calc(var(--u)*3)}
.kt-slots{display:flex;gap:calc(var(--u)*1.6);margin-bottom:calc(var(--u)*3)}
/* 부스터 패: 금테를 두른 옻칠 패. 가진 만큼 불이 들어온다 */
.kt-slot{position:relative;width:calc(var(--u)*11.5);height:calc(var(--u)*11.5);border-radius:18%;transform:rotate(-4deg);border:max(1.5px,calc(var(--u)*.3)) solid #ffffff66;background:#231d2b80;display:grid;place-items:center}
.kt-slot:nth-child(2){transform:rotate(5deg) scale(.9)}
.kt-slot svg{position:relative;width:64%;opacity:.3;filter:grayscale(1) brightness(1.7)}
.kt-slot::before,.kt-slot::after{content:"";position:absolute;border-radius:inherit;opacity:0}
.kt-slot::before{inset:7%;border:max(1px,calc(var(--u)*.22)) solid #ffd98a;border-radius:12%}
.kt-slot::after{inset:0;background:linear-gradient(118deg,#fff0 24%,#ffffff70 25% 38%,#fff0 39% 45%,#ffffff40 46% 50%,#fff0 51%)}
.kt-slot.on{border-color:#ffd04a;background:radial-gradient(circle at 50% 55%,#ffb45a 0,#ffb45a00 52%),linear-gradient(160deg,#f5493f,#cf1a28 55%,#8a0d1c);box-shadow:0 0 0 max(1.5px,calc(var(--u)*.3)) #5a0c18,0 calc(var(--u)*.9) calc(var(--u)*1.6) #1a0c2277;animation:kt-card .34s cubic-bezier(.2,1.5,.4,1)}
.kt-slot.on::before,.kt-slot.on::after{opacity:1}
.kt-slot.on svg{opacity:1;filter:drop-shadow(0 2px 1px #0006)}
@keyframes kt-card{from{scale:1.7;opacity:.2}}
/* 속도판: 반원 눈금이 속도만큼 켜진다. 부스터는 금빛, 순간 부스터는 푸른빛 */
.kt-meter{position:relative;width:calc(var(--u)*46);display:grid;justify-items:center;}
.kt-bar{position:relative;z-index:1;width:82%;margin-left:7%;height:calc(var(--u)*3.4);transform:skewX(-20deg);border:max(2px,calc(var(--u)*.4)) solid #ffffff;border-radius:calc(var(--u)*.7);background:#231d2be6;box-shadow:0 0 0 max(1px,calc(var(--u)*.24)) #231d2b,0 3px 8px #1a0c2277}
.kt-bar .kt-fill{position:absolute;inset:0;overflow:hidden}
.kt-gauge,.kt-fresh{position:absolute;inset:0;transform-origin:0 50%;transform:scaleX(0)}
.kt-gauge{background:linear-gradient(#fff3c4,#ffd24f 45%,#ffbe2e)}.kt-fresh{background:linear-gradient(#ffd98a,#f0a52a 45%,#e0901a)}
.kt-bar .kt-fill::after{content:"";position:absolute;inset:0;background:linear-gradient(#ffffff8c 0 26%,#fff0 40%),repeating-linear-gradient(90deg,#0000 0 calc(10% - 2px),#231d2b70 calc(10% - 2px) 10%)}
/* 게이지 왼쪽 불씨: 다 차면 켜진다 */
.kt-ember{position:absolute;z-index:1;left:calc(var(--u)*-6.2);top:50%;width:calc(var(--u)*6.6);height:calc(var(--u)*6.6);margin-top:calc(var(--u)*-3.3);transform:skewX(20deg);border-radius:50%;display:grid;place-items:center;border:max(2px,calc(var(--u)*.4)) solid #ffffff;background:#231d2b;box-shadow:0 0 0 max(1px,calc(var(--u)*.24)) #231d2b}
.kt-ember svg{width:62%;opacity:.55;filter:grayscale(1) brightness(1.5)}
.kt-bar.full,.kt-bar.full .kt-ember{border-color:#fff3b0}
.kt-bar.full{box-shadow:0 0 0 max(1px,calc(var(--u)*.24)) #231d2b,0 0 calc(var(--u)*2) #ffc83d}
.kt-bar.full .kt-ember{background:#d92a30}
.kt-bar.full .kt-ember svg{opacity:1;filter:none}
.kt-dial{position:relative;width:80%;margin-top:calc(var(--u)*.9);aspect-ratio:320/132}
.kt-dial>svg{position:absolute;inset:0;width:100%;height:100%;overflow:visible}
.kt-dial .kt-lit{fill:none;stroke-width:17;stroke-dasharray:0 200;stroke:url(#kt-dialGo)}
.kt-dial .kt-halo{fill:url(#kt-haloBoost);opacity:0;transition:opacity .16s}
.kt-meter.boost .kt-lit{stroke:url(#kt-dialBoost)}.kt-meter.quick .kt-lit{stroke:url(#kt-dialMini)}
.kt-meter.boost .kt-halo{opacity:1}.kt-meter.quick .kt-halo{opacity:1;fill:url(#kt-haloMini)}
.kt-speed{position:absolute;left:0;right:0;bottom:calc(var(--u)*.9);display:flex;align-items:baseline;justify-content:center;transform:skewX(-9deg);line-height:.86;padding-left:calc(var(--u)*2.8)}
.kt-kmh{display:flex;justify-content:flex-end;min-width:1.74em;font:calc(var(--u)*8.8)/.86 var(--big);color:#fff;text-shadow:var(--edge)}
.kt-meter.boost .kt-kmh{color:#ffd86a}.kt-meter.quick .kt-kmh{color:#a6e4ff}
.kt-speed small{position:relative;margin-left:.3em;font-size:max(11px,calc(var(--u)*2.3));color:#ffffff;text-shadow:0 1px 0 #231d2b,0 0 4px #231d2b}
/* 자동 게이지가 차는 동안 켜지는 작은 불 */
.kt-idle{position:absolute;left:.75em;bottom:1.45em;width:.72em;height:.72em;border-radius:50%;background:#ffffff33}
.kt-idle.on{background:#fff;box-shadow:0 0 .5em #fff}
/* 순간 부스터: 드리프트 직후 잠깐만 켜진다. 테두리가 남은 시간. 키보드 판과 화면 버튼이 같은 모양을 쓴다. */
.kt-mini{--t:0;position:relative;width:calc(var(--u)*11.5);height:calc(var(--u)*11.5);padding:0;border:0;border-radius:50%;display:grid;place-items:center;
  background:radial-gradient(closest-side,#231d2b99 89%,#0000 91%),radial-gradient(closest-side,#ffffff99 97%,#0000)}
.kt-mini svg{width:54%;filter:grayscale(1) brightness(1.5);opacity:.42}
.kt-mini.on{background:radial-gradient(closest-side,#0000 60%,#d9f7ff 62% 67%,#0000 69%),radial-gradient(closest-side,#8fe2ff,#1b78dd 62%,#0a3f97 76%,#0000 78%),conic-gradient(#ffffff calc(var(--t)*1turn),#0a3f97 0);box-shadow:0 0 0 max(2px,calc(var(--u)*.4)) #0a2a66,0 0 calc(var(--u)*5) #4cc3ff;animation:kt-card .22s cubic-bezier(.2,1.5,.4,1)}
.kt-mini.on svg{filter:drop-shadow(0 2px 2px #0a2a6699);opacity:1}
.kt-mini.keep svg{filter:none;opacity:1}
.kt-mini b{position:absolute;right:-6%;bottom:-6%;font:max(17px,calc(var(--u)*4.4))/1 var(--big);color:#ffe169;text-shadow:var(--edge)}
.kt-minis{margin-bottom:calc(var(--u)*3)}
/* 완주 글씨는 붉은 붓자국, 바퀴 알림은 먹색 띠 */
.kt-call{position:absolute;left:50%;top:calc(var(--top) + 13%);translate:-50% 0;isolation:isolate;padding:.1em .5em .02em .3em;white-space:nowrap;text-align:center;font:clamp(64px,calc(var(--u)*23),190px)/1.1 var(--big);transform:skewX(-7deg) rotate(-2deg);color:#231d2b;-webkit-text-stroke:.2em #231d2b}
.kt-call:empty{display:none}
.kt-call::before,.kt-call::after{content:"";position:absolute;inset:0}
.kt-call:not(.small)::before{z-index:-1;inset:.1em -.42em -.1em -.16em;background:#cf2a30;-webkit-mask:var(--brush) 0 0/100% 100% no-repeat;mask:var(--brush) 0 0/100% 100% no-repeat}
.kt-call::after{content:attr(data-t);padding:inherit;color:#fffaf0;-webkit-text-stroke:0}
.kt-call.small{top:calc(var(--top) + 15%);padding:.16em 1.5em .1em;font-size:clamp(26px,calc(var(--u)*7.4),64px);transform:skewX(-7deg);color:#fff;-webkit-text-stroke:0;text-shadow:0 .06em 0 #0006}
.kt-call.small::before{z-index:-1;background:linear-gradient(#ffc83d 0 6%,#231d2be0 6% 94%,#ffc83d 94%);clip-path:polygon(0 0,100% 0,calc(100% - .55em) 50%,100% 100%,0 100%,.55em 50%)}
.kt-call.small::after{display:none}
.kt-call.pop{animation:kt-pop .3s cubic-bezier(.2,1.6,.4,1)}
@keyframes kt-pop{from{scale:1.7;opacity:0}}
/* 기술 이름: 붓으로 그은 불길 위에 굵은 글씨 */
.kt-tech,.kt-link{position:absolute;left:61%;white-space:nowrap;opacity:0;transform:translateX(calc(var(--u)*14)) skewX(-9deg) scale(1.25);transform-origin:0 60%;transition:opacity .25s,transform .25s ease-in}
.kt-tech{top:48%;padding:.1em 1em .02em .7em;font:clamp(26px,calc(var(--u)*6.8),58px)/1.25 var(--big);color:#fff;text-shadow:var(--edge)}
.kt-tech::before{content:"";position:absolute;z-index:-1;inset:4% -6% -4% -22%;background:linear-gradient(90deg,#231d2b00,#231d2bd0 22%,#231d2bb8 80%,#231d2b00);clip-path:polygon(0 60%,16% 42%,8% 34%,30% 20%,26% 8%,62% 14%,58% 2%,100% 22%,84% 40%,97% 52%,80% 64%,92% 86%,54% 80%,60% 98%,24% 86%,30% 74%,10% 76%)}
.kt-link{top:calc(48% - var(--u)*7.6);font:clamp(18px,calc(var(--u)*4.4),38px)/1.4 var(--big);color:#fff;text-shadow:var(--edge)}
.kt-link b{font-size:1.6em;line-height:1;margin-left:.2em;color:#ffd86a;font-weight:400}
.kt-tech.on,.kt-link.on{opacity:1;transform:skewX(-9deg);transition:opacity .06s,transform .16s cubic-bezier(.2,1.5,.4,1)}
@container (max-height:420px){.kt-tech{top:34%}.kt-link{top:calc(34% - var(--u)*7.6)}}
/* 각도 눈금: 미끄러지는 동안 카트 바깥쪽 옆에 뜬다. 아래에서 위로 갈수록 깊다. 바늘은 transform으로만 움직여 화면을 다시 그리지 않는다 */
.kt-lean{position:absolute;left:50%;top:59%;width:calc(var(--u)*58);aspect-ratio:1;translate:-50% -50%;opacity:0;transition:opacity .22s}
.kt-lean.on{opacity:1;transition:opacity .06s}
.kt-lean.left{transform:scaleX(-1)}
.kt-lean svg,.kt-lean i{position:absolute;inset:0;width:100%;height:100%}
.kt-lean path{fill:none;stroke-linejoin:round}
.kt-lean .kt-rim{stroke:#231d2b;stroke-width:8.4;stroke-linecap:round}
.kt-lean.go .kt-rim{stroke:#ffc83d}
.kt-lean i::before,.kt-lean i::after{content:"";position:absolute;top:50%;translate:0 -50%;border-radius:calc(var(--u)*.5)}
.kt-lean i::before{right:2.2%;width:12.4%;height:calc(var(--u)*2.7);background:#231d2b}
.kt-lean i::after{right:3.2%;width:10.4%;height:calc(var(--u)*1.7);background:#fff}
.kt-lean.gold i::after{background:#ffd24f}.kt-lean.red i::after{background:#ff5a4f}
.kt-wrong{position:absolute;left:50%;top:calc(var(--top) + 15%);width:min(150px,24cqh);transform:translateX(-50%);animation:kt-wrong .7s ease-in-out infinite alternate}
@keyframes kt-wrong{to{transform:translateX(-50%) scale(1.12)}}
/* 화면 버튼: 크기와 자리는 모두 --u(짧은 변의 100분의 1쯤)로 잡아 기기가 달라도 배치가 같다 */
.kt-pads{position:absolute;inset:0;display:none}
.touch .kt-pads{display:block}
.kt-pads .kt-key{position:absolute;padding:0;touch-action:none;pointer-events:auto}
/* 보이는 것보다 넓게 눌린다 */
.kt-pads .kt-key::after,.kt-wheel::before{content:"";position:absolute;inset:calc(var(--u)*-2.4);border-radius:inherit}
.kt-wheel{--pw:calc(var(--u)*53);--ph:calc(var(--u)*28.5);position:absolute;left:calc(var(--u)*5.3);bottom:calc(var(--u)*8);width:var(--pw);height:var(--ph);pointer-events:auto;touch-action:none}
.kt-wheel::before{inset:calc(var(--u)*-6) calc(var(--u)*-5) calc(var(--u)*-7)}
.kt-wheel .kt-key{top:0;width:48.6%;height:100%;border:0;background:none;pointer-events:none}
.kt-wheel svg{display:block;width:100%;height:100%;overflow:visible;filter:drop-shadow(0 3px 5px #1a0c2255)}
.kt-left{left:0}.kt-right{right:0}.kt-left svg{transform:scaleX(-1)}
.kt-wheel .kt-shape{fill:url(#kt-padIdle);stroke:url(#kt-padEdge);stroke-width:2.6}
.kt-wheel .kt-arrow{fill:none;stroke:#fff;stroke-width:12;stroke-linecap:round;stroke-linejoin:round;opacity:.92}
.kt-wheel .down .kt-shape{fill:url(#kt-padDown);stroke:#fff;stroke-width:4}
.kt-wheel .down .kt-arrow{stroke:#231d2b}
.kt-acts{position:absolute;right:0;bottom:0;transform-origin:85% 85%;transition:transform .22s cubic-bezier(.2,1.6,.4,1),opacity .12s}
.count .kt-acts,.count .kt-back{opacity:0;transform:scale(.6);visibility:hidden}
.kt-drift{--pw:calc(var(--u)*25);--ph:var(--pw);right:calc(var(--u)*7);bottom:calc(var(--u)*8);width:var(--pw);height:var(--ph);border:0;border-radius:50%;background:none}
.kt-drift svg{display:block;width:100%;height:100%;overflow:visible}
.kt-drift .kt-fill{fill:url(#kt-driftIdle)}.kt-drift .kt-ink{color:#fff}.kt-drift .kt-tread{stroke:#231d2b}
.kt-drift.on .kt-fill{fill:url(#kt-driftOn)}.kt-drift.on .kt-ink{color:#231d2b}.kt-drift.on .kt-tread{stroke:#fff}
.kt-drift.down{transform:scale(.94)}
.kt-quick{--pw:calc(var(--u)*14);--ph:var(--pw);right:calc(var(--u)*36.5);bottom:calc(var(--u)*23.5);width:var(--pw);height:var(--ph)}
.kt-quick.down{transform:scale(.92)}
.kt-quick b{font-size:max(16px,calc(var(--u)*4))}
.kt-boost{--pw:calc(var(--u)*30);--ph:calc(var(--u)*14.5);right:calc(var(--u)*7);bottom:calc(var(--u)*37.5);width:var(--pw);height:var(--ph);border:0;background:none}
.kt-boost .kt-slot{position:absolute;left:0;bottom:0;width:calc(var(--u)*13.6);height:calc(var(--u)*13.6)}
.kt-boost .kt-slot:nth-child(2){left:auto;right:0;bottom:calc(var(--u)*2);width:calc(var(--u)*11.4);height:calc(var(--u)*11.4);transform:rotate(5deg)}
.kt-boost.down{transform:scale(.95)}
.kt-back{--pw:max(44px,calc(var(--u)*9.5));--ph:var(--pw);left:calc(var(--u)*3);bottom:calc(var(--u)*46);width:var(--pw);height:var(--ph);border-radius:50%;border:max(1.5px,calc(var(--u)*.36)) solid #ffffff99;background:#231d2b94;display:grid;place-items:center}
.kt-back svg{width:62%}
.kt-back.down{background:#ffffffb0}
.touch .kt-dash .kt-slots,.touch .kt-minis{display:none}
.touch .kt-meter{width:calc(var(--u)*41)}
/* 출발 부스터: 테두리가 다 찼을 때(초록 신호) 톡 */
.kt-turbo{--pw:calc(var(--u)*33);--ph:var(--pw);position:absolute;right:calc(var(--u)*13);bottom:calc(var(--u)*9);width:var(--pw);height:var(--ph);padding:0;border:0;border-radius:50%;background:none;pointer-events:auto;touch-action:none;filter:drop-shadow(0 3px 10px #1a0c2266)}
.kt-turbo:not([hidden]){animation:kt-turbo .32s cubic-bezier(.2,1.7,.4,1)}
@keyframes kt-turbo{from{transform:scale(.3);opacity:0}}
.kt-turbo svg{display:block;width:100%;height:100%;overflow:visible}
.kt-turbo .kt-fill{fill:url(#kt-turboIdle)}
.kt-turbo .kt-ring{fill:none;stroke:#fff3b0;stroke-width:9;stroke-linecap:round;stroke-dasharray:var(--t) 100;transform:rotate(-90deg);transform-origin:50% 50%}
.kt-turbo.hot{filter:drop-shadow(0 0 22px #ffd24a);scale:1.08}
.kt-turbo.hot .kt-fill{fill:url(#kt-turboHot)}
.kt-turbo.down{scale:.95}
.kt-turbo.early{filter:none;opacity:.75}.kt-turbo.early .kt-fill{fill:#5d4a58}.kt-turbo.early .kt-ring{stroke:#a893a2}.kt-turbo.early g{filter:grayscale(1)}
/* 설정에서 옮긴 버튼: --x는 오른쪽 끝에서, --y는 아래에서 버튼 가운데까지의 거리이고 --s는 크기다. 놀이 칸 밖으로는 나가지 않는다.
   버튼이 가까이 붙으면 보이는 것보다 넓게 눌리는 테두리가 옆 버튼을 가리므로, 그 테두리는 모든 버튼 아래에 깐다 */
.kt .kt-moved{--u:calc(var(--base)*var(--s));left:auto;right:clamp(0px,calc(var(--x) - var(--pw)/2),calc(100cqw - var(--pw)));bottom:clamp(0px,calc(var(--base)*var(--y) - var(--ph)/2),calc(100cqh - var(--top) - var(--ph)))}
.free .kt-pads .kt-key::after,.free .kt-wheel::before{z-index:-1}
/* 화면을 훑고 지나가는 먹색 막 */
.kt-wipe{position:absolute;inset:0;overflow:hidden;pointer-events:none;visibility:hidden}
.kt-wipe i{position:absolute;inset:-2% -24%;display:grid;place-items:center;background:#231d2b;border:solid #ffc83d;border-width:0 max(10px,1.3cqw);transform:translateX(-104%) skewX(-12deg)}
.kt-wipe svg{width:clamp(80px,11cqw,150px);transform:skewX(12deg)}
.kt-wipe.shut,.kt-wipe.open{visibility:visible}
.kt-wipe.shut i{animation:kt-shut .3s cubic-bezier(.3,0,.2,1) both}
.kt-wipe.open{animation:kt-gone .36s step-end both}
.kt-wipe.open i{animation:kt-open .36s cubic-bezier(.6,0,.8,.6) both}
@keyframes kt-gone{0%{visibility:visible}100%{visibility:hidden}}
@keyframes kt-shut{to{transform:translateX(0) skewX(-12deg)}}
@keyframes kt-open{from{transform:translateX(0) skewX(-12deg)}to{transform:translateX(104%) skewX(-12deg)}}
/* 완주 무대: 왼쪽 위에 완주 시간. 아래에 뜨는 결과 창이 가리지 않도록 한 줄로 놓는다 */
.kt-end{position:absolute;left:calc(var(--u)*7);top:calc(var(--top) + var(--u)*4);display:flex;align-items:center;gap:calc(var(--u)*7);pointer-events:none}
.kt-end>b{position:relative;isolation:isolate;padding:.1em .5em .02em .3em;font:400 clamp(36px,calc(var(--u)*11),84px)/1.12 var(--big);transform:skewX(-7deg) rotate(-2deg);transform-origin:0 100%;color:#231d2b;-webkit-text-stroke:.2em #231d2b;white-space:nowrap}
.kt-end>b::before,.kt-end>b::after{content:"";position:absolute;inset:0}
.kt-end>b::before{z-index:-1;inset:.1em -.42em -.1em -.16em;background:#cf2a30;-webkit-mask:var(--brush) 0 0/100% 100% no-repeat;mask:var(--brush) 0 0/100% 100% no-repeat}
.kt-end>b::after{content:attr(data-t);padding:inherit;color:#fffaf0;-webkit-text-stroke:0}
.kt-total{display:flex;align-items:baseline;font:clamp(40px,calc(var(--u)*13),110px)/.98 var(--big);color:#fff;-webkit-text-stroke:.14em #231d2b;paint-order:stroke fill;transform:skewX(-7deg);white-space:nowrap;font-variant-numeric:tabular-nums}
.kt-total i{display:inline-block;width:.565em;font-style:normal;text-align:center}
.kt-total i.kt-point{width:.29em}
.kt-total small{font-size:.5em;margin-left:.12em}
.kt-end.best .kt-total{color:#ffd24a}
@media(prefers-reduced-motion:reduce){.kt *{animation:none!important;transition:none!important}}
`;
const flame=(out,inside)=>`<svg viewBox="0 0 48 48" aria-hidden="true"><path d="M25 2c3 10 15 15 15 28a16 16 0 0 1-32 0c0-8 6-11 7-20 4 2 6 5 6 9 3-4 5-10 4-17z" fill="${out}"/><path d="M25 20c2 5 8 8 8 15a9 9 0 0 1-18 0c0-5 4-6 4-11 3 1 4 3 4 5 2-2 3-5 2-9z" fill="${inside}"/></svg>`;
const RED=flame('#fff3b0','#ff5a1f'),BLUE='<svg viewBox="0 0 48 48" aria-hidden="true"><path d="M29 3L9 27h11l-3 18 22-26H27z" fill="#eafcff" stroke="#eafcff" stroke-width="3" stroke-linejoin="round"/></svg>',SLOT=`<span class="kt-slot">${RED}</span>`;
const WHEEL='M30 2C78 12 132 48 154 78Q161 87 154 96C132 126 78 162 34 172Q12 176 5 158Q2 150 7 140C22 108 26 96 26 87C26 74 18 52 5 30Q-1 18 6 9Q14 -1 30 2Z';
const arrow=`<svg viewBox="0 0 160 174" preserveAspectRatio="none" aria-hidden="true"><path class="kt-shape" d="${WHEEL}"/><path class="kt-arrow" d="M76 60L104 87L76 114"/></svg>`;
const ARC='M22.0 134.0 22.3 126.9 23.2 119.9 24.7 112.9 26.7 106.0 29.3 99.3 32.5 92.7 36.2 86.2 40.5 80.0 45.3 74.0 50.5 68.3 56.2 62.8 62.4 57.6 69.0 52.8 76.0 48.3 83.3 44.2 91.0 40.5 99.0 37.1 107.2 34.2 115.6 31.7 124.3 29.7 133.1 28.1 142.0 26.9 151.0 26.2 160.0 26.0 169.0 26.2 178.0 26.9 186.9 28.1 195.7 29.7 204.4 31.7 212.8 34.2 221.0 37.1 229.0 40.5 236.7 44.2 244.0 48.3 251.0 52.8 257.6 57.6 263.8 62.8 269.5 68.3 274.7 74.0 279.5 80.0 283.8 86.2 287.5 92.7 290.7 99.3 293.3 106.0 295.3 112.9 296.8 119.9 297.7 126.9 298.0 134.0';
const PETAL='<svg viewBox="-50 -50 100 100"><g fill="#fff6e2"><ellipse cx="0" cy="-27" rx="13" ry="19"/><ellipse cx="0" cy="-27" rx="13" ry="19" transform="rotate(72)"/><ellipse cx="0" cy="-27" rx="13" ry="19" transform="rotate(144)"/><ellipse cx="0" cy="-27" rx="13" ry="19" transform="rotate(216)"/><ellipse cx="0" cy="-27" rx="13" ry="19" transform="rotate(288)"/></g><circle r="10" fill="#ffc83d"/></svg>';
const key=(name,label,inside)=>`<div class="kt-key kt-${name}" role="button" aria-label="${label}">${inside}</div>`;
const point=(deg,r)=>{const a=(LEAN.turn-LEAN.turn*2*deg/LEAN.end)*Math.PI/180;return (Math.cos(a)*r).toFixed(2)+' '+(Math.sin(a)*r).toFixed(2);};
const arc=(from,to,color,width,name='')=>`<path${name&&` class="${name}"`} d="M${point(from,50)}A50 50 0 0 0 ${point(to,50)}" stroke="${color}" stroke-width="${width}"/>`;
const LEANING=`<svg viewBox="-60 -60 120 120" aria-hidden="true">${arc(0,LEAN.end,'#231d2b',8.4,'kt-rim')}${arc(0,LEAN.end,'#231d2b',6.4)}${arc(0,LEAN.line-1,'#ffffff8c',4)}${arc(LEAN.line+1,LEAN.deep-1,'#ffc83d',4)}${arc(LEAN.deep+1,LEAN.end,'#e8303a',4)}</svg><i></i>`;
const HTML=`<div class="kt-rush"></div>
<div class="kt-hud" hidden>
  <div class="kt-clock"><div class="kt-time kt-num"></div><div class="kt-best"></div></div>
  <div class="kt-side"><div class="kt-map"><canvas class="kt-map-line" width="592" height="416"></canvas><i class="kt-dot kt-ghost" hidden><svg viewBox="0 0 20 20" aria-hidden="true"><circle cx="10" cy="10" r="6" fill="#fff" stroke="#231d2b" stroke-width="3"/></svg></i><i class="kt-dot kt-me"><svg viewBox="0 0 26 26" aria-hidden="true"><path d="M13 1.5L23.5 23 13 17.6 2.5 23z" fill="#f02a33" stroke="#2a1024" stroke-width="5" stroke-linejoin="round"/><path d="M13 1.5L23.5 23 13 17.6 2.5 23z" fill="#f02a33" stroke="#fff" stroke-width="2.4" stroke-linejoin="round"/></svg></i></div>
    <div class="kt-tools">${key('sound','소리 끄기',`<svg viewBox="0 0 24 24" fill="#fff6e2"><path d="M3 9v6h4l6 5V4L7 9z"/><path class="kt-wave" d="M16 8c2 2 2 6 0 8M18.5 5.5c4 3.5 4 9.5 0 13" fill="none" stroke="#fff6e2" stroke-width="2" stroke-linecap="round"/></svg>`)}</div></div>
  <div class="kt-lean">${LEANING}</div><div class="kt-call" aria-live="polite"></div><div class="kt-link"></div><div class="kt-tech"></div>
  <div class="kt-wrong" role="img" aria-label="반대 방향" hidden><svg viewBox="0 0 100 100"><circle cx="50" cy="50" r="46" fill="#e8303a" stroke="#fff" stroke-width="7"/><path d="M33 74V46a17 17 0 0 1 34 0v12" fill="none" stroke="#fff" stroke-width="11" stroke-linecap="round"/><path d="M52 56h30L67 75z" fill="#fff" stroke="#fff" stroke-width="4" stroke-linejoin="round"/></svg></div>
  <div class="kt-dash">
    <div class="kt-slots">${SLOT}${SLOT}</div>
    <div class="kt-meter"><div class="kt-bar"><div class="kt-fill"><div class="kt-gauge"></div><div class="kt-fresh"></div></div><i class="kt-ember">${RED}</i></div>
      <div class="kt-dial"><svg viewBox="0 0 320 132" aria-hidden="true"><path class="kt-halo" d="M-40 132A200 150 0 0 1 360 132Z"/><path d="M4 134A156 126 0 0 1 316 134Z" fill="url(#kt-dialBody)" stroke="#ffffff" stroke-opacity=".85" stroke-width="3"/><path d="${ARC}" fill="none" stroke="#ffffff24" stroke-width="17"/><path class="kt-lit" pathLength="100" d="${ARC}"/><path pathLength="100" d="${ARC}" fill="none" stroke="#231d2b" stroke-width="19" stroke-dasharray="1 4"/></svg><div class="kt-speed"><span class="kt-kmh kt-num"></span><small>km/h<i class="kt-idle"></i></small></div></div></div>
    <div class="kt-minis kt-mini" role="img" aria-label="순간 부스터">${BLUE}<b></b></div>
  </div>
  <svg width="0" height="0" style="position:absolute" aria-hidden="true"><defs><linearGradient id="kt-padIdle" x2="0" y2="1"><stop stop-color="#4a4356" stop-opacity=".3"/><stop offset="1" stop-color="#231d2b" stop-opacity=".42"/></linearGradient><linearGradient id="kt-padEdge" x2="0" y2="1"><stop stop-color="#ffffff" stop-opacity=".5"/><stop offset="1" stop-color="#ffffff" stop-opacity=".3"/></linearGradient><linearGradient id="kt-dialBody" x2="0" y2="1"><stop stop-color="#342c3f" stop-opacity=".9"/><stop offset="1" stop-color="#231d2b" stop-opacity=".9"/></linearGradient><linearGradient id="kt-dialGo" gradientUnits="userSpaceOnUse" x1="22" x2="298"><stop stop-color="#cfc9d8"/><stop offset="1" stop-color="#ffffff"/></linearGradient><linearGradient id="kt-dialBoost" gradientUnits="userSpaceOnUse" x1="22" x2="298"><stop stop-color="#ffb52e"/><stop offset="1" stop-color="#ffe07a"/></linearGradient><linearGradient id="kt-dialMini" gradientUnits="userSpaceOnUse" x1="22" x2="298"><stop stop-color="#4fb4ff"/><stop offset="1" stop-color="#a6e4ff"/></linearGradient><radialGradient id="kt-haloBoost" gradientUnits="userSpaceOnUse" cx="160" cy="132" r="200" gradientTransform="translate(0 33) scale(1 .75)"><stop offset=".55" stop-color="#ffc83d" stop-opacity=".5"/><stop offset="1" stop-color="#ffc83d" stop-opacity="0"/></radialGradient><radialGradient id="kt-haloMini" gradientUnits="userSpaceOnUse" cx="160" cy="132" r="200" gradientTransform="translate(0 33) scale(1 .75)"><stop offset=".55" stop-color="#58b8ff" stop-opacity=".5"/><stop offset="1" stop-color="#2f9bff" stop-opacity="0"/></radialGradient><linearGradient id="kt-padDown" x2="0" y2="1"><stop stop-color="#ffffff" stop-opacity=".95"/><stop offset="1" stop-color="#e6e2ee" stop-opacity=".88"/></linearGradient><radialGradient id="kt-driftIdle" cy=".35"><stop stop-color="#5a5268" stop-opacity=".72"/><stop offset="1" stop-color="#231d2b" stop-opacity=".78"/></radialGradient><radialGradient id="kt-driftOn" cy=".35"><stop stop-color="#ffffff"/><stop offset="1" stop-color="#ece8f2"/></radialGradient><radialGradient id="kt-turboIdle" cy=".4"><stop stop-color="#ee4a44"/><stop offset=".75" stop-color="#d92a30"/><stop offset="1" stop-color="#a3161f"/></radialGradient><radialGradient id="kt-turboHot" cy=".4"><stop stop-color="#fff0b0"/><stop offset=".6" stop-color="#ffc83d"/><stop offset="1" stop-color="#f0a52a"/></radialGradient></defs></svg>
  <div class="kt-pads">
    ${key('back','길 가운데로',`<svg viewBox="0 0 48 48" fill="none" stroke="#fff6e2" stroke-width="5" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M9 22a15 15 0 0 1 27-7M39 26a15 15 0 0 1-27 7"/><path d="M37 6v10H27M11 42V32h10"/></svg>`)}
    <div class="kt-wheel">${key('left','왼쪽',arrow)}${key('right','오른쪽',arrow)}</div>
    <div class="kt-acts">${key('boost','부스터',SLOT+SLOT)}${key('quick kt-mini','순간 부스터',BLUE+'<b></b>')}${key('drift','드리프트',`<svg viewBox="0 0 160 160" aria-hidden="true"><circle cx="80" cy="80" r="77" fill="#231d2b" fill-opacity=".35" stroke="#fff" stroke-opacity=".55" stroke-width="2.5"/><circle class="kt-fill" cx="80" cy="80" r="69" stroke="#fff" stroke-opacity=".9" stroke-width="4"/><g class="kt-ink"><text x="80" y="132" text-anchor="middle" font-size="20" style="font-family:var(--big)" fill="currentColor">드리프트</text><g transform="translate(80 70) scale(1.02) translate(-84 -98)"><path d="M37 128C42 100 62 88 100 91" fill="none" stroke="currentColor" stroke-width="25"/><path d="M96 68L134 95L92 116Z" fill="currentColor" stroke="currentColor" stroke-width="4" stroke-linejoin="round"/></g></g><path class="kt-tread" transform="translate(80 70) scale(1.02) translate(-84 -98)" d="M37 128C42 100 62 88 98 91" fill="none" stroke-width="15" stroke-dasharray="3 6" opacity=".75"/></svg>`)}</div>
  </div>
  <div class="kt-key kt-turbo" role="button" aria-label="출발 부스터" hidden><svg viewBox="0 0 200 200" aria-hidden="true"><circle cx="100" cy="100" r="92" fill="none" stroke="#231d2b88" stroke-width="9"/><circle class="kt-ring" cx="100" cy="100" r="92" pathLength="100"/><circle class="kt-fill" cx="100" cy="100" r="84"/><circle cx="100" cy="100" r="80" fill="none" stroke="#fff2b066" stroke-width="2"/><g transform="translate(52 48) scale(2)"><path d="M25 2c3 10 15 15 15 28a16 16 0 0 1-32 0c0-8 6-11 7-20 4 2 6 5 6 9 3-4 5-10 4-17z" fill="#fff6d0" stroke="#231d2b" stroke-width="3" stroke-linejoin="round" paint-order="stroke"/><path d="M25 20c2 5 8 8 8 15a9 9 0 0 1-18 0c0-5 4-6 4-11 3 1 4 3 4 5 2-2 3-5 2-9z" fill="#ff5a1f"/></g></svg></div>
</div>
<div class="kt-end" hidden><b></b><div class="kt-total"><span></span><small>초</small></div></div>
<div class="kt-wipe" aria-hidden="true"><i>${PETAL}</i></div>
`;
return {CSS,HTML,LEAN};
})();
