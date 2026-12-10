"""Alphabet + numbers demo plan (owner Saranya, 2026-12-05): Vivian signs A..Z, then 0..9, each as a full sign,
with a speech bubble naming the letter/number from the end of the sign until the next one starts.

Plain Python: python alphabet_plan.py -> Saved/Signs/Alphabet_sync_plan.json
"""
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import isl_schedule as S  # noqa: E402
import sync_schedule as Y  # noqa: E402

TAKE = 'Alphabet_sync'
START = 2.0          # s before the first sign's core: neutral stance, then IN blend into the formed shape
GAP = 1.3            # s between one sign's end and the next sign's start: she holds the shape, bubble shows
BLEND = 0.35         # s of that gap spent blending into the next sign's formed shape
SECTION_GAP = 4.0    # s between Z and 0: hold Z, blend to the neutral stance, stand, blend into 0
LAST_BUBBLE = 1.5    # s the last bubble (9) stays (she holds 9 that long, then blends to the neutral stance)
IN = OUT = 0.9       # s blend between the neutral stance and a sign's formed shape (no clip lift/drop: owner,
#                      2026-12-05, the clips' own raise and lower looked like a punch)
HOLD_OUT = 1.0       # s Z is held before blending out to the neutral stance
END_REST = 1.5       # s of neutral stance at the end
# Clips whose sign is not in the index's core: L's recording holds the L (right index and thumb) first, about
# 0.15-1.2 s, then a second left-hand movement (owner, 2026-12-05: the first part is the L).
WINDOW = {'l': (0.15, 1.2, 'r')}
NEAR = 8.0           # cm: the formed sign is where every signing wrist is within this of its highest point
GROUPS = [[chr(c) for c in range(ord('a'), ord('z') + 1)], [str(i) for i in range(10)]]


def formed_cores(project, m):
    """{key: (start, end)} clip seconds where the sign is formed. The index's c0 is often where the hands are still
    at waist height (rising from rest), so blending into it swung the arms out low between letters (2026-12-05).
    Uses wrist tracks relative to the chest (Saved/Signs/alphabet_wrists.json, from Saved/Temp/alphabet_wrists.py)."""
    import numpy as np
    W = json.load(open(os.path.join(project, 'Saved', 'Signs', 'alphabet_wrists.json')))
    out = {}
    for k, d in W.items():
        w, fps = np.array(d['w']), d['fps']
        m0, s0, c0, c1, d0, m1, length = m[k]
        a, b, hands = WINDOW.get(k, (c0, c1, d['hands']))
        f0, f1 = int(round(a * fps)), min(len(w) - 1, int(round(b * fps)))
        hs = [i for i, h in enumerate('lr') if h in hands]
        z = w[f0:f1 + 1][:, hs, 2]
        ok = np.all(z >= z.max(axis=0) - NEAR, axis=1)
        idx = np.nonzero(ok)[0]
        out[k] = ((f0 + idx[0]) / fps, (f0 + idx[-1]) / fps)
    return out


def build(project):
    m, paths = Y.load_marks(os.path.join(project, 'Content', 'SignData', 'sign_index.json'))
    cores = formed_cores(project, m)
    signs, t = [], START
    for g, keys in enumerate(GROUPS):
        if g:
            t += SECTION_GAP - GAP
        for k in keys:
            s = S.Sign(k, 'word', k, m[k], g)
            s.s0 = s.c0 = cores[k][0]
            s.c1 = max(cores[k][1], s.c0 + 0.3)
            s.t0, s.t1 = t, t + s.core
            signs.append(s)
            t = s.t1 + GAP
    bubbles = []
    for i, s in enumerate(signs):
        end = min(signs[i + 1].t0 - BLEND, s.t1 + GAP + 0.5) if i + 1 < len(signs) else s.t1 + LAST_BUBBLE
        bubbles.append((s.key.upper(), s.t1 - 0.1, end))
    # Plays: (key or None for the neutral stance, t0, t1, clip time at t0, rate, clip min, clip max); overlapping plays
    # crossfade (isl_signs.bake). A sign's clip time is clamped to its formed core, so before the core it holds the
    # first formed shape (while blending in) and after it the last (while its bubble shows).
    segs = []

    def play(sg, a, b):
        segs.append((sg.key, a, b, sg.c0 - (sg.t0 - a), 1.0, sg.c0, sg.c1))

    def rest(a, b):
        segs.append((None, a, b, 0.0, 1.0, 0.0, 1e9))
    for i, sg in enumerate(signs):
        prev = signs[i - 1] if i else None
        nxt = signs[i + 1] if i + 1 < len(signs) else None
        if prev is None or prev.block != sg.block:
            rest(-1.0 if prev is None else prev.t1 + HOLD_OUT, sg.t0)
            a = sg.t0 - IN
        else:
            a = sg.t0 - BLEND
        if nxt is not None and nxt.block == sg.block:
            play(sg, a, nxt.t0)
        else:
            play(sg, a, sg.t1 + (HOLD_OUT if nxt else LAST_BUBBLE) + OUT)
    end = signs[-1].t1 + LAST_BUBBLE
    rest(end, end + OUT + END_REST + 1.0)
    total = end + OUT + END_REST
    # Stretches of pure neutral stance (start, between Z and 0, end), where the arms must look as at the start.
    neutral = [(0.0, signs[0].t0 - IN)]
    for x, y in zip(signs, signs[1:]):
        if x.block != y.block:
            neutral.append((x.t1 + HOLD_OUT + OUT, y.t0 - IN))
    neutral.append((end + OUT, total))
    out = os.path.join(project, 'Saved', 'Signs', '%s_plan.json' % TAKE)
    json.dump(dict(video=None, length=total, lesson_length=total, sync=True,
                   rules=dict(gap=GAP, section_gap=SECTION_GAP, rate=1.0),
                   signs=[dict(key=s.key, word=s.word, kind=s.kind, block=s.block, t0=s.t0, t1=s.t1, rate=s.rate)
                          for s in signs],
                   blocks=[], neutral=neutral, bubbles=bubbles, segments=segs), open(out, 'w', encoding='utf-8'), indent=1)
    return out, signs, segs, total, paths


if __name__ == '__main__':
    proj = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    out, signs, segs, total, _ = build(proj)
    print(out)
    for s in signs:
        print('%-2s %6.2f-%6.2f (%.2f s)' % (s.key.upper(), s.t0, s.t1, s.core))
    print('signs %d, segments %d, total %.1f s' % (len(signs), len(segs), total))
    print('rest plays:', sum(1 for x in segs if x[0] is None))
