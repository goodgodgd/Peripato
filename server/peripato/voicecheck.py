"""Did the voice say the line? The check every newly made line passes before a lesson goes up (SPEC 5.3).

The packager (package.py) calls check_lines(): a line that fails is spoken again with other seeds (SEEDS), a take that
passes replaces it, and a line no take passes stops the packaging before anything is published.

Two things are measured on a line's WAV:

- cuts(): the sound itself. Speech that is still loud when the audio stops, at the end of the line or in front of a
  digital silence inside it, was cut (an engine ran out of room, or stopped early). Recognisers do not notice this:
  they fill in the ending they expect.
- compare(): two speech recognisers write down what they hear and each text is held against the spoken text (say, the
  text after the glossary). Only what both miss at the same place counts, because each alone mishears a few lines in a
  hundred: words left out, words added or said again, another number (or unit) than the script's, and a word that
  sounds different from the script's.

The recognisers are the Murmur STT services (HTTP, only called): EARS below. Different spellings of the same sound are
taken out first (reading()): digits and number words, letters and their Korean names, units, homophones.
One syllable left out of a word, and a wrong reading that sounds close to the right one, are not found. Next to
several Latin words in a row a word left out can go unnoticed: how long they are when said is an estimate (syllables()).
Where a recogniser writes a term in Latin letters only its length is held against the script, not which term it is.

Two files:
- build/tts/<key>.check.json, beside the line's WAV and as long-lived: {sha: the WAV it is about, heard: {ear: text},
  tried: [seeds]}. The packager writes an empty one before it makes a WAV, so a WAV without one is older than this
  check and is left alone (owner's decision 2026-12-23: finished lessons stay as they are). The verdict is worked out
  from it each time and not stored.
- voice_takes.json in the episode folder: {key: {who, say, seed?, ok?}}. seed: the take that passed, so the line sounds
  the same after build/tts/ is deleted. ok: the sha of a sound a person listened to and accepted.
"""
import concurrent.futures as cf, difflib, hashlib, http.client, itertools, json, os, pathlib, re, time, urllib.error
import urllib.request, uuid, wave

import numpy as np

EARS = {'whisper': os.environ.get('PERIPATO_EAR_WHISPER') or 'http://127.0.0.1:8701',
        'cohere': os.environ.get('PERIPATO_EAR_COHERE') or 'http://127.0.0.1:8702'}

# ---- the sound -------------------------------------------------------------------------------------------------
LOUD = 0.1          # -20 dB: the last 20 ms before the stop, against the whole line's level (as ttsbase.ends_abruptly)
HUSH, HUSH_S = 8 / 32768, 0.04      # a digital silence inside a line: under -72 dBFS for 40 ms; room tone is louder


def cuts(x, sr):
    """Seconds into the line where speech is cut off: loud until it stops, instead of fading out first.
    A stop in front of trailing silence only is not one: VoxCPM2 ends sharp final syllables like that (66 of 720 good
    lines), a cut in the middle of a line is followed by the rest of it."""
    x = np.asarray(x, dtype=np.float32).reshape(-1)
    level = float(np.sqrt(np.mean(x * x))) if x.size else 0.0
    if level < 1e-6:
        return []
    n = max(1, int(0.02 * sr))
    quiet = np.abs(x) <= HUSH
    edge = np.diff(np.r_[0, quiet.astype(np.int8), 0])
    stops = [i for i, j in zip(np.flatnonzero(edge == 1), np.flatnonzero(edge == -1))
             if j - i >= HUSH_S * sr and i and (np.abs(x[j:]) > 300 / 32768).any()] + [len(x)]
    return [round(i / sr, 2) for i in stops if float(np.sqrt(np.mean(x[max(0, i - n):i] ** 2))) > LOUD * level]


# ---- one spelling for one sound ----------------------------------------------------------------------------------
SINO = '영일이삼사오육칠팔구'
ONES = (('', ''), ('하나', '한'), ('둘', '두'), ('셋', '세'), ('넷', '네'), ('다섯', '다섯'), ('여섯', '여섯'),
        ('일곱', '일곱'), ('여덟', '여덟'), ('아홉', '아홉'))
TENS = ('', '열', '스물', '서른', '마흔', '쉰', '예순', '일흔', '여든', '아흔')
ENGLISH = '제로 원 투 쓰리 포 파이브 식스 세븐 에이트 나인 텐'.split()
ENGLISH_TENS = '텐 트웬티 써티 포티 피프티 식스티 세븐티 에이티 나인티'.split()
LETTERS = dict(zip('abcdefghijklmnopqrstuvwxyz', '에이 비 씨 디 이 에프 지 에이치 아이 제이 케이 엘 엠 엔 오 피 큐 알 에스 티 '
                                                '유 브이 더블유 엑스 와이 제트'.split()))
GREEK = dict(zip('αβγδεζηθκλμνξπρστφχψω', '알파 베타 감마 델타 엡실론 제타 에타 세타 카파 람다 뮤 뉴 크사이 파이 로 시그마 타우 파이 카이 '
                                          '프사이 오메가'.split()))
UNITS = {'cm': '센티미터', 'mm': '밀리미터', 'km': '킬로미터', 'm': '미터', 'kg': '킬로그램', 'g': '그램', 'ms': '밀리초', 's': '초',
         'hz': '헤르츠', 'khz': '킬로헤르츠', 'mhz': '메가헤르츠', 'ghz': '기가헤르츠', 'kb': '킬로바이트', 'mb': '메가바이트',
         'gb': '기가바이트', 'tb': '테라바이트', 'x': '배'}
SHORT = re.compile('(?<=센티|밀리|킬로|메가|기가|테라)(미터|그램|바이트)$')      # cm is also said 센티, GB 기가
SIGNS = {'%': '퍼센트', '+': '플러스', '&': '앤드', '±': '플러스마이너스', '×': '곱하기', '÷': '나누기', '=': '는', '_': '', '°': '도', '√': '루트'}


def sino(n):
    """1234 -> 천이백삼십사"""
    if n == 0:
        return '영'
    out = ''
    for unit, name in ((10 ** 12, '조'), (10 ** 8, '억'), (10 ** 4, '만'), (1, '')):
        q, n = divmod(n, unit)
        part = ''
        for v, m in ((1000, '천'), (100, '백'), (10, '십'), (1, '')):
            d, q = divmod(q, v)
            part += ('' if d == 1 and v > 1 else SINO[d] if d else '') + (m if d else '')
        out += ('' if part == '일' and name == '만' else part) + name if part else ''
    return out


def number_readings(num):
    """Ways a written number is said, the usual one first: 12 -> 십이, 열둘, 열두, 일이, ..."""
    whole, _, frac = num.partition('.')
    n = int(whole)
    each = ''.join(SINO[int(c)] for c in whole)
    if len(whole) > 16:
        return [each]
    if frac:
        tail = ''.join('점' if c == '.' else SINO[int(c)] for c in '.' + frac)
        return [sino(n) + tail, '공' + tail] if n == 0 else [sino(n) + tail]
    out = [sino(n)]
    if whole[0] == '1' and len(whole) > 1:
        out.append('일' + sino(n))
    if 0 < n < 100:
        out += [TENS[n // 10] + w for w in ONES[n % 10]] + (['스무'] if n == 20 else [])
    if n <= 10:
        out.append(ENGLISH[n])
    elif n < 1000 and n % 10 == 0 and n % 100:
        out.append((ENGLISH[n // 100] if n > 99 else '') + ENGLISH_TENS[n % 100 // 10 - 1])     # 360: 쓰리 식스티
    out += [each, each.replace('영', '공')]
    return list(dict.fromkeys(out))


SOUNDS = re.compile(r'[aeiouy]+|tch|[scptg]h|ck|ng|([^aeiouy])\1|.')        # the letters of a Latin word that make one sound


def syllables(word):
    """About how many syllables a Latin word has in Korean: transformer 5 (트랜스포머), backbone 2.5 (백본). A half where
    the letters do not tell (bit: 빗, 비트; data: 다타, 데이터). Of the 354 English words in the glossaries of the lessons up to
    2026-12-23 that are not spelled out, 8 are 2 or more off."""
    word = re.sub('(?<=[srltc])ion', 'on', re.sub('(?<=[aeiourlmnw])e$', '', word))
    s, n = [m[0] for m in SOUNDS.finditer(word)] + ['', ''], 0
    for k, x in enumerate(s[:-2]):
        vowel_before, vowel_after = k > 0 and s[k - 1][0] in 'aeiouy', s[k + 1][:1] in tuple('aeiouy')
        if x[0] in 'aeiouy':
            n += 1.5 if len(x) > 1 or x in 'ai' and len(s[k + 1]) == 1 and s[k + 2][:1] in tuple('aeiouy') else 1
        elif not vowel_after and not (vowel_before and x in ENDS):
            n += 0.5 if vowel_before and x in STOPS else 1
    return max(n, 1)


ENDS = 'r l m n ng w h ll mm nn rr gh'.split()         # after a vowel they close its syllable, or are not heard
STOPS = 'p t k b d g c ck tt pp'.split()                # after a vowel they close its syllable or open one of their own

TOKEN = re.compile(r'\d+(?:\.\d+)*|[a-z]+|[가-힣]|[α-ω]|[%s]' % re.escape(''.join(SIGNS)))


ENDED = ('([이입인일임은을과의에도만씩뿐쯤로째]|으로|보다|부터|까지|마다|짜리|처럼|정도|하고|밖에|같이|끼리|조차|한테|중에|가운데|모두)'
         '[가-힣]*')        # what is written onto 둘, 다섯, 열 as a number: 셋입니다, 다섯을 (not 넷블래드, 둘러싼, 열립니다)
COUNTED = re.compile('(첫|(열|스물|스무|서른|마흔|쉰)(한|두|세|네|다섯|여섯|일곱|여덟|아홉)?|한|두|세|네|다섯|여섯|일곱|여덟|아홉|두세|서너|'
                     '수?[십백천만]|[삼사오육칠팔구])'
                     '((번|개|편|가지|명|배|줄|장|대|단계|시간|달|살|곳|층|쪽|점|칸|사람|걸음|군데)[가-힣]*)?'     # 두, 세번째, 수백 번
                     '|첫째[가-힣]*|(둘|셋|넷|수[십백천만])[가-힣]{0,2}'                                         # 첫째는, 둘로
                     '|(열|스물|서른|마흔|쉰)?(하나[가-힣]*|(둘|셋|넷|다섯|여섯|일곱|여덟|아홉)(%s)?)|(열|스물|서른|마흔|쉰)%s'
                     % (ENDED, ENDED))              # 하나였습니다, 셋입니다, 열둘, 다섯째로, 열을

MEASURES = '|'.join([*UNITS.values(), '리터', '퍼센트'])
SINO_NUMBER = re.compile('(?!만일)(?=[%s]*[십백천만억])[%s십백천만억]{2,}((%s|번|개|편|명|줄|장|년|분)[가-힣]{0,3})?'
                         % (SINO, SINO, MEASURES))                              # 이백, 육십미터, 이십퍼센트의
MEASURE = re.compile('(?!초|배)(%s)[가-힣]{0,3}' % MEASURES)        # the word after a number: 육십 미터를 (not 초기, 배운)
NUMERALS = set(SINO + '십백천만억공점')


DIGITS, HANGUL = 2, 1       # how a number is written


def parts(text):
    """The text as [(readings, DIGITS | HANGUL | 0, is Latin)], most likely reading first. A number takes the word it is
    written with (63미터, 4편은, 두 번째) along as number: the wrong unit changes the meaning as much as the wrong value."""
    t = re.sub('(?<=[a-z][a-z])(?=[A-Z])', '|', text)       # StreamVGGT: a word and letters
    t = re.sub(r'(?<!\S)[-−](?=\d)', '마이너스', t)
    t = re.sub(r'(?<=\d),(?=\d{3})', '', t.lower().replace('ς', 'σ').replace('µ', 'μ'))
    t = re.sub(r'(?<=\d)\s+(?=(?:%s)(?![a-z]))' % '|'.join(UNITS), '', t)       # 10 kg = 10kg
    out, num = [], 0
    for word in t.split():
        toks = TOKEN.findall(word)
        said = ''.join(toks)
        num = (DIGITS if re.search(r'\d', word) else
               HANGUL if COUNTED.fullmatch(said) or SINO_NUMBER.fullmatch(said) or num and MEASURE.fullmatch(said) else 0)
        for k, tok in enumerate(toks):
            if tok[0].isdigit():
                bare = [''] if tok == '1' and toks[k + 1:k + 2] and toks[k + 1] in '십백천만' else []
                out.append((number_readings(tok) + bare, num, False))      # 1만, 1천: also said without the one
            elif tok.isascii() and tok.isalpha():
                spelled = [''.join(LETTERS[c] for c in tok)] if len(tok) < 7 or not re.search('[aeiou]', tok) else []
                unit = [UNITS[tok], SHORT.sub('', UNITS[tok])] if k and toks[k - 1][0].isdigit() and tok in UNITS else []
                out.append((unit + [tok] + spelled, num if unit else 0, True))
            else:
                out.append(([GREEK.get(tok) or SIGNS.get(tok, tok)], num, False))
    return out


# the sound of a syllable: vowels and final consonants said alike, and a final that moves over to a vowel after it
VOWEL = {1: 5, 3: 7, 10: 15, 11: 15, 14: 4, 19: 5}          # ㅐ=ㅔ, ㅒ=ㅖ, ㅙ=ㅚ=ㅞ, ㅝ=ㅓ, ㅢ=ㅔ (the particle 의)
FINAL = {2: 1, 3: 1, 24: 1, 9: 1, 5: 4, 6: 4, 11: 8, 12: 8, 13: 8, 15: 8, 10: 16, 14: 17, 18: 17, 26: 17,
         19: 7, 20: 7, 22: 7, 23: 7, 25: 7, 27: 0}
CARRY = {1: (0, 0), 2: (0, 1), 3: (1, 9), 4: (0, 2), 5: (4, 12), 6: (0, 2), 7: (0, 3), 8: (0, 5), 9: (8, 0), 10: (8, 6),
         11: (8, 7), 12: (8, 9), 13: (8, 16), 14: (8, 17), 15: (0, 5), 16: (0, 6), 17: (0, 7), 18: (17, 9), 19: (0, 9),
         20: (0, 10), 22: (0, 12), 23: (0, 14), 24: (0, 15), 25: (0, 16), 26: (0, 17), 27: (0, 11)}   # final -> (left, next initial)


def sound(s):
    """Same length as s, with homophones made equal: 맡는 = 맞는, 의 = 에, 합의 = 하비."""
    syl = [[k // 588, k % 588 // 28, k % 28] if 0 <= (k := ord(c) - 0xAC00) < 11172 else c for c in s]
    for x, y in zip(syl, syl[1:]):
        if isinstance(x, list) and isinstance(y, list) and y[0] == 11 and x[2] in CARRY:
            x[2], y[0] = CARRY[x[2]]
        elif isinstance(x, list) and isinstance(y, list) and y[0] in PLAIN and FINAL.get(x[2], x[2]) == 7:
            x[2] = 0        # 셋뿐 = 세 뿐
    for x in syl:
        if isinstance(x, list) and x[1] == 7 and x[0] != 11:        # 한계 = 한 개
            x[1] = 5
    return ''.join(x if isinstance(x, str) else chr(0xAC00 + x[0] * 588 + VOWEL.get(x[1], x[1]) * 28 + FINAL.get(x[2], x[2]))
                   for x in syl)


PLAIN = {1: 0, 4: 3, 8: 7, 10: 9, 13: 12}      # ㄲ ㄸ ㅃ ㅆ ㅉ written as ㄱ ㄷ ㅂ ㅅ ㅈ: 짜리 = 자리
FAINT, GLIDE = {18: 11}, {15: 5, 16: 20}       # heard as nothing: ㅎ between vowels, the w of ㅚ and ㅟ (회귀, 에기)


def jamo(s, faint=False):
    """Letters of the syllables, tense consonants as plain ones; faint: also without the sounds that get lost."""
    out = ''
    for c in s:
        if not 0 <= (k := ord(c) - 0xAC00) < 11172:
            out += c
            continue
        x, y, z = PLAIN.get(k // 588, k // 588), k % 588 // 28, k % 28
        if faint:
            x, y = FAINT.get(x, x), GLIDE.get(y, y)
        out += chr(0x1100 + x) + chr(0x1161 + y) + (chr(0x11A7 + z) if z else '')
    return out


def alike(a, b):
    return difflib.SequenceMatcher(None, jamo(a, True), jamo(b, True), autojunk=False).ratio()


class Reading:
    """A text written out as it is said: letters, and per letter whether it belongs to a number, whether it is Latin, how much of a
    syllable it is, and its places: where it stands when every part has its first reading. Two readings of one text differ in length (100:
    백, 일백), so letters are compared by place; a letter of a part with several readings has all places of the part."""

    def __init__(self, ps, pick):
        self.text, self.num, self.latin, self.weight, self.places, self.usual = '', [], [], [], [], ''
        for (readings, num, latin), k in zip(ps, pick):
            r, at = readings[k], len(self.usual)
            self.text += r
            self.num += [num] * len(r)
            self.latin += [latin] * len(r)      # also when spelled out: ablation is no 에이비엘...
            self.weight += [syllables(r) / len(r) if r.isascii() else 1] * len(r) if r else []
            self.usual += readings[0]
            whole = range(at, len(self.usual))
            self.places += [whole] * len(r) if len(readings) > 1 else [[n] for n in whole]
        self.sound = sound(self.text)

    def at(self, a, b):
        """The places of letters a to b; of the letters on both sides when there are none."""
        got = {p for ps in self.places[max(0, a if a < b else a - 1):b if a < b else b + 1] for p in ps}
        return got or {0}

    def size(self, a, b):
        """Letters a to b in syllables."""
        return round(sum(self.weight[a:b]), 3)


def ops(a, b):
    return [o for o in difflib.SequenceMatcher(None, a.sound, b.sound, autojunk=False).get_opcodes() if o[0] != 'equal']


def reading(say, heard):
    """The two texts in the pair of readings that differ least: 3개 against 세 개, SfM against 에스에프엠."""
    A, B = parts(say), parts(heard)
    pa, pb = [0] * len(A), [0] * len(B)

    def cost():
        return sum(max(o[2] - o[1], o[4] - o[3]) for o in ops(Reading(A, pa), Reading(B, pb)))

    best = cost()
    for ps, pick in ((B, pb), (A, pa), (B, pb)):
        for k, (rs, _, _) in enumerate(ps):
            if best == 0:
                break
            for r in range(len(rs)):
                old, pick[k] = pick[k], r
                c = cost()
                if c < best:
                    best = c
                else:
                    pick[k] = old
    return Reading(A, pa), Reading(B, pb)


# ---- what both recognisers miss ----------------------------------------------------------------------------------
LOST, ADDED = 2, 3      # syllables missing / added at one place before it counts
UNLIKE = 0.6            # share of the sound (jamo) in common under which two words are different words


def compare(say, heard):
    """[{kind, say, heard}] for the places of the spoken text that every recogniser's text in `heard` misses, each in its
    own way: a mumbled word is left out by one and another word to the other.
    kind: missing | extra | number | word, the first of these that a text has there."""
    pairs = [reading(say, h) for h in heard]
    found = []
    for a, b in pairs:
        got = {'missing': set(), 'extra': set(), 'number': set(), 'word': set()}
        for tag, i, j, k, m in ops(a, b):
            here = a.at(i, j)
            latin = any(b.latin[k:m]) or any(a.latin[i:j])
            more = b.size(k, m) - a.size(i, j)
            if -more >= LOST:
                lo, hi = i, j
                while lo > 0 and a.sound[lo - 1] == a.sound[lo - 1 + j - i]:
                    lo -= 1
                while hi < len(a.sound) and a.sound[hi] == a.sound[hi - (j - i)]:
                    hi += 1
                got['missing'] |= a.at(lo, hi)      # one of two like words (하나씩 하나씩): either may be the lost one
            if more >= ADDED:       # words said twice: one text has them added before the script's, the other after
                got['extra'] |= a.at(max(0, i - (m - k)), j + (m - k))
            x, y = max(a.num[i:j], default=HANGUL), max(b.num[k:m], default=HANGUL)
            if i == j and set(b.text[k:m]) <= NUMERALS:     # a numeral put into a number: 3층 heard as 십삼층
                y = max(a.num[max(0, i - 1):i + 1] + [y])
            if (DIGITS in (x, y) or x and y) and jamo(a.sound[i:j]) != jamo(b.sound[k:m]):
                got['number'] |= here       # in hangul only another number, or none: other words sound like 넷, 백, 한
            if tag == 'replace' and j - i > 1 and not latin and alike(a.sound[i:j], b.sound[k:m]) < UNLIKE:
                got['word'] |= here
        found.append(got)
    out = []
    both = set.intersection(*[set.union(*g.values()) for g in found])
    for _, r in itertools.groupby(sorted(both), key=lambda n, c=itertools.count(): n - next(c)):
        r = list(r)
        kind = next(k for k in found[0] if any(g[k] & set(r) for g in found))
        if kind == 'word' and len(r) < 2:
            continue
        out.append({'kind': kind, 'at': r[0], 'say': around(pairs[0][0].usual, r[0], r[-1] + 1),
                    'heard': [across(a, b, r[0], r[-1]) for a, b in pairs]})
    return out


def around(text, i, j, pad=4):
    i, j = max(0, i), min(len(text), j)
    return '%s[%s]%s' % (text[max(0, i - pad):i], text[i:j], text[j:j + pad])


def across(a, b, first, last):
    """What b has where a has the places first to last."""
    mine = [n for n, ps in enumerate(a.places) if any(first <= p <= last for p in ps)]
    i, j = (mine[0], mine[-1] + 1) if mine else (0, 0)
    lo, hi = None, None
    for _, p, q, r, s in difflib.SequenceMatcher(None, a.sound, b.sound, autojunk=False).get_opcodes():
        if p <= i <= q and lo is None:
            lo = r + (i - p if q - p == s - r else 0)
        if p <= j <= q:
            hi = r + (j - p) if q - p == s - r else s
    return around(b.text, lo or 0, hi if hi is not None else len(b.text))


# ---- the recognisers ---------------------------------------------------------------------------------------------
class EarsOff(OSError):
    """A recogniser does not answer: nothing can be said about the sound."""


WAITS = (5, 20)     # seconds before asking again after an HTTP 5xx: the GPU is shared, and a recogniser that finds no
                    # memory beside a running voice engine says 500 for a moment (seen 2026-12-23 with Ming)


def _ask(ear, req, timeout):
    for wait in (*WAITS, None):
        try:
            with urllib.request.urlopen(req, timeout=timeout) as r:
                return json.loads(r.read())
        except (OSError, ValueError, http.client.HTTPException) as e:
            if wait is None or not (isinstance(e, urllib.error.HTTPError) and e.code >= 500):
                raise EarsOff('소리 검사용 인식기 %s(%s)가 답하지 않습니다: %s' % (ear, EARS[ear], e)) from e
        time.sleep(wait)


def ready():
    """EarsOff unless every recogniser answers."""
    for ear, url in EARS.items():
        _ask(ear, url + '/health', 10)


def hear(ear, wav):
    """What one recogniser writes down for a WAV."""
    b = '----' + uuid.uuid4().hex
    body = ('--%s\r\nContent-Disposition: form-data; name="language"\r\n\r\nko\r\n'
            '--%s\r\nContent-Disposition: form-data; name="file"; filename="line.wav"\r\nContent-Type: audio/wav\r\n\r\n'
            % (b, b)).encode() + pathlib.Path(wav).read_bytes() + ('\r\n--%s--\r\n' % b).encode()
    got = _ask(ear, urllib.request.Request(EARS[ear] + '/v1/audio/transcriptions', data=body, headers={
        'content-type': 'multipart/form-data; boundary=' + b}), 180)
    if not isinstance(got, dict) or not isinstance(got.get('text'), str):
        raise EarsOff('소리 검사용 인식기 %s(%s)가 글을 주지 않았습니다: %r' % (ear, EARS[ear], got))
    return got['text']


# ---- the records -------------------------------------------------------------------------------------------------
SEEDS = (1000, 2000, 3000)      # away from the voices' own seeds and the next few VoxCPM2 tries by itself


def sha(wav):
    return hashlib.sha1(pathlib.Path(wav).read_bytes()).hexdigest()


def record(wav):
    return pathlib.Path(wav).with_suffix('.check.json')


def write_json(f, data):
    """In one step: build/tts/ is hard-linked into the published copy, so a file there is never edited in place."""
    tmp = f.with_name(f.name + '.part')
    tmp.write_text(json.dumps(data, ensure_ascii=False, indent=1), encoding='utf-8')
    tmp.replace(f)


def expect(wav):
    """Called before a line's WAV is made: whatever turns up there has to be checked."""
    write_json(record(wav), {})


def read_record(wav):
    """The record of this very sound: what was heard in it, {} when it still has to be heard, None for a WAV made
    before the check."""
    f = record(wav)
    if not f.exists():
        return None
    try:
        got = json.loads(f.read_text(encoding='utf-8'))
    except ValueError:
        return {}
    return got if got.get('sha') == sha(wav) else {}


class Takes:
    """voice_takes.json of an episode."""

    def __init__(self, d):
        self.file = pathlib.Path(d) / 'voice_takes.json'
        self.of = json.loads(self.file.read_text(encoding='utf-8')) if self.file.exists() else {}

    def seed(self, key):
        return self.of.get(key, {}).get('seed')

    def accepted(self, key, digest):
        return self.of.get(key, {}).get('ok') == digest

    def put(self, key, line, **what):
        self.of[key] = {'who': line['who'], 'say': line['say'], **self.of.get(key, {}), **what}
        self.save()

    def keep(self, keys):
        """Forget the lines the script no longer has (as the packager does with their WAVs)."""
        left = {k: v for k, v in self.of.items() if k in keys}
        if left != self.of:
            self.of = left
            self.save()

    def save(self):
        if self.of or self.file.exists():
            write_json(self.file, self.of)


# ---- the check ---------------------------------------------------------------------------------------------------
KINDS = {'cut': '소리가 급히 끊김', 'missing': '빠짐', 'extra': '더 들어감', 'number': '숫자가 다름', 'word': '다른 말로 들림'}


def problems(say, wav, heard):
    """What is wrong with a line's sound; [] when nothing is. A cut: {kind, t}; the others: compare()."""
    with wave.open(str(wav)) as w:
        x = np.frombuffer(w.readframes(w.getnframes()), dtype=np.int16).astype(np.float32) / 32768
        sr = w.getframerate()
    return [{'kind': 'cut', 't': t, 'of': round(len(x) / sr, 2)} for t in cuts(x, sr)] + compare(say, list(heard.values()))


def listen(wavs):
    """{wav: {ear: text}}; both recognisers at once, each of them one line at a time (as the services work)."""
    with cf.ThreadPoolExecutor(len(EARS)) as ex:
        got = dict(zip(EARS, ex.map(lambda ear: [hear(ear, w) for w in wavs], EARS)))
    return {w: {ear: got[ear][n] for ear in EARS} for n, w in enumerate(wavs)}


def check_lines(lines, remake, takes):
    """Check the lines whose sound is new, and speak a failing one again.

    lines: {key: {who, say, wav, at: [(scene, line index)]}}; remake(line, seed, out) writes another take to out.
    Returns (lines nothing can be said for: [{**line, problems, heard}], {checked, old, respoken} counts)."""
    count = {'checked': 0, 'old': 0, 'respoken': 0}
    todo, known = [], {}
    for key, ln in lines.items():
        rec = read_record(ln['wav'])
        if rec is None:
            count['old'] += 1
        elif set(rec.get('heard', ())) == set(EARS):
            known[key] = rec
        else:
            todo.append(key)
    for i in range(0, len(todo), 20):       # written down as it goes: an interrupted check goes on from here
        some = todo[i:i + 20]
        heard = listen([lines[k]['wav'] for k in some])
        for k in some:
            known[k] = {'sha': sha(lines[k]['wav']), 'heard': heard[lines[k]['wav']], 'tried': []}
            write_json(record(lines[k]['wav']), known[k])
            count['checked'] += 1
    failed = []
    for key, rec in known.items():
        ln = lines[key]
        bad = problems(ln['say'], ln['wav'], rec['heard'])
        if not bad or takes.accepted(key, rec['sha']):
            continue
        if respeak(key, ln, rec, remake, takes):
            count['respoken'] += 1
        else:
            failed.append({**ln, 'problems': bad, 'heard': rec['heard']})
    return failed, count


def respeak(key, ln, rec, remake, takes):
    """Other takes of a failing line until one passes; that one becomes the line's WAV. False when none does (the
    seeds are written down: the next packaging does not try them again)."""
    for seed in seeds_left(key, rec, takes):
        out = ln['wav'].with_name('%s.take.wav' % key)
        print('  voice check: speaking %s#%d again (seed %d)' % (*ln['at'][0], seed), flush=True)    # a minute each
        try:
            remake(ln, seed, out)
            heard = listen([out])[out]
            if not problems(ln['say'], out, heard):
                ln['wav'].with_suffix('.words.json').unlink(missing_ok=True)       # word times of the old sound
                write_json(record(ln['wav']), {'sha': sha(out), 'heard': heard, 'tried': []})
                out.replace(ln['wav'])
                takes.put(key, ln, seed=seed)       # last: a seed that is written down is not tried again
                return True
        finally:
            out.unlink(missing_ok=True)
        rec['tried'].append(seed)
        write_json(record(ln['wav']), rec)
    return False


def seeds_left(key, rec, takes):
    """The takes a failing line was not given yet; none left: it is reported."""
    return [s for s in SEEDS if s not in rec.get('tried', ()) and s != takes.seed(key)]


def failing(key, ln, takes):
    """Whether a line's sound is known to be wrong and nobody accepted it."""
    rec = read_record(ln['wav']) if ln['wav'].exists() else None
    return bool(rec and not takes.accepted(key, rec['sha']) and problems(ln['say'], ln['wav'], rec['heard']))


def accept(names, lines, takes):
    """A person listened to these lines ("s03#4") and lets them pass. Only sounds an earlier packaging reported: a
    line that was never heard, or whose other takes were not all tried, cannot be waved through. Returns what is wrong
    with the names."""
    where = {'%s#%d' % at: key for key, ln in lines.items() for at in ln['at']}
    wrong, right = [], []
    for name in names:
        key = where.get(name)
        rec = read_record(lines[key]['wav']) if key and lines[key]['wav'].exists() else None
        if not rec or seeds_left(key, rec, takes) or not problems(lines[key]['say'], lines[key]['wav'], rec['heard']):
            wrong.append(name)
        else:
            right.append((key, rec['sha']))
    if not wrong:
        for key, digest in right:
            takes.put(key, lines[key], ok=digest)
    return wrong


def report(failed, total):
    """The lines a person has to decide on: the scene and line, the script, what was heard, the sound to listen to."""
    first = ', '.join('%s#%d' % ln['at'][0] for ln in failed)
    out = ['소리 검사를 통과하지 못한 줄 %d개 (%d줄 중): %s. 강의를 올리지 않았습니다.' % (len(failed), total, first)]
    for ln in failed:
        out.append('\n%s %s' % (' '.join('%s#%d' % at for at in ln['at']), {'peri': '페리', 'pato': '파토'}.get(ln['who'], ln['who'])))
        for p in ln['problems']:
            out.append('  %s: %s' % (KINDS[p['kind']], '%.1f초 (줄 길이 %.1f초)' % (p['t'], p['of']) if p['kind'] == 'cut' else
                                     '%s → %s' % (p['say'], ' / '.join(p['heard']))))
        out.append('  대본: ' + ln['say'])
        out += ['  들린 말(%s): %s' % (ear, text) for ear, text in ln['heard'].items()]
        out.append('  소리: %s' % ln['wav'])
    out.append('\n들어 보고 괜찮으면 같은 명령에 --voice-ok %s 를 붙여 다시 포장합니다. 아니면 대본이나 glossary.json의 읽기를 고칩니다.'
               % ' '.join('%s#%d' % ln['at'][0] for ln in failed))
    return '\n'.join(out)
