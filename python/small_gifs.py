#!/usr/bin/env python3
"""small_gifs: half-size (240 x 160) copies of a GIF log, and a page to judge them on (tube s1-09).

    python3 -I python/small_gifs.py GIF_LOGS/GIF_HAND_12_11_2026-0002_TRIMMED
    python3 -I python/small_gifs.py --stills GIF_LOGS/GIF_SMALL_12_14_2026-0001     only the stills, for a log made before
    python3 -I python/small_gifs.py --xray GIF_LOGS/GIF_SMALL_12_14_2026-0001       copies raylib can play (xRay, tube s1-12);
                                                                                     a new set makes them too
    python3 -I python/small_gifs.py --nodither_64_12fps some.gif [more.gif ...]      full size, fewer bytes

--nodither_64_12fps (29 Dec 2026): for single files, not a log. <name>_nodither_64_12fps.gif beside each source: same width and
height and length, 64 colours, no dithering, at most 12.5 pictures a second (a slower one keeps its own rate). The source is
only read; a copy that is already there is not written over. Takes a video too (.mkv, .mp4), and that is the better source:
the dithering in a GIF is already in its pictures. Uses ffmpeg (on PATH, or XTALK_FFMPEG).

--xray (15 Dec 2026): games_xray/<name>.gif beside games/, every picture whole (coalesced, disposal None), and
<name>.txt: each picture's time in ms, a line each (the bench plays at those times). raylib's GIF
reader (stb_image, in xt3d_LoadImageAnim) crashes the program on some of our optimized GIFs (two "restore to previous"
pictures in a row: ISSUES 0061); a whole-picture GIF never asks it to restore anything. About 3 times the bytes; the
small GIFs themselves are left as they are (the XT list plays them). The xRay GAMES list plays only these copies.

A still (<name>.png beside <name>.gif) is the first good picture of the small GIF: the first as bright as 60 % of its
brightest, so not the black one a game starts on. Menu lines show the still; only the lit line loads its GIF
(s1-10: loading a small GIF unpacks every picture, 1 to 60 ms; a still costs about nothing).

Makes GIF_LOGS/GIF_SMALL_<MM_DD_YYYY>-NNNN: every GIF of the log's games/ folder in the chosen way (RECIPE), and for a few
games (COMPARE) every way side by side with the original, so the owner can judge them. index.html is the page.
The log is only read: its GIFs are hashed before and after, and the run stops if one changed.
Every picture and its own time are kept (nothing is cut, no pictures a second are changed). Uses Windows ImageMagick 7
(magick.exe on PATH), as the shrink of 3 Dec did.

Why the widening: our games draw lines one pixel wide. Halving averages each line with the black beside it, and it
comes out grey ("look awful", the owner on 11 Dec). Widening every line by one pixel first keeps it bright and whole.
"""
import concurrent.futures, datetime, glob, hashlib, html, os, re, shutil, subprocess, sys

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LOGS = os.path.join(HERE, 'GIF_LOGS')

# name, words for the page, ImageMagick steps between -coalesce and -layers Optimize
WAYS = [
    ('thin', 'lines widened a little (a plus shape), then halved', ['-morphology', 'Dilate', 'Diamond:1', '-resize', '50%', '+dither']),
    ('thick', 'lines widened more (a square), then halved', ['-morphology', 'Dilate', 'Square:1', '-resize', '50%', '+dither']),
    ('averaged', 'halved, every colour kept: thin lines go grey', ['-resize', '50%', '+dither']),
    ('every_second', 'every second pixel kept: sharp, but lines break', ['-sample', '50%']),
    ('old_11_dec', 'the shrink of 11 Dec you found awful, for comparison (64 colours)',
     ['-resize', '50%', '-fuzz', '3%', '+dither', '-colors', '64']),
]
RECIPE = 'thin'   # the owner's pick, 14 Dec: "the gifs you have look fine"
COMPARE = ['TrenchRun', 'DeadDays', 'GridSprint', 'DotMaze', 'BigBallOfVectors', 'BatDuel']


def win(p):
    return subprocess.run(['wslpath', '-w', p], capture_output=True, text=True, check=True).stdout.strip()


def shrink(src, dst, steps):
    r = subprocess.run(['magick.exe', win(src), '-coalesce'] + steps + ['-layers', 'Optimize', win(dst)],
                       capture_output=True, text=True)
    if r.returncode or not os.path.exists(dst):
        return 'failed: ' + (r.stderr.strip() or 'no file')
    return ''


def full_size(src):
    """src (a GIF or a video) -> <name>_nodither_64_12fps.gif beside it; (the new file, '') or (None, why not)"""
    dst = os.path.splitext(src)[0] + '_nodither_64_12fps.gif'
    if not os.path.isfile(src):
        return None, 'no such file'
    if os.path.exists(dst):
        return None, 'already there: ' + dst
    ff = os.environ.get('XTALK_FFMPEG') or shutil.which('ffmpeg.exe') or shutil.which('ffmpeg')
    if not ff:
        return None, 'no ffmpeg found: put one on the PATH, or XTALK_FFMPEG=/path/to/ffmpeg(.exe)'
    path = win if ff.lower().endswith('.exe') else str
    run = dict(capture_output=True, text=True, errors='replace', stdin=subprocess.DEVNULL)
    m = re.search(r'Video:.*?([\d.]+) fps', subprocess.run([ff, '-hide_banner', '-i', path(src)], **run).stderr)
    rate = 'fps=12.5,' if not m or float(m.group(1)) > 12.5 else ''
    r = subprocess.run([ff, '-loglevel', 'error', '-n', '-i', path(src), '-filter_complex',
                        rate + 'split[a][b];[a]palettegen=max_colors=64:stats_mode=diff[p];'
                        '[b][p]paletteuse=dither=none:diff_mode=rectangle', path(dst)], **run)
    if r.returncode or not os.path.exists(dst):
        if os.path.exists(dst):
            os.remove(dst)       # a broken half of a file, made just now
        return None, 'failed: ' + (r.stderr.strip() or 'no file')
    return dst, ''


def full_sizes(files):
    bad = 0
    for f in files:
        dst, why = full_size(os.path.abspath(f))
        if why:
            bad += 1
            print('%s: %s' % (f, why))
            continue
        old, new = os.path.getsize(f), os.path.getsize(dst)
        print('%s: %s -> %s (%.0f %% %s)' % (dst, kb(old), kb(new), abs(100 - 100 * new / old), 'smaller' if new <= old else 'BIGGER'))
    if bad:
        sys.exit(1)


def size_of(gif):
    r = subprocess.run(['magick.exe', 'identify', '-format', '%W %H\n', win(gif)], capture_output=True, text=True)
    return r.stdout.split('\n')[0].split() or ['?', '?']


def still(gif):
    """<gif minus .gif>.png: its first good picture; the number of that picture, or an error"""
    r = subprocess.run(['magick.exe', win(gif), '-coalesce', '-format', '%[fx:mean] ', 'info:'], capture_output=True, text=True)
    means = [float(x) for x in r.stdout.split()]
    if not means:
        return 'failed: ' + r.stderr.strip()
    k = next(i for i, m in enumerate(means) if m >= 0.6 * max(means))
    cut = (['-delete', '%d--1' % (k + 1)] if k + 1 < len(means) else []) + (['-delete', '0-%d' % (k - 1)] if k else [])
    r = subprocess.run(['magick.exe', win(gif), '-coalesce'] + cut + [win(gif[:-4] + '.png')], capture_output=True, text=True)
    if r.returncode or not os.path.exists(gif[:-4] + '.png'):
        return 'failed: ' + r.stderr.strip()
    return k


def whole(src, dst):
    """src -> dst with every picture whole (coalesced) and nothing to restore: what raylib's GIF reader takes safely"""
    r = subprocess.run(['magick.exe', win(src), '-coalesce', '-set', 'dispose', 'None', win(dst)], capture_output=True, text=True)
    if r.returncode or not os.path.exists(dst):
        return 'failed: ' + (r.stderr.strip() or 'no file')
    # <name>.txt beside it: each picture's time in ms, a line each (raylib gives the pictures, not their times; reading the
    # GIF's bytes in xTalk with byteOffset closed the bench, 15 Dec). Under 2/100 s counts as 100 ms, as browsers do
    r = subprocess.run(['magick.exe', 'identify', '-format', '%T\n', win(dst)], capture_output=True, text=True)
    cs = [int(x) for x in r.stdout.split()]
    with open(dst[:-4] + '.txt', 'w') as f:
        f.write(''.join('%d\n' % (c * 10 if c >= 2 else 100) for c in cs))
    return ''


def xray(out):
    gifs = sorted(glob.glob(os.path.join(out, 'games', '*.gif')))
    dst = os.path.join(out, 'games_xray')
    os.makedirs(dst, exist_ok=True)
    with concurrent.futures.ThreadPoolExecutor(4) as pool:
        got = list(pool.map(lambda g: whole(g, os.path.join(dst, os.path.basename(g))), gifs))
    bad = [os.path.basename(g) for g, e in zip(gifs, got) if e]
    size = sum(os.path.getsize(f) for f in glob.glob(os.path.join(dst, '*.gif')))
    print('%d whole-picture GIFs in %s (%.1f MB); failed: %s' % (len(gifs) - len(bad), dst, size / 2**20, ', '.join(bad) or 'none'))


def stills(out):
    gifs = sorted(glob.glob(os.path.join(out, 'games', '*.gif')))
    with concurrent.futures.ThreadPoolExecutor(4) as pool:
        got = list(pool.map(still, gifs))
    bad = [os.path.basename(g) for g, k in zip(gifs, got) if not isinstance(k, int)]
    print('%d stills in %s; failed: %s' % (len(gifs) - len(bad), os.path.join(out, 'games'), ', '.join(bad) or 'none'))


def hashes(folder):
    return {f: hashlib.sha1(open(f, 'rb').read()).hexdigest() for f in sorted(glob.glob(os.path.join(folder, '*.gif')))}


def new_folder():
    stamp = datetime.date.today().strftime('%m_%d_%Y')
    n = 1
    while os.path.exists(os.path.join(LOGS, 'GIF_SMALL_%s-%04d' % (stamp, n))):
        n += 1
    out = os.path.join(LOGS, 'GIF_SMALL_%s-%04d' % (stamp, n))
    os.makedirs(os.path.join(out, 'games'))
    os.makedirs(os.path.join(out, 'compare'))
    return out


def kb(n):
    return '%.0f KB' % (n / 1024)


def page(out, src, rows, cmp_rows, failed):
    ways = dict((w[0], w[1]) for w in WAYS)
    rel_src = os.path.relpath(src, out).replace(os.sep, '/')
    tot0 = sum(r['old'] for r in rows)
    tot1 = sum(r['new'] for r in rows if r['new'])
    bigger = [r['name'] for r in rows if r['new'] and r['new'] >= r['old']]
    H = ['<!DOCTYPE html><html><head><meta charset="utf-8"><title>Small GIFs of our games: for you to judge</title><style>'
         'body{background:#111;color:#ddd;font:14px Segoe UI,sans-serif;margin:16px}h1,h2{color:#8cf}'
         '.row{display:flex;flex-wrap:wrap;gap:10px;align-items:flex-start;margin-bottom:22px}'
         '.c{background:#000;border:1px solid #333;padding:5px}.c img{display:block;image-rendering:auto}'
         '.n{font-weight:bold;margin:3px 0}.s{color:#aaa;font-size:12px;max-width:240px}.pick{border-color:#8cf}'
         '.g{display:flex;flex-wrap:wrap;gap:8px}.warn{color:#fc6}</style></head><body>',
         '<h1>Small GIFs of our games: for you to judge (tube s1-09)</h1>',
         '<p>Half size (240 x 160) copies of your own recordings, <b>%s</b>, for menu screens with a picture beside each item '
         '(s1-10) and the GAME LIST (s1-11). Shown at their true size, nothing stretched. Your originals are untouched '
         '(checked before and after). Every picture and its own time are kept: nothing cut, same speed.</p>'
         % html.escape(os.path.basename(src)),
         '<h2>1. Five ways to halve, side by side</h2>',
         '<p>Our games draw lines one pixel wide. Halving mixes each line with the black beside it, and it goes grey: that is '
         'why the copies of 11 Dec looked awful. Widening every line a little first keeps it bright. '
         'My guess is <b>%s</b> (blue frame); please say which looks best, or none.</p>' % html.escape(ways[RECIPE])]
    for name, cells in cmp_rows:
        H.append('<h3>%s</h3><div class="row">' % html.escape(name))
        H.append('<div class="c"><div class="n">your original</div><img src="%s/games/%s.gif"><div class="s">%s</div></div>'
                 % (rel_src, name, kb(cells['original'])))
        for w, _, _ in WAYS:
            b = cells.get(w)
            H.append('<div class="c%s"><div class="n">%s</div>%s<div class="s">%s<br>%s</div></div>' % (
                ' pick' if w == RECIPE else '', w.replace('_', ' '),
                '<img src="compare/%s_%s.gif">' % (name, w) if b else '<p class="warn">failed</p>',
                kb(b) if b else '', html.escape(ways[w])))
        H.append('</div>')
    H.append('<h2>2. Every game, the "%s" way</h2>' % RECIPE.replace('_', ' '))
    H.append('<p>%d GIFs: %.1f MB of originals, %.1f MB small.%s%s</p>' % (
        len(rows), tot0 / 2**20, tot1 / 2**20,
        (' <span class="warn">Bigger in bytes than the original (softened lines have more colours to pack; a shared colour table saved little), though each picture is a quarter of the pixels: %s.</span>'
         % html.escape(', '.join(bigger))) if bigger else '',
        (' <span class="warn">Failed: %s.</span>' % html.escape(', '.join(failed))) if failed else ''))
    H.append('<div class="g">')
    for r in rows:
        H.append('<div class="c"><div class="n">%s</div>%s<div class="s">%s (original %s)</div></div>' % (
            html.escape(r['name']), '<img loading="lazy" src="games/%s.gif">' % r['name'] if r['new'] else
            '<p class="warn">failed</p>', kb(r['new']) if r['new'] else '', kb(r['old'])))
    H.append('</div></body></html>')
    open(os.path.join(out, 'index.html'), 'w', encoding='utf-8').write('\n'.join(H))


def main(a):
    if len(a) > 1 and a[0] == '--nodither_64_12fps':
        return full_sizes(a[1:])
    if len(a) == 2 and a[0] == '--stills' and os.path.isdir(os.path.join(a[1], 'games')):
        return stills(os.path.abspath(a[1]))
    if len(a) == 2 and a[0] == '--xray' and os.path.isdir(os.path.join(a[1], 'games')):
        return xray(os.path.abspath(a[1]))
    if len(a) != 1 or not os.path.isdir(os.path.join(a[0], 'games')):
        sys.exit(__doc__)
    src = os.path.abspath(a[0])
    games = os.path.join(src, 'games')
    before = hashes(games)
    out = new_folder()
    jobs = {}
    with concurrent.futures.ThreadPoolExecutor(4) as pool:
        steps = dict((w[0], w[2]) for w in WAYS)
        for f in before:
            name = os.path.basename(f)[:-4]
            jobs[('games', name)] = pool.submit(shrink, f, os.path.join(out, 'games', name + '.gif'), steps[RECIPE])
        for name in COMPARE:
            f = os.path.join(games, name + '.gif')
            if os.path.exists(f):
                for w, _, st in WAYS:
                    jobs[(w, name)] = pool.submit(shrink, f, os.path.join(out, 'compare', '%s_%s.gif' % (name, w)), st)
    failed = sorted('%s (%s)' % (n, k) for (k, n), j in jobs.items() if j.result())
    rows = []
    for f in before:
        name = os.path.basename(f)[:-4]
        g = os.path.join(out, 'games', name + '.gif')
        rows.append({'name': name, 'old': os.path.getsize(f), 'new': os.path.getsize(g) if os.path.exists(g) else 0})
    cmp_rows = []
    for name in COMPARE:
        f = os.path.join(games, name + '.gif')
        if os.path.exists(f):
            cells = {'original': os.path.getsize(f)}
            for w, _, _ in WAYS:
                g = os.path.join(out, 'compare', '%s_%s.gif' % (name, w))
                cells[w] = os.path.getsize(g) if os.path.exists(g) else 0
            cmp_rows.append((name, cells))
    page(out, src, rows, cmp_rows, failed)
    stills(out)
    xray(out)      # the copies the xRay GAMES list plays (ISSUES 0061): a new set without them would play no GIF there
    after = hashes(games)
    if after != before:
        sys.exit('STOP: an original changed: ' + ', '.join(f for f in before if after.get(f) != before[f]))
    w, h = size_of(os.path.join(out, 'games', rows[0]['name'] + '.gif'))
    print('%s: %d GIFs, %.1f MB -> %.1f MB, first one %sx%s; originals unchanged; failed: %s' % (
        out, len(rows), sum(r['old'] for r in rows) / 2**20, sum(r['new'] for r in rows) / 2**20, w, h,
        ', '.join(failed) or 'none'))


if __name__ == '__main__':
    main(sys.argv[1:])
