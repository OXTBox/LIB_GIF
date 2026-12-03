# PLAN: a visual history of everything we make (collect, order, hand-pick)

The owner's word (2 Dec 2026, late night): "422MB is crazy. We definitely keep it here for now. I'll have to
handpick what goes online, breaking the web page gallery down to xt3d raylib categories, game styles (road,
ball, adventure, action, RPG, etc), tools we have and use will be a required recording action, create plans for
that kind of visual history collecting and ordering."

## Rules
1. **Everything recorded stays here**: `LIB_GIF/GIF_LOGS/` (never in git). Nothing goes online unless the owner
   picks it himself, one GIF at a time (step 5).
2. **Logs are never thrown away.** Each is a dated, numbered folder (`GIF_LOG_<MM_DD_YYYY>-NNNN`) with the
   settings it was made with. Over the months they become the history: the same game in December, then in March.
3. **Recording is part of the work**: a tool, game or example we change is recorded again before its work is
   called finished (step 3).
4. **Small pages, not one giant one.** No page shows more than 30 GIFs (PAGE_MAX); each page links to its neighbours.

## Where we are (2 Dec 2026)
- `GIF_LOG_12_02_2026-0001`: the first full gallery made by the GIF Log maker (the owner ran it, 19:23 to 19:48):
  227 raylib examples in 8 categories (core 49, shapes 45, shaders 36, textures 33, models 32, text 17, audio 11,
  others 4) + 67 games; 294 GIFs, 423 MB, all on one page.
- The first gallery (x1-21, made before seeds were fixed): deleted on his word.
- Tools: VectorMap recorded from its recipe (`settings/tools.txt`, log `GIF_TOOLS_...`). Vibecode3D cards record
  now; plain stacks (Project Map, Tube...) need the stack recorder (rest of f1-08).

## The steps

### Step 1. Pages by kind (tube f1-04): DONE 2 Dec late night
One log, many small pages: an index page with a card for every group (its count, its first GIF as cover) and one
page a group. `gif_log.py page` makes them all from `timings.jsonl`, so older logs get the same pages.
- **raylib (xt3d) categories**: already in the data: core, shapes, textures, text, models, shaders, audio, others.
  Core (49) and shapes (45) are split into pages of about 25 each (alphabetical).
- **Game styles**: a tags file, `LIB_GIF/tags/game_styles.txt` (game TAB styles, comma separated). A game can
  have several styles and is shown on each page. I draft it, the owner corrects it. Styles to start with (his list
  first): road, ball, adventure, action, RPG, then puzzle, maze, shooter, flight, racing, sport, arcade,
  third-person, tabletop, typing, vector, tests (Simple_Test*, demo, *_CullTest).
  A new game without a line in the file shows up on an "untagged" page and is named in the run's output.
- **Tools**: their own pages (step 3).

### Step 2. Choosing what to record (settings): DONE 2 Dec late night (`categories:`, `styles:`; example `settings/ball_and_text.txt`)
The settings file already chooses: `examples: all | names`, `games: all | names`. Add `styles: road, ball` and
`categories: shaders` so a small log ("all ball games") does not need 294 recordings. A small log is about a
minute and a few MB.

### Step 3. Tools as a required recording: recipes DONE + VectorMap recorded; the stack recorder for plain stacks to do
The tools and apps we have and use get a **recording recipe** each: a short file in `LIB_GIF/recipes/` that says
how to open the tool and what to do in front of the camera (open the stack, click this, type that, wait,
press a key), and how long to record.
- Tools to cover first (the ones he uses): Vibecode3D Library (launcher), Game Player, Project Map, Priority Tube,
  On Git or Not, HOWTO, BitEditor, iGame3D XT editor, City Editor, LIB_FACE Studio, Emitters editor (SPELL SPLAT),
  Sound editor / AUDIO window, Comfy Games, Unicode picker, xt3d bench. The list goes in `recipes/TOOLS.txt`; he
  adds or removes lines.
- Recipe format (done 2 Dec, `python/gif_log.py read_recipe`): `file:`, `seconds:`, `check:` (an xTalk
  expression read at the end, shown under the GIF: proof the play really did something), and `play:` lines
  (`<frame> hold KEY FRAMES | click X Y | move X Y | type TEXT`).
- How: the tools are xTalk stacks, so they run hidden in the Python engine the same way the games do (the xtpy
  tools: open, click, key, type), and the recorder takes the picture each frame. Where the Python engine does not
  draw a tool well enough yet, the GIF says so, and that is a finding for the Python review (x1-20) rather than a
  reason to skip the tool.
- **Required**: I add to the definition of done (LIB_SYSTEM/OPERATING_PROMPT.md, after his OK on the wording):
  "a changed tool, game or example is recorded again (`gif_log.bat` with its name) and the GIF is listed for
  review". The recording then shows up in his review list next to the change.

### Step 4. History pages (across logs)
`gif_log.py history` writes `GIF_LOGS/HISTORY.html`: every item that was recorded more than once, with its GIFs
side by side and oldest first, each labelled with its log's date. Pick an item and you see how it changed. Also:
a list of the logs (date, settings title, count, size).
Size: only GIFs that differ from the item's previous one are kept in a new log. A same-settings rerun of
something unchanged costs nothing, because its picture is byte for byte the same (proven 2 Dec). The page then
points back to the older file.

### Step 5. Hand-picking for online (only his picks)
- `LIB_GIF/picks.txt`: one line per GIF he wants online (log + item), written by him, or by a "pick" checkbox on
  the pages (the page writes nothing itself: it shows the line to paste into picks.txt).
- `gif_log.py publish` copies only the picked GIFs, re-encoded smaller (e.g. 320 wide, 10 frames a second,
  6 seconds; the settings say), into a folder with small pages ordered as in step 1. It reports the total size
  first: the target is under 25 MB a page set.
- Where it goes online is his call each time (LIB_PUBLIC, itch.io, a post). Before anything goes up:
  **raylib example pictures are CC-BY-NC** (raylib's example assets: non-commercial, with credit), so each picked
  raylib GIF gets a credit line, and none go on a page that sells something. Our own games and tools are ours
  (GPL-3.0 code, the pictures ours).

### Step 6. Ordering beyond kind (later)
Date (the history), "his favourites" (a star in picks.txt), and "best of" pages per style, made from his picks only.

## Order and size (for the tube)
| Bubble | What | Size |
|---|---|---|
| f1-04 | Step 1 pages by kind + step 2 styles/categories settings; draft tags file for his check | 90 min |
| f1-08 | Step 3 tools: recipe format, recorder for stacks, first 5 tools recorded; then the rest | 240 min |
| f1-09 | Step 3 rule: the definition-of-done line (his OK on the wording) | 15 min |
| f1-10 | Step 4 history page + keeping only GIFs that changed | 90 min |
| f1-11 | Step 5 picks + publish (smaller copies, credits, size report) | 120 min |

## His answers (2 Dec 2026, late night)
1. The old x1-21 gallery: "delete that": deleted.
2. The style list: "that list should do the trick".
3. Tools first: "VectorMap": recipe `recipes/VectorMap.txt`, recorded (log GIF_TOOLS_12_02_2026-0001). The list
   is `recipes/TOOLS.txt`.
