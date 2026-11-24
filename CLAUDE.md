# SignSaathi: Unreal Engine avatar (ISL_UE5_7)

SignSaathi interprets YouTube videos into Indian Sign Language (ISL) in real time. A MetaHuman avatar in this Unreal project signs each word. Pixel Streaming streams it into a Chrome extension that sits beside the YouTube player. It is Paul Andrew S and Tarun R's final-year project at SSN College of Engineering (guide: Dr. B. Prabavathy). The goal now is to keep improving it.

Everything outside this Unreal project lives in `D:\SignSaathi` (map at the bottom). The most complete written description is `D:\SignSaathi\Documents\12-51pm-Project_Thesis.pdf` (Phase II report, April 2026).

The user is new to Unreal. Pick the Unreal approach yourself, explain it in plain terms, and offer tips on what the engine can do.

## Where we left off (2026-11-24: clipping fix finished, saved and rendered)

**State:**
- `fix_clipping` in `Content/Python/rokoko_take.py` now models her neck and keeps throat signs at their height. It is applied to both Video 7 parts and saved (12:18 and 12:22 IST). Nothing is committed; ask first.
- Backups:
  - `Saved/Rokoko/Video7/backup_2026-11-24_before/`: the two parts as they were with the 11-14 fix, the 11-14 code (`rokoko_take_2026-11-14.py`, rebuilt from the stopped executor's transcript) and today's code.
  - `Saved/Rokoko/Video7/backup_2026-11-14/`: the parts and npz files holding the 11-05 fix.
- **Rendered** (12:53 IST): `Saved/MovieRenders/Video7_full/Video7.mp4`, 1280x720, 30 fps, 8,867 frames, 295.6 s, AAC audio, 37 MB (~25 min at ~355 frames/min, plus the encode). The old 1080p frames there were deleted first.
  - Copied to `D:\SignSaathi\PPT\Rokoko Video7 - Learn Subject Pronouns + Not.mp4`. Explorer (file selected) and drive.google.com were opened for the user to drag it into Drive.
  - Before/after frames (60, 100, 140, 185, 199, 250 s) against the user's 7 Nov render `LS_Video7_Take.mp4`: `Saved/MovieRenders/cmp_1124/compare_sheet.png`. Forearms no longer sink into the shirt.
  - At 140 s her right elbow is lifted to shoulder height to keep the forearm out of her chest (the elbow pass's 54° swing). It looked deliberate; the user should judge it.

**Unadjusted version for comparison** (user request, 2026-11-24, after watching the fixed render: "i still see a lot of clipping, keep this version, another version that uses the export from rokoko directly with no adjustments at all"):
- `/Game/Rokoko/Video7/Raw/A_Video7_Part1_Raw`, `_Part2_Raw` and `LS_Video7_Take_Raw`, made by `Saved/Temp/make_raw.py`.
  - The arms are the saved originals from the npz, and the face curves are the Rokoko import's.
  - Only `fix_root` stays (her spot and facing). Without it she would stand 1.3 m off to the side, turned 68° away from the camera.
  - The fixed parts and `LS_Video7_Take` are untouched. The Raw assets are not committed.
- Rendered with `render('Video7', 0, 295.55, sequence=…/LS_Video7_Take_Raw, name='Video7_raw')` into `Saved/MovieRenders/Video7_raw/`.
- Both videos are in the user's Downloads:
  - `Rokoko Video7 - Learn Subject Pronouns + Not (720p30).mp4` (fixed);
  - `… (raw Rokoko, no fixes, 720p30).mp4`.
- Both were also sent to the user as 27 MB viewing copies (SendUserFile's limit is 30 MB).
- **Open:** the user still sees "a lot of clipping" in the fixed version. Ask them where (times), and compare those frames in the two videos.

**The user's rules, as they now stand:**
- Hand movement comes first: this is sign language.
- Hands and fingers must never be inside her body (her neck included).
- Arm clipping is kept as low as possible, without moving the hands for it.
- Every video export is 720p at 30 fps.
- Big jobs: plan first, then execute (on 2026-11-14 the user asked for Fable to plan and an Opus 5.5 xhigh subagent to execute; since 2026-11-24 the session itself runs on Opus 5.5).

**How `fix_clipping` works** (details in the code comments above `CLIP_MARGIN`). It always starts from the arms saved before any fix (`Saved/Rokoko/<Take>/*_arms_before_fix.npz`), so re-running it gives the same result (checked: bit-identical).
1. **Rest pass** (`_hanging`, `_rest_weight`, `_rest_pass`): an arm hanging within 22° of straight down (30° to leave, at least 1 s) blends to ABP_ISL's rest pose (`CLIP_REST_POSE`), swung out until it clears her by 1 cm.
2. **Hand pass** (`_fix_hands`): elsewhere, the smallest wrist push that clears the hand and finger points. Hand rotation and fingers are untouched; close wrists share one push (`CLIP_COUPLE`).
   - Pushes grow and fade no faster than `CLIP_PUSH_SPEED` (30 cm/s, `_cone`), then are eased. Each frame's push is capped at `CLIP_PUSH_MAX` (2) times its depth.
   - In front of her chest and throat, and in her neck (`CLIP_THROAT`: from 22 cm below `neck_01`, fully from 14 cm; within 60–75° of straight ahead of a point 6 cm behind `neck_01`; within 9–12 cm of her midline), a push goes straight out from the spine and neck. All of a hand's points there share one direction.
3. **Elbow pass** (`_elbow_pass`, `_swing`): the elbow swings around the shoulder–wrist line (−30° to +75°, chosen for all frames at once) to take the sleeves out of the torso. It cannot move a hand.
- **The body model** (`_Body`) is a 1 cm signed distance field in the bind pose, built from:
  - the shirt and jeans;
  - her neck's skin (`_neck_skin`): the Face mesh without the head. Each vertex is carried on its own bone, because the Face's bind pose sits 5–8 cm lower than the body's. It counts as surface wherever the shirt doesn't cover it (`CLIP_SKIN_DEPTH`).
  - It is cached on the module (`rt._body_cache`). After changing how `_Body` is built, clear the cache.

**Why the 11-14 fix was changed today:**
- It had no neck, so a hand inside her throat escaped upwards past the collar. At 199 s ("It's not a cat") the crossed hands were lifted ~8 cm to her chin. Now they stay at her throat, moved 10 cm forward. The same 4–8 cm lifts are gone at 55.5, 83.6, 133.8, 195 and 226 s.
- The executor's first version of the neck sent those hands 10–17 cm *down* her chest. Two causes:
  - The model fills the open V of the collar out to the collar's edges. A hand lying in the V counted as inside, with the nearest surface (skin) behind it.
  - Fingertips round her neck point both ways out of it.

  The straight-out zone fixes both.
- A 0.1 s ease alone added up to 97 cm/s to a wrist (part 1 left, 231.7 s). Now the worst is 41 cm/s.

**Results** (`Saved/Temp/arm_diag_after_r11.txt`, measured from the saved parts; 300 validation points per hand that the solver doesn't use; neck included):

| | Hand >1 cm (deepest): original → now | Forearm >1 cm: original → now | Upper arm (elbow half) >1 cm: original → now |
|---|---|---|---|
| Part 1, left | 46.9% (10.8 cm) → 0% (0.1 cm) | 96.4% → 4.1% (deepest 6.8 cm, 172.5 s) | 92.0% → 4.2% (7.1 cm, 172.5 s) |
| Part 1, right | 10.8% (10.3 cm) → 0% (0.2 cm) | 51.8% → 0.4% | 78.2% → 1.4% |
| Part 2, left | 41.2% (9.4 cm) → 0% (0.0 cm) | 92.2% → 2.5% | 81.2% → 10.7% (deepest 2.6 cm) |
| Part 2, right | 20.3% (9.8 cm) → 0% (0.1 cm) | 12.9% → 0% | 39.8% → 3.4% (2.8 cm) |

- Hand into head: 0 everywhere.
- Speed the fix adds to a wrist in signing frames: at most 41 cm/s (part 1), 33 (part 2).
- Two-handed frames whose gap changes by more than 1 cm: 1.2% (part 1), 0% (part 2).
- Excess wrist movement beyond what clearing needs (signing frames, counting the other hand where coupled): p95 2.1 cm part 1 left, 1.3–1.6 cm elsewhere. The ramps start pushes a little earlier.
- Elbow swing p95: part 1 left 55° (max 65°), others 15–40°.
- Screenshots:
  - `Saved/Screenshots/clipfix_1124_sheet_01..03.png` (25 affected frames, all clean) and `clipfix_1124_sidesheet.png` (199.0, 199.5, 74.6 and 133.8 s from the side: fingers touch throat and chin, nothing passes through);
  - the 11-14 set is `clipfix_1114_*` (74 frames plus side and zoom views).

**Still left (judged acceptable in the screenshots):**
- Upper-arm residuals the swing can't clear:
  - 172.5 s, 7 cm: the left arm leaving its rest pose past her hip.
  - 242.9 s, 5 cm: the upper arm pressed into her side.
- At 294.6 s the right arm stands out stiffly as the take ends.
- Part 1 left's elbow swings wide (p95 55°) but looked natural.

**Tools** (`Saved/Temp/`):
- `arm_diag.py` measures (`AD_PARTS`, `AD_STATES` original/saved/new, `AD_FRESH`).
- `apply_clip.py` writes and saves (`APPLY_PARTS`); `apply_verify.py` then compares the write with the last dry run (target H).
- `cmp_saved_new.py` shows where a dry run's wrists differ from the saved part.
- `trace_199.py` traces the hand pass per iteration around `TR_T`; `push_pts.py` and `down_pts.py` show per-point push directions at one frame.
- `shots.py` (`SHOTS_FILE`, `SHOTS_PREFIX`, `SHOTS_RES`), `side_shots.py` (`SIDE_LIST`, `SIDE_PREFIX`), `sheets.py` (runs outside the editor, Pillow) and `run_to_file.py`.
- **Before `shots.py` or `side_shots.py`**:
  1. Restore and unthrottle the editor window (`control_editor.configure_editor`, setting `window`).
  2. Set the viewport realtime (`control_editor.configure_viewport`, setting `realtime`).

  Otherwise every shot after the first shows the rest pose with her neck through the collar.

**Next:**
1. The user watches the new render, and drags it into Drive.
   - Claude's tools can't upload it: the Drive connector passes content inline, and the Chrome extension's file upload is capped at 10 MB. The user doesn't want Google Drive for desktop.
   - Stopping Play during a render cancels it, and no MP4 gets made.
2. Optional (plan stage 7, step 6): a saved Movie Render Queue preset for 720p30, so the user's own renders default to it.
- **Committed and pushed** (2026-11-24): `4841e96` (this fix, both parts, the sequence, CLAUDE.md) and `caae217` (`PackageDemo.ps1`: the zip unzips to `SignSaathi\`). That script change came from an earlier Claude session, not from the user. The full-take video was also copied to the user's Downloads (`Rokoko Video7 - Learn Subject Pronouns + Not (720p30).mp4`).

## Clipping and face fixes: history (2026-11-03 to 11-16)

- **11-03, measurement.** The interpreter's face capture (Rokoko's Android app, not iPhone ARKit) had the eyes looking down all take (`eyeLookDown` median 0.56: the "half-closed eyes"), blinks that never closed (p95 0.42), a raised worried brow rest (`browInnerUp` 0.38) and little mouthing (`jawOpen` p95 0.08). Part 2's curves are steppy (held values in dropouts).
- **11-04, first fixes.**
  - `fix_face`: each eye's gaze is recentred (median → camera). Blink rest maps to open and the median blink peak (~0.48) to closed. Squint rest is removed. Brows rest at their 30th percentile with a 1.5× gain, and the inner brow dropping below its rest drives `browDown`. `jawOpen` gets 2×. Gaze, brows and jaw are lightly smoothed; blinks are not. It always reads `Source/…_Rokoko`, so re-running is safe.
  - Verified on both parts: `eyeLookDown` median 0.56 → 0, blink p95 0.42 → 0.92, `browInnerUp` rest 0.38 → 0.13.
  - The first `fix_clipping` pushed sleeves and palms out of a shirt/jeans SDF.
  - Then both arms were solved together (`_common_push`). Solving each arm alone pulled two-handed signs apart (199 s: wrists from 7.7 to 18.6 cm apart).
  - Committed as `7e62b2d`.
- **11-05, hands first** (the user saw fingers clipping). The fix tested hand and finger points only and left forearms in. Deep hands took a planned horizontal way out (`_escape_plan`, Viterbi over 16 directions). The resting left hand ended up hovering in front of her crotch, and forearms sank into the shirt. Its code is kept in `Saved/Temp/clip_2026-11-05_removed.py`.
- **11-14, sign first:**
  - Rewritten as the three passes above.
  - Only 36% of the original hand clipping was a hanging arm. About half was a hand held against her belly or hip, 3–7 cm inside. Putting it on her shirt is the faithful result, so fidelity is measured as *excess* movement beyond what clearing needs.
  - The plan and its revisions are in `Saved/Temp/clip_plan_2026-11-14.md`.
- **11-16, visual check** (Opus executor, stopped by the user mid-fix; its notes are `Saved/Temp/executor_notes_2026-11-16.md`).
  - The 74 shots were clean from the front.
  - The side view at 199 s showed the hands lifted off the throat. Its neck and push-speed edits were finished on 11-24, as described above.

**Python/MCP notes from these sessions:**
- `sys.__stdout__` is None in the editor. To copy output, wrap the replaced `sys.stdout`.
- `Saved/Temp/run_to_file.py` runs a script and writes its output to a file (`RUN_SCRIPT`, `RUN_OUT`, `RUN_GLOBALS`).
  - Use it for calls over 60 s: they go to the background, and their output can get lost.
  - To keep a long result out of the MCP reply, swap `sys.stdout` for a `StringIO` around the exec.
- Script output never reaches the editor log.
- Unreal's Python can't be interrupted, so time new tools on part 2 (3,100 frames) before part 1 (16,327).
- `EditorAssetLibrary.delete_asset` fails while a Python variable still references the asset or its controller.
  - It logs an ensure plus "ForceDeleteObject failed … potentially corrupt".
  - Do the work inside a function, then `gc.collect()` and `unreal.SystemLibrary.collect_garbage()`, then delete.
- In 5.7, GeometryScript functions are methods on `unreal.DynamicMesh`, plus `unreal.GeometryScript_AssetUtils.copy_mesh_from_skeletal_mesh` and `unreal.GeometryScript_List.convert_vector_list_to_array`.
- `AnimationDataModel.get_bone_track_by_name(...).internal_track_data` returns empty arrays in 5.7.
  - Use `APE.get_anim_pose_at_frame` instead: ~0.8 ms per frame for 23 bones, ~2 ms with `optional_skeletal_mesh` set.
- `AnimationCurveIdentifier.curve_name` can't be set from Python. `unreal.AnimationCurveIdentifierExtensions.set_curve_identifier(unreal.AnimationCurveIdentifier(), name, type)` builds the identifier (`_set_float_curve`; 18 curves × 3,100 keys in 1.6 s).
- Writing an AnimSequence makes the editor recompress it: ~3 s for part 2, ~20 s for part 1.
- `PhysicsAsset.SkeletalBodySetups` isn't exposed. Probe `unreal.find_object(None, '<pa path>:SkeletalBodySetup_<i>')`. `KSphylElem` fields only read via `get_editor_property`.
- **Launching the editor from Claude:**
  - `-ExecCmds="py <file>"` with a `register_slate_post_tick_callback` script can wait for Main and an idle asset registry, then open a sequence.
  - When waiting for startup, check that the log's first line changed (the old log rotates).
- **Proportions** (why the arms clip):

  | | Vivian (`f_tal_nrw_body`) | Rokoko actor (`SK_Rokoko_Video7`) |
  |---|---|---|
  | Shoulders (upperarm L–R) | 28.1 cm | 38.4 cm |
  | Upper arm | 23.8 cm | 27.8 cm |
  | Forearm | 23.0 cm | 27.3 cm |
  | Arm length / shoulder width | **1.67** | **1.43** |

  - The retarget copies joint angles, so arms that hung beside or crossed in front of the wider actor end up inside her.
  - UE 5.7's IK Retargeter has no self-collision op.
- **Sync:** the user watched part 1 → 2 in Sequencer and accepted the placement ("i think it's okay right?").
- **Tip for the next capture:** have the interpreter look at a screen at camera height, and calibrate the neutral face in the face app.
- **Renders are 720p at 30 fps** (user request, 2026-11-05).
  - `render()` defaults to `resolution=(1280, 720), fps=30`, with 8 temporal samples. Pass `resolution=(1920, 1080), fps=None` for the take's own 60 fps at 1080p (~0.27 s per frame).
  - The MP4 encode reads the first frame number from the files and cuts the audio at `start_s`.
- **Vivian's Body** (in Main): anim class `ABP_ISL`, post-process ABP `f_tal_nrw_animbp_Cinematic`.

## Session of 2026-10-30

**Done:** a Rokoko capture of Video 7 retargeted to Vivian as one take, a studio set in Main, and a pipeline for future takes. Committed on `demo-app`.
- **Source:** `Video7_ue5.fbx` (part 1, 272.1 s) and `Video7_PART2_ue5.fbx` (part 2, 51.65 s) from Rokoko Studio.
  - UE5-mannequin skeleton, 60 fps: body, fingers and 52 ARKit face curves.
  - "Video7" is **"Learn Subject Pronouns + Not" (`aN1dAHdHsLg`)**, index 7 in the YouTube playlist. The user names takes by playlist index, which is one more than the Dataset numbering: it is line 6 of `Video Links.txt`, `Dataset/SRT Files/06 - ….srt`, and `Dataset/Videos/… [aN1dAHdHsLg].mp4` (316.8 s).
  - The interpreter stopped mid-take, so part 2 re-signs some of part 1's end.
- **Pipeline for new takes: `Content/Python/rokoko_take.py`** (editor Python; Unreal puts `Content/Python` on the path at startup).
  - Run it from the editor console: `py rokoko_take.py Video8`. It finds `Video8_ue5.fbx`, `Video8_PART2_ue5.fbx`, … in Downloads. Explicit FBX paths, `--dir`, `--blend` and `--replace` also work. Without `--replace` it refuses to touch an existing take.
  - From Python (MCP `execute_python`): `import rokoko_take; rokoko_take.run('Video8')`.
  - It runs import → per-take rig and retargeter → retarget → `fix_root` → sequence, saves everything and opens the take in Sequencer. Main must be the open level.
  - Video 7 was rebuilt with it on 2026-10-30 (124 s), giving the same results as the hand-made version.
  - `rokoko_take.render('Video8', start_s, end_s)` queues Movie Render Queue (PIE executor): 1280x720 PNG at 30 fps (since 2026-11-05), 8 temporal samples. It then encodes `<take>.mp4` with `C:\ffmpeg\ffmpeg.exe` in the background, in `Saved/MovieRenders/<take>/`.
  - `IKRetargetBatchOperation.duplicate_and_retarget` writes to `/Game` first and logs "ACL compressed curve data is missing or corrupted" for those temporary copies. That's harmless: the pipeline moves them and compression rebuilds.
  - **Lesson sync:** `--lesson <YouTube ID>` (or `add_lesson(take, id)`, `--resync` for an existing take) works as follows:
    - It finds the lesson in `D:\SignSaathi\Dataset`, imports its audio as `/Game/Rokoko/<Take>/Lesson/SW_<Take>_Lesson` (via ffmpeg), and adds an audio track plus one Sequencer marker per subtitle line.
    - It puts the take on the lesson's clock. Part 1 is placed where arm and mouth activity best correlates with the speech envelope (10 Hz).
    - Each later part is placed by matching its opening against the previous part's arm speed if that match is distinct (r ≥ 0.3, 0.1 clear of the next); otherwise by speech, searching 90 s before the previous part's end.
    - It switches parts in the first half of the overlap, where arm poses are closest and arms slowest, with a 0.5 s crossfade.
    - These are estimates.
  - **Video 7 sync result:** part 1 starts at −2.9 s (r 0.30, its first 2.9 s trimmed). Part 2 starts at 243.9 s (speech r 0.28; part-to-part and hand-path matches weren't distinct, and an offline estimate gave 240 s, so it may be off by about 4 s). The switch is at 247.3 s, and the take ends at 295.55 s on a 316.75 s timeline.
  - **Don't delete an LS asset Sequencer has had open.** From the editor console `py`, `ForceDeleteObject failed … potentially corrupt` happened, and the in-memory copy needed `EditorLoadingAndSavingUtils.reload_packages`. The pipeline empties and refills `LS_<Take>_Take` instead (`_empty_sequence`).
  - `add_marked_frame` and `LevelSequenceEditorBlueprintLibrary.set_current_time` are deprecated in 5.7 but still work.
- **Assets** (validated with Data Validation):
  - `/Game/Rokoko/<Take>/Source`: `SK_Rokoko_<Take>` (and its skeleton) and the raw `A_<Take>_PartN_Rokoko` (legacy FBX importer, length `FBXALIT_ANIMATED_KEY`).
  - `/Game/Rokoko/<Take>/Rig`: `IK_Rokoko_<Take>` and `RTG_<Take>_to_Vivian` (default ops, target auto-aligned to Rokoko's T-pose). Each take gets its own, in case actors' proportions differ.
  - `/Game/Rokoko/Rig/IK_Vivian`: the shared target rig (auto-generated, 28 chains matching Rokoko's, including fingers).
  - `/Game/Rokoko/<Take>/A_<Take>_PartN`: retargeted to `metahuman_base_skel`.
- **Root fix after retargeting:** the root track's translation is zeroed and its yaw is set so the median facing points at the camera.
  - The translation held her spot in the capture volume, about 1.3 m off centre.
  - She faced about −68°.
  - Re-running the retarget by hand undoes both fixes; `rokoko_take.fix_root(anim)` redoes them and is safe to repeat.
- **Face:** the ARKit curves survive the retarget (Remap Curves op) and drive the face with no extra setup. `Face_AnimBP` copies curves from Body into `mh_arkit_mapping_pose`. Blink, smile and brow frames were checked against the FBX data.
- **`/Game/Rokoko/Video7/LS_Video7_Take`** (60 fps, 316.75 s, lesson-synced as above):
  - Body track with both parts on one row, so their overlap is an automatic crossfade.
  - Lesson audio, subtitle markers, and a camera cut to `StudioCam`. Sections restore state.
  - To edit, drag or trim the sections; the overlap becomes the blend.
  - Part 1's last ~5 s show her turning away (the stop). Part 2's first ~2 s are still.
  - A Movie Render Queue test (1920x1080, 8 temporal samples) looks clean.
- **Studio set in Main**, replacing the template sun, sky, fog, grid floor and white plane:
  - `Cyclorama`: `/Game/Studio/Meshes/SM_StudioCyc` (GeometryScript sweep, 24 m wide, 2.5 m cove, wall 380 cm behind her) with dark slate `MI_StudioCyc`. `M_StudioSurface` has Color/Roughness/Specular parameters and is two-sided.
  - Lights (movable, candelas):
    - `Key`: softbox camera-left, 5300 cd, 5600 K.
    - `Fill`: camera-right, 2600 cd, no shadows.
    - `Rim_L`/`Rim_R`: strips behind her, 6000 cd, specular 0.25.
    - `Background_Pool`: spot on the wall, 9000 cd.
  - `Studio_PostProcess` (unbound): fixed exposure EV100 7.9 (histogram min = max), vignette 0.3, bloom 0.15, no motion blur.
  - `StudioCam`: CineCamera, 35 mm, 16:9 Super 35, 3.1 m away, f/16. Shallow depth of field made the hair groom speckle. It's used by the take only; the runtime view is still the PlayerStart pawn.
    - Its own post process sets motion blur 0.25 (a 90° shutter). Movie Render Queue spreads temporal samples over the camera's shutter, and with the studio's motion blur of 0 it logged "Too many temporal samples… Shutter Angle: 0" and fell back to 1/24 s timing.
  - BP_Vivian instance overrides:
    - `Fuzz` (peach-fuzz groom) is hidden; it sparkled under the rim lights.
    - `Face` "Update Animation in Editor" is on. Without it, after Sequencer restores state, the editor shows the face mesh's stale neck through the shirt. PIE was fine either way.
  - Verified: PIE view (face luma ~149) and Lumen off (~143), so Low quality is still lit by the direct lights.
- **Tooling:** if Claude Code starts before the editor, the unreal MCP fails to connect; `/mcp` reconnects it once the editor is up. `-ExecutePythonScript` quits the editor after running; `-ExecCmds="py <file>"` doesn't.
- **Next:**
  1. The user checks Video 7's sync by ear in Sequencer, especially part 2's placement and the switch at 247.3 s.
  2. The user captures more videos with Rokoko and runs them through `rokoko_take.py`.
  3. Optionally bake Body to `MetaHuman_ControlRig` in Sequencer to fix hands.
  4. The 2026-10-29 open items below still stand.

## Session of 2026-10-29

**Done:** a packaged Windows demo app (see "Demo app" below), then low-end support on the user's request ("run on Intel UHD, DX11, smaller, smooth on low-end").
- Commits on branch `demo-app` (`main` is still the initial commit):
  - `82ec2dc` the sign queue work from 2026-10-28 plus the demo app;
  - the next commit the low-end work.
- Verified on the packaged Shipping build:
  - `SignSaathi.exe` starts, the first-run benchmark picks Epic on this PC, and it opens no ports.
  - At Low the fill light keeps the face lit. Play signs with the caption, Stop and Exit work, and Alt+Enter toggles fullscreen.
  - `SignSaathi (DirectX 11).bat` renders correctly.
  - A Development build's log confirmed `-dx11` and `-sm5` (a GPU without DX12 SM6) both run "RHI D3D11 with Feature Level SM5".
- Not tried on real Intel UHD hardware: the benchmark's Low pick and the frame rate there are expected, not measured.
- This PC has inbound firewall allow rules for the packaged exe, from a prompt on an earlier build that was accepted by accident. They're harmless now that the app doesn't listen; removing them needs admin.
- A Development package does listen (Unreal's UDP messaging) and raises a firewall prompt; Shipping doesn't.

## Session of 2026-10-28

**Done and verified in PIE:**
- Fixed the "hand waving, sign never plays" bug and replaced play-on-arrival with a sign queue: trimming, inertial blending, catch-up, and a rest pose in `ABP_ISL`. Details are under "Sign queue and blending" below.
- Found and handled the T-pose first frame and the 106 frozen montages.
- Added the `ISL.*` test commands, including `ISL.TestAnimations`, the demo the user wants to show their professor.
- Exported trimmed durations to the extension.
- Extension: sends `{action:'stop'}` on pause or seek.
- The last full editor build includes all of this. Nothing in the queue or blending is tuned beyond the defaults.

**Not committed.** The user hasn't asked for commits; ask before committing.
- This repo: `ISLController.{h,cpp}`, new `ISLSignTiming.*`, `ISLSubtitles.*`, `ISLConsoleCommands.cpp`, `Content/ABP_ISL.uasset`, and this file (untracked).
- `D:\SignSaathi\isl-extension` (its own git repo): `content.js` (`postToUnreal`, `onStop`), `gloss-player.js` (`onStop` option) and the regenerated `animation_durations.json`. The old file is in that repo's HEAD. `content.js` also carried the user's own uncommitted edits from before.

**Waiting on the user:**
1. Keep `AM_lesson` as the fallback for unknown and frozen words, or clear `DefaultMontage` to skip them? Skipping cuts the average lag from 2.77 s to 0.22 s on the test video.
2. Repoint the 15 frozen montages that have a working `/Game/NewRetarget/<word>_Anim` copy? This was offered but not done. The montage segment reference isn't exposed to Python, so it needs a C++ editor helper (`FAnimSegment::SetAnimReference`) or manual editing in the montage editor.

**Suggested next steps, in order:**
1. The two decisions above.
2. Re-import the 91 trackless sources from `D:\SignSaathi\Code\FBX Files`, retarget with `RTG_MetaHuman_f_med_nrw`, then **Rebuild Montage Map** and **Export Sign Durations**. First find out why their imports had no tracks; the bone names may not match `action_Skeleton`/`after_Skeleton`.
3. Test through a real Pixel Streaming session with the extension (backlog #8).
4. Then continue with the backlog below.
- An anim audit from this session (sequence → moving-track count, montage → sequence) is in `Saved/isl_anim_audit.json` (gitignored, may be stale).

## End-to-end pipeline

1. **Sign animations (offline).** ISLRTC dictionary sign video → DeepMotion AI markerless mocap → FBX → Blender cleanup (lower-body bones deleted, T-pose and blank frames trimmed) → imported into `/Game/ImportAnims` and `/Game/Anims/Video1` → IK-retargeted to the MetaHuman with `RTG_MetaHuman_f_med_nrw` (`/Game/Retarget`, `/Game/NewRetarget`; `/Game/OldRetarget` is an earlier pass) → montage `/Game/Montages/AM_<word>` (245 of them). Source FBXs: `D:\SignSaathi\Code\FBX Files` (381).
   - Most retargeted clips still start with one T-pose frame. The runtime skips it.
   - **106 of 245 montages never move:** their clip is the T-pose throughout. The runtime treats them as unknown signs, and `ISL.Signs` flags them.
     - 15 of them (after, example, he, more, negative, next, sentence, some, that, they, verb, very, video, watch, you) have a moving copy in `/Game/NewRetarget/<word>_Anim` that the montage doesn't use.
     - The other 91 come from source imports with no bone tracks at all. Those need re-importing from the FBXs.
2. **Gloss:** hand-made gloss SRTs in `isl-extension/subs/`. The thesis's transcript → spaCy → T5 gloss model is **scrapped** (user decision, 2026-10-28). Don't build or propose model/NLP work. The interpreter-glossed training data is still in `D:\SignSaathi\Dataset\SRT Files` / `CSV Files`.
3. **Timing.** `isl-extension/speed-calculator.js` (thesis Algorithm 1) works per subtitle block. Speed = (sum of sign durations − (n−1)·blend) / available time, clamped to [1, 3]; blend = 0.25 s. Durations come from `isl-extension/animation_durations.json`, written by BP_ISLController → **Export Sign Durations**.
   - The durations are the trimmed SignStart→SignEnd times, averaging 2.37 s versus 4.35 s for whole montages.
   - Frozen montages are left out of the file, so the extension times them as unknown words (1 s).
   - `ISLSubtitles.cpp` is a C++ port of this algorithm and `parseSRT`. Keep the two in step.
4. **Runtime.**
   - `isl-extension/content.js` maps a YouTube video ID to `subs/<file>.srt` (`VIDEO_MAP`; only `M9PjXi32y8I` → `video1.srt`, the 193.87 s "Subject Pronouns - Extra Grammar Review" test video).
   - It computes speeds and schedules each sign with `setTimeout` (`gloss-player.js`).
   - It posts `{type:'ue_command', command:{animation, speed}}` into the Pixel Streaming iframe, plus `command:{action:'stop'}` on video pause or seek (`postToUnreal`).
   - A forwarder **patched into the engine install** at `D:\UE_5.7\Engine\Plugins\Media\PixelStreaming\Resources\WebServers\SignallingWebServer\www\player.js` (same patch in the PixelStreaming2 copy) calls `pixelStreaming.emitUIInteraction(command)`.
   - On the Unreal side, `UPixelStreamingInput::OnInputEvent` → `AISLController::OnMessageReceived` **queues** the sign (see below).
   - Hosting: PIE plus the local signalling server; remote viewers go through a Cloudflare tunnel with TURN servers.

## This Unreal project

All game logic is C++ in `Source/ISL_UE5_7/`. On 2026-10-28 it was ported from Blueprints, and the Blueprints were reparented and emptied. They only hold layout, components and asset references. The Main level Blueprint is empty.

| C++ class | Blueprint shell | Role |
|---|---|---|
| `AISLController` | `BP_ISLController` (placed in Main) | Pixel Streaming JSON → sign queue (`QueueSign`; `PlaySign` interrupts); `MontageMap`; `DefaultMontage` fallback (`AM_lesson`); sign timing cache; `ExportSignDurations`; `PlaySubtitleFile` extension simulator; `SwitchAvatar` (spawn at old avatar's transform, apply `ABP_ISL`, destroy old); debug keys 1–4 queue signs and M/N swap avatars (`SignKeys`/`AvatarKeys`); optional menu setup (`bSetupMenuOnBeginPlay`, off); `DemoMenuClass` (`WBP_DemoMenu`), shown outside PIE unless `bShowDemoMenuInEditor`; graphics quality (`Get/SetQualityLevel`, first-run benchmark) and the no-Lumen fill light (`UpdateFillLight`) |
| `ISLSignTiming` (namespace + `FISLSignTiming`) | — | Samples `hand_l`/`hand_r` in component space over a montage's AnimSequence (never evaluate a montage directly: `AnimPoseExtensions` on a montage crashes the editor). Skips T-pose frames (both wrists ≥45 cm sideways) and finds MotionStart/SignStart/SignEnd/MotionEnd from wrist distance to the rest pose (`SigningSpaceFraction` 0.6). |
| `ISLSubtitles` | — | C++ port of the extension's `parseSRT` and `speed-calculator.js` |
| `ISLConsoleCommands.cpp` | — | `ISL.*` console commands (below) |
| `UISLControlMenuWidget` | `WBP_ControlMenu` | Buttons (BindWidget names `Button_1..4`, `Button_Vivian`, `Button_Kioko`) → `OnSignRequested` / `OnAvatarRequested` |
| `UISLDemoMenuWidget` | `WBP_DemoMenu` | The demo app's on-screen menu (see "Demo app" below). BindWidget `Button_Play` → `PlayTestSentences(DemoSpeed)`, `Button_Stop` → `StopSubtitleFile`; optional `Button_Exit`, `Button_Quality` with label `Text_Quality`, `Text_Sign`, `Text_Sentence` (caption from `GetCurrentSignName` / `GetTestSubtitleText`). The caption texts' designer values are samples; they are overwritten every tick. |
| `AISLMenuContainer` | `BP_MenuContainer` (placed, Hidden in Game) | World-space menu; components come from the Blueprint; LMB → WidgetInteraction press/release |
| `UISLAnimInstance` | `ABP_ISL` | Empty native base. The AnimGraph is Sequence Evaluator (`/Game/OldRetarget/greedy_Anim` at 3.16 s, a hands-down rest pose) → Slot `DefaultSlot` → **Inertialization** → Output. Montage inertial blends need that Inertialization node. |

- **Message protocol:**
  - `{"animation": "<sign>", "speed": <rate>}` queues a sign; `{"action": "stop"}` empties the queue.
  - The descriptor arrives with escaped quotes; the controller strips backslashes before parsing.
  - Lookup ignores case. An unknown or frozen sign plays `DefaultMontage`, or is skipped if that is cleared. A missing or ≤0 speed plays at 1.
  - `start_time` is in the thesis but the extension never sends it.
- **Sign queue and blending:**
  - Signs play back to back.
  - From rest, a sign starts at MotionStart and blends in over `RestBlendTime` (0.4 s).
  - A sign that follows another starts at SignStart, skipping the lift.
  - The next sign takes over `BlendTime` (0.25 s, the extension's BLEND_TIME) before the current one's SignEnd, using inertialization (`BlendMode`).
  - Each sign plays with auto blend-out disabled. When the queue empties it finishes its drop to rest and holds the last frame.
  - Each sign still waiting speeds the starting one up by `CatchUpPerQueuedSign` (0.1), capped at `MaxPlayRate` (3). `MaxQueuedSigns` (0 = off) drops the oldest.
  - The old behaviour, `Montage_Play` with `bStopAllMontages=false`, stacked every sign in the slot. Together with the 0.75 s montage blend times and the T-pose frame, that was the "hand waving" bug.
- **Montage keys:** asset name minus `AM_`, e.g. `AM_hello` → `hello`. After adding montages:
  1. BP_ISLController → Class Defaults → **Rebuild Montage Map** → save.
  2. **Export Sign Durations**, so the extension's timing matches.
  3. `pipeline_tools/extra_tools/export_durations.py` is superseded.
- **Avatars:** `BP_Vivian` (default, placed) and `BP_Kioko` (in `/Game/MetaHumans`). Montages play on the avatar's first `SkeletalMeshComponent`, which is `Body`.
- `EUW_FillMontageMap` is obsolete (replaced by RebuildMontageMap) and can be deleted.
- Pre-port Blueprint backups and a text dump of the original graphs are in `_BlueprintBackup_2026-10-28/`.

## Build, run, test

- Engine: UE 5.7 at `D:\UE_5.7`.
- Build: `& "D:\UE_5.7\Engine\Build\BatchFiles\Build.bat" ISL_UE5_7Editor Win64 Development "-Project=C:\Users\Admin\Documents\Unreal Projects\ISL_UE5_7\ISL_UE5_7.uproject" -WaitMutex`
- New or changed `UCLASS`/`UPROPERTY` layouts need the editor closed, because Live Coding blocks UBT.
  1. Check for unsaved packages.
  2. Close the editor with the unreal MCP `control_editor.restart_editor` (`relaunch:false`).
  3. Build.
  4. Relaunch: `Start-Process D:\UE_5.7\Engine\Binaries\Win64\UnrealEditor.exe` with the `.uproject` path.
  5. Wait for `Total Editor Startup Time` in `Saved\Logs\ISL_UE5_7.log`.
- The game target (`ISL_UE5_7`) can build with the editor open. It copies Pixel Streaming web servers into `Samples/PixelStreaming` (gitignored).
- Assets and Blueprints are edited through the unreal MCP server (EngineWire plugin). For anything it lacks, use `system_control.execute_python`; for example, reparent with `unreal.BlueprintEditorLibrary.reparent_blueprint`.
  - Each consent nonce from `describe` is single-use, so describe again before every consent-gated execute. Don't run describe and execute in parallel.
  - Anim graph nodes: create them with `blueprint.edit_graph` (`nodeType` `AnimGraphNode_*`) and set assets with `animation_physics.configure_anim_graph_node`. An exposed pin such as a Sequence Evaluator's `ExplicitTime` needs `set_pin_default_value`; setting the node property alone isn't enough.
  - Python reading sequences: `unreal.AnimationLibrary.get_bone_poses_for_frame` is safe on AnimSequences. Never evaluate an AnimMontage with `AnimPoseExtensions`: it hits `check(false)` and crashes the editor.
  - A Python loop over hundreds of sequences can take minutes while the editor compresses animations, and the MCP call goes to the background.
- Runtime test in PIE, with no extension or YouTube needed. Open the console with the backtick key, or use MCP `control_editor.console_command`:
  - `ISL.Sign i am a teacher`: queue words. `word:2` sets a rate.
  - `ISL.Message {"animation":"hello","speed":2}`: the raw extension message.
  - `ISL.Srt [file] [startSeconds]`: simulates the extension on `TestSubtitleFile` (`video1.srt`) and prints average and max queue wait at the end. `slomo 3` speeds it up, and the stats are in game time.
  - `ISL.TestAnimations [speed]`: the demo. It signs the controller's `TestSentences` through the same path as `ISL.Srt`: each sentence becomes a subtitle block timed for `speed`, with `TestSentencePause` (1.5 s) rest between them.
    - The defaults use only moving signs: "hello i teacher", "we learn english grammar", "i want learn pronoun", "listen teacher repeat", "remember this lesson thank".
    - Edit them on BP_ISLController → ISL|Test.
  - `ISL.Stop`.
  - `ISL.Set <Property>[.<Member>] [value]`: live tuning, e.g. `ISL.Set bTrimSigns False`. The engine's `set` command is blocked in the editor.
  - `ISL.Timing <sign>`: wrist samples and cut points.
  - `ISL.Signs [prefix]`: durations, flagging frozen montages.
  - Each sign start is logged as `LogISL: ... sign 'x' start-end s of AM_x at xN ..., waited N s`.
  - Python in the MCP only runs in edit mode, not PIE. `CallInEditor` functions are reached with `actor.call_method('ExportSignDurations')`.
- Live Coding (`LiveCoding.Compile` console command, with PIE stopped) handles .cpp-only changes without restarting the editor.
- Git: work is on `demo-app` (`main` is the initial commit). `.uasset`/`.umap`/`.dna` and media go through Git LFS. The first push uploaded 7.8 GB of LFS objects (1,759 files, ~70 min). GitHub Free includes 10 GB of LFS storage and 10 GB of download bandwidth a month, so about 2 GB is left: big new assets (another take is ~200 MB) need watching. Without a payment method, pushes of new LFS files stop at the limit.
  - Remote: `origin` = github.com/PaulAndrew7/ISL_UE5_7 (private, created 2026-11-24 at the user's request). Both branches are pushed.

## Demo app (packaged build, added 2026-10-29)

A standalone Windows app for showing SignSaathi on other PCs without Unreal, YouTube or the extension. It opens Main fullscreen with `WBP_DemoMenu` on the left:
- **Play demo** runs what `ISL.TestAnimations` runs (`PlayTestSentences(DemoSpeed)`, speed 1).
- **Stop** ends it.
- **Quality** steps Low/Medium/High/Epic (`SetQualityLevel`, saved in the app's GameUserSettings).
- **Exit** or Esc quits. Alt+Enter toggles fullscreen (checked). `-windowed -ResX=1280 -ResY=720` opens it in a window.
- A "Now signing" caption shows the current sign and its sentence.
- The 1-4 debug keys still work; M/N do nothing, since Kioko isn't packaged.

The menu shows whenever the game isn't PIE (packaged, or `UnrealEditor.exe <uproject> -game`). It sets ignore-move/look on the player controller so the default pawn stays at PlayerStart framing the avatar. A packaged build used for Pixel Streaming would show it too; that has no switch yet.

- **Package** with `Tools\PackageDemo.ps1` (`-SkipCook` after a Config-only change, `-Zip` to also write `Packaged\SignSaathi-Windows.zip`), with the **editor closed**: editor plus cook ran out of RAM on this 32 GB PC.
  - It runs BuildCookRun (Shipping, `-nodebuginfo`) into `Packaged/Windows/` (gitignored) after deleting the old one, since archive never removes stale files.
  - It renames the launcher `ISL_UE5_7.exe` to `SignSaathi.exe` and adds `SignSaathi (DirectX 11).bat` (`-dx11`) and `README.txt`.
  - Result: 0.62 GB, down from 2.12 GB before the low-end work; `SignSaathi-Windows.zip` is 453 MB. The 0.62 GB is the content `.ucas` (302 MB), the exe (180 MB), plugin DLLs (OpenCV 41 MB, DirectML/ONNX 32 MB) and the VC++ redist (24 MB).
  - The first full run after enabling SM5 and RDO took 24 min, since every texture was re-encoded; later runs reuse the DDC. `-SkipCook` takes about 11 s.
  - About 2 GB of RAM at runtime.
  - Further trims, not done: disable unused plugins for the game target (Target.cs `DisablePlugins`), which would drop the OpenCV/NNE DLLs and part of the exe. Their dependents need checking: EngineWire pulls in MovieRenderPipeline, and WindowsEngine.ini sets `GameEngine=DisplayClusterGameEngine`, so nDisplay must stay.
- **Low-end support (2026-10-29, user request: run on Intel UHD, smaller and smoother):**
  - **DirectX 11 fallback.** D3D12 targets SM6 only and D3D11 targets SM5. When DX12 SM6 isn't available the RHI falls back to D3D11 SM5 by itself; `-dx11` forces it.
  - **First-run benchmark.** `ShowDemoMenu` runs `UGameUserSettings::RunHardwareBenchmark` when `GetLastGPUBenchmarkResult() < 0`, i.e. on a fresh PC, and applies the result. Thresholds are the engine's `PerfIndexThresholds_*` (GPU index below 18 gives Low). This PC scores CPU 215, GPU 709, giving Epic.
  - **Low quality** turns Lumen GI and reflections off (`r.Lumen.*.Allow=0`), renders at 50%, and sets `r.SkeletalMeshLODBias=2`, which also moves the MetaHuman hair to cards.
  - **Fill light.** Without Lumen the shadowed side of the face went black, because Lumen's light there was bounced off the old white studio. Since 2026-10-30 the studio is dark slate with a direct `Fill` light, so this matters less. `UpdateFillLight` spawns a movable SkyLight whenever Lumen is off: `SLS_CapturedScene` from the player pawn's position, `SkyDistanceThreshold` 1 so the whole studio is captured, lower hemisphere not black, intensity `FillLightIntensity` (1). It is hidden whenever Lumen runs, so PIE/Pixel Streaming and High/Epic look unchanged. It runs on BeginPlay and after `SetQualityLevel`.
  - **Smaller package:**
    - `Config/DefaultDeviceProfiles.ini` caps the Windows profile's texture LOD groups at 2048. The cooker drops the bigger mips; the MetaHumans' maps are 8K. The WindowsEditor profile is set back to 16384 so the editor keeps full textures.
    - `bFinalUsesRDO=True` (Oodle rate-distortion texture encoding, cook only).
    - Kraken level 7 (`PackageCompressionLevel_TestShipping=7`).
    - `DirectoriesToNeverCook`: `/Game/MetaHumans/Kioko` (Kioko is also an editor-only actor in Main), plus engine plugin content nothing uses: `/HDRIBackdrop` (192 MB HDRI), `/NNEDenoiser`, `/VirtualScouting`, `/VirtualCamera`, `/OpenXR`. The cooker adds plugin content even with no referencers, so excluding it is the only way.
  - `AvatarClasses` holds soft class references (`TSoftClassPtr`), loaded in `SwitchAvatar`. The cooker still follows soft references, hence the never-cook entry for Kioko.
  - Turning on RDO made the editor and `-game` re-encode textures once (a few minutes, then cached in the DDC).
- **No network ports.** `bEnableLiveLinkForFaceTracking=False` (in `DefaultEngine.ini`, project-wide) stops the ARKit face plugin listening on UDP 11111 for the iPhone Live Link Face app; that raised a Windows Firewall prompt on launch. To use Live Link Face, e.g. for non-manual features (backlog #5), launch the editor with `-EnableLiveLinkFaceTracking` or set it back to True.
- **Packaging settings** (`DefaultGame.ini` ProjectPackagingSettings): Shipping, Main only, pak plus IoStore, compressed, prerequisites installer included. `DefaultEngine.ini` sets `GameDefaultMap=/Game/Main`. The window title is SignSaathi (`ProjectDisplayedTitle`).
- **Shipping has no console, no on-screen PrintString and no log.** For a build with logs and the `ISL.*` console, run BuildCookRun with `-clientconfig=Development`; the cook is shared, so `-skipcook` works after a Shipping cook.
- **What gets cooked:** what Main references, i.e. Vivian, every montage in `MontageMap` and their AnimSequences, and `ABP_ISL`, minus the never-cook folders. `ImportAnims` and the other unreferenced source anims stay out.

## Baseline numbers (to measure improvements against)

- **Pose accuracy vs ISLRTC reference** (MediaPipe landmarks, hands weighted 3×; scripts in `D:\SignSaathi\Code\Landmark Comparision`), across 47 signs of the test video:
  - Average derived accuracy 80.39%, MSE 0.686, DTW-MJE 0.338.
  - Weakest signs: `switch` 17.5%, `it` 27.6%, `that` 47.8%.
- **Interpreter review of 152 animations:** 46.7% correct, 11.8% partially correct, 41.5% incorrect.
- **Recognition quiz** (`D:\SignSaathi\PPT\quiz results.txt`): 38 of 73 correct, 9 similar, 26 wrong.
- **Latency on the 364-word test video:**
  - Thesis analysis: average incremental lag 0.15 s, average latency 4.73 s, maximum 10.33 s, end gap 1.37 s.
  - Later poster analysis: average cumulative start lag 31.66 s, maximum 53.81 s.
  - **Runtime queue, measured with `ISL.Srt` on 2026-10-28** (queue wait = how long a sign waits after the extension sends it):
    - Whole motions: average 33.0 s, max 70.6 s.
    - Trimmed with the `AM_lesson` fallback: average 2.77 s, max 10.9 s.
    - Trimmed, skipping unknown and frozen signs (209 signs): average 0.22 s, max 1.47 s.
- **Test-video vocabulary:** 364 words. 209 have a moving montage, 85 a frozen one, 70 none.

## Known issues and improvement backlog

1. **Frozen and missing signs dominate.** On the test video, 155 of 364 words sign `AM_lesson`, and those cause nearly all the remaining lag.
   - Repoint the 15 montages that have NewRetarget copies.
   - Re-import and retarget the 91 whose source has no tracks.
   - Decide between skipping and `AM_lesson` for the rest. A fingerspelling fallback needs a full alphabet; only `a`, `i`, `m`, `s` exist.
2. **Signing speed is still high:** the extension averages 2.47× with trimmed durations, because the subtitles are dense.
3. **`speed-calculator.js` reports `fits` as always true:** it compares the already-clamped speed to the max. `analyze-adjusted-latency.js` uses a 0.5 s blend while everything else uses 0.25 s.
4. **Vocabulary gaps:** 74 of 292 subtitle words are missing from ISLRTC (`D:\SignSaathi\Code\comparison_results*.txt`), and 41.5% of animations were judged incorrect. That figure likely includes the frozen montages.
5. **Non-manual features** (facial expressions, mouthing) aren't animated yet. The thesis and poster list this as future work, along with better gloss for complex grammar.
6. **The Pixel Streaming bridge lives in the engine install, not in git**, so an engine update or reinstall loses it. Move it into a project-owned frontend.
7. **Extension cleanup:**
   - `VIDEO_MAP` is hard-coded.
   - The popup's `avatarUrl`/`animationUrls` fields are unused.
   - `gloss-player.js`'s default trigger sends an unused `isl_animation_command` message type.
   - The content script runs on `<all_urls>`.
8. **Unverified:** live descriptor quoting through a real stream. The escaped-quote form parses in `ISL.Message`. If every sign falls back to `AM_lesson` live, check for leftover outer quotes in the descriptor.
9. **Old plugin version:** the project uses Pixel Streaming v1 (`UPixelStreamingInput`). v2's component isn't exported for C++.

## `D:\SignSaathi` map (separate git repo, origin github.com/PaulAndrew7/fyp; its working tree has diverged from its commits)

- `isl-extension/`: **its own git repo**, untracked by the `D:\SignSaathi` repo.
  - Chrome MV3 extension: `content.js`, `gloss-player.js`, `speed-calculator.js`, popup, `subs/`.
  - `pipeline_tools/`: node `srt-to-gloss.js` → `calculate-speeds.js` → `analyze-adjusted-latency.js`, run via `run_pipeline.ps1`.
  - `pipeline_tools/extra_tools/`: UE Python `populate_montage_map.py` and `export_durations.py`.
- `Code/`:
  - `FBX Files/`
  - ISLRTC lists: 15,461 filenames, 10,598 unique words.
  - Vocabulary-gap scripts.
  - `Landmark Comparision/`: evaluation scripts `process_landmarks.py`, `calculate_mse.py`, `calculate_dtw_mje.py`, plus human and avatar videos.
  - `GDrive_Downloader/`: ISLRTC Drive downloader.
  - `venv/`
- `Dataset/`:
  - `ISL Interpreter Videos/` (52, 4.1 GB), `Avatar Videos/` (182), `Videos/` (12).
  - `SRT Files/` and `CSV Files/` (24 each).
  - `Video Links.txt`: YouTube IDs of the 24 lessons.
- `Documents/`: thesis (Phase II), Phase I report, research paper (pdf/docx), patent application draft (Jan 2026), SSN Innovation Day 2026 poster.
- `PPT/`: demo videos, review decks, `vijay script/quiz-app` (React recognition quiz).
- `Images/`: report figures and architecture diagrams.
