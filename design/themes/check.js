window.addEventListener('load',function(){setTimeout(function(){
// visible step range [in, out) from data-in / data-out on the element and its ancestors. Motion parts count too
// (concept-viz 6절): one that starts empty (mv-in, mv-fade, mv-enter, mv-ghost, mv-grow) is on screen from the step of its nearest
// [data-play], one that ends transparent (mv-out) is off screen from it (no [data-play]: the scene start, step 0)
function life(e){var i=0,o=1e9,mi=false,mo=false;for(var x=e;x&&x.getAttribute;x=x.parentNode){var n=x.getAttribute('data-in'),f=x.getAttribute('data-out'),p=x.getAttribute('data-play'),c=x.classList;
if(n!=null)i=Math.max(i,+n);if(f!=null)o=Math.min(o,+f);
if(c&&(c.contains('mv-in')||c.contains('mv-fade')||c.contains('mv-enter')||c.contains('mv-ghost')||c.contains('mv-grow')||c.contains('mv-growy')))mi=true;if(c&&c.contains('mv-out'))mo=true;
if(p!=null){if(mi)i=Math.max(i,+p);if(mo)o=Math.min(o,+p);mi=mo=false}}if(mo)o=0;return[i,o]}
var out=[],stage=document.getElementById('pp-stage');stage.style.transform='none';
var slides=[].slice.call(stage.querySelectorAll(':scope>.slide'));
slides.forEach(function(s,si){
  slides.forEach(function(x){x.classList.remove('active')});s.classList.add('active');
  s.querySelectorAll('*').forEach(function(e){e.style.animation='none'});
  var sr=s.getBoundingClientRect(),leaves=[];
  var all=[].slice.call(s.querySelectorAll('*'));
  all.forEach(function(e){
    if(e.closest('.katex')||e.closest('defs'))return;
    var isTex=e.classList.contains('tex');
    var has=isTex||[].some.call(e.childNodes,function(n){return n.nodeType==3&&n.textContent.trim()});
    var cs=getComputedStyle(e);
    if(cs.display=='none'||cs.visibility=='hidden')return;
    var shape=/^(rect|circle|path)$/.test(e.tagName);
    if(!has&&!shape&&!e.classList.contains('card'))return;
    var r;
    r=e.getBoundingClientRect();if(has&&!isTex&&!(e instanceof SVGElement)){var rg=document.createRange();rg.selectNodeContents(e);var q=rg.getBoundingClientRect();r=cs.display=='inline'?q:{left:q.left,right:q.right,top:r.top,bottom:r.bottom,width:q.width,height:r.height}}
    if(r.width==0&&r.height==0)return;
    var b={l:r.left-sr.left,t:r.top-sr.top,r:r.right-sr.left,b:r.bottom-sr.top};
    var id=(si+1)+' <'+e.tagName.toLowerCase()+'.'+(e.getAttribute('class')||'')+'> "'+(e.textContent||'').trim().slice(0,18)+'"';
    if(b.b>640.6)out.push('BOTTOM '+b.b.toFixed(0)+' '+id);
    if(b.t<(e.closest('.top')?26:31.4))out.push('TOP '+b.t.toFixed(0)+' '+id);
    if(b.l<39.4||b.r>1240.6)out.push('SIDE '+b.l.toFixed(0)+'-'+b.r.toFixed(0)+' '+id);
    if(has){
      var fs=parseFloat(cs.fontSize);
      if(e instanceof SVGElement){var m=e.getScreenCTM();fs*=m.a}
      if(!isTex&&fs<21.9)out.push('SMALL '+fs.toFixed(1)+' '+id);
      if(parseInt(cs.fontWeight)<400)out.push('THIN '+id);
      var c=e.closest('.card,.bub,.chip,.cmd');
      if(c&&c!==e&&!(e instanceof SVGElement)){var cr=c.getBoundingClientRect();
        if(r.right>cr.right+1||r.bottom>cr.bottom+1||r.left<cr.left-1||r.top<cr.top-14)out.push('OUTCARD '+id)}
      if(e instanceof SVGElement){var sv=e.ownerSVGElement.getBoundingClientRect();
        if(r.right>sv.right+1||r.left<sv.left-1||r.bottom>sv.bottom+1||r.top<sv.top-1)out.push('OUTSVG '+id)}
      if(!e.closest('.kick'))leaves.push({e:e,b:b,id:id,v:life(e)});
    }
  });
  for(var i=0;i<leaves.length;i++)for(var j=i+1;j<leaves.length;j++){var a=leaves[i],c=leaves[j];
    if(a.e.contains(c.e)||c.e.contains(a.e))continue;
    if(a.v[1]<=c.v[0]||c.v[1]<=a.v[0])continue;  // never on screen at the same step (data-in / data-out state swap)
    var ox=Math.min(a.b.r,c.b.r)-Math.max(a.b.l,c.b.l),oy=Math.min(a.b.b,c.b.b)-Math.max(a.b.t,c.b.t);
    if(ox>3&&oy>6)out.push('OVERLAP '+a.id+' x '+c.id)}
  // SVG text over an HTML card or bubble it is not inside (a figure label running into a card beside the figure).
  // Same step logic: a card and a label that are never on screen at the same step do not clash.
  var boxes=[].slice.call(s.querySelectorAll('.card,.bub')).filter(function(c){var cs=getComputedStyle(c);return cs.display!='none'&&cs.visibility!='hidden'})
    .map(function(c){var r=c.getBoundingClientRect();return{e:c,v:life(c),b:{l:r.left-sr.left,t:r.top-sr.top,r:r.right-sr.left,b:r.bottom-sr.top},
      id:(si+1)+' <'+c.tagName.toLowerCase()+'.'+(c.getAttribute('class')||'')+'> "'+(c.textContent||'').trim().slice(0,18)+'"'}});
  leaves.forEach(function(a){if(!(a.e instanceof SVGElement))return;
    boxes.forEach(function(c){if(c.e.contains(a.e))return;if(a.v[1]<=c.v[0]||c.v[1]<=a.v[0])return;
      var ox=Math.min(a.b.r,c.b.r)-Math.max(a.b.l,c.b.l),oy=Math.min(a.b.b,c.b.b)-Math.max(a.b.t,c.b.t);
      if(ox>2&&oy>2)out.push('OVERCARD '+a.id+' x '+c.id)})});
  // SVG text across the edge of an SVG box (rect.bx / .area / .band: a card drawn in the figure). A label wholly inside
  // a box is its caption; one that runs over the edge reads as touching it (s04 "두 시선이 만나는 자리" x "찍힌 사진").
  var sboxes=[].slice.call(s.querySelectorAll('svg rect.bx:not(.grp),svg .area,svg .band')).filter(function(c){var cs=getComputedStyle(c);return cs.display!='none'&&cs.visibility!='hidden'})
    .map(function(c){var r=c.getBoundingClientRect();return{e:c,v:life(c),b:{l:r.left-sr.left,t:r.top-sr.top,r:r.right-sr.left,b:r.bottom-sr.top},
      id:(si+1)+' <'+c.tagName.toLowerCase()+'.'+(c.getAttribute('class')||'')+'>'}});
  leaves.forEach(function(a){if(!(a.e instanceof SVGElement))return;
    sboxes.forEach(function(c){if(a.v[1]<=c.v[0]||c.v[1]<=a.v[0])return;
      var ox=Math.min(a.b.r,c.b.r)-Math.max(a.b.l,c.b.l),oy=Math.min(a.b.b,c.b.b)-Math.max(a.b.t,c.b.t);
      var inside=a.b.l>=c.b.l-1&&a.b.r<=c.b.r+1&&a.b.t>=c.b.t-1&&a.b.b<=c.b.b+1;
      if(ox>2&&oy>2&&!inside)out.push('CROSSBOX '+a.id+' x '+c.id)})});
  var k=s.querySelector('.top');if(k&&k.scrollWidth>k.clientWidth+1)out.push('TOPWIDE '+(si+1));
  var h=s.querySelector('h2');if(h&&h.scrollWidth>h.clientWidth+1)out.push('H2WIDE '+(si+1));
});
var p=document.createElement('pre');p.id='__chk';p.textContent=out.length?out.join('\n'):'CLEAN';document.body.appendChild(p);
},1500)});
