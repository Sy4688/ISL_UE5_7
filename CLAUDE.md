# SignSaathi: complete handover for Claude (use this as your CLAUDE.md)

> **To the Claude reading this.** This file was written on 2026-12-01 by the Claude that has worked on this project since October 2026, on Paul's PC. Paul wants the project recreated **1:1** on your machine: the same project, the same scene, every fix, the same working rules. Your Claude Code also has an Unreal MCP server. Do this:
>
> 1. **Save this file as `CLAUDE.md` in the root of the Unreal project** (`<project>\CLAUDE.md`, next to `ISL_UE5_7.uproject`). The project copy already has an older `CLAUDE.md`; this file replaces it (it holds everything that one does, reorganised, plus the replication steps and the values read from Paul's scene on 2026-12-01). Keep the old one as `CLAUDE_paul_history.md` if you like; it is the long day-by-day log.
> 2. **Create memory files** for the four working rules in section 2 (memories don't travel between machines).
> 3. **Work through section 3 (Replicate and verify) with the user**, in order. Report what passed, what you fixed, and what is missing.
> 4. Ask the user's name and how they like to work, then update section 1.3.
>
> Paths in this file that start with `C:\Users\Admin\...`, `D:\SignSaathi`, `D:\UE_5.7` or `~/Downloads/SignSaathi` are **Paul's**. On your machine, use `Config/SignSaathiPaths.json` and the actual locations.

---

> **UE 5.9 migration status (branch `ue5-9-upgrade`, 2026-12-11).** Done: C++ module `ISL_UE5_7` compiles and links on 5.9 with no code changes (only the two `*.Target.cs` files moved to `BuildSettingsVersion.V8`); the editor opens the project; built-in Unreal MCP connects (see 3.1 item 7); EngineWire disabled. **Not verified yet:** the Python tools (`isl_signs`, `rokoko_take`, `sync_*`) and Movie Render Queue on 5.9, hand and elbow poses and the neutral idle stance, Rokoko and MetaHuman plugin versions, and the packaged demo (`Tools/PackageDemo.ps1` now defaults to the 5.9 path but has not been run). Notes below that say "5.7" describe how it worked on Paul's 5.7.4.

## Contents

1. What SignSaathi is, who you're working with
2. Working rules (non-negotiable)
3. Replicate and verify (setup checklist, then every item with Paul's exact values)
4. Every fix applied to Vivian and the animation
5. The pipelines (Rokoko full takes, word-by-word signing, demo videos)
6. The live runtime (C++, Chrome extension, Pixel Streaming)
7. Build, run, test
8. MCP and editor-Python gotchas
9. Where things stand, open items, next jobs
10. Baselines and backlog
11. Folder maps
- Appendix A: `verify_signsaathi.py` (paste into the MCP's Python tool)
- Appendix B: Pixel Streaming forwarder snippet

---

## 1. What SignSaathi is, who you're working with

### 1.1 The project

SignSaathi interprets YouTube English-grammar lessons into **Indian Sign Language (ISL)**. A MetaHuman avatar, **Vivian**, in this Unreal Engine 5.7 project signs each word of the lesson's ISL gloss. Two ways to show it:

- **Live:** Pixel Streaming streams the avatar into a Chrome extension (`isl-extension`) that sits beside the YouTube player and sends one sign command per word.
- **Baked (the polished path):** editor Python builds one animation per lesson on the lesson's clock, renders it with Movie Render Queue, and composes a side-by-side MP4 (lesson left, avatar right, captions).

It was **Paul Andrew S and Tarun R's final-year project at SSN College of Engineering** (guide: Dr. B. Prabavathy). The fullest written description is the Phase II thesis, `SignSaathi/Documents/12-51pm-Project_Thesis.pdf` (April 2026). The goal now is to keep improving it.

### 1.2 Two kinds of animation

| | Rokoko full take | Word-by-word (trainer dictionary clips) |
|---|---|---|
| Source | An interpreter signs a whole lesson in Rokoko suit + gloves + phone face capture | 300 short Rokoko clips of a trainer signing single words, letters a–z, digits |
| Skeleton exported | UE5 mannequin | Mixamo (`mixamorig:*`) |
| Tool | `Content/Python/rokoko_take.py` | `Content/Python/isl_signs.py` + `isl_schedule.py` |
| Output | `/Game/Rokoko/<Take>/LS_<Take>_Take` | `/Game/Signs/<Take>/LS_<Take>_Signs` |
| Done for | Video 7 | All 24 lessons (Video2 … Video25) |

**Take naming:** takes are named by **YouTube playlist index**, which is **dataset number + 1**. Dataset `06` = `Video7` = "Learn Subject Pronouns + Not" (`aN1dAHdHsLg`). Dataset `01` = `Video2` = "Learn English Consonants and Vowels" (`bobPMUfr_c0`).

### 1.3 Who you're working with

On 2026-12-01 Paul handed the project to a **new owner (she)**, who continues where he stopped. Everything below that says "the user" means Paul, unless she changes it.

**Owner: Saranya** (recorded 2026-12-03). Working style, in her words: "I'm not sure how to answer how I like to work. I want to do a good job, that's all." So: no stated preferences beyond that. Paul's preferences below still apply, and she has asked for careful, good-quality work. Check with her before anything hard to undo.

Paul's preferences still apply until she says otherwise:

- The user is **new to Unreal**. Pick the Unreal approach yourself, explain it in plain terms, and offer tips on what the engine can do. When changing C++, relate it to the Blueprint concepts (an `UPROPERTY` is a Blueprint variable, a `UFUNCTION(BlueprintCallable)` is a node, etc.).
- It's a research project with measured baselines (section 10). Describe improvements by which measured baseline they move.
- Make the project better over time, not just fix what's asked.
- **Ask before committing** to git.

---

## 2. Working rules (non-negotiable; make each a memory file)

1. **Hands first.** This is sign language: keep the hands where the mocap put them. **Hands and fingers must never be inside her body (neck included).** Minimise arm clipping too, but **never by moving the hands** (use the elbow swing). When reporting a fix: clipping per hand and per arm, and how far the wrists moved in signing frames; check two-handed signs keep their shape. (A hand hanging at rest carries no sign, so it may be re-posed.)
   - Paul, 2026-11-05: "the most important part is that the hands don't clip … it's okay if the arms clip but not the hands." 2026-11-14: "hand movements take utmost priority … minimalize clipping and make the hand clipping non existent. i want perfect results."
2. **Every video export is 1280×720 at 30 fps** (renders, ffmpeg encodes, screen captures). Don't offer 1080p or 60 fps unless asked. (Paul, 2026-11-14: "all video exports i want only in 720p30fps from now on.")
3. **Sign the gloss literally.**
   - Split contractions are signed as written: "it s" → I-T + S, "we re" → WE + R-E. (Paul: "it's teaching grammar, so it + s".) Recorded contraction signs (I'm, he's, she's, you're, they're) still win when they exist.
   - Never skip a specific word. With no sign, fingerspell it at any length ("subjective", "pronouns", "consonant").
   - Only general no-sign words may be skipped (`SKIP_WORDS`: and, or, the, that…). Lesson topics (a/an, is/am/are, pronouns) are **not** general.
   - At most **1.5×** speed. Falling behind the lesson is fine; it catches up in the pauses, and the avatar may finish after the lesson (its last frame holds).
   - A fingerspelled word of more than 3 letters is spelled in full twice per lesson, then by its first letter.
   - **Ask before any rule that drops, merges or speeds up words.**
4. **Big jobs: plan first, then execute.** Write the plan to a file, then execute it (Paul used a planning model plus an Opus xhigh subagent to save usage limits; ask the new owner whether she wants the same). Review at checkpoints.

Also: ask before committing; explain Unreal choices plainly.

---

## 3. Replicate and verify

### 3.0 What has to come over as files (text can't recreate these)

Recreating "1:1" depends on the **project copy**. Paul built it at `D:\SignSaathi_Transfer\` on 2026-12-01:

- `ISL_UE5_7/` (also zipped as `ISL_UE5_7.zip`, 9.5 GB): the Unreal project with `.git` (branch `demo-app`), rebuilt editor `Binaries`, all `Content`, `Config`, `Source`, `Plugins/EngineWire`, `Tools`, the Python tools, `Dataset/` (24 lesson videos, SRTs, `Video Links.txt`), and `Saved/Rokoko`, `Saved/Signs` (fix backups, plans). Left out: `Intermediate`, `DerivedDataCache`, 47 GB of rendered PNG frames, autosaves, Paul's MCP token.
- `SignSaathi/` (optional): the Chrome extension `isl-extension/`, thesis/papers, `PPT/`, `Code/` (older tools and evaluation scripts, minus its `venv`).
- `README - start here.md`.

These exist **only as binary assets or source files** and cannot be rebuilt from this document: MetaHuman Vivian (and Kioko), the 299 imported trainer clips and 255 montages, the Video 7 Rokoko take, the 24 baked lessons, the studio meshes, `ABP_ISL`, the widgets, the C++ (`Source/ISL_UE5_7`) and the Python tools (`Content/Python`, ~200 KB). **If the project copy is missing or incomplete, stop and tell the user what's missing** rather than improvising replacements. Everything that *can* be described (scene values, settings, rig choices, fix parameters, config) is in this section, so you can verify and repair it.

Also **not** transferred (gone from Paul's Downloads by 2026-12-01): the 300 trainer FBX clips (`trainer video.zip`), the rendered lesson videos, `Progress.pdf`. The imported clips are all in the project, so the FBXs are only needed to re-import; ask Paul if needed. Re-render videos with `isl_signs.render_many([...])`.

### 3.1 Machine setup checklist

1. **Unreal Engine 5.9.0** (this branch, `ue5-9-upgrade`; the `demo-app` branch stays on Paul's 5.7.4). Engine path here: `C:\Program Files\Epic Games\UE_5.9`.
2. **Visual Studio** with "Game development with C++" (2026 / MSVC 14.52 builds 5.9; UE warns it is newer than the preferred 14.50). The targets use `BuildSettingsVersion.V8` and `EngineIncludeOrderVersion.Unreal5_9`. The project is C++. `Binaries` were rebuilt on 2026-12-01, so it should open without compiling, but any C++ change needs VS.
3. **ffmpeg** (Paul's: `C:\ffmpeg\ffmpeg.exe`; on PATH also works).
4. **Plugins** in the `.uproject` from Fab: `BlueprintScreenshotTool`, `GraphPrinter`. Install them, or let Unreal disable them (the project doesn't use them).
5. **First launch** pip-installs numpy/scipy for the Python tools (PythonFoundationPackages); it needs internet. Shaders compile for a while.
6. **`Config/SignSaathiPaths.json`** (read by `Content/Python/signsaathi_paths.py`). Fix it first:
   ```json
   {
     "dataset": "Dataset",
     "ffmpeg": "C:/ffmpeg/ffmpeg.exe",
     "trainer_fbx_dir": "~/Downloads/SignSaathi/Source recordings/trainer video",
     "rokoko_fbx_dir": "~/Downloads",
     "output_dir": "~/Downloads/SignSaathi"
   }
   ```
   `dataset` is relative to the project (the transfer copy ships `Dataset/`); `~` is the user folder. Paul's own copy still says `D:/SignSaathi/Dataset`.
7. **MCP (UE 5.9: built in).** 5.9 ships Epic's own **Unreal MCP** plugin (`ModelContextProtocol`, experimental). **EngineWire is disabled** in this copy (`Plugins/EngineWire/EngineWire.uplugin.disabled`; it does not compile on 5.9) and is not needed.
   - Start it: **Edit -> Editor Preferences -> Model Context Protocol** -> **Start Server** (tick **Auto Start Server** to skip this), then **Generate Client Config**. That writes `.mcp.json` with `unreal-mcp` at `http://127.0.0.1:8000/mcp`. Run `claude` from the project root, approve the server, check `/mcp`.
   - The server exposes **4 top-level tools**: `list_toolsets`, `describe_toolsets`, `describe_tools` and `call_tool`. Real work goes through `call_tool` with a `toolset_name` (for example `UnrealEd.EditorActorSubsystem`, `UMGEditor.WidgetBlueprintEditorSubsystem`). Always `describe_tools` first: the old EngineWire names (`system_control.execute_python`, `control_editor.*`, `blueprint.edit_graph`, `animation_physics.*`) **do not exist** here.
   - Everything heavy in this project is plain editor Python (`import isl_signs`, `import rokoko_take`). Run it through a toolset that runs Python in the editor, or with `-ExecCmds="py <path>"`.
   - If Claude Code starts before the editor, the MCP fails to connect; `/mcp` reconnects once the editor is up. The connection also drops when the editor restarts.
8. **Pixel Streaming bridge** (only for the live extension path; not needed for animating or rendering). It lives in the **engine install**, so a fresh engine doesn't have it. With the editor closed:
   `powershell -File Tools/PixelStreamingPatch/Apply-ISLForwarder.ps1 -EngineDir "<UE_5.9 folder>"`, then rebuild the game target (`ISL_UE5_7`). Details in 6.4; the snippet is in Appendix B.
9. **`BP_ISLController1` → `TestSubtitleFile`** is an absolute path on Paul's PC (`D:/SignSaathi/isl-extension/subs/video7.srt`). Point it at your copy of `isl-extension/subs/video7.srt` (or a copy of `Dataset/SRT Files/06 - ….srt`), or `ISL.Srt` won't find it.
10. Open the level **Main**. Vivian stands in a dark slate studio.
11. Run **Appendix A** (`verify_signsaathi.py`) through the MCP's Python tool and go through its FAIL lines with the sections below.
12. Smoke tests:
    - Content Browser → `/Game/Signs/Video7/LS_Video7_Signs` → open, press Play in Sequencer: Vivian signs lesson 7 with its audio.
    - `/Game/Rokoko/Video7/LS_Video7_Take`: the full Rokoko take.
    - PIE (Play), backtick console: `ISL.Sign i am a teacher`, then `ISL.TestAnimations`.

### 3.2 Project settings (Config/*.ini), as in Paul's project

These are files in the copy; verify they're intact. If one is lost, restore these values.

**`DefaultEngine.ini`**
- `[/Script/EngineSettings.GameMapsSettings]` `EditorStartupMap=/Game/Main.Main`, `GameDefaultMap=/Game/Main.Main`.
- Renderer (selected): `r.DefaultFeature.AutoExposure=False`, `r.DefaultFeature.Bloom=False`, `r.DefaultFeature.MotionBlur=False`, `r.DynamicGlobalIlluminationMethod=1` (Lumen), `r.ReflectionMethod=1`, `r.RayTracing=True`, `r.Substrate=True`, `r.Shadow.Virtual.Enable=1`, `r.GenerateMeshDistanceFields=True`, `r.SkinCache.CompileShaders=True`, `r.GPUSkin.Support16BitBoneIndex=True`, `r.GPUSkin.UnlimitedBoneInfluences=True`, `SkeletalMesh.UseExperimentalChunking=1`, `r.PostProcessing.PropagateAlpha=1`.
- Windows RHI: `DefaultGraphicsRHI=DefaultGraphicsRHI_DX12`, `-D3D12TargetedShaderFormats=PCD3D_SM5`, `+D3D12TargetedShaderFormats=PCD3D_SM6`, `+D3D11TargetedShaderFormats=PCD3D_SM5` (DX11 SM5 fallback for weak GPUs; `-dx11` forces it).
- `[/Script/AppleARKit.AppleARKitSettings] bEnableLiveLinkForFaceTracking=False` (stops a UDP 11111 listener that raised a firewall prompt; launch with `-EnableLiveLinkFaceTracking` to use Live Link Face).
- `[/Script/Engine.TextureEncodingProjectSettings] bFinalUsesRDO=True` (Oodle RDO at cook).
- `[/Script/Engine.Engine] +ActiveGameNameRedirects` from `TP_ME_BlankBP` to `/Script/ISL_UE5_7` (the project started from the MetaHuman blank template).

**`Config/Windows/WindowsEngine.ini`**: `GameEngine=/Script/DisplayCluster.DisplayClusterGameEngine`, `UnrealEdEngine=/Script/DisplayClusterEditor.DisplayClusterEditorEngine`, `GameViewportClientClassName=/Script/DisplayCluster.DisplayClusterViewportClient` (template default; nDisplay must stay enabled).

**`DefaultGame.ini`**
- `ProjectName=SignSaathi`, `ProjectDisplayedTitle` "SignSaathi", `Description=Indian Sign Language avatar demo`, `bUseBorderlessWindow=True`.
- Packaging: `BuildConfiguration=PPBC_Shipping`, `bIncludePrerequisites=True`, `bUsePakFile=True`, `bUseIoStore=True`, `bCompressed=True`, `+MapsToCook=(FilePath="/Game/Main")`, `PackageCompressionLevel_TestShipping=7`, `+DirectoriesToAlwaysStageAsNonUFS=(Path="SignData")` (the runtime reads `Content/SignData/sign_index.json` as a loose file).
- `+DirectoriesToNeverCook`: `/Game/MetaHumans/Kioko`, `/HDRIBackdrop`, `/NNEDenoiser`, `/VirtualScouting`, `/VirtualCamera`, `/OpenXR`.

**`DefaultDeviceProfiles.ini`**: `[Windows DeviceProfile]` caps `TEXTUREGROUP_World/WorldNormalMap/WorldSpecular/Character/CharacterNormalMap/CharacterSpecular/Cinematic/Skybox` at `MaxLODSize=2048` (MetaHuman 8K maps ship at 2K). `[WindowsEditor DeviceProfile]` sets the same groups back to `16384` so the editor and PIE (and so Pixel Streaming) keep full textures.

**`DefaultInput.ini`**: Enhanced Input (`DefaultPlayerInputClass=/Script/EnhancedInput.EnhancedPlayerInput`).

### 3.3 The scene: level `/Game/Main` (values read from Paul's editor on 2026-12-01)

Unreal units are centimetres; rotation is pitch/yaw/roll in degrees. Vivian faces −X (towards the camera, yaw 90 on her actor because MetaHuman meshes face +Y).

**Actors in Main** (and nothing else: the template's sun, sky atmosphere, fog, grid floor and white plane were deleted on 2026-10-30):

| Label | Class | Location (X, Y, Z) | Rotation (P, Y, R) | Folder / notes |
|---|---|---|---|---|
| `BP_Vivian` | `/Game/MetaHumans/Vivian/BP_Vivian` | 180, −10, 0 | 0, 90, 0 | the avatar |
| `BP_Kioko` | `/Game/MetaHumans/Kioko/BP_Kioko` | 140, −290, 0 | 0, 100, 0 | **Is Editor Only Actor** = true (not packaged) |
| `BP_ISLController1` | `BP_ISLController` (C++ `AISLController`) | 160, 90, 0 | 0, 0, 0 | has a `PixelStreamingInput` component |
| `BP_MenuContainer` | `BP_MenuContainer` (C++ `AISLMenuContainer`) | 220, −10, 150 | 0, 0, 0; scale 0.4 | **Actor Hidden In Game** = true; `MenuWidget` yaw −180 scale 0.5; `WidgetInteraction` yaw −172 scale 2 |
| `PlayerStart` | PlayerStart | 70, −10, 132 | 0, 0, 0 | the runtime/PIE view (default pawn) |
| `Cyclorama` | StaticMeshActor | 560, −10, 0 | 0, 0, 0 | `Studio/Set`; mesh `/Game/Studio/Meshes/SM_StudioCyc`, material override `/Game/Studio/Materials/MI_StudioCyc` |
| `Key` | RectLight | 27.415, 118.034, 273.0 | −32.521, −40, 0 | `Studio/Lights` |
| `Fill` | RectLight | 13.511, −208.414, 180.66 | −7.187, 50, 0 | `Studio/Lights` |
| `Rim_L` | RectLight | 300, 140, 215 | −19.228, −128.66, 0 | `Studio/Lights` |
| `Rim_R` | RectLight | 300, −160, 215 | −19.228, 128.66, 0 | `Studio/Lights` |
| `Background_Pool` | SpotLight | 330, −10, 30 | 32.229, 0, 0 | `Studio/Lights` |
| `Studio_PostProcess` | PostProcessVolume | 180, −10, 100 | 0, 0, 0 | `Studio` |
| `StudioCam` | CineCameraActor | −130, −10, 150 | −2.77, 0, 0 | `Studio/Camera` |

**Lights** (all **Movable**, intensity in **candelas**, Use Temperature on, light colour white, attenuation radius 1500, diffuse 1, indirect 1, no light function or IES):

| Light | Intensity (cd) | Temp (K) | Shadows | Specular | Source size (W × H) | Barn door (angle / length) | Role |
|---|---|---|---|---|---|---|---|
| `Key` | 5300 | 5600 | on | 1.0 | 120 × 90 | 55° / 25 | softbox camera-left (her right) |
| `Fill` | 2600 | 5600 | **off** | 1.0 | 180 × 180 | 70° / 20 | camera-right |
| `Rim_L` | 6000 | 6200 | on | **0.25** | 30 × 120 | 40° / 15 | strip behind her |
| `Rim_R` | 6000 | 6200 | on | **0.25** | 30 × 120 | 40° / 15 | strip behind her |
| `Background_Pool` (spot) | 9000 | 7000 | off | 1.0 | radius 0 | outer cone 38°, inner 0° | pool of light on the wall |

**Cyclorama (studio backdrop):**
- `SM_StudioCyc`: made with GeometryScript (a swept profile): 24 m wide, 2.5 m cove radius, wall 380 cm behind her.
- `/Game/Studio/Materials/M_StudioSurface`: Default Lit, opaque, **two-sided**, parameters `Color` (default 0.04, 0.05, 0.065), `Roughness` (0.85), `Specular` (0.3).
- `/Game/Studio/Materials/MI_StudioCyc` (instance of it): `Color` = **(0.035, 0.045, 0.06)** dark slate, `Roughness` = 0.85.
- If the mesh were ever lost: a floor plane curving up into a back wall at X≈560, 24 m along Y, 2.5 m radius cove; any GeometryScript sweep (`unreal.DynamicMesh` methods in 5.7) or a modelled mesh is fine.

**`Studio_PostProcess`** (PostProcessVolume):
- **Infinite Extent (Unbound) = true**, priority 0, blend weight 1.
- Overridden settings (everything else is engine default):

  | Setting | Value | Why |
  |---|---|---|
  | Exposure → Metering Mode | Auto Exposure Histogram | |
  | Exposure → Min EV100 / Max EV100 | **7.9 / 7.9** | fixed exposure (min = max), so the face doesn't pump as hands pass |
  | Exposure → Exposure Compensation | 0 | |
  | Exposure → Apply Physical Camera Exposure | off | |
  | Bloom → Intensity | 0.15 | |
  | Lens → Vignette Intensity | 0.3 | |
  | Lens → Chromatic Aberration (Scene Fringe) | 0 | |
  | Film Grain Intensity | 0 | |
  | Motion Blur Amount | **0** | runtime/PIE view; the camera adds its own 0.25 for renders |

- Verified look (2026-10-30): PIE face luma ~149; with Lumen off ~143, so Low quality is still lit by the direct lights.

**`StudioCam`** (CineCameraActor; used by the Sequencer takes and Movie Render Queue, not by the runtime view):
- Filmback 16:9 Super 35: sensor **24.89 × 14.0 mm**; **focal length 35 mm**; **aperture f/16**; manual focus at **310.1 cm** (≈ her distance); Constrain Aspect Ratio on.
- Why f/16: shallow depth of field made the hair groom speckle.
- Camera post-process override: **Motion Blur Amount = 0.25** (a 90° shutter). Why: Movie Render Queue spreads temporal samples over the camera's shutter; with the studio's motion blur of 0 it logged "Too many temporal samples… Shutter Angle: 0" and fell back to 1/24 s timing.

**`BP_Vivian` instance overrides in Main** (the MetaHuman Blueprint itself is stock):
- `Body` (`/Game/MetaHumans/Vivian/Body/f_tal_nrw_body`): **Anim Class = `/Game/ABP_ISL`**, animation mode Animation Blueprint, Disable Post Process Blueprint = true. (The body mesh's own post-process ABP is `f_tal_nrw_animbp_Cinematic`.)
- `Face` (`Vivian_FaceMesh`): anim class `/Game/MetaHumans/Common/Face/Face_AnimBP`. It copies the ARKit curves from Body into `mh_arkit_mapping_pose`, so the face follows the body animation's curves with no extra setup.
- **`Fuzz` groom (`Peachfuzz_M_Thin`): Visible = false.** It sparkled under the rim lights.
- **`Face` → "Update Animation in Editor" should be ON.** Without it, after Sequencer restores state, the editor shows the face mesh's stale neck through the shirt (PIE is fine either way). Note: the 2026-12-01 property read of Paul's level returned `update_animation_in_editor = False` for every component, so either it's stored under another name or the override was lost. **Check it in the Details panel (Face component → Animation → Update Animation in Editor) and tick it.**
- Other grooms: `Hair_M_SideSweptFringe`, `Eyebrows_M_Messy`, `Eyelashes_S_Fine` visible; Mustache/Beard empty. Clothes: `Torso` = `f_tal_nrw_top_shirt_nrm_Cinematic`, `Legs` = `f_tal_nrw_btm_jeans_slm_Cinematic` (both follow Body via leader pose), `Feet` = `f_tal_nrw_shs_casualsneakers_Cinematic`. `fix_clipping` treats `Torso` + `Legs` as the body surface (`AVATAR_PARTS`).
- Read at the same time: Body Forced LOD Model 2, Face 4 (the MetaHuman LODSync component manages these; don't change them unless a render shows LOD popping).

**`BP_ISLController1` (placed instance) and its class defaults:**

| Property | Value |
|---|---|
| `MontageFolder` | `/Game/Signs/Montages` |
| `MontageMap` | 255 entries, key = montage name minus `AM_` (`a` → `AM_a`, `1000` → `AM_1000`, `im`, `theyre`…). Rebuild with the **Rebuild Montage Map** button. |
| `DefaultMontage` | **none** (unknown words are skipped) |
| `TestSubtitleFile` | `D:/SignSaathi/isl-extension/subs/video7.srt` → **fix to your path** |
| `TestSentences` | "hello everybody", "i m not a student", "she s not a teacher", "you re not a dancer", "they re my friend", "thank you" |
| `TestSentencePause` | 1.5 |
| `BlendTime` / `RestBlendTime` | 0.25 / 0.4 |
| `BlendMode` | Inertialization |
| `CatchUpPerQueuedSign` / `MaxPlayRate` / `MaxQueuedSigns` | 0.1 / 3.0 / 0 |
| `bTrimSigns` | true |
| `DemoMenuClass` | `/Game/WBP_DemoMenu` |
| `bShowDemoMenuInEditor` / `bSetupMenuOnBeginPlay` | false / false |
| `FillLightIntensity` | 1.0 |
| `AvatarClasses` | Vivian → `BP_Vivian`, Kioko → `BP_Kioko` (soft refs) |
| `SignKeys` | 4 keys (1–4) → signs; `AvatarKeys` M/N → Kioko/Vivian |

**`/Game/ABP_ISL`** (Anim Blueprint, parent C++ `UISLAnimInstance`, skeleton `metahuman_base_skel`). AnimGraph:
`Sequence Evaluator` (Sequence **`/Game/Signs/A_ISL_Rest`**, **Explicit Time 0**, exposed pin default set to 0) → `Slot 'DefaultSlot'` → **`Inertialization`** → Output Pose.
The Inertialization node is required: montage inertial blends do nothing without it. To rebuild it through the 5.9 MCP, `list_toolsets` for the Anim Blueprint / Blueprint toolsets and `describe_tools` first (the EngineWire tool names that older notes used no longer exist). Set the `ExplicitTime` pin default as a pin default, not only as a node property.

### 3.4 Rigs and retargeters

| Asset | What | Key settings |
|---|---|---|
| `/Game/Rokoko/Rig/IK_Vivian` | shared **target** IK rig for Vivian (`f_tal_nrw_body`) | auto-generated, 28 chains matching Rokoko's (fingers included) |
| `/Game/Rokoko/<Take>/Rig/IK_Rokoko_<Take>`, `RTG_<Take>_to_Vivian` | per-take source rig and retargeter (made by `rokoko_take.make_retargeter`) | default ops; target auto-aligned to Rokoko's T-pose |
| `/Game/Signs/Rig/IK_Trainer`, `RTG_Trainer_to_Vivian` | trainer (Mixamo) → Vivian, for word clips (made by `isl_signs.retargeter()`) | **FK only**: ops "Retarget IK Goals" and "Run IK Rig" **disabled** (`isl_signs.fk_only`); chains auto-mapped EXACT; **source retarget pose = frame 0 of `A_Hello_Src`** for the upper body (`source_pose_from_data`), target re-aligned |

Why FK only: Rokoko's Mixamo export has a `Reference` bone standing at the actor's spot in the capture volume (−112, −140 cm). The IK goals were relative to it and pulled her hands ~20 cm and feet ~30 cm behind her, and turned the arms 30°. With FK every arm/forearm direction matches the source within ~3°.
Why the data source pose: Rokoko's mesh is a generic actor whose bind pose differs from the recorded skeleton; retargeting against it bent the spine back ~30° and put hands 18 cm behind her at rest.

### 3.5 Expected asset inventory (Paul's project, 2026-12-01)

| Folder | Contents |
|---|---|
| `/Game` | `Main` (World), `ABP_ISL`, `BP_ISLController`, `BP_MenuContainer`, `WBP_DemoMenu`, `WBP_ControlMenu`, `EUW_FillMontageMap` (obsolete, can be deleted) |
| `/Game/MetaHumans/Vivian`, `/Kioko`, `/Common` | MetaHuman assets (Vivian's Blueprint, meshes, grooms, Face_AnimBP, ControlRigs) |
| `/Game/Studio` | `Meshes/SM_StudioCyc`, `Materials/M_StudioSurface`, `Materials/MI_StudioCyc` |
| `/Game/Rokoko/Rig` | `IK_Vivian` |
| `/Game/Rokoko/Video7` | `A_Video7_Part1`, `A_Video7_Part2`, `LS_Video7_Take`, `Source/` (`SK_Rokoko_Video7` + skeleton, raw `A_Video7_PartN_Rokoko`), `Rig/` (`IK_Rokoko_Video7`, `RTG_Video7_to_Vivian`), `Lesson/SW_Video7_Lesson`, `Raw/` (`A_Video7_Part1_Raw`, `_Part2_Raw`, `LS_Video7_Take_Raw`) |
| `/Game/Signs` | `A_ISL_Rest` (one-frame rest pose) |
| `/Game/Signs/Source` | 299 AnimSequences `A_<Name>_Src` + `SK_Trainer` + skeleton |
| `/Game/Signs/Clips` | 299 AnimSequences `A_<Name>` (retargeted to Vivian) |
| `/Game/Signs/Montages` | 255 AnimMontages `AM_<key>` |
| `/Game/Signs/Rig` | `IK_Trainer`, `RTG_Trainer_to_Vivian` |
| `/Game/Signs/Video2` … `/Video25` | each: `A_<Take>_Signs`, `LS_<Take>_Signs`, `Lesson/SW_<Take>_Lesson` |

Outside `Content`: `Content/SignData/sign_index.json` (sign marks), `Saved/Signs/<Take>_plan.json` (24 plans), `Saved/Signs/arms_before_contacts/*.npz`, `Saved/Signs/coverage_report.md`, `Saved/Rokoko/Video7/*_arms_before_fix.npz` and backups. `Content/Signs` is ~11 GB.

**Deleted on purpose (2026-11-27, Paul's request):** `/Game/Anims`, `/Game/ImportAnims`, `/Game/Montages`, `/Game/NewRetarget`, `/Game/OldRetarget`, `/Game/Retarget` (1,020 old DeepMotion assets). If they appear in the copy, the deletion didn't carry over: ask before deleting. Git history (commit `daeb55c` and before) still has them.

---

## 4. Every fix applied to Vivian and the animation

All are baked into the assets in the copy **and** applied automatically to new animation by the scripts. **Each fix restarts from saved originals**, so re-running gives the same result (checked bit-identical): `Saved/Rokoko/<Take>/*_arms_before_fix.npz` (Rokoko takes) and `Saved/Signs/arms_before_contacts/<name>.npz` (word clips). New takes create their own. All were tuned on Video 7's interpreter: check a new take against rule 1.

### 4.1 Why the arms clip at all (proportions)

| | Vivian (`f_tal_nrw_body`) | Rokoko actor (`SK_Rokoko_Video7`) |
|---|---|---|
| Shoulders (upperarm L–R) | 28.1 cm | 38.4 cm |
| Upper arm | 23.8 cm | 27.8 cm |
| Forearm | 23.0 cm | 27.3 cm |
| Arm length / shoulder width | **1.67** | **1.43** |

The retarget copies joint angles, so arms that hung beside or crossed in front of the wider actor end up inside her. UE 5.7's IK Retargeter has no self-collision op. (The trainer's shoulders are 38 cm vs Vivian's 29 cm in the clip pipeline's measure.)

### 4.2 Root fix — `rokoko_take.fix_root(anim)` (run by `run()`)

The root track held her spot in the capture volume (~1.3 m off centre) and she faced ~−68°. Root translation is zeroed and the yaw set so the median facing points at the camera. Re-running a retarget by hand undoes it; `fix_root` redoes it and is safe to repeat.

### 4.3 Face — `rokoko_take.fix_face(anim)` (takes), `face_curves(c)` (word bakes)

The interpreter's face capture (Rokoko's Android app) had eyes looking down all take (`eyeLookDown` median 0.56: "half-closed eyes"), blinks that never closed (p95 0.42), a raised worried brow (`browInnerUp` 0.38) and little mouthing (`jawOpen` p95 0.08). Part 2's curves are steppy (held values in dropouts).

- Each eye's gaze is recentred (median → camera).
- Blink rest maps to open and the median blink peak (~0.48) to closed.
- Squint rest removed.
- Brows rest at their 30th percentile (`BROW_REST` 30) with `BROW_GAIN` 1.5; the inner brow dropping below rest drives `browDown`.
- `jawOpen` × `JAW_GAIN` 2.
- Smoothing (Gaussian σ in frames): gaze `GAZE_SMOOTH` 2, brows `BROW_SMOOTH` 3, jaw `JAW_SMOOTH` 2; blinks not smoothed.
- Always reads `Source/…_Rokoko`, so re-running is safe.
- Verified: `eyeLookDown` median 0.56 → 0, blink p95 0.42 → 0.92, `browInnerUp` rest 0.38 → 0.13.
- Word bakes: the trainer's phone capture also looks down: gaze down 0.45–0.48 recentred, blinks closed, brow rest 0.58 → 0, jaw ×2.

### 4.4 Clipping — `rokoko_take.fix_clipping(anim)` (takes), `isl_signs.fix_baked_clipping(anim)` (word bakes)

Three passes against a **1 cm signed distance field** of her body in the bind pose (`_Body`): the shirt and jeans (`Torso`, `Legs`) plus **her neck's skin** (`_neck_skin`: the Face mesh without the head, each vertex carried on its own bone because the Face's bind pose sits 5–8 cm lower than the body's; counts as surface wherever the shirt doesn't cover it, `CLIP_SKIN_DEPTH` 0.75 cm). Cached as `rt._body_cache`; clear it after changing `_Body`.

1. **Rest pass** (`_hanging`, `_rest_weight`, `_rest_pass`): an arm hanging within 22° of straight down (30° to leave, ≥ 1 s; `CLIP_HANG` (22, 30), `CLIP_HANG_MIN` 1.0) blends (`CLIP_REST_EASE` 0.5 s) to ABP_ISL's rest pose (`CLIP_REST_POSE` = `/Game/Signs/A_ISL_Rest` at 0 s), swung out until it clears her by 1 cm (`CLIP_REST_CLEAR`, swing ≤ 20° out / 10° back).
2. **Hand pass** (`_fix_hands`): elsewhere, the smallest wrist push that clears hand and finger points (80 palm/back + 140 finger points per hand, `CLIP_TEST_POINTS`). Hand rotation and fingers untouched. Wrists closer than 12 cm share one push (`CLIP_COUPLE` (12, 16)), so two-handed signs keep their shape.
   - Pushes grow and fade no faster than `CLIP_PUSH_SPEED` 30 cm/s, held `CLIP_HOLD` 0.1 s, eased with Gaussian `CLIP_EASE` 0.1 s; at most `CLIP_PUSH_MAX` 2× the depth (+ `CLIP_MARGIN` 0.25 cm). `CLIP_VERTICAL` 0.35, `CLIP_SLACK` 6 cm, `CLIP_ITERATIONS` 8, `CLIP_SWEEPS` 6.
   - **Throat zone** (`CLIP_THROAT` (22, 14)): in front of her chest and throat and in her neck (from 22 cm below `neck_01`, fully from 14 cm; within 60–75° of straight ahead of a point 6 cm behind `neck_01`; within 9–12 cm of her midline), a push goes **straight out** from the spine and neck, all of a hand's points sharing one direction. This keeps throat signs at their height (before it, crossed hands at 199 s were lifted 8 cm to her chin, and a first neck model sent hands 10–17 cm down her chest).
3. **Elbow pass** (`_elbow_pass`, `_swing`): the elbow swings around the shoulder–wrist line (`CLIP_SWING` −30° … +75°, step 5°, planned at 20 Hz for all frames at once, smoothed 0.08 s; cost `CLIP_SWING_COST` 0.002/deg², `CLIP_SWING_TURN` 0.02) to take the sleeves out of the torso. **It cannot move a hand.**

**Video 7 results** (validation points not used by the solver; neck included):

| | Hand >1 cm: before → after | Forearm >1 cm | Upper arm (elbow half) >1 cm |
|---|---|---|---|
| Part 1 left | 46.9% (10.8 cm) → **0%** | 96.4% → 4.1% (deepest 6.8 cm, 172.5 s) | 92.0% → 4.2% (7.1 cm, 172.5 s) |
| Part 1 right | 10.8% (10.3 cm) → **0%** | 51.8% → 0.4% | 78.2% → 1.4% |
| Part 2 left | 41.2% (9.4 cm) → **0%** | 92.2% → 2.5% | 81.2% → 10.7% (2.6 cm) |
| Part 2 right | 20.3% (9.8 cm) → **0%** | 12.9% → 0% | 39.8% → 3.4% (2.8 cm) |

Hand into head: 0. Wrist speed added in signing frames ≤ 41 cm/s. Excess wrist movement beyond what clearing needs: p95 1.3–2.1 cm. Elbow swing p95 15–55°.
Known residuals (judged acceptable): 172.5 s (left arm leaving rest past her hip, 7 cm), 242.9 s (upper arm pressed into her side, 5 cm), 294.6 s right arm stiff as the take ends, 140 s right elbow lifted to shoulder height (Paul to judge). **Paul still saw "a lot of clipping" in the fixed Video 7 render; ask where (times) and compare with the raw version.**

Word-bake results (Video 7): hands >1 cm inside 2.1% / 2.8% → **0%**; sleeves 97% / 72% → 7.0% / 8.8% (deepest 4.2 cm); right-wrist drift in signing frames p95 3.2 cm.

**Raw comparison version:** `/Game/Rokoko/Video7/Raw/` (`A_Video7_Part1_Raw`, `_Part2_Raw`, `LS_Video7_Take_Raw`, made by `Saved/Temp/make_raw.py`): arms from the npz originals, Rokoko's face curves, only `fix_root` kept.

### 4.5 Two-handed contacts — `isl_signs.fix_hand_contacts(anim)` (word clips)

FK copies joint angles; with the trainer's wider shoulders, two-handed letters missed their contacts by 5–11 cm or passed through each other (B, D, M, P, T, X). Wherever the trainer's wrists are close (`CONTACT_NEAR` 22–38 cm, scaled), the right hand's translation relative to the left is fitted to the trainer's hand-point pairs (wrist, thumb/index/middle/pinky tips; weight `exp(-d / CONTACT_FOCUS 4 cm)`; scaled by `hand_ratio()` 0.875), split half per wrist, solved with two-bone IK (`rt._ik`). Hand rotations and fingers untouched. Smoothed `CONTACT_SMOOTH` 1.5 frames. Run on all 299 clips (`retarget_clips` / `import_clips` call it).
Result: contact error p95 median 9.8 → 2.6 cm over 129 two-handed clips; D index–index 10.2 → 1.9 cm (trainer 1.1), P 15.9 → 6.2 (5.1), M 19.3 → 7.4 (7.8). I, O, U, C, V, Z are one-handed in the trainer's own recordings (not a bug). Diagnostic: `Saved/Temp/letters_diag.py`.

### 4.6 Posture and rest pose — `/Game/Signs/A_ISL_Rest`

One-frame rest pose used by ABP_ISL and `CLIP_REST_POSE`. Started as a bake of the old DeepMotion rest (`/Game/OldRetarget/greedy_Anim` at 3.16 s, now deleted), then `make_rest_upright()` gave it **Vivian's bind pose for root, pelvis, legs, spine, neck and head**, keeping greedy's hanging arms (palms to thighs). Before, she stood ~15 cm low and hunched with bent knees. Now pelvis 92 cm, head 151 cm.

### 4.7 Word-clip calibration — `isl_signs.fix_clip_root(anim)`

Each trainer clip is calibrated to the rest pose:
- Pelvis and legs stand in `A_ISL_Rest` throughout (hips came out 6 cm low with bent knees; Vivian's legs are longer).
- Spine, neck and head get one constant correction each, so the trainer's still moment (`CALIBRATE` 0.15–0.45 s after the T-pose) matches the rest pose (~23° at `spine_01` after the upright rest).
- Root yaw: the median shoulder line faces the camera. Arms untouched.
- The bake keeps only `HEAD_KEEP` 0.4 of neck/head motion relative to rest (the trainer looks down at her hands in dictionary recordings).

### 4.8 Scene/rendering fixes (in 3.3): Fuzz hidden, Face update-in-editor on, StudioCam f/16 and motion blur 0.25, studio dark slate with direct Fill light.

---

## 5. The pipelines

Unreal puts `Content/Python` on the path at startup. Run from the MCP's Python tool (`import rokoko_take` …) or the editor console (`py rokoko_take.py …`). **Main must be the open level.**

### 5.1 Rokoko full take — `rokoko_take.py`

```python
import rokoko_take
rokoko_take.run('Video2', lesson='bobPMUfr_c0')     # console: py rokoko_take.py Video2 --lesson bobPMUfr_c0
rokoko_take.render('Video2')                          # -> Saved/MovieRenders/Video2/Video2.mp4, 720p30 + lesson audio
```

- **Input:** `<Take>_ue5.fbx`, `<Take>_PART2_ue5.fbx`, `_PART3_`… in `rokoko_fbx_dir`. Export from Rokoko Studio: **UE5-mannequin skeleton, 60 fps, body + fingers + the 52 ARKit face curves**. (`rokoko_take` is built and tested on UE5-mannequin exports only.) Explicit paths, `--dir`, `--blend`, `--replace` also work; without `--replace` it refuses to touch an existing take.
- **`run()` does, in one go:** `import_parts` (legacy FBX importer) → `make_retargeter` (per-take rig + RTG) → `retarget` → `fix_root` → `fix_face` → `fix_clipping` → lesson audio import (`load_lesson`, via ffmpeg, as `/Game/Rokoko/<Take>/Lesson/SW_<Take>_Lesson`) → `auto_sync` → `build_sequence` → saves and opens `LS_<Take>_Take` in Sequencer. Minutes; `fix_clipping` is the long part.
- **Lesson sync** (estimates; check by ear): part 1 placed where arm + mouth activity best correlates with the speech envelope (10 Hz); later parts by matching their opening against the previous part's arm speed if distinct (r ≥ 0.3, 0.1 clear of the next), else by speech within 90 s before the previous part's end. The switch happens in the first half of the overlap, where poses are closest, with a 0.5 s crossfade (`BLEND`). In Sequencer, both parts are on one Body row so the overlap is an automatic crossfade; drag/trim sections to adjust.
- Video 7 result: part 1 starts at −2.9 s, part 2 at 243.9 s (may be ~4 s off), switch 247.3 s, take ends 295.55 s on a 316.75 s timeline. Paul accepted it.
- **`render(take, start_s, end_s, out_dir, temporal_samples=8, mp4=True, resolution=(1280,720), fps=30, sequence=None, name=None)`**: Movie Render Queue (PIE executor), PNG frames then a background ffmpeg encode with the lesson audio, in `Saved/MovieRenders/<take>/`. Stopping Play during a render cancels it.
- Assets: `/Game/Rokoko/<Take>/Source` (mesh + raw `A_<Take>_PartN_Rokoko`), `/Rig`, `/A_<Take>_PartN` (retargeted to `metahuman_base_skel`), `LS_<Take>_Take` (60 fps, lesson audio, one marker per subtitle line, camera cut to StudioCam, sections restore state).
- `IKRetargetBatchOperation.duplicate_and_retarget` logs "ACL compressed curve data is missing or corrupted" for temp copies in `/Game`: harmless.
- **Don't delete an LS asset Sequencer has had open** (ForceDeleteObject … potentially corrupt). The pipeline empties and refills (`_empty_sequence`).
- Capture tips: have the interpreter look at a screen at camera height; calibrate the neutral face in the face app; if a take stops, restart a little before the stop (the pipeline syncs and crossfades parts).

### 5.2 Word-by-word signing — `isl_signs.py` (editor) + `isl_schedule.py` (plain Python)

Source: 300 Rokoko exports of a trainer, **Mixamo skeleton**, fingers + 52 ARKit curves, 60 fps. Each clip: 1 T-pose frame, ~1 s still, lift, the sign, a 1–3 s hold, hands down, T-pose frame. 257 word keys plus variants (`After_v1..4`, `Cat_1_redo`, `Shoe_redo`), letters a–z, digits 0–10/100/1000. `Video7_mixamo` is skipped. `Baby` (unsuffixed) and `Clip_v1` were recorded walking/turned and aren't used.

1. **Import + retarget:** `import_clips(list_fbx())` → `/Game/Signs/Source/A_<Name>_Src` (first clip brings `SK_Trainer`) → retarget with `RTG_Trainer_to_Vivian` (FK only) → `/Game/Signs/Clips/A_<Name>` → `fix_clip_root` → `fix_hand_contacts`. `retarget_clips(items)` redoes only the retarget. ~2.5 s import + ~4 s retarget/calibrate per clip.
2. **Analyse:** `analyse_all()` → `Content/SignData/sign_index.json`. Per key: `use` (variant signed; edit to choose another) and per clip marks in seconds:
   - `m0` hands leave rest (`LEAVE_REST` 5 cm); `s0` reach signing space (`SIGN_SPACE` 0.6 of max wrist distance); `c0..c1` the sign itself, `c1` = 0.3 s (`HOLD_KEEP`) into the final hold (wrists and fingertips all < `STILL` 12 cm/s for ≥ 0.2 s); `d0` hold ends; `m1` back at rest. Without a hold (130 of 299 clips) the sign ends at the last speed minimum under half the drop's peak.
   - Letters with no movement show `LETTER_KEEP` 0.45 s. T-pose frames: a wrist ≥ `TPOSE_SIDE` 45 cm sideways.
   - Variant choice (`_default_variant`, `analyse_all(reset_use=True)`): re-recordings, then plain, then numbered, then copies; clips under `MIN_CLIP` 2.5 s are passed over (cut off mid-sign). Video 7 uses `Talk_1_redo`, `Cat_1_redo`, `About_1`.
   - Median word core 1.33 s.
3. **Montages** (live path): `make_montages()` → `/Game/Signs/Montages/AM_<key>` (255). Then BP_ISLController → **Rebuild Montage Map** (CDO and placed instance) and **Export Sign Durations**.
4. **Plan** (`isl_schedule.plan`, `segments`), the gloss = the **last line** of each SRT block (timestamp, English, ISL gloss):
   - Longest match: contractions as split in the gloss ("i m", "they re", "she s"), number words → digits, `NUMBER_DIGITS` ("twenty six" → 2 6), plural → singular, `ALIASES`, negative contractions → NOT ("don t", "isn t").
   - Contraction tails (`TAILS`: s, re, m, ve, ll, t, d) are signed (fingerspelled) as written.
   - Words with no sign are fingerspelled (`FINGERSPELL_MAX` 99), each letter shows `LETTER_SHOW` 0.25 s, `LETTER_BLEND` 0.18 s; > `SHORT_WORD` 3 letters: full `FULL_SPELLINGS` 2 times per lesson, then first letter (`_abbreviate`, plural counts as singular).
   - `SKIP_WORDS` only general function words. `DROP = False`.
   - Rate per block in [`RATE_MIN` 1.0, `RATE_MAX` 1.5], changing ≤ `RATE_EASE` 0.15 between blocks; first core `LAG` 0.25 s after the subtitle; `BLEND` 0.30 s crossfades; `GAP_MIN` 0.06; `TRAVEL` 0.12–0.45 s; gaps > `REST_GAP` 1.6 s send hands to rest (`REST_BLEND` 0.35); holds skipped with `JUMP` 0.08 s crossfades; clip-time limits per play (`lo`/`hi`) so hands never sag between signs.
   - Lesson timing is kept: the avatar lags (Video 3: 30 s mean, 63 s max) and may finish after the lesson.
5. **Bake:** `bake(segments, …)` → `/Game/Signs/<Take>/A_<Take>_Signs`, one AnimSequence at 60 fps on the lesson clock: quintic-ease crossfades, per-bone local nlerp, face curves blended then `face_curves`, then `fix_baked_clipping`. ~3 min bake + 5 min clipping + ~25 min render.
6. **Sequence:** `build_sign_sequence` → `LS_<Take>_Signs` (Body plays the bake from 0, lesson audio `SW_<Take>_Lesson`, a marker per gloss line, StudioCam).
7. One call: `isl_signs.sign_lesson('VideoN', '<youtube id>')`. All lessons: `isl_signs.lessons()`, `sign_all()` (resumable; skips lessons whose plan JSON is newer than planner and index), `render_many(takes, temporal_samples=2)`.
8. **Memory:** each bake keeps ~3–4 GB in the editor even after GC; batch at most 3 lessons per editor session (Paul's driver `Saved/Temp/run_signs_all.ps1` relaunched the editor between sessions).

### 5.3 Demo videos — `isl_demo_video.py` (plain Python, outside the editor)

`python Content/Python/isl_demo_video.py Video7` (or `all Video2 Video3`; a bare `all` composes every finished render, including stale ones). Side-by-side **1280×720 at 30 fps**: lesson on the left (`LESSON_W` 840 px), avatar column on the right (centre crop, `AVATAR_ZOOM` 1.25), captions (English line, ISL gloss with the current word in amber, current sign under the avatar, fingerspelling shown as H-E). Inputs: `Saved/Signs/<Take>_plan.json` and the render. `encode` fills dropped MRQ frames itself (MRQ once dropped frame 5968 and ffmpeg's image2 stops at a gap); `compose` holds the lesson's last frame (`tpad`) and pads audio (`apad`) when the avatar finishes late. Output goes to `output_dir` as `Video <n> - <title>/Video<n> word signs - side by side (720p30).mp4` and `... - avatar only with audio (720p30).mp4`.

---

## 6. The live runtime

### 6.1 C++ (`Source/ISL_UE5_7/`); Blueprints are empty shells holding layout and asset references

| C++ class | Blueprint | Role |
|---|---|---|
| `AISLController` | `BP_ISLController` (placed) | Pixel Streaming JSON → sign queue (`QueueSign`; `PlaySign` interrupts); `MontageMap`; `DefaultMontage`; sign timing cache; `ExportSignDurations`; `PlaySubtitleFile` (extension simulator); `SwitchAvatar`; debug keys 1–4, M/N; demo menu; quality levels + first-run benchmark; `UpdateFillLight` |
| `ISLSignTiming` | — | samples `hand_l`/`hand_r` over a montage's AnimSequence (**never** evaluate a montage directly: `AnimPoseExtensions` on a montage crashes the editor); skips T-pose frames; finds MotionStart/SignStart/SignEnd/MotionEnd. `GetSignTiming` prefers `sign_index.json` marks (c0/c1) when the clip is listed |
| `ISLSubtitles` | — | C++ port of the extension's `parseSRT` and `speed-calculator.js`; signs the **last line** of each block; joins contractions when that sign exists (`ToSignNames`). Keep in step with the JS |
| `ISLConsoleCommands.cpp` | — | `ISL.*` console commands |
| `UISLControlMenuWidget` | `WBP_ControlMenu` | buttons `Button_1..4`, `Button_Vivian`, `Button_Kioko` |
| `UISLDemoMenuWidget` | `WBP_DemoMenu` | `Button_Play`, `Button_Stop`, optional `Button_Exit`, `Button_Quality`/`Text_Quality`, `Text_Sign`, `Text_Sentence` |
| `AISLMenuContainer` | `BP_MenuContainer` | world-space menu; LMB → WidgetInteraction |
| `UISLAnimInstance` | `ABP_ISL` | empty native base |

**Message protocol:** `{"animation":"<sign>","speed":<rate>}` queues; `{"action":"stop"}` empties the queue. The descriptor arrives with escaped quotes; the controller strips backslashes. Lookup ignores case; unknown → `DefaultMontage` or skipped (it's none now). Speed ≤ 0 → 1.

**Sign queue and blending:** back to back. From rest a sign starts at MotionStart, blending in over `RestBlendTime` 0.4 s; a following sign starts at SignStart (skips the lift) and takes over `BlendTime` 0.25 s before the current one's SignEnd with inertialization. Auto blend-out off; when the queue empties the last sign finishes its drop and holds. Each waiting sign speeds the starting one by `CatchUpPerQueuedSign` 0.1, capped at `MaxPlayRate` 3. (The old `Montage_Play(bStopAllMontages=false)` stacked signs: the "hand waving" bug.) The live queue has no fingerspelling, lookahead or dropping; the baked path is the polished one.

**Quality / low-end:** `SetQualityLevel` (Low/Medium/High/Epic, saved in GameUserSettings); first-run `RunHardwareBenchmark` when `GetLastGPUBenchmarkResult() < 0`. Engine Low turns Lumen off, 50% resolution, `r.SkeletalMeshLODBias=2` (hair → cards). When Lumen is off, `UpdateFillLight` spawns a movable SkyLight (`SLS_CapturedScene` from the pawn, `SkyDistanceThreshold` 1, lower hemisphere not black, `FillLightIntensity`), hidden when Lumen runs.

### 6.2 Chrome extension (`SignSaathi/isl-extension`, its own git repo)

`content.js` maps YouTube IDs to `subs/<file>.srt` (`VIDEO_MAP`: `M9PjXi32y8I` → `video1.srt`, `aN1dAHdHsLg` → `video7.srt`), parses SRT (last line = gloss, `joinContractions`), computes speeds (`speed-calculator.js`: per block, speed = (Σ durations − (n−1)·0.25) / available time, clamped [1, 3]) from `animation_durations.json` (written by **Export Sign Durations**; currently **stale** after the re-analysis), schedules with `setTimeout` (`gloss-player.js`) and `postMessage`s `{type:'ue_command', command:{animation, speed}}` into the Pixel Streaming iframe, plus `{action:'stop'}` on pause/seek. The gloss model (transcript → spaCy → T5) is **scrapped** (Paul's decision); don't propose NLP/model work.

### 6.3 Pixel Streaming (v1 plugin, `UPixelStreamingInput`)

PIE + the local signalling server; remote viewers via a Cloudflare tunnel with TURN. Path: extension → iframe `postMessage` → forwarder in `player.js` → `pixelStreaming.emitUIInteraction(command)` → `UPixelStreamingInput::OnInputEvent` → `AISLController::OnMessageReceived` → queue. Not yet tested live with the 2026-11-27 C++ changes.

### 6.4 The forwarder patch (lives in the engine, not the project)

A page can't call into an iframe's JavaScript, and Epic's stock player ignores window messages, so a 9-line listener is appended to the end of Epic's minified bundle `<Engine>\Engine\Plugins\Media\PixelStreaming\Resources\WebServers\SignallingWebServer\www\player.js` (and the same in the `PixelStreaming2` copy). Project copy: `Tools/PixelStreamingPatch/isl_forwarder.js` + `Apply-ISLForwarder.ps1` (appends to both, keeps `player.js.bak`, skips already-patched files). Redo after any engine install, update or Verify; then rebuild the game target (it copies the web servers into `Samples/PixelStreaming`, gitignored). It accepts messages from any origin: fine locally; check `event.origin` before exposing a stream publicly. Snippet in Appendix B.

### 6.5 Demo app (packaged)

`Tools\PackageDemo.ps1` (editor closed; `-SkipCook` after a config-only change, `-Zip` for `Packaged\SignSaathi-Windows.zip`): Shipping BuildCookRun into `Packaged/Windows/`, renames the exe to `SignSaathi.exe`, adds `SignSaathi (DirectX 11).bat` and `README.txt`. Result 0.62 GB (zip 453 MB). Opens Main fullscreen with `WBP_DemoMenu` (Play demo / Stop / Quality / Exit; Alt+Enter fullscreen; `-windowed -ResX=1280 -ResY=720`). Shipping has no console or log (use `-clientconfig=Development` for `ISL.*`). No network ports in Shipping.

---

## 7. Build, run, test

- **Build editor** (editor closed; Live Coding blocks UBT): `& "<UE>\Engine\Build\BatchFiles\Build.bat" ISL_UE5_7Editor Win64 Development "-Project=<project>\ISL_UE5_7.uproject" -WaitMutex`. Before closing: check unsaved packages. Relaunch `UnrealEditor.exe "<uproject>"`, wait for `Total Editor Startup Time` in `Saved\Logs\ISL_UE5_7.log`.
- `.cpp`-only changes: `LiveCoding.Compile` with PIE stopped. `UPROPERTY`/`UCLASS` layout changes need a full build.
- The game target `ISL_UE5_7` builds with the editor open.
- **PIE console tests** (backtick, or the MCP's console command tool):
  - `ISL.Sign i am a teacher` (`word:2` sets a rate); `ISL.Message {"animation":"hello","speed":2}`
  - `ISL.Srt [file] [startSeconds]`: simulates the extension on `TestSubtitleFile`, prints mean/max queue wait (`slomo 3` speeds it up)
  - `ISL.TestAnimations [speed]`: the demo sentences
  - `ISL.Stop`, `ISL.Set <Property>[.<Member>] [value]`, `ISL.Timing <sign>`, `ISL.Signs [prefix]`
  - Log lines: `LogISL: ... sign 'x' start-end s of AM_x at xN ..., waited N s`
- Editor Python runs only in edit mode, not during PIE. `CallInEditor` functions: `actor.call_method('ExportSignDurations')`.
- **Running long jobs without the MCP:** launch the editor with `-ExecCmds="py <path without spaces>"` (a relative path resolves against `<UE>/Engine/Binaries/Win64`; a path with spaces gets split). A `register_slate_post_tick_callback` script can wait for Main and an idle asset registry (see `Saved/Temp/startup_bake.py`). `-ExecutePythonScript` quits after running; `-ExecCmds` doesn't.
- **Git:** branch `demo-app` (`main` = initial commit), ~1,000 **uncommitted** changes (the whole sign pipeline since 2026-11-24 and the deletion of the old folders). Remote `origin` = Paul's private repo (push needs him to add a collaborator). Git LFS for `.uasset/.umap/.dna` and media; only ~2 GB of the free 10 GB LFS left, and `Content/Signs` is 11 GB. Options: commit code/config only; or clips without the baked lessons (re-bakeable); or bake at 30 fps and only moving tracks; or buy LFS storage. **Ask before committing.**

---

## 8. MCP and editor-Python gotchas

- 5.9 MCP: `describe_tools` before `call_tool`; the schemas are the source of truth. (The old EngineWire note about single-use consent nonces no longer applies.)
- Calls over ~60 s go to the background and their output can get lost: use `Saved/Temp/run_to_file.py` (`RUN_SCRIPT`, `RUN_OUT`, `RUN_GLOBALS`), or swap `sys.stdout` for a `StringIO`. `sys.__stdout__` is None in the editor. Script output never reaches the editor log.
- Unreal's Python can't be interrupted: time new tools on Video 7 part 2 (3,100 frames) before part 1 (16,327).
- `EditorAssetLibrary.delete_asset` fails while a Python variable still references the asset: do the work in a function, `gc.collect()`, `unreal.SystemLibrary.collect_garbage()`, then delete.
- 5.7 APIs: GeometryScript functions are methods on `unreal.DynamicMesh`; `AnimationDataModel.get_bone_track_by_name(...).internal_track_data` returns empty arrays (use `APE.get_anim_pose_at_frame`, ~0.8 ms/frame for 23 bones); `AL.get_bone_poses_for_frame` with all 342 bones is very slow; `AnimationCurveIdentifier.curve_name` can't be set (use `unreal.AnimationCurveIdentifierExtensions.set_curve_identifier`); `PhysicsAsset.SkeletalBodySetups` isn't exposed.
- Writing an AnimSequence triggers recompression (~3 s part 2, ~20 s part 1).
- `add_marked_frame`, `LevelSequenceEditorBlueprintLibrary.set_current_time` are deprecated in 5.7 but work.
- Never evaluate an AnimMontage with `AnimPoseExtensions` (`check(false)` crash).
- Before screenshot tools (`Saved/Temp/shots.py`, `side_shots.py`): restore and unthrottle the editor window and set the viewport realtime, or every shot after the first shows the rest pose.
- One render start crashed the editor in `libcef` (embedded browser); the retry was fine.
- `Saved/Temp/` one-off scripts hard-code Paul's paths (17 places) and Video 7's part names; edit them when reused.

---

## 9. Where things stand (2026-12-01) and what's next

- Focus was **Video 7 only** ("Learn Subject Pronouns + Not"). Video 7's word-sign videos still use the old clips and rules; **Videos 2 and 3 were re-baked** with the hand-contact fix and gloss rules (2026-11-28).
- All 24 lessons are baked (`/Game/Signs/Video2..25`); lag 0.3–1.8 s mean per lesson at the older 1.75× setting; signs per lesson 228–974.
- Coverage: 47–81% of gloss words have a word sign per lesson (lesson 02 81%, 06 79%). `Saved/Signs/coverage_report.md` lists words worth recording next (`and`, `it`, `is`, `are`, `they`… used 50–230 times; `pronoun`, `plural`, `adjective`, `consonant`, `vowel`, `contraction`).
- The live extension's durations are stale (run **Export Sign Durations**). The live queue (PIE / Pixel Streaming) hasn't been tested with the 2026-11-27 C++ changes: PIE-test `ISL.Srt` with `video7.srt`.
- Nothing since 2026-11-24 is committed.

**First job for the new owner: a Rokoko take of Video 2** ("Learn English Consonants and Vowels", `bobPMUfr_c0`, Dataset 01). Paul sends the FBXs separately.
1. Name them `Video2_ue5.fbx` (+ `Video2_PART2_ue5.fbx`…) in `rokoko_fbx_dir`. Exported as in 5.1.
2. With Main open: `rokoko_take.run('Video2', lesson='bobPMUfr_c0')`.
3. Check sync by ear in Sequencer; then `rokoko_take.render('Video2')`.
4. Check clipping against rule 1 (report per hand / per arm, wrist movement).
- Don't confuse it with `/Game/Signs/Video2/` (the word-by-word version); the take goes to `/Game/Rokoko/Video2/`, so both can be compared.

**Other open items:** re-bake/re-render Video 7 with the new rules; an MRQ 720p30 preset; Paul's "still a lot of clipping" on the fixed full take (get times); optionally bake Body to `MetaHuman_ControlRig` to hand-fix poses.

---

## 10. Baselines and backlog

**Baselines** (describe improvements against these):
- Pose accuracy vs ISLRTC reference (MediaPipe, hands ×3; scripts in `SignSaathi/Code/Landmark Comparision`), 47 signs: 80.39% mean derived accuracy, MSE 0.686, DTW-MJE 0.338. Weakest: `switch` 17.5%, `it` 27.6%, `that` 47.8%.
- Interpreter review of 152 animations: 46.7% correct, 11.8% partly, 41.5% incorrect.
- Recognition quiz: 38/73 correct, 9 similar, 26 wrong.
- Latency on the 364-word test video: thesis avg incremental lag 0.15 s, avg latency 4.73 s, max 10.33 s; runtime queue wait (`ISL.Srt`, 2026-10-28): whole motions 33.0 s avg; trimmed + fallback 2.77 s; trimmed + skip unknown 0.22 s avg, 1.47 s max. (These were measured with the old DeepMotion montages.)

**Backlog:**
1. Missing signs: record the high-frequency words in the coverage report.
2. Live queue: add fingerspelling and lookahead like the baked planner.
3. `speed-calculator.js` reports `fits` always true; `analyze-adjusted-latency.js` uses 0.5 s blend vs 0.25 elsewhere.
4. Non-manual features (face, mouthing) beyond the face clean-up.
5. Move the Pixel Streaming forwarder into a project-owned frontend (and check `event.origin`).
6. Extension cleanup: hard-coded `VIDEO_MAP`, unused popup fields, unused `isl_animation_command`, `<all_urls>`.
7. Verify live descriptor quoting through a real stream.
8. Pixel Streaming v1 (`UPixelStreamingInput`); v2's component isn't exported for C++.
9. Package trims: disable unused plugins for the game target (OpenCV/NNE DLLs), but keep MovieRenderPipeline (the `.uproject` enables it); nDisplay must stay.

---

## 11. Folder maps

**Project (`ISL_UE5_7/`):** `Source/ISL_UE5_7` (C++), `Content/Python` (`rokoko_take.py`, `isl_signs.py`, `isl_schedule.py`, `isl_demo_video.py`, `signsaathi_paths.py`), `Content/SignData/sign_index.json`, `Config/` (+ `SignSaathiPaths.json`), `Plugins/EngineWire`, `Tools/` (`PackageDemo.ps1`, `PixelStreamingPatch/`), `Dataset/` (gitignored: `Videos/`, `SRT Files/`, `Video Links.txt`), `Saved/Signs`, `Saved/Rokoko`, `Saved/Temp` (diagnostics and one-off scripts; plans `signs_plan_2026-11-27.md`, `clip_plan_2026-11-14.md`, `executor_notes_2026-11-16.md`), `_BlueprintBackup_2026-10-28/` (pre-C++-port Blueprints).

**`SignSaathi/` (separate repo, github.com/PaulAndrew7/fyp):** `isl-extension/` (own repo: `content.js`, `gloss-player.js`, `speed-calculator.js`, popup, `subs/`, `pipeline_tools/`), `Code/` (`FBX Files/`, ISLRTC lists, vocabulary-gap scripts, `Landmark Comparision/`, `GDrive_Downloader/`), `Dataset/` (`ISL Interpreter Videos/` 52, `Avatar Videos/` 182, `Videos/`, `SRT Files/` and `CSV Files/` 24 each, `Video Links.txt`), `Documents/` (thesis, Phase I report, paper, patent draft, poster), `PPT/` (demo videos, decks, `vijay script/quiz-app`), `Images/`.

---

## Appendix A: `verify_signsaathi.py`

Paste into the MCP's editor-Python tool with Main open (or save to `Saved/Temp/verify_signsaathi.py` and run `py` on it). It prints PASS/FAIL per check against Paul's values from 2026-12-01 and changes nothing.

```python
import unreal, json, os

TOL = 0.5
results = []
def check(name, ok, detail=''):
    results.append(('PASS' if ok else 'FAIL', name, detail))

def near(a, b, tol=TOL):
    return all(abs(x - y) <= tol for x, y in zip(a, b))

EXPECT_ACTORS = {
    'BP_Vivian':        ((180, -10, 0), (0, 90, 0)),
    'BP_Kioko':         ((140, -290, 0), (0, 100, 0)),
    'BP_ISLController1':((160, 90, 0), (0, 0, 0)),
    'BP_MenuContainer': ((220, -10, 150), (0, 0, 0)),
    'PlayerStart':      ((70, -10, 132), (0, 0, 0)),
    'Cyclorama':        ((560, -10, 0), (0, 0, 0)),
    'Key':              ((27.415, 118.034, 273.0), (-32.521, -40, 0)),
    'Fill':             ((13.511, -208.414, 180.66), (-7.187, 50, 0)),
    'Rim_L':            ((300, 140, 215), (-19.228, -128.66, 0)),
    'Rim_R':            ((300, -160, 215), (-19.228, 128.66, 0)),
    'Background_Pool':  ((330, -10, 30), (32.229, 0, 0)),
    'Studio_PostProcess':((180, -10, 100), (0, 0, 0)),
    'StudioCam':        ((-130, -10, 150), (-2.77, 0, 0)),
}
# intensity cd, temperature K, cast shadows, specular, (width, height) or outer cone
EXPECT_LIGHTS = {
    'Key':   (5300, 5600, True, 1.0, (120, 90)),
    'Fill':  (2600, 5600, False, 1.0, (180, 180)),
    'Rim_L': (6000, 6200, True, 0.25, (30, 120)),
    'Rim_R': (6000, 6200, True, 0.25, (30, 120)),
    'Background_Pool': (9000, 7000, False, 1.0, 38.0),
}

world = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
check('Main is the open level', world and world.get_name() == 'Main', world.get_name() if world else 'none')
actors = {a.get_actor_label(): a for a in unreal.get_editor_subsystem(unreal.EditorActorSubsystem).get_all_level_actors()}

for label, (loc, rot) in EXPECT_ACTORS.items():
    a = actors.get(label)
    if not a:
        check('actor ' + label, False, 'missing'); continue
    l, r = a.get_actor_location(), a.get_actor_rotation()
    check('actor ' + label + ' transform', near((l.x, l.y, l.z), loc) and near((r.pitch, r.yaw, r.roll), rot, 0.6),
          'loc (%.1f, %.1f, %.1f) rot (%.2f, %.2f, %.2f)' % (l.x, l.y, l.z, r.pitch, r.yaw, r.roll))
extra = [k for k in actors if k not in EXPECT_ACTORS]
check('no unexpected actors (template sun/sky/fog/floor removed)', not extra, str(extra))
if 'BP_Kioko' in actors:
    check('BP_Kioko is editor-only', actors['BP_Kioko'].get_editor_property('is_editor_only_actor'))
if 'BP_MenuContainer' in actors:
    check('BP_MenuContainer hidden in game', actors['BP_MenuContainer'].get_editor_property('hidden'))

for label, (inten, temp, shadows, spec, size) in EXPECT_LIGHTS.items():
    a = actors.get(label)
    if not a: continue
    c = a.get_component_by_class(unreal.LightComponent)
    got = dict(i=c.get_editor_property('intensity'), units=str(c.get_editor_property('intensity_units')),
               t=c.get_editor_property('temperature'), ut=c.get_editor_property('use_temperature'),
               sh=c.get_editor_property('cast_shadows'), sp=c.get_editor_property('specular_scale'),
               mob=str(c.get_editor_property('mobility')))
    ok = abs(got['i'] - inten) < 1 and 'CANDELAS' in got['units'] and abs(got['t'] - temp) < 1 and got['ut'] \
        and got['sh'] == shadows and abs(got['sp'] - spec) < 0.01 and 'MOVABLE' in got['mob']
    if isinstance(c, unreal.RectLightComponent):
        ok = ok and near((c.get_editor_property('source_width'), c.get_editor_property('source_height')), size, 0.1)
    elif isinstance(c, unreal.SpotLightComponent):
        ok = ok and abs(c.get_editor_property('outer_cone_angle') - size) < 0.1
    check('light ' + label, ok, json.dumps(got))

cam = actors.get('StudioCam')
if cam:
    cc = cam.get_cine_camera_component()
    fb = cc.get_editor_property('filmback')
    pps = cc.get_editor_property('post_process_settings')
    check('StudioCam 35 mm f/16 Super35 16:9',
          abs(cc.get_editor_property('current_focal_length') - 35) < 0.01 and abs(cc.get_editor_property('current_aperture') - 16) < 0.01
          and near((fb.sensor_width, fb.sensor_height), (24.89, 14.0), 0.01))
    check('StudioCam motion blur override 0.25', pps.override_motion_blur_amount and abs(pps.motion_blur_amount - 0.25) < 0.001)
    fs = cc.get_editor_property('focus_settings')
    check('StudioCam manual focus ~310 cm', abs(fs.manual_focus_distance - 310.1) < 1, str(fs.manual_focus_distance))

ppv = actors.get('Studio_PostProcess')
if ppv:
    s = ppv.get_editor_property('settings')
    check('Studio_PostProcess unbound', ppv.get_editor_property('unbound'))
    check('Studio_PostProcess fixed exposure EV100 7.9',
          s.override_auto_exposure_min_brightness and s.override_auto_exposure_max_brightness
          and abs(s.auto_exposure_min_brightness - 7.9) < 0.01 and abs(s.auto_exposure_max_brightness - 7.9) < 0.01)
    check('Studio_PostProcess vignette 0.3 / bloom 0.15 / motion blur 0 / grain 0 / fringe 0',
          s.override_vignette_intensity and abs(s.vignette_intensity - 0.3) < 0.01
          and s.override_bloom_intensity and abs(s.bloom_intensity - 0.15) < 0.01
          and s.override_motion_blur_amount and s.motion_blur_amount == 0
          and s.override_film_grain_intensity and s.film_grain_intensity == 0
          and s.override_scene_fringe_intensity and s.scene_fringe_intensity == 0)

viv = actors.get('BP_Vivian')
if viv:
    comps = {c.get_name(): c for c in viv.get_components_by_class(unreal.ActorComponent)}
    body = comps.get('Body')
    check('Body anim class = ABP_ISL', body and 'ABP_ISL' in str(body.get_editor_property('anim_class')))
    fuzz = comps.get('Fuzz')
    check('Fuzz groom hidden', fuzz is not None and not fuzz.get_editor_property('visible'))
    face = comps.get('Face')
    try:
        v = face.get_editor_property('update_animation_in_editor')
    except Exception:
        v = 'unreadable'
    # Paul's own level reads False here too (see 3.3), so this is a reminder, not a failure.
    results.append(('PASS' if v is True else 'CHECK', 'Face "Update Animation in Editor": confirm it is ticked in Details', str(v)))

ctrl = actors.get('BP_ISLController1')
if ctrl:
    g = lambda n: ctrl.get_editor_property(n)
    check('MontageFolder = /Game/Signs/Montages', g('MontageFolder').path == '/Game/Signs/Montages')
    check('MontageMap has 255 entries', len(g('MontageMap')) == 255, str(len(g('MontageMap'))))
    check('DefaultMontage is none', g('DefaultMontage') is None)
    tsf = g('TestSubtitleFile').file_path
    check('TestSubtitleFile exists on this PC', os.path.isfile(tsf), tsf)
    check('BlendMode inertialization', 'INERTIAL' in str(g('BlendMode')))

mi = unreal.load_asset('/Game/Studio/Materials/MI_StudioCyc')
if mi:
    col = [p.parameter_value for p in mi.get_editor_property('vector_parameter_values') if str(p.parameter_info.name) == 'Color']
    check('MI_StudioCyc Color (0.035, 0.045, 0.06)', col and near((col[0].r, col[0].g, col[0].b), (0.035, 0.045, 0.06), 0.002))
else:
    check('MI_StudioCyc exists', False)

reg = unreal.AssetRegistryHelpers.get_asset_registry()
def count(path, cls, recursive=False):
    return sum(1 for ad in reg.get_assets_by_path(path, recursive=recursive) if str(ad.asset_class_path.asset_name) == cls)
for path, cls, n in [('/Game/Signs/Clips', 'AnimSequence', 299), ('/Game/Signs/Source', 'AnimSequence', 299),
                     ('/Game/Signs/Montages', 'AnimMontage', 255)]:
    got = count(path, cls)
    check('%s has %d %s' % (path, n, cls), got == n, str(got))
for t in range(2, 26):
    got = count('/Game/Signs/Video%d' % t, 'AnimSequence') + count('/Game/Signs/Video%d' % t, 'LevelSequence')
    if got < 2:
        check('/Game/Signs/Video%d baked lesson + sequence' % t, False, str(got))
eal = unreal.EditorAssetLibrary
for p in ['/Game/Signs/A_ISL_Rest', '/Game/ABP_ISL', '/Game/Rokoko/Rig/IK_Vivian', '/Game/Signs/Rig/IK_Trainer',
          '/Game/Signs/Rig/RTG_Trainer_to_Vivian', '/Game/Rokoko/Video7/LS_Video7_Take', '/Game/Rokoko/Video7/A_Video7_Part1',
          '/Game/Rokoko/Video7/A_Video7_Part2', '/Game/Rokoko/Video7/Rig/RTG_Video7_to_Vivian',
          '/Game/Signs/Video7/LS_Video7_Signs', '/Game/Studio/Meshes/SM_StudioCyc', '/Game/WBP_DemoMenu']:
    check('asset ' + p, eal.does_asset_exist(p))
for p in ['/Game/Anims', '/Game/Montages', '/Game/NewRetarget', '/Game/OldRetarget', '/Game/Retarget', '/Game/ImportAnims']:
    check('old folder deleted: ' + p, not eal.does_directory_exist(p) or not eal.list_assets(p))

rtg = unreal.load_asset('/Game/Signs/Rig/RTG_Trainer_to_Vivian')
if rtg:
    rc = unreal.IKRetargeterController.get_controller(rtg)
    ik_on = [str(rc.get_op_name(i)) for i in range(rc.get_num_retarget_ops())
             if str(rc.get_op_name(i)) in ('Retarget IK Goals', 'Run IK Rig') and rc.get_retarget_op_enabled(i)]
    check('RTG_Trainer_to_Vivian is FK only', not ik_on, str(ik_on))

proj = unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir())
pj = os.path.join(proj, 'Config', 'SignSaathiPaths.json')
if os.path.isfile(pj):
    cfg = json.load(open(pj))
    for k in ('dataset', 'ffmpeg', 'rokoko_fbx_dir', 'output_dir'):
        v = os.path.expanduser(cfg.get(k, ''))
        if not os.path.isabs(v): v = os.path.join(proj, v)
        check('paths.%s exists' % k, os.path.exists(v) or k == 'output_dir', v)
else:
    check('Config/SignSaathiPaths.json exists', False)
check('Content/SignData/sign_index.json exists', os.path.isfile(os.path.join(proj, 'Content', 'SignData', 'sign_index.json')))
for m in ('rokoko_take', 'isl_signs', 'isl_schedule', 'signsaathi_paths'):
    try:
        __import__(m); check('python module ' + m + ' imports', True)
    except Exception as e:
        check('python module ' + m + ' imports', False, str(e)[:200])

fails = [r for r in results if r[0] == 'FAIL']
for r in results:
    print('%s  %s  %s' % r)
print('\n%d checks, %d FAIL' % (len(results), len(fails)))
```

## Appendix B: Pixel Streaming forwarder (`Tools/PixelStreamingPatch/isl_forwarder.js`)

Appended to the end of both `player.js` files (PixelStreaming and PixelStreaming2 `SignallingWebServer/www/`):

```js
// ISL Extension Message Forwarder
// Forwards animation commands from Chrome extension to Unreal Engine

window.addEventListener('message', (event) => {
    if (event.data && event.data.type === 'ue_command') {
        console.log('📤 Forwarding to UE:', event.data.command);
        pixelStreaming.emitUIInteraction(event.data.command);
    }
});

console.log('ISL message listener ready');
```
