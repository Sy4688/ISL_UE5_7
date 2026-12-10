"""Side-by-side demo video: the lesson on the left, the signing avatar on the right, captions below.

Runs in plain Python (no Unreal needed) after isl_signs.sign_lesson() and a render:
    python isl_demo_video.py Video7 [avatar.mp4] [out.mp4]

Inputs: Saved/Signs/<take>_plan.json (the plan: lesson video, gloss lines, each sign's time) and the avatar render
(default Saved/MovieRenders/<take>_signs/<take>_signs.mp4, 1280x720). Output 1280x720 at 30 fps (the project's
rule for every export), lesson audio, captions:
    - the lesson's English line (small) and the ISL gloss line, with the word being signed highlighted;
    - under the avatar, the sign being made (fingerspelled letters shown as such).
"""
import json
import os
import subprocess
import sys

from signsaathi_paths import FFMPEG, OUTPUT_DIR   # machine-specific folders: Config/SignSaathiPaths.json
W, H = 1280, 720
LESSON_W = 840                       # the lesson video's width on the left (16:9 -> 472 px high)
LESSON_H = LESSON_W * 9 // 16
AVATAR_W = W - LESSON_W              # the avatar column: a centre crop of the render, full height
AVATAR_CROP_X = 0.5                  # where the crop is centred across the render (0..1)
AVATAR_ZOOM = 1.25                   # scale the render up a little so she fills the column (StudioCam leaves headroom)


def _project():
    return os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


def _t(s):
    s = max(0.0, s)
    return '%d:%02d:%02d.%02d' % (s // 3600, s % 3600 // 60, s % 60, round((s % 1) * 100) % 100)


def _esc(s):
    return s.replace('\\', '').replace('{', '(').replace('}', ')').replace('\n', ' ')


def write_ass(plan, path):
    """Captions as an ASS file: positions in the 1280x720 frame."""
    cx = LESSON_W // 2
    lines = ['[Script Info]', 'ScriptType: v4.00+', 'PlayResX: %d' % W, 'PlayResY: %d' % H, 'WrapStyle: 0', '',
             '[V4+ Styles]',
             'Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, '
             'Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, '
             'MarginR, MarginV, Encoding',
             'Style: English,Segoe UI,22,&H00B8B8B8,&H00FFFFFF,&H00000000,&H00000000,0,0,0,0,100,100,0,0,1,0,0,5,20,20,0,1',
             'Style: Gloss,Segoe UI,34,&H00FFFFFF,&H00FFFFFF,&H00000000,&H00000000,1,0,0,0,100,100,0,0,1,0,0,5,20,20,0,1',
             'Style: Label,Segoe UI,16,&H00808080,&H00FFFFFF,&H00000000,&H00000000,0,0,0,0,100,100,1,0,1,0,0,5,20,20,0,1',
             'Style: Sign,Segoe UI,40,&H00FFFFFF,&H00FFFFFF,&H00000000,&HB0000000,1,0,0,0,100,100,0,0,3,10,0,2,20,20,0,1',
             '', '[Events]', 'Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text']
    ev = lambda a, b, style, x, y, text: lines.append('Dialogue: 0,%s,%s,%s,,0,0,0,,{\\pos(%d,%d)}%s' % (_t(a), _t(b), style, x, y, text))
    top = LESSON_H + 12
    ev(0, plan['length'], 'Label', cx, top + 8, 'SPOKEN (ENGLISH)')
    ev(0, plan['length'], 'Label', cx, top + 86, 'SIGNED (ISL GLOSS)')
    ev(0, plan['length'], 'Label', LESSON_W + AVATAR_W // 2, 18, 'SIGNSAATHI AVATAR')
    blocks = plan['blocks']
    signs = plan['signs']
    for i, b in enumerate(blocks):
        end = blocks[i + 1]['start'] if i + 1 < len(blocks) else b['end'] + 2
        ev(b['start'], end, 'English', cx, top + 44, _esc(b['english']))
    # The gloss line of the block being signed (by the signs' own times, which may trail the speech), with the
    # current word highlighted.
    by_block = {}
    for s in signs:
        by_block.setdefault(s['block'], []).append(s)
    order = sorted(by_block)
    for n, bi in enumerate(order):
        ss = by_block[bi]
        a = ss[0]['t0'] - 0.3
        z = by_block[order[n + 1]][0]['t0'] - 0.3 if n + 1 < len(order) else ss[-1]['t1'] + 1.5
        words = blocks[bi]['gloss'].split()
        ev(a, z, 'Gloss', cx, top + 126, _esc(' '.join(words)))
        # Highlight: one event per sign, the gloss redrawn with that word in amber.
        used = 0
        for k, s in enumerate(ss):
            if s['kind'] == 'letter' and k and ss[k - 1]['word'] == s['word'] and ss[k - 1]['kind'] == 'letter':
                continue
            span = [x for x in ss[k:] if x['word'] == s['word'] and x['kind'] == s['kind']] if s['kind'] == 'letter' else [s]
            t1 = span[-1]['t1']
            n_words = len(s['word'].split())
            for j in range(used, len(words)):
                if ' '.join(words[j:j + n_words]).lower().replace("'", '') == s['word'].replace("'", ''):
                    hl = words[:j] + ['{\\c&H3CB4FF&}' + ' '.join(words[j:j + n_words]) + '{\\c&HFFFFFF&}'] + words[j + n_words:]
                    lines.append('Dialogue: 1,%s,%s,Gloss,,0,0,0,,{\\pos(%d,%d)}%s' % (
                        _t(s['t0'] - 0.15), _t(t1 + 0.1), cx, top + 126, ' '.join(_esc(w) if '{' not in w else w for w in hl)))
                    used = j + n_words
                    break
    # The sign being made, under the avatar.
    k = 0
    while k < len(signs):
        s = signs[k]
        if s['kind'] == 'letter':
            j = k
            while j + 1 < len(signs) and signs[j + 1]['kind'] == 'letter' and signs[j + 1]['word'] == s['word']:
                j += 1
            text = '%s  (fingerspelled)' % '-'.join(x['key'].upper() for x in signs[k:j + 1])
            a, z = s['t0'] - 0.15, signs[j]['t1'] + 0.1
            k = j + 1
        else:
            text = s['key'].upper()
            a, z = s['t0'] - 0.15, s['t1'] + 0.1
            k += 1
        ev(a, z, 'Sign', LESSON_W + AVATAR_W // 2, H - 26, _esc(text))
    open(path, 'w', encoding='utf-8').write('\n'.join(lines) + '\n')
    return path


def compose(take='Video7', avatar=None, out=None):
    proj = _project()
    plan = json.load(open(os.path.join(proj, 'Saved', 'Signs', '%s_plan.json' % take), encoding='utf-8'))
    avatar = avatar or os.path.join(proj, 'Saved', 'MovieRenders', '%s_signs' % take, '%s_signs.mp4' % take)
    out = out or os.path.join(proj, 'Saved', 'MovieRenders', '%s_signs' % take, '%s_signs_side_by_side.mp4' % take)
    ass = write_ass(plan, os.path.join(os.path.dirname(out), '%s_captions.ass' % take))
    zw, zh = int(W * AVATAR_ZOOM) // 2 * 2, int(H * AVATAR_ZOOM) // 2 * 2
    cx = int(zw * AVATAR_CROP_X - AVATAR_W / 2)
    cy = zh - H                      # bottom-aligned: the headroom is what gets cut
    # libass wants the path with forward slashes and the drive colon escaped.
    ass_f = ass.replace('\\', '/').replace(':', '\\:')
    graph = ('color=c=0x15181d:s=%dx%d:r=30[bg];'
             # The avatar may finish after the lesson (it falls behind and catches up in the pauses): the lesson's last
             # frame holds and its audio is padded with silence.
             '[0:v]scale=%d:%d,fps=30,tpad=stop_mode=clone:stop_duration=900[les];[0:a]apad[aud];'
             '[1:v]scale=%d:%d,crop=%d:%d:%d:%d,fps=30[av];'
             '[bg][les]overlay=0:0:shortest=1[a];[a][av]overlay=%d:0[b];'
             '[b]subtitles=\'%s\'[v]') % (W, H, LESSON_W, LESSON_H, zw, zh, AVATAR_W, H, cx, cy, LESSON_W, ass_f)
    cmd = [FFMPEG, '-y', '-v', 'error', '-i', plan['video'], '-i', avatar, '-filter_complex', graph, '-map', '[v]',
           '-map', '[aud]', '-c:v', 'libx264', '-crf', '20', '-pix_fmt', 'yuv420p', '-r', '30', '-c:a', 'aac', '-b:a', '160k',
           '-t', '%.2f' % plan['length'], out]
    subprocess.run(cmd, check=True)
    print(out)
    return out


def encode(take):
    """<take>_signs.mp4 from the PNG frames render_many wrote, with the lesson audio (Saved/Temp/rokoko_take)."""
    import re
    proj = _project()
    d = os.path.join(proj, 'Saved', 'MovieRenders', '%s_signs' % take)
    nums = [int(m.group(1)) for m in (re.match(r'%s_signs_(\d+)\.png$' % re.escape(take), f) for f in os.listdir(d)) if m]
    # Movie Render Queue now and then drops a frame, and ffmpeg's image sequence input stops at the first gap (the
    # avatar froze from there on, 2026-11-28). Fill each gap with the frame before it.
    import shutil
    have = set(nums)
    for n in range(min(nums), max(nums) + 1):
        if n not in have:
            shutil.copy(os.path.join(d, '%s_signs_%04d.png' % (take, n - 1)), os.path.join(d, '%s_signs_%04d.png' % (take, n)))
            print('encode: filled missing frame %d of %s' % (n, take))
    wav = os.path.join(proj, 'Saved', 'Temp', 'rokoko_take', 'SW_%s_Lesson.wav' % take)
    out = os.path.join(d, '%s_signs.mp4' % take)
    cmd = [FFMPEG, '-y', '-v', 'error', '-framerate', '30', '-start_number', str(min(nums)),
           '-i', os.path.join(d, '%s_signs_%%04d.png' % take)]
    if os.path.exists(wav):
        # The avatar may sign on after the lesson's audio ends: pad it with silence to the last frame.
        cmd += ['-i', wav, '-af', 'apad', '-c:a', 'aac', '-b:a', '160k', '-t', '%.3f' % ((max(nums) - min(nums) + 1) / 30.0)]
    cmd += ['-c:v', 'libx264', '-pix_fmt', 'yuv420p', '-crf', '16', out]
    subprocess.run(cmd, check=True)
    return out


def rendered(take):
    """True when the render of <take> has all its frames and none were written in the last minute."""
    import time
    proj = _project()
    d = os.path.join(proj, 'Saved', 'MovieRenders', '%s_signs' % take)
    plan = os.path.join(proj, 'Saved', 'Signs', '%s_plan.json' % take)
    if not os.path.isdir(d) or not os.path.exists(plan):
        return False
    pngs = [f for f in os.listdir(d) if f.endswith('.png')]
    want = int(json.load(open(plan, encoding='utf-8'))['length'] * 30) - 2
    newest = max([os.path.getmtime(os.path.join(d, f)) for f in pngs] or [0])
    return len(pngs) >= want and time.time() - newest > 60


if __name__ == '__main__':
    a = sys.argv[1:]
    if a and a[0] == 'all':
        # Encode and compose every lesson whose render is complete and not yet composed; copy to Downloads.
        import shutil
        proj = _project()
        for f in sorted(os.listdir(os.path.join(proj, 'Saved', 'Signs'))):
            take = f[:-len('_plan.json')] if f.endswith('_plan.json') else None
            if not take or take in ('Test',) or (a[1:] and take not in a[1:]):
                continue      # "all Video2 Video3" limits it to those (a stale render was picked up once)
            d = os.path.join(proj, 'Saved', 'MovieRenders', '%s_signs' % take)
            side = os.path.join(d, '%s_signs_side_by_side.mp4' % take)
            if os.path.exists(side) and os.path.getmtime(side) > os.path.getmtime(os.path.join(proj, 'Saved', 'Signs', f)) or not rendered(take):
                continue
            encode(take)
            compose(take)
            plan = json.load(open(os.path.join(proj, 'Saved', 'Signs', f), encoding='utf-8'))
            # "Grammar Checkup #1 ｜ Subject Pronouns ｜ _be_ Verbs ｜ Basic English Grammar Course [id]"
            #   -> "Grammar Checkup #1 - Subject Pronouns - 'be' Verbs"
            import re
            title = os.path.basename(plan['video']).rsplit(' [', 1)[0].replace(' ｜ Basic English Grammar Course', '')
            title = re.sub(r"_(\w+)_", r"'\1'", title.replace(' ｜ ', ' - ').replace(' ⧸ ', '-').replace('⧸', '-'))
            # <OUTPUT_DIR>/Video <n> - <title>/ (the layout the user's videos were sorted into, 2026-11-28)
            out = os.path.join(OUTPUT_DIR, 'Video %s - %s' % (take[5:], title))
            os.makedirs(out, exist_ok=True)
            shutil.copy(side, os.path.join(out, '%s word signs - side by side (720p30).mp4' % take))
            shutil.copy(os.path.join(d, '%s_signs.mp4' % take), os.path.join(out, '%s word signs - avatar only with audio (720p30).mp4' % take))
            print('done', take, out)
    else:
        compose(*(a or ['Video7']))
