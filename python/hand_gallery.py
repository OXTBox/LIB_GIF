#!/usr/bin/env python3
"""hand_gallery: a gallery page made of the owner's own recordings (a Sequential Runner log), beside the made logs.

    python/hand_gallery.py RUNNER_LOGS/2026-12-10_193353             his GIFs, copied as they are
    python/hand_gallery.py RUNNER_LOGS/2026-12-10_193353 --trim      a second copy without the warm-up

Makes GIF_LOGS/GIF_HAND_<MM_DD_YYYY>-NNNN (and ..._TRIMMED). The runner's log is only read.
--trim cuts the pictures before the first key or click of the recording (its .txt says when), less LEAD seconds. The
rest of the GIF is kept byte for byte: nothing is compressed again, only the new first picture is written fresh
(in its own exact colours). A GIF stays whole when the cut is under MIN_CUT, would leave less than MIN_LEFT, or the
log has no key or click. A second take of a game is shown as <Game>_take<NN>.
Run it with xtalk_py's venv Python, like gif_log.py.
"""
import glob, json, os, re, shutil, struct, sys, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import gif_log as GL

LEAD, MIN_CUT, MIN_LEFT = 0.25, 0.4, 3.0


# ---------------------------------------------------------------- GIF, read and cut
def blocks(b):
    """(header end, [frame: start, image descriptor at, end, delay, transparent index or None, disposal])"""
    f = b[10]
    i = 13 + (3 * 2 ** ((f & 7) + 1) if f & 128 else 0)
    head, fr, start, gce = i, [], i, (0, None, 0)
    while b[i] != 0x3b:
        if b[i] == 0x21:
            if b[i + 1] == 0xf9:
                start = i
                gce = (struct.unpack('<H', b[i + 4:i + 6])[0], b[i + 6] if b[i + 3] & 1 else None, b[i + 3] >> 2 & 7)
            elif not fr:
                head = None                              # application blocks (the loop): kept, found below
            i += 2
            while b[i]:
                i += b[i] + 1
            i += 1
            if head is None:
                head = i
        else:
            at = i
            fl = b[i + 9]
            i += 10 + (3 * 2 ** ((fl & 7) + 1) if fl & 128 else 0) + 1
            while b[i]:
                i += b[i] + 1
            i += 1
            fr.append((start, at, i) + gce)
    return head, fr


def unlzw(bits, data, n):
    out, clear, end = bytearray(), 1 << bits, (1 << bits) + 1
    acc = nb = p = 0
    w, tab, prev = bits + 1, [bytes([k]) for k in range(clear)] + [b'', b''], None
    while len(out) < n:
        while nb < w:
            acc |= data[p] << nb
            p += 1
            nb += 8
        c = acc & ((1 << w) - 1)
        acc >>= w
        nb -= w
        if c == clear:
            w, prev = bits + 1, None
            del tab[end + 1:]
            continue
        if c == end:
            break
        s = tab[c] if c < len(tab) else prev + prev[:1]
        out += s
        if prev is not None and len(tab) < 4096:
            tab.append(prev + s[:1])
            if len(tab) == 1 << w and w < 12:
                w += 1
        prev = s
    return out


def lzw(bits, px):
    clear, end = 1 << bits, (1 << bits) + 1
    out, acc, nb, w, tab, nxt = bytearray(), clear, bits + 1, bits + 1, {}, end + 1
    cur = px[0]
    for x in px[1:]:
        k = (cur, x)
        if k in tab:
            cur = tab[k]
            continue
        acc |= cur << nb
        nb += w
        if nxt < 4096:
            tab[k] = nxt
            if nxt == 1 << w and w < 12:
                w += 1
            nxt += 1
        else:
            acc |= clear << nb
            nb += w
            tab, nxt, w = {}, end + 1, bits + 1
        cur = x
        while nb >= 8:
            out.append(acc & 255)
            acc >>= 8
            nb -= 8
    acc |= cur << nb
    nb += w
    if nxt == 1 << w and w < 12:
        w += 1
    acc |= end << nb
    nb += w
    while nb > 0:
        out.append(acc & 255)
        acc >>= 8
        nb -= 8
    return bytes(out)


def trim(b, k):
    """the GIF from picture k on; None when the first picture cannot be kept exactly"""
    w, h, f = struct.unpack('<HHB', b[6:11])
    head, fr = blocks(b)
    glob_pal = b[13:13 + 3 * 2 ** ((f & 7) + 1)] if f & 128 else b''
    canvas = [None] * (w * h)
    for start, at, end, delay, trans, disp in fr[:k + 1]:
        if disp > 1:
            return None
        x, y, fw, fh, fl = struct.unpack('<HHHHB', b[at + 1:at + 10])
        if fl & 64:
            return None                                  # interlaced: ours never are
        i = at + 10
        pal = glob_pal
        if fl & 128:
            n = 3 * 2 ** ((fl & 7) + 1)
            pal, i = b[i:i + n], i + n
        bits, i, data = b[i], i + 1, bytearray()
        while b[i]:
            data += b[i + 1:i + 1 + b[i]]
            i += b[i] + 1
        px = unlzw(bits, data, fw * fh)
        rgb = [bytes(pal[3 * c:3 * c + 3]) for c in range(len(pal) // 3)]
        for r in range(fh):
            o = (y + r) * w + x
            for c, v in enumerate(px[r * fw:(r + 1) * fw]):
                if v != trans:
                    canvas[o + c] = rgb[v]
    cols = sorted({c for c in canvas if c is not None})
    hole = None in canvas
    if len(cols) + hole > 256:
        return None
    idx = {c: n for n, c in enumerate(cols)}
    idx[None] = len(cols)
    bits = max(2, (len(cols) + hole - 1).bit_length())
    pal = b''.join(cols).ljust(3 * 2 ** bits, b'\0')
    data = lzw(bits, [idx[c] for c in canvas])
    sub = b''.join(bytes([len(data[q:q + 255])]) + data[q:q + 255] for q in range(0, len(data), 255)) + b'\0'
    first = (b'\x21\xf9\x04' + bytes([4 | hole]) + struct.pack('<H', fr[k][3]) + bytes([len(cols) if hole else 0]) + b'\0'
             + b'\x2c' + struct.pack('<HHHHB', 0, 0, w, h, 128 | (bits - 1)) + pal + bytes([bits]) + sub)
    return b[:head] + first + b[fr[k][2]:]


# ---------------------------------------------------------------- the runner's log
def takes(src):
    """[(name, gif, ms from the recording's start to the first key or click, or None)]"""
    out, seen, right = [], set(), {}
    for line in open(os.path.join(GL.HERE, 'tags', 'hand_names.txt'), encoding='utf-8'):
        if '\t' in line and not line.startswith('#'):    # recordings of another game than their name says
            k, v = line.strip().split('\t')
            right[k] = v
    for gif in sorted(glob.glob(os.path.join(src, '[0-9][0-9]_*_[0-9][0-9].gif'))):
        base = os.path.basename(gif)[:-4]
        item, no = base.rsplit('_', 1)
        name = right.get('%s/%s' % (os.path.basename(src), os.path.basename(gif)), item[3:])
        show = name if name not in seen else '%s_take%s' % (name, no)
        seen.add(name)
        text = open(os.path.join(src, item + '.txt'), encoding='utf-8').read()
        on = re.search(r'^(\d+)\t# recording %d on' % int(no), text, re.M)
        ev = re.search(r'^(\d+)\t(?:key down|click)', open(gif[:-4] + '.txt', encoding='utf-8').read(), re.M)
        out.append((show, name, gif, int(ev[1]) - int(on[1]) if on and ev else None))
    return out


def build(src, out, title, cut):
    games = set(GL.all_games())
    os.makedirs(os.path.join(out, 'games'))
    os.makedirs(os.path.join(out, 'tools'))
    open(os.path.join(out, 'settings.txt'), 'w').write('title: %s\noutput: GIF_HAND\n' % title)
    rows, total0, total1, n_cut, report = [], 0, 0, 0, []
    for show, name, gif, ms in takes(src):
        kind = 'game' if name in games else 'tool'
        b = open(gif, 'rb').read()
        fr = blocks(b)[1]
        secs = [0]
        for x in fr:
            secs.append(secs[-1] + x[3] / 100)
        k = 0
        if cut and ms is not None:
            k = max(j for j in range(len(fr)) if secs[j] <= max(0, ms / 1000 - LEAD))
            if secs[k] < MIN_CUT or secs[-1] - secs[k] < MIN_LEFT:
                k = 0
        new = trim(b, k) if k else b
        if new is None:
            k, new = 0, b
        n_cut += k > 0
        total0, total1 = total0 + len(b), total1 + len(new)
        if k:
            report.append('%s\t%.1f s cut of %.1f\t%d -> %d' % (show, secs[k], secs[-1], len(b), len(new)))
        path = os.path.join(kind + 's', show + '.gif')
        open(os.path.join(out, path), 'wb').write(new)
        left = secs[-1] - secs[k]
        rows.append({'kind': kind, 'name': show, 'category': kind + 's', 'gif': path, 'gif_bytes': len(new),
                     'by_hand': '%.1f s, %.1f pictures a second' % (left, (len(fr) - k) / max(left, .01)),
                     'source': os.path.basename(gif)})
    with open(os.path.join(out, 'timings.jsonl'), 'w') as f:
        f.writelines(json.dumps(r) + '\n' for r in rows)
    if cut:
        open(os.path.join(out, 'TRIMMED.txt'), 'w').write('\n'.join(report) + '\n')
    GL.OUT = out
    GL.S.update(GL.read_settings(os.path.join(out, 'settings.txt')))
    GL.page()
    readme(out, rows)
    g = [r for r in rows if r['kind'] == 'game']
    print('%d GIFs: %d of games (%.1f MB), %d of tools; %.1f MB -> %.1f MB, %d cut' % (
        len(rows), len(g), sum(r['gif_bytes'] for r in g) / 2**20, len(rows) - len(g), total0 / 2**20, total1 / 2**20, n_cut))
    print('games without a recording: ' + (', '.join(sorted(games - {n for _, n, _, _ in takes(src)})) or 'none'))


def readme(out, rows):
    """README.md: the gallery as GitHub shows a folder (the GIFs inline; index.html needs a browser)"""
    L = ['# %s' % GL.S['title'], '', 'Recorded by hand with the Sequential Runner (LIB_GIF), %d GIFs. '
         'The full page with groups by style: `index.html` (open it in a browser).' % len(rows), '']
    for kind in ('game', 'tool'):
        ds = sorted((r for r in rows if r['kind'] == kind), key=lambda r: r['name'].lower())
        if ds:
            L += ['## %ss' % kind, '']
            L += ['**%s** (%s, %.0f KB)  \n![%s](%s)\n' % (r['name'], r['by_hand'], r['gif_bytes'] / 1024, r['name'],
                                                         r['gif'].replace(os.sep, '/')) for r in ds]
    open(os.path.join(out, 'README.md'), 'w', encoding='utf-8').write('\n'.join(L))


def main(a):
    src = [x for x in a if not x.startswith('--')]
    if len(src) != 1 or not os.path.isdir(src[0]):
        sys.exit(__doc__)
    cut = '--trim' in a
    GL.S.update(GL.DEFAULTS)
    GL.S['output'] = 'GIF_HAND'
    title = 'Played by hand: our games and tools in Vibecode3D, its default look'
    if cut:
        out = GL.new_log_folder() + '_TRIMMED'
        os.rename(out[:-len('_TRIMMED')], out)
        title += ' (the warm-up cut off)'
    else:
        out = GL.new_log_folder()
    build(os.path.abspath(src[0]), out, title, cut)


if __name__ == '__main__':
    main(sys.argv[1:])
