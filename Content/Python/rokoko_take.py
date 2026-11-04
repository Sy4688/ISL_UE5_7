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
    py rokoko_take.py Video7 --fix
        Re-applies the face clean-up and the arm clipping fix to a take already imported (--no-fix skips them in a run).

Python:
    import rokoko_take
    rokoko_take.run('Video8', lesson='aN1dAHdHsLg')
    rokoko_take.add_lesson('Video7', 'aN1dAHdHsLg')
    rokoko_take.render('Video8')     # Movie Render Queue, PNG frames + MP4 under Saved/MovieRenders/Video8
    rokoko_take.fix('Video7')        # fix_face + fix_clipping on every part
    a = unreal.load_asset('/Game/Rokoko/Video7/A_Video7_Part1')
    rokoko_take.measure_clipping(a)  # how deep the forearms/hands go into her clothing
    rokoko_take.unfix_clipping(a)    # back to the arms from before the fix (kept in Saved/Rokoko/<Take>/)

What it builds (Main must be the open level):
    /Game/Rokoko/<Take>/Source/   SK_Rokoko_<Take> (+ skeleton) and the raw A_<Take>_PartN_Rokoko
    /Game/Rokoko/<Take>/Rig/      IK_Rokoko_<Take>, RTG_<Take>_to_Vivian (auto chains, target aligned to the T-pose)
    /Game/Rokoko/<Take>/          A_<Take>_PartN retargeted to Vivian, LS_<Take>_Take
    /Game/Rokoko/Rig/IK_Vivian    shared target rig, made once

After retargeting, each part's root track is rewritten: translation zeroed (Rokoko leaves the actor's spot in the
capture volume there, Video 7 was 1.3 m off) and yaw set so the median facing points at the camera. Re-running the
retarget by hand undoes that; call fix_root() again. Then fix_face cleans up the phone face capture (gaze on the
camera, full blinks, brows and jaw stronger) and fix_clipping keeps the forearms and hands out of her shirt and jeans;
see their sections below.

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


# --- Face clean-up -------------------------------------------------------------------------------------------------
# Rokoko's phone face capture sees the interpreter looking down at the video they interpret, with a raised, worried
# brow and lids that never fully close. The MetaHuman's lids follow the gaze, so she looks half asleep. fix_face
# recentres the gaze on the camera, makes blinks close, gives the brows a neutral rest with stronger raises and
# furrows (they carry ISL grammar), and opens the jaw more so mouthing shows. It always starts from the imported
# Rokoko curves, so running it again gives the same result.

FACE_CURVES = ['eyeBlinkLeft', 'eyeBlinkRight', 'eyeLookDownLeft', 'eyeLookDownRight', 'eyeLookUpLeft', 'eyeLookUpRight',
               'eyeLookInLeft', 'eyeLookInRight', 'eyeLookOutLeft', 'eyeLookOutRight', 'eyeSquintLeft', 'eyeSquintRight',
               'browInnerUp', 'browOuterUpLeft', 'browOuterUpRight', 'browDownLeft', 'browDownRight', 'jawOpen']
GAZE_SMOOTH = 2.0     # Gaussian sigma in frames: removes tracker jitter, keeps saccades
BROW_SMOOTH = 3.0
JAW_SMOOTH = 2.0
BROW_REST = 30        # percentile of each brow curve taken as her neutral brow
BROW_GAIN = 1.5
JAW_GAIN = 2.0


def _np():
    import numpy
    return numpy


def _gauss(x, sigma):
    np = _np()
    if sigma <= 0 or len(x) < 3:
        return np.asarray(x, dtype=float)
    r = max(1, int(3 * sigma + 0.5))
    k = np.exp(-0.5 * (np.arange(-r, r + 1) / float(sigma)) ** 2)
    pad = np.pad(np.asarray(x, dtype=float), [(r, r)] + [(0, 0)] * (np.ndim(x) - 1), mode='edge')
    if np.ndim(x) == 1:
        return np.convolve(pad, k / k.sum(), mode='valid')
    return np.stack([np.convolve(pad[:, j], k / k.sum(), mode='valid') for j in range(pad.shape[1])], 1)


def _blink_closed(b, rest):
    """The blink level that should mean fully closed: the median peak of the blink events."""
    np = _np()
    peaks = []
    for i in range(1, len(b) - 1):
        if b[i] >= b[i - 1] and b[i] > b[i + 1] and b[i] > rest + 0.15:
            if peaks and i - peaks[-1] < 15:
                if b[i] > b[peaks[-1]]:
                    peaks[-1] = i
            else:
                peaks.append(i)
    closed = float(np.median(b[peaks])) if len(peaks) >= 5 else float(np.percentile(b, 99))
    return max(closed, rest + 0.2), len(peaks)


def face_curves(c):
    """c: the raw ARKit curves by name (arrays, one value per frame). Returns the cleaned curves and a summary."""
    np = _np()
    out, notes = {}, []
    for side in ('Left', 'Right'):
        # Gaze as signed up/down and out/in, recentred so her usual gaze is the camera.
        v = _gauss(c['eyeLookUp' + side] - c['eyeLookDown' + side], GAZE_SMOOTH)
        h = _gauss(c['eyeLookOut' + side] - c['eyeLookIn' + side], GAZE_SMOOTH)
        v0, h0 = np.median(v), np.median(h)
        v, h = v - v0, h - h0
        out['eyeLookUp' + side], out['eyeLookDown' + side] = np.clip(v, 0, 1), np.clip(-v, 0, 1)
        out['eyeLookOut' + side], out['eyeLookIn' + side] = np.clip(h, 0, 1), np.clip(-h, 0, 1)
        # Blinks: rest open, the typical blink fully closed. Not smoothed, blinks are only a few frames long.
        b = c['eyeBlink' + side]
        rest = float(np.median(b))
        closed, events = _blink_closed(b, rest)
        x = np.clip((b - rest) / (closed - rest), 0, 1)
        out['eyeBlink' + side] = x * x * (3 - 2 * x)
        sq = c['eyeSquint' + side]
        out['eyeSquint' + side] = np.clip(sq - np.median(sq), 0, 1)
        notes.append('%s eye: gaze down %.2f, out %+.2f recentred; blink rest %.2f, closed at %.2f (%d blinks)' % (
            side.lower(), -v0, h0, rest, closed, events))
    # Brows: a low neutral rest and stronger movement. The tracker hardly reports browDown; a furrow shows up as the
    # inner brow dropping below its rest, so that drop drives browDown.
    inner = _gauss(c['browInnerUp'], BROW_SMOOTH)
    inner_rest = np.percentile(inner, BROW_REST)
    out['browInnerUp'] = np.clip(BROW_GAIN * (inner - inner_rest), 0, 1)
    furrow = BROW_GAIN * np.clip(inner_rest - inner, 0, None)
    for side in ('Left', 'Right'):
        o = _gauss(c['browOuterUp' + side], BROW_SMOOTH)
        out['browOuterUp' + side] = np.clip(BROW_GAIN * (o - np.percentile(o, BROW_REST)), 0, 1)
        d = _gauss(c['browDown' + side], BROW_SMOOTH)
        out['browDown' + side] = np.clip(BROW_GAIN * (d - np.percentile(d, BROW_REST)) + furrow, 0, 1)
    out['jawOpen'] = np.clip(JAW_GAIN * _gauss(c['jawOpen'], JAW_SMOOTH), 0, 1)
    notes.append('brows: inner rest %.2f -> 0, raise p95 %.2f -> %.2f, furrow p95 %.2f; jaw p95 %.2f -> %.2f' % (
        inner_rest, np.percentile(c['browInnerUp'], 95), np.percentile(out['browInnerUp'], 95),
        np.percentile(out['browDownLeft'], 95), np.percentile(c['jawOpen'], 95), np.percentile(out['jawOpen'], 95)))
    return out, notes


def _raw_anim(anim):
    """The imported Rokoko take (Source/A_<Take>_PartN_Rokoko) a retargeted part was made from."""
    folder, name = anim.get_path_name().split('.')[0].rsplit('/', 1)
    path = '%s/Source/%s_Rokoko' % (folder, name)
    return unreal.load_asset(path) if eal.does_asset_exist(path) else None


def _set_float_curve(anim, ctrl, name, times, values):
    """Replace a float curve's keys in one call. AnimationLibrary.add_float_curve_keys adds keys one at a time and
    took ~11 minutes for 18 curves of 16k keys; the controller's set_curve_keys takes the whole array."""
    rct = unreal.RawCurveTrackTypes.RCT_FLOAT
    if not AL.does_curve_exist(anim, name, rct):
        AL.add_curve(anim, name, rct, False)
    # The identifier's fields aren't exposed to Python in 5.7; set_curve_identifier fills them.
    cid = unreal.AnimationCurveIdentifierExtensions.set_curve_identifier(unreal.AnimationCurveIdentifier(), name, rct)
    keys = []
    for t, v in zip(times, values):
        k = unreal.RichCurveKey()
        k.set_editor_property('time', float(t))
        k.set_editor_property('value', float(v))
        keys.append(k)
    if not ctrl.set_curve_keys(cid, keys, False):
        raise RuntimeError('Could not write curve %s on %s' % (name, anim.get_name()))


def fix_face(anim):
    """Rewrite the part's face curves from the imported Rokoko curves (see face_curves). Safe to run again."""
    np = _np()
    raw = _raw_anim(anim)
    if raw is None:
        unreal.log_warning('rokoko_take: no Source/%s_Rokoko for %s; cleaning its own curves' % (anim.get_name(), anim.get_name()))
        raw = anim
    have = set(str(n) for n in AL.get_animation_curve_names(raw, unreal.RawCurveTrackTypes.RCT_FLOAT))
    missing = [n for n in FACE_CURVES if n not in have]
    if missing:
        unreal.log_warning('rokoko_take: %s has no face curves %s; face left as it is' % (raw.get_name(), missing))
        return None
    times, c = None, {}
    for n in FACE_CURVES:
        t, v = AL.get_float_keys(raw, n)
        times = times or list(t)
        c[n] = np.array(v, dtype=float)
    new, notes = face_curves(c)
    ctrl = anim.get_editor_property('controller')
    ctrl.open_bracket('Rokoko face fix', False)
    for n, v in new.items():
        _set_float_curve(anim, ctrl, n, times, v)
    ctrl.close_bracket(False)
    eal.save_loaded_asset(anim)
    print('  %s face:' % anim.get_name())
    for line in notes:
        print('    ' + line)
    return new


# --- Arm clipping --------------------------------------------------------------------------------------------------
# The retarget copies joint angles. Vivian's arms are long for her narrow shoulders (arm/shoulder width 1.67 against
# the actor's 1.43), so a forearm that crossed in front of the interpreter, or a hand resting at the hip, ends up inside
# her shirt or jeans. fix_clipping finds, frame by frame, how far the sleeves and hands are inside the clothing and
# moves the wrist and elbow out (two-bone IK, the hand keeps its world rotation), with the push eased in and out over
# a fraction of a second so nothing pops. Contacts end at the clothing surface (plus CLIP_MARGIN), not off it.
#
# The body is the shirt and jeans themselves, as a signed distance field in the bind pose; a point is "unposed" with
# the spine, clavicle or thigh bone nearest it and looked up there. The arms are test points sampled from the sleeves
# and the hands (fingers left out, so pointing at the chest still touches it).
#
# The two arms are solved together: where the wrists are close (CLIP_COUPLE), both get the one push that clears both
# hands, so hands that touch or cross in a two-handed sign stay as they were relative to each other.
#
# The arm tracks from before the first fix are kept in Saved/Rokoko/<Take>/, so fix_clipping always starts from them
# (re-running it gives the same result) and unfix_clipping puts them back.

CLIP_MARGIN = 0.5        # cm of clearance between sleeve or hand and the clothing
CLIP_GRID = 1.5          # cm, SDF grid spacing
CLIP_TEST_POINTS = 80    # per arm
CLIP_HOLD = 0.15         # s: a push is held this long either side of the frames that need it...
CLIP_EASE = 0.07         # s: ...then eased with a Gaussian of this sigma
CLIP_ITERATIONS = 8
CLIP_VERTICAL = 0.35     # how much of a push may go up or down (1 = straight out of the surface)
CLIP_SLACK = 6.0         # cm a wrist or elbow may move beyond the deepest clipping around that frame
CLIP_COUPLE = (10.0, 20.0)   # cm: wrists closer than the first share one push (two-handed signs keep their shape),
                             # further apart than the second are pushed each on its own, in between a blend
AVATAR_PARTS = ('Torso', 'Legs')   # BP_Vivian components that make up the body surface (shirt, jeans)

_TORSO_BONES = ['pelvis', 'spine_01', 'spine_02', 'spine_03', 'spine_04', 'spine_05', 'clavicle_l', 'clavicle_r',
                'thigh_l', 'thigh_r']
_KEY_BONES = set(_TORSO_BONES + ['root', 'neck_01', 'upperarm_l', 'upperarm_r', 'lowerarm_l', 'lowerarm_r',
                                 'hand_l', 'hand_r', 'calf_l', 'calf_r'])
_FINGERS = ('thumb', 'index', 'middle', 'ring', 'pinky')
# Bones a point near the body is unposed with, and the segment (bone -> end bone) whose distance picks it.
_UNPOSE = [('pelvis', 'spine_02'), ('spine_02', 'spine_04'), ('spine_04', 'neck_01'), ('clavicle_l', 'upperarm_l'),
           ('clavicle_r', 'upperarm_r'), ('thigh_l', 'calf_l'), ('thigh_r', 'calf_r')]
_ARMS = {s: ('clavicle_' + s, 'upperarm_' + s, 'lowerarm_' + s, 'hand_' + s) for s in 'lr'}
_POSE_BONES = sorted(set([b for u in _UNPOSE for b in u] + list(_ARMS['l']) + list(_ARMS['r'])))
_body_cache = {}


def _q2m(q):
    """Quaternions (..., 4) as x, y, z, w -> rotation matrices (..., 3, 3) acting on column vectors."""
    np = _np()
    x, y, z, w = q[..., 0], q[..., 1], q[..., 2], q[..., 3]
    m = np.empty(q.shape[:-1] + (3, 3))
    m[..., 0, 0] = 1 - 2 * (y * y + z * z); m[..., 0, 1] = 2 * (x * y - w * z); m[..., 0, 2] = 2 * (x * z + w * y)
    m[..., 1, 0] = 2 * (x * y + w * z); m[..., 1, 1] = 1 - 2 * (x * x + z * z); m[..., 1, 2] = 2 * (y * z - w * x)
    m[..., 2, 0] = 2 * (x * z - w * y); m[..., 2, 1] = 2 * (y * z + w * x); m[..., 2, 2] = 1 - 2 * (x * x + y * y)
    return m


def _m2q(m):
    """Rotation matrices (K, 3, 3) -> unit quaternions (K, 4), kept in one hemisphere from frame to frame."""
    np = _np()
    K = m.shape[0]
    q = np.empty((K, 4))
    tr = m[:, 0, 0] + m[:, 1, 1] + m[:, 2, 2]
    cases = [tr > 0,
             (m[:, 0, 0] >= m[:, 1, 1]) & (m[:, 0, 0] >= m[:, 2, 2]),
             m[:, 1, 1] >= m[:, 2, 2],
             np.ones(K, bool)]
    done = np.zeros(K, bool)
    for k, sel in enumerate(cases):
        i = sel & ~done
        done |= i
        a = m[i]
        if k == 0:
            s = np.sqrt(tr[i] + 1.0) * 2
            q[i] = np.stack([(a[:, 2, 1] - a[:, 1, 2]) / s, (a[:, 0, 2] - a[:, 2, 0]) / s, (a[:, 1, 0] - a[:, 0, 1]) / s, 0.25 * s], 1)
        elif k == 1:
            s = np.sqrt(1.0 + a[:, 0, 0] - a[:, 1, 1] - a[:, 2, 2]) * 2
            q[i] = np.stack([0.25 * s, (a[:, 0, 1] + a[:, 1, 0]) / s, (a[:, 0, 2] + a[:, 2, 0]) / s, (a[:, 2, 1] - a[:, 1, 2]) / s], 1)
        elif k == 2:
            s = np.sqrt(1.0 + a[:, 1, 1] - a[:, 0, 0] - a[:, 2, 2]) * 2
            q[i] = np.stack([(a[:, 0, 1] + a[:, 1, 0]) / s, 0.25 * s, (a[:, 1, 2] + a[:, 2, 1]) / s, (a[:, 0, 2] - a[:, 2, 0]) / s], 1)
        else:
            s = np.sqrt(1.0 + a[:, 2, 2] - a[:, 0, 0] - a[:, 1, 1]) * 2
            q[i] = np.stack([(a[:, 0, 2] + a[:, 2, 0]) / s, (a[:, 1, 2] + a[:, 2, 1]) / s, 0.25 * s, (a[:, 1, 0] - a[:, 0, 1]) / s], 1)
    q /= np.linalg.norm(q, axis=1, keepdims=True)
    for k in range(1, K):
        if np.dot(q[k], q[k - 1]) < 0:
            q[k] = -q[k]
    return q


def _unit(v):
    np = _np()
    n = np.linalg.norm(v, axis=-1, keepdims=True)
    return v / np.maximum(n, 1e-9)


def _axis_angle(axis, angle):
    """Rotation matrices about unit axes (..., 3) by angles (...)."""
    np = _np()
    x, y, z = axis[..., 0], axis[..., 1], axis[..., 2]
    c, s = np.cos(angle), np.sin(angle)
    C = 1 - c
    m = np.empty(axis.shape[:-1] + (3, 3))
    m[..., 0, 0] = c + x * x * C; m[..., 0, 1] = x * y * C - z * s; m[..., 0, 2] = x * z * C + y * s
    m[..., 1, 0] = y * x * C + z * s; m[..., 1, 1] = c + y * y * C; m[..., 1, 2] = y * z * C - x * s
    m[..., 2, 0] = z * x * C - y * s; m[..., 2, 1] = z * y * C + x * s; m[..., 2, 2] = c + z * z * C
    return m


def _arc(a, b):
    """Shortest rotations taking unit vectors a to unit vectors b, (K, 3) -> (K, 3, 3)."""
    np = _np()
    ax = np.cross(a, b)
    s = np.linalg.norm(ax, axis=1)
    ang = np.arctan2(s, np.sum(a * b, 1))
    return _axis_angle(ax / np.maximum(s, 1e-9)[:, None], np.where(s > 1e-9, ang, 0.0))


def _seg_dist(p, a, b):
    """Distances from points p (K, N, 3) to segments a-b (K, 3) and the closest points."""
    np = _np()
    ab = (b - a)[:, None, :]
    t = np.clip(np.sum((p - a[:, None, :]) * ab, -1) / np.maximum(np.sum(ab * ab, -1), 1e-9), 0, 1)
    c = a[:, None, :] + t[..., None] * ab
    return np.linalg.norm(p - c, axis=-1), c


def _mesh(mesh, lod):
    """A skeletal mesh's bind-pose vertices, normals and each vertex's dominant bone name."""
    np = _np()
    L = unreal.GeometryScript_List
    read = unreal.GeometryScriptMeshReadLOD()
    read.set_editor_property('lod_index', lod)
    dm, outcome = unreal.GeometryScript_AssetUtils.copy_mesh_from_skeletal_mesh(
        mesh, unreal.DynamicMesh(), unreal.GeometryScriptCopyMeshFromAssetOptions(), read)
    if outcome != unreal.GeometryScriptOutcomePins.SUCCESS:
        raise RuntimeError('Could not read %s' % mesh.get_path_name())
    pos = np.array([(v.x, v.y, v.z) for v in L.convert_vector_list_to_array(dm.get_all_vertex_positions(False)[1])])
    bones = dm.get_all_bones_info()[1]
    names = [str(b.name) for b in bones]
    parent = [b.parent_index for b in bones]
    ref = {}
    for b in bones:
        t = b.world_transform
        ref[str(b.name)] = (np.array([t.rotation.x, t.rotation.y, t.rotation.z, t.rotation.w]),
                            np.array([t.translation.x, t.translation.y, t.translation.z]))
    key = []
    for i in range(len(names)):
        k = i
        while k >= 0 and names[k] not in _KEY_BONES:
            k = parent[k]
        key.append(names[k] if k >= 0 else 'root')
    dom = [dm.get_largest_vertex_bone_weight(i)[1].bone_index for i in range(len(pos))]
    vkey = np.array([key[d] for d in dom])
    finger = np.array([names[d].startswith(_FINGERS) and 'metacarpal' not in names[d] for d in dom])
    return pos, vkey, finger, ref


class _Profile:
    """A solid that is star-shaped around an axis (the torso around the spine, a thigh around its bone): per 2 cm
    slice along the axis, the outermost surface radius by angle. Decides inside/outside without trusting normals,
    which hems, collars and the arm holes get wrong."""
    ROW, BINS = 2.0, 48

    def __init__(self, P, origin, axis):
        np = _np()
        u = _unit(np.asarray(axis, dtype=float))
        e1 = _unit(np.cross(u, [0.0, 1.0, 0.0]) if abs(u[1]) < 0.9 else np.cross(u, [1.0, 0.0, 0.0]))
        self.o, self.f = np.asarray(origin, dtype=float), np.stack([u, e1, np.cross(u, e1)])
        q = (P - self.o) @ self.f.T
        self.s0 = q[:, 0].min()
        n = int((q[:, 0].max() - self.s0) / self.ROW) + 1
        row = ((q[:, 0] - self.s0) / self.ROW).astype(int)
        self.c = np.full((n, 2), np.nan)
        self.r = np.zeros((n, self.BINS))
        for i in range(n):
            ab = q[row == i, 1:]
            if len(ab) < 10:
                continue
            c = (ab.min(0) + ab.max(0)) / 2
            d = ab - c
            th = ((np.arctan2(d[:, 1], d[:, 0]) + np.pi) / (2 * np.pi) * self.BINS).astype(int) % self.BINS
            r = np.zeros(self.BINS)
            np.maximum.at(r, th, np.hypot(d[:, 0], d[:, 1]))
            filled = np.nonzero(r > 0)[0]
            if len(filled) < 0.6 * self.BINS:
                continue
            self.c[i] = c
            self.r[i] = np.interp(np.arange(self.BINS), filled, r[filled], period=self.BINS)

    def inside(self, p):
        np = _np()
        q = (p - self.o) @ self.f.T
        row = np.floor((q[:, 0] - self.s0) / self.ROW).astype(int)
        ok = (row >= 0) & (row < len(self.c))
        row = np.clip(row, 0, len(self.c) - 1)
        c = self.c[row]
        ok &= ~np.isnan(c[:, 0])
        d = q[:, 1:] - np.nan_to_num(c)
        th = (np.arctan2(d[:, 1], d[:, 0]) + np.pi) / (2 * np.pi) * self.BINS - 0.5
        b0 = np.floor(th).astype(int)
        t = th - b0
        r = (1 - t) * self.r[row, b0 % self.BINS] + t * self.r[row, (b0 + 1) % self.BINS]
        return ok & (np.hypot(d[:, 0], d[:, 1]) < r)


class _Body:
    """Signed distance to Vivian's clothing in the bind pose, plus her arm test points."""

    def __init__(self, avatar):
        np = _np()
        comps = {c.get_name(): c for c in avatar.get_components_by_class(unreal.SkeletalMeshComponent)}
        meshes = [comps[n].get_editor_property('skinned_asset') for n in AVATAR_PARTS if n in comps]
        if not meshes:
            raise RuntimeError('%s has none of %s' % (AVATAR_PARTS, sorted(comps)))
        hands_mesh = comps['Body'].get_editor_property('skinned_asset')
        ref = None
        surf, keys = [], []
        for m in meshes:
            pos, vkey, _, ref = _mesh(m, 0)
            sel = np.isin(vkey, _TORSO_BONES)
            surf.append(pos[sel]); keys.append(vkey[sel])
        self.ref = ref
        P, K = np.concatenate(surf), np.concatenate(keys)
        self.surface = len(P)
        trunk = ~np.isin(K, ['thigh_l', 'thigh_r'])
        solids = [_Profile(P[trunk], (0, 0, 0), (0, 0, 1))]
        for s in 'lr':
            solids.append(_Profile(P[K == 'thigh_' + s], ref['thigh_' + s][1], ref['calf_' + s][1] - ref['thigh_' + s][1]))
        # The SDF grid: distance to the nearest clothing vertex, negative inside any of the solids.
        lo, hi = P.min(0) - 10, P.max(0) + 10
        h = CLIP_GRID
        shape = np.ceil((hi - lo) / h).astype(int) + 1
        g = np.stack(np.meshgrid(*[lo[i] + h * np.arange(shape[i]) for i in range(3)], indexing='ij'), -1).reshape(-1, 3)
        sdf = np.empty(len(g))
        P2 = np.sum(P * P, 1)
        for i in range(0, len(g), 500):
            q = g[i:i + 500]
            d2 = np.sum(q * q, 1)[:, None] + P2[None] - 2 * q @ P.T
            sdf[i:i + 500] = np.sqrt(np.maximum(d2.min(1), 0))
        inside = np.zeros(len(g), bool)
        for solid in solids:
            inside |= solid.inside(g)
        sdf = np.where(inside, -sdf, sdf).reshape(shape)
        grad = np.stack(np.gradient(sdf, h), -1)
        self.grid = np.concatenate([sdf[..., None], grad], -1)
        self.lo, self.h, self.shape = lo, h, shape
        # Arm test points: sleeves (shirt verts under the forearm) and hands without fingers, in bone-local space.
        self.points = {}
        hands = _mesh(hands_mesh, 1)
        sleeves = [_mesh(m, 1) for m in meshes]
        for s in 'lr':
            pts = []
            for bone in ('lowerarm_' + s, 'hand_' + s):
                own = [mm[0][(mm[1] == bone) & ~mm[2]] for mm in sleeves + [hands]]
                own = np.concatenate(own) if own else np.zeros((0, 3))
                if len(own) == 0:
                    continue
                pts.append((bone, own))
            allp = np.concatenate([p for _, p in pts])
            pick = _farthest(allp, CLIP_TEST_POINTS)
            bounds = np.cumsum([0] + [len(p) for _, p in pts])
            self.points[s] = []
            for k, (bone, p) in enumerate(pts):
                sel = pick[(pick >= bounds[k]) & (pick < bounds[k + 1])] - bounds[k]
                q, t = self.ref[bone]
                R = _q2m(q)
                self.points[s].append((bone, (p[sel] - t) @ R))   # R^T (p - t), row-wise
        print('  body: %d clothing vertices, SDF %dx%dx%d at %.1f cm; %d + %d arm test points' % (
            self.surface, shape[0], shape[1], shape[2], h, sum(len(p) for _, p in self.points['l']),
            sum(len(p) for _, p in self.points['r'])))

    def lookup(self, p):
        """Trilinear SDF value and gradient at bind-pose points (M, 3); far outside the grid counts as clear."""
        np = _np()
        f = (p - self.lo) / self.h
        i0 = np.floor(f).astype(int)
        inside = np.all((i0 >= 0) & (i0 < self.shape - 1), 1)
        i0 = np.clip(i0, 0, self.shape - 2)
        t = np.clip(f - i0, 0, 1)
        out = np.zeros((len(p), 4))
        for dx in (0, 1):
            wx = t[:, 0] if dx else 1 - t[:, 0]
            for dy in (0, 1):
                wy = t[:, 1] if dy else 1 - t[:, 1]
                for dz in (0, 1):
                    wz = t[:, 2] if dz else 1 - t[:, 2]
                    out += (wx * wy * wz)[:, None] * self.grid[i0[:, 0] + dx, i0[:, 1] + dy, i0[:, 2] + dz]
        out[~inside] = (99.0, 0, 0, 0)
        return out[:, 0], out[:, 1:]

    def query(self, frames, pts):
        """Signed distance, outward direction (SDF gradient) and the horizontal direction away from the spine (its
        line carried on straight down below the pelvis) for posed points (K, N, 3) at the frames' torso pose."""
        np = _np()
        K, N = pts.shape[:2]
        dists = np.stack([_seg_dist(pts, frames[a][1], frames[b][1])[0] for a, b in _UNPOSE], -1)   # K, N, U
        order = np.argsort(dists, -1)[..., :2]
        pelvis = frames['pelvis'][1]
        spine = [(pelvis - np.array([0.0, 0.0, 100.0]), pelvis), (pelvis, frames['spine_02'][1]),
                 (frames['spine_02'][1], frames['spine_04'][1]), (frames['spine_04'][1], frames['neck_01'][1])]
        best, axis_pt = None, None
        for a, b in spine:
            d, c = _seg_dist(pts, a, b)
            if best is None:
                best, axis_pt = d, c
            else:
                closer = d < best
                best = np.where(closer, d, best)
                axis_pt = np.where(closer[..., None], c, axis_pt)
        out = (pts - axis_pt) * np.array([1.0, 1.0, 0.0])
        flat = np.linalg.norm(out, axis=-1) < 1e-3
        out[flat] = (0.0, 1.0, 0.0)          # on the axis itself: forward
        radial = _unit(out)
        dd = np.take_along_axis(dists, order, -1)
        w = np.exp(-(dd / 8.0) ** 2) + 1e-6
        w /= w.sum(-1, keepdims=True)
        sdf = np.zeros((K, N))
        grad = np.zeros((K, N, 3))
        # Per unpose bone: bind = Rref Rt^T (p - tt) + tref; the gradient goes back with Rt Rref^T.
        mats = []
        for a, _ in _UNPOSE:
            Rt = _q2m(frames[a][0])
            Rr = _q2m(self.ref[a][0])
            mats.append((Rt, frames[a][1], Rr, self.ref[a][1]))
        for slot in range(2):
            idx = order[..., slot]
            for u, (Rt, tt, Rr, tr) in enumerate(mats):
                m = idx == u
                if not m.any():
                    continue
                kk = np.nonzero(m)[0]
                local = np.einsum('kji,kj->ki', Rt[kk], pts[m] - tt[kk])        # Rt^T (p - tt)
                bind = local @ Rr.T + tr
                s, g = self.lookup(bind)
                g = np.einsum('kij,kj->ki', Rt[kk], g @ Rr)                     # Rt Rr^T g
                ww = w[..., slot][m]
                sdf[m] += ww * s
                grad[m] += ww[:, None] * g
        return sdf, _unit(grad), radial


def _farthest(p, n):
    """Indices of n points spread over p (farthest point sampling)."""
    np = _np()
    if len(p) <= n:
        return np.arange(len(p))
    pick = [0]
    d = np.linalg.norm(p - p[0], axis=1)
    for _ in range(n - 1):
        pick.append(int(np.argmax(d)))
        d = np.minimum(d, np.linalg.norm(p - p[pick[-1]], axis=1))
    return np.array(sorted(pick))


def _body():
    avatar = _level_actor(AVATAR_LABEL)
    if avatar is None:
        raise RuntimeError('No %s in the open level; open Main first' % AVATAR_LABEL)
    comps = {c.get_name(): c.get_editor_property('skinned_asset').get_path_name()
             for c in avatar.get_components_by_class(unreal.SkeletalMeshComponent)}
    key = tuple(comps.get(n) for n in AVATAR_PARTS + ('Body',))
    if key not in _body_cache:
        _body_cache.clear()
        _body_cache[key] = _Body(avatar)
    return _body_cache[key]


def _frames(anim):
    """Component-space rotation (K, 4) and translation (K, 3) per bone in _POSE_BONES, and local transforms of the
    arm bones, for every key of the part, as the engine evaluates it on Vivian."""
    np = _np()
    opts = unreal.AnimPoseEvaluationOptions()
    opts.set_editor_property('evaluation_type', unreal.AnimDataEvalType.RAW)
    opts.set_editor_property('optional_skeletal_mesh', unreal.load_asset(TARGET_MESH))
    W, Lc = unreal.AnimPoseSpaces.WORLD, unreal.AnimPoseSpaces.LOCAL
    arm = [b for s in 'lr' for b in _ARMS[s][1:]]
    keys = AL.get_num_frames(anim) + 1
    cs = np.empty((keys, len(_POSE_BONES), 7))
    loc = np.empty((keys, len(arm), 10))
    for f in range(keys):
        pose = APE.get_anim_pose_at_frame(anim, f, opts)
        for j, b in enumerate(_POSE_BONES):
            x = APE.get_bone_pose(pose, b, W)
            q, t = x.rotation, x.translation
            cs[f, j] = (q.x, q.y, q.z, q.w, t.x, t.y, t.z)
        for j, b in enumerate(arm):
            x = APE.get_bone_pose(pose, b, Lc)
            q, t, s = x.rotation, x.translation, x.scale3d
            loc[f, j] = (q.x, q.y, q.z, q.w, t.x, t.y, t.z, s.x, s.y, s.z)
    out = {b: (cs[:, j, :4], cs[:, j, 4:]) for j, b in enumerate(_POSE_BONES)}
    out['_local'] = {b: (loc[:, j, :4], loc[:, j, 4:7], loc[:, j, 7:]) for j, b in enumerate(arm)}
    out['_fps'] = round(AL.get_num_frames(anim) / anim.get_play_length())
    return out


def _arm_cache(anim):
    folder, name = anim.get_path_name().split('.')[0].rsplit('/', 1)
    take = folder.rsplit('/', 1)[1]
    d = os.path.join(unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_saved_dir()), 'Rokoko', take)
    return os.path.join(d, '%s_arms_before_fix.npz' % name)


def _chain(frames, side, local_rot):
    """Component-space rotation matrices and positions of upperarm, lowerarm and hand, rebuilt from the clavicle's
    pose and the given local rotations (with the part's own local translations)."""
    np = _np()
    cl, ua, la, ha = _ARMS[side]
    R = _q2m(frames[cl][0])
    t = frames[cl][1]
    out = []
    for b in (ua, la, ha):
        Rl = _q2m(local_rot[b])
        tl = frames['_local'][b][1]
        t = np.einsum('kij,kj->ki', R, tl) + t
        R = R @ Rl
        out.append((R, t))
    return out


def _solve(chain, Dw, De):
    """Two-bone IK: move the wrist by Dw and lean the elbow towards its own position + De, keeping bone lengths, the
    elbow a hinge and the hand's world rotation. Returns the new (rotation, position) of upperarm, lowerarm, hand."""
    np = _np()
    (Rua, S), (Rla, E0), (Rh, W0) = chain
    L1 = np.linalg.norm(E0 - S, axis=1)
    L2 = np.linalg.norm(W0 - E0, axis=1)
    T = W0 + Dw
    st = T - S
    d = np.clip(np.linalg.norm(st, axis=1), np.abs(L1 - L2) + 0.1, (L1 + L2) * 0.9995)
    u = _unit(st)
    T = S + u * d[:, None]
    a = (L1 ** 2 - L2 ** 2 + d ** 2) / (2 * d)
    hgt = np.sqrt(np.maximum(L1 ** 2 - a ** 2, 0))
    pole = (E0 + De) - S
    v = pole - np.sum(pole * u, 1)[:, None] * u
    v0 = (E0 - S) - np.sum((E0 - S) * u, 1)[:, None] * u
    v = np.where(np.linalg.norm(v, axis=1)[:, None] > 1e-3, v, v0)
    E = S + a[:, None] * u + hgt[:, None] * _unit(v)
    # Upper arm: map the old (arm direction, hinge axis) frame onto the new one, so the elbow stays a hinge.
    x0, x1 = _unit(E0 - S), _unit(E - S)
    c0, c1 = np.cross(x0, W0 - E0), np.cross(x1, T - E)
    n0, n1 = _unit(c0), _unit(c1)
    # |c| = forearm length x sin(elbow bend): below ~3 degrees the hinge axis is noise, so turn by the shortest arc.
    hinge = (np.linalg.norm(c0, axis=1) > 0.05 * L2) & (np.linalg.norm(c1, axis=1) > 0.05 * L2) & (np.sum(n0 * n1, 1) > 0.5)
    B0 = np.stack([x0, n0, np.cross(x0, n0)], -1)
    B1 = np.stack([x1, n1, np.cross(x1, n1)], -1)
    Q1 = np.where(hinge[:, None, None], B1 @ np.transpose(B0, (0, 2, 1)), _arc(x0, x1))
    f0 = _unit(np.einsum('kij,kj->ki', Q1, W0 - E0))
    f1 = _unit(T - E)
    Q2 = _arc(f0, f1)
    return [(Q1 @ Rua, S), (Q2 @ Q1 @ Rla, E), (Rh, T)]


def _contacts(body, frames, side, arm):
    """Per frame and test point: penetration (cm past CLIP_MARGIN), outward directions (surface normal, away from
    the body axis) and where along the forearm the point is (0 elbow, 1 wrist)."""
    np = _np()
    (_, _), (Rla, E), (Rh, W) = arm
    pts = []
    for bone, loc in body.points[side]:
        R, t = (Rla, E) if bone.startswith('lowerarm') else (Rh, W)
        pts.append(np.einsum('kij,nj->kni', R, loc) + t[:, None, :])
    pts = np.concatenate(pts, 1)
    sdf, grad, radial = body.query(frames, pts)
    ew = (W - E)[:, None, :]
    s = np.clip(np.sum((pts - E[:, None, :]) * ew, -1) / np.maximum(np.sum(ew * ew, -1), 1e-9), 0, 1)
    return CLIP_MARGIN - sdf, grad, radial, s


def _depth(body, frames, side, arm, chunk=2000):
    """Deepest penetration of the arm into the clothing per frame (cm, <= 0 means clear)."""
    np = _np()
    K = len(arm[0][1])
    out = np.empty(K)
    for i in range(0, K, chunk):
        sl = slice(i, i + chunk)
        sub = {b: (frames[b][0][sl], frames[b][1][sl]) for b in _POSE_BONES}
        pen = _contacts(body, sub, side, [(R[sl], t[sl]) for R, t in arm])[0]
        out[sl] = pen.max(1) - CLIP_MARGIN
    return out


def _pushes(body, frames, side, arm, chunk=2000):
    """Wrist and elbow displacements that would clear each frame's penetrations (zero where clear)."""
    np = _np()
    K = len(arm[0][1])
    Dw, De, deep = np.zeros((K, 3)), np.zeros((K, 3)), np.zeros(K)
    for i in range(0, K, chunk):
        sl = slice(i, i + chunk)
        sub = {b: (frames[b][0][sl], frames[b][1][sl]) for b in _POSE_BONES}
        pen, grad, radial, s = _contacts(body, sub, side, [(R[sl], t[sl]) for R, t in arm])
        pen = np.maximum(pen, 0)
        # Near the surface push along its normal; deeper in, where the nearest surface can be anywhere (a hand deep in
        # the pelvis is "nearest" to the gap between the thighs), push straight away from the spine instead. Not
        # from a thigh: a hand at the hip joint sits inside the thigh's axis, and away from it is towards the midline.
        # And mostly sideways or forward: an arm sunk into the hip should move out, not be lifted.
        deep_w = np.clip(pen / 3.0, 0, 1)[..., None]
        dirn = _unit(_unit((1 - deep_w) * grad + deep_w * radial) * np.array([1.0, 1.0, CLIP_VERTICAL]))
        along = (1 - deep_w[..., 0]) * np.sum(dirn * grad, -1) + deep_w[..., 0]
        push = (pen / np.maximum(along, 0.5))[..., None] * dirn
        # A point at s along the forearm moves by (1-s) De + s Dw; scale so the deepest point moves by its push.
        k = 1.0 / ((1 - s) ** 2 + s ** 2)
        cw = (k * s)[..., None] * push
        ce = (k * (1 - s))[..., None] * push
        jw = np.argmax(np.linalg.norm(cw, axis=-1), 1)
        je = np.argmax(np.linalg.norm(ce, axis=-1), 1)
        r = np.arange(len(jw))
        Dw[sl], De[sl], deep[sl] = cw[r, jw], ce[r, je], pen.max(1)
    return Dw, De, deep


def _hold(x, fps):
    """For each frame, the index of the largest value within CLIP_HOLD either side, and that value."""
    np = _np()
    h = max(1, int(round(CLIP_HOLD * fps)))
    win = np.lib.stride_tricks.sliding_window_view(np.pad(x, (h, h), constant_values=-np.inf), 2 * h + 1)
    j = np.clip(np.argmax(win, 1) + np.arange(len(x)) - h, 0, len(x) - 1)
    return j, win.max(1)


def _spread(D, fps):
    """Hold each push over CLIP_HOLD either side (the largest push in the window wins), then ease it."""
    np = _np()
    j, top = _hold(np.linalg.norm(D, axis=1), fps)
    held = np.where((top > 0)[:, None], D[j], 0)
    return _gauss(held, CLIP_EASE * fps)


def _cap(D, limit):
    """Shorten the displacements D (K, 3) to at most limit (K,) cm."""
    np = _np()
    n = np.linalg.norm(D, axis=1)
    return D * np.minimum(1.0, limit / np.maximum(n, 1e-9))[:, None]


def _hand_gap_stats(before, after, near=12.0):
    """How the fix changed the distance between the wrists where they were close (chains by side, before and after)."""
    np = _np()
    g0 = np.linalg.norm(before['l'][2][1] - before['r'][2][1], axis=1)
    g1 = np.linalg.norm(after['l'][2][1] - after['r'][2][1], axis=1)
    close = g0 < near
    if not close.any():
        return 'wrists never within %.0f cm' % near
    d = np.abs(g1 - g0)[close]
    return 'wrists within %.0f cm in %.1f%% of frames; there the gap changed >1 cm in %.1f%%, >3 cm in %.1f%%, at most %.1f cm' % (
        near, 100 * close.mean(), 100 * np.mean(d > 1), 100 * np.mean(d > 3), d.max())


def _stats(depth, fps):
    np = _np()
    i = int(np.argmax(depth))
    return '>1 cm %4.1f%%, >3 cm %4.1f%%, >6 cm %4.1f%%, deepest %4.1f cm at %.1f s' % (
        100 * np.mean(depth > 1), 100 * np.mean(depth > 3), 100 * np.mean(depth > 6), max(0.0, depth[i]), i / fps)


def measure_clipping(anim, frames=None):
    """Print and return how deep each forearm/hand goes into Vivian's clothing, per frame."""
    np = _np()
    body = _body()
    frames = frames or _frames(anim)
    fps = frames['_fps']
    out = {}
    for s in 'lr':
        local = {b: frames['_local'][b][0] for b in _ARMS[s][1:]}
        out[s] = _depth(body, frames, s, _chain(frames, s, local))
        print('  %s %s arm: %s' % (anim.get_name(), 'left' if s == 'l' else 'right', _stats(out[s], fps)))
    return out


def _common_push(a, b):
    """Per frame, the shortest displacement that goes at least as far as push a in a's direction and as far as push b
    in b's (a, b: (K, 3)). Moving both wrists by it clears both and keeps the hands where they were relative to each
    other. Two pushes out of the chest, one to the left and one to the right, give one push forward."""
    np = _np()
    na, nb = np.linalg.norm(a, axis=1), np.linalg.norm(b, axis=1)
    ua, ub = _unit(a), _unit(b)
    # One push alone is enough when it also covers the other (always so when the other is zero).
    a_ok = np.sum(a * ub, 1) >= nb - 1e-6
    b_ok = np.sum(b * ua, 1) >= na - 1e-6
    pick_a = a_ok & (~b_ok | (na <= nb))
    pick_b = b_ok & ~pick_a
    # Otherwise both are met exactly: D = x ua + y ub with D.ua = na and D.ub = nb. Nearly opposite pushes would need
    # a huge D; the clamp keeps it finite and _cap shortens it.
    c = np.sum(ua * ub, 1)
    det = np.maximum(1 - c * c, 0.05)
    x, y = (na - c * nb) / det, (nb - c * na) / det
    D = x[:, None] * ua + y[:, None] * ub
    return np.where(pick_a[:, None], a, np.where(pick_b[:, None], b, D))


def _fix_arms(body, frames, chains, iterations=CLIP_ITERATIONS):
    """Solve both arms together. chains: {side: (rotation, position) chain}. Returns {side: (depth per frame before,
    after, new chain)} and how far the two wrists were coupled per frame (0 independent, 1 one shared push)."""
    np = _np()
    fps = frames['_fps']
    before = {s: _depth(body, frames, s, chains[s]) for s in 'lr'}
    K = len(before['l'])
    # No frame's wrist or elbow moves further than the deepest clipping around it plus a little: a push that the
    # arm cannot follow (out of reach) must not keep growing.
    limit = {s: _gauss(_hold(np.maximum(before[s], 0), fps)[1], CLIP_EASE * fps) + CLIP_SLACK for s in 'lr'}
    # Wrists close together (a two-handed sign, hands touching or crossing) share one push, so the sign keeps its
    # shape; each arm pushed out of the body on its own would spread them apart, left hand left and right hand right.
    lo, hi = CLIP_COUPLE
    couple = np.clip((hi - np.linalg.norm(chains['l'][2][1] - chains['r'][2][1], axis=1)) / max(hi - lo, 1e-6), 0, 1)
    shared = np.maximum(limit['l'], limit['r'])
    for s in 'lr':
        limit[s] = limit[s] + couple * (shared - limit[s])
    Dw = {s: np.zeros((K, 3)) for s in 'lr'}
    De = {s: np.zeros((K, 3)) for s in 'lr'}
    arm = dict(chains)
    for _ in range(iterations):
        p = {s: _pushes(body, frames, s, arm[s]) for s in 'lr'}
        if max(p[s][2].max() for s in 'lr') < 0.25:
            break
        common = _common_push(p['l'][0], p['r'][0])
        for s in 'lr':
            rw = p[s][0] + couple[:, None] * (common - p[s][0])
            Dw[s] = _cap(Dw[s] + _spread(rw * 1.1, fps), limit[s])
            De[s] = _cap(De[s] + _spread(p[s][1] * 1.1, fps), limit[s])
            arm[s] = _solve(chains[s], Dw[s], De[s])
    return {s: (before[s], _depth(body, frames, s, arm[s]), arm[s]) for s in 'lr'}, couple


def fix_clipping(anim, iterations=CLIP_ITERATIONS, write=True):
    """Keep the forearms and hands out of Vivian's clothing (see the notes above). Starts from the arm tracks saved
    before the first fix, so it is safe to run again; unfix_clipping restores them. write=False only reports."""
    np = _np()
    body = _body()
    frames = _frames(anim)
    fps = frames['_fps']
    cache = _arm_cache(anim)
    arm_bones = [b for s in 'lr' for b in _ARMS[s][1:]]
    if os.path.exists(cache):
        saved = np.load(cache)
        orig = {b: saved[b] for b in arm_bones}
        if len(orig[arm_bones[0]]) != len(frames[arm_bones[0]][0]):
            raise RuntimeError('%s does not match %s (re-retargeted?); delete it to start from the current arms' % (cache, anim.get_name()))
    else:
        orig = {b: frames['_local'][b][0].copy() for b in arm_bones}
        if write:
            os.makedirs(os.path.dirname(cache), exist_ok=True)
            np.savez_compressed(cache, **orig)
    new_local = {}
    chains = {s: _chain(frames, s, {b: orig[b] for b in _ARMS[s][1:]}) for s in 'lr'}
    res, _ = _fix_arms(body, frames, chains, iterations)
    for s in 'lr':
        chain = chains[s]
        before, after, arm = res[s]
        moved = np.linalg.norm(arm[2][1] - chain[2][1], axis=1)
        print('  %s %s arm, before: %s' % (anim.get_name(), 'left' if s == 'l' else 'right', _stats(before, fps)))
        print('  %s %s arm, after:  %s; wrist moved in %.0f%% of frames, at most %.1f cm' % (
            anim.get_name(), 'left' if s == 'l' else 'right', _stats(after, fps), 100 * np.mean(moved > 0.1), moved.max()))
        # Back to local rotations: upperarm under the clavicle, lowerarm under the upperarm, hand under the lowerarm.
        Rcl = _q2m(frames[_ARMS[s][0]][0])
        parents = [Rcl, arm[0][0], arm[1][0]]
        for b, (R, _), P in zip(_ARMS[s][1:], arm, parents):
            new_local[b] = _m2q(np.transpose(P, (0, 2, 1)) @ R)
    print('  %s two-handed frames: %s' % (anim.get_name(), _hand_gap_stats(chains, {s: res[s][2] for s in 'lr'})))
    if write:
        _write_arms(anim, frames, new_local, 'Rokoko arm clipping fix')
    return new_local


def _write_arms(anim, frames, rot, label):
    ctrl = anim.get_editor_property('controller')
    ctrl.open_bracket(label, False)
    for b, q in rot.items():
        _, t, s = frames['_local'][b]
        ctrl.set_bone_track_keys(b, [unreal.Vector(*v) for v in t.tolist()], [unreal.Quat(*v) for v in q.tolist()],
                                 [unreal.Vector(*v) for v in s.tolist()], False)
    ctrl.close_bracket(False)
    eal.save_loaded_asset(anim)


def unfix_clipping(anim):
    """Put back the arm tracks from before the first fix_clipping."""
    np = _np()
    cache = _arm_cache(anim)
    if not os.path.exists(cache):
        print('  %s: no saved arms, nothing to undo' % anim.get_name())
        return
    saved = np.load(cache)
    _write_arms(anim, _frames(anim), {b: saved[b] for b in saved.files}, 'Rokoko arm clipping undo')
    print('  %s: arms restored from %s' % (anim.get_name(), cache))


def fix(take, face=True, clipping=True):
    """Apply fix_face and fix_clipping to every part of a take that has already been run."""
    anims = _take_anims(take)
    if not anims:
        raise RuntimeError('No A_%s_PartN in %s' % (take, _folder(take)))
    for a in anims:
        if face:
            fix_face(a)
        if clipping:
            fix_clipping(a)
    return anims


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


def run(take, files=None, folder=None, blend=BLEND, replace=False, lesson=None, fixes=True):
    """lesson: the YouTube ID of the lesson the take interprets; adds its audio and subtitles and syncs the parts.
    fixes: clean up the face curves and keep the arms out of her clothing (fix_face, fix_clipping)."""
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
    with unreal.ScopedSlowTask(6, 'Rokoko take %s' % take) as task:
        task.make_dialog()
        task.enter_progress_frame(1, 'Importing FBX')
        mesh, raw = import_parts(take, files)
        task.enter_progress_frame(1, 'Building retargeter')
        rtg = make_retargeter(take, mesh)
        task.enter_progress_frame(1, 'Retargeting to Vivian')
        anims = retarget(take, raw, mesh, rtg)
        for a in anims:
            # Arms saved by an earlier fix_clipping belong to the old retarget.
            if os.path.exists(_arm_cache(a)):
                os.remove(_arm_cache(a))
        task.enter_progress_frame(1, 'Recentring and facing the camera')
        for a in anims:
            fix_root(a)
        task.enter_progress_frame(1, 'Face clean-up and arm clipping' if fixes else 'Skipping fixes')
        if fixes:
            for a in anims:
                fix_face(a)
                fix_clipping(a)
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
    fix_only, fixes = False, True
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
        elif a == '--fix':
            fix_only, i = True, i + 1
        elif a == '--no-fix':
            fixes, i = False, i + 1
        else:
            files.append(a)
            i += 1
    if fix_only:
        fix(take)
    elif resync:
        if not lesson:
            raise RuntimeError('--resync needs --lesson <YouTube ID>')
        add_lesson(take, lesson, blend=blend)
    else:
        run(take, files or None, folder, blend, replace, lesson, fixes)


if __name__ == '__main__':
    _main(sys.argv[1:])
