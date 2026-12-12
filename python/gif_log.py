"""gif_log.py - the GIF Log maker (LIB_GIF; was xtalk_py tools/gif_gallery.py, the Giant GIF Gallery x1-21).
Plays raylib examples and Vibecode3D games hidden in the Python engine (xtalk_py), records each as a short GIF,
and writes a page to look at them all, with a record of how long each took to load.

    PY=~/projects/xtalk_py/.venv/bin/python
    $PY -I python/gif_log.py settings/giant_gallery.txt          record what the settings say (a new log, or the
                                                                   unfinished newest one made with the same settings)
    $PY -I python/gif_log.py settings/giant_gallery.txt --new    always a new log
    $PY -I python/gif_log.py page GIF_LOG_12_02_2026-0001        the page + TIMINGS.md again from what is recorded
                                                                   (the index ends with the biggest-GIFs list)
    $PY -I python/gif_log.py list                                the logs there are, and how far each got
    $PY -I python/gif_log.py shrink GIF_LOG_12_02_2026-0001      a SHRUNK copy of a log (GIF_LOG_..._SHRUNK);
                                                                   the log itself is never changed

The settings file (plain "key: value" lines, # notes) says everything a run does, so the same settings give the
same GIFs every time (game time is fixed at 1/60 s a frame and every random seed is fixed). See
settings/giant_gallery.txt for every key.

Every run makes (or carries on) one folder in GIF_LOGS/ named <output>_<MM_DD_YYYY>-NNNN (output: GIF_LOG unless the
settings say otherwise), NNNN counting up over all logs of that name. Inside: settings.txt (the settings it was made with), examples/<category>/<name>.gif, games/<name>.gif,
timings.jsonl (one line an item), index.html, TIMINGS.md, and DONE when every item has its GIF (until then the next
run with the same settings carries on and tries again what failed).
GIF_LOGS/ is never in git: raylib's example pictures are CC-BY-NC, and a full log is about 400 MB.

How a recording is made
- Every item runs in its own process (a hang or crash costs one item). Its frames go straight into ffmpeg.exe
  (Windows; found on the PATH, or XTALK_FFMPEG) through a pipe: two-pass palette, scaled to the width, one GIF.
- Game time is steady, 1/60 s a frame, whatever the machine does (examples: GetFrameTime/GetTime fixed; games:
  the bench's test clock). So the GIF plays at the speed of a shown window running at 60 frames a second, even
  when the hidden run is slower. The REAL speed of the Python engine is measured too ("ms a frame") and shown
  beside every GIF: above 16.7 ms a frame, a shown window would play slower than the GIF.
- Examples: recorded from their first frame, with the example play (mouse circling, a held click, arrows, Space,
  W) unless example_play is still.
- Games: wait until the game really plays: its loading screen gone (gLoadingBusy not true) and the picture not
  black and moving. Then Return and Space (title screens), the answers the settings give (Thrmnlra's questions),
  then the recording with the survey play (W held, arrows, Space taps, clicks in the middle) unless game_play is
  still.

Shrinking (f1-11, his choice 3 Dec 2026: recipe F)
- `shrink LOG` copies the log to LOG_SHRUNK and runs every GIF through Windows ImageMagick 7 (magick.exe on the
  PATH, or XTALK_MAGICK): half the size, 64 colours, no dithering, 3% colour tolerance, frames optimized. Every frame
  is kept. When the shrunk GIF comes out BIGGER (small GIFs: magick writes a colour table per frame, ~40 KB), the
  original is kept. Trial on GIF_LOG_12_02_2026-0001: 294 GIFs, 423 MB -> 73 MB, the biggest 16.4 -> 2.8 MB.
- QUALITY MAY SUFFER from this compression: some of the larger GIFs look a bit awful shrunk. That is EXPECTED: the
  aim is the smallest files. The bad ones get a one-to-one look later (by hand, or a gentler recipe per GIF).

Load times (for judging recording by hand)
- examples: start_s = process start to the first frame drawn (Python start, translating the script, loading
  its files); games: start_s = the same to xbPlayGame done, load_frames = frames until it really plays
  (load_frames / 60 = seconds in a shown window), load_s = the wall time of those frames here.
"""
import glob, json, os, re, shutil, subprocess, sys, time

T_PROC = time.perf_counter()
HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))          # LIB_GIF
XTALK_PY = os.environ.get('XTALK_PY') or os.path.expanduser('~/projects/xtalk_py')
sys.path.insert(0, XTALK_PY)
sys.path.insert(0, os.path.join(XTALK_PY, 'tools'))
LOGS = os.path.join(HERE, 'GIF_LOGS')
BRIDGE = os.path.expanduser('~/projects/xt3D_Raylib_Livecode_Bridge')
EXAMPLES = os.path.join(BRIDGE, 'examples_xt')
GAMES = os.path.expanduser('~/projects/LIB_GAMES/Vibecode3D_Games')
CONFIG_LIB = os.path.expanduser('~/projects/LIB_CONFIG/livecode/lib_config.livecodescript')
OUT = None                   # the log folder of this run (set in main)
S = {}                       # the settings of this run (read_settings)


# ------------------------------------------------------------------ settings
DEFAULTS = {'title': 'GIF Log', 'examples': 'none', 'games': 'none', 'seconds': '15', 'fps': '15', 'width': '480',
            'jobs': '2', 'timeout': '900', 'renderer': 'gpu', 'example_play': 'play', 'game_play': 'survey',
            'load_cap': '1800', 'seed': '1', 'output': 'GIF_LOG', 'tools': 'none', 'categories': 'all',
            'styles': 'all', 'neon': 'off', 'runs': 'none'}
NUMBERS = {'seconds': float, 'fps': int, 'width': int, 'jobs': int, 'timeout': int, 'load_cap': int, 'seed': int}


def read_settings(path):
    """the settings file: key: value lines; 'answers <Game>: frame text | frame text ...' (\\n = Return)"""
    d = dict(DEFAULTS)
    d['answers'] = {}
    for n, line in enumerate(open(path, encoding='utf-8'), 1):
        line = line.split('#', 1)[0].rstrip()
        if not line.strip():
            continue
        if ':' not in line:
            raise SystemExit('%s line %d: not "key: value": %s' % (path, n, line))
        k, v = line.split(':', 1)
        game, k, v = k.strip(), k.strip().lower(), v.strip()
        if k.startswith('answers '):
            steps = []
            for part in v.split('|'):
                part = part.strip()
                at, _, text = part.partition(' ')
                steps.append((int(at), text.replace('\\n', '\n')))
            d['answers'][game.split(None, 1)[1].strip()] = steps
        elif k in DEFAULTS:
            d[k] = v
        else:
            raise SystemExit('%s line %d: unknown key %r (keys: %s, answers <Game>)' % (path, n, k, ', '.join(DEFAULTS)))
    for k, f in NUMBERS.items():
        d[k] = f(d[k])
    for k, ok in (('renderer', ('gpu', 'cpu')), ('example_play', ('play', 'still')), ('game_play', ('survey', 'still', 'replay')),
                  ('neon', ('on', 'off'))):
        if d[k] not in ok:
            raise SystemExit('%s: %s must be one of %s' % (path, k, ', '.join(ok)))
    if d['runs'] != 'none':
        d['runs'] = os.path.join(HERE, os.path.expanduser(d['runs']))
        if not os.path.isdir(d['runs']):
            raise SystemExit('%s: no Sequential Runner log %s' % (path, d['runs']))
    elif d['game_play'] == 'replay':
        raise SystemExit('%s: game_play replay needs runs: <a Sequential Runner log folder>' % path)
    return d


def names_of(value, every):
    """'all', 'none', or names (commas); category/name also works for examples"""
    v = value.strip()
    if v.lower() == 'none' or not v:
        return []
    if v.lower() == 'all':
        return every()
    return [os.path.basename(x.strip()) for x in v.split(',') if x.strip()]


def log_folders(stem='*'):
    """the logs named <stem>_<MM_DD_YYYY>-NNNN, oldest number first (stem * = every log)"""
    pat = os.path.join(LOGS, stem + '_[0-9][0-9]_[0-9][0-9]_[0-9][0-9][0-9][0-9]-[0-9][0-9][0-9][0-9]')
    return sorted((p for p in glob.glob(pat) if os.path.isdir(p)), key=lambda p: (os.path.basename(p)[:-16], int(p[-4:])))


def new_log_folder():
    last = max([int(p[-4:]) for p in log_folders(S['output'])] + [0])
    path = os.path.join(LOGS, '%s_%s-%04d' % (S['output'], time.strftime('%m_%d_%Y'), last + 1))
    os.makedirs(path)
    return path


def choose_log(settings_text, force_new):
    """the newest log when it is unfinished and was made with the same settings; otherwise a new one"""
    folders = log_folders(S['output'])
    if folders and not force_new:
        last = folders[-1]
        try:
            same = open(os.path.join(last, 'settings.txt'), encoding='utf-8').read() == settings_text
        except OSError:
            same = False
        if same and not os.path.exists(os.path.join(last, 'DONE')):
            return last, False
    return new_log_folder(), True


# ------------------------------------------------------------------ the recorder
def find_ffmpeg():
    if os.environ.get('XTALK_FFMPEG'):
        return os.environ['XTALK_FFMPEG']
    p = shutil.which('ffmpeg')
    if p:
        return p
    try:
        r = subprocess.run(['cmd.exe', '/c', 'where', 'ffmpeg'], capture_output=True, text=True, timeout=20,
                           cwd='/mnt/c')
        for line in r.stdout.splitlines():
            if line.strip().lower().endswith('.exe'):
                return subprocess.run(['wslpath', '-u', line.strip()], capture_output=True, text=True).stdout.strip()
    except (OSError, subprocess.SubprocessError):
        pass
    raise SystemExit('no ffmpeg found: put one on the PATH, or XTALK_FFMPEG=/path/to/ffmpeg(.exe)')


class Gif:
    """frames in (RGBA bytes), one GIF out; the size is fixed by the first frame (others are left out, counted)"""

    def __init__(self, path, fps, width, fit=False):
        self.path, self.fps, self.width, self.fit = path, fps, width, fit
        self.p, self.size, self.n, self.wrong, self.fitted = None, None, 0, 0, 0

    def add(self, w, h, data):
        if self.p is None:
            self.size = (w, h)
            os.makedirs(os.path.dirname(self.path), exist_ok=True)
            scale = 'scale=%d:-2:flags=lanczos,' % self.width if self.width and self.width < w else ''
            vf = ('format=rgb24,%ssplit[a][b];[a]palettegen=stats_mode=diff[p];'
                  '[b][p]paletteuse=dither=bayer:bayer_scale=4:diff_mode=rectangle' % scale)
            self.out = open(self.path + '.part', 'wb')
            self.p = subprocess.Popen([find_ffmpeg(), '-loglevel', 'error', '-f', 'rawvideo', '-pix_fmt', 'rgba',
                                       '-s', '%dx%d' % (w, h), '-r', str(self.fps), '-i', '-', '-vf', vf,
                                       '-loop', '0', '-f', 'gif', '-'], stdin=subprocess.PIPE, stdout=self.out,
                                      cwd='/mnt/c' if os.path.isdir('/mnt/c') else None)
        if (w, h) != self.size and self.fit:             # a stack that changed size: its picture in the first
            import numpy as np                            # frame's size, top left, black around (not dropped)
            W, H = self.size
            a = np.frombuffer(data, np.uint8).reshape(h, w, 4)
            out = np.zeros((H, W, 4), np.uint8)
            out[:, :, 3] = 255
            out[:min(h, H), :min(w, W)] = a[:min(h, H), :min(w, W)]
            data, self.fitted = out.tobytes(), self.fitted + 1
        elif (w, h) != self.size:
            self.wrong += 1
            return
        self.p.stdin.write(data)
        self.n += 1

    def close(self):
        if self.p is None:
            return 0
        self.p.stdin.close()
        try:
            self.p.wait(timeout=300)
        except subprocess.TimeoutExpired:
            self.p.kill()
        self.out.close()
        if self.p.returncode == 0 and self.n:
            os.replace(self.path + '.part', self.path)
            return os.path.getsize(self.path)
        return 0


def screen_bytes(rl, ffi, img_fn):
    """the window's picture now: (w, h, RGBA bytes)"""
    img = img_fn()
    try:
        return img.width, img.height, bytes(ffi.buffer(img.data, img.width * img.height * 4))
    finally:
        rl.UnloadImage(img) if hasattr(rl, 'UnloadImage') else rl.unload_image(img)


def gpu_env(env, cpu):
    """tools/gpu.sh in Python: the graphics card under WSL (Mesa d3d12), unless --cpu"""
    if not cpu and os.path.exists('/dev/dxg') and glob.glob('/usr/lib/*/dri/d3d12_dri.so'):
        env['GALLIUM_DRIVER'] = 'd3d12'
        env.setdefault('MESA_D3D12_DEFAULT_ADAPTER_NAME', 'NVIDIA')
    return env


def renderer():
    return 'GPU (d3d12)' if os.environ.get('GALLIUM_DRIVER') == 'd3d12' else 'CPU'


def pct(ms, q):
    ms = sorted(ms)
    return round(ms[min(len(ms) - 1, int(len(ms) * q))], 2) if ms else 0


# ------------------------------------------------------------------ one example
def example_play(frames, w=800, h=450):
    """a little play for an example: keys (key, from, to) and mouse (x, y, from, to, button) as run() takes them"""
    import math
    keys = [(262, 120, 179), (263, 200, 259), (265, 380, 419), (264, 440, 479), (32, 540, 540), (32, 660, 660),
            (32, 780, 780), (87, 600, 640)]
    mouse = []
    for f in range(0, frames, 4):
        a = f / 120.0
        mouse.append((int(w / 2 + w * 0.3 * math.cos(a)), int(h / 2 + h * 0.3 * math.sin(a)), f, f, None))
    for a, b in ((300, 360), (480, 482), (720, 722)):
        x, y = mouse[a // 4][:2]
        mouse.append((x, y, a, b, 0))
    mouse.sort(key=lambda m: (m[2], m[4] is not None))
    return [k for k in keys if k[1] < frames], mouse


def one_example(name, seconds, fps, width, still):
    import random
    import run_example_xt as R
    from xtalk import xt3d
    random.seed(S['seed'])
    E = xt3d.load()                                       # the xt3d_ table every runtime installs (cached)
    real_init = E['xt3d_inithidden']

    def init_seeded(*a):                                  # raylib seeds itself from the clock in InitWindow
        r = real_init(*a)
        import raylib
        raylib.rl.SetRandomSeed(S['seed'])
        return r
    E['xt3d_inithidden'] = init_seeded

    def draw_fps(*a):                                     # the FPS counter shows game time (the GIF's 60 a second),
        import raylib                                     # not this machine's real speed (that is beside the GIF)
        x, y = (int(float(v)) if str(v).strip() else 0 for v in (list(a) + [0, 0])[:2])
        raylib.rl.DrawText(b'60 FPS', x, y, 20, (0, 158, 47, 255))     # raylib's DrawFPS: LIME at 30 and above
        return ''
    E['xt3d_drawfps'] = draw_fps
    src = R.find(name)
    cat = os.path.basename(os.path.dirname(src))
    frames = int(seconds * 60)
    every = max(1, round(60 / fps))
    gif = Gif(os.path.join(OUT, 'examples', cat, name + '.gif'), round(60 / every), width)
    first = {}
    from raylib import ffi

    def grab(f, rl):
        if 'f' not in first:
            first['f'] = time.perf_counter()
        if 0 <= f < frames and f % every == 0:
            gif.add(*screen_bytes(rl, ffi, rl.LoadImageFromScreen))
    keys, mouse = ((), ()) if still else example_play(frames)
    work = os.path.join(OUT, '_work', name)
    try:
        r = R.run(src, frames, set(), work, keys, mouse, quiet=True, grab=grab)
    finally:
        size = gif.close()
        shutil.rmtree(work, ignore_errors=True)
    return {'kind': 'example', 'name': name, 'category': cat,
            'start_s': round(first.get('f', time.perf_counter()) - T_PROC, 2),
            'frames': r['frames'], 'gif_frames': gif.n, 'wrong_size': gif.wrong, 'gif_bytes': size,
            'size': list(gif.size or ()), 'ms_median': round(r['ms_median'], 2), 'ms_p90': pct(r.get('all_ms', []), .9),
            'errors': len(r['errors']), 'first_error': ' '.join(str(x) for x in r['errors'][0])[:300] if r['errors'] else '',
            'renderer': renderer(), 'gif': os.path.relpath(gif.path, OUT) if size else ''}


# ------------------------------------------------------------------ one game
def survey_keys(i):
    """the games survey's play, i = frames since the recording began"""
    k = []
    if i % 60 == 30:
        k.append(32)                     # Space
    k.append(ord('w'))
    if 60 <= i < 90:
        k.append(65361)
    if 180 <= i < 210:
        k.append(65363)
    return k


def run_gifs():
    """game -> the runner log's GIFs of it, in order; tags/hand_names.txt names the ones of another game"""
    right, out = {}, {}
    names = os.path.join(HERE, 'tags', 'hand_names.txt')
    if os.path.isfile(names):
        for line in open(names, encoding='utf-8'):
            if '\t' in line and not line.startswith('#'):
                k, v = line.strip().split('\t')
                right[k] = v
    for gif in sorted(glob.glob(os.path.join(S['runs'], '[0-9][0-9]_*_[0-9][0-9].gif'))):
        b = os.path.basename(gif)
        game = right.get('%s/%s' % (os.path.basename(S['runs'].rstrip('/')), b), b[3:-7])
        out.setdefault(game, []).append(gif)
    return out


def replay(name):
    """the owner's own play of a game, from a Sequential Runner log (runs:): (frames, [(from, to, key code)]) of the
    first recording that has a GIF; frames count from the recording's start, 60 a second. A held key repeats: an arrow
    logs "down, up" a few ms apart each time (that up is not real), a letter only downs. So a key is held from its
    first down to its first real up; one whose up was lost is held while its repeats last."""
    for gif in run_gifs().get(name, []):
        item, no = os.path.basename(gif)[:-4].rsplit('_', 1)
        head = open(os.path.join(S['runs'], item + '.txt'), encoding='utf-8').read()
        on = re.search(r'^(\d+)\t# recording %d on' % int(no), head, re.M)
        if on:
            break
    else:
        return None                                      # no recording of this game: the survey play instead
    on = int(on[1])
    off = re.search(r'^(\d+)\t# recording %d ended' % int(no), head, re.M)
    text = open(gif[:-4] + '.txt', encoding='utf-8').read()
    ev = [(int(m[1]) - on, m[2] == 'down', int(m[3])) for m in re.finditer(r'^(\d+)\tkey (down|up) (\d+)', text, re.M)]
    end = int(off[1]) - on if off else max([e[0] for e in ev] + [0]) + 500
    holds = []
    for code in sorted({e[2] for e in ev}):
        mine = [e for e in ev if e[2] == code]
        since = last = None if mine[0][1] else 0         # held since; its last down (up first: held from the start)
        for n, (at, down, _) in enumerate(mine):
            if down:
                if since is not None and at - last > 700:   # the up was lost: this is a new press
                    holds.append((since, last + 100, code))
                    since = None
                if since is None:
                    since = at
                last = at
            elif since is not None:
                if at - last <= 6 and n + 1 < len(mine) and mine[n + 1][0] - at < 700:
                    continue                             # a repeat's up: another down, or the real up, follows
                holds.append((since, at, code))
                since = None
        if since is not None:
            holds.append((since, min(end, last + 600), code))

    def f(ms):
        return round(ms * 60 / 1000)
    return f(end), [(f(a), max(f(a) + 2, f(b)), c) for a, b, c in sorted(holds)]


# ------------------------------------------------------------------ tools: a recipe each (recipes/<Name>.txt)
RECIPES = os.path.join(HERE, 'recipes')
PROJECTS = os.path.expanduser('~/projects')
KEYNAMES = {'left': 65361, 'up': 65362, 'right': 65363, 'down': 65364, 'return': 65293, 'enter': 65293,
            'space': 32, 'escape': 65307, 'tab': 65289, 'backspace': 65288, 'plus': ord('+'), 'minus': ord('-')}


def all_tools():
    return sorted(os.path.splitext(os.path.basename(p))[0] for p in glob.glob(os.path.join(RECIPES, '*.txt'))
                  if not os.path.basename(p).startswith(('_', 'TOOLS')))


def key_code(k):
    k = k.strip()
    if k.lower() in KEYNAMES:
        return KEYNAMES[k.lower()]
    if len(k) == 1:
        return ord(k.lower())
    raise SystemExit('recipe: unknown key %r (a letter, a digit, or %s)' % (k, ', '.join(KEYNAMES)))


def read_recipe(name):
    """recipes/<name>.txt: file: (a Vibecode3D card, played through the bench host) OR stack: (an ordinary stack:
       .livecode / .oxtstack / .livecodescript, or a harvest folder), seconds:, and play: lines (frame of the
       recording, then what):
         play: 0 hold Left 90         a key held for 90 frames (a tap: 4 frames); hold shift N = Shift held down
         play: 200 click 360 270      a click there (a card: the window is 720 x 540; a stack: its own card size)
         play: 200 click button "Go"  a click on that control's middle (stacks and cards)
         play: 260 move 100 100       the mouse goes there
         play: 300 type hello         typed, a key a frame
       stacks only:
         play: 400 drag 100 100 300 200 30   pressed at the first point, moved to the second in 30 frames, let go
         play: 500 down 100 100 / up 120 100  the mouse pressed / let go there
         play: 600 wheel 300 200 2    the wheel turned there (2 notches up; -2 down)
         play: 700 right 300 200      a right click there
       args: the stack's command line ($1 $2 ...; words), e.g. a game's name for the Game Player
       engine: specialFolderPath("engine"), where the program "is installed" (default: the stack file's folder,
               as in the IDE), e.g. V:/Program Files (x86)/Vibecode3D for the Library's installed games
       settle: frames a stack runs before the recording (default 30: it opens, sizes itself, draws)
       menu: frames a popup menu the stack shows stays open in the recording (default 60), then it closes with no
             pick; play lines in those frames are skipped (the handler that showed it waits, as in LiveCode)
       check: an xTalk expression read at the end (the tool's own state), kept in timings.jsonl and on the page"""
    path = os.path.join(RECIPES, name + '.txt')
    d = {'name': name, 'holds': [], 'clicks': {}, 'moves': {}, 'types': {}, 'seconds': None, 'downs': {},
         'ups': {}, 'wheels': {}, 'rights': {}, 'drags': [], 'shift': [], 'settle': 30, 'menu': 60}
    for n, line in enumerate(open(path, encoding='utf-8'), 1):
        line = line.split('#', 1)[0].rstrip()
        if not line.strip():
            continue
        k, _, v = line.partition(':')
        k, v = k.strip().lower(), v.strip()
        if k in ('file', 'stack'):
            d[k] = os.path.expanduser(v) if os.path.isabs(os.path.expanduser(v)) else os.path.join(PROJECTS, v)
        elif k == 'seconds':
            d['seconds'] = float(v)
        elif k in ('settle', 'menu'):
            d[k] = int(v)
        elif k in ('title', 'what', 'check', 'engine', 'args'):
            d[k] = v
        elif k == 'play':
            w = v.split()
            at, what = int(w[0]), w[1].lower()
            try:
                if what == 'hold' and w[2].lower() == 'shift':
                    d['shift'].append((at, at + int(w[3]) if len(w) > 3 else at + 4))
                elif what == 'hold':
                    d['holds'].append((at, at + int(w[3]) if len(w) > 3 else at + 4, key_code(w[2])))
                elif what == 'click' and not w[2].lstrip('-').isdigit():
                    d['clicks'][at] = v.split(None, 2)[2]          # a control: its middle, found when clicked
                elif what in ('click', 'move', 'down', 'up', 'right'):
                    d[what + 's'][at] = (int(w[2]), int(w[3]))
                elif what == 'drag':
                    d['drags'].append((at, int(w[6]) if len(w) > 6 else 20, (int(w[2]), int(w[3])),
                                       (int(w[4]), int(w[5]))))
                elif what == 'wheel':
                    d['wheels'][at] = (int(w[2]), int(w[3]), float(w[4]) if len(w) > 4 else 1)
                elif what == 'type':
                    d['types'][at] = v.split(None, 2)[2] if len(w) > 2 else ''
                else:
                    raise ValueError
            except (ValueError, IndexError):
                raise SystemExit('%s line %d: play: <frame> hold|click|move|type|drag|down|up|wheel|right ...'
                                 % (path, n))
        else:
            raise SystemExit('%s line %d: unknown key %r (title, what, file, stack, seconds, settle, check, play)'
                             % (path, n, k))
    if ('file' in d) == ('stack' in d):
        raise SystemExit('%s: give file: (a Vibecode3D card) or stack: (an ordinary stack), one of them' % path)
    if 'file' in d and not os.path.isfile(d['file']):
        raise SystemExit('%s: file not found: %s' % (path, d['file']))
    if 'stack' in d and not os.path.exists(d['stack']):
        raise SystemExit('%s: stack not found: %s' % (path, d['stack']))
    if 'file' in d and (d['downs'] or d['ups'] or d['wheels'] or d['rights'] or d['drags'] or d['shift']):
        raise SystemExit('%s: drag, down, up, wheel, right and hold shift are for stack: recipes' % path)
    return d


# ------------------------------------------------------------------ plain stacks (stack: recipes)
def check_eval(rt, expr):
    """a recipe's check: the expression as the card's script sees it, every global visible (as xtpy's eval)"""
    from xtalk.interp import Frame
    from xtalk.stack.runtime import ObjInterp
    o = rt.default_stack.current
    c = rt.ctx.get(id(o)) or ObjInterp(rt, o)
    fr = Frame([])
    fr.globals.update(rt.G.keys())
    return str(c.eval(expr, fr))[:300]


def harvest_folder(name):
    return os.path.join(OUT, '_work', 'harvest_' + name)


def win_path(p):
    """a WSL path as LiveCode on Windows reads it (//wsl$/<distro>/...); a Windows path stays"""
    if p.startswith('/mnt/') and len(p) > 6 and p[6] in '/':
        return p[5].upper() + ':' + p[6:]
    return '//wsl$/%s%s' % (os.environ.get('WSL_DISTRO_NAME', 'Ubuntu'), p)


def harvest(name, recipe):
    """a stack file -> a fresh harvest in the log's _work folder (lcmcp harvest, LiveCode reads it; the stack's
    own handlers do not run). One at a time: lcmcp is shared. A harvest folder in the recipe is used as it is."""
    src = recipe['stack']
    if os.path.isfile(os.path.join(src, 'manifest.json')):
        return src
    out = harvest_folder(name)
    shutil.rmtree(out, ignore_errors=True)
    os.makedirs(os.path.dirname(out), exist_ok=True)
    lcmcp = os.path.join(PROJECTS, 'LIB_MCP', 'tools', 'lcmcp')
    try:
        p = subprocess.run([lcmcp, '--standalone', 'harvest', win_path(src), out], capture_output=True, text=True,
                           timeout=180)
        ok = p.returncode == 0 and os.path.isfile(os.path.join(out, 'manifest.json'))
        why = '' if ok else (p.stdout + p.stderr).strip().splitlines()[-1:] or ['lcmcp gave nothing']
    except (OSError, subprocess.SubprocessError) as e:
        ok, why = False, [str(e)]
    if not ok:
        print('harvest of %s failed: %s' % (name, why[0]), flush=True)
        return None
    return out


ARROW_NAMES = {65361: 'left', 65362: 'up', 65363: 'right', 65364: 'down'}
TYPED = {32: ' ', 65293: '\n', 65289: '\t', 65288: '\b'}


def stack_key(rt, code):
    """a key pressed in a stack, the way the window sends it: rawKeyDown, then keyDown (a character) or arrowKey"""
    if code in TYPED or 32 < code < 127:
        rt.type_char(TYPED.get(code, chr(code)))
    elif not rt.raw_key(code) and code in ARROW_NAMES:
        rt.special_key(ARROW_NAMES[code])


def one_stack(name, fps, width, recipe):
    """an ordinary stack (Project Map, Priority Tube, ...) opened hidden from its harvest, played by its recipe.
    Reads go to the real files (it shows today's board); writes stay in the log's _work folder."""
    import random
    import numpy as np
    import bench_xt3d as B
    from xtalk import interp
    from xtalk.interp import Interp
    from xtalk.stack import StackRuntime
    from xtalk.stack.view import View, rl
    random.seed(S['seed'])
    Interp.CATCH_LOG = []
    r = {'kind': 'tool', 'name': name, 'category': 'tools', 'stack': True, 'renderer': renderer()}
    src = recipe['stack']
    folder = src if os.path.isfile(os.path.join(src, 'manifest.json')) else harvest_folder(name)
    if not os.path.isfile(os.path.join(folder, 'manifest.json')):
        r['crash'] = 'no harvest of %s (lcmcp harvest failed: is LiveCode there?)' % src
        return r
    real = json.load(open(os.path.join(folder, 'manifest.json'), encoding='utf-8')).get('sourceFile') \
        if folder == src else win_path(src)
    files = os.path.join(OUT, '_work', 'files_' + name)
    shutil.rmtree(files, ignore_errors=True)
    os.makedirs(files)
    interp.ARGS[:] = recipe.get('args', '').split()       # the command line ($1, $2 ...)
    rt = StackRuntime(folder, files_dir=files, real_folders=True)
    if real:
        rt.harvest.main.filename = real                   # the stack finds its own folder (board.txt, items.txt)
    rt.start_programs = False                             # shell() and launch start nothing
    # the person's own saved settings (glow, volumes, window size) are not seen: see standard_settings
    for f in glob.glob(os.path.join(rt.host.folders['documents'], 'My Games', 'Vibecode3D', 'Config', '*.txt')):
        rt.host.gone.add(os.path.abspath(rt.host.write_path(f)))
    rt.host.folders['engine'] = recipe.get('engine') or (os.path.dirname(src) if folder != src else
                                                           os.path.dirname(str(real or '').replace('\\', '/')))
    clock = {'ms': B.START_MS}

    def test_clock():
        clock['ms'] = max(clock['ms'] + B.READ_MS, B.START_MS + rt.clock)
        return clock['ms']
    interp.CLOCK[0] = test_clock
    v = View(rt, hidden=True)
    v.panel = False                                       # no script-error box in the picture (errors: the row)
    every = max(1, round(60 / fps))
    gif = Gif(os.path.join(OUT, 'tools', name + '.gif'), round(60 / every), width, fit=True)
    rec_frames = int((recipe['seconds'] or S['seconds']) * 60)
    ms, lit = [], []
    def remake_if_resized():
        """a hidden window that changes size keeps drawing into its first size (nothing shows: Face Studio and the
        energy editor size themselves in preOpenStack): a new hidden window at the stack's own size"""
        nonlocal v
        stk = rt.default_stack
        try:
            want = (int(stk.width), int(stk.height))
        except (TypeError, ValueError):
            return
        if want[0] > 0 and want[1] > 0 and (want != tuple(v.base_size[:2]) or
                                            want != (rl.get_screen_width(), rl.get_screen_height())):
            v.close()
            stk.size = list(want)
            v = View(rt, hidden=True)
            v.panel = False
            r['window_remade'] = r.get('window_remade', 0) + 1
    try:
        rt.open()
        remake_if_resized()
    except Exception as e:                                # noqa: BLE001
        r['crash'] = '%s: %s' % (type(e).__name__, e)
    r['start_s'] = round(time.perf_counter() - T_PROC, 2)
    mouse = (0, 0)
    drag_at = {}                                          # frame -> ('down'|'move'|'up', (x, y))
    for at, n, (x1, y1), (x2, y2) in recipe['drags']:
        drag_at[at] = ('down', (x1, y1))
        for k in range(1, n + 1):
            drag_at[at + k] = ('move', (round(x1 + (x2 - x1) * k / n), round(y1 + (y2 - y1) * k / n)))
        drag_at[at + n + 1] = ('up', (x2, y2))
    held, down_on = [], None
    total = recipe['settle'] + rec_frames
    st = {'i': 0, 'prev': None, 'changed': 0, 'menus': 0, 'clicking': False}

    def draw_grab(tick):
        """one frame drawn (menus and dialogs too: the panel is off), grabbed when it is a GIF frame"""
        rec = st['i'] - recipe['settle']
        t = time.perf_counter()
        rl.begin_drawing()
        v.draw_card()
        v.draw_panel()
        shot = screen_bytes(rl, rl.ffi, rl.load_image_from_screen) if rec >= 0 and rec % every == 0 else None
        rl.end_drawing()
        if tick:
            rt.tick(B.FRAME_MS)
        if rec >= 0:
            ms.append((time.perf_counter() - t) * 1000)
        if shot:
            gif.add(*shot)
            px = np.frombuffer(shot[2], np.uint8).reshape(-1, 4)[:, :3]
            lit.append(float(np.count_nonzero(px.max(axis=1) > 24)) / max(1, len(px)))
            if st['prev'] is not None and (st['prev'].shape != px.shape or bool(np.any(st['prev'] != px))):
                st['changed'] += 1
            st['prev'] = px
        st['i'] += 1

    def menu_shown(items, x, y):
        """a script shows a popup menu (its handler waits): recorded open for recipe menu: frames, then closed
        with no pick. The recipe's play lines that fall in those frames are skipped (the menu has the mouse)."""
        st['menus'] += 1
        v.menu = {'items': items, 'x': x, 'y': y, 'pick': None, 'done': False}
        try:
            for _ in range(recipe['menu']):
                if st['i'] >= total:
                    break
                draw_grab(False)                          # the handler is paused: no messages, no timers
        finally:
            v.menu = None
            rt.swallow_up = False
            rt.button_down = False
            rt.pressed = None
        return None
    rt.on_menu = menu_shown

    def waited(ms):
        """`wait` inside a handler (a drag loop: repeat while the mouse is down ... wait 15 milliseconds): the time
        is recorded, a drag in progress moves on and lets go where the play says; a click lets go at once"""
        for _ in range(max(1, round(ms * 60 / 1000.0))):
            if st['i'] >= total:
                rt.button_down = False                    # the recording is over: let go, the handler ends
                return
            rec = st['i'] - recipe['settle']
            step = drag_at.get(rec, ('',))
            if step[0] in ('move', 'up'):
                rt.mouse_move(*step[1])
            if step[0] == 'up' or st['clicking']:
                rt.button_down = False
            draw_grab(False)
    rt.on_wait = waited
    try:
        while st['i'] < total:
            i = st['i']
            rec = i - recipe['settle']                    # < 0: settling, not recorded, nothing played
            if 'crash' in r:
                break
            remake_if_resized()                           # sized itself (at open, while settling, or later)
            if rec >= 0:
                now = [c for a, b, c in recipe['holds'] if a <= rec < b]
                for c in now:
                    if c not in held:
                        stack_key(rt, c)
                held = now
                rt.keys_down = {'shiftkey'} if any(a <= rec < b for a, b in recipe['shift']) else set()
                rt.held_codes = list(now) + ([65505] if rt.keys_down else [])
                for ch in recipe['types'].get(rec, ''):
                    rt.type_char(ch)
                if rec in recipe['moves']:
                    mouse = recipe['moves'][rec]
                    rt.mouse_move(*mouse)
                if rec in recipe['clicks']:
                    c = recipe['clicks'][rec]
                    if isinstance(c, str):
                        c = tuple(int(x) for x in rt.host.resolve(c).loc)
                    mouse = c
                    rt.mouse_move(*mouse)
                    st['clicking'] = True                 # a wait inside its mouseDown: the button is up already
                    try:
                        rt.click(mouse)
                    finally:
                        st['clicking'] = False
                if rec in recipe['rights']:
                    mouse = recipe['rights'][rec]
                    rt.mouse_move(*mouse)
                    o = rt.mouse_down(mouse[0], mouse[1], 3)
                    rt.mouse_up(mouse[0], mouse[1], 3, down_on=o)
                if rec in recipe['downs'] or drag_at.get(rec, ('',))[0] == 'down':
                    mouse = recipe['downs'].get(rec) or drag_at[rec][1]
                    rt.mouse_move(*mouse)
                    rt.last_down = None
                    down_on = rt.mouse_down(*mouse)
                if drag_at.get(rec, ('',))[0] == 'move':
                    mouse = drag_at[rec][1]
                    rt.mouse_move(*mouse)
                if rec in recipe['ups'] or drag_at.get(rec, ('',))[0] == 'up':
                    mouse = recipe['ups'].get(rec) or drag_at[rec][1]
                    rt.mouse_move(*mouse)
                    rt.mouse_up(mouse[0], mouse[1], down_on=down_on)
                    down_on = None
                if rec in recipe['wheels']:
                    x, y, amount = recipe['wheels'][rec]
                    mouse = (x, y)
                    rt.mouse_move(x, y)
                    o = rt.control_at(x, y)
                    if not rt.wheel(o, amount) and o is not None and o.type == 'field':
                        rt.scroll_field(o, -amount * rt.field_metrics(o)[1] * 3)
            if st['i'] < total:                           # (a menu shown just now may have used up the time)
                draw_grab(True)
            if rt.closed:
                r['closed_at'] = i
                break
    except Exception as e:                                # noqa: BLE001
        r['crash'] = '%s: %s' % (type(e).__name__, e)
    finally:
        if recipe.get('check'):
            try:
                r['check'] = check_eval(rt, recipe['check'])
            except Exception as e:                        # noqa: BLE001
                r['check'] = 'check failed: %s' % e
        size = gif.close()
        v.close()
        r['wrote'] = sorted(os.path.relpath(os.path.join(a, f), files).replace('elsewhere' + os.sep, '', 1)
                            for a, _, fs in os.walk(files) for f in fs)[:20]     # the files it saved (sandboxed)
    errs = list(rt.load_errors) + list(rt.errors)
    r.update({'frames': recipe['settle'] + rec_frames, 'load_frames': recipe['settle'], 'gif_frames': gif.n,
              'wrong_size': gif.wrong, 'fitted': gif.fitted, 'gif_bytes': size, 'size': list(gif.size or ()),
              'ms_median': pct(ms, .5), 'ms_p90': pct(ms, .9), 'errors': len(errs), 'lit_min': round(min(lit), 3) if lit else 0,
              'frames_changed': st['changed'], 'menus_shown': st['menus'],
              'first_error': ' '.join(str(x) for x in errs[0])[:300] if errs else '',
              'gif': os.path.relpath(gif.path, OUT) if size else ''})
    return r


def standard_settings(rt, folder):
    """every game is recorded with the standard settings (glow 100%, size 2, lines as drawn, the game's wipe), never
    the person's own saved ones (Documents/My Games/Vibecode3D/Config): the same pictures on every machine (f1-07).
    LIB_CONFIG, loaded before the bench asks for it, looks in an empty folder of the log instead."""
    rt.run('start using stack "%s"\nConfig.UseFolder "%s"' % (CONFIG_LIB, folder))
    if rt.eval('Config.Folder()') != folder:
        raise RuntimeError('LIB_CONFIG did not load: the saved settings would be in the pictures')


def one_game(name, seconds, fps, width, recipe=None):
    import random
    import bench_xt3d as B
    from xt3d_game_check import make_stack, HOST
    from xtalk import interp
    from xtalk.interp import Interp
    from xtalk.stack import StackRuntime
    from xtalk.stack.view import View, rl
    random.seed(S['seed'])
    Interp.CATCH_LOG = []
    w, h = 720, 540
    folder = os.path.join(OUT, '_work', 'game_' + name)
    make_stack(folder, w, h)
    rt = StackRuntime(folder, real_folders=True)
    clock = {'ms': B.START_MS}

    def test_clock():
        clock['ms'] = max(clock['ms'] + B.READ_MS, B.START_MS + rt.clock)
        return clock['ms']
    interp.CLOCK[0] = test_clock
    rt.harvest.main.filename = HOST
    rt.G['gxbviewrect'] = '0,0,%d,%d' % (w, h)
    rt.G['gnomouse'] = 'true'
    # neon: the xt3d bench's glow pass (tube f1-06, a shader): off pins the picture as before it existed
    rt.G['gneonoff'] = 'false' if S['neon'] == 'on' else 'true'
    rt.start_programs = False
    v = View(rt, hidden=True)
    rt.open()
    standard_settings(rt, os.path.join(folder, 'config'))
    card = rt.default_stack.children[0]
    r = {'kind': 'tool' if recipe else 'game', 'name': name, 'category': 'tools' if recipe else 'games',
         'renderer': renderer() + (' + xt3d neon shader' if S['neon'] == 'on' else '')}
    mouse = (w // 2, h // 2)
    if recipe and recipe['seconds']:
        seconds = recipe['seconds']
    played = None
    if S['game_play'] == 'replay' and not recipe:
        got = replay(name)
        if got:
            frames, played = got
            seconds = frames / 60.0
            r['replay'] = ('your keys, %d presses' % len(played) if played else
                           'no keys in your recording (mouse only?): the usual play')
        else:
            r['replay'] = 'no recording of yours: the usual play'
    every = max(1, round(60 / fps))
    gif = Gif(os.path.join(OUT, 'tools' if recipe else 'games', name + '.gif'), round(60 / every), width)
    try:
        if recipe:
            rt.message(card, 'xbPlayFile', [recipe['file'], name])
        else:
            rt.message(card, 'xbPlayGame', [name])
    except Exception as e:                                # noqa: BLE001
        r['crash'] = '%s: %s' % (type(e).__name__, e)
    r['start_s'] = round(time.perf_counter() - T_PROC, 2)
    held, state, prev = [], 'loading', None
    still_n, i, rec, ms = 0, 0, 0, []
    t_load = time.perf_counter()
    rec_frames = int(seconds * 60)
    try:
        while 'crash' not in r:
            if state == 'loading':
                now = []
            elif state == 'title':                        # Return, then Space: past a title screen
                j = i - r['load_frames']
                now = [65293] if j in (2, 3) else [32] if j in (8, 9) else []
                for at, text in S['answers'].get(name, ()):   # a game that asks questions first, not recorded
                    if j == at:
                        for ch in text:
                            rt.type_char(ch)

            else:
                if recipe:
                    now = [c for a, b, c in recipe['holds'] if a <= rec < b]
                    for ch in recipe['types'].get(rec, ''):
                        rt.type_char(ch)
                    mouse = recipe['moves'].get(rec, mouse)
                else:
                    now = survey_keys(rec) if S['game_play'] == 'survey' else []
                    if played:
                        now = sorted({c for a, b, c in played if a <= rec < b})
            for c in now:
                if c not in held:
                    rt.raw_key(c)
            held = now
            rt.test_keys = list(now)
            rt.held_codes, rt.keys_down, rt.buttons_down = list(now), set(), set()
            if recipe and state == 'play' and rec in recipe['clicks']:
                mouse = recipe['clicks'][rec]
                if isinstance(mouse, str):                # a control by name: its middle
                    mouse = tuple(int(x) for x in rt.host.resolve(mouse).loc)
                rt.mouse_move(*mouse)
                rt.mouse_down(mouse[0], mouse[1], 1)
                rt.mouse_up(mouse[0], mouse[1], 1)
            rt.mouse_move(*mouse)
            if state == 'play' and rec % 90 == 45 and S['game_play'] == 'survey' and not recipe:
                rt.mouse_down(w // 2, h // 2, 1)
                rt.mouse_up(w // 2, h // 2, 1)
            t = time.perf_counter()
            rl.begin_drawing()
            v.draw_card()
            rl.rl_draw_render_batch_active()
            shot = None
            if state == 'play' and rec % every == 0:
                shot = screen_bytes(rl, rl.ffi, rl.load_image_from_screen)
            elif state == 'loading' and i % 10 == 0:
                shot = screen_bytes(rl, rl.ffi, rl.load_image_from_screen)
            rl.end_drawing()
            rt.tick(B.FRAME_MS)
            if state == 'play':
                ms.append((time.perf_counter() - t) * 1000)
            if shot and state == 'play':
                gif.add(*shot)
            elif shot:                                    # loading: is it playing yet?
                import numpy as np
                px = np.frombuffer(shot[2], np.uint8).reshape(-1, 4)[:, :3]
                lit = int(np.count_nonzero(px.max(axis=1) > 24))     # pixels not (near) black: thin lines count
                busy = str(rt.G.get('gloadingbusy', '')).lower() == 'true'
                moving = prev is not None and (prev.shape != px.shape or bool(np.any(prev != px)))
                prev = px
                still_n = still_n + 1 if (not busy and lit > 150 and (moving or i > 600) and i >= 30) else 0
                if still_n >= 2 or i >= S['load_cap']:
                    r['load_frames'] = i
                    r['load_s'] = round(time.perf_counter() - t_load, 2)
                    r['never_seemed_to_play'] = i >= S['load_cap'] and still_n < 2
                    state = 'title'
                    r['question_frames'] = max([0] + [t[0] for t in S['answers'].get(name, ())])
            if state == 'title' and i - r['load_frames'] >= max([45] + [t[0] for t in S['answers'].get(name, ())]):
                state = 'play'
            elif state == 'play':
                rec += 1
                if rec >= rec_frames:
                    break
            i += 1
            if rt.closed:
                r['closed_at'] = i
                break
    except Exception as e:                                # noqa: BLE001
        r['crash'] = '%s: %s' % (type(e).__name__, e)
    finally:
        if recipe and recipe.get('check'):
            try:
                r['check'] = check_eval(rt, recipe['check'])
            except Exception as e:                        # noqa: BLE001
                r['check'] = 'check failed: %s' % e
        if S['runs'] != 'none' and not recipe:            # how far the play got: the game's own <Prefix>.State()
            try:
                m = re.search(r'(?im)^function (\w+\.State)\s*$', open(os.path.join(
                    GAMES, 'Vibecode3D_Play_%s.livecodescript' % name), encoding='utf-8', errors='replace').read())
                r['check'] = check_eval(rt, m[1] + '()') if m else ''
            except Exception as e:                        # noqa: BLE001
                r['check'] = 'check failed: %s' % e
        size = gif.close()
        try:
            rt.message(card, 'xbStopGame')
        except Exception:                                 # noqa: BLE001
            pass
        v.close()
        shutil.rmtree(folder, ignore_errors=True)
    errs = list(rt.load_errors) + list(rt.errors)
    r.update({'frames': i, 'gif_frames': gif.n, 'wrong_size': gif.wrong, 'gif_bytes': size,
              'size': list(gif.size or ()), 'ms_median': pct(ms, .5), 'ms_p90': pct(ms, .9), 'errors': len(errs),
              'first_error': ' '.join(str(x) for x in errs[0])[:300] if errs else '',
              'gif': os.path.relpath(gif.path, OUT) if size else ''})
    return r


# ------------------------------------------------------------------ the batch
def all_examples():
    return sorted(os.path.splitext(os.path.basename(p))[0]
                  for p in glob.glob(os.path.join(EXAMPLES, '*', '*.livecodescript'))
                  if not os.path.basename(os.path.dirname(p)).startswith(('_', 'build')))


def all_games():
    return sorted(os.path.basename(p)[len('Vibecode3D_Play_'):-len('.livecodescript')]
                  for p in glob.glob(os.path.join(GAMES, 'Vibecode3D_Play_*.livecodescript')))


def done_rows():
    rows = {}
    timings = os.path.join(OUT, 'timings.jsonl')
    if os.path.isfile(timings):
        for line in open(timings, encoding='utf-8'):
            try:
                d = json.loads(line)
                rows[(d['kind'], d['name'])] = d
            except (ValueError, KeyError):
                pass
    return rows


def child(kind, name, settings_path):
    args = [sys.executable, '-I', os.path.abspath(__file__), '--one', kind, name, settings_path, OUT]
    env = gpu_env(dict(os.environ), S['renderer'] == 'cpu')
    t = time.time()
    try:
        p = subprocess.run(args, capture_output=True, text=True, timeout=S['timeout'], env=env, cwd=XTALK_PY)
        for line in reversed(p.stdout.splitlines()):
            if line.startswith('{'):
                d = json.loads(line)
                break
        else:
            tail = [x for x in (p.stderr or '').splitlines() if x.strip() and not x.startswith(('INFO', 'WARNING'))]
            d = {'kind': kind, 'name': name, 'crash': 'process ended: ' + ' | '.join(tail[-3:])[:400]}
    except subprocess.TimeoutExpired:
        d = {'kind': kind, 'name': name, 'crash': 'timeout after %d s' % S['timeout']}
    d['wall_s'] = round(time.time() - t, 1)
    d['jobs'] = S['jobs']
    d['when'] = time.strftime('%Y-%m-%d %H:%M')
    return d


def batch(kind_names):
    """record what is not recorded yet in this log (an item that failed is tried again)"""
    from concurrent.futures import ThreadPoolExecutor
    have = done_rows()
    todo = [(k, n) for k, n in kind_names if not have.get((k, n), {}).get('gif')]
    for k, n in todo:                                     # plain stacks: a fresh harvest each, one at a time
        if k == 'tool' and 'stack' in read_recipe(n):
            harvest(n, read_recipe(n))
    print('%s: %d to record (%d already done), %d at a time' % (
        os.path.basename(OUT), len(todo), len(kind_names) - len(todo), S['jobs']), flush=True)
    n = 0
    settings_path = os.path.join(OUT, 'settings.txt')

    def go(item):
        return child(item[0], item[1], settings_path)
    with ThreadPoolExecutor(S['jobs']) as ex:
        for d in ex.map(go, todo):
            n += 1
            with open(os.path.join(OUT, 'timings.jsonl'), 'a', encoding='utf-8') as f:
                f.write(json.dumps(d) + '\n')
            print('%3d/%d %-7s %-38s %s' % (n, len(todo), d['kind'], d['name'], line_of(d)), flush=True)
    rows = done_rows()
    bad = [n for k, n in kind_names if not rows.get((k, n), {}).get('gif')]
    if not bad:                                           # every item has its GIF: this log is finished
        open(os.path.join(OUT, 'DONE'), 'w').write('%s\n%d items\n' % (time.strftime('%Y-%m-%d %H:%M'), len(kind_names)))
    else:                                                 # the next run with these settings tries them again
        print('%d without a GIF (run again to retry them, --new for a new log): %s' % (len(bad), ', '.join(bad)))
    page()


def line_of(d):
    if d.get('crash') and not d.get('gif'):
        return 'NO GIF: ' + d['crash'][:120]
    s = 'start %.1fs' % d.get('start_s', 0)
    if d.get('stack'):
        s += ', a stack (%d frames changed, %d menus, lit %.0f%% at least)' % (d.get('frames_changed', 0), d.get('menus_shown', 0), 100 * d.get('lit_min', 0))
    elif d['kind'] in ('game', 'tool'):
        s += ', plays after %d frames (%.1fs here)' % (d.get('load_frames', 0), d.get('load_s', 0))
        if d.get('never_seemed_to_play'):
            s += ' NEVER SEEMED TO PLAY'
    s += ', %.1f ms a frame, %.0f KB' % (d.get('ms_median', 0), d.get('gif_bytes', 0) / 1024)
    if d.get('errors'):
        s += ', %d script errors' % d['errors']
    return s


# ------------------------------------------------------------------ the page
TAGS = os.path.join(HERE, 'tags', 'game_styles.txt')
PAGE_MAX = 30                # GIFs on one page at most: a bigger group is split into parts


def game_styles():
    """tags/game_styles.txt: game -> [styles] (a trailing ? = a guess still to check: shown, the ? kept off)"""
    st = {}
    if os.path.isfile(TAGS):
        for line in open(TAGS, encoding='utf-8'):
            line = line.split('#', 1)[0].rstrip()
            if '\t' in line:
                name, styles = line.split('\t', 1)
                st[name.strip()] = [x.strip().rstrip('?') for x in styles.split(',') if x.strip()]
    return st


def page_groups(rows):
    """[(section, group, [rows])]: raylib categories, game styles, all games A-Z, tools"""
    cats, styles, games, tools = {}, {}, [], []
    tags = game_styles()
    for d in rows.values():
        if d['kind'] == 'example':
            cats.setdefault(d.get('category', '?'), []).append(d)
        elif d['kind'] == 'tool':
            tools.append(d)
        else:
            games.append(d)
            for t in tags.get(d['name'].split('_take')[0], ['untagged']):
                styles.setdefault(t, []).append(d)
    out = [('raylib examples (xt3d), by category', c, cats[c]) for c in sorted(cats)]
    out += [('games, by style', t, styles[t]) for t in sorted(styles, key=lambda t: (t in ('untagged', 'tests'), t.lower()))]
    if games:
        out.append(('games, A to Z', 'all games', games))
    if tools:
        out.append(('tools', 'tools', tools))
    return out


BIGGEST = 30                                          # the biggest-GIFs list (f1-11): how many


def gif_size(d):
    """the GIF's size on disk now (a shrunk copy differs from the gif_bytes recorded)"""
    try:
        return os.path.getsize(os.path.join(OUT, d['gif'])) if d.get('gif') else 0
    except OSError:
        return 0


def card_html(d, E, prefix):
    title = '%s / %s' % (d.get('category'), d['name']) if d['kind'] == 'example' else d['name']
    img = ('<img loading="lazy" src="%s%s">' % (prefix, E(d['gif'].replace(os.sep, '/')))) if d.get('gif') else \
        '<div class="bad">no GIF: %s</div>' % E(d.get('crash', '?')[:200])
    slow = d.get('ms_median', 0) > 16.7
    st = 'start %.1f s' % d.get('start_s', 0)
    if d.get('stack'):
        st += ' &middot; a stack, opened hidden'
    elif d['kind'] in ('game', 'tool'):
        st += ' &middot; plays after %.1f s of game time' % (d.get('load_frames', 0) / 60.0)
        if d.get('never_seemed_to_play'):
            st += ' <span class="bad">(never seemed to play)</span>'
    if d.get('by_hand'):                                  # a recording of the owner's (hand_gallery.py)
        st = 'by hand &middot; %s' % E(d['by_hand'])
    else:
        st += ' &middot; <span class="%s">%.1f ms a frame</span>' % ('slow' if slow else '', d.get('ms_median', 0))
    kb = gif_size(d) / 1024
    st += ' &middot; <span class="%s">%s</span>' % ('big' if kb > 5 * 1024 else '',
                                                    '%.1f MB' % (kb / 1024) if kb >= 1024 else '%.0f KB' % kb)
    if d.get('replay'):
        st += ' &middot; %s' % E(d['replay'])
    if d.get('errors'):
        st += ' &middot; <span class="bad" title="%s">%d script errors</span>' % (E(d.get('first_error', '')), d['errors'])
    if d.get('check'):
        st += '<br>at the end: %s' % E(d['check'])
    return '<div class="c"><div class="n">%s</div>%s<div class="s">%s</div></div>' % (E(title), img, st)


STYLE = ('body{background:#111;color:#ddd;font:14px Segoe UI,sans-serif;margin:16px}h1,h2{color:#8cf}'
         'a{color:#8cf}.g{display:flex;flex-wrap:wrap;gap:12px}.c{background:#1c1c1c;border:1px solid #333;'
         'padding:6px;width:490px}.c img{width:480px;display:block;background:#000;min-height:120px}'
         '.n{font-weight:bold;margin:4px 0}.s{color:#aaa;font-size:12px}.bad{color:#f88}.slow{color:#fc6}'
         'nav a{margin-right:12px}.cover{width:240px}.cover img{width:230px;min-height:60px}'
         '.cover .n{font-size:15px}.big{color:#f9a}table.b td{padding:1px 10px 1px 0}table.b td.r{text-align:right}')


def page():
    """index.html (a card a group, its first GIF as cover) + pages/<group>[_N].html, at most PAGE_MAX GIFs each"""
    rows = done_rows()
    if not rows:
        print('nothing recorded yet')
        return
    import html
    E = html.escape
    pages = []                                        # (section, label, file, rows)
    for section, g, ds in page_groups(rows):
        ds = sorted(ds, key=lambda d: d['name'].lower())
        parts = max(1, -(-len(ds) // PAGE_MAX))
        size = -(-len(ds) // parts)
        slug = re.sub(r'[^A-Za-z0-9]+', '_', g).strip('_') or 'x'
        if section.startswith('games, by'):
            slug = 'style_' + slug
        for i in range(parts):
            part = ds[i * size:(i + 1) * size]
            label = g if parts == 1 else '%s %d of %d (%s to %s)' % (g, i + 1, parts, part[0]['name'], part[-1]['name'])
            pages.append((section, label, 'pages/%s%s.html' % (slug, '' if parts == 1 else '_%d' % (i + 1)), part))
    os.makedirs(os.path.join(OUT, 'pages'), exist_ok=True)
    for old in glob.glob(os.path.join(OUT, 'pages', '*.html')):
        os.remove(old)
    head = '<!DOCTYPE html><html><head><meta charset="utf-8"><title>%s</title><style>' + STYLE + '</style></head><body>'
    log = os.path.basename(OUT)
    for i, (section, label, fn, ds) in enumerate(pages):
        nav = ['<a href="../index.html">all groups</a>']
        if i > 0:
            nav.append('<a href="../%s">&larr; %s</a>' % (pages[i - 1][2], E(pages[i - 1][1])))
        if i + 1 < len(pages):
            nav.append('<a href="../%s">%s &rarr;</a>' % (pages[i + 1][2], E(pages[i + 1][1])))
        out = [head % E('%s: %s' % (S['title'], label)), '<nav>%s</nav>' % ''.join(nav),
               '<h1>%s</h1><p>%s &middot; %s &middot; %d GIFs</p><div class="g">' % (E(label), E(section), E(log), len(ds))]
        out += [card_html(d, E, '../') for d in ds]
        out.append('</div><nav>%s</nav></body></html>' % ''.join(nav))
        open(os.path.join(OUT, fn), 'w', encoding='utf-8').write('\n'.join(out))
    big = sorted((d for d in rows.values() if gif_size(d)), key=lambda d: -gif_size(d))[:BIGGEST]
    page_of = {d['name']: fn for _, _, fn, ds in pages for d in ds}
    title_of = lambda d: '%s / %s' % (d.get('category'), d['name']) if d['kind'] == 'example' else d['name']
    nav = '<nav><a href="../index.html">all groups</a></nav>'
    open(os.path.join(OUT, 'pages', 'biggest.html'), 'w', encoding='utf-8').write('\n'.join(
        [head % E('%s: the biggest GIFs' % S['title']), nav,
         '<h1>The %d biggest GIFs</h1><p>%s &middot; biggest first</p><div class="g">' % (len(big), E(log))] +
        [card_html(d, E, '../') for d in big] + ['</div>' + nav + '</body></html>']))
    sizes = [gif_size(d) for d in rows.values()]
    MB = 2 ** 20
    out_big = ['<h2>the biggest GIFs</h2><p>%d GIFs, %.0f MB in all; %d over 5 MB (%.0f MB of it). '
               '<a href="pages/biggest.html">The %d biggest, as GIFs</a>. %s</p><table class="b">' % (
                   sum(1 for x in sizes if x), sum(sizes) / MB, sum(1 for x in sizes if x > 5 * MB),
                   sum(x for x in sizes if x > 5 * MB) / MB, len(big),
                   'A shrunk copy (half size, 64 colours: quality may suffer).' if '_SHRUNK' in log else
                   'Smaller copy of the whole log: <code>gif_log.py shrink %s</code>.' % E(log))]
    for i, d in enumerate(big, 1):
        out_big.append('<tr><td class="r">%d</td><td class="r%s">%.1f MB</td><td><a href="%s">%s</a></td>'
                       '<td><a href="%s">its page</a></td></tr>' % (
                           i, ' big' if gif_size(d) > 5 * MB else '', gif_size(d) / MB,
                           E(d['gif'].replace(os.sep, '/')), E(title_of(d)), E(page_of.get(d['name'], ''))))
    out_big.append('</table>')
    hand = all(d.get('by_hand') for d in rows.values())
    intro = ('<p>%s: our games and tools in Vibecode3D, played and recorded by hand with the Sequential Runner (F11 '
             'records, F12 stops), the warm-up at the start cut off where it says so. Game styles come from '
             'LIB_GIF/tags/game_styles.txt.</p>' % E(log)) if hand else None
    out = [head % E(S['title']), '<h1>%s</h1>' % E(S['title']), intro or
           '<p>%s: raylib examples, Vibecode3D games and our tools, played hidden in the Python engine (xtalk_py) and '
           'recorded. The GIFs play at game speed (60 frames a second of game time); on each page <b>ms a frame</b> is '
           'how long the Python engine really took: above 16.7 a shown window plays slower than the GIF (in '
           '<span class="slow">yellow</span>). Game styles come from LIB_GIF/tags/game_styles.txt. Times: TIMINGS.md.'
           '</p>' % E(log)]
    section = None
    for section_, label, fn, ds in pages:
        if section_ != section:
            if section is not None:
                out.append('</div>')
            out.append('<h2>%s</h2><div class="g">' % E(section_))
            section = section_
        cover = next((d for d in ds if d.get('gif')), None)
        img = '<img loading="lazy" src="%s">' % E(cover['gif'].replace(os.sep, '/')) if cover else ''
        out.append('<div class="c cover"><a href="%s"><div class="n">%s (%d)</div>%s</a></div>' % (fn, E(label), len(ds), img))
    out.append('</div>')
    out += out_big
    out.append('</body></html>')
    open(os.path.join(OUT, 'index.html'), 'w', encoding='utf-8').write('\n'.join(out))
    groups = {}
    for d in rows.values():
        groups.setdefault(d.get('category', '?'), []).append(d)
    order = sorted(groups, key=lambda g: (g in ('games', 'tools'), g == 'tools', g))
    if not hand:                                          # load times: a made log only
        timings_md(rows, order, groups)
    print('page: %s (%d pages)' % (os.path.join(OUT, 'index.html'), len(pages)))
    if OUT.startswith('/home/'):
        print('  from Windows: \\\\wsl$\\Ubuntu' + os.path.join(OUT, 'index.html').replace('/', '\\'))


def timings_md(rows, order, groups):
    """the load-time record, for judging how long recording everything by hand would take"""
    L = ['# %s (%s): load times' % (S['title'], os.path.basename(OUT)), '',
         'start = process start to the first frame (examples) or to the game started (games), in this hidden run.',
         'plays after = frames until the game really played (loading screen gone, picture moving) / 60 = seconds '
         'in a shown window. ms a frame = the Python engine\'s real time a frame (16.7 = 60 a second).', '']
    total_hand = 0.0
    for g in order:
        L += ['## ' + g, '', '| name | start s | plays after s | ms a frame | errors | GIF KB | note |',
              '|---|---|---|---|---|---|---|']
        for d in sorted(groups[g], key=lambda d: d['name'].lower()):
            after = d.get('load_frames', 0) / 60.0
            hand = d.get('start_s', 0) + after + 15 + 10      # open + load + 15 s recorded + 10 s to set up/save
            total_hand += hand
            note = d.get('crash', '') or ('never seemed to play' if d.get('never_seemed_to_play') else '')
            L.append('| %s | %.1f | %s | %.1f | %d | %.0f | %s |' % (
                d['name'], d.get('start_s', 0), '%.1f' % after if d['kind'] in ('game', 'tool') else '-', d.get('ms_median', 0),
                d.get('errors', 0), d.get('gif_bytes', 0) / 1024, note[:80].replace('|', '/')))
        L.append('')
    L += ['## By hand', '', 'Each item: its start + load + 15 s recorded + about 10 s to start and save a recording.',
          'All %d items: about %.0f minutes (%.1f hours).' % (len(rows), total_hand / 60, total_hand / 3600), '']
    open(os.path.join(OUT, 'TIMINGS.md'), 'w', encoding='utf-8').write('\n'.join(L))


def items_of():
    ex = names_of(S['examples'], all_examples)
    ga = names_of(S['games'], all_games)
    if S['categories'].strip().lower() != 'all':          # only these raylib categories
        want = {c.strip().lower() for c in S['categories'].split(',') if c.strip()}
        cat = {os.path.splitext(os.path.basename(p))[0]: os.path.basename(os.path.dirname(p)).lower()
               for p in glob.glob(os.path.join(EXAMPLES, '*', '*.livecodescript'))}
        ex = [n for n in ex if cat.get(n) in want]
    if S['styles'].strip().lower() != 'all':              # only games with one of these styles (tags file)
        want = {c.strip().lower() for c in S['styles'].split(',') if c.strip()}
        tags = game_styles()
        ga = [n for n in ga if want & {t.lower() for t in tags.get(n, ['untagged'])}]
    known = set(all_examples())
    for n in ex:
        if n not in known:
            raise SystemExit('no raylib example called %r in %s' % (n, EXAMPLES))
    known = set(all_games())
    for n in ga:
        if n not in known:
            raise SystemExit('no game called %r (Vibecode3D_Play_%s.livecodescript) in %s' % (n, n, GAMES))
    to = names_of(S['tools'], all_tools)
    for n in to:
        read_recipe(n)                                    # a missing recipe or file stops the run here
    return [('example', n) for n in ex] + [('game', n) for n in ga] + [('tool', n) for n in to]


def list_logs():
    for p in log_folders():
        rows = done_rows_in(p)
        gifs = sum(1 for d in rows.values() if d.get('gif'))
        try:
            title = read_settings(os.path.join(p, 'settings.txt'))['title']
        except (OSError, SystemExit):
            title = '?'
        print('%-26s %-30s %4d GIFs, %4d tried%s' % (os.path.basename(p), title, gifs, len(rows),
                                                      ', finished' if os.path.exists(os.path.join(p, 'DONE')) else ''))


def done_rows_in(folder):
    global OUT
    keep, OUT = OUT, folder
    try:
        return done_rows()
    finally:
        OUT = keep


# ------------------------------------------------------------------ shrink (f1-11)
SHRINK = ['-coalesce', '-resize', '50%', '-fuzz', '3%', '+dither', '-colors', '64', '-layers', 'Optimize']
# NOTE: quality may suffer from this compression method (banding, blotches, lost detail on the larger GIFs); that is
# expected and accepted for the smallest file sizes (his word, 3 Dec 2026). Bad ones get a one-to-one look later.


def find_magick():
    if os.environ.get('XTALK_MAGICK'):
        return os.environ['XTALK_MAGICK']
    return shutil.which('magick.exe') or shutil.which('magick')


def win(path):
    return subprocess.run(['wslpath', '-w', path], capture_output=True, text=True).stdout.strip()


def shrink_one(magick, path):
    """shrink one GIF in place; keeps the original when the shrunk one is not smaller. -> (before, after, note)"""
    before, tmp = os.path.getsize(path), path[:-4] + '.shrinking.gif'
    r = subprocess.run([magick, win(path)] + SHRINK + [win(tmp)], capture_output=True, text=True, timeout=600)
    if r.returncode or not os.path.exists(tmp) or not os.path.getsize(tmp):
        if os.path.exists(tmp):
            os.remove(tmp)
        return before, before, 'FAILED ' + (r.stderr or '').strip()[:200]
    after = os.path.getsize(tmp)
    if after >= before:
        os.remove(tmp)
        return before, before, 'kept (shrunk was bigger)'
    os.replace(tmp, path)
    return before, after, 'shrunk'


def shrink_log(name):
    from concurrent.futures import ThreadPoolExecutor
    src = name if os.path.isdir(name) else os.path.join(LOGS, name)
    src = src.rstrip('/')
    if not os.path.isdir(src):
        sys.exit('no log %s (see: list)' % name)
    dst = src + '_SHRUNK'
    if os.path.exists(dst):
        sys.exit('%s is there already: remove it first' % dst)
    magick = find_magick()
    if not magick:
        sys.exit('ImageMagick (magick.exe) not found on the PATH; or set XTALK_MAGICK')
    shutil.copytree(src, dst, ignore=shutil.ignore_patterns('_work'))
    gifs = sorted(os.path.join(d, f) for d, _, fs in os.walk(dst) for f in fs if f.endswith('.gif'))
    print('%s: %d GIFs, 4 at a time (quality may suffer: expected, for the smallest files)' % (dst, len(gifs)),
          flush=True)
    with ThreadPoolExecutor(4) as ex:
        rows = list(ex.map(lambda g: (g,) + shrink_one(magick, g), gifs))
    with open(os.path.join(dst, 'SHRUNK.txt'), 'w', encoding='utf-8') as f:
        f.write('# shrunk from %s with magick %s\n# before\tafter\tnote\tgif\n' % (os.path.basename(src),
                                                                                   ' '.join(SHRINK)))
        for g, b, a, note in rows:
            f.write('%d\t%d\t%s\t%s\n' % (b, a, note, os.path.relpath(g, dst)))
    b, a = sum(r[1] for r in rows), sum(r[2] for r in rows)
    failed = [r for r in rows if r[3].startswith('FAILED')]
    print('%.0f MB -> %.0f MB; %d shrunk, %d kept, %d failed' % (b / 2**20, a / 2**20,
          sum(r[3] == 'shrunk' for r in rows), sum(r[3].startswith('kept') for r in rows), len(failed)))
    for r in failed:
        print('  ', os.path.relpath(r[0], dst), r[3])
    global OUT
    OUT = dst
    S.update(read_settings(os.path.join(dst, 'settings.txt')))
    page()                                                # the copy's page shows the new sizes


def main(a):
    global OUT
    a = list(a)
    if a[:1] == ['--one']:                                 # a worker: one item, its settings, its log folder
        kind, name, settings_path, OUT = a[1:5]
        S.update(read_settings(settings_path))
        if kind == 'example':
            d = one_example(name, S['seconds'], S['fps'], S['width'], S['example_play'] == 'still')
        elif kind == 'tool' and 'stack' in read_recipe(name):
            d = one_stack(name, S['fps'], S['width'], read_recipe(name))
        else:
            d = one_game(name, S['seconds'], S['fps'], S['width'], read_recipe(name) if kind == 'tool' else None)
        print(json.dumps(d), flush=True)
        os._exit(0)                                       # raylib/imgui teardown can hang a hidden process
    if not a or a[0] in ('-h', '--help'):
        sys.exit(__doc__)
    if a[0] == 'list':
        return list_logs()
    if a[0] == 'shrink':
        if len(a) < 2:
            sys.exit('shrink LOGNAME (see: list)')
        return shrink_log(a[1])
    if a[0] == 'page':
        if len(a) < 2:
            sys.exit('page LOGNAME (see: list)')
        OUT = a[1] if os.path.isdir(a[1]) else os.path.join(LOGS, a[1])
        S.update(read_settings(os.path.join(OUT, 'settings.txt')))
        return page()
    settings_path = a[0]
    text = open(settings_path, encoding='utf-8').read()
    S.update(read_settings(settings_path))
    items = items_of()
    if not items:
        sys.exit('%s names no examples and no games' % settings_path)
    OUT, made = choose_log(text, '--new' in a)
    if made:
        open(os.path.join(OUT, 'settings.txt'), 'w', encoding='utf-8').write(text)
    print(('new log ' if made else 'carrying on ') + OUT, flush=True)
    batch(items)


if __name__ == '__main__':
    main(sys.argv[1:])
