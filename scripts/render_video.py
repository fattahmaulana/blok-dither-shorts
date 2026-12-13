"""Compose a calm motivation short from one config file, video.json, in the working folder.

  3D frames (r3d/<job>/) -> 2D zoom crop -> palette dither 216x384 -> scene effects
  -> x5 nearest upscale to 1080x1920 -> crisp gold serif kinetic text and cards.

Usage (run inside your project folder):
  python3 render_video.py sheet NAME t1 t2 ...    contact sheet of frames at these times (quarter size)
  python3 render_video.py still NAME t            one full-size frame
  python3 render_video.py scene NAME t0 t1        encode t0..t1 to NAME.mp4 (silent)
  python3 render_video.py all NAME                encode the whole video in 10 s parts, then join them

video.json keys (see examples/video.json):
  total      length of the video in seconds
  vo         seconds of silence before the voice starts (text times are voice times)
  shots      list of {start, end, job, zoom:[z0,z1], focus:[x,y], loop, effects:[...]}
             focus is in 216x384 pixels. A shot cross-fades in over 0.5 s unless "cut": true.
  blocks     kinetic text: list of blocks, each a list of [t0, t1, "text with *gold italic* and #Big words"]
  notes      small italic line under a block: {block, text, start}
  cards      source card: {start, end, lines:[[text, "n"|"i"]], author, year}
Effects: {type, start, end, ramp, amount, ...}
  darken | desat | tint (color [r,g,b]) | rain | rays | warm_flash | marks (squares:[[key,t],...] on the board world)
"""
import sys, os, math, json, re, subprocess
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np, cv2
from PIL import Image, ImageDraw, ImageFont
from scipy import ndimage as ndi
from common import W, H, S, FPS, ss, BAY, X, Y
from post import make_palette, dither

HERE = os.getcwd()
FONTS = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'assets', 'fonts')
CFG = json.load(open(os.path.join(HERE, 'video.json')))
VO = CFG.get('vo', 0.1); TOTAL = CFG['total']
FW, FH = W * S, H * S
CREAM = (241, 232, 214); GOLD = (232, 184, 96); DIM = (170, 160, 150)

def font(size, italic=False, weight=500):
    f = ImageFont.truetype(f'{FONTS}/CormorantGaramond{"-Italic" if italic else ""}-Variable.ttf', size)
    try: f.set_variation_by_axes([weight])
    except Exception: pass
    return f
F_MAIN = font(70, False, 500); F_EM = font(74, True, 600)
F_BIG = font(150, False, 600); F_SMALL = font(40, False, 500); F_SMALLI = font(42, True, 500)
FONTMAP = {'n': F_MAIN, 'em': F_EM, 'big': F_BIG}

# ---------------------------------------------------------------- 3D sources
RAW, PAL, MASKS = {}, {}, {}
def raw(job):
    if job in RAW: return RAW[job]
    d = f'{HERE}/r3d/{job}'
    files = sorted(f for f in os.listdir(d) if re.fullmatch(r'\d{3}\.png', f))
    img = np.array([np.asarray(Image.open(f'{d}/{f}').convert('RGB')) for f in files])
    RAW[job] = img
    PAL[job] = make_palette([Image.fromarray(img[i]) for i in range(0, len(img), max(1, len(img) // 6))], n=40)
    return img
def crop_m(hh, ww, z, fx, fy):
    oh, ow = hh // 2, ww // 2; cw, ch = ww / z, hh / z
    cx = np.clip(fx * 2, cw / 2, ww - cw / 2); cy = np.clip(fy * 2, ch / 2, hh - ch / 2)
    x0, y0 = cx - cw / 2, cy - ch / 2
    return np.float32([[ow / cw, 0, -x0 * ow / cw], [0, oh / ch, -y0 * oh / ch]]), (ow, oh)
def view(job, i, z=1.0, fx=108, fy=192, loop=True):
    img = raw(job); n = len(img)
    i = i % n if loop else min(max(i, 0), n - 1)
    hh, ww = img.shape[1:3]
    if z < 1.01: src = cv2.resize(img[i], (ww // 2, hh // 2), interpolation=cv2.INTER_AREA)
    else:
        M, sz = crop_m(hh, ww, z, fx, fy); src = cv2.warpAffine(img[i], M, sz, flags=cv2.INTER_AREA)
    return dither(None, PAL[job], sat=1.1, spread=0.075, pre=src.astype(np.float32) / 255.0).copy()
def view_mask(job, i, z=1.0, fx=108, fy=192):
    if job not in MASKS:
        d = f'{HERE}/r3d/{job}'
        files = sorted(f for f in os.listdir(d) if re.fullmatch(r'm\d{3}\.png', f))
        MASKS[job] = np.array([np.asarray(Image.open(f'{d}/{f}').convert('RGBA'))[..., 3] for f in files])
    m = MASKS[job][i % len(MASKS[job])]
    M, sz = crop_m(*m.shape, z, fx, fy)
    return cv2.warpAffine(m, M, sz, flags=cv2.INTER_AREA) > 100

# ---------------------------------------------------------------- low-res effects
RNG = np.random.default_rng(3)
DUST = RNG.uniform(0, 1, (46, 4)); RAIN = RNG.uniform(0, 1, (120, 3))
def dust(a, v, amt=1.0):
    for (x0, y0, sp, ph) in DUST:
        x = (x0 * W + 6 * math.sin(v * 0.5 + ph * 6)) % W; y = (y0 * H - v * (4 + 8 * sp)) % H
        tw = 0.5 + 0.5 * math.sin(v * (1.5 + sp * 2) + ph * 9)
        if tw * amt < 0.35: continue
        xi, yi = int(x), int(y); a[yi, xi] = (255, 220, 150) if tw > 0.8 else (200, 160, 90)
        if tw > 0.9 and 0 < xi < W - 1 and 0 < yi < H - 1:
            a[yi, xi - 1] = a[yi, xi + 1] = a[yi - 1, xi] = a[yi + 1, xi] = (150, 110, 60)
VIG = None
def vignette(a, k=0.5):
    global VIG
    if VIG is None:
        r = np.sqrt(((X - 108) / 118) ** 2 + ((Y - 200) / 210) ** 2); VIG = 1 - np.clip((r - 0.55) / 0.6, 0, 1)
    a[:] = (a.astype(np.float32) * (1 - k * (1 - VIG))[..., None]).astype(np.uint8)
def darken(a, k): a[:] = (a.astype(np.float32) * (1 - k)).astype(np.uint8)
def tint(a, col, k):
    kk = np.asarray(k, np.float32)
    if kk.ndim == 2: kk = kk[..., None]
    a[:] = (a.astype(np.float32) * (1 - kk) + np.array(col, np.float32) * kk).astype(np.uint8)
def desat(a, k):
    f = a.astype(np.float32); a[:] = (f * (1 - k) + f.mean(2, keepdims=True) * k).astype(np.uint8)
def rain(a, v, amt):
    if amt <= 0: return
    im = Image.fromarray(a); d = ImageDraw.Draw(im)
    for x0, y0, sp in RAIN:
        if sp > amt: continue
        y = (y0 * (H + 40) + v * (150 + 80 * sp)) % (H + 40) - 20; x = (x0 * (W + 40) - y * 0.18) % (W + 40) - 20
        d.line([(x, y), (x - 1.5, y + 7)], fill=(120, 140, 190), width=1)
    a[:] = np.asarray(im)
def rays(a, k, v):
    if k <= 0: return
    m = np.zeros((H, W), np.float32)
    for j, ang in enumerate((-0.32, -0.12, 0.08, 0.26)):
        c = 108 + Y * math.tan(ang); w = 6 + Y * 0.12
        m = np.maximum(m, np.clip(1 - np.abs(X - c) / w, 0, 1) * (0.7 + 0.3 * math.sin(v * 1.3 + j)))
    tint(a, (255, 200, 120), m * np.clip(1 - Y / 330, 0, 1) * 0.35 * k)
def xmark(a, x, y, k, s=8):
    im = Image.fromarray(a); d = ImageDraw.Draw(im); r = s * (0.6 + 0.4 * min(k * 1.5, 1)); col = (230, 70, 58)
    for w_, c_ in ((4, (40, 8, 8)), (2, col)):
        d.line([(x - r, y - r * 0.55), (x + r, y + r * 0.55)], fill=c_, width=w_)
        d.line([(x - r, y + r * 0.55), (x + r, y - r * 0.55)], fill=c_, width=w_)
    a[:] = np.asarray(im)
def marks(a, shot, e, v, z, fx, fy, fi):
    """red 'no move' squares around the avatar on the board world. Needs MASK=1 frames for the job."""
    pts = json.load(open(f'{HERE}/r3d/{shot["job"]}/points.json'))
    avm = ndi.binary_dilation(view_mask(shot['job'], fi, z, fx, fy)); base = a.copy()
    mp = lambda p: (fx + (p[0] * W - fx) * z, fy + (p[1] * H - fy) * z)
    pulse_t = e.get('pulse')
    for key, t0 in e['squares']:
        k = ss(t0, t0 + 0.3, v)
        if k <= 0: continue
        pulse = 1.0 + (0.5 * max(0, math.sin((v - pulse_t) * 8)) if pulse_t and pulse_t < v < pulse_t + 1.8 else 0)
        poly = [mp(p) for p in pts.get('corners', pts['sq'].get('corners', {}))[key]]
        mim = Image.new('L', (W, H), 0); ImageDraw.Draw(mim).polygon(poly, fill=255); m = np.asarray(mim) > 0
        tint(a, (190, 35, 28), 0.42 * k * min(pulse, 1.4) * m.astype(np.float32))
        a[(m & ~ndi.binary_erosion(m)) & (BAY < 0.7 * k)] = (235, 80, 60)
        xmark(a, *mp(pts['sq'][key]), k)
    a[avm] = base[avm]

def env_k(e, v):
    s, t, r = e.get('start', -99), e.get('end', 999), e.get('ramp', 0.6)
    return ss(s, s + r, v) * (1 - ss(t - r, t, v)) * e.get('amount', 1.0)

# ---------------------------------------------------------------- shots
SHOTS = sorted(CFG['shots'], key=lambda s: s['start'])
def shot_at(v):
    cur = SHOTS[0]
    for s in SHOTS:
        if v >= s['start']: cur = s
    return cur
def low_shot(s, v):
    p = ss(s['start'], s['end'], v)
    z0, z1 = s.get('zoom', [1.0, 1.0]); z = z0 + (z1 - z0) * p
    fx, fy = s.get('focus', [108, 192])
    if s.get('loop', True): fi = int(round(v * FPS))
    else: fi = int(round((v - s['start']) * FPS))
    a = view(s['job'], fi, z, fx, fy, s.get('loop', True))
    for e in s.get('effects', []):
        k = env_k(e, v)
        if k <= 0 and e['type'] != 'marks': continue
        t = e['type']
        if t == 'darken': darken(a, k)
        elif t == 'desat': desat(a, k)
        elif t == 'tint': tint(a, e.get('color', (255, 200, 130)), k)
        elif t == 'rain': rain(a, v, k)
        elif t == 'rays': rays(a, k, v)
        elif t == 'warm_flash': tint(a, (255, 210, 140), k * math.sin(math.pi * min(max((v - e['start']) / max(e['end'] - e['start'], 0.01), 0), 1)))
        elif t == 'marks': marks(a, s, e, v, z, fx, fy, fi)
    vignette(a, s.get('vignette', 0.5)); dust(a, v, s.get('dust', 1.0))
    return a
def frame_low(v):
    s = shot_at(v); a = low_shot(s, v)
    if not s.get('cut') and s is not SHOTS[0] and v < s['start'] + 0.5:
        i = SHOTS.index(s); b = low_shot(SHOTS[i - 1], s['start'] - 0.02); k = ss(s['start'], s['start'] + 0.5, v)
        a = (b.astype(np.float32) * (1 - k) + a.astype(np.float32) * k).astype(np.uint8)
    return a

# ---------------------------------------------------------------- kinetic text
BLOCKS = [[tuple(x) for x in blk] for blk in CFG['blocks']]
def syl(w): return max(1, len(re.findall(r'[aiueo]+', w.lower())))
WORDS = []
for bi, blk in enumerate(BLOCKS):
    for (t0, t1, txt) in blk:
        ws = txt.split(); tot = sum(syl(w) for w in ws); t = t0
        for w in ws:
            st = 'big' if w.startswith('#') else ('em' if w.startswith('*') and w.endswith('*') else 'n')
            WORDS.append((bi, w.strip('*#'), t, st)); t += (t1 - t0) * syl(w) / tot
BSTART = [b[0][0] for b in BLOCKS]; BEND = [b[-1][1] for b in BLOCKS]
def layout(bi):
    lines, cur, cw = [], [], 0
    for (b, w, t, st) in WORDS:
        if b != bi: continue
        wd = FONTMAP[st].getlength(w)
        prev_big = cur and cur[-1][1] == 'big'
        if cur and (cw + 18 + wd > 880 or st == 'big' or prev_big): lines.append(cur); cur, cw = [], 0   # a #Big word gets its own line
        cur.append((w, st, wd, t)); cw += (18 if cw else 0) + wd
    if cur: lines.append(cur)
    return lines
LAYOUT = [layout(i) for i in range(len(BLOCKS))]
NOTES = {n['block']: n for n in CFG.get('notes', [])}
TEXT_TOP = CFG.get('text_top', 330)

def draw_text(img, v):
    cur = None
    for i in range(len(BLOCKS)):
        if v >= BSTART[i] - 0.05: cur = i
    if cur is None: return
    hold_end = min(BSTART[cur + 1] - 0.15, BEND[cur] + 2.2) if cur + 1 < len(BLOCKS) else 999
    fo = 1.0 - ss(hold_end, hold_end + 0.35, v)
    if fo <= 0: return
    ov = Image.new('RGBA', img.size, (0, 0, 0, 0)); d = ImageDraw.Draw(ov); y = TEXT_TOP
    for line in LAYOUT[cur]:
        big = any(st == 'big' for _, st, _, _ in line)
        x = (FW - sum(wd for _, _, wd, _ in line) - 18 * (len(line) - 1)) / 2
        for (w, st, wd, t) in line:
            a = ss(t - 0.05, t + 0.3, v) * fo
            if a > 0:
                yy = y + (1 - ss(t - 0.05, t + 0.35, v)) * 14 + (6 if st == 'em' else 0)
                d.text((x + 3, yy + 4), w, font=FONTMAP[st], fill=(0, 0, 0, int(150 * a)))
                d.text((x, yy), w, font=FONTMAP[st], fill=(*(GOLD if st != 'n' else CREAM), int(255 * a)))
            x += wd + 18
        y += 170 if big else 92
    n = NOTES.get(cur)
    if n and v > n['start']:
        a = ss(n['start'], n['start'] + 0.5, v) * fo; wd = F_SMALLI.getlength(n['text'])
        d.text(((FW - wd) / 2, y + 10), n['text'], font=F_SMALLI, fill=(*DIM, int(230 * a)))
    img.paste(ov, (0, 0), ov)

def draw_cards(img, v):
    for c in CFG.get('cards', []):
        k = ss(c['start'], c['start'] + 0.6, v) * (1 - ss(c['end'] - 0.4, c['end'], v))
        if k <= 0: continue
        ov = Image.new('RGBA', img.size, (0, 0, 0, 0)); d = ImageDraw.Draw(ov)
        x0, y0, w, h = 330, 700, 420, 560; dy = (1 - k) * 30
        d.rectangle([x0, y0 + dy, x0 + w, y0 + h + dy], fill=(22, 16, 14, int(235 * k)), outline=(*GOLD, int(255 * k)), width=4)
        d.rectangle([x0 + 18, y0 + 18 + dy, x0 + w - 18, y0 + h - 18 + dy], outline=(*GOLD, int(120 * k)), width=2)
        for j, (s_, sty) in enumerate(c['lines']):
            f, col = (F_SMALLI, GOLD) if sty == 'i' else (F_SMALL, CREAM)
            d.text((x0 + (w - f.getlength(s_)) / 2, y0 + 120 + j * 62 + dy), s_, font=f, fill=(*col, int(255 * k)))
        if c.get('author'):
            d.text((x0 + (w - F_SMALLI.getlength(c['author'])) / 2, y0 + h - 150 + dy), c['author'], font=F_SMALLI, fill=(*GOLD, int(255 * k)))
        if c.get('year'):
            d.text((x0 + (w - F_SMALL.getlength(str(c['year']))) / 2, y0 + h - 95 + dy), str(c['year']), font=F_SMALL, fill=(*DIM, int(255 * k)))
        img.paste(ov, (0, 0), ov)

def frame(t):
    v = t - VO
    big = cv2.resize(frame_low(max(v, 0)), (FW, FH), interpolation=cv2.INTER_NEAREST)
    img = Image.fromarray(big); draw_cards(img, v); draw_text(img, v)
    out = np.asarray(img).copy()
    fade = ss(0, 0.6, t) * (1 - ss(TOTAL - 1.6, TOTAL - 0.1, t))
    if fade < 1: out = (out.astype(np.float32) * fade).astype(np.uint8)
    return out

def encode(name, t0, t1):
    f0, f1 = round(t0 * FPS), round(t1 * FPS); tmp = f'{HERE}/{name}.tmp.mp4'
    p = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{FW}x{FH}', '-r', str(FPS), '-i', '-',
                          '-c:v', 'libx264', '-crf', '18', '-preset', 'veryfast', '-pix_fmt', 'yuv420p', tmp], stdin=subprocess.PIPE)
    for f in range(f0, f1): p.stdin.write(frame(f / FPS).tobytes())
    p.stdin.close()
    if p.wait() == 0: os.replace(tmp, f'{HERE}/{name}.mp4')

if __name__ == '__main__':
    cmd, name = sys.argv[1], sys.argv[2]
    if cmd == 'sheet':
        Image.fromarray(np.hstack([frame(float(t) + VO)[::4, ::4] for t in sys.argv[3:]])).save(f'{HERE}/{name}.png')
    elif cmd == 'still':
        Image.fromarray(frame(float(sys.argv[3]) + VO)).save(f'{HERE}/{name}.png')
    elif cmd == 'scene':
        encode(name, float(sys.argv[3]), float(sys.argv[4]))
    elif cmd == 'all':
        parts, t = [], 0.0
        while t < TOTAL - 1e-6:
            pn = f'{name}_part{len(parts):02d}'; encode(pn, t, min(t + 10, TOTAL)); parts.append(pn); t += 10
        open(f'{HERE}/{name}_list.txt', 'w').write(''.join(f"file '{p}.mp4'\n" for p in parts))
        subprocess.run(['ffmpeg', '-v', 'error', '-y', '-f', 'concat', '-safe', '0', '-i', f'{HERE}/{name}_list.txt', '-c', 'copy', f'{HERE}/{name}.mp4'], check=True)
