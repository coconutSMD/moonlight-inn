// 모량여관 그림 보관함(서비스 워커).
// 주소에 내용 지문(?h=…)이 붙은 그림·글꼴만 이 기기에 보관하고, 다음부터는 서버에 다시 묻지 않고 바로 꺼내 쓴다.
// 지문은 파일 내용이 바뀌면 같이 바뀌므로 옛 그림이 남을 일이 없다.
// 게임 페이지(index.html), 새 버전 표시(version.json), 배경음악은 건드리지 않는다(언제나 서버에서 받는다).
// 그래서 업데이트는 지금처럼 새로고침할 때 바로 적용된다.
// 보관함은 페이지의 로딩 화면이 채우고(같은 이름의 Cache), 쓰지 않게 된 옛 지문 파일은 페이지가 지운다.
// 이 파일은 dev/sw.js가 원본이고 공개판 루트 sw.js는 tools/make-public.py가 복사한다.
const CACHE = 'moonlight-assets:' + new URL(self.registration.scope).pathname;

self.addEventListener('install', () => self.skipWaiting());
self.addEventListener('activate', event => event.waitUntil(self.clients.claim()));

function cacheable(request) {
  if (request.method !== 'GET' || request.headers.has('range')) return false;
  const url = new URL(request.url);
  if (url.origin === 'https://moonlight-inn-images-test.coconutsmd.workers.dev') {
    const match = url.pathname.match(/^\/([0-9a-f]{16})\/img\/(?:guests|hot-spring|restaurant\/dining)\/[\w./-]+\.webp$/);
    return !!match && url.search === '?h=' + match[1].slice(0, 8);
  }
  return url.origin === self.location.origin && url.searchParams.has('h') && /\/(img|fonts)\//.test(url.pathname);
}

self.addEventListener('fetch', event => {
  const request = event.request;
  if (!cacheable(request)) return;
  event.respondWith((async () => {
    try {
      const cache = await caches.open(CACHE);
      const hit = await cache.match(request.url);
      if (hit) return hit;
      // 외부 그림도 미리 읽기와 같은 CORS 응답으로 보관한다. 오류 응답과 다른 주소는 남기지 않는다.
      const local = new URL(request.url).origin === self.location.origin;
      const response = local ? await fetch(request) : await fetch(request.url, {mode:'cors', credentials:'omit', redirect:'error'});
      const valid = local ? response.type === 'basic' :
        response.type === 'cors' && response.headers.get('content-type')?.startsWith('image/webp');
      if (response.ok && valid) event.waitUntil(cache.put(request.url, response.clone()).catch(() => {}));
      return response;
    } catch (error) {
      // 보관함에 문제가 있으면 평소처럼 서버에서 받는다.
      return fetch(request);
    }
  })());
});
