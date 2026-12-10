"""Alphabet + numbers video (owner Saranya, 2026-12-05): Vivian as the camera framed her, 1280x720 30 fps, with a
speech bubble above her head naming each letter/number after she signs it (plan 'bubbles'). No audio.

    python alphabet_video.py [take] [out.mp4]      (after render_many(['Alphabet_sync']))
"""
import json
import os
import subprocess
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import isl_demo_video as D  # noqa: E402
import sync_demo_video as Y  # noqa: E402

W, H = D.W, D.H
HEAD = (640, 268)       # top of her head in the camera frame (it rises to ~265 when she stands up straight)
BUBBLE_Y = 182
BIG = 52                # letter size in the bubble


def write_ass(plan, path):
    Y.BUBBLE_H = 78
    Y.CHAR_W = 34
    ev = Y.bubble_events(plan['bubbles'], head=HEAD, bubble_y=BUBBLE_Y, lo=12, hi=W - 12)
    head = ['[Script Info]', 'ScriptType: v4.00+', 'PlayResX: %d' % W, 'PlayResY: %d' % H, 'WrapStyle: 2', '',
            '[V4+ Styles]',
            'Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, '
            'Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, '
            'MarginL, MarginR, MarginV, Encoding',
            'Style: Bubble,Segoe UI,20,&H10FFFFFF,&H00FFFFFF,&H60000000,&H00000000,0,0,0,0,100,100,0,0,1,2,0,7,0,0,0,1',
            'Style: BubbleText,Segoe UI,%d,&H00201810,&H00FFFFFF,&H00000000,&H00000000,1,0,0,0,100,100,0,0,1,0,0,5,'
            '0,0,0,1' % BIG, '',
            '[Events]',
            'Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text']
    open(path, 'w', encoding='utf-8').write('\n'.join(head + ev) + '\n')
    return path


def compose(take='Alphabet_sync', out=None):
    proj = D._project()
    plan = json.load(open(os.path.join(proj, 'Saved', 'Signs', '%s_plan.json' % take), encoding='utf-8'))
    d = os.path.join(proj, 'Saved', 'MovieRenders', '%s_signs' % take)
    out = out or os.path.join(d, '%s_with_bubbles.mp4' % take)
    ass = write_ass(plan, os.path.join(d, '%s_bubbles.ass' % take))
    ass_f = ass.replace('\\', '/').replace(':', '\\:')
    cmd = [D.FFMPEG, '-y', '-v', 'error', '-i', os.path.join(d, '%s_signs.mp4' % take), '-vf',
           "scale=%d:%d,fps=30,subtitles='%s'" % (W, H, ass_f), '-an', '-c:v', 'libx264', '-crf', '20',
           '-pix_fmt', 'yuv420p', '-r', '30', out]
    subprocess.run(cmd, check=True)
    print(out)
    return out


if __name__ == '__main__':
    take = sys.argv[1] if len(sys.argv) > 1 else 'Alphabet_sync'
    Y.drop_restore_frame(take)
    D.encode(take)
    compose(take, out=sys.argv[2] if len(sys.argv) > 2 else None)
