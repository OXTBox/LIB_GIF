# ABOUT: every way we read, show and save GIFs

Gathered 2 Dec 2026 (tube f1-01) from our repositories and the xTalk dictionary (`xtalk_py/data/lc_dictionary`).
Three engines, as everywhere in the LIB_ARRAY:

- **XT**: xTalk itself, in the IDE (OXT-Beyond and its family): image objects, `import`, `export`.
- **xRay**: xt3d, the raylib bridge extension (`xt3D_Raylib_Livecode_Bridge`): raylib's window, called from xTalk.
- **Python**: xtalk_py, the Python engine that runs our stacks and games (windowed or hidden).

A GIF is a picture: our AI rule is to count, hash and name GIF files, never to open them (LIB_ALPHA rule 4).

## At a glance

| What | XT (xTalk) | xRay (xt3d bridge) | Python (xtalk_py) |
|---|---|---|---|
| Read a GIF file | image `fileName`, `import paint`, `the text of image` | `xt3d_LoadImage` (first frame), `xt3d_LoadImageAnim` (every frame) | `xt3d_LoadImageAnim` twin; window: `rl.load_texture` |
| Show it animated | yes: the image plays it (`repeatCount`, `currentFrame`, ...) | yes: a frame a time into a texture (`xt3d_UpdateTextureFromImage tex, img, frame`) | xt3d scripts: yes; stack images: **first frame only** (gap) |
| Save a still GIF | `export image ... as GIF`, `export snapshot ... as GIF` | `xt3d_ExportImage` (raylib: PNG etc., not GIF) | no |
| Record an animated GIF | no (stills only) | `xt3d_GifBegin` / `GifFrame` / `GifEnd` (msf_gif, in C) | twin of those (our own slow GIF writer); **GIF Log maker** (ffmpeg) |
| Look at many | | | `GIF_LOGS/.../index.html` in a browser |

## Reading

### XT: the image object
- `set the fileName of image "X" to "path/anim.gif"`: the image shows the file (a reference, not stored in the stack).
- `import paint from file "anim.gif"`: a new image holding the GIF (stored in the stack). The dictionary: import
  reads GIF, JPEG, PNG, BMP, XWD, XBM, XPM, PBM, PGM, PPM.
- `put URL ("binfile:anim.gif") into image "X"` / `set the text of image "X" to tData`: the bytes become the picture.
  `the text of image` gives the stored bytes back (for a GIF: starting with "GIF").
- Our users of it: the harvester (`LIB_XTJSON/livecode/LCHarvest2_livecodescript.txt`, `imageAssetJSON`) writes
  every image stored in a stack to `assets/<name>.gif` (or .png/.jpg/.bmp) by its first bytes;
  window shapes (`LIB_DEV/livecode/window_shape.livecodescript`, copy in `LIB_EDITOR/iGame3D_XT/Tools`,
  `Shape.FromFile`): a PNG or GIF with transparency becomes a window's outline (mask picture).
- File menus list `gif` as a picture kind (`LIB_MENU/Data/Default/Menus/File/Open/types.txt`).

### xRay: raylib through the bridge
- `xt3d_LoadImage(path)`: raylib reads the first frame only.
- `xt3d_LoadImageAnim(path)` answers `image,frames`: the image handle is the first frame; every frame stays in
  the bridge (64 GIFs at once, the oldest gives its frames up). `xt3d_shim.c`, "Images from LoadImageAnim".
- Example: `examples_xt/textures/textures_gif_player.livecodescript` (scarfy_run.gif, a frame each few frames).

### Python
- xt3d scripts in the Python engine: `xt3d_LoadImageAnim` twin in `xtalk_py/xtalk/xt3d/helpers.py`.
- Stack images in the Python window (`xtalk_py/xtalk/stack/view.py`, `texture`): a GIF named by
  `fileName` (or stored in the harvest) is loaded with raylib's `load_texture`, which reads **only the first
  frame**. `frameCount`, `currentFrame`, `repeatCount`, `palindromeFrames` are known names but do nothing yet.
  **Gap**, for x1-20 (the Python review).

## Showing

### XT: animated GIF properties of an image (dictionary)
- `the frameCount of image` (read only): frames in an animated GIF; 0 when it is not animated.
- `set the currentFrame of image to N`: go to a frame (to step through it); always 1 for a non-GIF.
- `set the repeatCount of image to N`: how many times it repeats; 0 stops it at once (while playing);
  a negative number repeats forever.
- `set the palindromeFrames of image to true`: a looping GIF plays forward then backward.
- See also `startFrame`, `endFrame`, `currentTime` in the dictionary.

### xRay
- A texture made from the first frame, then each frame copied in with
  `xt3d_UpdateTextureFromImage texture, image, frame` (frame 0 = the first), drawn as any texture.

### Python
- As in reading: xt3d scripts animate (same calls); stack images stand still (first frame).

### A browser
- Every GIF Log has an `index.html`: all its GIFs on one page, by category, lazy loading, with load times and
  the engine's real speed beside each (see below).

## Saving

### XT: still pictures only
- `export image "X" to file "x.gif" as GIF` (also to a variable). Formats: paint (PBM/PGM/PPM), JPEG, GIF, BMP, PNG.
- `export snapshot from card 1 to file "x.gif" as GIF` (or from a rect, a group...). Formats: paint, JPEG, GIF, PNG.
  Our trap: never `export snapshot` from the windowless standalone (it hung the MCP port, 27 Nov); with a window it
  answers at once (the xt3d bench standalone).
- One frame each: xTalk has no animated GIF writer.

### xRay: recording the raylib window (round 12 of x1-16, 2 Dec)
- `xt3d_GifBegin()` (true/false), then each frame you want `xt3d_GifFrame(centiseconds)` at the END of the
  drawing, before `xt3d_EndDrawing` (after it the buffer holds an older frame: measured), then
  `xt3d_GifEnd(path)` = bytes written (-1 failed; empty path throws it away).
- The encoder is msf_gif.h (Miles Fogle, MIT or public domain), in the bridge's C: the pixels never pass through
  the script; 16-bit colour quality. A frame of another size than at Begin is skipped.
- Example: `examples_xt/core/core_screen_recording.livecodescript` (Ctrl+R starts/stops; saves
  `screenrecording.gif` in Documents; a frame every 5, 8 hundredths of a second each).

### Python
- The same three calls in `xtalk_py/xtalk/xt3d/helpers.py`, with our own small GIF writer (numpy, LZW in
  Python, a 3-3-2 colour cube): rougher colours than msf_gif and slow; meant for hidden runs.
- **The GIF Log maker**, `python/gif_log.py` here (below): ffmpeg does the encoding (two-pass palette).

## The GIF Log maker (this library)

Plays raylib examples and Vibecode3D games **hidden** in the Python engine and records each one as a GIF, then
writes a page. It made the Giant GIF Gallery (x1-21, 2 Dec 2026: 227 examples + 67 games, 294 GIFs, none failed,
422 MB, about 25 minutes, 3 at a time).

- **Run**: `LIB_BAT/gif_log.bat check_small` (Windows) or `LIB_BAT/gif_log.sh check_small` (WSL); no name =
  `giant_gallery`. Or `~/projects/xtalk_py/.venv/bin/python -I python/gif_log.py settings/<file>.txt`.
  `gif_log.py list` shows the logs; `gif_log.py page GIF_LOG_...` makes a page again.
- **Settings** (`settings/*.txt`, every key explained in `giant_gallery.txt`): output name; title; which examples and games
  (all, none, or names); seconds; frames a second; width; the play (examples: play/still, games:
  survey/still: a choice of our built-in plays); tools (`tools: VectorMap` or all: each tool plays from
  its own recipe in `recipes/`, a written list of keys and clicks with a `check:` of its state at the end; a Vibecode3D card is `file:`, an ordinary stack (Project Map, Priority Tube) is `stack:`: harvested
  fresh each run with lcmcp, opened hidden, its own files read for real while its writes stay in the log's
  `_work`; drags, the wheel, right clicks, Shift, clicks on a control by name, its popup menus and its
  `wait` loops (a drag that runs while the mouse is down) are recorded; `engine:` = where the program "is
  installed", `args:` = its command line; a stack that sizes itself gets a new hidden window at its size, ISSUES 0047); answers for games that ask questions first (Thrmnlra); load cap; seed; jobs; timeout; renderer.
- **Output**: `GIF_LOGS/<output>_<MM_DD_YYYY>-NNNN/` (`GIF_LOG` for galleries, `GIF_CHECK` for the check;
  NNNN counts up over the logs of that name): `settings.txt` as used,
  `examples/<category>/<name>.gif`, `games/<name>.gif`, `timings.jsonl`, `index.html`, `TIMINGS.md`, `DONE`.
  A run carries on the newest log when it is unfinished (an item without its GIF) and has the same settings, and
  tries again what failed (`--new` = always a new one). `DONE` = every item has its GIF.
  `GIF_LOGS/` is never in git: raylib's example pictures are CC-BY-NC, and the size.
- **Same GIFs every run**: game time is 1/60 s a frame whatever the machine does; Python's and raylib's random
  seeds are fixed (`seed`); the FPS counter some examples draw shows 60 (game time), the real speed is printed
  beside each GIF instead. Checked 2 Dec: `tests/same_twice.sh` records `check_small` twice: 7 of 7 GIFs byte for
  byte the same, two of them drawing random numbers (core_random_values: raylib's; shapes_simple_particles:
  xTalk's `random`); with seed 2 those two come out different, so the seed really steers them. Timings differ from run to run (they are measurements).
- **Pages**: `index.html` = a card a group (its first GIF as cover): raylib categories, game styles
  (`tags/game_styles.txt`, a draft he corrects), all games A to Z, tools; each group's page(s) in `pages/`, 30 GIFs
  at most (bigger groups split: core 1 of 2 ...), with previous / next links. `gif_log.py page LOG` remakes them.
- **Narrowing**: `categories: text` and `styles: ball` record only those (`settings/ball_and_text.txt`).
- **How**: each item in its own process; frames piped raw into ffmpeg.exe (Windows, on the PATH, or
  `XTALK_FFMPEG`): `palettegen=stats_mode=diff` + `paletteuse=dither=bayer`; games wait until they really play
  (loading screen gone, picture lit and moving), Return + Space past title screens, then record.
- Needs xtalk_py (its `.venv`, `tools/run_example_xt.py` with its `grab` hook, `tools/bench_xt3d.py`,
  `tools/xt3d_game_check.py`), the bridge's `examples_xt`, and `LIB_GAMES/Vibecode3D_Games`.

## Gaps and ideas (not done)
- Python window: animated stack images (found by reading view.py, not by a run) (frameCount, currentFrame, repeatCount, palindromeFrames): x1-20.
- XT has no animated GIF writer: an xTalk one could take `export snapshot` frames to ffmpeg, or call the bridge's
  msf_gif when xt3d is loaded.
- Next in the tube: f1-02 (where the Giant Gallery lives: ask first), f1-03 Sequential Runner, f1-04 smaller
  galleries by kind (a tags file), f1-05 ComfyGames gallery, f1-07 the neon remake (GIF_LOG_...-NNNN).

## Shrinking a log (f1-11, 3 Dec 2026)
`gif_log.py shrink LOG` makes LOG_SHRUNK beside it (the log itself is never changed): Windows ImageMagick 7 at half
size and 64 colours, every frame kept, the original kept when it is already smaller; SHRUNK.txt lists each GIF's
before/after. 423 MB -> 73 MB on GIF_LOG_12_02_2026-0001. Quality may suffer (some big GIFs look rough): expected,
for the smallest files; those get a one-to-one look later.

## The Sequential Runner (f1-03, 3 Dec 2026)
`livecode/SequentialRunner_Launcher.livecode` (double-click; opens `SequentialRunner.livecodescript`): every game,
tool card, tool stack (LIB_GIF/recipes) and raylib example on the left with a filter; the order on the right;
Escape closes the one running and opens the next. Each item's keys and clicks go to
`RUNNER_LOGS/<date>_<time>/NN_<name>.txt` (local only). A raylib example's own window reads its keys itself, so
those are not logged; Escape there stops the example and the runner goes on. Quit in a game's ... menu, or a window's close box,
ends the whole run (f1-17); Start then goes on from the next line. Named the Sequence Launcher until 3 Dec 2026
(the owner: "Sequencer" is kept for a bigger feature later).
**Recording (k1-02):** F11 starts a recording (again: pause / go on), F12 ends it while the game keeps going; the
next F11 starts `_02`. Only while a recording is on are keys and clicks logged (`NN_<name>_NN.txt`) and the game's
card saved 10 times a second (480 wide PNGs); then ffmpeg makes `NN_<name>_NN.gif` in the background and removes
the frames. Escape, Quit or closing the runner end a recording that is on. Keys from
`livecode/SequentialRunner_keybinds.txt` through LIB_INPUT's user keybinds (your copy:
`Documents/Data/Keybinds/SequentialRunner_keybinds.txt`; Escape fixed). raylib examples: F11/F12 not seen yet.
**Tools that open hidden (k1-04):** a stack saved hidden (BitEditor, AUDIO) or script-only (energy editor, Face
Studio) stays hidden after `open stack`; the runner shows it (`SQ.ShowItem`). One that was open but hidden before the
run is hidden again after its turn. A tool whose close box only hides it (AUDIO) ends the run like any other.
Test (no window, 80 checks):
`python3 -I ~/projects/OXT-BEYOND/tests/oxt_headless.py tests/t_sequential_runner.txt`.
