#!/usr/bin/env python3
"""Peripato lesson folder tools (no server needed).

The workspace is atelier/ in the dev folder (git-ignored, never served). One lecture (series) = one folder:
  atelier/CLAUDE.md -> studio/CLAUDE.md   the authoring rules, once for every lecture (skills: the repo's .claude/)
  atelier/YYYY.MM.DD_<series id>/
    sources/                   shared by its episodes: pdf/<arxiv id>.pdf first, docs/, code/, paper/ (LaTeX)
    notes.md, series_plan.json, ...
    episodes/NN/               one episode = one playable lesson; every command below takes this folder
      outline.json             id, theme, series, scene list (written by the authoring Claude)
      glossary.json            {"SLAM": "슬램"} readings for TTS
      reading.json             the reading view's text: per scene a summary (paragraphs) and details (reading-notes skill)
      scenes/sNN/script.json   two-speaker script (dialogue-script skill)
      scenes/sNN/scene.html    ONE <section class="slide"> fragment (scene-author skill)
      build/                   made by tools: deck.html (preview), shots/, audio, lesson.json

The web app reads only the published copy, data/lessons/<id>/ (publish): outline.json, glossary.json, reading.json,
scenes/, build/{lesson.json, audio.m4a, thumbs/, tts/}. Sources, notes and previews stay in the atelier.

Usage:
  lesson.py init  <lecture dir> [--episode 01] --type paper-review [--theme quarterly] [--title T]
                                   makes atelier/YYYY.MM.DD_<series id>/episodes/NN with id <series id>-NN
  lesson.py publish <dir>          copy what the web app needs to data/lessons/<id>/ (package does it for you)
  lesson.py deck  <dir>            build build/deck.html: every scene in its final state, deck shell (← →)
  lesson.py check <dir>            layout check of every scene (themes/check.js) and the form of reading.json (scene ids,
                                   markdown, KaTeX errors): prints CLEAN or problems; no reading.json is only a warning
  lesson.py shots <dir> [sNN ...] [--at 0.5,2]  screenshot each scene at every step -> build/shots/sNN_k.png
                                   (--at: also sNN_k_t<s>.png, s seconds into the motion that starts at step k)
  lesson.py strip <dir> sNN [sNN] [--at 0.3,1,2.5]  one sheet per scene for the outline report: every motion step
                                   just after it starts, half way, near its end (from the motions' real timings; --at:
                                   these seconds instead) and finished -> build/strips/sNN.png (concept-viz 6.5)
  lesson.py lint  <dir>            script/scene consistency: cue numbers, glossary, pato ratio, screen words, takeaway/quiz fields
"""
import json, os, pathlib, re, shutil, subprocess, sys, tempfile, html as H

ROOT = pathlib.Path(__file__).resolve().parents[2]
THEMES = ROOT / 'design' / 'themes'
PLAYER_JS = ROOT / 'player' / 'app.js'
ATELIER = ROOT / 'atelier'
LESSONS = pathlib.Path(os.environ.get('PERIPATO_DATA', ROOT / 'data' / 'lessons'))   # same as server/peripato/app.py
DATE_PREFIX = re.compile(r'^\d{4}\.\d{2}\.\d{2}_')
# what the web app reads from a lesson (app.py serves scenes/, build/ and reading.json; resynth re-runs package on the
# copy, with the takes chosen for its lines: voice_takes.json, peripato.voicecheck)
PUBLISH = ('outline.json', 'glossary.json', 'reading.json', 'voice_takes.json', 'scenes', 'build/lesson.json',
           'build/audio.m4a', 'build/thumbs', 'build/reading')
TYPES = ('paper-review', 'lineage', 'theory', 'stack')
DEFAULT_THEME = {'paper-review': 'quarterly', 'lineage': 'linen', 'theory': 'sumi', 'stack': 'commit'}
def load(d):
    d = pathlib.Path(d).resolve()
    outline = json.loads((d / 'outline.json').read_text(encoding='utf-8'))
    return d, outline


def scene_dirs(d):
    return sorted(p for p in (d / 'scenes').iterdir() if p.is_dir() and re.match(r's\d\d$', p.name))


def deck_pages(d):
    """The scene folders that are pages of the deck, in page order (#1, #2, ...): those with a scene.html."""
    return [s for s in scene_dirs(d) if (s / 'scene.html').exists()]


def theme_of(outline):
    """The lesson's theme: the outline's, else the one of its lecture type. The deck (check, shots, thumbnails)
    and lesson.json (the player) must show the same one."""
    return outline.get('theme') or DEFAULT_THEME.get(outline.get('type'), 'quarterly')


def lesson_id(d, outline):
    """The id the player, progress and share links know the episode by: outline "id", else
    <series id>-NN from atelier/YYYY.MM.DD_<series id>/episodes/NN, else the folder name without its date."""
    d = pathlib.Path(d)
    if outline.get('id'):
        return outline['id']
    if d.parent.name == 'episodes':
        return '%s-%s' % (DATE_PREFIX.sub('', d.parent.parent.name), d.name)
    return DATE_PREFIX.sub('', d.name)


def publish(d, root=None):
    """Copy what the web app needs from a workspace to <root>/<id>/ (default data/lessons), replacing the old copy
    in one rename. build/tts/ (the voice cache, files never edited in place) is hard-linked so a re-voice on the
    server starts from it without doubling the disk. Returns the published folder."""
    d, outline = load(d)
    root = pathlib.Path(root) if root else LESSONS
    lid = lesson_id(d, outline)
    dest = root / lid
    if not (d / 'build' / 'lesson.json').exists():
        sys.exit('%s: not packaged yet (build/lesson.json missing)' % d)
    if dest.resolve() == d:
        sys.exit('%s is the published copy itself; publish from atelier/' % d)
    root.mkdir(parents=True, exist_ok=True)
    new = pathlib.Path(tempfile.mkdtemp(prefix='.publish-%s-' % lid, dir=root.parent))   # outside root: not listed
    try:
        for rel in PUBLISH:
            src, dst = d / rel, new / rel
            if src.is_dir():
                shutil.copytree(src, dst)
            elif src.exists():
                dst.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(src, dst)
        if (d / 'build' / 'tts').is_dir():
            shutil.copytree(d / 'build' / 'tts', new / 'build' / 'tts', copy_function=_link)
        old = None
        if dest.exists():
            old = pathlib.Path(tempfile.mkdtemp(prefix='.old-%s-' % lid, dir=root.parent))
            dest.rename(old / lid)
        new.rename(dest)
        if old:
            shutil.rmtree(old, ignore_errors=True)
    finally:
        shutil.rmtree(new, ignore_errors=True)
    print('published', d.relative_to(ATELIER) if d.is_relative_to(ATELIER) else d, '->', dest)
    return dest


def _link(src, dst):
    try:
        os.link(src, dst)
    except OSError:   # another file system
        shutil.copy2(src, dst)


def init(lecture, typ, theme=None, title=None, episode='01'):
    """A lecture folder (sources/pdf shared by its episodes) and one episode in it. The authoring rules are
    atelier/CLAUDE.md, a link to studio/CLAUDE.md; skills come from the repo's .claude/ (sessions in the
    atelier see them), so nothing is copied. Returns the episode folder."""
    lecture = pathlib.Path(lecture)
    if typ not in TYPES:
        sys.exit('type must be one of ' + ', '.join(TYPES))
    theme = theme or DEFAULT_THEME[typ]
    (lecture / 'sources' / 'pdf').mkdir(parents=True, exist_ok=True)
    rules = lecture.parent / 'CLAUDE.md'
    if not rules.exists() and not rules.is_symlink():
        rules.symlink_to(os.path.relpath(ROOT / 'studio' / 'CLAUDE.md', lecture.parent))
    d = lecture / 'episodes' / episode
    (d / 'scenes').mkdir(parents=True, exist_ok=True)
    o = d / 'outline.json'
    if not o.exists():
        sid = DATE_PREFIX.sub('', lecture.name)
        # session: the Claude session writing the lesson (Claude Code gives its tools CLAUDE_CODE_SESSION_ID); the
        # packager copies it into lesson.json so a question can go back to it (claude --resume)
        o.write_text(json.dumps({'id': lesson_id(d, {}), 'type': typ, 'theme': theme, 'title': title or sid,
                                 'session': os.environ.get('CLAUDE_CODE_SESSION_ID'),
                                 'series': {'id': sid, 'title': title or sid, 'index': int(episode)}, 'scenes': []},
                                ensure_ascii=False, indent=2), encoding='utf-8')
    print('initialised', d, '(type %s, theme %s)' % (typ, theme))
    return d


DECK_HEAD = '''<!doctype html><html lang="ko"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1"><title>{title} · 장면 미리보기</title>
<link rel="stylesheet" href="https://cdn.jsdelivr.net/gh/orioncactus/pretendard@v1.3.9/dist/web/static/pretendard.min.css">
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=IBM+Plex+Mono:wght@500;700&family=Noto+Serif+KR:wght@500;700;900&display=swap">
<link rel="stylesheet" href="https://cdn.jsdelivr.net/npm/katex@0.16.9/dist/katex.min.css">
<link rel="stylesheet" href="{t}/shell/deck.css"><link rel="stylesheet" href="{t}/base.css"><link rel="stylesheet" href="{t}/{theme}/theme.css">
</head><body><main id="deck">
'''
DECK_TAIL = '''</main>
<script src="{t}/shell/steps.js"></script>
{prep}<script src="https://cdn.jsdelivr.net/npm/katex@0.16.9/dist/katex.min.js"></script>
<script>if(window.katex)document.querySelectorAll('.tex[data-tex]').forEach(function(e){{try{{katex.render(e.dataset.tex,e,{{displayMode:!e.classList.contains('inline'),throwOnError:false,trust:true,strict:false}})}}catch(_){{}}}});</script>
{step}<script src="{t}/shell/deck.js"></script>
{motion}</body></html>
'''
# Each scene sits in the deck as its scene.html text; the page puts it in place the way the player does
# (design/themes/shell/steps.js prep: data-sid, its own arrow markers, its files under ../scenes/sNN/).
PREP_JS = '''<script>document.querySelectorAll('#deck>script[type="text/x-scene"]').forEach(function(s){
s.insertAdjacentHTML('beforebegin',PeripatoScene.prep(s.textContent.trim(),s.dataset.sid,'../scenes/'+s.dataset.sid+'/'));s.remove()});</script>
'''
# ?step=k shows every scene as it looks at step k (data-in > k hidden, a ghost entrance at 30%, data-step="k" on the
# slide for per-step scene CSS such as the camera, a highlighted element stays bright when dimmed). Without it: final state.
STEP_JS = '''<script>(function(){var m=/[?&]step=(\\d+)/.exec(location.search);if(!m)return;var k=+m[1],at=function(e){return PeripatoScene.state(e,k)};
document.querySelectorAll('.slide').forEach(function(e){e.setAttribute('data-step',k)});
document.querySelectorAll('[data-in]').forEach(function(e){if(!at(e).on){if(e.dataset.enter==='ghost')e.style.opacity='.3';else e.style.visibility='hidden'}});
document.querySelectorAll('[data-out]').forEach(function(e){if(at(e).off)e.style.visibility='hidden'});
document.querySelectorAll('[data-hl]').forEach(function(e){if(at(e).hl)e.classList.add('hl')});
document.querySelectorAll('[data-dim]').forEach(function(e){if(at(e).dim&&!e.classList.contains('hl'))e.style.opacity='.35'});
})();</script>
'''
# scene motion (concept-viz 4.7) frozen for previews: an animation whose [data-play] step is after ?step=k sits at its start,
# the others at their end (the finished picture); with &at=s the ones that start at step k sit s seconds in.
# The deck shell's own pp-* animations (.a1, .dr on the active slide) always sit at their end, whatever the step:
# the player has none of them (its .dr lines are drawn by the .on transition), so the preview shows them finished.
# Re-runs on a timer, not requestAnimationFrame, because the deck creates a slide's animations only when it shows
# that slide, and a rAF loop stalls the animation clock under headless Chrome's --virtual-time-budget (shots, thumbnails).
MOTION_JS = '''<script>(function(){var q=location.search,m=/[?&]step=(\\d+)/.exec(q),k=m?+m[1]:1e9,at=/[?&]at=([\\d.]+)/.exec(q);
function f(){document.getAnimations().forEach(function(a){if(!a.animationName)return;var x=/^pp-/.test(a.animationName),e=a.effect&&a.effect.target,s=x?0:PeripatoScene.playStep(e),
c=a.effect.getComputedTiming(),end=isFinite(c.endTime)?c.endTime:(c.delay||0)+c.duration-1;a.pause();a.currentTime=s>k?0:(at&&!x&&s===k?+at[1]*1000:end)});
setTimeout(f,40)}f()})();</script>
'''


def deck(d, out_file=None, pages=None):
    """build/deck.html (or out_file beside it): every scene, final state, the deck shell. Each scene's section gets
    data-sid="sNN" like in the player (scene CSS scopes itself with it). A command that shoots pages by number
    (shots, thumbnails) builds its own out_file, so a deck rebuilt meanwhile by another run cannot shift its pages."""
    d, outline = load(d)
    out = DECK_HEAD.format(title=H.escape(outline.get('title', d.name)), t=THEMES.as_uri(), theme=theme_of(outline))
    for sd in deck_pages(d) if pages is None else pages:
        f = sd / 'scene.html'
        frag = f.read_text(encoding='utf-8').strip()
        if not frag.startswith('<section'):
            sys.exit('%s: must be one <section class="slide"> fragment' % f)
        if re.search(r'</script', frag, re.I):
            sys.exit('%s: a scene has no <script> (the player does not run it)' % f)
        out += '<script type="text/x-scene" data-sid="%s">%s</script>\n' % (sd.name, frag)
    (d / 'build').mkdir(exist_ok=True)
    p = d / 'build' / (out_file or 'deck.html')
    p.write_text(out + DECK_TAIL.format(t=THEMES.as_uri(), prep=PREP_JS, step=STEP_JS, motion=MOTION_JS), encoding='utf-8')
    return p


def chrome(*args, timeout=90):
    prof = tempfile.mkdtemp()
    try:
        return subprocess.run(['google-chrome', '--headless=new', '--no-sandbox', '--disable-gpu', '--hide-scrollbars',
                               '--user-data-dir=' + prof, *args], capture_output=True, text=True, timeout=timeout)
    finally:
        shutil.rmtree(prof, ignore_errors=True)


def reading_problems(d, outline):
    """What is wrong with the form of the episode's reading.json (reading-notes skill), and its texts to draw as the reading
    view does: ([problem], [(where, text)]); None when there is no reading.json."""
    f = d / 'reading.json'
    if not f.exists():
        return None
    try:
        r = json.loads(f.read_text(encoding='utf-8'))
    except ValueError as e:
        return ['reading.json: not JSON (%s)' % e], []
    scenes = r.get('scenes') if isinstance(r, dict) else None
    if not isinstance(scenes, list) or not all(isinstance(sc, dict) for sc in scenes):
        return ['reading.json: must be {"lesson", "version": 1, "scenes": [{"id", "summary", "details"}]}'], []
    probs, drawn = [], []
    lid = lesson_id(d, outline)
    if r.get('lesson') != lid:
        probs.append('reading.json: lesson is %r, not %r' % (r.get('lesson'), lid))
    if r.get('version') != 1:
        probs.append('reading.json: version is %r, not 1' % (r.get('version'),))
    want, have = [sd.name for sd in scene_dirs(d)], [sc.get('id') for sc in scenes]
    if have != want:
        diff = [('no text for', [x for x in want if x not in have]), ('no such scene:', [x for x in have if x not in want])]
        probs.append('reading.json: ' + ('; '.join('%s %s' % (k, ', '.join(map(str, v))) for k, v in diff if v)
                                         or 'scenes must be in page order, each once: %s' % ', '.join(want)))
    for sc in scenes:
        where = 'reading.json %s' % sc.get('id')
        summary, details = sc.get('summary'), sc.get('details')
        if not isinstance(summary, list) or not 2 <= len(summary) <= 5:
            probs.append('%s: summary must be a list of 2-5 paragraphs' % where)
        texts = [('summary', x) for x in (summary if isinstance(summary, list) else [])] + [('details', details)]
        for part, text in texts:
            if not isinstance(text, str) or not text.strip():
                probs.append('%s %s: must be a text that is not empty' % (where, part))
            else:
                drawn.append(('%s %s' % (where, part), text))
    return probs, drawn


# Draws every text of reading.json with the player's own md() and lists what a reader would see raw: the marks left in the
# drawn text, and the formulas KaTeX could not draw. The marks (and a \n command that lost its \) are a help against the
# common slips, not a proof that none is left: do not add a rule for every rare form. md() joins the lines of a paragraph, so the lines are kept with \u0003
# (first pass, formulas left out); the second pass is the page as it is.
READING_JS = r"""window.addEventListener('load', function(){
const TEXTS = __TEXTS__, out = [], real = window.katex;     // md() calls the global katex
let math = 0;
__MD__
// one list, on the lines of a paragraph or list item. The character itself is the mark, whatever surrounds it: a list of the
// ways to write a link or italics always missed one. A plain "2*3", "N<M" or "f[0](x)" goes in `code` or $math$.
const MARKS = [[/\*/, 'a * outside code and math (** must close in its own paragraph or list item, italics are not drawn)'],
  [/(?<![\p{L}\p{N}_])_|_(?![\p{L}\p{N}_])/u, 'a _ at the edge of a word (italics are not drawn)'],
  [/\][(\[]|!\[|\[\^|^\[[^\]]*\]:/m, 'a link'], [/<[a-z\/!?]/i, 'HTML'], [/&(#x?[\da-f]+|[a-z][a-z\d]*);/i, 'an HTML entity'],
  [/~~/, 'a strikethrough or ~~~ block'], [/`/, 'a ``` block or a stray `'], [/\$/, 'a $ that is not math'],
  [/\\/, 'a \\ outside math'], [/¶/, '¶ (the page adds it)'],
  [/^#(?=[#\s]|$)|\s#+$/m, 'a heading other than "### "'], [/^>/m, 'a quote'],
  [/^\|.*\|$|^(?=.*-)(?=.*[|:])[|: \t-]+$/m, 'a table'], [/^\[[ x]\]\s/im, 'a task list'],
  [/^([-_=])([ \t]*\1)*$/m, 'a rule or an underlined heading'],
  [/^([-+•]|\d+[.)])(\s|$)/m, 'a list other than "- " and "1. ", or a list in a list']];
function el(html){ const e = document.createElement('div'); e.innerHTML = html; return e; }
for(const [where, text] of TEXTS){
  const say = (what, s, at) => out.push(where + ': ' + what + ': ' + JSON.stringify(s.slice(Math.max(0, at - 10), at + 30)));
  const src = text.replace(/\r\n/g, '\n');
  let m = /[\x00-\x09\x0b-\x1f]/.exec(src);
  if(m) say('a control character (a \\ lost in the JSON?)', src, m.index);
  const plain = src.replace(/\$\$[\s\S]+?\$\$/g, '');
  if((m = /^[ \t]+(-|\d+\.)\s/m.exec(plain))) say('an indented list', plain, m.index);
  window.katex = {renderToString: t => {
    math++;
    if((m = /\n(eq|abla|eg|ot|otin|exists|mid|leq|geq|less|gtr|sim|parallel|onumber|olimits|warrow|earrow)(?![a-z])/.exec(t))) say('a \\n that became a line break', t, m.index);
    if((m = /(?<!\\)(\\\\)*%/.exec(t))) say('a % that hides the rest of its formula (write \\%)', t, m.index);
    return '<code></code>';
  }};
  const page = el(md(src.replace(/(\S)[ \t]*\n(?=[ \t]*\S)/g, '$1\u0003\n')));
  window.katex = real;
  page.querySelectorAll('.eq').forEach(e => e.remove());
  page.querySelectorAll('code').forEach(e => e.replaceWith('…'));     // code and formulas: a word
  page.querySelectorAll('b').forEach(e => e.replaceWith('…' + e.textContent + '…'));
  for(const b of page.children){
    for(const e of b.tagName === 'UL' || b.tagName === 'OL' ? b.children : [b]){
      const lines = e.textContent.split('\u0003').map(x => x.trim()).join('\n');
      const t = e.tagName === 'H4' ? lines.replace(/^\d+[.)]\s/, '') : lines;     // "### 1. 기호" is no list
      for(const [rx, what] of MARKS) if((m = rx.exec(t))) say(what, t, m.index);
    }
  }
  if(!real) continue;
  // md() shows the TeX itself when KaTeX throws (throwOnError: false covers only its ParseError)
  window.katex = {renderToString: (t, o) => {
    try{ return real.renderToString(t, o); }catch(e){ out.push(where + ': KaTeX does not draw ' + t + ' here: ' + e.message); throw e; }
  }};
  const drawn = el(md(src));
  window.katex = real;
  for(const e of drawn.querySelectorAll('.katex-error, [style*="#cc0000"]')){
    const tex = e.closest('.katex')?.querySelector('annotation');
    out.push(where + ': ' + (e.title || 'KaTeX does not draw ' + e.textContent + ' here: ' + (tex ? tex.textContent : '')));
  }
}
const p = document.createElement('pre'); p.id = '__rd'; p.hidden = true; p.className = real || !math ? 'tried' : 'untried';
p.textContent = out.join('\n'); document.body.appendChild(p);
});"""


def player_md():
    """The player's md() (player/app.js) and the esc() it uses: the one owner of what a reading text may hold."""
    js = PLAYER_JS.read_text(encoding='utf-8')
    esc, md = re.search(r'(?m)^const esc = .*$', js), re.search(r'(?ms)^function md\(src\)\{$.*?^\}$', js)
    if not esc or not md:
        sys.exit('player/app.js: no esc() or md() found, lesson.py check draws reading.json with them')
    return esc.group(0) + '\n' + md.group(0)


def check(d):
    d, outline = load(d)
    pages = deck_pages(d)
    reading = reading_problems(d, outline)
    probs, texts = reading or ([], [])
    js = [(THEMES / 'check.js').read_text(encoding='utf-8')]
    if texts:
        data = json.dumps(texts, ensure_ascii=False).replace('<', '\\u003c')
        js.append(READING_JS.replace('__MD__', player_md()).replace('__TEXTS__', data))
    tmp = own_deck(d, pages, 'check')
    s = tmp.read_text(encoding='utf-8')
    s = s.replace('</body>', ''.join('<script>%s</script>' % x for x in js) + '</body>')
    tmp.write_text(s, encoding='utf-8')
    try:
        r = chrome('--window-size=1430,720', '--virtual-time-budget=9000', '--dump-dom', tmp.as_uri())
    finally:
        tmp.unlink(missing_ok=True)
    m = re.search(r'<pre id="__chk">(.*?)</pre>', r.stdout, re.S)
    res = H.unescape(m.group(1)) if m else 'NO RESULT (JS error?)'
    # check.js numbers slides from 1; print scene ids instead
    names = [sd.name for sd in pages]
    res = re.sub(r'(?m)^(\w+ (?:[\d.-]+ )?)(\d+) ', lambda m: m.group(1) + names[int(m.group(2)) - 1] + ' '
                 if int(m.group(2)) <= len(names) else m.group(0), res)
    warns = [] if reading else ['no reading.json (the text of the reading view, reading-notes skill)']
    if texts:
        m = re.search(r'<pre id="__rd"[^>]*class="(tried|untried)"[^>]*>(.*?)</pre>', r.stdout, re.S)
        if not m:
            probs.append('reading.json: its texts were not drawn (JS error?)')
        elif m.group(2):
            probs.append(H.unescape(m.group(2)))
        if m and m.group(1) == 'untried':     # offline: KaTeX comes from a CDN
            warns.append('reading.json: KaTeX did not load, its math was not tried')
    if res.strip() != 'CLEAN':
        probs.insert(0, res)
    print('\n'.join(probs) if probs else 'CLEAN')
    for w in warns:
        print('warn ' + w)
    return not probs


def steps_of(frag):
    ks = set()
    for a in ('data-in', 'data-out', 'data-dim', 'data-play'):
        ks |= {int(x) for x in re.findall(a + r'="(\d+)"', frag)}
    for x in re.findall(r'data-hl="([\d,]+)"', frag):
        ks |= {int(y) for y in x.split(',')}
    # KaTeX \htmlData{in=k} / {hl=k,m} inside data-tex (concept-viz skill)
    for x in re.findall(r'\\htmlData\{(?:in|out|dim|hl)=([\d,]+)\}', frag):
        ks |= {int(y) for y in x.split(',')}
    # a step that only moves the camera (concept-viz 4.8): [data-sid=sNN][data-step="k"] .cam{...} in the scene CSS
    ks |= {int(x) for x in re.findall(r'\[data-step="?(\d+)"?\]', frag)}
    return sorted(ks | {0})


def motion_steps(frag):
    """Steps at which some motion starts (concept-viz 4.7): each data-play step, and 0 if the scene animates without one."""
    ks = {int(x) for x in re.findall(r'data-play="(\d+)"', frag)}
    if re.search(r'@keyframes|class="[^"]*\bmv-', frag) and not ks:
        ks.add(0)
    return sorted(ks)


def own_deck(d, pages, tag):
    """A deck file for one run of a command that shoots pages by number (B13: two runs on one episode)."""
    return deck(d, 'deck-%s-%d.html' % (tag, os.getpid()), pages)


def shots(d, only=(), at=(), quiet=False, times=None):
    """Screenshots of each scene at every step, and with `at` (seconds) mid-motion at each motion step.
    times: {(scene id, step): seconds} replaces `at` for that step (strip picks them from the real timings)."""
    d = pathlib.Path(d).resolve()
    pages = deck_pages(d)
    p = own_deck(d, pages, 'shots')
    out = d / 'build' / 'shots'
    out.mkdir(parents=True, exist_ok=True)
    made = []
    try:
        for n, sd in enumerate(pages, 1):
            if only and sd.name not in only:
                continue
            frag = (sd / 'scene.html').read_text(encoding='utf-8')
            for k in steps_of(frag):
                f = out / ('%s_%d.png' % (sd.name, k))
                chrome('--window-size=1280,720', '--virtual-time-budget=5000', '--screenshot=' + str(f),
                       p.as_uri() + '?thumb&step=%d#%d' % (k, n))
                made.append(f)
                # mid-motion frames: `shots <ep> --at 0.5,2` (seconds after the step starts)
                if k in motion_steps(frag):
                    for s in (times or {}).get((sd.name, k)) or at:
                        f = out / ('%s_%d_t%s.png' % (sd.name, k, s))
                        chrome('--window-size=1280,720', '--virtual-time-budget=5000', '--screenshot=' + str(f),
                               p.as_uri() + '?thumb&step=%d&at=%s#%d' % (k, s, n))
                        made.append(f)
    finally:
        p.unlink(missing_ok=True)
    if not quiet:
        print('\n'.join(map(str, made)))
    return made


def scenes_and_at(args):
    """`shots`/`strip` arguments after the folder: scene ids and the seconds of --at ('0.3,1' -> ('0.3', '1'))."""
    rest, at = list(args), ()
    if '--at' in rest:
        i = rest.index('--at')
        if i + 1 >= len(rest):
            raise ValueError('--at needs seconds, e.g. --at 0.3,1,2.5')
        at = tuple(x for x in rest[i + 1].split(',') if x)
        rest = rest[:i] + rest[i + 2:]
    return rest, at


STRIP_AT = ('0.3', '1', '2.5')    # seconds into a motion: just started (the beat), under way, mostly done


def strip_rows(frag, sid, at=STRIP_AT, times=None):
    """The frames of a scene's motion sheet, one row per step a motion starts at: (shot file name, caption) for each
    second in `at` (or times[(sid, step)]), then the finished step. A scene without motion gets one row of its steps."""
    ks = motion_steps(frag)
    if not ks:
        return [[('%s_%d.png' % (sid, k), '단계 %d' % k) for k in steps_of(frag)]]
    return [[('%s_%d_t%s.png' % (sid, k, s), '단계 %d · +%s초' % (k, s)) for s in (times or {}).get((sid, k)) or at]
            + [('%s_%d.png' % (sid, k), '단계 %d · 끝' % k)] for k in ks]


# Reads, for the shown slide, when each of its motions runs: [data-play] step -> [[start, end] ms, ...].
TIMING_JS = '''<script>setTimeout(function(){var o={};document.getAnimations().forEach(function(a){
if(!a.animationName||/^pp-/.test(a.animationName))return;var e=a.effect&&a.effect.target,sl=e&&e.closest('.slide');
if(!sl||!sl.classList.contains('active'))return;var k=PeripatoScene.playStep(e),c=a.effect.getComputedTiming(),
st=c.delay||0,en=isFinite(c.endTime)?c.endTime:st+c.duration;(o[k]=o[k]||[]).push([st,en])});
var x=document.createElement('pre');x.id='__tm';x.textContent=JSON.stringify(o);document.body.appendChild(x)},600)</script>'''


def frames_for(spans):
    """Seconds into a step to show its motion: just after the first one starts, half way, just before the last one
    ends (B2: a fixed 0.3/1/2.5 s missed motions that start late in the step). spans: [[start, end] s, ...]."""
    st, en = min(a for a, _ in spans), max(b for _, b in spans)
    pick = []
    for x in (st + 0.3, (st + en) / 2, en - 0.25):
        x = round(x, 1)
        if st < x < en and x not in pick and all(abs(x - y) >= 0.3 for y in pick):
            pick.append(x)
    return tuple('%g' % x for x in pick) or ('%g' % round(st + 0.3, 1),)


def motion_times(d, only):
    """{(scene id, step): seconds to shoot} from the motions' real delays and lengths in the browser."""
    d = pathlib.Path(d).resolve()
    pages = deck_pages(d)
    p = own_deck(d, pages, 'times')
    p.write_text(p.read_text(encoding='utf-8').replace('</body>', TIMING_JS + '</body>'), encoding='utf-8')
    out = {}
    try:
        for n, sd in enumerate(pages, 1):
            if only and sd.name not in only:
                continue
            r = chrome('--window-size=1280,720', '--virtual-time-budget=3000', '--dump-dom', p.as_uri() + '?thumb#%d' % n)
            m = re.search(r'<pre id="__tm">(.*?)</pre>', r.stdout or '', re.S)
            for k, spans in (json.loads(H.unescape(m.group(1))) if m else {}).items():
                out[(sd.name, int(k))] = frames_for([[a / 1000, b / 1000] for a, b in spans])
    finally:
        p.unlink(missing_ok=True)
    return out


STRIP_W, STRIP_H = 400, 225      # one frame on the sheet (1280x720 / 3.2)


def strip_html(title, rows, shots_dir):
    """The sheet page: a title line (one line, cut with an ellipsis: the window height counts on it), then the rows of
    frames with captions under each."""
    cells = ''
    for row in rows:
        cells += '<div class="r">' + ''.join(
            '<figure><img src="%s"><figcaption>%s</figcaption></figure>'
            % ((pathlib.Path(shots_dir) / f).as_uri(), H.escape(c)) for f, c in row) + '</div>'
    return ('<!doctype html><meta charset="utf-8"><style>body{margin:0;padding:16px;background:#fff;color:#222;'
            'font:16px/1.3 sans-serif}h1{font-size:18px;line-height:24px;height:24px;margin:0 0 10px;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}.r{display:flex;gap:10px;margin-bottom:10px}'
            'figure{margin:0}img{width:%dpx;height:%dpx;display:block;border:1px solid #ccc}'
            'figcaption{font-size:14px;padding-top:3px}</style><h1>%s</h1>%s'
            % (STRIP_W, STRIP_H, H.escape(title), cells))


def strip(d, only, at=()):
    """Motion sheets for the outline report (studio/CLAUDE.md 3장 5): build the scenes named, shoot them mid-motion
    and lay each one out on one PNG, build/strips/sNN.png."""
    d, outline = load(d)
    missing = sorted(set(only) - {sd.name for sd in deck_pages(d)})
    if missing:
        raise ValueError('no scene.html for %s (strip shows scenes already written)' % ', '.join(missing))
    times = None if at else motion_times(d, only)       # --at: the same seconds for every motion step
    at = tuple(at) or STRIP_AT
    shots(d, only, at, quiet=True, times=times)
    out = d / 'build' / 'strips'
    out.mkdir(parents=True, exist_ok=True)
    by_id = {sc.get('id'): sc for sc in outline.get('scenes', [])}
    made = []
    for sd in deck_pages(d):
        if only and sd.name not in only:
            continue
        rows = strip_rows((sd / 'scene.html').read_text(encoding='utf-8'), sd.name, at, times)
        sc = by_id.get(sd.name, {})
        mo = sc.get('motion') or []
        mo = [mo.get('what', '')] if isinstance(mo, dict) else mo     # the first moving lectures wrote an object
        title = '%s %s — motion: %s' % (sd.name, sc.get('title', ''), ', '.join([mo] if isinstance(mo, str) else mo) or '없음')
        page = out / ('%s.html' % sd.name)
        page.write_text(strip_html(title, rows, d / 'build' / 'shots'), encoding='utf-8')
        w = 32 + max(len(r) for r in rows) * (STRIP_W + 2 + 10)
        h = 32 + 30 + len(rows) * (STRIP_H + 2 + 22 + 10)
        f = out / ('%s.png' % sd.name)
        chrome('--window-size=%d,%d' % (w, h), '--allow-file-access-from-files', '--virtual-time-budget=3000',
               '--screenshot=' + str(f), page.as_uri())
        page.unlink()
        made.append(f)
    print('\n'.join(map(str, made)))
    return made


# Motion prescriptions (concept-viz 6절, research/13 2절): the outline's scene "motion" names one or more of these ids.
# The skill's table explains each one (when / how / example); tests check that both list the same ids.
RX = {
    'focus-shift': '강조 이동', 'flash-value': '놀라운 값 잠깐 빨갛게', 'highlighter': '형광펜 쓸기',
    'growing-pipeline': '자라는 파이프라인', 'data-move': '데이터 이동', 'rail-travel': '레일 그리고 → 이동 → 지우기',
    'pass-through': '지나가며 켜기', 'fan-out': '하나가 여럿으로',
    'instead-of': '원래라면 → 실제로는', 'fix-in-place': '제자리 고치기', 'step-aside': '자리 비켜 비교',
    'one-side-grows': '한쪽만 자라는 대비',
    'scan-cursor': '훑는 읽기 커서', 'repeat-count': '반복과 횟수 배지', 'param-motion': '매개변수가 움직임을 바꿈',
    'unroll-loop': '고리 펼치기', 'linked-gauges': '함께 움직이는 계기', 'bars-plateau': '막대 차례로 세우고 정체선',
    'ghost-to-solid': '유령 → 실체', 'metaphor-swap': '비유 ↔ 추상', 'metaphor-pills': '비유 대응 알약',
    'code-to-figure': '코드 줄 ↔ 그림 잇기', 'clause-reading': '질의를 절마다 읽기',
    'filling-output': '차오르는 출력과 성공 표시', 'running-ledger': '말하는 대로 쌓이는 장부',
    'card-fold': '출처 카드 접어 올리기', 'process': '과정 재생',
    'zoom-in-out': '확대 → 변경 → 축소', 'evidence-zoom': '증거 확대와 판정 알약',
}
CAMERA_RX = {'zoom-in-out', 'evidence-zoom'}     # moved by the player's camera (.cam per step), not by an mv-* part
RX_LATER = {'line-to-ring': '일렬 → 원 재배치 (3단계: 같은 요소의 두 자리)'}
# Pattern numbers (concept-viz 2절). Concept scenes (structure, flow, matrix, probability, change, comparison,
# analogy, equation) must move; K (code) and N (cover, checkpoint, recap, funnel, settings list) need not.
CONCEPT_FAMILIES = 'SFMPTCAE'
PATTERN_NO = re.compile(r'^\s*([SFMPTCAEKN])(\d+)(?!\d)')   # not \b: '번호 이름' may come unspaced ('F1흐름선')
MOTION_RULES_FROM = '2026.12.17'   # lectures started from this day are held to the motion rules from the start


LATE_D = 3.0     # seconds: a --d beyond this is a moment inside a sentence (concept-viz 6.2), lint warns
STAGGER_GAP, STAGGER_MIN = 0.6, 3   # ... unless its element is one of >= 3 like elements of a chain at most 0.6 s apart


def late_delays(frag):
    """--d values over LATE_D that guess a moment inside a sentence. Things coming in one after another (a stagger)
    may pass LATE_D at their tail; those are not guesses. Per element: the delays of one step, sorted, make chains
    (each at most STAGGER_GAP after the one before, the first by LATE_D); an element belongs to a stagger when its
    chain holds STAGGER_MIN or more elements of its own kind (tag). So arrows and their labels coming in by turns
    are a stagger, while a lone <text> label whose seconds happen to fall among a chain of dots is still a guess.
    The step of a delay is that of its element or nearest ancestor with data-in or data-play (dots wrapped one by one
    in <g transform> stay in one step); delays in <style> rules form a step of their own."""
    from html.parser import HTMLParser
    VOID = ('area', 'br', 'col', 'hr', 'img', 'input', 'link', 'meta', 'source', 'wbr')
    num = re.compile(r'--d\s*:\s*(\d*\.?\d+)s')
    groups = {}     # step -> [(delay, tag)], one entry per element (and per value in <style>)

    class P(HTMLParser):
        def handle_starttag(self, tag, attrs):
            a = dict(attrs)
            k = a.get('data-in') or a.get('data-play')
            step = k if k is not None else (self.stack[-1][1] if self.stack else '0')
            for x in num.findall(a.get('style') or ''):
                groups.setdefault(step, []).append((float(x), tag))
            if tag not in VOID:
                self.stack.append((tag, step))

        def handle_endtag(self, tag):
            if tag not in (t for t, _ in self.stack):
                return
            while self.stack.pop()[0] != tag:
                pass

        def handle_data(self, data):
            if self.stack and self.stack[-1][0] == 'style':
                for x in num.findall(data):
                    groups.setdefault('<style>', []).append((float(x), '<style>'))

    p = P()
    p.stack = []
    p.feed(frag)
    late = set()
    for items in groups.values():
        runs = []                               # chains of close delays, each judged whole
        for v, tag in sorted(items):
            if runs and v - runs[-1][-1][0] <= STAGGER_GAP + 1e-9:
                runs[-1].append((v, tag))
            else:
                runs.append([(v, tag)])
        for run in runs:
            kinds = {}
            for _, tag in run:
                kinds[tag] = kinds.get(tag, 0) + 1
            for v, tag in run:      # not in a stagger of its kind, or in one that starts late: late
                if v > LATE_D and (kinds[tag] < STAGGER_MIN or run[0][0] > LATE_D):
                    late.add(v)
    return sorted(late)


def motion_strict(d):
    """New work fails the motion rules; an episode that was packaged before they existed only gets warnings.
    New = the lecture folder (atelier/YYYY.MM.DD_<id>/episodes/NN) starts on or after MOTION_RULES_FROM, or the
    episode has not been packaged yet (a new episode of an old series, a new folder without a date). A packaged
    folder without a date (the older layout, a published copy under data/lessons/) is old work: warnings only."""
    d = pathlib.Path(d)
    lecture = d.parent.parent.name if d.parent.name == 'episodes' else d.name
    m = re.match(r'^(\d{4}\.\d{2}\.\d{2})_', lecture)
    if m and m.group(1) >= MOTION_RULES_FROM:
        return True
    return not (d / 'build' / 'lesson.json').exists()


def mv_parts():
    """The mv-* class names the themes define (design/themes/base.css): a class outside this list moves nothing."""
    return set(re.findall(r'\.(mv-[a-z]+)\b', (THEMES / 'base.css').read_text(encoding='utf-8')))


def has_motion(frag):
    """Real motion on the audio clock: an mv-* part the themes define inside (or on) a [data-play] element, or a
    [data-play] element in a scene that defines its own @keyframes (concept-viz 4.7)."""
    from html.parser import HTMLParser
    VOID = ('area', 'br', 'col', 'hr', 'img', 'input', 'link', 'meta', 'source', 'wbr')
    parts = mv_parts()

    class P(HTMLParser):
        found = False

        def handle_starttag(self, tag, attrs):
            a = dict(attrs)
            play = 'data-play' in a or bool(self.stack and self.stack[-1][1])
            if tag not in VOID:
                self.stack.append((tag, play))
            if play and parts & set((a.get('class') or '').split()):
                self.found = True

        def handle_endtag(self, tag):
            # close up to the element of that name, so an unclosed <li>/<p> inside closes with its parent
            if tag not in (t for t, _ in self.stack):     # a void element or a stray end tag
                return
            while self.stack.pop()[0] != tag:
                pass

    p = P()
    p.stack = []
    p.feed(frag)
    return p.found or ('data-play="' in frag and '@keyframes' in frag)


def has_camera(frag):
    """A camera move (concept-viz 4.8): a .cam element and a scene rule that places it at some step."""
    return bool(re.search(r'class="[^"]*\bcam\b', frag)) and bool(re.search(r'\[data-step="?\d+"?\][^{]*\.cam\b', frag))


def hl_moves(frag):
    """focus-shift: the highlight lands on things at two or more different steps."""
    ks = set()
    for x in re.findall(r'data-hl="([\d,]+)"', frag) + re.findall(r'\\htmlData\{hl=([\d,]+)\}', frag):
        ks |= {int(y) for y in x.split(',')}
    return len(ks) >= 2


def motion_problems(sid, sc, frag):
    """What is wrong with one outline scene's pattern and motion against its scene.html. Returns (problems, moves):
    moves is None for a scene that is not a concept scene, else whether it really moves."""
    probs = []
    pat = str(sc.get('pattern') or '')
    m = PATTERN_NO.match(pat)
    if not m:
        return ['%s: pattern %r is not a concept-viz number (S1-E3, K1, N1-N5; concept-viz 2절)' % (sid, pat[:40])], None
    concept = m.group(1) in CONCEPT_FAMILIES
    mo = sc.get('motion')
    if isinstance(mo, dict):     # the first moving lectures (2026-12-11) described motion as {what, teaches}
        return ['%s: motion is a description object; name prescription ids instead, e.g. "process" (concept-viz 6절)'
                % sid], (has_motion(frag) if concept else None)
    if isinstance(mo, str):
        mo = [mo]
    if mo is not None and not (isinstance(mo, list) and all(isinstance(x, str) for x in mo)):
        return ['%s: motion must be a prescription id or a list of them, e.g. "data-move" (concept-viz 6절)' % sid], \
            (False if concept else None)
    # "static: <reason>" says on purpose that a scene does not move (research/13 7.1); a concept scene still must
    mo = [x.strip() for x in mo or [] if x.strip() and not re.match(r'(static|정지)\b', x.strip())]
    for x in mo:
        if x in RX_LATER:
            probs.append('%s: motion %r is %s; pick one that works now' % (sid, x, RX_LATER[x]))
        elif x not in RX:
            probs.append('%s: motion %r is not a prescription (concept-viz 6절)' % (sid, x))
    moving = [x for x in mo if x in RX and x != 'focus-shift']
    parts = [x for x in moving if x not in CAMERA_RX]
    if parts and not has_motion(frag):
        probs.append('%s: motion %s but scene.html has no motion (an mv-* part or @keyframes inside a [data-play] element)'
                     % (sid, ', '.join(parts)))
    cams = [x for x in moving if x in CAMERA_RX]
    if cams and not has_camera(frag):
        probs.append('%s: motion %s but scene.html has no camera (a .cam element and a [data-step="k"] .cam rule, '
                     'concept-viz 4.8)' % (sid, ', '.join(cams)))
    if 'focus-shift' in mo and not hl_moves(frag):
        probs.append('%s: motion focus-shift but data-hl lands on fewer than two steps' % sid)
    if concept and not moving:
        probs.append('%s: %s is a concept scene; give it a motion prescription other than focus-shift (concept-viz 6절)'
                     % (sid, m.group(0).strip()))
    moves = bool(moving) and (not parts or has_motion(frag)) and (not cams or has_camera(frag))
    return probs, moves if concept else None


SCREEN_WORDS = ['보듯', '보시면', '여기 보', '왼쪽', '오른쪽', '위쪽', '아래에', '화면에', '빨간', '파란', '그림은', '표는']


ABBR = r'(?<![A-Za-z0-9])[A-Z][A-Za-z0-9]*[A-Z0-9](?:[A-Za-z0-9+]|-(?=[A-Za-z0-9]))*'


def speakable(text, glossary):
    """Text the TTS gets: tags removed, glossary readings in place of the written terms (longest first).
    The one definition: the packager and the settings page call it too (server/peripato)."""
    t = re.sub(r'<[^>]+>', '', text)
    for k in sorted(glossary, key=len, reverse=True):
        if re.match(r'^[\w.+-]+$', k, re.A):
            t = re.sub(r'(?<![A-Za-z0-9])' + re.escape(k) + r'(?![A-Za-z0-9])', glossary[k], t)
        else:
            t = t.replace(k, glossary[k])
    return re.sub(r'\s+', ' ', t).strip()


READ = set('.,?!:;%·…~()[]"\'“”‘’–—-_')      # signs the voices pause at, skip or say


def unread(say):
    """Signs in the spoken text without a reading ("σ", "≤"): a voice makes something up for them, each time something
    else, and the glossary has to say how they are read. Lint lists them, the packager refuses them."""
    return sorted({c for c in say if not (c.isspace() or c.isascii() and c.isalnum() or '가' <= c <= '힣' or
                                          'ㄱ' <= c <= 'ㅣ' or c in READ)})


def cue_pos(say, word, glossary):
    """Where a cue_at word starts in the spoken text of its line, as a fraction 0-1 of the line.
    None when it is not there: the packager then puts the cue at the line start, and lint reports it."""
    pos = cue_chars(say, [{'word': word}], glossary)[0]
    return pos / max(1, len(say)) if pos is not None else None


class CueAtError(ValueError):
    """A cue_at that does not say which step it opens: lint lists it, the packager refuses the script."""


def cue_ats(ln, where='line'):
    """A line's cues inside it, in spoken order: "cue_at" is one {word, step} or a list of them (concept-viz 6.2:
    a moment in the middle of a sentence opens a step at its word, not a --d of seconds).
    CueAtError naming `where` (scene and line) when one is not an object or has no step number."""
    c = ln.get('cue_at')
    cas = [] if c is None else list(c) if isinstance(c, list) else [c]     # {} or "" is a mistake, not "none"
    for x in cas:
        if not isinstance(x, dict):
            raise CueAtError('%s: cue_at is not an object {word, step}: %r' % (where, x))
        if 'step' not in x:
            raise CueAtError('%s: cue_at has no step (keys: %s)' % (where, sorted(x)))
        st = x['step']
        if isinstance(st, bool) or not (isinstance(st, int) or isinstance(st, str) and st.strip().isdigit()):
            raise CueAtError('%s: cue_at step %r is not a step number' % (where, st))
    return cas


def cue_chars(say, cues, glossary):
    """Character index in the spoken text where each cue's word starts, searched in order: a word that comes
    twice in the line is found after the cue before it, and "nth": n (from 1) takes its n-th appearance from that
    point. None for a word that is not there (after that point) or an nth that is not a whole number from 1."""
    out, start = [], 0
    for c in cues:
        w = speakable(str(c.get('word', '')), glossary)
        n = c.get('nth', 1)
        pos = -1
        if w and isinstance(n, int) and not isinstance(n, bool) and n >= 1:
            pos = start - len(w)
            for _ in range(n):
                pos = say.find(w, pos + len(w))
                if pos < 0:
                    break
        out.append(pos if pos >= 0 else None)
        if pos >= 0:
            start = pos + len(w)
    return out


TAKEAWAY_SHOW = 4.0    # seconds before the end of a page that its one-line takeaway card is on screen at least
TAKEAWAY_CLEAR = 3.5   # ... but the finished picture (last step) is first seen this long without the dimming card
TAKEAWAY_MIN = 3.0     # ... and the card is never cut below this: when both do not fit, lint warns


def takeaway_start(t0, t1, lines, cues):
    """When a page's takeaway card shows (recall-aids 1절): from the start of the last spoken line, at least
    TAKEAWAY_SHOW s before the page end, but not before TAKEAWAY_CLEAR s after the page's last step cue (step > 0),
    so the finished picture is seen undimmed first. That hold gives way to keep the card TAKEAWAY_MIN s on screen
    (a page whose last step comes too late is a lint warning, not a lost card). Never outside the page.
    lines/cues: the page's entries of lesson.json ({who, t0, ...}, {t, step})."""
    spoken = [ln for ln in lines if ln['who'] != 'pause']
    start = spoken[-1]['t0'] if spoken else t1
    steps = [c['t'] for c in cues or [] if int(c['step']) > 0]
    floor = min(max(steps) + TAKEAWAY_CLEAR, t1 - TAKEAWAY_MIN) if steps else t0
    return round(min(t1, max(t0, min(start, t1 - TAKEAWAY_SHOW), floor)), 3)


def takeaway_problems(d):
    """Pages of a packaged episode (build/lesson.json) whose finished picture is seen undimmed less than
    TAKEAWAY_CLEAR s before the takeaway card (the card kept its TAKEAWAY_MIN s). Uses the takeaways of script.json
    and the packaged times."""
    f = d / 'build' / 'lesson.json'
    if not f.exists():
        return []
    out = []
    for sc in json.loads(f.read_text(encoding='utf-8')).get('scenes', []):
        sp = d / 'scenes' / sc['id'] / 'script.json'
        if not sp.exists() or not str(json.loads(sp.read_text(encoding='utf-8')).get('takeaway', '')).strip():
            continue
        steps = [c['t'] for c in sc.get('cues', []) if int(c['step']) > 0]
        if not steps:
            continue
        t, last = takeaway_start(sc['t0'], sc['t1'], sc.get('lines', []), sc['cues']), max(steps)
        if t - last < TAKEAWAY_CLEAR - 1e-6:
            out.append('%s: the finished picture is seen only %.1fs before the takeaway card dims it (last step cue '
                       'at %.1fs into the page, card %.1fs, page ends at %.1fs; want %gs): move the last cue earlier '
                       'or end the page with a short line'
                       % (sc['id'], max(0.0, t - last), last - sc['t0'], sc['t1'] - t, sc['t1'] - sc['t0'],
                          TAKEAWAY_CLEAR))
    return out


def quiz_ok(q):
    """A quiz is {q, choices:[2-4 strings], answer:index, why}. Returns a list of problems (empty = fine)."""
    probs = []
    if not isinstance(q, dict):
        return ['quiz is not an object']
    if not str(q.get('q', '')).strip():
        probs.append('quiz.q is empty')
    ch = q.get('choices')
    if not isinstance(ch, list) or not 2 <= len(ch) <= 4 or not all(isinstance(c, str) and c.strip() for c in ch):
        probs.append('quiz.choices must be 2-4 non-empty strings')
    elif not isinstance(q.get('answer'), int) or not 0 <= q['answer'] < len(ch):
        probs.append('quiz.answer must be an index into choices')
    if not str(q.get('why', '')).strip():
        probs.append('quiz.why is empty')
    return probs


def lint(d):
    d, outline = load(d)
    gl = {}
    if (d / 'glossary.json').exists():
        gl = json.loads((d / 'glossary.json').read_text(encoding='utf-8'))
    probs, warns, chars = [], [], {'peri': 0, 'pato': 0}
    strict = motion_strict(d)
    n_tk = n_quiz = 0
    answers = []
    for sd in scene_dirs(d):
        sp, hp = sd / 'script.json', sd / 'scene.html'
        if not sp.exists():
            probs.append('%s: no script.json' % sd.name); continue
        sc = json.loads(sp.read_text(encoding='utf-8'))
        frag = hp.read_text(encoding='utf-8') if hp.exists() else ''
        have = set(steps_of(frag))
        used = set()
        last = 0
        for i, ln in enumerate(sc.get('lines', [])):
            who, text = ln.get('who'), ln.get('text', '')
            if who not in ('peri', 'pato', 'pause'):
                probs.append('%s line %d: who=%r' % (sd.name, i, who))
            if who in chars:
                chars[who] += len(text)
            if 'cue' in ln:
                used.add(int(ln['cue']))
                if int(ln['cue']) < last:
                    probs.append('%s line %d: cue %s goes back from step %d (steps go up line by line)'
                                 % (sd.name, i, ln['cue'], last))
                last = int(ln['cue'])
            try:
                cas = cue_ats(ln, '%s line %d' % (sd.name, i))
            except CueAtError as e:
                probs.append(str(e)); cas = []
            for c, pos in zip(cas, cue_chars(text if who == 'pause' else speakable(text, gl), cas, gl)):
                used.add(int(c['step']))
                if int(c['step']) <= last:
                    probs.append('%s line %d: cue_at step %s is not after step %d (steps go up through the line)'
                                 % (sd.name, i, c['step'], last))
                last = max(last, int(c['step']))
                extra = sorted(set(c) - {'word', 'step', 'nth'})
                if extra:
                    probs.append('%s line %d: cue_at has unknown keys %s (word, step, nth)' % (sd.name, i, extra))
                if pos is None:
                    probs.append('%s line %d: cue_at word %r is not in the spoken line (glossary readings applied%s%s); '
                                 'its cue would fall at the line start'
                                 % (sd.name, i, c.get('word'), ', after the cue_at before it' if len(cas) > 1 else '',
                                    ', nth %r' % c['nth'] if 'nth' in c else ''))
            for w in SCREEN_WORDS:
                if w in text:
                    probs.append('%s line %d: screen word %r' % (sd.name, i, w))
            abbr = set(re.findall(ABBR, text))
            for ab in abbr:
                if ab not in gl:
                    probs.append('%s line %d: %r not in glossary.json' % (sd.name, i, ab))
            # English terms are written as English (dialogue-script 2.1); each needs a reading for the TTS
            for w in sorted(set(re.findall(r'[A-Za-z][A-Za-z-]*[A-Za-z]', re.sub(ABBR, ' ', speakable(text, gl))))):
                probs.append('%s line %d: English word %r has no reading in glossary.json' % (sd.name, i, w))
            if who != 'pause':
                for c in unread(speakable(text, gl)):       # the packager refuses exactly these
                    probs.append('%s line %d: the sign %r has no reading in glossary.json' % (sd.name, i, c))
            if who == 'pause' and 'sec' not in ln:
                probs.append('%s line %d: pause without sec' % (sd.name, i))
        tk = str(sc.get('takeaway', '')).strip()
        if 'takeaway' in sc and not tk:
            probs.append('%s: takeaway is empty' % sd.name)
        if len(tk) > 70:
            probs.append('%s: takeaway is %d chars (keep it to one short line, <= 70)' % (sd.name, len(tk)))
        if tk:
            n_tk += 1
        if sc.get('quiz'):
            n_quiz += 1
            q = sc['quiz']
            bad = quiz_ok(q)        # the packager refuses exactly these
            if bad:
                probs.append('%s: %s' % (sd.name, '; '.join(bad)))
            else:
                answers.append(q['answer'])
                if max(len(c) for c in q['choices']) > 60:
                    probs.append('%s: a quiz choice is over 60 chars (choices are tapped on a phone)' % sd.name)
        # scene-only keyframes share one document with every other scene: name them after the scene (concept-viz 4.7)
        for kf in re.findall(r'@keyframes\s+([\w-]+)', frag):
            if not kf.startswith(sd.name + '-'):
                probs.append('%s: @keyframes %s must start with %r' % (sd.name, kf, sd.name + '-'))
        # ids (clipPath, marker, gradient, ...) share one document with every other scene too (concept-viz 6.2)
        for x in sorted(set(re.findall(r'\sid="([^"]+)"', frag))):
            if not x.startswith(sd.name + '-'):
                (probs if strict else warns).append('%s: id %r must start with %r' % (sd.name, x, sd.name + '-'))
        # a moment in the middle of a sentence is a cue_at on its word, not seconds counted from the step (6.2)
        late = late_delays(frag)
        if late:
            warns.append('%s: --d over %gs (%s): put that moment on its word with cue_at' %
                         (sd.name, LATE_D, ', '.join('%gs' % x for x in late[:6]) + (' …' if len(late) > 6 else '')))
        if re.search(r'<script\b', frag, re.I):
            probs.append('%s: scene.html has a <script> (the player does not run it)' % sd.name)
        miss = sorted(k for k in have - used - {0})
        if miss:
            probs.append('%s: steps %s in scene.html but no line cues them' % (sd.name, miss))
        extra = sorted(used - have)
        if extra:
            probs.append('%s: cues %s have nothing in scene.html' % (sd.name, extra))
    warns.extend(takeaway_problems(d))
    if outline.get('scenes'):
        n_con = n_mov = 0
        for sc in outline['scenes']:
            sid = str(sc.get('id', '?'))
            hp = d / 'scenes' / sid / 'scene.html'
            mp, moves = motion_problems(sid, sc, hp.read_text(encoding='utf-8') if hp.exists() else '')
            (probs if strict else warns).extend(mp)
            if moves is not None:
                n_con += 1
                n_mov += moves
    tot = sum(chars.values()) or 1
    ratio = chars['pato'] / tot
    print('pato ratio %.0f%% (target 20-25%%)' % (ratio * 100))
    n_sc = len(scene_dirs(d))
    print('takeaway on %d/%d pages, quiz on %d pages (target: takeaway only where something must be remembered, a quiz every 3-4 pages)' % (n_tk, n_sc, n_quiz))
    if n_tk >= n_sc - 1 and n_sc > 4:
        probs.append('takeaway on almost every page: keep it for pages with something that must be remembered')
    if len(answers) >= 3 and len(set(answers)) == 1:
        probs.append('every quiz has the same answer position (%d): vary it' % (answers[0] + 1))
    if outline.get('scenes'):
        print('motion on %d/%d concept scenes%s (concept-viz 6절)'
              % (n_mov, n_con, '' if strict else '; packaged before %s: motion rules are warnings' % MOTION_RULES_FROM))
    print('\n'.join(probs) if probs else 'LINT CLEAN')
    for w in warns:
        print('warn ' + w)


if __name__ == '__main__':
    a = sys.argv[1:]
    if len(a) < 2:
        sys.exit(__doc__)
    cmd, d = a[0], a[1]
    if d.startswith('-'):
        sys.exit(__doc__)
    if cmd == 'init':
        typ = a[a.index('--type') + 1] if '--type' in a else 'paper-review'
        th = a[a.index('--theme') + 1] if '--theme' in a else None
        ti = a[a.index('--title') + 1] if '--title' in a else None
        ep = a[a.index('--episode') + 1] if '--episode' in a else '01'
        init(d, typ, th, ti, ep)
    elif cmd == 'publish':
        publish(d)
    elif cmd == 'deck':
        print(deck(d))
    elif cmd == 'check':
        sys.exit(0 if check(d) else 1)
    elif cmd in ('shots', 'strip'):
        try:
            rest, at = scenes_and_at(a[2:])
        except ValueError as e:
            sys.exit('%s: %s' % (cmd, e))
        if cmd == 'shots':
            shots(d, rest, at)
        elif not rest:
            sys.exit('strip: name the scenes, e.g. strip <dir> s03 s07 (one or two representative scenes)')
        else:
            try:
                strip(d, rest, at)
            except ValueError as e:
                sys.exit('strip: %s' % e)
    elif cmd == 'lint':
        lint(d)
    else:
        sys.exit(__doc__)
