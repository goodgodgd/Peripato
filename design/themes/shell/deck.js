/* Peripato v2 deck shell. Slides: <section class="slide"> inside <main id="deck">. */
(function(){
  var deck=document.getElementById('deck');
  var slides=[].slice.call(deck.querySelectorAll(':scope>.slide'));
  var N=slides.length, cur=0;
  var wrap=document.createElement('div');wrap.id='pp-wrap';
  var rail=document.createElement('nav');rail.id='pp-rail';
  var main=document.createElement('div');main.id='pp-main';
  var stage=document.createElement('div');stage.id='pp-stage';
  var tog=document.createElement('button');tog.id='pp-tog';tog.textContent='☰';tog.setAttribute('aria-label','슬라이드 목록');
  var cnt=document.createElement('div');cnt.id='pp-count';
  function hot(c,t,d){var b=document.createElement('button');b.className='pp-hot '+c;b.setAttribute('aria-label',t);b.innerHTML='<span>'+(c=='l'?'‹':'›')+'</span>';b.onclick=function(e){e.stopPropagation();go(cur+d)};return b}
  var bl=hot('l','이전',-1), br=hot('r','다음',1);
  var thumbs=slides.map(function(s,i){
    var t=document.createElement('a');t.className='pp-thumb';t.href='#'+(i+1);
    var sc=document.createElement('div');sc.className='pp-scale';sc.appendChild(s.cloneNode(true));
    var n=document.createElement('i');n.textContent=i+1;
    t.appendChild(sc);t.appendChild(n);
    t.onclick=function(e){e.preventDefault();go(i);wrap.classList.remove('rail-open')};
    rail.appendChild(t);return t;
  });
  slides.forEach(function(s){stage.appendChild(s)});
  main.appendChild(stage);main.appendChild(bl);main.appendChild(br);main.appendChild(cnt);main.appendChild(tog);
  wrap.appendChild(rail);wrap.appendChild(main);
  document.body.appendChild(wrap);
  if(/[?&]thumb\b/.test(location.search))wrap.classList.add('thumb');
  tog.onclick=function(){wrap.classList.toggle('rail-open')};
  function fit(){
    var w=main.clientWidth,h=main.clientHeight,k=Math.min(w/1280,h/720);
    stage.style.transform='translate('+((w-1280*k)/2)+'px,'+((h-720*k)/2)+'px) scale('+k+')';
    var tw=thumbs[0].clientWidth, tk=tw/1280;
    thumbs.forEach(function(t){t.firstChild.style.transform='scale('+tk+')'});
  }
  function go(i){
    i=Math.max(0,Math.min(N-1,i));
    slides[cur].classList.remove('active');cur=i;
    void slides[cur].offsetWidth;slides[cur].classList.add('active');
    thumbs.forEach(function(t,j){t.classList.toggle('on',j==cur)});
    thumbs[cur].scrollIntoView({block:'nearest'});
    bl.disabled=cur==0;br.disabled=cur==N-1;cnt.textContent=(cur+1)+' / '+N;
    if(location.hash!=='#'+(cur+1))history.replaceState(null,'','#'+(cur+1));
  }
  document.addEventListener('keydown',function(e){
    var k=e.key;
    if(k=='ArrowRight'||k=='PageDown'||k==' ')go(cur+1);
    else if(k=='ArrowLeft'||k=='PageUp')go(cur-1);
    else if(k=='Home')go(0);else if(k=='End')go(N-1);else return;
    e.preventDefault();
  });
  var sx=null;
  main.addEventListener('touchstart',function(e){sx=e.touches[0].clientX},{passive:true});
  main.addEventListener('touchend',function(e){if(sx==null)return;var d=e.changedTouches[0].clientX-sx;if(Math.abs(d)>50)go(cur+(d<0?1:-1));sx=null});
  window.addEventListener('resize',fit);
  var h=parseInt((location.hash||'').slice(1),10);
  fit();go(isNaN(h)?0:h-1);
  requestAnimationFrame(fit);
})();
