"""Where words are heard in a line's audio (research/13 7.2 단어 시각, SPEC 5.4).

The packager knows the text of every line and synthesises each line alone, so a cue inside a line (cue_at) only
needs the time of one word inside one short WAV. The Murmur STT service returns text only (no word times, checked
2026-12-16), so this runs the same recogniser, faster-whisper large-v3-turbo, here with word_timestamps=True and
maps the script's characters onto the recognised words (difflib on letters only).

- Only cached model files are used (local_files_only): nothing is downloaded. faster-whisper is a server dependency
  (the deployed copy has it too); no faster-whisper or no cached model: None, and the packager places the cue by the
  word's character share of the line as before. The model is loaded once per packaging run and let go after it.
- Results are cached beside the line's WAV as <hash>.words.json (same life as the WAV: pruned with it).
- Device: the CPU (int8, about 6-12 s a 10-25 s line on bear's 8 cores), so the shared GPUs stay with the TTS engines
  and other people's jobs. PERIPATO_ALIGN_DEVICE=cuda:N for one GPU (float16, about a second a line), or auto for the
  GPU with the most free memory when it has 3 GB free (else the CPU).
"""
import difflib, json, os, pathlib, sys

MODEL = os.environ.get('PERIPATO_ALIGN_MODEL', 'large-v3-turbo')
MIN_MATCH = 0.6          # share of the script's letters found in the recognised text; below it the line is not used
_model = None


def _letters(s):
    """Letters and digits only, with each one's index in s: what is compared between script and recognised text."""
    keep = [(i, ch) for i, ch in enumerate(s.lower()) if ch.isalnum()]
    return ''.join(ch for _, ch in keep), [i for i, _ in keep]


def device():
    """PERIPATO_ALIGN_DEVICE (cpu, cuda:N), the CPU when it is not set, and with auto the GPU with the most free
    memory when it has 3 GB free, else the CPU."""
    dev = os.environ.get('PERIPATO_ALIGN_DEVICE') or 'cpu'
    if dev != 'auto':
        return dev
    try:
        import subprocess
        free = subprocess.run(['nvidia-smi', '--query-gpu=memory.free', '--format=csv,noheader,nounits'],
                              capture_output=True, text=True, timeout=10).stdout.split()
        mib, idx = max((int(x), i) for i, x in enumerate(free))
        return 'cuda:%d' % idx if mib >= 3000 else 'cpu'
    except Exception:
        return 'cpu'


def load():
    """The recogniser, once per process; None when it cannot be had without a download."""
    global _model
    if _model is None:
        try:
            from faster_whisper import WhisperModel
            dev = device()
            kind, _, idx = dev.partition(':')
            _model = WhisperModel(MODEL, device=kind, device_index=int(idx or 0),
                                  compute_type='int8' if kind == 'cpu' else 'float16',
                                  cpu_threads=min(8, os.cpu_count() or 4), local_files_only=True)
        except Exception as e:          # not installed, model not cached, no such device
            print('align: no word times (%s: %s); cue_at falls back to character position' % (type(e).__name__, e),
                  file=sys.stderr)
            _model = False
    return _model or None


def pcm16k(wav):
    """16 kHz mono float32 samples of a WAV, decoded by ffmpeg (the av build faster-whisper would use does not open
    files in this environment)."""
    import subprocess
    import imageio_ffmpeg
    import numpy as np
    raw = subprocess.run([imageio_ffmpeg.get_ffmpeg_exe(), '-loglevel', 'error', '-i', str(wav), '-ac', '1', '-ar', '16000',
                          '-f', 's16le', '-'], capture_output=True, check=True).stdout
    return np.frombuffer(raw, dtype=np.int16).astype(np.float32) / 32768


def match(say, words):
    """Share of the script's letters that the recognised words contain, in order (0-1)."""
    sa, _ = _letters(say)
    heard = _letters(''.join(w['w'] for w in words or []))[0]
    if not sa or not heard:
        return 0.0
    return sum(b.size for b in difflib.SequenceMatcher(None, sa, heard, autojunk=False).get_matching_blocks()) / len(sa)


def recognise(wav, say):
    """[{w, s, e}] words heard in wav (seconds from its start). First without a prompt: given the script as the
    prompt, Whisper sometimes takes the start of the line as already said and returns only its end. When that
    pass matches the script poorly, once more with the script as the prompt (helps spell terms); the better wins."""
    m = load()
    if m is None:
        return None
    pcm, best = pcm16k(wav), None
    for prompt in (None, say):
        segs, _ = m.transcribe(pcm, language='ko', word_timestamps=True, initial_prompt=prompt,
                               vad_filter=False, condition_on_previous_text=False, beam_size=5)
        words = [{'w': w.word, 's': round(w.start, 3), 'e': round(w.end, 3)} for sg in segs for w in (sg.words or [])]
        if best is None or match(say, words) > match(say, best):
            best = words
        if match(say, best) >= 0.9:
            break
    return best


def words_for(wav, say):
    """Word times of one line, cached as <wav stem>.words.json beside it. None when they cannot be had."""
    wav = pathlib.Path(wav)
    f = wav.with_name(wav.stem + '.words.json')
    if f.exists():
        got = json.loads(f.read_text(encoding='utf-8'))
        if got.get('say') == say:
            return got['words']
    words = recognise(wav, say)
    if words is None:
        return None
    f.write_text(json.dumps({'say': say, 'model': MODEL, 'words': words}, ensure_ascii=False), encoding='utf-8')
    return words


def words_for_lines(lines, used=None):
    """{(who, say): words} for [(who, say, wav)]; lines without word times are left out. `used` collects the cache
    file names to keep (the packager prunes the rest). The recogniser is let go at the end: the web app's voice change
    runs the packager inside the server process, and the model (about 2 GB) must not stay there."""
    global _model
    out = {}
    try:
        for who, say, wav in lines:
            if (who, say) in out or not pathlib.Path(wav).exists():
                continue
            w = words_for(wav, say)
            if w is not None:
                out[(who, say)] = w
                if used is not None:
                    used.add(pathlib.Path(wav).stem + '.words.json')
    finally:
        _model = None
    return out


def time_at(words, say, pos):
    """Seconds into the line where the character say[pos] is heard: the start of the recognised word that holds the
    matching letter (a share of the word's length when it is inside the word). Letters the recogniser heard
    differently (numbers read out, a misheard term) are placed between the nearest matched letters on each side; at
    the start of the line the first heard letter stands in for the letter before.
    None when pos is missing or negative (str.find found nothing) or when the line's recognised text matches too little
    of the script to trust."""
    if not words or pos is None or pos < 0:
        return None
    sa, sa_ix = _letters(say)
    heard, owner = '', []                       # recognised letters and, for each, (word index, index in word)
    for wi, w in enumerate(words):
        lw, _ = _letters(w['w'])
        heard += lw
        owner += [(wi, k, len(lw)) for k in range(len(lw))]
    if not sa or not heard:
        return None
    i = next((k for k, ix in enumerate(sa_ix) if ix >= pos), len(sa) - 1)
    blocks = [b for b in difflib.SequenceMatcher(None, sa, heard, autojunk=False).get_matching_blocks() if b.size]
    if sum(b.size for b in blocks) < MIN_MATCH * len(sa):
        return None

    def at(j):                                  # time of recognised letter j
        wi, k, n = owner[j]
        w = words[wi]
        return w['s'] + (w['e'] - w['s']) * k / max(1, n)

    for b in blocks:
        if b.a <= i < b.a + b.size:
            return at(b.b + i - b.a)
    before = [b for b in blocks if b.a + b.size <= i]
    after = [b for b in blocks if b.a > i]
    if before and after:                        # between two matched runs: interpolate on the script's letters
        p, q = before[-1], after[0]
        a0, t0 = p.a + p.size - 1, at(p.b + p.size - 1)
        a1, t1 = q.a, at(q.b)
        return t0 + (t1 - t0) * (i - a0) / max(1, a1 - a0)
    if after and after[0].b > 0 and after[0].a > 0:
        # before the first matched run, with letters heard before it too (the line's first word heard differently,
        # 이천십육년 as 2016년): the line start, its first heard letter, is the neighbour before; spread between them
        q = after[0]
        t0, t1 = at(0), at(q.b)
        return t0 + (t1 - t0) * i / q.a
    b = before[-1] if before else after[0]
    return at(min(len(owner) - 1, b.b + b.size - 1) if before else b.b)


if __name__ == '__main__':      # look at one line: python -m peripato.align <wav> "<spoken text>" [word]
    ws = words_for(sys.argv[1], sys.argv[2])
    print(json.dumps(ws, ensure_ascii=False))
    if len(sys.argv) > 3:
        print(time_at(ws, sys.argv[2], sys.argv[2].find(sys.argv[3])))
