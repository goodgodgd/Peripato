/* Peripato scene protocol: the one copy of the rules every page that shows scenes uses, the web player
   (player/app.js) and the preview decks of studio/tools/lesson.py (deck.html: shots, thumbnails, strips, check).
   scene-author §2, concept-viz 4.7-4.8. Each page applies the result its own way (the player toggles classes that
   CSS transitions animate; a preview freezes a step with inline styles), but what a step does comes from here.

   PeripatoScene.prep(html, sid, dir)  a scene.html fragment ready to sit beside other scenes in one page:
       data-sid="sNN" on its <section> (scene CSS scopes itself with it), url(#m|c|a|t) arrow markers renamed to the
       scene's own ids with their <defs> in each <svg>, and its own files (<img src="shot.png">) prefixed with dir.
   PeripatoScene.state(el, k)          what step k does to one element: {on, off, dim, hl}
       on: data-in absent or k >= data-in; off: k >= data-out; dim: k >= data-dim; hl: k is listed in data-hl.
   PeripatoScene.playStep(el, root)    the step a CSS animation on el starts at: data-play of its nearest
       [data-play] ancestor inside root, 0 (the scene's start) when there is none.
*/
var PeripatoScene = (function(){
  var SHAPES = '<path class="mh mo" d="M6 3 L17 10 L6 17"/><path class="mh mf" d="M5 4 L18 10 L5 16 Z"/>';
  function markers(p){
    return '<defs>' + 'mcat'.split('').map(function(k){
      return '<marker id="' + p + '-' + k + '" class="m' + k + '" viewBox="0 0 20 20" markerWidth="20" markerHeight="20" ' +
             'markerUnits="userSpaceOnUse" orient="auto" refX="17" refY="10">' + SHAPES + '</marker>';
    }).join('') + '</defs>';
  }
  // relative src/href only: absolute (scheme:), rooted (/) and #fragment links stay
  var ASSET = /(\s(?:src|href|xlink:href)=")(?![A-Za-z][A-Za-z0-9+.\-]*:|\/|#)([^"]+)"/g;
  function prep(html, sid, dir){
    html = html.replace(/^<section\b/, '<section data-sid="' + sid + '"');
    if(html.indexOf('url(#') >= 0){
      html = html.replace(/url\(#([mcat])\)/g, 'url(#' + sid + '-$1)')
                 .replace(/(<svg\b[^>]*>)/g, function(m){ return m + markers(sid); });
    }
    return dir ? html.replace(ASSET, function(_, a, p){ return a + dir + p + '"'; }) : html;
  }
  function state(e, k){
    var d = e.dataset;
    return {
      on: d.in == null || k >= +d.in,
      off: d.out != null && k >= +d.out,
      dim: d.dim != null && k >= +d.dim,
      hl: d.hl != null && d.hl.split(',').map(Number).indexOf(k) >= 0
    };
  }
  function playStep(el, root){
    var p = el && el.closest && el.closest('[data-play]');
    return p && (!root || root.contains(p)) ? +p.dataset.play : 0;
  }
  return {prep: prep, markers: markers, state: state, playStep: playStep};
})();
if(typeof module !== 'undefined') module.exports = PeripatoScene;   // node, for tests
