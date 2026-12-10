# SignSaathi: handover

SignSaathi turns YouTube English-grammar lessons into Indian Sign Language: a MetaHuman avatar (Vivian) in Unreal signs each word of the lesson's ISL gloss. Paul Andrew S and Tarun R built it as their final-year project at SSN College of Engineering; this folder hands it over so you can carry on from where Paul stopped (1 Dec 2026).

## What's here

| Folder | What it is |
|---|---|
| `ISL_UE5_7/` | The Unreal project (UE 5.7, C++ and Python tools). **`ISL_UE5_7/CLAUDE.md` is the full history**: every decision, how each tool works, where things stand and what's next. Claude Code reads it automatically. |
| `ISL_UE5_7/Dataset/` | The 24 lesson videos, their gloss SRTs and `Video Links.txt`, already set up for the tools. With this, the Unreal folder works on its own. |
| `SignSaathi/` (optional) | Everything outside Unreal: `Dataset/` (the 24 lesson videos, their gloss SRTs), `isl-extension/` (the Chrome extension), `Documents/` (thesis, paper, poster), `PPT/` (demo videos), `Code/` (older tools and evaluation scripts). |

Left out on purpose (Unreal rebuilds them, or they're huge): `Intermediate`, `DerivedDataCache`, the 47 GB of rendered PNG frames, autosaves, Paul's MCP token. Code/venv (a Python virtual environment) was left out too; recreate it if you need those scripts.

## Setup (once)

1. **Copy `ISL_UE5_7`** to your PC (anywhere; `SignSaathi` too if you got it).
2. Install **Unreal Engine 5.7.4** (Epic launcher; update an older 5.7) and **Visual Studio 2022** with the "Game development with C++" workload.
3. Install **ffmpeg** (e.g. `C:\ffmpeg\ffmpeg.exe`, or anywhere on PATH).
4. Check `ISL_UE5_7/Config/SignSaathiPaths.json`. `dataset` already points at the project's own `Dataset` folder. Set `ffmpeg` if yours isn't at `C:/ffmpeg/ffmpeg.exe`. `output_dir` is where finished videos go. `trainer_fbx_dir` matters only if you re-import the trainer clips (ask Paul for them).
5. Double-click `ISL_UE5_7/ISL_UE5_7.uproject`. The first open takes a while (shaders compile; Unreal installs numpy/scipy, which needs internet).
   - If it asks about missing plugins **BlueprintScreenshotTool** / **GraphPrinter**, say yes to disabling them (or install them from Fab). The project doesn't use them.
   - If it says modules are out of date and asks to rebuild, say yes (that's why Visual Studio is needed).
6. Open the level **Main**. Vivian stands in the studio.

## Connecting Claude

The project includes the **EngineWire** MCP plugin (`Plugins/EngineWire`, github.com/ChiR24/Unreal_mcp). If your Claude MCP for Unreal is EngineWire too, it works as is. If it's a different Unreal MCP, that's fine: the heavy work is editor Python (`import isl_signs`, `import rokoko_take`), which any MCP with a "run Python" tool can drive. If both plugins conflict, disable one under Edit → Plugins.

Start Claude Code **inside the `ISL_UE5_7` folder** (so it picks up `CLAUDE.md`), with the editor already open. A good first message:

> Read the Handover section of CLAUDE.md, check my setup (paths file, editor, MCP), then show me Video 7 signing in Sequencer.

## Your first job: Video 2 ("Learn English Consonants and Vowels")

Paul will send the Rokoko FBX files separately. When you get them:

1. Name them `Video2_ue5.fbx` (and `Video2_PART2_ue5.fbx`, `Video2_PART3_ue5.fbx`… if the take is in parts) and put them in your Downloads folder (or the `rokoko_fbx_dir` in `Config/SignSaathiPaths.json`).
   Export from Rokoko Studio with the **Unreal Engine 5 mannequin** skeleton, 60 fps, fingers and face (ARKit blendshapes) included.
2. Open Unreal with the Main level, then tell Claude: *"Run the Video 2 Rokoko take (CLAUDE.md, 'Her first job')."*
   Or run it yourself in the Unreal console (`Cmd` box at the bottom): `py rokoko_take.py Video2 --lesson bobPMUfr_c0`
3. It builds `/Game/Rokoko/Video2/LS_Video2_Take` with the lesson audio, opens it in Sequencer, and you press Space to watch.

For the recording: have the interpreter look at a screen at camera height, and calibrate the neutral face in the face app first.

## Quick things to try

- In Unreal: Content Browser → `/Game/Signs/Video7/LS_Video7_Signs` → open it and press Play. That's the avatar signing lesson 7 in sync with its audio.
- Press Play (PIE), then the backtick key for the console: `ISL.Sign i am a teacher` signs those words; `ISL.TestAnimations` runs the demo sentences.
- `python Content/Python/isl_demo_video.py Video7` (from `ISL_UE5_7`) builds the side-by-side lesson + avatar video from a render.

## Git

`ISL_UE5_7` is a git repo (branch `demo-app`) with about 1,000 changes **not yet committed**, the whole recent sign pipeline included. The remote is Paul's private GitHub repo; to push there, ask him to add you as a collaborator. Its free Git LFS space is nearly full, so the 11 GB of signs won't fit without buying LFS storage. CLAUDE.md lists the options.
