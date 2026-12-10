"""Avatar-only version of the sync side-by-side video (owner Saranya, 2026-12-04): Vivian fills the 1280x720 frame,
with the same captions (English line, ISL gloss with the current word in amber, the current sign) and the same speech
bubbles, and the lesson's audio. No lesson video on screen.

    python sync_avatar_video.py Video2_sync [out.mp4]
Needs Saved/Signs/<take>_plan.json and the encoded render Saved/MovieRenders/<take>_signs/<take>_signs.mp4
(made by sync_demo_video.py).
"""
import json
import os
import re
import subprocess
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import isl_demo_video as D  # noqa: E402
import sync_demo_video as Y  # noqa: E402

W, H = D.W, D.H
ZOOM = 1.15            # the render scaled up a little: she stands small in the 1280x720 StudioCam frame
SHIFT = 225            # px cropped off the top of the scaled render: her head moves up, freeing a caption band
BAND = 117             # caption band at the bottom of the frame
BAND_Y = H - BAND      # 603
ENGLISH_Y = BAND_Y + 26
GLOSS_Y = BAND_Y + 76
SIGN_Y = BAND_Y - 12   # bottom of the sign label (bottom-centre anchored), just above the band
# Her head in this frame: render head top ~ y 300 at x 640 -> 300 * 1.15 - 225 = 120.
HEAD = (640, 140)
BUBBLE_Y = 58


def _move(line):
    """Re-place one of Paul's side-by-side caption events in the avatar-only frame (None = drop it)."""
    if not line.startswith('Dialogue:'):
        return line
    style = line.split(',', 4)[3]
    if style == 'Label':
        return None        # 'SPOKEN (ENGLISH)', 'SIGNED (ISL GLOSS)', 'SIGNSAATHI AVATAR': layout labels
    y = {'English': ENGLISH_Y, 'Gloss': GLOSS_Y, 'Sign': SIGN_Y}.get(style)
    if y is None:
        return line
    return re.sub(r'\\pos\(\d+,\d+\)', r'\\pos(%d,%d)' % (W // 2, y), line, count=1)


def write_ass(plan, path):
    total = max(plan['length'], plan.get('lesson_length', 0))
    D.write_ass(dict(plan, length=total), path)
    lines = [Y._fit_sign_label(l) for l in open(path, encoding='utf-8').read().rstrip('\n').split('\n')]
    lines = [m for m in (_move(l) for l in lines) if m is not None]
    i = lines.index('[Events]')
    lines[i - 1:i - 1] = [
        'Style: Bubble,Segoe UI,20,&H10FFFFFF,&H00FFFFFF,&H60000000,&H00000000,0,0,0,0,100,100,0,0,1,2,0,7,0,0,0,1',
        'Style: BubbleText,Segoe UI,%d,&H00201810,&H00FFFFFF,&H00000000,&H00000000,1,0,0,0,100,100,1,0,1,0,0,5,0,0,0,1'
        % Y.FONT]
    lines += Y.bubble_events(plan.get('bubbles', []), head=HEAD, bubble_y=BUBBLE_Y, lo=12, hi=W - 12)
    open(path, 'w', encoding='utf-8').write('\n'.join(lines) + '\n')
    return path


def compose(take, out=None):
    proj = D._project()
    plan = json.load(open(os.path.join(proj, 'Saved', 'Signs', '%s_plan.json' % take), encoding='utf-8'))
    d = os.path.join(proj, 'Saved', 'MovieRenders', '%s_signs' % take)
    avatar = os.path.join(d, '%s_signs.mp4' % take)
    out = out or os.path.join(d, '%s_signs_avatar_only.mp4' % take)
    total = max(plan['length'], plan.get('lesson_length', 0))
    ass = write_ass(plan, os.path.join(d, '%s_captions_avatar_only.ass' % take))
    zw, zh = int(W * ZOOM) // 2 * 2, int(H * ZOOM) // 2 * 2
    ass_f = ass.replace('\\', '/').replace(':', '\\:')
    graph = ('color=c=0x15181d:s=%dx%d:r=30[bg];[0:a]apad[aud];'
             '[1:v]scale=%d:%d,crop=%d:%d:%d:%d,fps=30,tpad=stop_mode=clone:stop_duration=900[av];'
             '[bg][av]overlay=0:0:shortest=1,drawbox=x=0:y=%d:w=%d:h=%d:color=0x15181d@1:t=fill,'
             'drawbox=x=0:y=%d:w=%d:h=1:color=0x3a4250@1:t=fill[b];'
             '[b]subtitles=\'%s\'[v]') % (W, H, zw, zh, W, BAND_Y, (zw - W) // 2, SHIFT,
                                          BAND_Y, W, BAND, BAND_Y, W, ass_f)
    cmd = [D.FFMPEG, '-y', '-v', 'error', '-i', plan['video'], '-i', avatar, '-filter_complex', graph, '-map', '[v]',
           '-map', '[aud]', '-c:v', 'libx264', '-crf', '20', '-pix_fmt', 'yuv420p', '-r', '30', '-c:a', 'aac',
           '-b:a', '160k', '-t', '%.2f' % total, out]
    subprocess.run(cmd, check=True)
    print(out)
    return out


def plain(take, out=None):
    """Vivian only, as the camera framed her, with the lesson audio: no captions, no bubbles (owner, 2026-12-04).
    The video runs the whole lesson; her last frame holds after the signing ends."""
    proj = D._project()
    plan = json.load(open(os.path.join(proj, 'Saved', 'Signs', '%s_plan.json' % take), encoding='utf-8'))
    d = os.path.join(proj, 'Saved', 'MovieRenders', '%s_signs' % take)
    out = out or os.path.join(d, '%s_signs_avatar_only.mp4' % take)
    total = max(plan['length'], plan.get('lesson_length', 0))
    graph = ('[1:v]scale=%d:%d,fps=30,tpad=stop_mode=clone:stop_duration=900[v];[0:a]apad[aud]') % (W, H)
    cmd = [D.FFMPEG, '-y', '-v', 'error', '-i', plan['video'], '-i', os.path.join(d, '%s_signs.mp4' % take),
           '-filter_complex', graph, '-map', '[v]', '-map', '[aud]', '-c:v', 'libx264', '-crf', '20',
           '-pix_fmt', 'yuv420p', '-r', '30', '-c:a', 'aac', '-b:a', '160k', '-t', '%.2f' % total, out]
    subprocess.run(cmd, check=True)
    print(out)
    return out


if __name__ == '__main__':
    args = [a for a in sys.argv[1:] if a != '--plain']
    fn = plain if '--plain' in sys.argv else compose
    fn(args[0] if args else 'Video2_sync', out=args[1] if len(args) > 1 else None)
