/* Peripato player — 유튜브형 시청 화면을 만들고 장면을 대본 시간에 맞춰 구동한다.
 *
 * 템플릿은 Peripato.watch({...}) 하나만 부른다. 데이터 형식:
 *   kind:    'paper' | 'lineage' | 'theory' | 'stack' | 'kids'
 *   lesson:  { title, series, seriesIndex, created, voices, desc(html), goals[], tags[] }
 *   speakers:{ peri:{name, role, color, face}, pato:{...} }   // 키는 대본의 who
 *   series:  [{ title, dur, progress(0..1), cur, kind, art }]  // 오른쪽 재생목록
 *   scenes:  [{ id, title, sub, html, lines:[[who, text, step?]], src }]
 *   qa:      [{ scene, q, a, src, mode }]
 *   sources: [{ t, d }]
 *
 * 장면 규약 (실제 장면 HTML 규약의 축소판):
 *   - 장면 html은 1280x720 무대 안에 들어간다. 위치는 px로 쓴다.
 *   - 대본 한 줄 = [who, text, step, sec]. step을 주면 그 줄이 시작될 때 장면 단계가 그 값이 된다.
 *     sec는 'pause' 줄의 멈춤 길이(초). 없으면 cfg.pauseSec(기본 4). 만 4세 질문 4~5초, 만 6세 3~4초.
 *   - 장면 안 요소: data-in="k"  → 단계 >= k이면 나타남(.on)
 *                    data-out="k" → 단계 >= k이면 사라짐(.off)
 *                    data-hl="k,m" → 단계가 k 또는 m일 때 강조(.hl)
 *                    data-dim="k" → 단계 >= k이면 흐려짐(.dim)
 *                    class="draw" (SVG path, pathLength="1") → 나타날 때 선이 그려짐
 *                    class="tex" data-tex="..." → KaTeX로 그림
 *   - who 가 'pause'인 줄은 아이 강의용 "생각하고 말해 보기" 멈춤(text = 화면 안내).
 *   - 실제 서비스에서는 줄마다 TTS 음성과 강제 정렬로 얻은 시각을 쓴다. 이 시안은 글자 수로 길이를 추정한다.
 */
(function(){
const KIND = {
  paper:  {label:'논문 리뷰', color:'var(--k-paper)'},
  lineage:{label:'논문 계보', color:'var(--k-lineage)'},
  theory: {label:'원천 이론', color:'var(--k-theory)'},
  stack:  {label:'기술 스택', color:'var(--k-stack)'},
  kids:   {label:'아이 강의', color:'var(--k-kids)'}
};
const I = { // 아이콘 (stroke)
  play:'<svg class="ic" viewBox="0 0 24 24"><path d="M7 4.5v15l12-7.5z" fill="currentColor" stroke="none"/></svg>',
  pause:'<svg class="ic" viewBox="0 0 24 24"><path d="M7 5h3.5v14H7zM13.5 5H17v14h-3.5z" fill="currentColor" stroke="none"/></svg>',
  back:'<svg class="ic" viewBox="0 0 24 24"><path d="M11 5 4 12l7 7M4 12h16" /></svg>',
  rew:'<svg class="ic" viewBox="0 0 24 24"><path d="M3 12a9 9 0 1 0 3-6.7L3 8"/><path d="M3 3v5h5"/><text x="12" y="15.5" font-size="7.5" text-anchor="middle" fill="currentColor" stroke="none" font-weight="700">10</text></svg>',
  fwd:'<svg class="ic" viewBox="0 0 24 24"><path d="M21 12a9 9 0 1 1-3-6.7L21 8"/><path d="M21 3v5h-5"/><text x="12" y="15.5" font-size="7.5" text-anchor="middle" fill="currentColor" stroke="none" font-weight="700">10</text></svg>',
  next:'<svg class="ic" viewBox="0 0 24 24"><path d="M6 5v14l10-7zM18 5v14" /></svg>',
  cc:'<svg class="ic" viewBox="0 0 24 24"><rect x="3" y="5" width="18" height="14" rx="2"/><path d="M10 10.5a2 2 0 1 0 0 3M16.5 10.5a2 2 0 1 0 0 3"/></svg>',
  ear:'<svg class="ic" viewBox="0 0 24 24"><path d="M4 14v-2a8 8 0 0 1 16 0v2"/><rect x="3" y="14" width="4" height="6" rx="1.5"/><rect x="17" y="14" width="4" height="6" rx="1.5"/></svg>',
  voice:'<svg class="ic" viewBox="0 0 24 24"><path d="M4 9v6h4l5 4V5L8 9z"/><path d="M16.5 8.5a5 5 0 0 1 0 7M19 6a8.5 8.5 0 0 1 0 12"/></svg>',
  full:'<svg class="ic" viewBox="0 0 24 24"><path d="M4 9V4h5M20 9V4h-5M4 15v5h5M20 15v5h-5"/></svg>',
  share:'<svg class="ic" viewBox="0 0 24 24"><path d="M14 5l6 6-6 6M20 11H10a6 6 0 0 0-6 6v1"/></svg>',
  dl:'<svg class="ic" viewBox="0 0 24 24"><path d="M12 4v11M7 10l5 5 5-5M5 20h14"/></svg>',
  redo:'<svg class="ic" viewBox="0 0 24 24"><path d="M20 12a8 8 0 1 1-2.3-5.7L20 8.5"/><path d="M20 4v4.5h-4.5"/></svg>',
  mic:'<svg class="ic" viewBox="0 0 24 24"><rect x="9" y="3" width="6" height="11" rx="3"/><path d="M5.5 11a6.5 6.5 0 0 0 13 0M12 17.5V21"/></svg>',
  search:'<svg class="ic" viewBox="0 0 24 24"><circle cx="11" cy="11" r="6.5"/><path d="m20 20-4.2-4.2"/></svg>',
  plus:'<svg class="ic" viewBox="0 0 24 24"><path d="M12 5v14M5 12h14"/></svg>',
  bell:'<svg class="ic" viewBox="0 0 24 24"><path d="M6 16V11a6 6 0 0 1 12 0v5l1.5 2h-15zM10 20.5a2 2 0 0 0 4 0"/></svg>',
  menu:'<svg class="ic" viewBox="0 0 24 24"><path d="M4 7h16M4 12h16M4 17h16"/></svg>',
  sun:'<svg class="ic" viewBox="0 0 24 24"><circle cx="12" cy="12" r="4"/><path d="M12 2v2M12 20v2M2 12h2M20 12h2M4.9 4.9l1.4 1.4M17.7 17.7l1.4 1.4M4.9 19.1l1.4-1.4M17.7 6.3l1.4-1.4"/></svg>'
};
Peripato = window.Peripato || {};
Peripato.icons = I;
Peripato.KIND = KIND;

const fmt = s => { s = Math.max(0, Math.floor(s)); return Math.floor(s/60) + ':' + String(s%60).padStart(2,'0'); };
const esc = s => String(s).replace(/[&<>]/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;'}[c]));
const $ = (sel, el=document) => el.querySelector(sel);
// 자막은 한 번에 두 줄 안팎(약 48자)만 보인다. 태그가 있는 줄은 나누지 않는다.
function chunkText(text, max=48){
  if(/<[^>]+>/.test(text) || text.length <= max) return [text];
  const parts = text.match(/[^.?!,]+[.?!,]?\s*/g) || [text];
  const out = []; let cur = '';
  parts.forEach(p=>{ if((cur + p).length > max && cur){ out.push(cur.trim()); cur = p; } else cur += p; });
  if(cur.trim()) out.push(cur.trim());
  return out;
}
const $$ = (sel, el=document) => [...el.querySelectorAll(sel)];

/* ---------- 공통: 상단 바, 테마, 토스트, KaTeX ---------- */
Peripato.topbar = function(opts={}){
  const kids = opts.kids;
  return `<header class="topbar">
    <button class="btn icon" aria-label="메뉴">${I.menu}</button>
    <a class="logo" href="index.html"><span class="mark"><svg viewBox="0 0 24 24"><path d="M6 4l14 8-14 8z"/></svg></span>Peripato<small>${kids?'키즈':'tailnet'}</small></a>
    <form class="search" onsubmit="return false"><input placeholder="${kids?'무엇을 배울까?':'강의, 논문, 개념 검색'}"><button aria-label="검색">${I.search}</button></form>
    <div class="tb-right">
      <a class="btn" href="index.html#new">${I.plus}<span>새 강의</span></a>
      <button class="btn icon" aria-label="알림" title="생성 완료 알림">${I.bell}</button>
      <button class="btn icon" aria-label="테마" onclick="Peripato.toggleTheme()">${I.sun}</button>
      <div class="device" title="진도는 기기마다 따로 저장됩니다"><span class="av">${opts.avatar||'최'}</span><span class="dn"><b>${opts.device||'갤럭시 S25'}</b><span>이 기기의 진도</span></span></div>
    </div></header>`;
};
Peripato.toggleTheme = function(){
  const r = document.documentElement;
  r.dataset.theme = r.dataset.theme === 'light' ? 'dark' : 'light';
  try{ localStorage.setItem('peripato-theme', r.dataset.theme); }catch(e){}
};
try{ const t = localStorage.getItem('peripato-theme'); if(t) document.documentElement.dataset.theme = t; }catch(e){}
Peripato.toast = function(msg){
  let t = $('.toast'); if(!t){ t = document.createElement('div'); t.className='toast'; document.body.appendChild(t); }
  t.textContent = msg; t.classList.add('on'); clearTimeout(t._h); t._h = setTimeout(()=>t.classList.remove('on'), 2200);
};
let katexReady = null;
Peripato.katex = function(){
  if(katexReady) return katexReady;
  katexReady = new Promise(res=>{
    const l = document.createElement('link'); l.rel='stylesheet'; l.href='https://cdn.jsdelivr.net/npm/katex@0.16.11/dist/katex.min.css'; document.head.appendChild(l);
    const s = document.createElement('script'); s.src='https://cdn.jsdelivr.net/npm/katex@0.16.11/dist/katex.min.js';
    s.onload = ()=>res(window.katex); s.onerror = ()=>res(null); document.head.appendChild(s);
  });
  return katexReady;
};
function renderTex(root){
  const els = $$('.tex', root); if(!els.length) return;
  Peripato.katex().then(k=>{ if(!k) return; els.forEach(e=>{ const src = e.dataset.tex || e.textContent; try{ k.render(src, e, {throwOnError:false, displayMode: e.classList.contains('display')}); }catch(err){} }); });
}

/* ---------- 공유 모달 (재생목록 단위) ---------- */
Peripato.shareModal = function(seriesTitle, count){
  const people = [
    ['학', '석사과정 학생 A', 'student-a@lab · 안드로이드, 노트북', '#9ae6b4', 'view'],
    ['박', '박사과정 학생 B', 'student-b@lab · 연구실 PC', '#fbd38d', 'ask'],
    ['연', '연구실 공용 계정', 'lab-shared@lab · 세미나실 PC', '#90cdf4', 'none'],
    ['가', '가족 (아내)', 'family@ · 태블릿', '#feb2b2', 'none']
  ];
  const opt = v => `<select>${[['none','공유 안 함'],['view','보기'],['ask','보기 + 질문 (API 키)']].map(([k,l])=>`<option value="${k}" ${k===v?'selected':''}>${l}</option>`).join('')}</select>`;
  return `<div class="modal" id="share"><div class="dlg">
    <h3>재생목록 공유</h3>
    <div class="sub"><b>${esc(seriesTitle)}</b> · ${count}편 전체가 함께 공유됩니다. 이 재생목록에 나중에 추가되는 강의도 포함됩니다.</div>
    ${people.map(p=>`<div class="row"><span class="av" style="background:${p[3]}">${p[0]}</span><div class="nm">${p[1]}<span>${p[2]}</span></div>${opt(p[4])}</div>`).join('')}
    <div class="link"><input type="text" readonly value="https://peripato.tail595f6a.ts.net/p/${encodeURIComponent(seriesTitle.replace(/\s+/g,'-'))}"><button class="btn" onclick="Peripato.toast('링크를 복사했습니다')">복사</button></div>
    <div class="fine">같은 tailnet의 사람만 열 수 있습니다. 누가 보는지는 Tailscale 신원으로 알고, 진도는 보는 사람의 <b>기기마다 따로</b> 저장됩니다. '보기 + 질문'을 주면 그 사람의 질문은 별도 API 키로 답합니다. 내 구독 계정으로 다른 사람의 요청을 실행하지 않습니다(이용약관). 강의 생성은 오너만 합니다.</div>
    <div class="foot"><button class="btn" onclick="this.closest('.modal').classList.remove('on')">취소</button><button class="btn primary" onclick="this.closest('.modal').classList.remove('on');Peripato.toast('공유 설정을 저장했습니다')">저장</button></div>
  </div></div>`;
};
document.addEventListener('click', e=>{ if(e.target.classList && e.target.classList.contains('modal')) e.target.classList.remove('on'); });

/* ---------- 썸네일 ---------- */
Peripato.thumb = function(item, big){
  const k = KIND[item.kind] || KIND.paper;
  const art = item.art || `linear-gradient(135deg, color-mix(in srgb, ${k.color} 70%, #000), #101018)`;
  return `<div class="thumb" style="background:${art}">${item.deco||''}<div class="tt"><span>${esc(item.short || item.title)}</span></div>${item.dur?`<span class="dur">${item.dur}</span>`:''}${item.progress?`<span class="pg" style="width:${Math.round(item.progress*100)}%"></span>`:''}</div>`;
};

/* ---------- 시청 화면 ---------- */
Peripato.watch = function(cfg){
  const missing = ['lesson','speakers','scenes'].filter(k=>!cfg[k]);
  if(missing.length){ document.getElementById('app').innerHTML = `<p style="padding:24px;color:#f2555a">Peripato.watch: 빠진 설정 ${missing.join(', ')}</p>`; return; }
  const kind = KIND[cfg.kind] || KIND.paper;
  const kids = cfg.kind === 'kids';
  const SPK = cfg.speakers;
  const cps = cfg.charsPerSec || (kids ? 5.2 : 7.4);   // 1배속 기준 읽는 속도(추정)
  const L = cfg.lesson;
  document.title = L.title + ' · Peripato';
  if(kids) document.body.classList.add('kids');

  // 타임라인 만들기
  let T = 0;
  const lines = [];
  cfg.scenes.forEach((sc, si)=>{
    sc.t0 = T; let step = 0;
    sc.lines.forEach(([who, text, st, sec])=>{
      if(st !== undefined) step = st;
      const dur = who === 'pause' ? (sec || cfg.pauseSec || 4) : 0.45 + text.replace(/<[^>]+>/g,'').length / cps;
      lines.push({si, who, text, step, t0:T, t1:T+dur, chunks: chunkText(text)});
      T += dur;
    });
    T += 0.6; sc.t1 = T;                                   // 장면 사이 숨
  });
  const TOTAL = T;

  const app = document.getElementById('app');
  app.innerHTML = Peripato.topbar({kids, device: cfg.device, avatar: cfg.avatar}) + `
  <div class="watch">
    <div class="main">
      <div class="player" id="player" tabindex="0">
        <div class="stage-wrap"><div class="stage" id="stage"></div></div>
        <div class="drive">
          <div class="who-big">${Object.entries(SPK).map(([k,s])=>`<div class="spk" data-who="${k}"><div class="face" style="background:${s.color}">${s.face||s.name[0]}</div><span>${s.name} · ${s.role}</span></div>`).join('')}</div>
          <div class="bars">${Array.from({length:18},(_,i)=>`<i style="animation-delay:${(i*0.07)%1}s"></i>`).join('')}</div>
          <div class="line" id="driveLine"></div>
          <div class="hint">오디오 모드 · 화면을 꺼도 계속 재생 · 이어폰 버튼: 한 번 재생/정지, 두 번 질문</div>
        </div>
        <div class="cc" id="cc"><span class="who" id="ccWho"></span><span id="ccText"></span></div>
        <button class="bigplay" id="bigplay" aria-label="재생"><svg viewBox="0 0 24 24"><path d="M7 4.5v15l12-7.5z"/></svg></button>
        <div class="ctrl">
          <div class="prog" id="prog"><div class="segs" id="segs"></div><div class="knob" id="knob"></div><div class="tip" id="tip"></div></div>
          <div class="crow">
            <button id="bPlay" aria-label="재생">${I.play}</button>
            <button id="bRew" aria-label="10초 뒤로">${I.rew}</button>
            <button id="bFwd" aria-label="10초 앞으로">${I.fwd}</button>
            <button id="bNext" aria-label="다음 장면">${I.next}</button>
            <span class="time" id="time">0:00 / ${fmt(TOTAL)}</span>
            <span class="chap" id="chap"></span>
            <span class="sp"></span>
            <button id="bVoice" title="브라우저 음성으로 미리 듣기 (실제는 서버 TTS)">${I.voice}</button>
            <button id="bCC" class="on" title="자막">${I.cc}</button>
            <button id="bSpeed" class="speed" title="배속">1×</button>
            <button id="bAudio" title="오디오 모드 (운전)">${I.ear}</button>
            <button id="bFull" title="전체 화면">${I.full}</button>
          </div>
        </div>
      </div>
      <div class="below">
        <h1>${esc(L.title)}</h1>
        <div class="meta-row">
          <div class="chan"><span class="cav" style="background:${SPK.peri ? SPK.peri.color : '#ccc'}">${L.channelFace || (SPK.peri?SPK.peri.face:'P')}</span><div><b>${esc(L.series)}</b><span>재생목록 · ${L.seriesIndex} · <span class="kind-pill" style="--kc:${kind.color}">${kind.label}</span></span></div></div>
          <div class="actions">
            <button class="btn" onclick="document.getElementById('share').classList.add('on')">${I.share}<span>공유</span></button>
            <button class="btn" onclick="Peripato.toast('이 재생목록을 기기에 저장합니다 (오프라인 재생)')">${I.dl}<span>오프라인 저장</span></button>
            <button class="btn" onclick="Peripato.toast('지금 장면만 다시 만들도록 요청했습니다')">${I.redo}<span>이 장면 다시 만들기</span></button>
          </div>
        </div>
        <div class="desc closed" id="desc">
          <div class="stat">${L.created || ''}<span>${L.voices || ''}</span></div>
          <div>${L.desc || ''}</div>
          <div class="rest">
            ${L.goals ? `<b>학습 목표</b><ul>${L.goals.map(g=>`<li>${g}</li>`).join('')}</ul>` : ''}
            ${L.extra || ''}
            ${L.tags ? `<div class="tags">${L.tags.map(t=>'#'+t).join(' ')}</div>` : ''}
          </div>
          <a class="more" href="javascript:void(0)" onclick="const d=document.getElementById('desc');d.classList.toggle('closed');this.textContent=d.classList.contains('closed')?'더보기':'간략히'">더보기</a>
        </div>
        ${cfg.notice ? `<div class="notice">${cfg.notice}</div>` : ''}
      </div>
    </div>
    <aside class="side">
      <div class="tabs" id="tabs">
        <button data-p="pl" class="on">재생목록</button><button data-p="ch">챕터</button><button data-p="qa">질문</button><button data-p="src">출처</button>
      </div>
      <div class="panel on" id="p-pl"><div class="plbox">
        <div class="plhead"><b>${esc(L.series)}</b><span>${L.seriesIndex} · ${L.seriesMeta || ''}</span><div class="pldev">진도: 이 기기 기준 · 연구실 PC에서는 ${cfg.otherDevice || '2편 7:40'}까지 봄</div></div>
        <div class="plist">${(cfg.series||[]).map((it,i)=>`<a class="pli ${it.cur?'cur':''}" href="${it.href||'javascript:void(0)'}"><span class="n">${it.cur?'▶':i+1}</span>${Peripato.thumb(Object.assign({kind:cfg.kind}, it))}<div class="tx"><b>${esc(it.title)}</b><span>${it.note || (it.progress>=1?'다 봄':it.progress?'이어서 보기':'')}</span></div></a>`).join('')}</div>
      </div></div>
      <div class="panel" id="p-ch"><div class="chlist" id="chlist">${cfg.scenes.map((s,i)=>`<div class="chi" data-i="${i}"><span class="t">${fmt(s.t0)}</span><div><b>${esc(s.title)}</b><span>${esc(s.sub||'')}</span></div></div>`).join('')}</div></div>
      <div class="panel" id="p-qa"><div class="qa">
        <div class="qctx" id="qctx"></div>
        <div class="qbox"><input placeholder="${kids?'궁금한 걸 말해 봐!':'지금 장면에 대해 질문하기'}"><button class="mic" title="눌러서 말하기 (서버 Whisper)">${I.mic}</button></div>
        ${(cfg.qa||[]).map(q=>`<div class="qitem"><div class="q">${q.q}</div><div class="qm">${q.scene?'장면 '+q.scene+' · ':''}${q.mode||'빠른 답변 (맥락 패키지)'}</div><div class="a">${q.a}</div>${q.src?`<div class="src">근거: ${q.src}</div>`:''}<div class="qbtns"><button class="btn" onclick="Peripato.toast('답변을 음성으로 재생합니다')">${I.voice}듣기</button><button class="btn" onclick="Peripato.toast('강의를 만든 세션을 이어서 더 깊게 답합니다 (보충 장면 생성 가능)')">깊게 파기</button></div></div>`).join('')}
      </div></div>
      <div class="panel" id="p-src"><div class="srclist">${(cfg.sources||[]).map(s=>`<div class="s"><b>${s.t}</b><span>${s.d||''}</span></div>`).join('')}</div></div>
    </aside>
  </div>` + Peripato.shareModal(L.series, (cfg.series||[]).length);

  // 장면 DOM 미리 만들기 (하나만 보이게)
  const stage = $('#stage');
  cfg.scenes.forEach((sc, i)=>{
    const d = document.createElement('div'); d.className = 'scene'; d.dataset.i = i; d.style.display = 'none';
    d.innerHTML = sc.html; stage.appendChild(d); sc.el = d;
    if(sc.bg) d.style.background = sc.bg;
    renderTex(d);
    if(sc.init) sc.init(d);
  });
  // 진행바 칸 (장면 = 챕터)
  $('#segs').innerHTML = cfg.scenes.map(s=>`<div class="seg" style="flex:${(s.t1-s.t0).toFixed(2)}"><b></b><i></i></div>`).join('');
  const segEls = $$('.seg', $('#segs'));

  // 무대 크기 맞추기
  const player = $('#player');
  function fit(){ const r = player.getBoundingClientRect(); const s = Math.min(r.width/1280, r.height/720); stage.style.transform = `translate(${(r.width-1280*s)/2}px,${(r.height-720*s)/2}px) scale(${s})`; }
  new ResizeObserver(fit).observe(player); fit();

  // 상태
  let t = 0, playing = false, speed = 1, last = performance.now(), curScene = -1, curStep = -1, curLine = -1, curChunk = -1;
  let voiceOn = false, speaking = false;
  const speeds = [0.8, 1, 1.25, 1.5, 1.75, 2];

  function lineAt(tt){ let lo = 0; for(let i=0;i<lines.length;i++){ if(lines[i].t0 <= tt) lo = i; else break; } return lo; }
  function applyStep(sc, step, quick){
    const el = sc.el;
    if(quick){ stage.classList.add('quick'); }
    $$('[data-in]', el).forEach(e=>e.classList.toggle('on', step >= +e.dataset.in));
    $$('[data-out]', el).forEach(e=>e.classList.toggle('off', step >= +e.dataset.out));
    $$('[data-dim]', el).forEach(e=>e.classList.toggle('dim', step >= +e.dataset.dim));
    $$('[data-hl]', el).forEach(e=>e.classList.toggle('hl', e.dataset.hl.split(',').map(Number).includes(step)));
    if(sc.onStep) sc.onStep(step, el, quick);
    if(quick){ void stage.offsetWidth; requestAnimationFrame(()=>stage.classList.remove('quick')); }
  }
  function render(jump){
    const li = lineAt(t), ln = lines[li], si = ln.si, sc = cfg.scenes[si];
    if(si !== curScene){
      cfg.scenes.forEach((s,i)=>s.el.style.display = i===si ? '' : 'none');
      curScene = si; curStep = -1; jump = true;
      $$('.chi', $('#chlist')).forEach((c,i)=>c.classList.toggle('cur', i===si));
      $('#chap').textContent = '· ' + sc.title;
      $('#qctx').innerHTML = `질문하면 함께 보내는 맥락: <b>장면 ${sc.id} · ${esc(sc.title)}</b>, 재생 위치 ${fmt(t)}, 이 장면의 대본과 출처${sc.src?' ('+esc(sc.src)+')':''}`;
    }
    if(ln.step !== curStep){ applyStep(sc, ln.step, jump && curStep === -1 ? true : jump); curStep = ln.step; }
    // 긴 대사는 진행 비율에 맞춰 자막 조각을 바꾼다
    const ci = Math.min(ln.chunks.length-1, Math.floor((t - ln.t0)/(ln.t1 - ln.t0) * ln.chunks.length));
    if(li === curLine && ci !== curChunk && ln.who !== 'pause'){ curChunk = ci; $('#ccText').innerHTML = ln.chunks[ci]; }
    if(li !== curLine){
      curLine = li; curChunk = ci;
      const s = SPK[ln.who];
      const who = $('#ccWho'), tx = $('#ccText');
      if(ln.who === 'pause'){ who.textContent = '멈춤'; who.style.background = '#fff'; tx.innerHTML = '🤔 ' + ln.text; }
      else { who.textContent = s ? s.name : ln.who; who.style.background = s ? s.color : '#ccc'; tx.innerHTML = ln.chunks[ci]; }
      $('#driveLine').innerHTML = ln.text;
      $$('.drive .spk').forEach(e=>e.classList.toggle('on', e.dataset.who === ln.who));
      if(voiceOn && playing && !jump) speak(ln);
    }
    // 진행바
    segEls.forEach((e,i)=>{ const s = cfg.scenes[i]; const p = Math.min(1, Math.max(0, (t - s.t0)/(s.t1 - s.t0))); e.querySelector('i').style.width = (p*100)+'%'; });
    $('#knob').style.left = (t/TOTAL*100)+'%';
    $('#time').textContent = fmt(t) + ' / ' + fmt(TOTAL);
  }
  function loop(now){
    const dt = (now - last)/1000; last = now;
    if(playing){
      const li = lineAt(t);
      const hold = voiceOn && speaking && t + dt*speed >= lines[li].t1 - 0.05;  // 음성이 끝날 때까지 기다림
      if(!hold) t += dt*speed;
      if(t >= TOTAL){ t = TOTAL - 0.01; setPlay(false); }
      render(false);
    }
    requestAnimationFrame(loop);
  }
  function setPlay(p){
    playing = p; player.classList.toggle('playing', p);
    $('#bPlay').innerHTML = p ? I.pause : I.play;
    if(!p && window.speechSynthesis) speechSynthesis.cancel(), speaking = false;
    if(p && voiceOn){ curLine = -1; }
    poke();
  }
  function seek(tt){ t = Math.max(0, Math.min(TOTAL-0.01, tt)); if(window.speechSynthesis) speechSynthesis.cancel(); speaking=false; curLine = -1; render(true); if(voiceOn && playing){ speak(lines[lineAt(t)]); } }

  // 브라우저 음성(미리듣기). 화자마다 높낮이를 달리한다.
  function pickVoice(){ const vs = (window.speechSynthesis && speechSynthesis.getVoices()) || []; return vs.filter(v=>/ko/i.test(v.lang)); }
  function speak(ln){
    if(!window.speechSynthesis || ln.who === 'pause') return;
    speechSynthesis.cancel();
    const u = new SpeechSynthesisUtterance(ln.text.replace(/<[^>]+>/g,''));
    const vs = pickVoice(); const s = SPK[ln.who] || {};
    if(vs.length){ u.voice = vs[(s.voiceIdx||0) % vs.length]; }
    u.lang = 'ko-KR'; u.rate = Math.min(2, speed * (s.rate || 1.05)); u.pitch = s.pitch || 1;
    speaking = true; u.onend = u.onerror = ()=>{ speaking = false; };
    speechSynthesis.speak(u);
  }

  // 조작
  let idleH;
  function poke(){ player.classList.remove('idle'); clearTimeout(idleH); idleH = setTimeout(()=>player.classList.add('idle'), playing ? 2600 : 1800); }  // 멈춰 있어도 잠시 뒤 조작 막대를 숨겨 무대 전체를 보여 준다
  player.addEventListener('mousemove', poke);
  player.addEventListener('touchstart', poke, {passive:true});
  player.addEventListener('mouseleave', ()=>{ clearTimeout(idleH); player.classList.add('idle'); });
  $('#bigplay').onclick = ()=>setPlay(true);
  $('#stage').parentElement.onclick = ()=>setPlay(!playing);
  $('#bPlay').onclick = ()=>setPlay(!playing);
  $('#bRew').onclick = ()=>seek(t-10);
  $('#bFwd').onclick = ()=>seek(t+10);
  $('#bNext').onclick = ()=>{ const n = cfg.scenes[Math.min(cfg.scenes.length-1, curScene+1)]; seek(n.t0+0.01); };
  $('#bSpeed').onclick = e=>{ speed = speeds[(speeds.indexOf(speed)+1) % speeds.length]; e.currentTarget.textContent = speed + '×'; };
  $('#bCC').onclick = e=>{ e.currentTarget.classList.toggle('on'); $('#cc').classList.toggle('hide'); };
  $('#bAudio').onclick = e=>{ e.currentTarget.classList.toggle('on'); player.classList.toggle('audio'); };
  $('#bFull').onclick = ()=>{ if(document.fullscreenElement) document.exitFullscreen(); else player.requestFullscreen && player.requestFullscreen(); };
  $('#bVoice').onclick = e=>{ voiceOn = !voiceOn; e.currentTarget.classList.toggle('on', voiceOn); Peripato.toast(voiceOn ? '브라우저 음성으로 읽습니다 (실제 강의는 서버 TTS 2인 음성)' : '음성 끔'); if(!voiceOn && window.speechSynthesis) speechSynthesis.cancel(); else if(playing) speak(lines[lineAt(t)]); };
  const prog = $('#prog');
  const posT = ev => { const r = prog.getBoundingClientRect(); return Math.max(0, Math.min(1, (ev.clientX - r.left)/r.width)) * TOTAL; };
  prog.addEventListener('click', ev=>{ ev.stopPropagation(); seek(posT(ev)); });
  prog.addEventListener('mousemove', ev=>{ const tt = posT(ev); const sc = cfg.scenes.find(s=>tt>=s.t0 && tt<s.t1) || cfg.scenes[cfg.scenes.length-1]; const tip = $('#tip'); tip.textContent = fmt(tt) + ' · ' + sc.title; tip.style.left = (tt/TOTAL*100)+'%'; segEls.forEach(e=>e.querySelector('b').style.width='0'); });
  $$('.chi', $('#chlist')).forEach(c=>c.onclick = ()=>{ seek(cfg.scenes[+c.dataset.i].t0 + 0.01); setPlay(true); });
  $$('#tabs button').forEach(b=>b.onclick = ()=>{ $$('#tabs button').forEach(x=>x.classList.toggle('on', x===b)); $$('.panel').forEach(p=>p.classList.toggle('on', p.id === 'p-'+b.dataset.p)); });
  player.addEventListener('keydown', e=>{
    if(e.key === ' ' || e.key === 'k'){ e.preventDefault(); setPlay(!playing); }
    else if(e.key === 'ArrowLeft' || e.key === 'j') seek(t-10);
    else if(e.key === 'ArrowRight' || e.key === 'l') seek(t+10);
    else if(e.key === 'c') $('#bCC').click();
    else if(e.key === 'a') $('#bAudio').click();
  });
  document.addEventListener('keydown', e=>{ if(e.target.tagName === 'INPUT') return; if(document.activeElement !== player && (e.key===' ')){ e.preventDefault(); setPlay(!playing); } });

  // ?t=초 또는 #s=장면번호로 시작 위치 지정 (검수 스크린샷용)
  const qs = new URLSearchParams(location.search);
  const startScene = qs.get('s'); const startT = qs.get('t'); const startStep = qs.get('step');
  if(startScene !== null){
    const sc = cfg.scenes[+startScene] || cfg.scenes[0];
    let tt = sc.t0 + 0.01;
    if(startStep !== null){ const si = cfg.scenes.indexOf(sc); const own = lines.filter(l=>l.si === si); const ln = own.find(l=>l.step >= +startStep) || own[own.length-1]; if(ln) tt = ln.t0 + 0.01; }
    t = tt;
  } else if(startT !== null) t = +startT;
  render(true);
  poke();
  requestAnimationFrame(loop);
  Peripato._state = { get t(){return t;}, seek, TOTAL, lines, scenes: cfg.scenes };
};
})();
