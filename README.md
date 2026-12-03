# LIB_GIF

Everything about GIFs in the LIB_ARRAY: how we read them, show them and save them (ABOUT.md), and the
GIF Log maker, a repeatable tool that plays our games and the raylib examples hidden and records each one as a
short GIF, with a page to look at them all.

- `ABOUT.md`              every way we read, show and save GIFs, by engine, with where to find each
- `python/gif_log.py`     the GIF Log maker (moved here from xtalk_py's tools/gif_gallery.py)
- `settings/`             one settings file a gallery: which lists, seconds, frames a second, width, the play
- `GIF_LOGS/`             what it records: one folder a run, GIF_LOG_<MM_DD_YYYY>-NNNN (local only, never in git)

Licence: the Python tool is MIT (`python/LICENSE`); any xTalk library here is GPL-3.0 (`LICENSE`), as our other LIBs.
Copyright (c) 2026 xAction.
