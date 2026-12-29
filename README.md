# LIB_GIF

Our GIF tools: a recorder that plays games and 3D examples unseen and saves each as a short GIF, and a gallery of games played by hand.

<!-- PICTURE SLOT: a grid of thumbnails from the hand-played gallery -->

**You need:** Nothing to look at the gallery. To record: WSL or Linux, ffmpeg, and xtalk_py (with its Python environment set up), LIB_GAMES, LIB_CONFIG, LIB_BAT and raylib-xtalk (in a folder named `xt3D_Raylib_Livecode_Bridge`) under `~/projects`.

**Start it:**
1. Look first: open `GIF_LOGS/GIF_HAND_12_11_2026-0002_TRIMMED/README.md`.
2. To record, put the repos above under `~/projects` and set up xtalk_py.
3. Run `LIB_BAT/gif_log.sh check_small`; the page appears in `LIB_GIF/GIF_LOGS/`.

**Ask or report:** [Issues](https://github.com/OXTBox/LIB_GIF/issues) for bugs, [Discussions](https://github.com/orgs/OXTBox/discussions) for questions.

---

## More about this project

Everything about GIFs in the LIB_ARRAY: how we read them, show them and save them (ABOUT.md), and the
GIF Log maker, a repeatable tool that plays our games and the raylib examples hidden and records each one as a
short GIF, with a page to look at them all.

- `PLAN_VISUAL_HISTORY.md` the plan: pages by kind, tools recorded, history across logs, hand-picks for online
- `ABOUT.md`              every way we read, show and save GIFs, by engine, with where to find each
- `python/gif_log.py`     the GIF Log maker (moved here from xtalk_py's tools/gif_gallery.py)
- `python/hand_gallery.py` a gallery page from a Sequential Runner log (the owner's own recordings); `--trim` cuts
                         the warm-up before the first key or click without compressing again
- `python/small_gifs.py`  half-size copies of a whole log, with a page to judge them on; `--nodither_64_12fps some.gif` makes a
                         full-size copy of one GIF or video in fewer bytes (64 colours, no dithering, 12.5 pictures a second)
- `tags/hand_names.txt`   recordings that show another game than their file name says
- `settings/`             one settings file a gallery: which lists, seconds, frames a second, width, the play
                         (`game_play: replay` + `runs:` = the owner's own key presses from a Sequential Runner log)
- `tags/game_styles.txt`  every game's styles (road, ball, ...): the pages by style; a draft for the owner to correct
- `recipes/`              a recording recipe a tool (keys, clicks, a check of its state); TOOLS.txt = the list
- `tests/same_twice.sh`   records the same settings twice and compares every GIF (7 of 7 the same, 2 Dec)
- `GIF_LOGS/`             what it records: one folder a run, GIF_LOG_<MM_DD_YYYY>-NNNN (local only, never in git),
                         except the owner's picks: **GIF_LOGS/GIF_HAND_12_11_2026-0002_TRIMMED, our games and tools played by
                         hand (75 GIFs, 23 MB): open its README.md here, or index.html in a browser**

Run it: `LIB_BAT/gif_log.bat check_small` (Windows) or `LIB_BAT/gif_log.sh check_small` (WSL); no name = the
Giant GIF Gallery settings (all 227 raylib examples + 67 games, about half an hour). Needs ffmpeg.exe on the
Windows PATH and xtalk_py beside this folder.

Licence: the Python tool is MIT (`python/LICENSE`); any xTalk library here is GPL-3.0 (`LICENSE`), as our other LIBs.
Copyright (c) 2026 xAction.
