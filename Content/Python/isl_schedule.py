"""Lesson gloss -> a timed plan of signs, with no Unreal dependency (it runs in the editor and in plain Python).

1. read_srt: each block is a timestamp, the English line(s) and, last, the ISL gloss line. The gloss is what is signed.
2. match: gloss words -> sign keys, longest match first ("they re" -> they're, "one" -> 1, "elder sister"), and
   words with no sign either fingerspelled (letters a-z exist) or skipped.
3. plan: places every sign on the lesson clock. The whole lesson is known in advance, so each block gets one play
   rate that fits its signs into the time until the next block wants to start (speech gaps included), within
   [RATE_MIN, RATE_MAX]; a block that still does not fit starts the next one late, and the lag is caught up from
   there at up to RATE_MAX.

The plan is a list of clip plays and rest holds; isl_signs.bake() turns it into one animation.

Each sign clip has four marks (seconds in the clip, found by isl_signs.analyse): motion start (hands leave the rest
pose), sign start (hands reach signing space), sign end, motion end (hands back at rest). Between two signs the
cores (sign start..end) follow each other; around the switch the first sign plays a little of its hands-down and the
next a little of its lift, crossfaded, so the hands move straight from one sign to the next. When the gap before the
next sign is long enough, the hands go all the way down to the rest pose and come up again.
"""
import re

# --- Tuning ---------------------------------------------------------------------------------------------------------
RATE_MIN = 1.0        # signs never play slower than recorded
RATE_MAX = 1.5        # ...or faster than this (user, 2026-11-28: not too fast; falling behind is fine, the pauses catch
#                       it up). Was 1.75 with words dropped, which kept Video 7 2.8 s behind the speech on average.
RATE_EASE = 0.15      # a block's rate may differ from the previous block's by at most this (no sudden speed-ups)
LAG = 0.25            # s after the block's subtitle starts that its first sign's core starts (interpreters trail speech)
BLEND = 0.30          # s of crossfade between two signs
LETTER_BLEND = 0.18   # s between fingerspelled letters
LETTER_SHOW = 0.25    # s of a fingerspelled letter's clip that is played: its handshape, centred where it is formed
#                       (0.40 until 2026-11-28; with the travel between letters this spells about 3 letters a second)
FULL_SPELLINGS = 2    # a fingerspelled word of more than SHORT_WORD letters is spelled in full this many times in a
SHORT_WORD = 3        # lesson, then by its first letter (user's choice, 2026-11-28: as interpreters abbreviate a term)
HOLD_TRIM = 0.10      # s taken off the hold isl_signs keeps after each sign (HOLD_KEEP) when planning
GAP_MIN = 0.06        # s between two cores at least (time for the hands to travel)
TRAVEL = (0.12, 0.45)  # s: a transition between two signs takes this long at least / is stretched to at most
REST_GAP = 1.6        # s: a gap longer than this (after the transition) sends the hands down to the rest pose
REST_BLEND = 0.35     # s crossfade into and out of the rest pose
FINGERSPELL_MAX = 99  # words with no sign are fingerspelled, however long: "subjective", "pronoun" (user, 2026-11-28:
#                       specific words are never skipped; it may fall behind a little and catch up in the pauses)
# General words that carry no lesson content: skipped when there is no sign for them (user, 2026-11-28: "general words
# like and, that ... can be skipped"). Lesson topics such as a/an, is/am/are and the pronouns are not in here.
SKIP_WORDS = {'and', 'or', 'but', 'so', 'that', 'the', 'of', 'to', 'then', 'also', 'just', 'very', 'because', 'if',
              'um', 'uh', 'oh'}
DROP = False          # a block that cannot keep up even at RATE_MAX drops words, least important first... (off since
#                       2026-11-28: no signed word is dropped; general words with no sign are skipped by match)
MAX_LAG = 1.0         # ...once it would end more than this many seconds after the next block wants to start
FILLER = {'a', 'an', 'the', 'is', 'am', 'are', 'be', 'to', 'of', 'so', 'okay', 'ok', 'now', 'then', 'also', 'just',
          'very', 'and', 'or', 'do', 'alright', 'here', 'there', 'this'}   # dropped after fingerspelled words

NUMBER_WORDS = {'zero': '0', 'one': '1', 'two': '2', 'three': '3', 'four': '4', 'five': '5', 'six': '6', 'seven': '7',
                'eight': '8', 'nine': '9', 'ten': '10', 'hundred': '100', 'thousand': '1000'}
# Tens with no sign of their own: signed digit by digit ("twenty" -> 2 0).
NUMBER_DIGITS = {'twenty': ['2', '0'], 'thirty': ['3', '0'], 'forty': ['4', '0'], 'fifty': ['5', '0'], 'sixty': ['6', '0'],
                 'seventy': ['7', '0'], 'eighty': ['8', '0'], 'ninety': ['9', '0'], 'eleven': ['1', '1'], 'twelve': ['1', '2']}
# gloss spelling -> sign key (keys are the clip words in lower case)
ALIASES = {
    "i m": "i'm", "im": "i'm", "he s": "he's", "hes": "he's", "she s": "she's", "shes": "she's",
    "they re": "they're", "theyre": "they're", "you re": "you're", "youre": "you're",
    "good morning": "goodmorning", "ok": "ok", "okay": "okay", "verb": "verbs", "videos": "video",
    "women": "women", "woman": "women", "sentences": "sentence", "words": "word", "questions": "question",
    "students": "student", "teachers": "teacher", "things": "thing", "examples": "example",
    # Negative contractions: ISL signs NOT (the gloss splits them: "don t", "isn t").
    "don t": "not", "doesn t": "not", "isn t": "not", "aren t": "not", "can t": "not", "didn t": "not",
    "won t": "not", "wasn t": "not", "weren t": "not", "haven t": "not", "hasn t": "not",
    "don": "not", "doesn": "not", "isn": "not", "aren": "not", "didn": "not", "haven": "not", "hasn": "not",
}
TAILS = {'s', 're', 'm', 've', 'll', 't', 'd'}   # contraction tails the gloss writes as separate words (fingerspelled)


# --- SRT ------------------------------------------------------------------------------------------------------------
_STAMP = re.compile(r'(\d+):(\d+):(\d+)[,.](\d+)\s*-->\s*(\d+):(\d+):(\d+)[,.](\d+)')


def _sec(h, m, s, ms):
    return int(h) * 3600 + int(m) * 60 + int(s) + int(ms) / 10.0 ** len(ms)


def read_srt(path):
    """[(start, end, english, gloss)]. Blocks are found by their timestamp line, so a missing blank line between two
    blocks does no harm. A block with one text line counts it as the gloss (the older gloss-only SRTs)."""
    text = open(path, encoding='utf-8-sig', errors='replace').read().replace('\r', '')
    lines = text.split('\n')
    idx = [i for i, l in enumerate(lines) if _STAMP.search(l)]
    out = []
    for n, i in enumerate(idx):
        stop = idx[n + 1] if n + 1 < len(idx) else len(lines)
        body = [l.strip() for l in lines[i + 1:stop] if l.strip()]
        if n + 1 < len(idx) and body and body[-1].isdigit():
            body = body[:-1]      # the next block's number
        if not body:
            continue
        g = _STAMP.search(lines[i]).groups()
        a, b = _sec(*g[:4]), _sec(*g[4:])
        if b <= a:
            continue      # an empty trailing block (lesson 17 ends with 00:00:00 --> 00:00:00)
        out.append((a, b, ' '.join(body[:-1]), body[-1]))
    return out


# --- Words -> signs -------------------------------------------------------------------------------------------------
def words(gloss):
    return re.findall(r"[a-z0-9']+", gloss.lower().replace('’', "'"))


def match(gloss, keys, fingerspell_max=FINGERSPELL_MAX):
    """[(gloss words, sign key or None, 'sign' | 'letter' | 'skip')] for one gloss line. keys: the sign keys known."""
    w = words(gloss)
    out, i = [], 0
    longest = 3
    while i < len(w):
        hit = None
        for n in range(min(longest, len(w) - i), 0, -1):
            phrase = ' '.join(w[i:i + n])
            cands = [ALIASES.get(phrase, phrase), phrase.replace("'", ''), NUMBER_WORDS.get(phrase)]
            if n == 1 and len(phrase) > 3:
                # Plurals: the singular's sign (students -> student, boxes -> box).
                cands += [phrase[:-1] if phrase.endswith('s') else None, phrase[:-2] if phrase.endswith('es') else None]
            if phrase in ALIASES and ALIASES[phrase] is None:
                hit = (n, None)
                break
            for c in cands:
                if c and c in keys:
                    hit = (n, c)
                    break
            if hit:
                break
        if hit and hit[1]:
            out.append((' '.join(w[i:i + hit[0]]), hit[1], 'sign'))
            i += hit[0]
            continue
        word = w[i]
        digits = NUMBER_DIGITS.get(word)
        if digits and all(d in keys for d in digits):
            unit = NUMBER_WORDS.get(w[i + 1]) if i + 1 < len(w) else None
            if digits[1] == '0' and unit and len(unit) == 1 and unit != '0' and unit in keys:
                # "twenty six" -> 2 6
                out.extend([(word + ' ' + w[i + 1], digits[0], 'sign'), (word + ' ' + w[i + 1], unit, 'sign')])
                i += 2
                continue
            out.extend((word, d, 'sign') for d in digits)
            i += 1
            continue
        # A contraction tail the word before could not join is signed as written ("it s" -> I-T S, "we re" -> WE R-E):
        # the lessons teach grammar, so the interpreter glosses the contraction's parts on purpose (user, 2026-11-28).
        i += hit[0] if hit else 1
        letters = [c for c in word if c.isalpha()]
        if word in SKIP_WORDS or hit:
            out.append((word, None, 'skip'))
        elif letters and len(letters) <= fingerspell_max and all(c in keys for c in letters):
            for c in letters:
                out.append((word, c, 'letter'))
        else:
            out.append((word, None, 'skip'))
    return out


# --- Plan -----------------------------------------------------------------------------------------------------------
class Sign:
    """One sign in the plan: its clip's marks (seconds in the clip) and where its core lands on the lesson clock.
    Marks: m0 hands leave rest, s0 they reach signing space, c0..c1 the sign itself (holds trimmed), d0 the hands
    start down, m1 back at rest. s0..c0 and c1..d0 are holds, skipped when the sign starts from or ends at rest."""
    def __init__(self, key, kind, word, marks, block):
        self.key, self.kind, self.word, self.block = key, kind, word, block
        self.m0, self.s0, self.c0, self.c1, self.d0, self.m1, self.length = marks
        self.c1 = max(self.c0 + 0.3, self.c1 - HOLD_TRIM)
        if kind == 'letter':
            # Fingerspelling flows from handshape to handshape: only the formed shape is shown.
            formed = max(self.c0, self.c1 - 0.2)
            self.c0, self.c1 = max(self.s0, formed - LETTER_SHOW / 2), formed + LETTER_SHOW / 2
        self.rate = 1.0
        self.t0 = self.t1 = 0.0          # core on the lesson clock

    @property
    def core(self):
        return self.c1 - self.c0

    @property
    def lift(self):
        return self.s0 - self.m0

    @property
    def drop(self):
        return self.m1 - self.d0

    def __repr__(self):
        return '%s@%.2f-%.2f x%.2f' % (self.key, self.t0, self.t1, self.rate)


def _priority(s):
    """0: a fingerspelled word, 1: a filler sign, 2: a content sign (never dropped)."""
    if s.kind == 'letter':
        return 0
    return 1 if s.key in FILLER or s.word in FILLER else 2


def _travel(a, b):
    """Seconds between a's core end and b's core start at rate 1. The crossfade around the switch plays a's tail and
    b's lead-in, so the cores only need a short gap."""
    return TRAVEL[0]


def _abbreviate(m, spelled, full=FULL_SPELLINGS, short=SHORT_WORD):
    """A long fingerspelled word already spelled in full `full` times in the lesson keeps only its first letter.
    spelled: {word: times spelled in full so far}, carried from block to block."""
    out, i = [], 0
    while i < len(m):
        w, k, kind = m[i]
        if kind != 'letter':
            out.append(m[i])
            i += 1
            continue
        j = i + max(1, len([c for c in w if c.isalpha()]))     # one spelling of w ("noun noun" is two runs)
        run = m[i:j]
        if len(run) > short:
            stem = w[:-1] if w.endswith('s') else w        # "consonants" counts as "consonant"
            if spelled.get(stem, 0) >= full:
                run = run[:1]
            else:
                spelled[stem] = spelled.get(stem, 0) + 1
        out.extend(run)
        i = j
    return out


def plan(blocks, index, lag=LAG):
    """blocks: read_srt output. index: {key: (motion start, sign start, sign end, motion end, length)}.
    Returns (signs, report): signs with t0/t1/rate set, report per block."""
    keys = set(index)
    groups = []
    spelled = {}
    for b, (start, end, english, gloss) in enumerate(blocks):
        m = _abbreviate(match(gloss, keys), spelled)
        signs = [Sign(k, kind, w, index[k], b) for w, k, kind in m if k]
        groups.append((start, end, signs, m))
    report = []
    cursor = -1e9          # earliest lesson time the next core may start
    prev, rate_prev = None, 1.0
    for g, (start, end, signs, m) in enumerate(groups):
        if not signs:
            report.append(dict(block=g, start=start, signs=0, rate=None, lag=0.0, skipped=[w for w, k, kind in m if kind == 'skip']))
            continue
        want = start + lag
        # The next block that has signs: this block may run on until it wants to start.
        nxt = next((gg for gg in groups[g + 1:] if gg[2]), None)
        until = (nxt[0] + lag) if nxt else max(end, want + 60.0)
        first_gap = _travel(prev, signs[0]) if prev else 0.0
        t = max(want, cursor + first_gap) if prev else want
        tail = _travel(signs[-1], nxt[2][0]) if nxt else 0.0
        dropped = []
        while True:
            need = sum(s.core for s in signs) + sum(_travel(a, b) for a, b in zip(signs, signs[1:]))
            room = until - t - tail
            if not DROP or need / RATE_MAX <= room + MAX_LAG or len(signs) <= 1:
                break
            # Too much for this block even at RATE_MAX: drop its least important word (all its letters).
            cands = [(_priority(s), -s.core, i) for i, s in enumerate(signs) if _priority(s) < 2]
            if not cands:
                break
            word = signs[min(cands)[2]]
            gone = [x for x in signs if x.word == word.word and x.kind == word.kind]
            if len(gone) == len(signs):
                break
            dropped.append(word.word)
            signs[:] = [x for x in signs if x not in gone]
        rate = min(RATE_MAX, max(RATE_MIN, need / room if room > 0 else RATE_MAX))
        if prev is not None and t - cursor < 1.0:
            # Straight on from the previous block: change speed gradually.
            rate = min(max(rate, rate_prev - RATE_EASE), rate_prev + RATE_EASE)
        for i, s in enumerate(signs):
            if i:
                t += _travel(signs[i - 1], s) / rate
            s.rate = rate
            s.t0 = t
            t += s.core / rate
            s.t1 = t
        cursor = t
        prev, rate_prev = signs[-1], rate
        report.append(dict(block=g, start=start, signs=len(signs), rate=rate, lag=signs[0].t0 - want, dropped=dropped,
                           skipped=[w for w, k, kind in m if kind == 'skip'],
                           letters=sorted({w for w, k, kind in m if kind == 'letter'})))
    return [s for gr in groups for s in gr[2]], report


JUMP = 0.08   # s of crossfade where playback skips a hold (the poses either side are the same)


def segments(signs, rest_gap=REST_GAP):
    """The plan as clip plays: [(key or None for rest, lesson t0, lesson t1, clip time at t0, rate, clip time min,
    clip time max)], consecutive plays overlapping by their crossfade. Clip time is held at its min and max.
    Between two signs close together, the first plays on a little past its core (into its hold, or the start of
    its drop) and the next starts a little before its core (in its lift), crossfaded, so the hands go straight from
    one sign to the next. When the gap leaves time for a full drop, a hold and a lift, the hands go down to the rest
    pose: the sign's hold is skipped (a jump to its drop) and the next one's lift plays from rest, then skips to its
    core."""
    out = []
    if not signs:
        return out
    n = len(signs)
    rest_after = [True] * n
    half = [0.0] * n            # lesson seconds a coarticulated transition plays either side of its midpoint
    for i in range(n - 1):
        s, nxt = signs[i], signs[i + 1]
        gap = nxt.t0 - s.t1
        full = s.drop / s.rate + nxt.lift / nxt.rate + 2 * REST_BLEND
        rest_after[i] = gap >= max(rest_gap, full + 0.3)
        if not rest_after[i]:
            blend = LETTER_BLEND if s.kind == nxt.kind == 'letter' else BLEND
            half[i] = 0.5 * gap + 0.5 * blend

    def play(key, t0, t1, u0, rate, lo=0.0, hi=1e9):
        out.append((key, t0, t1, u0, rate, lo, hi))

    t_rest = None
    for i, s in enumerate(signs):
        r = s.rate
        from_rest = i == 0 or rest_after[i - 1]
        # Start.
        if from_rest:
            a = s.t0 - (s.s0 - s.m0) / r
            # The rest pose fades out over the lift, ending before any jump so no three plays overlap.
            rest_end = min(a + REST_BLEND, max(a + 0.05, s.t0 - JUMP)) if s.c0 - s.s0 > JUMP else a + REST_BLEND
            play(None, a - 1.0 if t_rest is None else t_rest, rest_end, 0.0, 1.0)
            if s.c0 - s.s0 > JUMP:
                # Lift up to signing space, then skip the hold before the sign.
                play(s.key, a, s.t0 + JUMP / 2, s.m0, r, 0.0, s.s0 + JUMP)
                start, u_start = s.t0 - JUMP / 2, s.c0 - JUMP / 2 * r
            else:
                start, u_start = a, s.c0 - (s.t0 - a) * r
        else:
            # Straight on from the previous sign: no further back than signing space (before s0 the clip is still
            # lifting from rest, and crossfading into that made the hands sag between signs).
            pre = half[i - 1] * r
            start, u_start = s.t0 - pre / r, s.c0 - pre
        lo = s.s0 if not from_rest else 0.0
        # End.
        if rest_after[i]:
            if s.d0 - s.c1 > JUMP:
                play(s.key, start, s.t1 + JUMP / 2, u_start, r, lo)
                start, u_start, lo = s.t1 - JUMP / 2, s.d0 - JUMP / 2 * r, 0.0
            end = s.t1 + (s.m1 - s.d0) / r if s.d0 - s.c1 > JUMP else s.t1 + (s.m1 - s.c1) / r
            play(s.key, start, end, u_start, r, lo, s.length)
            t_rest = max(end - REST_BLEND, start + JUMP + 0.05)
        else:
            # On into the hold, never into the drop: held at the end of the hold if the gap is longer.
            post = half[i] * r
            play(s.key, start, s.t1 + post / r, u_start, r, lo, max(s.c1, s.d0))
    play(None, t_rest, t_rest + 2.0 + REST_BLEND, 0.0, 1.0)
    return out
