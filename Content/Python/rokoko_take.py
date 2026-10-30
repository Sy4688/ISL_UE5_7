"""Rokoko Studio take -> Vivian, as one Sequencer take in the studio.

Editor console (backtick key):
    py rokoko_take.py Video8
        Finds Video8_ue5.fbx, Video8_PART2_ue5.fbx, Video8_PART3_ue5.fbx ... in Downloads (case ignored).
    py rokoko_take.py Video8 "D:/Captures/a.fbx" "D:/Captures/b.fbx"     explicit files, in order
    py rokoko_take.py Video8 --dir "D:/Captures" --blend 0.5 --replace
    py rokoko_take.py Video8 --lesson aN1dAHdHsLg
        Also puts the lesson's audio and subtitle lines on the timeline and places the parts to match the speech.
        The lesson comes from D:/SignSaathi/Dataset (Videos/... [<id>].mp4, SRT numbered as in Video Links.txt).
    py rokoko_take.py Video7 --lesson aN1dAHdHsLg --resync
        The same for a take already imported: rebuilds only its sequence (hand trims in it are lost).

Python:
    import rokoko_take
    rokoko_take.run('Video8', lesson='aN1dAHdHsLg')
    rokoko_take.add_lesson('Video7', 'aN1dAHdHsLg')
    rokoko_take.render('Video8')     # Movie Render Queue, PNG frames + MP4 under Saved/MovieRenders/Video8

What it builds (Main must be the open level):
    /Game/Rokoko/<Take>/Source/   SK_Rokoko_<Take> (+ skeleton) and the raw A_<Take>_PartN_Rokoko
    /Game/Rokoko/<Take>/Rig/      IK_Rokoko_<Take>, RTG_<Take>_to_Vivian (auto chains, target aligned to the T-pose)
    /Game/Rokoko/<Take>/          A_<Take>_PartN retargeted to Vivian, LS_<Take>_Take
    /Game/Rokoko/Rig/IK_Vivian    shared target rig, made once

After retargeting, each part's root track is rewritten: translation zeroed (Rokoko leaves the actor's spot in the
capture volume there, Video 7 was 1.3 m off) and yaw set so the median facing points at the camera. Re-running the
retarget by hand undoes that; call fix_root() again.

The sequence puts the parts on one row, each starting BLEND seconds before the previous one ends, so Sequencer
crossfades the overlap. Drag or trim a part in Sequencer and the overlap stays the blend.
--replace deletes the take's assets first and empties its sequence, so edits made to the sequence are lost.
"""
import glob
import math
import os
import re
import sys

import unreal

TARGET_MESH = '/Game/MetaHumans/Vivian/Body/f_tal_nrw_body'
TARGET_RIG = '/Game/Rokoko/Rig/IK_Vivian'
AVATAR_LABEL = 'BP_Vivian'
CAMERA_LABEL = 'StudioCam'
BLEND = 0.5

eal = unreal.EditorAssetLibrary
AL = unreal.AnimationLibrary
APE = unreal.AnimPoseExtensions
SOURCE = unreal.RetargetSourceOrTarget.SOURCE
TARGET = unreal.RetargetSourceOrTarget.TARGET


def _tools():
    return unreal.AssetToolsHelpers.get_asset_tools()


def _folder(take, sub=''):
    return '/Game/Rokoko/%s%s' % (take, '/' + sub if sub else '')


def find_parts(take, folder=None):
    """FBX files named <take>_ue5.fbx (part 1) and <take>_PART<n>_ue5.fbx, ordered by part."""
    folder = folder or os.path.join(os.path.expanduser('~'), 'Downloads')
    pattern = re.compile(r'^%s(?:_PART(\d+))?(?:_ue5)?\.fbx$' % re.escape(take), re.IGNORECASE)
    parts = []
    for path in glob.glob(os.path.join(folder, '*.fbx')):
        m = pattern.match(os.path.basename(path))
        if m:
            parts.append((int(m.group(1) or 1), path))
    parts.sort()
    numbers = [n for n, _ in parts]
    if numbers != list(range(1, len(numbers) + 1)):
        raise RuntimeError('Expected parts 1..N for %s in %s, found %s' % (take, folder, numbers or 'none'))
    return [p for _, p in parts]


def _fbx_options(skeleton=None):
    ui = unreal.FbxImportUI()
    ui.set_editor_property('automated_import_should_detect_type', False)
    ui.set_editor_property('import_mesh', skeleton is None)
    ui.set_editor_property('import_as_skeletal', True)
    ui.set_editor_property('mesh_type_to_import',
                           unreal.FBXImportType.FBXIT_SKELETAL_MESH if skeleton is None else unreal.FBXImportType.FBXIT_ANIMATION)
    ui.set_editor_property('import_animations', True)
    ui.set_editor_property('import_materials', False)
    ui.set_editor_property('import_textures', False)
    ui.set_editor_property('create_physics_asset', False)
    if skeleton:
        ui.set_editor_property('skeleton', skeleton)
    ui.get_editor_property('skeletal_mesh_import_data').set_editor_property('import_morph_targets', True)
    anim = ui.get_editor_property('anim_sequence_import_data')
    # Rokoko's anim stack has no time span, so take the length from the keys.
    anim.set_editor_property('animation_length', unreal.FBXAnimationLengthImportType.FBXALIT_ANIMATED_KEY)
    anim.set_editor_property('import_bone_tracks', True)
    anim.set_editor_property('import_custom_attribute', True)
    anim.set_editor_property('use_default_sample_rate', False)
    anim.set_editor_property('custom_sample_rate', 0)
    anim.set_editor_property('do_not_import_curve_with_zero', False)
    return ui


def _import(fbx, dest, name, skeleton=None):
    task = unreal.AssetImportTask()
    task.set_editor_property('filename', fbx)
    task.set_editor_property('destination_path', dest)
    task.set_editor_property('destination_name', name)
    task.set_editor_property('replace_existing', True)
    task.set_editor_property('automated', True)
    task.set_editor_property('options', _fbx_options(skeleton))
    _tools().import_asset_tasks([task])
    paths = list(task.get_editor_property('imported_object_paths'))
    if not paths:
        raise RuntimeError('Importing %s produced nothing' % fbx)
    return paths


def import_parts(take, files):
    """Part 1 brings the Rokoko mesh and skeleton; the other parts import onto that skeleton."""
    src = _folder(take, 'Source')
    mesh_name = 'SK_Rokoko_%s' % take
    cvar = 'Interchange.FeatureFlags.Import.FBX'
    old = unreal.SystemLibrary.get_console_variable_int_value(cvar)
    # The legacy importer honours FbxImportUI; Interchange would need its own pipeline settings.
    unreal.SystemLibrary.execute_console_command(None, '%s 0' % cvar)
    try:
        _import(files[0], src, mesh_name)
        mesh = unreal.load_asset('%s/%s' % (src, mesh_name))
        skeleton = mesh.get_editor_property('skeleton')
        raw = []
        first = '%s/%s_Anim' % (src, mesh_name)
        part1 = '%s/A_%s_Part1_Rokoko' % (src, take)
        eal.rename_asset(first, part1)
        raw.append(unreal.load_asset(part1))
        for i, fbx in enumerate(files[1:], start=2):
            name = 'A_%s_Part%d_Rokoko' % (take, i)
            _import(fbx, src, name, skeleton)
            raw.append(unreal.load_asset('%s/%s' % (src, name)))
    finally:
        unreal.SystemLibrary.execute_console_command(None, '%s %d' % (cvar, old))
    for f, a in zip(files, raw):
        print('  imported %s: %.2f s, %d curves' % (os.path.basename(f), a.get_play_length(),
                                                     len(AL.get_animation_curve_names(a, unreal.RawCurveTrackTypes.RCT_FLOAT))))
    return mesh, raw


def _new_asset(path, cls, factory):
    folder, name = path.rsplit('/', 1)
    if eal.does_asset_exist(path):
        eal.delete_asset(path)
    return _tools().create_asset(name, folder, cls, factory)


def _make_rig(path, mesh):
    rig = _new_asset(path, unreal.IKRigDefinition, unreal.IKRigDefinitionFactory())
    c = unreal.IKRigController.get_controller(rig)
    c.set_skeletal_mesh(mesh)
    c.apply_auto_generated_retarget_definition()
    c.apply_auto_fbik()
    eal.save_loaded_asset(rig)
    return rig


def make_retargeter(take, source_mesh, target_mesh=TARGET_MESH):
    target_mesh = unreal.load_asset(target_mesh)
    tgt_rig = unreal.load_asset(TARGET_RIG) if eal.does_asset_exist(TARGET_RIG) else _make_rig(TARGET_RIG, target_mesh)
    src_rig = _make_rig('%s/IK_Rokoko_%s' % (_folder(take, 'Rig'), take), source_mesh)
    rtg = _new_asset('%s/RTG_%s_to_Vivian' % (_folder(take, 'Rig'), take), unreal.IKRetargeter, unreal.IKRetargetFactory())
    c = unreal.IKRetargeterController.get_controller(rtg)
    c.set_ik_rig(SOURCE, src_rig)
    c.set_ik_rig(TARGET, tgt_rig)
    c.set_preview_mesh(SOURCE, source_mesh)
    c.set_preview_mesh(TARGET, target_mesh)
    c.remove_all_ops()
    c.add_default_ops()
    c.assign_ik_rig_to_all_ops(SOURCE, src_rig)
    c.assign_ik_rig_to_all_ops(TARGET, tgt_rig)
    c.auto_map_chains(unreal.AutoMapChainType.EXACT, True)
    # Rokoko's bind pose is a T-pose and the MetaHuman's an A-pose: pose the target to match.
    c.auto_align_all_bones(TARGET)
    unmapped = [ch.get_editor_property('chain_name') for ch in unreal.IKRigController.get_controller(tgt_rig).get_retarget_chains()
                if str(c.get_source_chain(ch.get_editor_property('chain_name'))) in ('None', '')]
    if unmapped:
        unreal.log_warning('rokoko_take: target chains with no source: %s' % unmapped)
    eal.save_loaded_asset(rtg)
    return rtg


def retarget(take, raw, source_mesh, rtg, target_mesh=TARGET_MESH):
    ar = unreal.AssetRegistryHelpers.get_asset_registry()
    data = [ar.get_asset_by_object_path(a.get_path_name()) for a in raw]
    made = unreal.IKRetargetBatchOperation.duplicate_and_retarget(
        data, source_mesh, unreal.load_asset(target_mesh), rtg, '_Rokoko', '', '', '', False)
    out = []
    for d in made:
        name = str(d.asset_name)
        dst = '%s/%s' % (_folder(take), name)
        if str(d.package_name) != dst:
            eal.rename_asset(str(d.package_name), dst)
        out.append(unreal.load_asset(dst))
    out.sort(key=lambda a: int(re.search(r'_Part(\d+)$', a.get_name()).group(1)))
    return out


def _facing(anim, frame):
    """Yaw of the shoulder line; 0 means facing the mesh's forward (+Y), which BP_Vivian turns toward the camera."""
    opts = unreal.AnimPoseEvaluationOptions()
    opts.set_editor_property('evaluation_type', unreal.AnimDataEvalType.RAW)
    pose = APE.get_anim_pose_at_frame(anim, frame, opts)
    l = APE.get_bone_pose(pose, 'upperarm_l', unreal.AnimPoseSpaces.WORLD).translation
    r = APE.get_bone_pose(pose, 'upperarm_r', unreal.AnimPoseSpaces.WORLD).translation
    return math.degrees(math.atan2(l.y - r.y, l.x - r.x))


def _median_facing(anim, samples=60):
    frames = AL.get_num_frames(anim)
    yaws = sorted(_facing(anim, f) for f in range(0, frames, max(1, frames // samples)))
    return yaws[len(yaws) // 2]


def fix_root(anim):
    """Zero the root's translation and turn it so the median facing is 0. Safe to run again."""
    frames = AL.get_num_frames(anim)
    facing = _median_facing(anim)
    q = AL.get_bone_poses_for_frame(anim, ['root'], 0, False)[0].rotation
    yaw = math.degrees(2 * math.atan2(q.z, q.w)) - facing
    half = math.radians(yaw) / 2
    keys = frames + 1
    ctrl = anim.get_editor_property('controller')
    ctrl.open_bracket('Rokoko root fix', False)
    ctrl.set_bone_track_keys('root', [unreal.Vector(0, 0, 0)] * keys, [unreal.Quat(0, 0, math.sin(half), math.cos(half))] * keys,
                             [unreal.Vector(1, 1, 1)] * keys, False)
    ctrl.close_bracket(False)
    eal.save_loaded_asset(anim)
    after = _median_facing(anim)
    print('  %s: facing %.1f -> %.1f deg, root yaw %.1f' % (anim.get_name(), facing, after, yaw))
    return facing, after


def _level_actor(label):
    for a in unreal.get_editor_subsystem(unreal.EditorActorSubsystem).get_all_level_actors():
        if a.get_actor_label() == label:
            return a
    return None


def _empty_sequence(take):
    """LS_<take>_Take, emptied if it exists. Emptied rather than deleted: deleting a sequence Sequencer had open can
    fail while the editor still holds it, which leaves the package half-deleted."""
    path = '%s/LS_%s_Take' % (_folder(take), take)
    if not eal.does_asset_exist(path):
        return _tools().create_asset(path.rsplit('/', 1)[1], _folder(take), unreal.LevelSequence, unreal.LevelSequenceFactoryNew())
    seq = unreal.load_asset(path)
    for t in list(seq.get_tracks()):
        seq.remove_track(t)
    # Children (components) before the actors they hang under.
    for b in sorted(seq.get_bindings(), key=lambda b: b.get_parent() is None):
        b.remove()
    seq.delete_marked_frames()
    return seq


def build_sequence(take, anims, blend=BLEND, placements=None, lesson=None):
    """placements: per part (timeline start, seconds trimmed from its head, seconds trimmed from its tail).
    Without them the parts run back to back, overlapping by `blend`. lesson (from load_lesson) adds the lesson's
    audio and a marker per subtitle line, on the lesson's own clock."""
    avatar = _level_actor(AVATAR_LABEL)
    if avatar is None:
        raise RuntimeError('No %s in the open level; open Main first' % AVATAR_LABEL)
    body = [c for c in avatar.get_components_by_class(unreal.SkeletalMeshComponent) if c.get_name() == 'Body'][0]
    unreal.LevelSequenceEditorBlueprintLibrary.close_level_sequence()
    seq = _empty_sequence(take)
    fps = round(AL.get_num_frames(anims[0]) / anims[0].get_play_length())
    seq.set_display_rate(unreal.FrameRate(fps, 1))
    tick = seq.get_tick_resolution()
    ticks_per_s = tick.numerator / tick.denominator
    blend_ticks = int(blend * ticks_per_s)

    if placements is None:
        placements, start = [], 0.0
        for anim in anims:
            placements.append((start, 0.0, 0.0))
            start += anim.get_play_length() - blend

    seq.add_possessable(avatar)
    track = seq.add_possessable(body).add_track(unreal.MovieSceneSkeletalAnimationTrack)
    track.set_display_name('Interpreter (Rokoko)')
    end = 0
    for i, (anim, (start, head, tail)) in enumerate(zip(anims, placements)):
        length = anim.get_play_length() - head - tail
        sec = track.add_section()
        sec.set_range(round(start * fps), round((start + length) * fps))
        sec.set_row_index(0)
        params = sec.get_editor_property('params')
        params.set_editor_property('animation', anim)
        params.set_editor_property('start_frame_offset', unreal.FrameNumber(int(round(head * ticks_per_s))))
        params.set_editor_property('end_frame_offset', unreal.FrameNumber(int(round(tail * ticks_per_s))))
        sec.set_editor_property('params', params)
        sec.set_completion_mode(unreal.MovieSceneCompletionMode.RESTORE_STATE)
        easing = sec.get_editor_property('easing')
        if i > 0:
            easing.import_text('(AutoEaseInDuration=%d)' % blend_ticks)
        if i < len(anims) - 1:
            easing.import_text('(AutoEaseOutDuration=%d)' % blend_ticks)
        sec.set_editor_property('easing', easing)
        print('  part %d %s: %.2f-%.2f s on the timeline (its own %.2f-%.2f s)' % (
            i + 1, anim.get_name(), start, start + length, head, head + length))
        end = max(end, round((start + length) * fps))

    if lesson:
        end = max(end, round(lesson['length'] * fps))
        audio = seq.add_track(unreal.MovieSceneAudioTrack)
        audio.set_display_name('Lesson audio')
        a = audio.add_section()
        a.set_sound(lesson['sound'])
        a.set_range(0, round(lesson['length'] * fps))
        for t0, _, text in lesson['cues']:
            mark = unreal.MovieSceneMarkedFrame()
            mark.set_editor_property('frame_number', unreal.FrameNumber(int(t0 * ticks_per_s)))
            mark.set_editor_property('label', text if len(text) <= 48 else text[:47] + '…')
            seq.add_marked_frame(mark)

    camera = _level_actor(CAMERA_LABEL)
    if camera:
        cut = seq.add_track(unreal.MovieSceneCameraCutTrack).add_section()
        cut.set_range(0, end)
        cut.set_camera_binding_id(seq.get_binding_id(seq.add_possessable(camera)))
    else:
        unreal.log_warning('rokoko_take: no %s in the level, so the take has no camera cut' % CAMERA_LABEL)
    seq.set_playback_start(0)
    seq.set_playback_end(end)
    seq.set_view_range_start(-1)
    seq.set_view_range_end(end / fps + 1)
    seq.set_work_range_start(0)
    seq.set_work_range_end(end / fps)
    eal.save_loaded_asset(seq)
    print('  %s: %.2f s' % (seq.get_path_name().split('.')[0], end / fps))
    return seq


# --- Lesson reference and automatic sync --------------------------------------------------------------------------

DATASET = r'D:\SignSaathi\Dataset'
SYNC_HZ = 10
RESTART_WINDOW = 90.0   # how far back (s) a later part may start re-signing
ARM_BONES = ['upperarm_l', 'lowerarm_l', 'hand_l', 'upperarm_r', 'lowerarm_r', 'hand_r']
MOUTH_CURVES = ['jawOpen', 'mouthClose', 'mouthFunnel', 'mouthPucker', 'mouthLowerDownLeft', 'mouthUpperUpLeft']


def find_lesson(youtube_id):
    """The lesson video in Dataset/Videos ('... [<id>].mp4') and its subtitles, numbered as in Video Links.txt."""
    videos = [p for p in glob.glob(os.path.join(DATASET, 'Videos', '*.mp4')) if '[%s]' % youtube_id in os.path.basename(p)]
    if not videos:
        raise RuntimeError('No video for %s in %s' % (youtube_id, os.path.join(DATASET, 'Videos')))
    srt = None
    for line in open(os.path.join(DATASET, 'Video Links.txt'), encoding='utf-8', errors='replace'):
        m = re.match(r'\s*(\d+)\s*-\s*\S*%s' % re.escape(youtube_id), line)
        if m:
            found = glob.glob(os.path.join(DATASET, 'SRT Files', '%02d - *.srt' % int(m.group(1))))
            srt = found[0] if found else None
    return videos[0], srt


def _parse_srt(path):
    stamp = lambda s: int(s[:2]) * 3600 + int(s[3:5]) * 60 + int(s[6:8]) + int(s[9:12]) / 1000.0
    text = open(path, encoding='utf-8', errors='replace').read().replace('\r', '')
    return [(stamp(a), stamp(b), ' '.join(body.split()))
            for a, b, body in re.findall(r'(\d\d:\d\d:\d\d,\d\d\d) --> (\d\d:\d\d:\d\d,\d\d\d)[^\n]*\n(.*?)(?:\n\n|\Z)', text, re.S)]


def load_lesson(take, youtube_id):
    """Import the lesson's audio as a SoundWave, and read its speech envelope and subtitles."""
    import array
    import subprocess
    video, srt = find_lesson(youtube_id)
    ffmpeg = _ffmpeg()
    if not ffmpeg:
        raise RuntimeError('ffmpeg is needed to read the lesson audio')
    tmp = os.path.join(unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_saved_dir()), 'Temp', 'rokoko_take')
    os.makedirs(tmp, exist_ok=True)
    wav = os.path.join(tmp, 'SW_%s_Lesson.wav' % take)
    raw = os.path.join(tmp, '%s_lesson_8k.raw' % take)
    flags = getattr(subprocess, 'CREATE_NO_WINDOW', 0)
    subprocess.run([ffmpeg, '-v', 'error', '-y', '-i', video, '-vn', '-ac', '1', '-ar', '24000', '-acodec', 'pcm_s16le', wav], check=True, creationflags=flags)
    subprocess.run([ffmpeg, '-v', 'error', '-y', '-i', video, '-vn', '-ac', '1', '-ar', '8000', '-f', 's16le', raw], check=True, creationflags=flags)

    task = unreal.AssetImportTask()
    task.set_editor_property('filename', wav)
    task.set_editor_property('destination_path', _folder(take, 'Lesson'))
    task.set_editor_property('replace_existing', True)
    task.set_editor_property('automated', True)
    task.set_editor_property('save', True)
    _tools().import_asset_tasks([task])
    sound = unreal.load_asset('%s/SW_%s_Lesson' % (_folder(take, 'Lesson'), take))

    samples = array.array('h')
    samples.frombytes(open(raw, 'rb').read())
    step = 8000 // SYNC_HZ
    env = [math.log(math.sqrt(sum(v * v for v in samples[i:i + step]) / step) / 32768.0 + 1e-4)
           for i in range(0, len(samples) - step + 1, step)]
    cues = _parse_srt(srt) if srt else []
    print('  lesson %s: %.1f s, %d subtitle lines (%s)' % (os.path.basename(video), len(samples) / 8000.0, len(cues),
                                                          os.path.basename(srt) if srt else 'no SRT found'))
    return dict(sound=sound, length=len(samples) / 8000.0, envelope=env, cues=cues, video=video)


def _smooth(x, k=5):
    h = k // 2
    return [sum(x[max(0, i - h):i + h + 1]) / len(x[max(0, i - h):i + h + 1]) for i in range(len(x))]


def _z(x):
    m = sum(x) / len(x)
    sd = math.sqrt(sum((v - m) ** 2 for v in x) / len(x)) or 1.0
    return [(v - m) / sd for v in x]


def _corr(a, b):
    n = len(a)
    ma, mb = sum(a) / n, sum(b) / n
    cov = sum((x - ma) * (y - mb) for x, y in zip(a, b))
    va = sum((x - ma) ** 2 for x in a)
    vb = sum((y - mb) ** 2 for y in b)
    return cov / math.sqrt(va * vb) if va > 0 and vb > 0 else 0.0


def _quat_angle(a, b):
    d = abs(a[0] * b[0] + a[1] * b[1] + a[2] * b[2] + a[3] * b[3])
    return 2 * math.acos(min(1.0, d))


def _activity(anim):
    """Per 1/SYNC_HZ s: arm rotations, arm angular speed and mouth movement."""
    frames = AL.get_num_frames(anim)
    fps = frames / anim.get_play_length()
    step = max(1, int(round(fps / SYNC_HZ)))
    poses = []
    for f in range(0, frames, step):
        poses.append([(p.rotation.x, p.rotation.y, p.rotation.z, p.rotation.w)
                      for p in AL.get_bone_poses_for_frame(anim, ARM_BONES, f, False)])
    speed = [0.0] + [sum(_quat_angle(a, b) for a, b in zip(p0, p1)) for p0, p1 in zip(poses, poses[1:])]
    mouth = [0.0] * len(poses)
    for name in MOUTH_CURVES:
        try:
            times, values = AL.get_float_keys(anim, name)
        except Exception:
            continue
        if not values:
            continue
        idx = lambda t: min(len(values) - 1, max(0, int(round(t * len(values) / anim.get_play_length()))))
        for k in range(1, len(poses)):
            mouth[k] += abs(values[idx(k / SYNC_HZ)] - values[idx((k - 1) / SYNC_HZ)])
    return poses, speed, mouth


def _continuity(prev_speed, speed, prev_len):
    """Where (seconds into the previous part) this part's opening, after its first 3 s, best matches the previous
    part's arm movement. Returns ((r, offset of this part's start), margin over the next match more than 3 s away)."""
    prev_sig, sig = _z(_smooth(prev_speed)), _z(_smooth(speed))
    q0, q1 = 3 * SYNC_HZ, min(len(sig), 33 * SYNC_HZ)
    if q1 - q0 < 10 * SYNC_HZ:
        return None
    q = sig[q0:q1]
    scores = []
    for d in range(int(max(0.0, prev_len - RESTART_WINDOW - 10) * SYNC_HZ), int(prev_len * SYNC_HZ)):
        a0, a1 = q0 + d, q1 + d
        if a1 > len(prev_sig):
            break
        scores.append((_corr(q, prev_sig[a0:a1]), d / float(SYNC_HZ)))
    if not scores:
        return None
    scores.sort(reverse=True)
    runner_up = next((s for s in scores if abs(s[1] - scores[0][1]) > 3), (0.0, 0.0))
    return scores[0], scores[0][0] - runner_up[0]


def auto_sync(anims, lesson, blend=BLEND):
    """Place part 1 on the lesson clock where its hand and mouth activity best follows the lesson's speech, and each
    later part where its opening best matches the previous part's movement (falling back to the speech match). Then
    switch parts in the first half of each overlap, where the two arm poses are closest and the arms slowest.
    Returns placements for build_sequence. These are estimates: check them by ear in Sequencer."""
    speech = _z(_smooth(lesson['envelope']))
    n_speech = len(speech)
    acts = [_activity(a) for a in anims]
    starts = []
    for k, (anim, (poses, speed, mouth)) in enumerate(zip(anims, acts)):
        sig = _z([a + b for a, b in zip(_z(_smooth(speed)), _z(_smooth(mouth)))])
        n = len(sig)
        length = anim.get_play_length()
        if k == 0:
            lo, hi = -30.0, 30.0
        else:
            # A restart re-signs a little of what came before: at most RESTART_WINDOW seconds back.
            prev_end = starts[-1] + anims[k - 1].get_play_length()
            lo, hi = max(starts[-1] + 1, prev_end - RESTART_WINDOW), prev_end + 10
        need = min(n, int(0.8 * n), 60 * SYNC_HZ)
        scores = []
        for lag in range(int(lo * SYNC_HZ), int(hi * SYNC_HZ) + 1):
            a0, a1 = max(0, -lag), min(n, n_speech - lag)
            if a1 - a0 >= need:
                scores.append((_corr(sig[a0:a1], speech[a0 + lag:a1 + lag]), lag / float(SYNC_HZ)))
        if not scores:
            raise RuntimeError('Part %d does not fit the lesson' % (k + 1))
        scores.sort(reverse=True)
        best = scores[0]
        runner_up = next((s for s in scores if abs(s[1] - best[1]) > 3), None)
        print('  part %d best matches the speech starting at %+.1f s on the lesson clock (r = %.2f; next best %s)' % (
            k + 1, best[1], best[0], '%.2f at %+.1f s' % runner_up if runner_up else 'none'))
        start = best[1]
        if k > 0:
            # What matters at the switch is that this part picks up where the previous one is, so match its first
            # half minute against the previous part's movement (the interpreter's delay can differ after a restart).
            cont = _continuity(acts[k - 1][1], speed, anims[k - 1].get_play_length())
            if cont:
                (c, offset), margin = cont
                print('  part %d matches part %d %.1f s into it (r = %.2f, %.2f above the next match)' % (k + 1, k, offset, c, margin))
                if c >= 0.3 and margin >= 0.1:
                    start = starts[-1] + offset
        starts.append(start)
        print('  part %d placed at %+.1f s' % (k + 1, start))

    # Switch point inside each overlap.
    cuts = []
    for k in range(1, len(anims)):
        p_prev, s_prev = acts[k - 1][0], acts[k - 1][1]
        p_next, s_next = acts[k][0], acts[k][1]
        prev_end = starts[k - 1] + anims[k - 1].get_play_length()
        overlap_end = min(prev_end, starts[k] + anims[k].get_play_length())
        # Switch in the first half of the overlap: the earlier part stopped for a reason, usually a slip near its end.
        lo = starts[k] + 3.0
        hi = lo + max(0.0, (overlap_end - 3.0 - lo) / 2)
        best = None
        t = lo
        while t <= hi:
            i0 = int(round((t - starts[k - 1]) * SYNC_HZ))
            i1 = int(round((t - starts[k]) * SYNC_HZ))
            if 0 <= i0 < len(p_prev) and 0 <= i1 < len(p_next):
                score = sum(_quat_angle(a, b) for a, b in zip(p_prev[i0], p_next[i1])) + 0.5 * (s_prev[i0] + s_next[i1])
                if best is None or score < best[0]:
                    best = (score, t)
            t += 1.0 / SYNC_HZ
        cut = best[1] if best else (starts[k] + overlap_end) / 2
        cuts.append(cut)
        print('  switch from part %d to part %d at %.1f s (overlap %.1f-%.1f s)' % (k, k + 1, cut, starts[k], overlap_end))

    placements = []
    for k, anim in enumerate(anims):
        length = anim.get_play_length()
        vis_start = max(0.0, starts[k]) if k == 0 else cuts[k - 1] - blend / 2
        vis_end = cuts[k] + blend / 2 if k < len(anims) - 1 else starts[k] + length
        head = max(0.0, vis_start - starts[k])
        tail = max(0.0, starts[k] + length - vis_end)
        placements.append((starts[k] + head, head, tail))
    return placements


def _take_anims(take):
    paths = [p.split('.')[0] for p in eal.list_assets(_folder(take), recursive=False)]
    parts = sorted((int(m.group(1)), p) for p in paths for m in [re.search(r'/A_%s_Part(\d+)$' % re.escape(take), p)] if m)
    return [unreal.load_asset(p) for _, p in parts]


def add_lesson(take, youtube_id, sync=True, blend=BLEND):
    """Rebuild the take's sequence on the lesson's clock: lesson audio, subtitle markers and, with sync, the parts
    placed and trimmed to match the speech. Replaces LS_<take>_Take, so trims made by hand in it are lost."""
    anims = _take_anims(take)
    if not anims:
        raise RuntimeError('No A_%s_PartN in %s; run the take first' % (take, _folder(take)))
    lesson = load_lesson(take, youtube_id)
    placements = auto_sync(anims, lesson, blend) if sync else None
    seq = build_sequence(take, anims, blend, placements, lesson)
    _open(seq)
    return seq


def _open(seq):
    lse = unreal.LevelSequenceEditorBlueprintLibrary
    lse.open_level_sequence(seq)
    lse.set_lock_camera_cut_to_viewport(True)
    lse.set_current_time(0)


def run(take, files=None, folder=None, blend=BLEND, replace=False, lesson=None):
    """lesson: the YouTube ID of the lesson the take interprets; adds its audio and subtitles and syncs the parts."""
    files = files or find_parts(take, folder)
    if eal.does_directory_exist(_folder(take)) and eal.list_assets(_folder(take), recursive=True):
        if not replace:
            raise RuntimeError('%s already exists; pass replace=True (or --replace) to rebuild it' % _folder(take))
        unreal.LevelSequenceEditorBlueprintLibrary.close_level_sequence()
        # Keep the sequence asset (see _empty_sequence); emptying it first frees everything else to be deleted.
        seq_path = '%s/LS_%s_Take' % (_folder(take), take)
        if eal.does_asset_exist(seq_path):
            eal.save_loaded_asset(_empty_sequence(take))
        for p in eal.list_assets(_folder(take), recursive=True):
            if p.split('.')[0] != seq_path:
                eal.delete_asset(p)
    print('rokoko_take %s: %d part(s)' % (take, len(files)))
    with unreal.ScopedSlowTask(5, 'Rokoko take %s' % take) as task:
        task.make_dialog()
        task.enter_progress_frame(1, 'Importing FBX')
        mesh, raw = import_parts(take, files)
        task.enter_progress_frame(1, 'Building retargeter')
        rtg = make_retargeter(take, mesh)
        task.enter_progress_frame(1, 'Retargeting to Vivian')
        anims = retarget(take, raw, mesh, rtg)
        task.enter_progress_frame(1, 'Recentring and facing the camera')
        for a in anims:
            fix_root(a)
        task.enter_progress_frame(1, 'Building the sequence' + (' on the lesson clock' if lesson else ''))
        if lesson:
            les = load_lesson(take, lesson)
            seq = build_sequence(take, anims, blend, auto_sync(anims, les, blend), les)
        else:
            seq = build_sequence(take, anims, blend)
    eal.save_directory(_folder(take), only_if_is_dirty=True)
    _open(seq)
    print('rokoko_take %s done: open in Sequencer, press Space to play' % take)
    return seq


_render_state = {}


def _ffmpeg():
    import shutil
    for p in (shutil.which('ffmpeg'), r'C:\ffmpeg\ffmpeg.exe'):
        if p and os.path.exists(p):
            return p
    return None


def _encode_mp4(executor, success):
    import subprocess
    s = _render_state
    if not success:
        unreal.log_warning('rokoko_take: render of %s failed, no MP4' % s.get('take'))
        return
    ffmpeg = _ffmpeg()
    if not ffmpeg:
        unreal.log_warning('rokoko_take: frames are in %s; no ffmpeg found to make an MP4' % s['out_dir'])
        return
    mp4 = os.path.join(s['out_dir'], '%s.mp4' % s['take'])
    cmd = [ffmpeg, '-y', '-framerate', str(s['fps']), '-start_number', str(s['first']),
           '-i', os.path.join(s['out_dir'], '%s_%%04d.png' % s['take'])]
    # The lesson audio from add_lesson, cut to the rendered range, so the sync can be checked in the video.
    wav = os.path.join(unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_saved_dir()), 'Temp', 'rokoko_take',
                       'SW_%s_Lesson.wav' % s['take'])
    if os.path.exists(wav):
        cmd += ['-ss', '%.3f' % (s['first'] / float(s['fps'])), '-i', wav, '-c:a', 'aac', '-b:a', '160k', '-shortest']
    cmd += ['-c:v', 'libx264', '-pix_fmt', 'yuv420p', '-crf', '16', mp4]
    # Runs in the background so the editor stays usable while it encodes.
    subprocess.Popen(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0))
    unreal.log('rokoko_take: encoding %s' % mp4)


def render(take, start_s=None, end_s=None, out_dir=None, temporal_samples=8, mp4=True):
    """Render the take to 1920x1080 PNG frames with Movie Render Queue (runs a Play In Editor session).

    With mp4=True and ffmpeg installed, <take>.mp4 is encoded next to the frames once the render finishes.
    """
    seq_path = '%s/LS_%s_Take' % (_folder(take), take)
    seq = unreal.load_asset(seq_path)
    fps = seq.get_display_rate().numerator
    out_dir = out_dir or os.path.join(unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_saved_dir()), 'MovieRenders', take)
    unreal.LevelSequenceEditorBlueprintLibrary.close_level_sequence()
    sub = unreal.get_editor_subsystem(unreal.MoviePipelineQueueSubsystem)
    queue = sub.get_queue()
    queue.delete_all_jobs()
    job = queue.allocate_new_job(unreal.MoviePipelineExecutorJob)
    job.sequence = unreal.SoftObjectPath(seq.get_path_name())
    job.map = unreal.SoftObjectPath(unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world().get_path_name())
    job.job_name = take
    cfg = job.get_configuration()
    o = cfg.find_or_add_setting_by_class(unreal.MoviePipelineOutputSetting)
    o.output_resolution = unreal.IntPoint(1920, 1080)
    o.output_directory = unreal.DirectoryPath(out_dir)
    o.file_name_format = '%s_{frame_number}' % take
    if start_s is not None or end_s is not None:
        o.use_custom_playback_range = True
        o.custom_start_frame = int(round((start_s or 0) * fps))
        o.custom_end_frame = int(round(end_s * fps)) if end_s is not None else seq.get_playback_end()
    cfg.find_or_add_setting_by_class(unreal.MoviePipelineDeferredPassBase)
    cfg.find_or_add_setting_by_class(unreal.MoviePipelineImageSequenceOutput_PNG)
    aa = cfg.find_or_add_setting_by_class(unreal.MoviePipelineAntiAliasingSetting)
    # Temporal samples spread over the camera's shutter (its motion blur amount), so StudioCam keeps a small one.
    aa.temporal_sample_count = temporal_samples
    aa.engine_warm_up_count = 60
    aa.render_warm_up_count = 30
    first = o.custom_start_frame if o.use_custom_playback_range else 0
    _render_state.clear()
    _render_state.update(take=take, out_dir=out_dir, fps=fps, first=first)
    executor = sub.render_queue_with_executor(unreal.MoviePipelinePIEExecutor)
    if mp4:
        _render_state['executor'] = executor
        executor.on_executor_finished_delegate.add_callable(_encode_mp4)
    print('rokoko_take: rendering %s to %s' % (take, out_dir))
    return out_dir


def _main(argv):
    if not argv:
        print(__doc__)
        return
    take, files, folder, blend, replace, lesson, resync = argv[0], [], None, BLEND, False, None, False
    i = 1
    while i < len(argv):
        a = argv[i]
        if a == '--dir':
            folder, i = argv[i + 1], i + 2
        elif a == '--blend':
            blend, i = float(argv[i + 1]), i + 2
        elif a == '--lesson':
            lesson, i = argv[i + 1], i + 2
        elif a == '--replace':
            replace, i = True, i + 1
        elif a == '--resync':
            resync, i = True, i + 1
        else:
            files.append(a)
            i += 1
    if resync:
        if not lesson:
            raise RuntimeError('--resync needs --lesson <YouTube ID>')
        add_lesson(take, lesson, blend=blend)
    else:
        run(take, files or None, folder, blend, replace, lesson)


if __name__ == '__main__':
    _main(sys.argv[1:])
