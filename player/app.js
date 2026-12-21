/* Peripato web player (SPEC 5.5, 7.3).
 * Routes (hash):  #/  library board  ·  #/s/<series>  episode board  ·  #/w/<lesson>[?t=sec]  watch
 *                 #/r/<lesson>[?s=<scene id>]  reading view: per scene its finished picture, a ¶ summary and details
 * Opened from a share link (…/share/<key>/, SPEC 7.1) the same player shows only that one 강의, read-only:
 * no library board, no settings, no share button; every relative fetch stays under share/<key>/.
 * A lesson is build/lesson.json + scenes/sNN/scene.html fragments + build/audio.m4a.
 * The <audio> element is the clock: scene, step, subtitle are all derived from audio.currentTime,
 * so seeking, speed changes and screen-off/on (visibilitychange) need no extra bookkeeping.
 */
(function(){
'use strict';
const $ = (s, el=document) => el.querySelector(s);
const $$ = (s, el=document) => [...el.querySelectorAll(s)];
const esc = s => String(s ?? '').replace(/[&<>"]/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c]));
const fmt = s => { s = Math.max(0, Math.floor(s || 0)); const h = Math.floor(s/3600), m = Math.floor(s/60)%60, x = String(s%60).padStart(2,'0'); return h ? `${h}:${String(m).padStart(2,'0')}:${x}` : `${m}:${x}`; };
const mins = s => Math.max(1, Math.round((s||0)/60)) + '분';
const KIND = {'paper-review':'논문 리뷰', lineage:'논문 계보', theory:'원천 이론', stack:'기술 스택'};
const SPEED_MIN = 0.8, SPEED_MAX = 1.5, SPEED_STEP = 0.05;
const clampSpeed = v => Math.min(SPEED_MAX, Math.max(SPEED_MIN, +(Math.round((+v || 1) / SPEED_STEP) * SPEED_STEP).toFixed(2)));
const speedLabel = v => v.toFixed(2).replace(/\.?0+$/, '') + '×';
const CC_SIZES = {s:['작게', 24], m:['보통', 30], l:['크게', 38]};   // stage px
const DOUBLE_MS = 300, REWIND = 10;
const TAKEAWAY_CLEAR = 3.5;   // s: the finished picture stays clear this long after the page's last step before the takeaway card
const TAKEAWAY_MIN = 3.0;     // s: the takeaway card stays at least this long before the page ends
// phone portrait 확대 보기: the themes' smallest stage text (22 px: kicker, source line, tags, SVG labels) at 11 CSS px
const ZOOM = 11 / 22, PAN_S = 0.5;

const IC = {
  up:'<svg class="ic" viewBox="0 0 24 24"><path d="M11 5 4 12l7 7M4 12h16"/></svg>',
  play:'<svg class="ic fillc" viewBox="0 0 24 24"><path d="M7 4.5v15l12-7.5z"/></svg>',
  pause:'<svg class="ic fillc" viewBox="0 0 24 24"><path d="M6.5 5h4v14h-4zM13.5 5h4v14h-4z"/></svg>',
  prev:'<svg class="ic" viewBox="0 0 24 24"><path d="M15 5l-7 7 7 7"/></svg>',
  next:'<svg class="ic" viewBox="0 0 24 24"><path d="M9 5l7 7-7 7"/></svg>',
  rew:'<svg class="ic" viewBox="0 0 24 24"><path d="M3.5 12a8.5 8.5 0 1 0 2.6-6.1L3.5 8.4"/><path d="M3.5 3.6v4.8h4.8"/><text x="12.4" y="15.6" font-size="7.6" text-anchor="middle" fill="currentColor" stroke="none" font-weight="700">10</text></svg>',
  fwd:'<svg class="ic" viewBox="0 0 24 24"><path d="M20.5 12a8.5 8.5 0 1 1-2.6-6.1l2.6 2.5"/><path d="M20.5 3.6v4.8h-4.8"/><text x="11.6" y="15.6" font-size="7.6" text-anchor="middle" fill="currentColor" stroke="none" font-weight="700">10</text></svg>',
  more:'<svg class="ic" viewBox="0 0 24 24"><circle cx="12" cy="5.5" r="1.6"/><circle cx="12" cy="12" r="1.6"/><circle cx="12" cy="18.5" r="1.6"/></svg>',
  full:'<svg class="ic" viewBox="0 0 24 24"><path d="M4 9V4h5M20 9V4h-5M4 15v5h5M20 15v5h-5"/></svg>',
  close:'<svg class="ic" viewBox="0 0 24 24"><path d="M6 6l12 12M18 6 6 18"/></svg>',
  logo:'<svg viewBox="0 0 24 24"><path d="M6 4l14 8-14 8z"/></svg>',
  gear:'<svg class="ic" viewBox="0 0 24 24"><circle cx="12" cy="12" r="3.2"/><path d="M12 2.8v2.4M12 18.8v2.4M2.8 12h2.4M18.8 12h2.4M5.5 5.5l1.7 1.7M16.8 16.8l1.7 1.7M5.5 18.5l1.7-1.7M16.8 7.2l1.7-1.7"/></svg>',
  share:'<svg class="ic" viewBox="0 0 24 24"><path d="M12 15V3.5M7.5 8 12 3.5 16.5 8"/><path d="M8 11H6a1.5 1.5 0 0 0-1.5 1.5v7A1.5 1.5 0 0 0 6 21h12a1.5 1.5 0 0 0 1.5-1.5v-7A1.5 1.5 0 0 0 18 11h-2"/></svg>',
  spk:'<svg class="ic" viewBox="0 0 24 24"><path d="M4 9v6h4l5 4V5L8 9z"/><path d="M16.5 8.5a5 5 0 0 1 0 7"/></svg>',
  zin:'<svg class="ic" viewBox="0 0 24 24"><circle cx="10.5" cy="10.5" r="6.5"/><path d="M15.4 15.4 20 20M7.5 10.5h6M10.5 7.5v6"/></svg>',
  zout:'<svg class="ic" viewBox="0 0 24 24"><circle cx="10.5" cy="10.5" r="6.5"/><path d="M15.4 15.4 20 20M7.5 10.5h6"/></svg>',
  book:'<svg class="ic" viewBox="0 0 24 24"><path d="M12 6.5C10 5 7 4.5 3.5 5v13c3.5-.5 6.5 0 8.5 1.5 2-1.5 5-2 8.5-1.5V5C17 4.5 14 5 12 6.5zM12 6.5v13"/></svg>',
};

const C = PeripatoClock;   // audio time -> page, step, line (player/clock.js)

const SHARED = /\/share\/[A-Za-z0-9_-]+\//.test(location.pathname);

/* ---------- per-device storage (SPEC 7.2: progress key = person + device) ---------- */
const store = {
  get(k, d){ try{ const v = localStorage.getItem('pp:' + k); return v === null ? d : JSON.parse(v); }catch(e){ return d; } },
  set(k, v){ try{ localStorage.setItem('pp:' + k, JSON.stringify(v)); }catch(e){} },
};
if(!store.get('device')) store.set('device', (crypto.randomUUID ? crypto.randomUUID() : String(Math.random()).slice(2)));
const prog = {
  get: id => store.get('prog:' + id, null),
  set: (id, t, dur) => store.set('prog:' + id, {t, dur, done: t >= dur - 8, at: Date.now()}),
};
function progState(lid, dur){
  const p = prog.get(lid);
  if(!p) return {cls:'', label:'새 강의', frac:0};
  if(p.done) return {cls:'done', label:'다 봄', frac:1};
  return {cls:'now', label:'이어보기 ' + fmt(p.t), frac: Math.min(1, p.t/(dur||p.dur||1))};
}

/* ---------- data ---------- */
let LIB = null;
async function library(force){
  if(LIB && !force) return LIB;
  const r = await fetch('api/library', {cache:'no-store'});
  LIB = await r.json();
  return LIB;
}
const findSeriesOf = lid => (LIB?.series || []).find(s => s.lessons.some(l => l.id === lid));

/* ---------- router ---------- */
let inAppNav = 0;          // how many entries we pushed ourselves (so "up" can use history.back)
let listenLid = null;     // the reading view's 여기부터 듣기 opened the watch view of this lesson (its history entry is right behind)
let readingAt = null;     // the watch view went back to that reading view: open it at this scene
let readTok = 0;           // bumped on every route: a reading view still loading its scenes stops when it changed
function go(hash){ inAppNav++; location.hash = hash; }
function up(hash){ if(inAppNav > 0){ inAppNav--; history.back(); } else location.replace(hash); }
window.addEventListener('hashchange', route);
async function route(){
  const h = location.hash.slice(1) || '/';
  const [path, query] = h.split('?');
  const parts = path.split('/').filter(Boolean);
  if(parts[0] !== 'w') leaveWatch();
  if(parts[0] !== 'w' && parts[0] !== 'r') $$('link[data-theme-css]').forEach(l => l.remove());   // scene themes
  readTok++;
  if(parts[0] !== 'settings'){ player2.pause(); }
  try{
    if(SHARED && !['s', 'w', 'r'].includes(parts[0])){   // a share link opens its one 강의
      const one = (await library()).series[0];
      if(!one) throw new Error('공유가 끊긴 링크입니다');
      return location.replace('#/s/' + encodeURIComponent(one.id));
    }
    if(parts[0] === 'settings') return await settingsView();
    if(parts[0] === 's' && parts[1]) return await seriesView(decodeURIComponent(parts[1]));
    if(parts[0] === 'w' && parts[1]) return await watchView(decodeURIComponent(parts[1]), new URLSearchParams(query || ''));
    if(parts[0] === 'r' && parts[1]) return await readingView(decodeURIComponent(parts[1]), new URLSearchParams(query || ''));
    return await libraryView();
  }catch(err){
    console.error(err);
    $('#app').innerHTML = `<div class="page"><div class="bar"><a class="logo" href="#/"><i>${IC.logo}</i>Peripato</a></div><div class="empty">불러오지 못했습니다: ${esc(err.message)}</div></div>`;
  }
}

/* ---------- library board ---------- */
let kindFilter = store.get('kind', 'all');
async function libraryView(){
  document.title = 'Peripato';
  const lib = await library(true);
  const kinds = [...new Set(lib.series.map(s => s.kind))];
  const list = lib.series.filter(s => kindFilter === 'all' || s.kind === kindFilter);
  $('#app').innerHTML = `<div class="page">
    <div class="bar"><a class="logo" href="#/"><i>${IC.logo}</i>Peripato</a><span class="sp"></span><a class="back" href="#/settings" aria-label="설정" title="설정 · 목소리">${IC.gear}</a></div>
    ${kinds.length > 1 ? `<div class="chips">${['all', ...kinds].map(k => `<button data-k="${k}" class="${k===kindFilter?'on':''}">${k==='all'?'전체':KIND[k]||k}</button>`).join('')}</div>` : ''}
    <div class="head"><div><h1>강의</h1></div><span class="meta">${lib.series.length}개 강의 · ${lib.series.reduce((a,s)=>a+s.count,0)}편</span></div>
    ${list.length ? `<div class="board">${list.map(seriesCard).join('')}</div>`
      : `<div class="empty">아직 패키지된 강의가 없습니다.<br>강의 폴더를 만든 뒤 <code>cd server &amp;&amp; ../.venv/bin/python -m peripato.package ../data/lessons/&lt;id&gt;</code>로 음성과 lesson.json을 만듭니다.</div>`}
  </div>`;
  $$('.chips button').forEach(b => b.onclick = () => { kindFilter = b.dataset.k; store.set('kind', kindFilter); libraryView(); });
  $$('.board .card').forEach(c => c.onclick = () => go(c.dataset.href));
}
function seriesCard(s){
  const done = s.lessons.filter(l => prog.get(l.id)?.done).length;
  const started = s.lessons.some(l => prog.get(l.id));
  const st = done === s.count ? ['done','다 봄'] : started ? ['now', `${done}/${s.count}편 봄`] : ['', '새 강의'];
  return `<button class="card" data-href="#/s/${encodeURIComponent(s.id)}">
    <div class="thumb" style="background-image:url('${esc(s.thumb)}')"><span class="stack">${s.count}편</span><span class="dur">${mins(s.duration)}</span>${done ? `<span class="pg" style="width:${done/s.count*100}%"></span>` : ''}</div>
    <div class="tx"><span class="kind" style="--kc:var(--k-${s.kind})">${KIND[s.kind]||s.kind}</span><b>${esc(s.title)}</b><span><i class="state ${st[0]}">${st[1]}</i></span></div></button>`;
}

/* ---------- episode board ---------- */
// '보기 | 읽기': what tapping an episode opens, the watch view or the reading view. Kept per device (share links too).
const boardMode = () => store.get('board', 'watch') === 'read' ? 'read' : 'watch';
const openHash = lid => (boardMode() === 'read' ? '#/r/' : '#/w/') + encodeURIComponent(lid);
async function seriesView(sid){
  const lib = await library(true);
  const s = lib.series.find(x => x.id === sid);
  if(!s) throw new Error('강의를 찾지 못했습니다: ' + sid);
  document.title = s.title + ' · Peripato';
  $('#app').innerHTML = `<div class="page">
    ${SHARED ? `<div class="bar"><span class="logo"><i>${IC.logo}</i>Peripato</span><span class="sp"></span><span class="shared-tag">공유받은 강의</span></div>`
      : `<div class="bar"><a class="back" href="#/" aria-label="강의 목록으로">${IC.up}</a>
      <nav class="crumb"><b>${esc(s.title)}</b></nav><span class="sp"></span>
      <button class="sharebtn" id="bShare" title="이 강의 공유" aria-label="이 강의 공유">${IC.share}</button></div>`}
    <div class="head"><div><span class="kind" style="--kc:var(--k-${s.kind})">${KIND[s.kind]||s.kind}</span><h1>${esc(s.title)}</h1>${s.desc?`<p>${esc(s.desc)}</p>`:''}</div>
      <span class="meta">${s.count}편 · ${mins(s.duration)}</span></div>
    <div class="mode" role="group" aria-label="회차를 누르면">${[['watch', IC.play, '보기'], ['read', IC.book, '읽기']].map(([m, ic, t]) =>
      `<button data-m="${m}" aria-pressed="${m === boardMode()}">${ic}${t}</button>`).join('')}</div>
    <div class="board open-${boardMode()}">${s.lessons.map(l => {
      const st = progState(l.id, l.duration);
      return `<button class="card" data-lid="${esc(l.id)}">
        <div class="thumb" style="background-image:url('${esc(l.thumb)}')"><span class="dur w">${fmt(l.duration)}</span><span class="dur r">${l.scenes}장면 · 글</span>${st.frac ? `<span class="pg" style="width:${st.frac*100}%"></span>` : ''}</div>
        <div class="tx"><span class="ep">${l.index}편 · ${l.scenes}장면</span><b>${esc(l.title)}</b><span><i class="state ${st.cls}">${st.label}</i></span></div></button>`;
    }).join('')}</div></div>`;
  if(!SHARED){
    $('.bar .back').onclick = e => { e.preventDefault(); up('#/'); };
    $('#bShare').onclick = () => shareBox(s);
  }
  $$('.mode button').forEach(b => b.onclick = () => {
    store.set('board', b.dataset.m);
    $$('.mode button').forEach(x => x.setAttribute('aria-pressed', String(x.dataset.m === boardMode())));
    $('.board').classList.remove('open-watch', 'open-read'); $('.board').classList.add('open-' + boardMode());
  });
  $$('.board .card').forEach(c => c.onclick = () => go(openHash(c.dataset.lid)));
}

/* ---------- share link of one 강의 (SPEC 7.1) ---------- */
const shareUrl = key => new URL('share/' + key + '/', location.href.split('#')[0]).href;
async function shareBox(s){
  const old = $('.cfm'); if(old) old.parentNode.removeChild(old);
  const box = document.createElement('div'); box.className = 'cfm';
  document.body.appendChild(box);
  const key = k => { if(k.key === 'Escape'){ k.stopPropagation(); close(); } };
  const close = () => { if(box.parentNode) box.parentNode.removeChild(box); document.removeEventListener('keydown', key, true); };
  document.addEventListener('keydown', key, true);
  box.onclick = k => { if(k.target === box) close(); };
  const say = msg => { const e = $('.sh-msg', box); if(e) e.textContent = msg; };
  const call = async (url, opt) => { const r = await fetch(url, opt); if(!r.ok) throw new Error(r.status + ' ' + (await r.text()).slice(0, 80)); return r.json(); };
  let link = null;
  function draw(){
    const who = `같은 tailnet에 있는 사람은 로그인 없이 이 강의의 <b>${s.count}편 전체</b>를 볼 수 있습니다. 설정과 다른 강의는 보이지 않습니다.`;
    box.innerHTML = `<div class="cfm-in share-in" role="dialog" aria-modal="true" aria-label="강의 공유"><h3>공유 · ${esc(s.title)}</h3>
      ${link ? `<p>${who}</p>
        <div class="sh-url"><input id="shUrl" readonly value="${esc(shareUrl(link.key))}" aria-label="공유 주소"></div>
        <div class="sh-msg" aria-live="polite"></div>
        <div class="cfm-b"><button class="pill danger" data-cut>링크 끊기</button><span class="sp"></span>
          ${navigator.share ? '<button class="pill" data-send>보내기</button>' : ''}<button class="pill pri" data-copy>복사</button></div>`
      : `<p>링크를 만들면 ${who}</p><div class="sh-msg" aria-live="polite"></div>
        <div class="cfm-b"><button class="pill" data-x>취소</button><button class="pill pri" data-make>링크 만들기</button></div>`}
    </div>`;
    if(!link){
      $('[data-x]', box).onclick = close;
      $('[data-make]', box).onclick = async () => {
        try{ link = await call('api/shares', {method:'POST', headers:{'content-type':'application/json'}, body:JSON.stringify({series: s.id})}); draw(); copy(); }
        catch(e){ say('만들지 못했습니다: ' + e.message); }
      };
      $('[data-make]', box).focus();
      return;
    }
    const inp = $('#shUrl', box);
    inp.onfocus = () => inp.select();
    $('[data-copy]', box).onclick = copy;
    if($('[data-send]', box)) $('[data-send]', box).onclick = () => navigator.share({title: s.title + ' · Peripato', url: inp.value}).catch(() => {});
    $('[data-cut]', box).onclick = e => {
      const b = e.currentTarget;
      if(!b.dataset.sure){ b.dataset.sure = '1'; b.textContent = '정말 끊기'; say('끊으면 이 주소로는 더 볼 수 없습니다. 한 번 더 누르세요'); return; }
      call('api/shares/' + encodeURIComponent(link.key), {method:'DELETE'})
        .then(() => { link = null; draw(); say('링크를 끊었습니다'); })
        .catch(err => say('끊지 못했습니다: ' + err.message));
    };
    $('[data-copy]', box).focus();
  }
  async function copy(){
    const inp = $('#shUrl', box); if(!inp) return;
    try{ await navigator.clipboard.writeText(inp.value); say('주소를 복사했습니다'); }
    catch(_){ inp.focus(); inp.select(); say(document.execCommand && document.execCommand('copy') ? '주소를 복사했습니다' : '주소를 길게 눌러 복사하세요'); }
  }
  try{ link = (await call('api/shares?series=' + encodeURIComponent(s.id), {cache:'no-store'})).links[0] || null; }
  catch(e){ box.innerHTML = `<div class="cfm-in"><h3>공유</h3><p>공유 정보를 불러오지 못했습니다: ${esc(e.message)}</p><div class="cfm-b"><button class="pill" data-x>닫기</button></div></div>`; $('[data-x]', box).onclick = close; return; }
  draw();
}

/* ---------- settings: narrator voices (SPEC 5.3) ---------- */
const ROLES = {peri:{name:'페리', role:'주 강의자', gender:'female', line:'A'}, pato:{name:'파토', role:'감초', gender:'male', line:'B'}};
const player2 = new Audio();
let playToken = 0;
function stopClip(){ ++playToken; player2.pause(); $$('.vplay.on,.vplay.busy').forEach(b => b.classList.remove('on', 'busy')); }
async function playClip(src, btn){
  const tok = ++playToken;
  $$('.vplay.on').forEach(b => b.classList.remove('on'));
  if(btn) btn.classList.add('on');
  player2.pause(); player2.src = await src;
  if(tok !== playToken) return false;
  try{ await player2.play(); await new Promise(r => { player2.onended = player2.onerror = r; }); }catch(e){}
  if(tok === playToken && btn) btn.classList.remove('on');
  return tok === playToken;
}
async function tryUrl(body){
  const r = await fetch('api/tts/try', {method:'POST', headers:{'content-type':'application/json'}, body:JSON.stringify(body)});
  if(!r.ok) throw new Error((await r.text()).slice(0, 120));
  return URL.createObjectURL(await r.blob());
}
async function settingsView(){
  document.title = '설정 · Peripato';
  const data = await fetch('api/voices', {cache:'no-store'}).then(async r => { if(!r.ok) throw new Error((await r.json().catch(() => ({}))).detail || r.status); return r.json(); });   // e.g. a broken settings.json: show why
  const sel = JSON.parse(JSON.stringify(data.settings.voices));
  const tries = data.lines || [];
  let tab = store.get('vtab', 'peri'), eng = 'all';
  const lineOf = who => { const id = store.get('vline-' + who, ROLES[who].line); return tries.find(x => x.id === id) || tries.find(x => x.id === ROLES[who].line) || tries[0]; };
  const sample = (e, v, line) => (data.catalog.samples || []).find(x => x.engine === e && x.voice === v && x.line === line);
  const vlabel = x => { const e = data.engines.find(e => e.id === x.engine); const v = e?.voices.find(v => v.id === x.voice); return `${v?.label || x.voice} · ${e?.name || x.engine}`; };
  // line: an example sentence id (pre-made sample for A/B when there is one), or text: a custom sentence
  async function hear(x, btn, {line, text} = {}){
    if(btn && btn.classList.contains('on')){ stopClip(); return false; }
    const sm = !text && !x.instructions && sample(x.engine, x.voice, line);
    if(btn && !sm) btn.classList.add('busy');
    try{ return await playClip(sm ? 'voices/' + sm.file : tryUrl({engine:x.engine, voice:x.voice, instructions:x.instructions, ...(text ? {text} : {line})}), btn); }
    catch(e){ toastPage('들을 수 없습니다: ' + e.message); if(btn) btn.classList.remove('on'); return false; }
    finally{ if(btn) btn.classList.remove('busy'); }
  }
  function draw(){
    const voices = [], cur = lineOf(tab);
    data.engines.forEach(e => (e.voices || []).forEach(v => { if(v.gender === ROLES[tab].gender && (eng === 'all' || eng === e.id)) voices.push({e, v}); }));
    voices.sort((a, b) => (a.v.bank ? 0 : 1) - (b.v.bank ? 0 : 1) || (a.v.bank && b.v.bank ? parseInt(a.v.label) - parseInt(b.v.label) : 0));  // numbered (fixed) voices first
    const engs = data.engines.filter(e => (e.voices || []).some(v => v.gender === ROLES[tab].gender));
    $('#app').innerHTML = `<div class="page settings">
      <div class="bar"><a class="back" href="#/" aria-label="강의 목록으로">${IC.up}</a><nav class="crumb"><b>설정 · 목소리</b></nav><span class="sp"></span></div>
      <div class="head"><div><h1>목소리</h1><p>강의 음성을 만들 때 쓰는 두 화자의 목소리입니다. 바꾸면 <b>앞으로 만드는 강의</b>에 적용됩니다. 이미 만든 강의는 아래에서 새 목소리로 다시 만들 수 있습니다.</p></div></div>
      <div class="resynth" id="resynth"></div>
      <div class="duo">${Object.entries(ROLES).map(([k, r]) => `<div class="who-card ${k===tab?'on':''}" data-k="${k}">
          <div class="wc-h"><span class="dot ${k}"></span><b>${r.name}</b><span>${r.role} · ${r.gender==='female'?'여성':'남성'}</span></div>
          <div class="wc-v">${esc(vlabel(sel[k]))}</div>
          ${sel[k].instructions ? `<div class="wc-i">말투: ${esc(sel[k].instructions)}</div>` : ''}
          <div class="wc-b"><button class="pill sm vplay" data-hear="${k}">${IC.spk}들어 보기</button><button class="pill sm" data-pick="${k}">${k===tab?'아래에서 고르는 중':'바꾸기'}</button></div></div>`).join('')}</div>
      <div class="try">
        <button class="pill pri vplay" id="dialog">${IC.play}둘이 주고받기 듣기</button>
        <input id="tryText" placeholder="직접 문장을 넣어 지금 고른 ${ROLES[tab].name} 목소리로 듣기" maxlength="300">
        <button class="pill vplay" id="tryGo">${IC.spk}듣기</button>
      </div>
      <h2 class="sh">${ROLES[tab].name}의 목소리 고르기 <span>${ROLES[tab].gender==='female'?'여성':'남성'} 목소리 ${voices.length}개</span></h2>
      <div class="lines">
        <div class="lh">예시 문장 <span>목소리마다 있는 듣기 버튼이 이 문장을 읽습니다</span></div>
        <div class="chips">${tries.map(x => `<button data-line="${esc(x.id)}" class="${x.id===cur.id?'on':''}">${esc(x.title)}<em>${x.who==='pato'?'파토':'페리'}</em></button>`).join('')}</div>
        <p class="ltx">${esc(cur.text)}</p>
      </div>
      <div class="chips">${['all', ...engs.map(e => e.id)].map(id => `<button data-e="${id}" class="${id===eng?'on':''}">${id==='all'?'전체 엔진':esc(data.engines.find(e=>e.id===id).name)}</button>`).join('')}</div>
      <div class="vlist">${voices.map(({e, v}) => {
        const sm = sample(e.id, v.id, ROLES[tab].line), on = sel[tab].engine === e.id && sel[tab].voice === v.id;
        return `<div class="vrow ${on?'on':''}">
          <div class="vt"><b>${esc(v.label || v.id)}</b><span>${esc(e.name)}${v.style ? ' · ' + esc(v.style) : ''}</span>
            <span class="tags">${e.device ? `<i>${esc(e.device)}</i>` : ''}${sm && sm.rtf != null ? `<i title="합성 시간 / 음성 길이">속도 ${(+sm.rtf).toFixed(2)}</i>` : ''}${sm && sm.cer != null ? `<i class="${sm.cer > 0.15 ? 'warn' : ''}" title="받아쓰기 오류율 (낮을수록 또렷)">오류 ${Math.round(sm.cer*100)}%</i>` : ''}${e.license ? `<i title="${esc(e.license)}">${esc(e.license.split(/[(;,]/)[0].replace(/^weights\s+/i, '').trim())}</i>` : ''}</span></div>
          <button class="pill sm vplay hear" data-e="${e.id}" data-v="${v.id}" aria-label="${esc(v.label || v.id)} 듣기">${IC.play}<span>듣기</span></button>
          <button class="pill sm vdel" data-del="${e.id}|${v.id}" aria-label="${esc(v.label || v.id)} 삭제" title="목록에서 삭제"><span>삭제</span></button>
          <button class="pill sm ${on?'pri':''}" data-sel="${e.id}|${v.id}">${on ? '선택됨' : '선택'}</button></div>`;
      }).join('') || '<div class="empty">이 엔진에는 맞는 목소리가 없습니다.</div>'}</div>
      ${(() => { const e = data.engines.find(e => e.id === sel[tab].engine), v = e?.voices.find(v => v.id === sel[tab].voice); return e?.supports_instructions && !v?.bank ? `<div class="instr"><label>${ROLES[tab].name}의 말투 지시 <span>(${esc(e.name)}만 지원)</span></label><input id="instr" value="${esc(sel[tab].instructions || '')}" placeholder="예: 차분하고 또렷하게, 중요한 단어에서 살짝 힘을 준다"><button class="pill sm" id="instrSave">적용</button></div>` : ''; })()}
      <div class="toastp" id="toastp"></div>
    </div>`;
    $('.bar .back').onclick = e => { e.preventDefault(); up('#/'); };
    $$('.who-card').forEach(c => c.onclick = e => { if(e.target.closest('[data-hear]')) return; tab = c.dataset.k; store.set('vtab', tab); draw(); });
    $$('[data-hear]').forEach(b => b.onclick = e => { e.stopPropagation(); hear(sel[b.dataset.hear], b, {line: lineOf(b.dataset.hear).id}); });
    $$('.chips [data-e]').forEach(b => b.onclick = () => { eng = b.dataset.e; draw(); });
    $$('.chips [data-line]').forEach(b => b.onclick = () => { stopClip(); store.set('vline-' + tab, b.dataset.line); draw(); });
    $$('.vrow .hear').forEach(b => b.onclick = () => hear({engine:b.dataset.e, voice:b.dataset.v}, b, {line: cur.id}));
    $$('[data-sel]').forEach(b => b.onclick = async () => {
      const [e, v] = b.dataset.sel.split('|'); sel[tab] = {engine:e, voice:v};
      await save(); draw(); toastPage(`${ROLES[tab].name}: ${vlabel(sel[tab])}`);
    });
    $$('[data-del]').forEach(b => b.onclick = () => {
      const [e, v] = b.dataset.del.split('|'), name = vlabel({engine:e, voice:v});
      const user = Object.keys(sel).find(k => sel[k].engine === e && sel[k].voice === v);
      if(user) return toastPage(`${ROLES[user].name}가 쓰는 목소리입니다. 다른 목소리를 고른 뒤 삭제하세요`);
      confirmBox('이 목소리를 삭제할까요?', `<b>${esc(name)}</b><br>목록과 화자 선택지에서 사라집니다.`, '삭제', async () => {
        stopClip();
        const r = await fetch(`api/voices/${encodeURIComponent(e)}/${encodeURIComponent(v)}`, {method:'DELETE'});
        if(!r.ok) return toastPage('삭제하지 못했습니다: ' + (await r.text()).slice(0, 100));
        Object.assign(data, await r.json()); draw(); toastPage('삭제했습니다: ' + name);
      });
    });
    $('#dialog').onclick = async e => { const b = e.currentTarget; if(b.classList.contains('on')) return stopClip(); if(await hear(sel.peri, b, {line:'A'})) await hear(sel.pato, b, {line:'B'}); };
    $('#tryGo').onclick = e => { const t = $('#tryText').value.trim(); if(t) hear(sel[tab], e.currentTarget, {text: t}); else toastPage('문장을 넣어 주세요'); };
    $('#tryText').onkeydown = e => { if(e.key === 'Enter') $('#tryGo').click(); };
    if($('#instrSave')) $('#instrSave').onclick = async () => { sel[tab].instructions = $('#instr').value.trim(); await save(); draw(); toastPage('말투 지시를 저장했습니다'); };
    paintRs();
  }
  // lessons made with earlier voices: list them and re-make them in the background (server/peripato/resynth.py)
  let rs = null;
  function rsHtml(){
    if(!rs) return '';
    const j = rs.job || {}, n = (rs.stale || []).length;
    const errs = (j.errors || []).map(e => `<li>${esc(e.id)}: ${esc(e.error)}</li>`).join('');
    if(j.running){
      const pct = j.total ? Math.round(100 * j.done / j.total) : 0;
      return `<div class="rs-h"><b>새 목소리로 다시 만드는 중</b><span>${j.done}/${j.total}${j.current ? ' · ' + esc(j.current.title) : ''}</span></div>
        <div class="rs-bar"><i style="width:${pct}%"></i></div><p>다른 화면으로 가도 서버에서 계속 만듭니다. 만드는 동안 강의는 이전 목소리로 그대로 재생됩니다.</p>`;
    }
    if(n) return `<div class="rs-h"><b>이전 목소리로 만든 강의 ${n}개</b><span>${rs.stale.map(x => esc(x.title)).join(' · ')}</span></div>
        <p>강의마다 몇 분 걸립니다. 바뀐 목소리의 문장만 다시 합성하고, 장면과 대본은 그대로입니다.</p>
        <button class="pill sm pri" id="rsGo">새 목소리로 다시 만들기</button>${errs ? `<ul class="rs-err">${errs}</ul>` : ''}`;
    if(j.finished) return `<div class="rs-h"><b>모든 강의가 지금 목소리입니다</b></div>${errs ? `<ul class="rs-err">${errs}</ul>` : ''}`;
    return '';
  }
  function paintRs(){
    const el = $('#resynth'); if(!el) return;
    const h = rsHtml(); el.innerHTML = h; el.classList.toggle('on', !!h);
    if($('#rsGo')) $('#rsGo').onclick = async () => {
      $('#rsGo').disabled = true; $('#rsGo').textContent = '엔진을 확인하는 중…';
      const r = await fetch('api/resynth', {method:'POST', headers:{'content-type':'application/json'}, body:'{}'});
      if(!r.ok){ toastPage('시작하지 못했습니다: ' + (await r.text()).slice(0, 100)); } else rs = await r.json();
      loadRs();
    };
  }
  async function loadRs(){
    try{ rs = await fetch('api/resynth', {cache:'no-store'}).then(r => r.json()); }catch(_){ return; }
    paintRs();
    if(rs.job && rs.job.running) setTimeout(() => { if($('#resynth')) loadRs(); }, 3000);
  }
  async function save(){
    const r = await fetch('api/settings', {method:'PUT', headers:{'content-type':'application/json'}, body:JSON.stringify({voices:sel})});
    if(!r.ok) toastPage('저장하지 못했습니다');
    loadRs();
  }
  draw();
  loadRs();
}
// in-page confirmation (no window.confirm: it blocks the page and looks foreign on phones)
function confirmBox(title, html, okLabel, onOk){
  const old = $('.cfm'); if(old) old.parentNode.removeChild(old);
  const box = document.createElement('div'); box.className = 'cfm';
  box.innerHTML = `<div class="cfm-in" role="alertdialog" aria-modal="true"><h3>${esc(title)}</h3><p>${html}</p>
    <div class="cfm-b"><button class="pill" data-x>취소</button><button class="pill danger" data-ok>${esc(okLabel)}</button></div></div>`;
  document.body.appendChild(box);
  const key = k => { if(k.key === 'Escape'){ k.stopPropagation(); close(); } };
  const close = () => { if(box.parentNode) box.parentNode.removeChild(box); document.removeEventListener('keydown', key, true); };
  document.addEventListener('keydown', key, true);
  box.onclick = k => { if(k.target === box) close(); };
  $('[data-x]', box).onclick = close;
  $('[data-ok]', box).onclick = () => { close(); onOk(); };
  $('[data-x]', box).focus();
}
function toastPage(msg){ const e = $('#toastp'); if(!e) return; e.textContent = msg; e.classList.add('on'); clearTimeout(e._h); e._h = setTimeout(() => e.classList.remove('on'), 2000); }

/* ---------- watch ---------- */
const audio = $('#audio');
let W = null;   // current watch session

function leaveWatch(){
  if(!W) return;
  W.save(); audio.pause(); W.dispose(); W = null;
  document.body.classList.remove('watching');
  $$('link[data-theme-css]').forEach(l => l.remove());
}

function loadThemeCss(theme){
  $$('link[data-theme-css]').forEach(l => l.remove());
  return Promise.all(['themes/base.css', `themes/${theme}/theme.css`].map(href => new Promise(res => {
    const l = document.createElement('link'); l.rel = 'stylesheet'; l.href = href; l.dataset.themeCss = '1';
    l.onload = l.onerror = res; document.head.appendChild(l);
  })));
}

function renderTex(root){
  if(!window.katex) return;
  $$('.tex[data-tex]', root).forEach(e => { try{ katex.render(e.dataset.tex, e, {displayMode: !e.classList.contains('inline'), throwOnError:false, trust:true, strict:false}); }catch(_){} });
}

async function watchView(lid, qs){
  if(W && W.id === lid){ W.go(qs); return; }
  leaveWatch();
  const base = `lessons/${encodeURIComponent(lid)}/`;
  const [L] = await Promise.all([fetch(`api/lessons/${encodeURIComponent(lid)}`, {cache:'no-store'}).then(r => { if(!r.ok) throw new Error('강의를 찾지 못했습니다: ' + lid); return r.json(); }), library()]);
  const ser = findSeriesOf(lid);
  const siblings = ser ? ser.lessons : [];
  const myIdx = siblings.findIndex(x => x.id === lid);
  const nextL = myIdx >= 0 ? siblings[myIdx + 1] : null;
  document.title = L.title + ' · Peripato';
  document.body.classList.add('watching');
  const scenes = L.scenes, N = scenes.length, TOTAL = L.duration;

  $('#app').innerHTML = `<div class="watch idle" id="watch">
    <div class="wv" id="wv">
      <div class="stagebox" id="stagebox"><div id="stage" class="quick"></div></div>
      <div class="cc" id="cc"><div class="ln" id="ccln" hidden></div></div>
      <div class="ripple" id="ripple"></div>
      <div class="toast" id="toast"></div>
      <div class="tk" id="tk" hidden><b>기억할 한 줄</b><span id="tkt"></span></div>
      <button class="parrow l" id="pPrev" aria-label="이전 페이지">${IC.prev}</button>
      <button class="parrow r" id="pNext" aria-label="다음 페이지">${IC.next}</button>
      <button class="bigplay" id="bigplay" aria-label="재생">${IC.play}</button>
      <i class="saprobe" id="saprobe"></i>
    </div>
    <div class="chrome" id="chrome">
      <div class="topb fade" id="topb">
        <button class="rb" id="bUp" aria-label="회차 목록으로" title="회차 목록으로 (Esc)">${IC.up}</button>
        <div class="ttl"><b>${esc(L.title)}</b><span id="where"></span></div>
        <button class="rb" id="bFull" title="전체 화면 (F)">${IC.full}</button>
        <button class="rb" id="bMore" aria-label="메뉴" title="메뉴 · 페이지 목록, 자막, 속도, 퀴즈, 화면 켜 두기">${IC.more}</button>
      </div>
      <div class="botb fade" id="botb">
        <div class="prog" id="prog"><div class="segs" id="segs">${scenes.map(s => `<div class="seg" style="flex:${(s.t1 - s.t0).toFixed(2)}"><i></i></div>`).join('')}</div><div class="knob" id="knob"></div><div class="tip" id="tip"></div></div>
        <div class="crow">
          <button class="rb" id="bPlay" aria-label="재생">${IC.play}</button>
          <button class="rb" id="bRew" title="10초 뒤로 (J)">${IC.rew}</button>
          <button class="rb" id="bFwd" title="10초 앞으로 (L)">${IC.fwd}</button>
          <span class="time" id="time"></span>
          <span class="chap" id="chap"></span><span class="sp"></span>
          <button class="rb pnav" id="cPrev" aria-label="이전 페이지">${IC.prev}</button>
          <button class="rb pnav" id="cNext" aria-label="다음 페이지">${IC.next}</button>
          <button class="rb" id="bRead" aria-label="이 장면부터 글로 읽기" title="이 장면부터 글로 읽기 (R)">${IC.book}</button>
          <button class="rb" id="bZoom"></button>
        </div>
      </div>
      <div class="ccbox"><div class="cc" id="cc2"><div class="ln" id="ccln2" hidden></div></div></div>
      <div class="below">
        <div class="lt">${esc(L.title)}</div>
        <div class="lmr"><div class="lm">${ser ? `<a href="#/s/${encodeURIComponent(ser.id)}">${esc(ser.title)}</a> · ` : ''}${KIND[L.kind]||''} · ${fmt(TOTAL)}</div>
          <button class="pill sm" id="bRead2" title="이 장면부터 글로 읽기">${IC.book}글로 읽기</button></div>
        <div class="plist" id="plist">${scenes.map((s, i) => `<button class="pli" data-i="${i}"><div class="thumb" style="background-image:url('${base}${s.thumb}')"></div><div><b>${i+1}. ${esc(s.title)}</b><span>${fmt(s.t0)}</span></div></button>`).join('')}</div>
      </div>
    </div>
  </div>`;
  await loadThemeCss(L.theme);

  // scenes: fetch every fragment once, keep them all in the stage, show one
  const stage = $('#stage');
  const frags = await Promise.all(scenes.map(s => fetch(base + s.file, {cache:'no-store'}).then(r => r.ok ? r.text() : `<section class="slide"><h2>${esc(s.title)}</h2></section>`)));
  stage.innerHTML = frags.map((h, i) => PeripatoScene.prep(h.trim(), scenes[i].id, base + scenes[i].file.replace(/[^/]*$/, ''))).join('');
  const slides = $$(':scope>.slide', stage);
  slides.forEach(sl => { renderTex(sl); $$('[data-hl]', sl).forEach(e => e._hl0 = e.classList.contains('hl')); });

  audio.src = base + L.audio;
  audio.playbackRate = clampSpeed(store.get('speed', 1));
  audio.preservesPitch = true;

  const state = {si:-1, step:-1, li:-1, mv:[]};
  let pendingT = null;            // wanted position before the audio's metadata has loaded
  const now = () => pendingT ?? (audio.currentTime || 0);
  const ccOn = () => store.get('cc', true);
  const ccSize = () => store.get('ccSize', 'm');
  let scale = 1, raf = 0;

  /* layout: fit the 1280x720 stage, capped at --stage-max (PC), subtitles in the reserved bottom band */
  const wv = $('#wv'), cc = $('#cc'), watch = $('#watch');
  const maxScale = parseFloat(getComputedStyle(document.documentElement).getPropertyValue('--stage-max')) || 1;
  const landTouch = matchMedia('(orientation: landscape) and (pointer: coarse)');
  const portrait = matchMedia('(orientation: portrait)');
  /* phone portrait, 확대 보기 (default; the toggle in the controls row switches to 전체 보기 = fit to width): the stage is
     shown at ZOOM so its small text stays readable, full height, clipped at the sides. The visible window pans to what
     the current step brings in (runPan). */
  const zoomPref = () => store.get('pzoom', true);
  let zoom = false, view = 1280, ox = 0, oy = 0, panX = -1;
  function place(px){ panX = px; stage.style.transform = `translate(${ox - px*scale}px,${oy}px) scale(${scale})`; }
  function fit(){
    const r = wv.getBoundingClientRect();
    const zoomable = portrait.matches && r.width/1280 < ZOOM;
    zoom = zoomable && zoomPref();
    watch.classList.toggle('pzable', zoomable); watch.classList.toggle('pz', zoom);
    watch.style.setProperty('--pzh', 720*ZOOM + 'px');
    const bz = $('#bZoom'); bz.innerHTML = zoom ? IC.zout : IC.zin;
    bz.title = zoom ? '전체 보기 (무대 전체를 폭에 맞춤)' : '확대 보기 (작은 글씨를 크게)'; bz.setAttribute('aria-label', zoom ? '전체 보기' : '확대 보기');
    let gut = false;
    if(zoom){ scale = ZOOM; ox = 0; oy = 0; view = Math.min(1280, r.width/scale); }
    else {
      scale = Math.min(r.width/1280, r.height/720, maxScale);
      ox = (r.width - 1280*scale)/2; oy = (r.height - 720*scale)/2; view = 1280;
      // phone landscape: the stage fills the height and leaves bars at the sides. The controls move into those bars and
      // the stage's subtitle band (app.css .gut), so they never cover the slide. Each bar holds a 44 px button and a
      // 4 px gap beside its safe-area inset (a notch or camera cut-out): the stage moves off-centre, or shrinks, for it.
      gut = landTouch.matches && ox >= 52;
      if(gut){
        const sa = getComputedStyle($('#saprobe')), sl = parseFloat(sa.paddingLeft) || 0, sr = parseFloat(sa.paddingRight) || 0;
        const L = sl + 48, R = sr + 48;
        if(r.width - 1280*scale < L + R){ scale = (r.width - L - R)/1280; oy = (r.height - 720*scale)/2; }
        ox = Math.min(Math.max((r.width - 1280*scale)/2, L), r.width - R - 1280*scale);
        const gxl = ox, gxr = r.width - ox - 1280*scale;
        watch.style.setProperty('--gxl', gxl + 'px'); watch.style.setProperty('--gxr', gxr + 'px'); watch.style.setProperty('--gy', oy + 'px');
        watch.style.setProperty('--bxl', Math.max(sl, (sl + gxl)/2 - 22) + 'px'); watch.style.setProperty('--bxr', Math.max(sr, (sr + gxr)/2 - 22) + 'px');
      }
    }
    watch.classList.toggle('gut', gut);
    watch.style.setProperty('--band', 80*scale + 'px');
    place(0);
    if(zoom && state.si >= 0) runPan(slides[state.si], scenes[state.si], now());
    const y = oy, px = Math.max(14, CC_SIZES[ccSize()][1] * scale);
    cc.style.fontSize = px + 'px';
    cc.style.bottom = (y + Math.max(4, (80*scale - px*1.5)/2)) + 'px';
    $('#tk').style.fontSize = Math.max(16, 30*scale) + 'px';
    $('#cc2').style.fontSize = Math.max(15, Math.min(19, CC_SIZES[ccSize()][1]*0.6)) + 'px';
    $('.ccbox').classList.toggle('off', !ccOn());
  }
  const ro = new ResizeObserver(fit); ro.observe(wv); fit();
  const topRo = new ResizeObserver(() => watch.style.setProperty('--topH', $('#topb').offsetHeight + 'px')); topRo.observe($('#topb'));

  /* time -> page, step, line: player/clock.js */
  const sceneAt = t => C.sceneAt(scenes, t);
  function applyStep(sl, step, quick){
    if(quick) stage.classList.add('quick');
    sl.dataset.step = step;         // camera and other per-step scene CSS: [data-step="k"] (concept-viz 4.8)
    const at = e => PeripatoScene.state(e, step);     // what the step does: design/themes/shell/steps.js
    $$('[data-in]', sl).forEach(e => e.classList.toggle('on', at(e).on));
    $$('[data-out]', sl).forEach(e => e.classList.toggle('off', at(e).off));
    $$('[data-dim]', sl).forEach(e => e.classList.toggle('dim', at(e).dim));
    $$('[data-hl]', sl).forEach(e => e.classList.toggle('hl', e._hl0 || at(e).hl));
    if(quick){ void stage.offsetWidth; requestAnimationFrame(() => stage.classList.remove('quick')); }
  }
  /* scene motion (concept-viz 4.7): a scene's CSS animations run on the audio clock, not the wall clock. Each starts
     when the step of its nearest [data-play="k"] begins (none: the scene's start), so pause, seek and speed follow the audio. */
  function motions(sl, sc){
    if(!sl.getAnimations) return [];
    return sl.getAnimations({subtree:true}).filter(a => a.animationName).map(a => {
      a.pause(); return [a, C.playStart(sc, PeripatoScene.playStep(a.effect && a.effect.target, sl))];
    });
  }
  function runMotion(list, t){
    for(const [a, t0] of list){ const ms = Math.max(0, t - t0) * 1000; if(a.currentTime !== ms) a.currentTime = ms; }
  }
  /* camera (concept-viz 4.8) on the audio clock too. The scene CSS places .cam per step ([data-step="k"] .cam) and
     base.css eases it with a CSS transition, which runs on the wall clock: a seek or pause in the middle of a move
     left it wherever the transition happened to be. The player turns that transition off and plays the same move
     (previous step's transform -> this step's, same duration, delay and easing) as a paused animation whose time
     is (audio time - this step's start), so after any seek the camera is where natural playback has it then. */
  const T_FN = /(?:cubic-bezier|steps|linear)\([^)]*\)|[a-z-]+/g;
  const msOf = v => { const n = parseFloat(v); return isNaN(n) ? 0 : /ms$/.test(v.trim()) ? n : n * 1000; };
  function camPrep(sl, sc){
    if(sl._cam !== undefined) return;
    const els = $$('.cam', sl); sl._cam = null;
    if(!els.length) return;
    const c = {els, key:null, anims:[], dur:[], delay:[], ease:[], at:{}};
    stage.classList.remove('quick'); // .quick turns transitions off; only their settings change here, so none starts
    els.forEach(e => {               // the transform entry of its transition
      const cs = getComputedStyle(e), props = cs.transitionProperty.split(',').map(s => s.trim());
      const i = props.findIndex(p => p === 'transform' || p === 'all'), pick = (v, re) => { const l = re ? v.match(re) || [] : v.split(','); return l.length ? l[i % l.length] : ''; };
      c.dur.push(i < 0 ? 0 : msOf(pick(cs.transitionDuration))); c.delay.push(i < 0 ? 0 : msOf(pick(cs.transitionDelay))); c.ease.push(i < 0 ? 'linear' : pick(cs.transitionTimingFunction, T_FN) || 'ease');
      e.style.transitionProperty = props.filter(p => p !== 'transform' && p !== 'all').join(',') || 'none';
    });
    stage.classList.add('quick');    // trying each step's CSS must not start other per-step transitions (applyStep lifts it)
    const was = sl.dataset.step;
    for(const k of new Set([0, ...sc.cues.map(q => q.step)])){ sl.dataset.step = k; c.at[k] = els.map(e => getComputedStyle(e).transform); }
    if(was === undefined) delete sl.dataset.step; else sl.dataset.step = was;
    sl._cam = c;
  }
  function camStop(sl){ const c = sl && sl._cam; if(c){ c.anims.forEach(a => a && a.cancel()); c.anims = []; c.key = null; } }
  let camDone = qs.has('shot') && qs.has('step');
  function runCam(sl, sc, t){
    const c = sl._cam; if(!c) return;
    const q = sc.cues;
    // the move began at the first cue of the run with this framing (a step whose .cam is the same as the step
    // before does not restart or cut short the move into it)
    const i0 = C.cueAt(sc, t), step = i0 < 0 ? 0 : q[i0].step;
    const i = C.runStart(sc, i0, (x, y) => c.els.every((_, j) => c.at[x]?.[j] === c.at[y]?.[j]));
    const from = i > 0 ? q[i-1].step : 0, t0 = i >= 0 ? q[i].t : sc.t0, key = `${from}>${step}@${t0}`;
    if(key !== c.key){
      camStop(sl); c.key = key;
      c.anims = c.els.map((e, j) => {
        const a = c.at[from]?.[j], b = c.at[step]?.[j];
        if(!c.dur[j] || a === undefined || b === undefined || a === b) return null;
        try{ const x = e.animate([{transform:a}, {transform:b}], {duration:c.dur[j], delay:c.delay[j], easing:c.ease[j], fill:'both'}); x.pause(); return x; }catch(_){ return null; }
      });
    }
    // a review screenshot of a step (?s=&step=&shot) shows the step's framing: the camera's move is finished
    const at = camDone ? 1e9 : Math.max(0, t - t0) * 1000;
    for(const a of c.anims){ if(a && a.currentTime !== at) a.currentTime = at; }
  }
  /* portrait 확대 보기: the visible window pans to what the current step brings in ([data-in] and [data-play] of that
     step, measured with the scene's .cam at that step's framing): centred on them when they fit, else placed to show
     the most of them (area-weighted, so a new card wins over a small label far away; a long line shows its start).
     A step that brings in nothing keeps the last one's place; the page's start shows the left edge (title). Like the
     camera the move runs on the audio clock (PAN_S, eased from the previous step's place), so a seek or a page change
     lands on the right place. */
  function panPrep(sl, sc){
    if(sl._pan) return sl._pan;
    camStop(sl);                     // measure the plain per-step framing, not a camera move in progress
    const P = sl._pan = {}, was = sl.dataset.step, sr = stage.getBoundingClientRect(), k = sr.width/1280;
    const els = $$('[data-in],[data-play]', sl);
    stage.classList.add('quick');
    for(const s of new Set(sc.cues.map(q => q.step))){
      if(!(s > 0)) continue;
      sl.dataset.step = s;
      const rs = [];
      for(const e of els){
        if(+e.dataset.in !== s && +e.dataset.play !== s) continue;
        const b = e.getBoundingClientRect(), l = Math.max(0, (b.left - sr.left)/k), r = Math.min(1280, (b.right - sr.left)/k);
        if(r - l >= 1) rs.push([l, r, (r - l) * Math.max(1, b.height/k)]);
      }
      if(rs.length) P[s] = rs;
    }
    if(was === undefined) delete sl.dataset.step; else sl.dataset.step = was;
    requestAnimationFrame(() => stage.classList.remove('quick'));
    return P;
  }
  const PAN_PAD = 24;                // stage px kept free beside what the window is placed on
  function panAt(P, step){
    if(P._view !== view){ P._view = view; P._at = {}; }
    if(step in P._at) return P._at[step];
    let x = 0;
    for(let k = step; k > 0; k--){
      const rs = P[k]; if(!rs) continue;
      const clamp = v => Math.max(0, Math.min(1280 - view, v));
      const l = Math.min(...rs.map(u => u[0])), r = Math.max(...rs.map(u => u[1]));
      if(r - l + 2*PAN_PAD <= view){ x = clamp((l + r - view)/2); break; }
      let best = -1;
      for(const c of [l - PAN_PAD, ...rs.map(u => u[0] - PAN_PAD), ...rs.map(u => u[1] + PAN_PAD - view)].map(clamp)){
        const sc = rs.reduce((a, u) => a + u[2] * Math.max(0, Math.min(u[1], c + view) - Math.max(u[0], c)) / (u[1] - u[0]), 0);
        if(sc > best + 1e-6){ best = sc; x = c; }
      }
      break;
    }
    return (P._at[step] = x);
  }
  const ease = p => p < .5 ? 4*p*p*p : 1 - Math.pow(-2*p + 2, 3)/2;
  function runPan(sl, sc, t){
    if(!zoom || !sl) return;
    const P = panPrep(sl, sc), q = sc.cues, at = s => panAt(P, s);
    const i0 = C.cueAt(sc, t), to = at(i0 < 0 ? 0 : q[i0].step);
    const i = C.runStart(sc, i0, (x, y) => at(x) === at(y));   // a step that keeps the place does not restart the move
    const from = i > 0 ? at(q[i-1].step) : to;
    const p = camDone || i < 0 ? 1 : Math.min(1, Math.max(0, (t - q[i].t)/PAN_S));
    const x = from + (to - from)*ease(p);
    if(Math.abs(x - panX) > 0.01) place(x);
  }
  function setCC(html){
    for(const id of ['ccln', 'ccln2']){ const e = $('#' + id); e.hidden = !html || !ccOn(); if(html) e.innerHTML = html; }
  }
  /* what opens over the watch view, one of each at a time: the top-bar menu, the page list (ov), a quiz, the end card.
     Every open and close goes through here, and the rules read it: keys go to an open quiz; Escape closes the menu,
     then the page list, then leaves; the controls do not hide while the menu or the page list is open; the takeaway
     card makes way for a quiz; play() drops the end card. */
  const layers = {
    el: {},
    open(name, e){ this.close(name); this.el[name] = e; watch.appendChild(e); return e; },
    close(name){ const e = this.el[name]; delete this.el[name]; if(e) e.remove(); return !!e; },
    isOpen(name){ return !!this.el[name]; },
  };
  /* one-line takeaway (page.takeaway) and multiple-choice quiz (page.quiz, asked when the page ends) */
  const quizOn = () => store.get('quiz', true);
  const quizzes = scenes.filter(s => s.quiz);
  const qkey = 'quiz:' + lid;
  let lastT = -1, quizSc = null;
  function showQuiz(sc){
    quizSc = sc; audio.pause();
    const q = sc.quiz, no = quizzes.indexOf(sc) + 1;
    const e = document.createElement('div'); e.className = 'quiz'; e.id = 'quiz';
    e.innerHTML = `<div class="qbox" role="dialog" aria-label="퀴즈">
      <div class="qh"><span class="qtag">퀴즈</span><span class="qn">${no} / ${quizzes.length}</span></div>
      <div class="qq">${esc(q.q)}</div>
      <div class="qopts">${q.choices.map((c, i) => `<button class="qo" data-i="${i}"><i>${i + 1}</i><span>${esc(c)}</span></button>`).join('')}</div>
      <div class="qfb" hidden><b></b><p>${esc(q.why)}</p></div>
      <div class="qact"><button class="pill" id="qSkip">건너뛰기</button><button class="pill pri" id="qGo" hidden>계속 ▶</button></div>
    </div>`;
    layers.open('quiz', e);
    let done = false;
    const pick = i => {
      if(done || !(i >= 0 && i < q.choices.length)) return; done = true;
      const ok = i === q.answer;
      $$('.qo', e).forEach((b, k) => { b.disabled = true; b.classList.toggle('right', k === q.answer); b.classList.toggle('wrong', k === i && !ok); });
      const fb = $('.qfb', e); fb.hidden = false; fb.classList.toggle('ok', ok); $('b', fb).textContent = ok ? '정답입니다' : '아쉽습니다. 정답은 ' + (q.answer + 1) + '번';
      const res = store.get(qkey, {}); res[sc.id] = ok ? 1 : 0; store.set(qkey, res);
      $('#qSkip').hidden = true; $('#qGo').hidden = false; $('#qGo').focus();
    };
    const close = () => { layers.close('quiz'); play(); };
    $$('.qo', e).forEach(b => b.onclick = () => pick(+b.dataset.i));
    $('#qSkip').onclick = close; $('#qGo').onclick = close;
    e._key = k => {
      if(k >= '1' && k <= '9') pick(+k - 1);
      else if((k === 'Enter' || k === ' ') && done) close();
      else if(k === 'Escape' && !done) close();
    };
  }
  function maybeQuiz(){
    const t = now(), prev = lastT; lastT = t;
    if(layers.isOpen('quiz') && scenes[state.si] !== quizSc) layers.close('quiz');   // paged or sought away: drop the quiz
    if(layers.isOpen('quiz') || audio.paused || document.hidden || !quizOn()) return;
    const sc = scenes[state.si];
    if(sc && sc.quiz && prev >= 0 && prev < sc.quiz_t && t >= sc.quiz_t && sceneAt(prev) === state.si) showQuiz(sc);
  }
  // the card waits until the finished picture has been seen clear (TAKEAWAY_CLEAR s past the page's last step), but
  // always keeps TAKEAWAY_MIN s on screen before the page ends. Same rule as the packager (studio/tools/lesson.py
  // takeaway_start); here it keeps lessons packaged before that rule right too.
  function takeawayAt(sc){
    if(sc._tkAt === undefined){
      const last = sc.cues.filter(c => c.step > 0).pop();
      sc._tkAt = last ? Math.max(sc.takeaway_t, Math.min(last.t + TAKEAWAY_CLEAR, sc.t1 - TAKEAWAY_MIN)) : sc.takeaway_t;
    }
    return sc._tkAt;
  }
  function render(jump){
    const t = now();
    const si = sceneAt(t), sc = scenes[si];
    if(si !== state.si){
      camStop(slides[state.si]);
      slides.forEach((s, i) => s.classList.toggle('cur', i === si));
      camPrep(slides[si], sc);
      state.si = si; state.step = -1; state.li = -1; jump = true;
      $('#where').textContent = `${si+1} / ${N} · ${sc.title}`;
      $('#chap').textContent = sc.title;
      $('#pPrev').disabled = $('#cPrev').disabled = si === 0; $('#pNext').disabled = $('#cNext').disabled = si === N - 1;
      $$('.seg', $('#segs')).forEach((e, i) => e.classList.toggle('cur', i === si));
      $$('.pli').forEach((e, i) => e.classList.toggle('cur', i === si));
      if(navigator.mediaSession && window.MediaMetadata) navigator.mediaSession.metadata = new MediaMetadata({title: `${si+1}. ${sc.title}`, artist: L.title, album: ser ? ser.title : 'Peripato'});
    }
    const tkOn = !!sc.takeaway && t >= takeawayAt(sc) && !layers.isOpen('quiz');
    if(tkOn !== !$('#tk').hidden){ $('#tk').hidden = !tkOn; stage.classList.toggle('tkon', tkOn); }
    if(tkOn && $('#tkt').textContent !== sc.takeaway) $('#tkt').textContent = sc.takeaway;
    const step = C.stepAt(sc, t);
    if(step !== state.step){ applyStep(slides[si], step, jump || state.step === -1); state.step = step; }
    if(jump) state.mv = motions(slides[si], sc);
    runMotion(state.mv, t);
    runPan(slides[si], sc, t);      // before runCam: its first measure of a page stops the camera's move
    runCam(slides[si], sc, t);
    const li = C.lineAt(sc, t);
    if(li < 0 || t > sc.lines[li].t1 + 0.6){ if(state.li !== -2){ setCC(''); state.li = -2; } }
    else {
      const ln = sc.lines[li], ch = ln._c || (ln._c = C.chunks(ln.text));
      const ci = C.chunkAt(ln, ch.length, t);
      const key = li * 100 + ci;
      if(key !== state.li){
        state.li = key;
        const who = ln.who === 'pause' ? '생각해 보기' : (L.speakers[ln.who]?.name || ln.who);
        setCC(`<span class="who ${ln.who}">${esc(who)}</span>${esc(ch[ci])}`);
      }
    }
    $$('.seg i', $('#segs')).forEach((e, i) => { const s = scenes[i]; e.style.width = (Math.min(1, Math.max(0, (t - s.t0)/(s.t1 - s.t0)))*100) + '%'; });
    $('#knob').style.left = (t/TOTAL*100) + '%';
    $('#time').textContent = `${fmt(t)} / ${fmt(TOTAL)}`;
  }
  function loop(){ render(false); maybeQuiz(); raf = requestAnimationFrame(loop); }

  /* controls */
  const setPlayIcon = () => { const p = !audio.paused; watch.classList.toggle('playing', p); for(const id of ['bPlay', 'bigplay']){ $('#' + id).innerHTML = p ? IC.pause : IC.play; $('#' + id).setAttribute('aria-label', p ? '일시정지' : '재생'); } wake(); };
  async function play(){ layers.close('end'); try{ await audio.play(); }catch(e){ toast('재생하려면 ▶를 누르세요'); } }
  const toggle = () => audio.paused ? play() : audio.pause();
  function seek(t){ t = Math.max(0, Math.min(TOTAL - 0.05, t)); if(audio.readyState >= 1){ audio.currentTime = t; pendingT = null; } else pendingT = t; render(true); }
  const page = i => { i = Math.max(0, Math.min(N - 1, i)); seek(scenes[i].t0 + 0.01); poke(); };
  function ripple(fwd){
    const r = $('#ripple'); r.innerHTML = fwd ? `<span>10초 앞으로</span>${IC.fwd}` : `${IC.rew}<span>10초 뒤로</span>`;
    r.classList.toggle('fwd', fwd); r.classList.toggle('rew', !fwd);
    r.classList.add('on'); clearTimeout(r._h); r._h = setTimeout(() => r.classList.remove('on'), 650);
  }
  // double tap: 10 s back (left half) or ahead (right half) on the one audio track, across page boundaries
  function rewind(){ seek(now() - REWIND); ripple(false); }
  function forward(){ seek(now() + REWIND); ripple(true); }
  function toast(msg){ const e = $('#toast'); e.textContent = msg; e.classList.add('on'); clearTimeout(e._h); e._h = setTimeout(() => e.classList.remove('on'), 1600); }
  let idleH;
  function poke(){ watch.classList.remove('idle'); clearTimeout(idleH); idleH = setTimeout(() => { if(!audio.paused && !layers.isOpen('menu') && !layers.isOpen('ov')) watch.classList.add('idle'); }, 2800); }
  function hideChrome(){ clearTimeout(idleH); if(!audio.paused) watch.classList.add('idle'); }

  audio.onplay = audio.onpause = () => { setPlayIcon(); poke(); W && W.save(); };
  audio.onended = () => { setPlayIcon(); W.save(true); endCard(); };
  audio.onseeked = () => render(true);
  audio.onloadedmetadata = () => render(true);

  // tap: single = show/hide controls, double = 10 s back (left half) or 10 s ahead (right half), across pages
  let lastTap = -Infinity, tapH;             // not 0: performance.now() starts at the page load, a first tap is not a double
  $('#stagebox').addEventListener('click', e => {
    const now = performance.now();
    if(now - lastTap < DOUBLE_MS){
      clearTimeout(tapH); lastTap = -Infinity;
      const b = e.currentTarget.getBoundingClientRect();
      if(e.clientX - b.left > b.width / 2) forward(); else rewind();
      poke(); return;
    }
    lastTap = now;
    tapH = setTimeout(() => { if(watch.classList.contains('idle') || audio.paused) poke(); else hideChrome(); }, DOUBLE_MS);
  });
  // horizontal swipe on the slide = page
  let sx = null, sy = null;
  $('#stagebox').addEventListener('touchstart', e => { sx = e.touches[0].clientX; sy = e.touches[0].clientY; }, {passive:true});
  $('#stagebox').addEventListener('touchend', e => { if(sx === null) return; const dx = e.changedTouches[0].clientX - sx, dy = e.changedTouches[0].clientY - sy; if(Math.abs(dx) > 60 && Math.abs(dx) > Math.abs(dy)*1.5){ clearTimeout(tapH); lastTap = -Infinity; page(state.si + (dx < 0 ? 1 : -1)); } sx = null; }, {passive:true});
  // a real mouse only: after a tap the browser sends a compatibility mousemove before mousedown; a poke there showed
  // the controls under the finger, so the tap hit the big ▶ (paused) or the tap handler hid them again at once
  watch.addEventListener('pointermove', e => { if(e.pointerType === 'mouse') poke(); });

  $('#bigplay').onclick = e => { e.stopPropagation(); toggle(); };

  // keep the screen on while playing (Screen Wake Lock API, needs HTTPS). Toggle in the top bar, default on.
  let lock = null;
  const wakeOn = () => store.get('wake', true);
  async function wake(){
    const want = wakeOn() && !audio.paused && !document.hidden && W;
    try{
      if(want && !lock && navigator.wakeLock){ lock = await navigator.wakeLock.request('screen'); lock.addEventListener('release', () => { lock = null; }); }
      else if(!want && lock){ const l = lock; lock = null; await l.release(); }
    }catch(e){ lock = null; }
  }
  function toggleWake(){
    if(!navigator.wakeLock){ toast('이 브라우저는 화면 켜 두기를 지원하지 않습니다'); return; }
    store.set('wake', !wakeOn()); wake(); toast(wakeOn() ? '재생 중 화면을 켜 둡니다' : '화면 켜 두기 끔');
  }
  $('#bPlay').onclick = toggle;
  $('#bRew').onclick = () => seek(now() - REWIND);
  $('#bFwd').onclick = () => seek(now() + REWIND);
  $('#pPrev').onclick = e => { e.stopPropagation(); page(state.si - 1); };
  $('#pNext').onclick = e => { e.stopPropagation(); page(state.si + 1); };
  $('#cPrev').onclick = () => page(state.si - 1);
  $('#cNext').onclick = () => page(state.si + 1);
  $('#bZoom').onclick = () => { store.set('pzoom', !zoomPref()); fit(); toast(zoomPref() ? '확대 보기' : '전체 보기'); poke(); };
  const upHash = ser ? '#/s/' + encodeURIComponent(ser.id) : '#/';
  $('#bUp').onclick = () => up(upHash);
  // to the reading view at this page: stop, keep the place, and put the reading view in this history entry (its ← goes
  // back to the episode board; its 여기부터 듣기 comes here again)
  // (came from 여기부터 듣기: back to that reading entry instead, so the history keeps one reading view)
  const backToReading = listenLid === lid && inAppNav > 0; listenLid = null;
  function toReading(){
    audio.pause(); W && W.save();
    const sc = scenes[state.si];
    if(backToReading){ readingAt = sc ? sc.id : null; inAppNav--; history.back(); return; }
    location.replace('#/r/' + encodeURIComponent(lid) + (sc ? '?s=' + encodeURIComponent(sc.id) : ''));
  }
  $('#bRead').onclick = $('#bRead2').onclick = toReading;
  // fullscreen. The button also locks landscape (Android Chrome). Browsers only allow entering fullscreen
  // from a user gesture, so turning the phone cannot do it alone: in landscape on a touch screen, the first tap
  // anywhere enters fullscreen, and turning back to portrait leaves it (SPEC "위쪽 막대와 전체 화면").
  let autoFull = false;
  const canFull = () => !!(document.fullscreenEnabled && watch.requestFullscreen);
  function enterFull(lockLandscape){
    return watch.requestFullscreen().then(() => { if(lockLandscape) screen.orientation?.lock?.('landscape').catch(() => {}); });
  }
  $('#bFull').onclick = () => {
    if(document.fullscreenElement){ autoFull = false; document.exitFullscreen(); return; }
    if(!canFull()){ toast('이 브라우저는 전체 화면을 지원하지 않습니다'); return; }
    autoFull = false; enterFull(true).catch(() => {});
  };
  function onWatchTap(e){
    if(document.fullscreenElement || !landTouch.matches || !canFull() || e.target.closest('#bFull,#bUp,#bRead')) return;
    enterFull(false).then(() => { autoFull = true; }).catch(() => {});
  }
  watch.addEventListener('click', onWatchTap, true);
  function onTurn(){
    if(landTouch.matches){ if(!document.fullscreenElement && canFull()) toast('화면을 탭하면 전체 화면'); }
    else if(autoFull && document.fullscreenElement){ autoFull = false; document.exitFullscreen().catch(() => {}); }
  }
  landTouch.addEventListener('change', onTurn);
  const onFsChange = () => { if(!document.fullscreenElement) autoFull = false; $('#bFull').classList.toggle('on', !!document.fullscreenElement); };
  document.addEventListener('fullscreenchange', onFsChange);
  $$('.pli').forEach(b => b.onclick = () => { page(+b.dataset.i); play(); });

  // progress bar: tap/drag to seek, tip shows page title
  const pr = $('#prog');
  const posT = x => { const r = pr.getBoundingClientRect(); return Math.max(0, Math.min(1, (x - r.left)/r.width)) * TOTAL; };
  const tipAt = x => { const t = posT(x), tip = $('#tip'); tip.textContent = `${fmt(t)} · ${sceneAt(t)+1}. ${scenes[sceneAt(t)].title}`; tip.style.left = Math.max(60, Math.min(pr.clientWidth - 60, x - pr.getBoundingClientRect().left)) + 'px'; };
  pr.addEventListener('pointerdown', e => { pr.setPointerCapture(e.pointerId); pr.classList.add('drag'); tipAt(e.clientX); seek(posT(e.clientX)); poke(); });
  pr.addEventListener('pointermove', e => { tipAt(e.clientX); if(pr.classList.contains('drag')) seek(posT(e.clientX)); });
  pr.addEventListener('pointerup', () => pr.classList.remove('drag'));
  pr.addEventListener('pointercancel', () => pr.classList.remove('drag'));

  // menus
  const closeMenu = () => layers.close('menu');
  function openMenu(btn, html, bind){
    const had = layers.el.menu?.dataset.for === btn.id; closeMenu(); if(had) return;
    const m = document.createElement('div'); m.className = 'menu'; m.dataset.for = btn.id; m.innerHTML = html;
    layers.open('menu', m);
    const b = btn.getBoundingClientRect(), wr = watch.getBoundingClientRect();
    m.style.right = Math.max(8, wr.right - b.right) + 'px';
    m.style.top = Math.min(b.bottom + 6, wr.bottom - m.offsetHeight - 8) + 'px';
    bind(m); poke();
  }
  document.addEventListener('pointerdown', W_outside, true);
  function W_outside(e){ if(layers.isOpen('menu') && !e.target.closest('.menu') && !e.target.closest('#bMore')) closeMenu(); }
  function setSpeed(v){ v = clampSpeed(v); audio.playbackRate = v; store.set('speed', v); toast('재생 속도 ' + (v === 1 ? '보통' : speedLabel(v))); return v; }
  const stepSpeed = d => setSpeed(audio.playbackRate + d * SPEED_STEP);
  function setCCOn(on){ store.set('cc', on); state.li = -1; fit(); render(true); }
  const ccSizeRow = () => `<div class="row">${Object.entries(CC_SIZES).map(([k, v]) => `<button data-sz="${k}" class="${k===ccSize()?'on':''}">${v[0]}</button>`).join('')}</div>`;
  const bindCCSize = m => $$('[data-sz]', m).forEach(b => b.onclick = () => { store.set('ccSize', b.dataset.sz); $$('[data-sz]', m).forEach(x => x.classList.toggle('on', x === b)); fit(); });

  // the top bar's one menu: page list, subtitles, speed, quiz, keep screen on (keys G C < > Q still work)
  $('#bMore').onclick = e => openMenu(e.currentTarget, `
      <button data-act="ov">페이지 목록</button>
      <h4>자막</h4><button data-act="cc" class="${ccOn()?'on':''}">자막 켜기</button>${ccSizeRow()}
      <h4>재생 속도</h4><div class="row sp"><button data-sd="-1" aria-label="느리게">−</button><button data-act="sp1" id="spv">${speedLabel(audio.playbackRate)}</button><button data-sd="1" aria-label="빠르게">+</button></div>
      <h4>기타</h4>${quizzes.length ? `<button data-act="quiz" class="${quizOn()?'on':''}">퀴즈</button>` : ''}<button data-act="wake" class="${wakeOn()?'on':''}">재생 중 화면 켜 두기</button>`,
    m => {
      $('[data-act=ov]', m).onclick = () => { closeMenu(); overview(); };
      $('[data-act=cc]', m).onclick = e => { setCCOn(!ccOn()); e.currentTarget.classList.toggle('on', ccOn()); };
      bindCCSize(m);
      const spv = $('#spv', m), showSp = () => spv.textContent = speedLabel(audio.playbackRate);
      $$('[data-sd]', m).forEach(b => b.onclick = () => { stepSpeed(+b.dataset.sd); showSp(); });
      spv.onclick = () => { setSpeed(1); showSp(); };
      const q = $('[data-act=quiz]', m); if(q) q.onclick = () => { toggleQuiz(); q.classList.toggle('on', quizOn()); };
      $('[data-act=wake]', m).onclick = e => { toggleWake(); e.currentTarget.classList.toggle('on', wakeOn()); };
    });

  // page overview (slide sorter)
  function overview(){
    if(layers.close('ov')) return;
    closeMenu();
    const t = now(), cur = sceneAt(t);
    const ov = document.createElement('div'); ov.className = 'ov';
    ov.innerHTML = `<div class="ovh"><b>페이지 목록</b><span>${N}장 · ${fmt(TOTAL)}</span><button class="rb" aria-label="닫기">${IC.close}</button></div>
      <div class="grid">${scenes.map((s, i) => `<button class="pgc ${i===cur?'cur':''} ${s.t1 <= t ? 'done' : ''}" data-i="${i}"><div class="thumb" style="background-image:url('${base}${s.thumb}')"><span class="n">${i+1}</span></div><div class="cap"><b>${esc(s.title)}</b><span>${fmt(s.t0)}</span></div></button>`).join('')}</div>`;
    layers.open('ov', ov);
    $('.ovh .rb', ov).onclick = () => layers.close('ov');
    $$('.pgc', ov).forEach(b => b.onclick = () => { layers.close('ov'); page(+b.dataset.i); play(); });
    $('.pgc.cur', ov)?.scrollIntoView({block:'center'});
  }

  function endCard(){
    const e = document.createElement('div'); e.className = 'endcard'; e.id = 'endcard';
    const res = store.get(qkey, {}), asked = quizzes.filter(s => s.id in res), right = asked.filter(s => res[s.id]).length;
    e.innerHTML = `<div class="in">${asked.length ? `<span class="qscore">퀴즈 ${asked.length}개 중 ${right}개 정답</span>` : ''}<b>${nextL ? '다음 회차' : '강의를 다 들었습니다'}</b>${nextL ? `<span>${nextL.index}편 · ${esc(nextL.title)}</span>` : ''}
      <div class="btns"><button class="pill" id="eAgain">처음부터</button><button class="pill" id="eOv">페이지 목록</button>${nextL ? `<button class="pill pri" id="eNext">다음 회차 ▶</button>` : `<button class="pill pri" id="eUp">목록으로</button>`}</div></div>`;
    layers.open('end', e);
    $('#eAgain').onclick = () => { layers.close('end'); seek(0); play(); };
    $('#eOv').onclick = () => { layers.close('end'); overview(); };
    if(nextL) $('#eNext').onclick = () => { inAppNav = Math.max(0, inAppNav); location.replace('#/w/' + encodeURIComponent(nextL.id)); };
    else $('#eUp').onclick = () => up(upHash);
  }

  // keys
  function onKey(e){
    if(e.target.tagName === 'INPUT' || e.metaKey || e.ctrlKey || e.altKey) return;
    const k = e.key;
    if(layers.isOpen('quiz')){ layers.el.quiz._key(k); e.preventDefault(); return; }
    if(k === 'q'){ toggleQuiz(); e.preventDefault(); return; }
    if(k === ' ' || k === 'k'){ toggle(); }
    else if(k === 'ArrowRight' || k === 'PageDown') page(state.si + 1);
    else if(k === 'ArrowLeft' || k === 'PageUp') page(state.si - 1);
    else if(k === 'j') rewind();
    else if(k === 'l') forward();
    else if(k === 'c'){ setCCOn(!ccOn()); toast(ccOn() ? '자막 켬' : '자막 끔'); }
    else if(k === 'g' || k === 'o') overview();
    else if(k === 'f') $('#bFull').click();
    else if(k === 'r') toReading();
    else if(k === '>' || k === '<') stepSpeed(k === '>' ? 1 : -1);
    else if(k === 'Escape'){ if(!layers.close('menu') && !layers.close('ov') && !document.fullscreenElement) up(upHash); }
    else return;
    e.preventDefault(); poke();
  }
  document.addEventListener('keydown', onKey);

  // lock screen / car buttons (Media Session) and screen-off resync
  if(navigator.mediaSession){
    const ms = navigator.mediaSession, h = (a, f) => { try{ ms.setActionHandler(a, f); }catch(_){} };
    h('play', play); h('pause', () => audio.pause());
    h('previoustrack', () => page(state.si - 1)); h('nexttrack', () => page(state.si + 1));
    h('seekbackward', () => seek(now() - REWIND)); h('seekforward', () => seek(now() + REWIND));
  }
  const onVis = () => { if(!document.hidden){ render(true); wake(); } else W && W.save(); };
  document.addEventListener('visibilitychange', onVis);
  const saveTimer = setInterval(() => !audio.paused && W && W.save(), 5000);

  function toggleQuiz(){ store.set('quiz', !quizOn()); toast(quizOn() ? '퀴즈 켬' : '퀴즈 끔'); }

  // ?t= / ?s=&step= (review screenshots): the time a link asks for, or null
  function linkT(q){
    if(q.has('t')) return +q.get('t');
    if(!q.has('s')) return null;
    const sc = scenes[+q.get('s')] || scenes[0]; let t = sc.t0 + 0.01;
    if(q.has('step')){ const c = sc.cues.find(c => c.step >= +q.get('step')); if(c) t = c.t + 0.01; }
    return t;
  }
  function shotMode(q){
    watch.classList.toggle('shot', q.has('shot')); $('#bigplay').hidden = q.has('shot');
    if(q.has('shot')) watch.classList.add('idle');
  }
  W = {
    id: lid,
    // the same lesson's link with another ?s=&step= / ?t= (only the hash changed): go there, playing or paused as it was
    go(q){ camDone = q.has('shot') && q.has('step'); shotMode(q); const t = linkT(q); if(t !== null) seek(t); else render(true); },
    save(done){ const t = done ? TOTAL : now(); if(t > 1) prog.set(lid, t, TOTAL); },
    dispose(){ if(lock){ lock.release().catch(() => {}); lock = null; } cancelAnimationFrame(raf); ro.disconnect(); clearInterval(saveTimer); document.removeEventListener('keydown', onKey); document.removeEventListener('visibilitychange', onVis); document.removeEventListener('pointerdown', W_outside, true); document.removeEventListener('fullscreenchange', onFsChange); landTouch.removeEventListener('change', onTurn); topRo.disconnect(); audio.onplay = audio.onpause = audio.onended = audio.onseeked = audio.onloadedmetadata = null; audio.removeAttribute('src'); audio.load(); },
  };

  // start: ?t= / ?s=&step= (review screenshots) / saved progress
  const p = prog.get(lid), asked = linkT(qs);
  const t0 = asked ?? (p && !p.done && p.t > 3 ? p.t - 2 : 0);
  pendingT = t0;
  // pendingT, not t0: a hash change (W.go) before the metadata loaded has moved it
  const startAt = () => { if(pendingT !== null){ audio.currentTime = pendingT; pendingT = null; } render(true); };
  if(audio.readyState >= 1) startAt(); else audio.addEventListener('loadedmetadata', startAt, {once:true});
  render(true); setPlayIcon(); poke(); loop();
  shotMode(qs);
  if(!qs.has('shot') && qs.get('autoplay') !== '0') play();
  if(p && !p.done && p.t > 3 && !qs.has('t') && !qs.has('s')) toast('이어서 재생 · ' + fmt(t0));
}


/* ---------- reading view (#/r/<lesson>[?s=<scene id>]) ---------- */
/* One page to scroll, a card per scene (B 카드형): its picture (build/reading/sNN.webp, else the scene drawn at its last
   step), a number badge and n/N, 여기부터 듣기, the title, its summary (one ¶ per paragraph) and '상세 해설 +' folded.
   Scene chips in the sticky bar jump to a card. The text is reading.json beside the lesson
   ({"scenes":[{"id","summary":[...],"details"}]}); a scene without one shows its script lines from lesson.json. */
// the markdown of reading.json, and only it: blank-line paragraphs, "- " and "1. " lists, **bold**, `code`, ### heading,
// $inline$ and $$display$$ math (KaTeX). Everything else is text: HTML is escaped.
function md(src){
  const keep = [], disp = new Set();
  const hold = h => '\u0001' + (keep.push(h) - 1) + '\u0002';
  const tex = (t, display) => {
    if(window.katex){ try{ return katex.renderToString(t, {displayMode: display, throwOnError: false, strict: false}); }catch(_){} }
    return `<code>${esc(t)}</code>`;
  };
  let s = String(src ?? '').replace(/\r\n?/g, '\n');
  s = s.replace(/`([^`\n]+)`/g, (_, c) => hold(`<code>${esc(c)}</code>`));
  s = s.replace(/\$\$([\s\S]+?)\$\$/g, (_, t) => { const h = hold(`<div class="eq">${tex(t.trim(), true)}</div>`); disp.add(keep.length - 1); return '\n\n' + h + '\n\n'; });
  s = s.replace(/\$([^\s$](?:[^$\n]*?[^\s$])?)\$/g, (_, t) => hold(tex(t, false)));
  const put = t => t.replace(/\u0001(\d+)\u0002/g, (_, i) => keep[+i]);
  const inline = t => put(esc(t).replace(/\*\*(.+?)\*\*/g, '<b>$1</b>'));
  const out = [];
  for(const block of s.split(/\n[ \t]*\n/)){
    let list = null, para = [];
    const flushP = () => { if(para.length) out.push(`<p>${inline(para.join(' '))}</p>`); para = []; };
    const flushL = () => { if(list) out.push(`<${list.tag}${list.start > 1 ? ` start="${list.start}"` : ''}>${list.items.map(x => `<li>${inline(x)}</li>`).join('')}</${list.tag}>`); list = null; };
    for(const raw of block.split('\n')){
      const ln = raw.trim(); let m;
      if(!ln) continue;
      if((m = /^\u0001(\d+)\u0002$/.exec(ln)) && disp.has(+m[1])){ flushP(); flushL(); out.push(keep[+m[1]]); }
      else if((m = /^###\s+(.*)$/.exec(ln))){ flushP(); flushL(); out.push(`<h4>${inline(m[1])}</h4>`); }
      else if((m = /^-\s+(.*)$/.exec(ln))){ flushP(); if(list?.tag !== 'ul'){ flushL(); list = {tag:'ul', items:[]}; } list.items.push(m[1]); }
      else if((m = /^(\d+)\.\s+(.*)$/.exec(ln))){ flushP(); if(list?.tag !== 'ol'){ flushL(); list = {tag:'ol', start:+m[1], items:[]}; } list.items.push(m[2]); }
      else if(list) list.items[list.items.length - 1] += ' ' + ln;
      else para.push(ln);
    }
    flushP(); flushL();
  }
  return out.join('');
}
window.PeripatoMd = md;   // tests

async function readingView(lid, qs){
  const tok = readTok;
  const base = `lessons/${encodeURIComponent(lid)}/`;
  const [L, R] = await Promise.all([
    fetch(`api/lessons/${encodeURIComponent(lid)}`, {cache:'no-store'}).then(r => { if(!r.ok) throw new Error('강의를 찾지 못했습니다: ' + lid); return r.json(); }),
    fetch(base + 'reading.json', {cache:'no-store'}).then(r => r.ok ? r.json() : null).catch(() => null),
    library()]);
  if(tok !== readTok) return;
  const ser = findSeriesOf(lid);
  const board = ser ? '#/s/' + encodeURIComponent(ser.id) : '#/';
  const text = {};
  for(const x of (R && Array.isArray(R.scenes) ? R.scenes : [])) if(x && x.id) text[x.id] = x;
  const scenes = L.scenes, N = scenes.length;
  const has = s => Array.isArray(text[s.id]?.summary) && text[s.id].summary.length > 0;
  const missing = scenes.filter(s => !has(s)).length;
  const who = w => w === 'pause' ? '생각해 보기' : (L.speakers?.[w]?.name || w);
  const no = (s, i) => (/^s(\d+)$/.exec(s.id) || [0, String(i + 1).padStart(2, '0')])[1];   // the badge: s00 -> 00
  document.title = L.title + ' · 읽기 · Peripato';
  $('#app').innerHTML = `<div class="page reading">
    <header class="rtop"><div class="in">
      <div class="bar"><a class="back" href="${board}" aria-label="회차 보드로">${IC.up}</a><nav class="crumb"><b>${esc(L.short || L.title)} · 읽기</b></nav><span class="sp"></span></div>
      <nav class="rchips" aria-label="장면">${scenes.map((s, i) => `<button data-s="${esc(s.id)}">${no(s, i)} ${esc(s.title)}</button>`).join('')}</nav>
    </div></header>
    <div class="rwrap">
      <div class="rhero"><h1>${esc(L.title)}</h1>${L.desc ? `<p>${esc(L.desc)}</p>` : ''}</div>
      ${missing ? `<p class="rnote">${missing === N ? '이 편은 아직 읽기 글이 없어' : '요약이 없는 장면은'} 대본을 그대로 보입니다.</p>` : ''}
      <div class="rlist" id="rlist">${scenes.map((s, i) => {
        const t = has(s) ? text[s.id] : null, det = t && typeof t.details === 'string' && t.details.trim();
        return `<article class="rsc" id="r-${esc(s.id)}">
          <figure class="rfig" style="background-image:url('${base}${esc(s.thumb)}')"><img loading="lazy" decoding="async" width="2560" height="1440"
            src="${base}build/reading/${encodeURIComponent(s.id)}.webp" alt="${esc(s.title)} 장면"><div class="rstage" aria-hidden="true"></div></figure>
          <div class="rbody">
            <div class="rmeta"><span class="rtag">${no(s, i)}</span><span class="rof">${i + 1} / ${N}</span><span class="sp"></span>
              <button class="rlisten" data-listen="${i}" title="${fmt(s.t0)}부터 듣기">${IC.play}여기부터 듣기</button></div>
            <h2>${esc(s.title)}</h2>
            <div class="rsum">${t ? t.summary.map(p => `<div class="para"><span class="pil" aria-hidden="true">¶</span><div>${md(p)}</div></div>`).join('')
              : `<div class="script">${(s.lines || []).map(ln => `<p><b class="who ${esc(ln.who)}">${esc(who(ln.who))}</b>${esc(ln.text)}</p>`).join('')}</div>`}</div>
            ${det ? `<details class="rmore"><summary><span>상세 해설<span class="n">약 ${det.length.toLocaleString()}자</span></span><span class="pm" aria-hidden="true">+</span></summary>
              <div class="rdet">${md(det)}</div></details>` : ''}
          </div></article>`;
      }).join('')}</div>
    </div>
  </div>`;
  $('.bar .back').onclick = e => { e.preventDefault(); up(board); };
  const here = id => history.replaceState(null, '', '#/r/' + encodeURIComponent(lid) + '?s=' + encodeURIComponent(id));
  $$('.rchips button').forEach(b => b.onclick = () => { here(b.dataset.s); document.getElementById('r-' + b.dataset.s)?.scrollIntoView({block: 'start', behavior: 'smooth'}); });
  $$('[data-listen]').forEach(b => b.onclick = () => {
    const s = scenes[+b.dataset.listen];
    here(s.id);                                  // back here lands on it
    listenLid = lid;
    go('#/w/' + encodeURIComponent(lid) + '?t=' + (s.t0 + 0.01).toFixed(2));
  });
  const list = $('#rlist'), top = $('.rtop');
  const scale = () => {
    const f = $('.rfig', list); if(f) list.style.setProperty('--rs', f.clientWidth / 1280);
    list.style.setProperty('--rd-top-h', top.offsetHeight + 8 + 'px');     // a scene jumped to sits under the sticky bar
  };
  // ?s=<scene id>: open at that card, and keep it there while web fonts, math and pictures change the heights above it,
  // until the reader scrolls (or 3 s)
  if(readingAt){ here(readingAt); qs.set('s', readingAt); readingAt = null; }    // back from the watch view at its scene
  const at = qs.get('s') && document.getElementById('r-' + qs.get('s'));
  let pin = !!at;
  const unpin = () => { pin = false; };
  if(at){ ['wheel', 'touchstart', 'keydown', 'pointerdown'].forEach(ev => addEventListener(ev, unpin, {once: true, passive: true})); setTimeout(unpin, 3000); }
  const keep = () => { if(pin && tok === readTok) at.scrollIntoView({block: 'start'}); };
  new ResizeObserver(() => { scale(); keep(); }).observe(list); scale(); keep();

  // the pictures: build/reading/sNN.webp (packaging makes it); a scene without one is drawn here at its last step,
  // still (no transitions, motions at their end), the thumbnail standing in until then or when it cannot be drawn
  let theme = null;
  async function draw(i){
    if(tok !== readTok) return;                  // left the reading view while the picture was loading
    const s = scenes[i], box = $$('.rstage', list)[i];
    theme = theme || loadThemeCss(L.theme);
    const [frag] = await Promise.all([fetch(base + s.file, {cache:'no-store'}).then(r => r.ok ? r.text() : null).catch(() => null), theme]);
    if(tok !== readTok || !frag) return;         // the thumbnail stays
    box.innerHTML = PeripatoScene.prep(frag.trim(), s.id, base + s.file.replace(/[^/]*$/, ''));
    const sl = box.firstElementChild; if(!sl) return;
    renderTex(sl);                               // first, as in the watch view: \htmlData{in=k} in math makes step elements
    const k = Math.max(0, ...(s.cues || []).map(c => +c.step || 0));
    sl.dataset.step = k;
    const st = e => PeripatoScene.state(e, k);
    $$('[data-in]', sl).forEach(e => e.classList.toggle('on', st(e).on));
    $$('[data-out]', sl).forEach(e => e.classList.toggle('off', st(e).off));
    $$('[data-dim]', sl).forEach(e => e.classList.toggle('dim', st(e).dim));
    $$('[data-hl]', sl).forEach(e => e.classList.toggle('hl', e.classList.contains('hl') || st(e).hl));
    if(sl.getAnimations) sl.getAnimations({subtree: true}).forEach(a => {
      try{ const c = a.effect.getComputedTiming(); a.pause(); a.currentTime = Math.max(0, (isFinite(c.endTime) ? c.endTime : (c.delay || 0) + (isFinite(c.duration) ? c.duration : 0)) - 1); }catch(_){}
    });
    box.parentNode.classList.add('drawn');
  }
  $$('.rfig img', list).forEach((img, i) => {
    const ok = () => img.parentNode.classList.add('drawn', 'img');
    const no = () => { img.remove(); draw(i); };
    if(img.complete) (img.naturalWidth ? ok : no)();
    else { img.onload = ok; img.onerror = no; }
  });
}

route();
})();
