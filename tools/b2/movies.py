"""Make translation/b2/movies.dat: the English lettering for the game's three movies.

  python -I tools/b2/movies.py <MOVIE folder of a clean copy> <ivconv.exe> [out.bin]     (needs numpy and Pillow)

Only needed to change the lettering; the result is kept in the repository and applied by installer/MovieEdits.cs
(format described there) while the movies are converted to a format today's Windows can play.
The file holds our own drawings and coordinates, no picture data of the movies.
  Open.avi   title plate, and the line of lettering above it
  About.avi  title plate
  Great.avi  ending: the two characters after "THE GREATEST RESTAURANT OF THE WORLD" and a company name in the credits
Frames count from 0.
"""
import gzip
import math
import struct
import subprocess
import sys
import tempfile
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

ROOT = Path(__file__).resolve().parents[2]
FONTS = Path(r"C:\Windows\Fonts")
TITLE, TITLE2, SUB = "THE BISTRO", "2", "~ Challenge the World!! ~"
ARC = "RESTAURANT MANAGEMENT SIMULATION GAME"
AWARD = "!!"
COMPANY = ("MediaKite", "Co., Ltd.")


class Movie:
    def __init__(self, name, w, h, frames):
        self.name, self.w, self.h, self.frames, self.bitmaps, self.ops = name, w, h, frames, [], []

    def bitmap(self, rgba):
        self.bitmaps.append(np.asarray(rgba, np.uint8))
        return len(self.bitmaps) - 1

    def copy(self, frame, pixels):
        """pixels: {(x, y): (source frame, sx, sy)} -> horizontal runs."""
        runs = []
        for (x, y), (f, sx, sy) in sorted(pixels.items(), key=lambda p: (p[0][1], p[0][0])):
            if runs:
                r = runs[-1]
                if r[1] == y and r[0] + r[2] == x and r[2] < 255 and r[3] == f and r[5] == sy and r[4] + r[2] == sx:
                    r[2] += 1
                    continue
            runs.append([x, y, 1, f, sx, sy])
        if runs:
            self.ops.append((frame, struct.pack("<HBI", frame, 1, len(runs)) + b"".join(struct.pack("<HHBHHH", *r) for r in runs)))

    def blend(self, frame, bmp, x, y, alpha=255, tint=255):
        self.ops.append((frame, struct.pack("<HBHhhBB", frame, 2, bmp, x, y, alpha, tint)))

    def swap(self, frame, bmp, x, y, alpha, ref):
        self.ops.append((frame, struct.pack("<HBHhhBH", frame, 3, bmp, x, y, alpha, ref)))

    def heal(self, frame, x0, y0, x1, y1):
        self.ops.append((frame, struct.pack("<HBHHHH", frame, 4, x0, y0, x1, y1)))

    def pack(self):
        n = self.name.encode("ascii")
        b = bytes([len(n)]) + n + struct.pack("<HHHH", self.w, self.h, self.frames, len(self.bitmaps))
        for m in self.bitmaps:
            b += struct.pack("<HH", m.shape[1], m.shape[0]) + m.tobytes()
        ops = [o for _, o in sorted(self.ops, key=lambda o: o[0])]
        return b + struct.pack("<I", len(ops)) + b"".join(ops)


def font(name, px):
    return ImageFont.truetype(str(FONTS / name), px)


def dilate(m, r):
    return np.asarray(Image.fromarray(m.astype(np.uint8) * 255).filter(ImageFilter.MaxFilter(2 * r + 1))) > 0


# ---------------------------------------------------------------- the title plate (our own drawing)
SS = 3
# inside of the plate's rim on a 640x480 title screen; each movie shows it at its own size and place
PLATE = [(50, 232), (70, 210), (110, 192), (160, 175), (240, 156), (320, 150), (400, 156), (480, 175), (530, 192),
         (570, 210), (590, 232), (590, 327), (50, 327)]


def plate(w, h, place, glow=None):
    """RGBA picture (w x h) of the plate's face with the English title. place: (x, y) -> movie coordinates."""
    rng = np.random.default_rng(2)
    W, H = w * SS, h * SS
    sx, sy = place(1, 0)[0] - place(0, 0)[0], place(0, 1)[1] - place(0, 0)[1]

    def at(x, y):
        px, py = place(x, y)
        return px * SS, py * SS
    mask = Image.new("L", (W, H))
    ImageDraw.Draw(mask).polygon([at(*p) for p in PLATE], fill=255)
    # face: dark bronze, lit in the middle, with a fine grain and small copper flecks
    yy, xx = np.mgrid[0:h, 0:w].astype(float)
    cx, cy = place(320, 235)
    d = np.hypot((xx - cx) / (300 * sx), (yy - cy) / (120 * sy))
    light = np.clip(1.25 - 0.55 * d, 0.6, 1.25)
    grain = rng.normal(0, 1, (h, w))
    grain = np.asarray(Image.fromarray((grain * 40 + 128).clip(0, 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(0.6)), float)
    face = np.stack([np.full((h, w), c, float) for c in (88, 76, 56)], -1) * light[..., None]
    face += ((grain - 128) * 1.1)[..., None]
    fleck = rng.random((h, w)) > 0.955
    face[fleck] = np.array((196, 138, 84)) * light[fleck][:, None]
    img = Image.fromarray(face.clip(0, 255).astype(np.uint8)).resize((W, H), Image.BICUBIC)

    def line(text, box, px):
        x0, y0 = at(box[0], box[1])
        x1, y1 = at(box[2], box[3])
        size = int(px * sy * SS)
        while True:
            f = font("georgiab.ttf", size)
            l, t, r, b = f.getbbox(text)
            if r - l <= (x1 - x0) and b - t <= (y1 - y0):
                break
            size -= 1
        x, y = (x0 + x1 - (r - l)) / 2 - l, (y0 + y1 - (b - t)) / 2 - t
        g = Image.new("L", (W, H))
        ImageDraw.Draw(g).text((x, y), text, 255, f)
        e = max(1, round(2 * sy * SS))
        s = max(1, round(3 * sy * SS))
        shadow = g.filter(ImageFilter.MaxFilter(2 * e + 1)).transform((W, H), Image.AFFINE, (1, 0, -s, 0, 1, -s)).filter(ImageFilter.GaussianBlur(e))
        img.paste((22, 18, 14), (0, 0), shadow.point(lambda v: v * 3 // 4))
        img.paste((99, 49, 33), (0, 0), g.filter(ImageFilter.MaxFilter(2 * e + 1)))
        ramp = np.linspace(0, 1, H)[:, None] * H
        k = np.clip((ramp - (y + t)) / max(1, b - t), 0, 1)
        col = (np.array((255, 232, 212)) * (1 - k) + np.array((236, 140, 62)) * k)[:, None, :]
        img.paste(Image.fromarray(np.broadcast_to(col, (H, W, 3)).astype(np.uint8)), (0, 0), g)
    line(TITLE, (84, 176, 478, 262), 92)
    line(TITLE2, (488, 184, 572, 266), 96)
    line(SUB, (90, 272, 550, 320), 40)
    out = np.asarray(img.resize((w, h), Image.BOX), float)
    if glow:                                                   # the flare shining on the plate's top edge
        gx, gy = place(*glow)
        g = np.exp(-np.hypot((xx - gx) / (90 * sx), (yy - gy) / (70 * sy)) ** 1.3) * 0.75
        out = out + (255 - out) * g[..., None]
    a = np.asarray(mask.filter(ImageFilter.GaussianBlur(SS * 0.6)).resize((w, h), Image.BOX))
    return np.dstack([out.clip(0, 255).astype(np.uint8), a])


def cropped(rgba):
    ys, xs = np.where(rgba[..., 3] > 0)
    x0, y0, x1, y1 = xs.min(), ys.min(), xs.max() + 1, ys.max() + 1
    return rgba[y0:y1, x0:x1], int(x0), int(y0)


def about(v):
    m = Movie("About.avi", 272, 200, len(v))
    # same picture as the title screen, smaller
    bmp, x, y = cropped(plate(272, 200, lambda px, py: (px * 0.425, py * 0.4167), glow=(284, 140)))
    b = m.bitmap(bmp)
    for n in range(len(v)):
        m.blend(n, b, x, y)
    return m


# ---------------------------------------------------------------- opening movie
def inpaint(img, mask, never, reach=26, r=3):
    """{(x, y): (sx, sy)}: fill the masked pixels with best-matching pixels from nearby in the same picture.
    never: pixels that are neither filled nor used."""
    img = img.astype(float).copy()
    known = ~mask & ~never
    good = ~dilate(~known, r)                                    # sources: whole window is real background
    H, W = mask.shape
    good[:r], good[-r:], good[:, :r], good[:, -r:] = False, False, False, False
    res = {}
    while (mask & ~known).any():
        edge = mask & ~known & dilate(known, 1)
        if not edge.any():
            break
        todo = sorted(zip(*np.where(edge)), key=lambda p: -known[max(0, p[0] - r):p[0] + r + 1, max(0, p[1] - r):p[1] + r + 1].sum())
        for y, x in todo:
            ya, yb, xa, xb = max(0, y - r), min(H, y + r + 1), max(0, x - r), min(W, x + r + 1)
            k = known[ya:yb, xa:xb]
            t = img[ya:yb, xa:xb]
            best = None
            for sy in range(max(r, y - reach), min(H - r, y + reach + 1)):
                for sx in range(max(r, x - reach), min(W - r, x + reach + 1)):
                    if not good[sy, sx]:
                        continue
                    s = img[sy - (y - ya):sy + (yb - y), sx - (x - xa):sx + (xb - x)]
                    e = (((s - t) ** 2).sum(-1) * k).sum()
                    if best is None or e < best[0]:
                        best = (e, sx, sy)
            if best is None:
                raise SystemExit(f"no background found near {x},{y}")
            img[y, x] = img[best[2], best[1]]
            known[y, x] = True
            res[int(x), int(y)] = (best[1], best[2])
    return res


def opening(v):
    last = len(v) - 1
    F = v[last].astype(int)
    m = Movie("Open.avi", 640, 480, len(v))
    reg = (slice(300, 470), slice(330, 630))
    d = (255 - F[reg]).astype(float)
    fade = [float(np.clip(((255 - v[n][reg].astype(float)) * d).sum() / (d * d).sum(), 0, 1)) for n in range(len(v))]
    frames = [n for n in range(len(v)) if fade[n] > 0.05]
    bmp, x, y = cropped(plate(640, 480, lambda px, py: (47 + (px - 33) * 0.9511, 46 + (py - 135) * 0.9423)))
    b = m.bitmap(bmp)
    # the arched line above the plate: erase (background taken from next to it), then English along the same arch
    R, G, B = F[..., 0], F[..., 1], F[..., 2]
    arch = 45 + 50 * ((np.arange(640) - 322) / 222) ** 2        # the rim's outer edge
    yy, xx = np.mgrid[0:480, 0:640]
    band = (yy < arch - 1) & (yy > arch - 34) & (xx > 88) & (xx < 556)
    text = band & (R > 95) & (R < 205) & (G > 40) & (G < 125) & (B < 72) & (R - B > 62) & (R - G > 28)
    solid = np.asarray(Image.fromarray(text.astype(np.uint8) * 255).filter(ImageFilter.BoxBlur(1.5)), int) > 110
    text = dilate(solid, 2) & (yy < arch - 1)
    y1 = int(arch[88:556].max()) + 2
    fill = inpaint(F[:y1], text[:y1], yy[:y1] >= arch[None, :] - 1)

    size = 17
    f = font("arialbd.ttf", size * 4)
    gap = 1.6
    adv = [f.getlength(ch) / 4 + gap for ch in ARC]
    total = sum(adv)
    layer = Image.new("RGBA", (640 * 2, 110 * 2))
    slope = np.gradient(arch)
    seg = np.cumsum(np.hypot(1, slope))
    pos = seg[324] - total / 2
    for ch, a in zip(ARC, adv):
        s = pos + a / 2
        cx = float(np.interp(s, seg, np.arange(640)))
        ang = math.degrees(math.atan(np.interp(cx, np.arange(640), slope)))
        g = Image.new("L", (160, 160))
        ImageDraw.Draw(g).text((80, 104), ch, 255, f, anchor="ms")
        g = g.rotate(-ang, Image.BICUBIC, center=(80, 104)).resize((80, 80), Image.BOX)
        o = g.filter(ImageFilter.MaxFilter(5))
        base = float(np.interp(cx, np.arange(640), arch)) - 7
        at = (round(cx * 2 - 40), round(base * 2 - 52))
        t = Image.new("RGBA", layer.size)
        t.paste((58, 22, 10, 255), at, o)
        t.paste((255, 190, 112, 255), at, g)
        layer = Image.alpha_composite(layer, t)
        pos += a
    arc, ax, ay = cropped(np.asarray(layer.resize((640, 110), Image.BOX)))
    ab = m.bitmap(arc)
    for n in frames:
        al = round(fade[n] * 255)
        m.copy(n, {p: (n, *s) for p, s in fill.items()})
        m.blend(n, ab, ax, ay, 255, al)
        m.swap(n, b, x, y, al, last)
    return m


# ---------------------------------------------------------------- ending movie
def resize_to(img, s):
    return img.resize((max(1, round(img.width * s)), max(1, round(img.height * s))), Image.LANCZOS)


def award(m, v):
    """After WORLD: two red characters that move, hold and zoom with the line. Follow the line; heal; draw "!!"."""
    ref = 45
    # the line's red and yellow lettering: how much darker than the curtain (blue channel is strongest for yellow,
    # green for red)
    def ink(n):
        f = v[n].astype(float)
        return np.clip(232 - f[..., 1], 0, None)
    box = (174, 126, 490, 186)                                 # both lines in frame ref
    T = ink(ref)[box[1]:box[3], box[0]:box[2]]
    track = {}
    prev = (1.0, 0.0, 0.0)
    for n in list(range(ref, 36, -1)) + list(range(ref + 1, 64)):
        if n == ref + 1:
            prev = track[ref]
        I = ink(n)
        best = None
        small = n > ref + 4
        for s in (np.arange(prev[0] - 0.02, prev[0] + 0.16, 0.01) if small else (1.0,)):
            t = np.asarray(Image.fromarray(T.astype(np.float32)).resize((round(T.shape[1] * s), round(T.shape[0] * s)), Image.BILINEAR))
            t0 = t - t.mean()
            X, Y = box[0] + prev[1], box[1] + prev[2]
            for dx in range(-26 if small else -2, 4, 1):
                for dy in range(-16, 10):
                    x, y = round(X + dx), round(Y + dy)
                    xa, ya = max(0, -x), max(0, -y)
                    xb, yb = min(t.shape[1], 640 - x), min(t.shape[0], 480 - y)
                    if (xb - xa) < 200 or yb - ya < 16:
                        continue
                    a = t0[ya:yb, xa:xb]
                    i = I[y + ya:y + yb, x + xa:x + xb]
                    a1, i1 = a - a.mean(), i - i.mean()
                    c = (a1 * i1).sum() / math.sqrt((a1 ** 2).sum() * (i1 ** 2).sum() + 1e-6)
                    if best is None or c > best[0]:
                        best = (c, s, x - box[0], y - box[1])
        track[n] = best[1:]
        prev = best[1:]
        print(f"  award frame {n}: fit {best[0]:.3f} scale {best[1]:.2f} at {best[2]},{best[3]}")
    for n in (64, 65, 66):                                     # almost faded out: the zoom goes on at the same speed
        track[n] = tuple(2 * a - b for a, b in zip(track[n - 1], track[n - 2]))
    # lettering strength, against frame ref
    def strength(n):
        s, dx, dy = track[n]
        x0, y0 = box[0] + dx + round(4 * s), box[1] + dy + round(34 * s)      # "OF THE"
        x0, w, h = max(0, x0 + round(60 * s)), round(60 * s), round(24 * s)
        return np.percentile(ink(n)[max(0, y0):y0 + h, x0:x0 + w], 95)
    top = strength(ref)
    f = font("ariblk.ttf", 112)
    big = Image.new("RGBA", (200, 170))
    d = ImageDraw.Draw(big)
    d.text((14, 10), AWARD, (150, 24, 10, 255), f)
    d.text((8, 4), AWARD, (236, 52, 40, 255), f)
    big = Image.fromarray(cropped(np.asarray(big))[0])
    # the two characters in frame ref
    cx0, cy0, cx1, cy1 = 426, 150, 490, 188
    for n, (s, dx, dy) in sorted(track.items()):
        def at(x, y):
            return box[0] + dx + (x - box[0]) * s, box[1] + dy + (y - box[1]) * s
        (xa, ya), (xb, yb) = at(cx0, cy0), at(cx1, cy1)
        xa, ya, xb, yb = round(xa), round(ya), min(640, round(xb)), round(yb)
        if yb <= 1 or xa >= 640:
            continue
        m.heal(n, max(0, xa), max(0, ya), xb, max(1, yb))
        al = float(np.clip(strength(n) / top, 0, 1))
        if al < 0.06:
            continue
        mark = resize_to(big, 23 * s / big.height)
        x, y = at(431, 155)
        m.blend(n, m.bitmap(np.asarray(mark)), round(x), round(y), round(al * 255))


def ending(v):
    m = Movie("Great.avi", 640, 480, len(v))
    award(m, v)
    company(m, v)
    return m


NAME_REF = 290                                                 # the name on black, between two restaurants


def company(m, v):
    """The company name scrolls up over the restaurants: put back the background, draw the English name."""
    ref = NAME_REF
    g = v[ref][:, 200:440].min(-1).astype(int)
    rows = (g > 170).sum(1) > 0
    blocks, y = [], 0
    while y < 480:
        if rows[y]:
            s = y
            while y < 480 and rows[y]:
                y += 1
            blocks.append((s, y))
        y += 1
    print("  text rows in frame", ref, blocks)
    # "Sales&Promotion" is the widest line; the name is the two lines below it
    k = next(i for i, (a, b) in enumerate(blocks) if b - a > 8 and 205 <= np.where((g[a:b] > 170).any(0))[0].min() + 200 <= 225
             and np.where((g[a:b] > 170).any(0))[0].max() + 200 > 400)
    head, l1, l2 = blocks[k], blocks[k + 1], blocks[k + 2]
    top, bottom = l1[0], l2[1]
    tpl = (g > 170)[head[0]:bottom]
    off = top - head[0]
    white = np.stack([f[:, 200:440].min(-1) for f in v]).astype(np.int16)

    # follow "heading + name" through the movie: every template pixel must be white
    where = {}
    y = head[0]
    for rng in (range(ref, len(v)), range(ref - 1, 60, -1)):
        y = head[0]
        for n in rng:
            best = None
            for dy in range(-7, 8):
                yy = y + dy
                a, b = max(0, -yy), min(len(tpl), 480 - yy)
                if b - a < 6:
                    continue
                t = tpl[a:b]
                if t.sum() < 40:
                    continue
                w = white[n][yy + a:yy + b]
                sc = w[t].mean() - 0.35 * w[~t].mean()
                if best is None or sc > best[0]:
                    best = (sc, yy, w[t].mean())
            if best is None or best[2] < 150:
                break
            y = best[1]
            where[n] = y
    ns = sorted(where)
    fit = np.polyfit(ns, [where[n] for n in ns], 1)
    print(f"  name in frames {ns[0]}..{ns[-1]}, {fit[0]:.3f} px per frame, "
          f"largest deviation {max(abs(np.polyval(fit, n) - where[n]) for n in ns):.1f}")
    for n in range(ns[0] - 12, ns[-1] + 14):                   # entering / leaving the picture
        where.setdefault(n, round(float(np.polyval(fit, n))))

    # all credit text, as one long strip that scrolls: darkest value seen at each place stays white only for text
    lo, hi = min(where.values()), max(where.values())
    strip = np.full((480 - lo + hi + 480, 240), 255, np.int16)
    seen = np.zeros(len(strip), int)
    for n, yy in where.items():
        o = hi - yy
        strip[o:o + 480] = np.minimum(strip[o:o + 480], white[n])
        seen[o:o + 480] += 1
    alltext = dilate((strip > 120) & (seen[:, None] > 3), 4)

    name = np.zeros((bottom - top + 12, 240), bool)
    name[6:-6] = (g > 60)[top:bottom]
    name = dilate(name, 4)
    # Scenes change through an iris (a shrinking, then growing circle on black). Whole-picture frames of a scene
    # supply its background; in iris frames only what is inside the circle.
    corner = np.stack([f[200:280, 4:60].max(-1).mean() + f[200:280, 580:636].max(-1).mean() for f in v])
    black = np.stack([f[40:440, 8:632].max(-1).mean() for f in v])
    full, scene, cuts = {}, {}, []
    names = [n for n in sorted(where) if 0 <= n < len(v)]
    iris = [n for n in names if corner[n] < 8]
    for n in iris:
        if not cuts or n - cuts[-1][-1] > 3:
            cuts.append([])
        cuts[-1].append(n)
    cuts = [min(c, key=lambda n: black[n]) for c in cuts]
    for n in names:
        scene[n] = sum(n > c for c in cuts)

    def circle(n):
        """Centre and radius of the iris in frame n, or None for a whole picture."""
        o = hi - where[n]
        lit = v[n].max(-1) > 30
        lit[:, 200:440] &= ~alltext[o:o + 480]
        lit[:, 180:200] = lit[:, 440:460] = False              # ends of the long lines
        lit = np.asarray(Image.fromarray(lit.astype(np.uint8) * 255).filter(ImageFilter.MedianFilter(5))) > 0
        edge = lit[6:474, [8, 9, 630, 631]].mean()
        yy, xx = np.where(lit)
        if not len(xx):
            return 320.0, 240.0, 0.0
        rad = float(np.percentile(np.hypot(xx - 320, yy - 240), 99.7))
        return None if edge > 0.5 and rad > 385 else (320.0, 240.0, rad)
    irises = {n: circle(n) for n in names}
    print("  iris frames:", {n: round(c[2]) for n, c in irises.items() if c})

    lines = []
    for text in COMPANY:
        f = font("arialbd.ttf", 23 * 4)
        l, t, r, b = f.getbbox(text)
        lines.append((text, f, l, r))
    pw, ph = 240, bottom - top + 14
    g2 = Image.new("L", (pw * 4, ph * 4))
    centre = [(np.where((g[a:b] > 170).any(0))[0].min() + np.where((g[a:b] > 170).any(0))[0].max()) / 2 for a, b in (l1, l2)]
    for (text, f, l, r), (a, b), c in zip(lines, (l1, l2), centre):
        base = (b - top + 7 - 3) * 4
        ImageDraw.Draw(g2).text((c * 4, base), text, 255, f, anchor="ms", stroke_width=1)
    sh = g2.filter(ImageFilter.MaxFilter(9)).filter(ImageFilter.GaussianBlur(4)).resize((pw, ph), Image.BOX)
    ink = g2.resize((pw, ph), Image.BOX)
    pic = Image.new("RGBA", (pw, ph), (0, 0, 0, 0))
    pic.putalpha(sh.point(lambda q: min(255, q * 5 // 4)))
    pic = Image.alpha_composite(pic, Image.merge("RGBA", [Image.new("L", (pw, ph), 255)] * 3 + [ink]))
    bmp = m.bitmap(np.asarray(pic))

    missing = 0
    for n in sorted(where):
        if not 0 <= n < len(v):
            continue
        y0 = where[n] + off
        if y0 - 7 >= 480 or y0 + len(name) < 0:
            continue
        ys, xs = np.where(name)
        pts = [(x + 200, y + y0 - 6) for x, y in zip(xs, ys) if 0 <= y + y0 - 6 < 480]
        todo = set(pts)
        out = {}
        ring = irises[n]
        if ring:                                               # outside the circle: black
            for p in list(todo):
                if math.hypot(p[0] - ring[0], p[1] - ring[1]) > ring[2]:
                    out[p] = (n, 2, 2)
                    todo.discard(p)
        for k in sorted((k for k in names if k != n and scene[k] == scene[n] and not irises[k]), key=lambda k: abs(k - n)):
            if not todo:
                break
            o = hi - where[k]
            for p in list(todo):
                if not alltext[o + p[1], p[0] - 200]:
                    out[p] = (k, p[0], p[1])
                    todo.discard(p)
        # never free of text in this scene: the nearest text-free pixel of the same frame
        if todo:
            o = hi - where[n]
            free = ~alltext[o:o + 480]
            for p in todo:
                best = None
                for r in range(1, 40):
                    for qx, qy in ((p[0] - r, p[1]), (p[0] + r, p[1]), (p[0], p[1] - r), (p[0], p[1] + r)):
                        if 200 <= qx < 440 and 0 <= qy < 480 and free[qy, qx - 200]:
                            best = (n, qx, qy)
                            break
                    if best:
                        break
                if best:
                    out[p] = best
                else:
                    missing += 1
        m.copy(n, {(int(a), int(b)): tuple(int(q) for q in s) for (a, b), s in out.items()})
        m.blend(n, bmp, 200, y0 - 7)
    print("  pixels without a background:", missing)


def decode(ivconv, avi, w, h, tmp):
    raw = Path(tmp) / (avi.stem + ".rgb")
    subprocess.run([str(ivconv), "--dump-rgb", str(avi), str(raw)], check=True, stdout=subprocess.DEVNULL)
    return np.fromfile(raw, np.uint8).reshape(-1, h, w, 3)


def main():
    src, ivconv = Path(sys.argv[1]), Path(sys.argv[2]).resolve()
    out = Path(sys.argv[3]) if len(sys.argv) > 3 else ROOT / "translation" / "b2" / "movies.dat"
    movies = []
    with tempfile.TemporaryDirectory() as tmp:
        for name, w, h, make in (("ABOUT.AVI", 272, 200, about), ("Open.avi", 640, 480, opening), ("GREAT.AVI", 640, 480, ending)):
            print(name)
            movies.append(make(decode(ivconv, src / name, w, h, tmp)))
    data = b"BMV1" + struct.pack("<H", len(movies)) + b"".join(m.pack() for m in movies)
    out.write_bytes(gzip.compress(data, 9, mtime=0))
    print(f"{out.name}: {out.stat().st_size:,} bytes")


if __name__ == "__main__":
    main()
