// 각 장면 마지막 단계에서 무대 좌표 y>620(보이는 요소)와 글자 18px 미만을 찾는다.
function __run(){
  const S = Peripato._state, out = [];
  const stage = document.getElementById('stage');
  const lastT = si => { const own = S.lines.filter(l=>l.si===si); return own[own.length-1].t0 + 0.01; };
  S.scenes.forEach((sc, si)=>{
    S.seek(lastT(si));
    const sr = stage.getBoundingClientRect(); const s = sr.width/1280;
    const eff = el => { let o=1; for(let e=el; e && e!==stage; e=e.parentElement){ const cs=getComputedStyle(e); if(cs.display==='none'||cs.visibility==='hidden') return 0; o*= +cs.opacity; } return o; };
    sc.el.querySelectorAll('*').forEach(el=>{
      if(el.closest('.srcnote')) return;
      if(el.parentElement && el.parentElement.closest('.katex')) return;
      const tag = el.tagName.toLowerCase();
      if(['defs','marker','clippath','lineargradient','radialgradient','stop','style','script','title','pattern','mask','filter'].includes(tag) || el.closest('defs')) return;
      const r = el.getBoundingClientRect(); if(r.width<1 && r.height<1) return;
      if(eff(el) < 0.05) return;
      const hasText = el.classList.contains('katex') || [...el.childNodes].some(n=>n.nodeType===3 && n.textContent.trim());
      const leaf = el.children.length===0;
      const bottom = (r.bottom - sr.top)/s, w = r.width/s;
      const label = tag + (el.id?'#'+el.id:'') + (el.className && el.className.baseVal!==undefined ? (el.className.baseVal?'.'+el.className.baseVal.split(' ')[0]:'') : (el.className?'.'+String(el.className).split(' ')[0]:'')) + ' "' + (el.textContent||'').trim().slice(0,24) + '"';
      if((leaf||hasText) && bottom > 621 && w < 1200) out.push(`${sc.id}\tY\t${bottom.toFixed(0)}\t${label}`);
      if(hasText && !el.closest('.katex')){
        let fs = parseFloat(getComputedStyle(el).fontSize);
        if(el instanceof SVGElement && el.getScreenCTM){ const m = el.getScreenCTM(); if(m) fs = fs * Math.hypot(m.a, m.b) / s; }
        if(fs < 17.5) out.push(`${sc.id}\tF\t${fs.toFixed(1)}\t${label}`);
      }
    });
  });
  const pre = document.createElement('pre'); pre.id='__chk'; pre.textContent = out.length ? out.join('\n') : 'CLEAN'; document.body.appendChild(pre);
}
// KaTeX가 모든 .tex를 그릴 때까지 기다린다 (최대 약 8초)
(function wait(n){ const tex=[...document.querySelectorAll('.tex')]; const done = tex.every(e=>e.querySelector('.katex')); if(done || n>40) __run(); else setTimeout(()=>wait(n+1), 200); })(0);
