/* 환율계산기 서비스 워커 — 앱 설치·오프라인 실행·빠른 로딩
   파일을 고쳐 올릴 때 VERSION을 바꾸면 사용자 기기의 저장본도 새것으로 바뀝니다. */
const VERSION = '2026-12-11';
const SHELL = `fx-shell-${VERSION}`;   // 앱 화면·아이콘
const RUNTIME = 'fx-runtime';          // 글꼴·은행 고시 파일
const SHELL_FILES = [
  './',
  './index.html',
  './manifest.webmanifest',
  './icons/icon-192.png',
  './icons/icon-512.png',
  './icons/icon-maskable-512.png',
  './icons/apple-touch-icon.png'
];

self.addEventListener('install', event => {
  event.waitUntil(
    caches.open(SHELL).then(cache => cache.addAll(SHELL_FILES)).then(() => self.skipWaiting())
  );
});

self.addEventListener('activate', event => {
  event.waitUntil(
    caches.keys()
      .then(keys => Promise.all(keys.filter(k => k.startsWith('fx-shell-') && k !== SHELL).map(k => caches.delete(k))))
      .then(() => self.clients.claim())
  );
});

function withTimeout(promise, ms){
  if(!ms) return promise;
  return Promise.race([promise, new Promise((_, reject) => setTimeout(() => reject(new Error('timeout')), ms))]);
}

// 온라인이면 최신 파일, 연결이 없거나 느리면 저장본
async function networkFirst(request, cacheName, timeoutMs){
  const cache = await caches.open(cacheName);
  try{
    const res = await withTimeout(fetch(request), timeoutMs);
    if(res && res.ok) cache.put(request, res.clone());
    return res;
  }catch(err){
    const hit = await cache.match(request, {ignoreSearch:true});
    if(hit) return hit;
    throw err;
  }
}

// 저장본이 있으면 바로 사용
async function cacheFirst(request, cacheName){
  const cache = await caches.open(cacheName);
  const hit = await cache.match(request);
  if(hit) return hit;
  const res = await fetch(request);
  if(res && (res.ok || res.type === 'opaque')) cache.put(request, res.clone());
  return res;
}

self.addEventListener('fetch', event => {
  const req = event.request;
  if(req.method !== 'GET') return;
  const url = new URL(req.url);

  // 앱 화면
  if(req.mode === 'navigate'){
    event.respondWith(
      networkFirst(req, SHELL, 4000).catch(() => caches.match('./index.html'))
    );
    return;
  }

  if(url.origin === self.location.origin){
    // 수출입은행 고시 파일: 최신 우선
    if(url.pathname.endsWith('/data/kexim.json')){
      event.respondWith(networkFirst(req, RUNTIME));
      return;
    }
    // 아이콘·매니페스트
    event.respondWith(cacheFirst(req, SHELL));
    return;
  }

  // Pretendard 글꼴
  if(url.hostname === 'cdn.jsdelivr.net' && url.pathname.includes('/orioncactus/pretendard')){
    event.respondWith(cacheFirst(req, RUNTIME));
    return;
  }
  // 환율 API 등은 그대로 통과 (앱이 마지막 환율을 따로 저장해 둠)
});
