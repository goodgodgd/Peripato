/* Peripato watch clock: where a lesson is at audio time t, as plain functions of lesson.json (no page, no audio).
   The watch view (player/app.js) asks these every frame; tests run them in node (tests/test_core.py PlayerClock).
   t and the times in lesson.json are seconds on the lesson's one audio track. EPS: a cue or line that starts at t
   counts as started (floating point from seeks and the packager's rounding). */
var PeripatoClock = (function(){
  var EPS = 1e-3;
  // index of the page playing at t: the last one that has started (page 0 before the first)
  function sceneAt(scenes, t){
    var i = 0;
    for(var k = 0; k < scenes.length; k++){ if(scenes[k].t0 <= t + EPS) i = k; else break; }
    return i;
  }
  // index in sc.cues of the last cue that has started, -1 before the first
  function cueAt(sc, t){
    var i = -1;
    for(var k = 0; k < sc.cues.length; k++){ if(sc.cues[k].t <= t + EPS) i = k; else break; }
    return i;
  }
  // the step of page sc at t (0 before its first cue)
  function stepAt(sc, t){ var i = cueAt(sc, t); return i < 0 ? 0 : sc.cues[i].step; }
  // index of the line that has started last at t, -1 before the first
  function lineAt(sc, t){
    var li = -1;
    sc.lines.forEach(function(l, i){ if(l.t0 <= t + EPS) li = i; });
    return li;
  }
  // when the motions of step k start: its first cue (k <= 0: the page's start; a step no cue reaches: never)
  function playStart(sc, k){
    if(!(k > 0)) return sc.t0;
    for(var i = 0; i < sc.cues.length; i++){ if(sc.cues[i].step >= k) return sc.cues[i].t; }
    return Infinity;
  }
  // the cue a move into the current place began at: back over the cues before it that keep the same place
  // (same(a, b) says steps a and b have one place), so a step that keeps the place neither restarts nor cuts the move
  function runStart(sc, i, same){
    if(i < 0) return i;
    var step = sc.cues[i].step;
    while(i > 0 && same(sc.cues[i - 1].step, step)) i--;
    return i;
  }
  // subtitles show about two lines at a time: a long line is split at clause ends into chunks of at most CC_MAX.
  // A clause end is a mark (and a quote or bracket it closes) with a space after it: 0.95, 1,000 and "됐나?"라고 stay whole
  var CC_MAX = 46;
  function chunks(text){
    if(text.length <= CC_MAX) return [text];
    var parts = text.match(/[^]+?(?:[.?!,]["'”’)\]]*\s+|$)/g), out = [], cur = '';
    parts.forEach(function(p){ if((cur + p).length > CC_MAX && cur){ out.push(cur.trim()); cur = p; } else cur += p; });
    if(cur.trim()) out.push(cur.trim());
    return out;
  }
  // the chunk of line ln shown at t: its time split evenly between the chunks
  function chunkAt(ln, n, t){ return Math.max(0, Math.min(n - 1, Math.floor((t - ln.t0) / Math.max(0.01, ln.t1 - ln.t0) * n))); }
  return {EPS: EPS, sceneAt: sceneAt, cueAt: cueAt, stepAt: stepAt, lineAt: lineAt, playStart: playStart,
          runStart: runStart, chunks: chunks, chunkAt: chunkAt};
})();
if(typeof module !== 'undefined') module.exports = PeripatoClock;   // node, for tests
