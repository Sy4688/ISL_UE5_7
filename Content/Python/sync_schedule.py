"""Exact-sync planner: Paul's isl_schedule with a hard deadline per subtitle (owner Saranya, 2026-12-04).

Differences from isl_schedule.plan (which is left untouched):
- No lag: a subtitle's first sign starts when the subtitle starts (or straight after the previous subtitle's last
  sign, if that one spilled).
- Each subtitle's signs must end before the next subtitle starts. To fit, fingerspelling is sped up first (each
  letter keeps at least LETTER_MIN seconds on screen), then word signs, up to WORD_RATE_MAX. A subtitle that still
  does not fit spills into the next one's time; the spill is reported.
- Words are never slowed below their recorded speed (RATE_MIN).
- Every fingerspelled word gets a speech bubble (the whole word, in capitals) for exactly the time it is spelled,
  abbreviated spellings included (Paul's rule: full twice per lesson, then first letter).
Word matching, skipping (SKIP_WORDS), abbreviation and clip blending (segments) are Paul's code, imported.

Plain Python (no Unreal): python sync_schedule.py [take] [srt] -> Saved/Signs/<take>_sync_plan.json + report.
"""
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import isl_schedule as S  # noqa: E402

RATE_MIN = 1.0
WORD_RATE_MAX = 2.5       # owner, 2026-12-04
LETTER_MIN = 0.10         # s a letter's handshape stays on screen at least (3 frames at 30 fps)
LETTER_RATE_MAX = S.LETTER_SHOW / LETTER_MIN   # 2.5x: 0.25 s -> 0.10 s
BUBBLE_PAD = 0.15         # s the bubble shows before the first letter and after the last
BUBBLE_MIN = 1.0          # s a bubble stays at least, so the word can be read


def _fit(signs, room):
    """(word rate, letter rate) that fit signs into room seconds: letters first, then words."""
    need_w = need_l = 0.0
    for i, s in enumerate(signs):
        cost = s.core + (S._travel(signs[i - 1], s) if i else 0.0)
        if s.kind == 'letter':
            need_l += cost
        else:
            need_w += cost
    if need_w + need_l <= room:
        return RATE_MIN, RATE_MIN
    if need_l and room - need_w > 0:
        rl = need_l / (room - need_w)
        if rl <= LETTER_RATE_MAX:
            return RATE_MIN, max(RATE_MIN, rl)
    rl = LETTER_RATE_MAX if need_l else RATE_MIN
    left = room - need_l / rl
    rw = need_w / left if left > 0 else WORD_RATE_MAX
    return min(WORD_RATE_MAX, max(RATE_MIN, rw)), rl


def plan(blocks, index, length):
    keys = set(index)
    groups, spelled = [], {}
    for b, (start, end, english, gloss) in enumerate(blocks):
        m = S._abbreviate(S.match(gloss, keys), spelled)
        signs = [S.Sign(k, kind, w, index[k], b) for w, k, kind in m if k]
        groups.append((start, end, signs, m))
    report, cursor, prev = [], -1e9, None
    for g, (start, end, signs, m) in enumerate(groups):
        skipped = [w for w, k, kind in m if kind == 'skip']
        until = blocks[g + 1][0] if g + 1 < len(blocks) else max(end, length)
        if not signs:
            report.append(dict(block=g, start=start, signs=0, rate=None, word_rate=None, letter_rate=None, lag=0.0,
                               spill=0.0, dropped=[], skipped=skipped, letters=[]))
            continue
        t = max(start, cursor + S._travel(prev, signs[0])) if prev else start
        # Leave the hands time to travel to the next subtitle's first sign, so it can start on time.
        tail = S.TRAVEL[0] if g + 1 < len(blocks) else 0.0
        rw, rl = _fit(signs, until - tail - t)
        for i, s in enumerate(signs):
            s.rate = rl if s.kind == 'letter' else rw
            if i:
                t += S._travel(signs[i - 1], s) / s.rate
            s.t0 = t
            t += s.core / s.rate
            s.t1 = t
        cursor, prev = t, signs[-1]
        report.append(dict(block=g, start=start, signs=len(signs), rate=rw, word_rate=rw, letter_rate=rl,
                           lag=signs[0].t0 - start, spill=max(0.0, t - until), dropped=[], skipped=skipped,
                           letters=sorted({w for w, k, kind in m if kind == 'letter'})))
    return [s for gr in groups for s in gr[2]], report


def bubbles(signs):
    """[(WORD, t0, t1)]: one per spelling of a fingerspelled word (a run of its letters)."""
    out, i = [], 0
    while i < len(signs):
        s = signs[i]
        if s.kind != 'letter':
            i += 1
            continue
        j = i + 1
        n = len([c for c in s.word if c.isalpha()])
        while j < len(signs) and j - i < n and signs[j].kind == 'letter' and signs[j].word == s.word \
                and signs[j].block == s.block:
            j += 1
        out.append([s.word.upper(), signs[i].t0 - BUBBLE_PAD, signs[j - 1].t1 + BUBBLE_PAD])
        i = j
    # Long enough to read (an abbreviated spelling is one letter), but never over the next bubble.
    for a, b in zip(out, out[1:] + [None]):
        a[2] = max(a[2], a[1] + BUBBLE_MIN)
        if b is not None:
            a[2] = min(a[2], b[1] - 0.02)
    return [tuple(x) for x in out]


def load_marks(index_file):
    index = json.load(open(index_file, encoding='utf-8'))
    m, paths = {}, {}
    for key, e in index.items():
        c = e['clips'][e['use']]
        m[key] = (c['m0'], c['s0'], c['c0'], c['c1'], c['d0'], c['m1'], c['length'])
        paths[key] = c['path']
    return m, paths


def run(take, srt, video, length, project):
    blocks = S.read_srt(srt)
    m, paths = load_marks(os.path.join(project, 'Content', 'SignData', 'sign_index.json'))
    signs, report = plan(blocks, m, length)
    segs = S.segments(signs)
    total = max(blocks[-1][1], segs[-1][2]) + 1.0
    out = os.path.join(project, 'Saved', 'Signs', '%s_sync_plan.json' % take)
    json.dump(dict(srt=srt, video=video, length=total, lesson_length=length, sync=True,
                   rules=dict(word_rate_max=WORD_RATE_MAX, letter_min=LETTER_MIN, lag=0.0),
                   signs=[dict(key=s.key, word=s.word, kind=s.kind, block=s.block, t0=s.t0, t1=s.t1, rate=s.rate)
                          for s in signs],
                   blocks=[dict(start=b[0], end=b[1], english=b[2], gloss=b[3],
                                **{k: v for k, v in r.items() if k not in ('block', 'start')})
                           for b, r in zip(blocks, report)],
                   bubbles=bubbles(signs), segments=segs), open(out, 'w', encoding='utf-8'), indent=1)
    return out, blocks, signs, report, segs, total


if __name__ == '__main__':
    take = sys.argv[1] if len(sys.argv) > 1 else 'Video2'
    srt, video, length = sys.argv[2], sys.argv[3], float(sys.argv[4])
    project = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    out, blocks, signs, report, segs, total = run(take, srt, video, length, project)
    print(out)
