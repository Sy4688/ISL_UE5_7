"""Side-by-side video for an exact-sync plan (sync_schedule.py), owner Saranya 2026-12-04.

Paul's isl_demo_video layout and captions (imported, unchanged), plus:
- a speech bubble above Vivian's head showing each fingerspelled word (plan 'bubbles'), for as long as it is spelled;
- the video always runs the whole lesson: if the avatar finishes first, her last frame holds.

    python sync_demo_video.py Video2_sync [out.mp4]
Needs Saved/Signs/<take>_plan.json and the render Saved/MovieRenders/<take>_signs/ (PNG frames, encoded here).
"""
import json
import os
import subprocess
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import isl_demo_video as D  # noqa: E402

# Bubble placement in the 1280x720 frame: Vivian's head sits at about x 1060, top y 195 in the avatar column
# (render head ~(640, 300..440) -> zoom 1.25, crop) ; the bubble floats above it, its tail pointing at her head.
HEAD = (1052, 200)
BUBBLE_Y = 112          # bubble centre
BUBBLE_H = 62
FONT = 38
CHAR_W = 25             # rough width of a bold capital at FONT
FADE = 80               # ms


def _rounded(w, h, r):
    """ASS drawing of a w x h rounded rectangle from (0,0)."""
    k = int(r * 0.45)
    p = [('m', r, 0), ('l', w - r, 0), ('b', w - k, 0, w, k, w, r),
         ('l', w, h - r), ('b', w, h - k, w - k, h, w - r, h),
         ('l', r, h), ('b', k, h, 0, h - k, 0, r),
         ('l', 0, r), ('b', 0, k, k, 0, r, 0)]
    return ' '.join(' '.join(str(v) for v in seg) for seg in p)


def bubble_events(bubbles, head=None, bubble_y=None, lo=None, hi=None):
    """head, bubble_y, lo/hi (the x range the bubble stays in) default to the side-by-side layout."""
    HEAD = head or globals()['HEAD']
    BUBBLE_Y = bubble_y or globals()['BUBBLE_Y']
    out = []
    lo = D.LESSON_W + 12 if lo is None else lo     # keep inside the avatar column
    hi = D.W - 12 if hi is None else hi
    for word, a, b in bubbles:
        w = max(120, CHAR_W * len(word) + 48)
        cx = min(max(HEAD[0] + 30, lo + w // 2), hi - w // 2)
        x0, y0 = cx - w // 2, BUBBLE_Y - BUBBLE_H // 2
        t = '{\\fad(%d,%d)}' % (FADE, FADE)
        # Box (white, soft dark outline), then a tail from its bottom edge down towards her head, then the word.
        out.append('Dialogue: 2,%s,%s,Bubble,,0,0,0,,%s{\\an7\\pos(%d,%d)\\p1}%s{\\p0}' % (
            D._t(a), D._t(b), t, x0, y0, _rounded(w, BUBBLE_H, 18)))
        bx = min(max(HEAD[0] - x0, 30), w - 30)        # tail base, in box coordinates
        # (layer 1: under the box, so the box hides the tail's top edge)
        out.append('Dialogue: 1,%s,%s,Bubble,,0,0,0,,%s{\\an7\\pos(%d,%d)\\p1}m %d %d l %d %d l %d %d{\\p0}' % (
            D._t(a), D._t(b), t, x0, y0, bx - 12, BUBBLE_H - 2, bx + 12, BUBBLE_H - 2,
            HEAD[0] - x0, HEAD[1] - 22 - y0))
        out.append('Dialogue: 3,%s,%s,BubbleText,,0,0,0,,%s{\\an5\\pos(%d,%d)}%s' % (
            D._t(a), D._t(b), t, cx, BUBBLE_Y, D._esc(word)))
    return out


SIGN_LABEL_MAX = 14     # characters that fit under the avatar at Paul's Sign size (40)


def _fit_sign_label(line):
    """Paul's label under the avatar ('C-O-N-S-O-N-A-N-T-S  (fingerspelled)') is wider than the avatar column for long
    words: drop the '(fingerspelled)' note (the bubble names the word) and shrink the letters to fit."""
    if ',Sign,' not in line:
        return line
    head, text = line.rsplit('}', 1)
    if len(text) <= SIGN_LABEL_MAX:
        return line
    text = text.replace('  (fingerspelled)', '')
    size = max(22, min(40, int(40 * 19 / max(len(text), 1))))
    return '%s\\fs%d}%s' % (head, size, text)


def write_ass(plan, path):
    total = max(plan['length'], plan.get('lesson_length', 0))
    D.write_ass(dict(plan, length=total), path)     # labels stay up for the whole lesson
    lines = [_fit_sign_label(l) for l in open(path, encoding='utf-8').read().rstrip('\n').split('\n')]
    i = lines.index('[Events]')
    lines[i - 1:i - 1] = [
        'Style: Bubble,Segoe UI,20,&H10FFFFFF,&H00FFFFFF,&H60000000,&H00000000,0,0,0,0,100,100,0,0,1,2,0,7,0,0,0,1',
        'Style: BubbleText,Segoe UI,%d,&H00201810,&H00FFFFFF,&H00000000,&H00000000,1,0,0,0,100,100,1,0,1,0,0,5,0,0,0,1'
        % FONT]
    lines += bubble_events(plan.get('bubbles', []))
    open(path, 'w', encoding='utf-8').write('\n'.join(lines) + '\n')
    return path


def compose(take, avatar=None, out=None):
    proj = D._project()
    plan = json.load(open(os.path.join(proj, 'Saved', 'Signs', '%s_plan.json' % take), encoding='utf-8'))
    d = os.path.join(proj, 'Saved', 'MovieRenders', '%s_signs' % take)
    avatar = avatar or os.path.join(d, '%s_signs.mp4' % take)
    out = out or os.path.join(d, '%s_signs_side_by_side.mp4' % take)
    total = max(plan['length'], plan.get('lesson_length', 0))
    ass = write_ass(plan, os.path.join(d, '%s_captions.ass' % take))
    W, H, LW, LH, AW = D.W, D.H, D.LESSON_W, D.LESSON_H, D.AVATAR_W
    zw, zh = int(W * D.AVATAR_ZOOM) // 2 * 2, int(H * D.AVATAR_ZOOM) // 2 * 2
    cx, cy = int(zw * D.AVATAR_CROP_X - AW / 2), zh - H
    ass_f = ass.replace('\\', '/').replace(':', '\\:')
    graph = ('color=c=0x15181d:s=%dx%d:r=30[bg];'
             '[0:v]scale=%d:%d,fps=30,tpad=stop_mode=clone:stop_duration=900[les];[0:a]apad[aud];'
             # Either side may end first: both hold their last frame until the end.
             '[1:v]scale=%d:%d,crop=%d:%d:%d:%d,fps=30,tpad=stop_mode=clone:stop_duration=900[av];'
             '[bg][les]overlay=0:0:shortest=1[a];[a][av]overlay=%d:0[b];'
             '[b]subtitles=\'%s\'[v]') % (W, H, LW, LH, zw, zh, AW, H, cx, cy, LW, ass_f)
    cmd = [D.FFMPEG, '-y', '-v', 'error', '-i', plan['video'], '-i', avatar, '-filter_complex', graph, '-map', '[v]',
           '-map', '[aud]', '-c:v', 'libx264', '-crf', '20', '-pix_fmt', 'yuv420p', '-r', '30', '-c:a', 'aac',
           '-b:a', '160k', '-t', '%.2f' % total, out]
    subprocess.run(cmd, check=True)
    print(out)
    return out


def drop_restore_frame(take):
    """Movie Render Queue writes one frame past the sequence end, after Sequencer has restored Vivian's default pose
    and the editor camera; held at the end it showed her bind pose, closer. Move it aside."""
    import re
    import shutil
    d = os.path.join(D._project(), 'Saved', 'MovieRenders', '%s_signs' % take)
    plan = json.load(open(os.path.join(D._project(), 'Saved', 'Signs', '%s_plan.json' % take), encoding='utf-8'))
    last = int(round(plan['length'] * 30)) - 1
    aside = os.path.join(d, '_past_sequence_end')
    for f in os.listdir(d):
        m = re.match(r'%s_signs_(\d+)\.png$' % re.escape(take), f)
        if m and int(m.group(1)) > last:
            os.makedirs(aside, exist_ok=True)
            shutil.move(os.path.join(d, f), os.path.join(aside, f))
            print('moved aside frame %s (past the sequence end, frame %d)' % (m.group(1), last))


if __name__ == '__main__':
    take = sys.argv[1] if len(sys.argv) > 1 else 'Video2_sync'
    drop_restore_frame(take)
    D.encode(take)
    compose(take, out=sys.argv[2] if len(sys.argv) > 2 else None)
