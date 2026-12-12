"""Gentle moving effects laid over still pictures (rain, fog, light rays, dust, fireflies, stars ...).

Each effect is drawn as a black video with bright moving parts; it is blended over the picture with
"screen", so black changes nothing and only the bright parts show. Drawn at half size (soft look,
fast on the free GitHub computer) and scaled up by ffmpeg. The scene note "ইফেক্ট: ..." in the
script picks the effect; without one, a fitting effect is guessed from the picture description.
"""
import math
import re
import subprocess

import numpy as np

EW, EH = 540, 960  # effect drawing size (half of 1080x1920)

# words in the scene note -> effect
WORDS = [
    ("rain", r"বৃষ্টি|rain|drizzle"),
    ("snow", r"তুষার|বরফ পড়|snow"),
    ("fog", r"কুয়াশা|ধোঁয়া|মেঘ সরে|মেঘ ভেসে|fog|mist|haze|smoke|cloud"),
    ("rays", r"আলোর রশ্মি|রশ্মি|সূর্যের আলো|light ray|sun ?beam|god ?ray|rays"),
    ("fireflies", r"জোনাকি|firefl"),
    ("stars", r"তারা|star|twinkl"),
    ("flicker", r"মোমবাতি|প্রদীপ|লণ্ঠন|candle|lantern|lamp|flicker"),
    ("leaves", r"পাতা ঝর|পাতা উড়|ফুল ঝর|leaves|petal"),
    ("sparkle", r"পানির ঢেউ|ঢেউ|পানি|নদী|হ্রদ|water|river|lake|ripple|wave|sea"),
    ("dust", r"ধুলো|dust|particle"),
]
# how strongly each effect shows (screen blend opacity)
STRENGTH = {"rain": 0.55, "snow": 0.8, "fog": 0.38, "rays": 0.55, "fireflies": 0.9, "stars": 0.9,
            "leaves": 0.85, "sparkle": 0.7, "dust": 0.75}


def pick(scene_note):
    """'[img: ... — ক্যামেরা: zoom in — ইফেক্ট: বৃষ্টি পড়া]' -> 'rain' (or a guess from the picture words)."""
    note = scene_note or ""
    m = re.search(r"(?:ইফেক্ট|effect)\s*:\s*([^—–\]]+)", note, re.I)
    for text in ([m.group(1)] if m else []) + [note]:
        for name, pat in WORDS:
            if re.search(pat, text, re.I):
                return name
    return "dust"


def _soft_dot(r):
    y, x = np.mgrid[-r:r + 1, -r:r + 1]
    return np.exp(-(x * x + y * y) / (2 * (r / 2.2) ** 2)).astype(np.float32)


def _add(canvas, sprite, cx, cy, gain, color):
    h, w = sprite.shape
    x0, y0 = int(cx) - w // 2, int(cy) - h // 2
    xa, ya, xb, yb = max(0, x0), max(0, y0), min(EW, x0 + w), min(EH, y0 + h)
    if xa >= xb or ya >= yb:
        return
    s = sprite[ya - y0:yb - y0, xa - x0:xb - x0] * gain
    canvas[ya:yb, xa:xb] += s[..., None] * color


def _frames(kind, n, seed):
    rng = np.random.default_rng(seed)
    t_all = np.arange(n) / 30.0
    if kind == "rain":
        cnt = 170
        x, y = rng.uniform(0, EW, cnt), rng.uniform(0, EH, cnt)
        sp, ln = rng.uniform(520, 760, cnt), rng.uniform(14, 30, cnt)
        for t in t_all:
            c = np.zeros((EH, EW, 3), np.float32)
            yy = (y + sp * t) % (EH + 40) - 20
            xx = (x + 0.18 * sp * t) % EW
            for i in range(cnt):
                for s in range(int(ln[i])):
                    px, py = int(xx[i] + 0.18 * s), int(yy[i] + s)
                    if 0 <= px < EW and 0 <= py < EH:
                        c[py, px] += 0.55
            yield c * np.array([0.85, 0.9, 1.0], np.float32)
    elif kind == "snow":
        cnt = 140
        x, y = rng.uniform(0, EW, cnt), rng.uniform(0, EH, cnt)
        sp, r, ph = rng.uniform(40, 110, cnt), rng.integers(2, 5, cnt), rng.uniform(0, 6.3, cnt)
        dots = {k: _soft_dot(k) for k in range(2, 5)}
        for t in t_all:
            c = np.zeros((EH, EW, 3), np.float32)
            for i in range(cnt):
                _add(c, dots[r[i]], (x[i] + 14 * math.sin(t * 0.9 + ph[i])) % EW, (y[i] + sp[i] * t) % EH, 0.9,
                     np.array([1, 1, 1], np.float32))
            yield c
    elif kind == "fog":
        cnt = 9
        x, y = rng.uniform(-100, EW + 100, cnt), rng.uniform(EH * 0.25, EH, cnt)
        sp, r = rng.uniform(8, 22, cnt), rng.integers(150, 260, cnt)
        blobs = {int(k): _soft_dot(int(k)) for k in set(r.tolist())}
        for t in t_all:
            c = np.zeros((EH, EW, 3), np.float32)
            for i in range(cnt):
                _add(c, blobs[int(r[i])], (x[i] + sp[i] * t) % (EW + 300) - 150, y[i], 0.45,
                     np.array([0.92, 0.94, 1.0], np.float32))
            yield c
    elif kind == "rays":
        yy, xx = np.mgrid[0:EH, 0:EW].astype(np.float32)
        ang, origin = 0.42, rng.uniform(EW * 0.1, EW * 0.6)
        d = (xx - origin) * math.cos(ang) + yy * math.sin(ang)  # distance across the beams
        fade = np.clip(1.0 - yy / (EH * 0.95), 0, 1) ** 1.3
        widths, offs = rng.uniform(30, 70, 5), rng.uniform(-200, 420, 5)
        cnt = 70
        px, py, pv = rng.uniform(0, EW, cnt), rng.uniform(0, EH, cnt), rng.uniform(4, 14, cnt)
        dot = _soft_dot(2)
        for t in t_all:
            beam = np.zeros((EH, EW), np.float32)
            for w_, o_ in zip(widths, offs):
                shift = o_ + 30 * math.sin(t * 0.35 + o_)
                beam += np.exp(-((d - shift) / w_) ** 2) * (0.6 + 0.4 * math.sin(t * 0.8 + w_))
            c = (beam * fade * 0.8)[..., None] * np.array([1.0, 0.92, 0.72], np.float32)
            for i in range(cnt):  # dust floating in the light
                _add(c, dot, (px[i] + 6 * math.sin(t * 0.5 + i)) % EW, (py[i] - pv[i] * t) % EH, 0.7,
                     np.array([1.0, 0.95, 0.8], np.float32))
            yield c
    elif kind == "fireflies":
        cnt = 28
        x, y = rng.uniform(0, EW, cnt), rng.uniform(EH * 0.3, EH, cnt)
        ph, fr = rng.uniform(0, 6.3, (cnt, 3)), rng.uniform(0.15, 0.45, (cnt, 3))
        glow = _soft_dot(9)
        for t in t_all:
            c = np.zeros((EH, EW, 3), np.float32)
            for i in range(cnt):
                cx = x[i] + 40 * math.sin(t * fr[i, 0] * 6 + ph[i, 0])
                cy = y[i] + 30 * math.sin(t * fr[i, 1] * 6 + ph[i, 1])
                b = 0.5 + 0.5 * math.sin(t * fr[i, 2] * 12 + ph[i, 2])
                _add(c, glow, cx % EW, cy % EH, 1.2 * b, np.array([1.0, 0.95, 0.45], np.float32))
            yield c
    elif kind == "stars":
        cnt = 90
        x, y = rng.uniform(0, EW, cnt), rng.uniform(0, EH * 0.55, cnt)
        ph, fr, r = rng.uniform(0, 6.3, cnt), rng.uniform(1.0, 3.0, cnt), rng.integers(2, 5, cnt)
        dots = {k: _soft_dot(k) for k in range(2, 5)}
        for t in t_all:
            c = np.zeros((EH, EW, 3), np.float32)
            for i in range(cnt):
                b = max(0.0, math.sin(t * fr[i] + ph[i])) ** 2
                _add(c, dots[r[i]], x[i], y[i], 1.3 * b, np.array([0.95, 0.97, 1.0], np.float32))
            yield c
    elif kind == "leaves":
        cnt = 22
        x, y = rng.uniform(0, EW, cnt), rng.uniform(-EH, EH, cnt)
        sp, ph = rng.uniform(55, 120, cnt), rng.uniform(0, 6.3, cnt)
        col = [np.array(v, np.float32) for v in ([1.0, 0.62, 0.25], [0.95, 0.78, 0.3], [1.0, 0.5, 0.35])]
        leaf = _soft_dot(6)
        leaf = leaf * (np.abs(np.mgrid[-6:7, -6:7][0]) < 3)  # a narrow oval
        for t in t_all:
            c = np.zeros((EH, EW, 3), np.float32)
            for i in range(cnt):
                _add(c, leaf, (x[i] + 35 * math.sin(t * 1.2 + ph[i])) % EW, (y[i] + sp[i] * t) % (EH + 40), 1.3,
                     col[i % 3])
            yield c
    elif kind == "sparkle":
        cnt = 60
        x, y = rng.uniform(0, EW, cnt), rng.uniform(EH * 0.45, EH, cnt)
        ph, fr = rng.uniform(0, 6.3, cnt), rng.uniform(2.0, 5.0, cnt)
        dot = _soft_dot(3)
        for t in t_all:
            c = np.zeros((EH, EW, 3), np.float32)
            for i in range(cnt):
                b = max(0.0, math.sin(t * fr[i] + ph[i])) ** 4
                _add(c, dot, (x[i] + 10 * t) % EW, y[i], 1.4 * b, np.array([1.0, 0.97, 0.88], np.float32))
            yield c
    else:  # dust
        cnt = 110
        x, y = rng.uniform(0, EW, cnt), rng.uniform(0, EH, cnt)
        vx, vy = rng.uniform(-6, 6, cnt), rng.uniform(-14, -4, cnt)
        ph, r = rng.uniform(0, 6.3, cnt), rng.integers(2, 5, cnt)
        dots = {k: _soft_dot(k) for k in range(2, 5)}
        for t in t_all:
            c = np.zeros((EH, EW, 3), np.float32)
            for i in range(cnt):
                b = 0.55 + 0.45 * math.sin(t * 1.3 + ph[i])
                _add(c, dots[r[i]], (x[i] + vx[i] * t + 5 * math.sin(t + ph[i])) % EW, (y[i] + vy[i] * t) % EH,
                     1.1 * b, np.array([1.0, 0.95, 0.82], np.float32))
            yield c


def make_clip(kind, frames, out, seed=0, fps=30):
    """Black video with the moving effect (half size); returns the file, or None for 'flicker'."""
    if kind == "flicker":
        return None
    p = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24",
                          "-s", f"{EW}x{EH}", "-r", str(fps), "-i", "-", "-c:v", "libx264", "-preset", "ultrafast",
                          "-crf", "18", "-pix_fmt", "yuv420p", str(out)], stdin=subprocess.PIPE)
    try:
        for c in _frames(kind, frames, seed):
            p.stdin.write((np.clip(c, 0, 1) * 255).astype(np.uint8).tobytes())
    finally:
        p.stdin.close()
        p.wait()
    return out if p.returncode == 0 else None


def blend_filter(kind, w, h):
    """ffmpeg filter text that lays effect input [1:v] over the moved picture [bg] -> [out]."""
    if kind == "flicker":  # candle / lantern: the light gently breathes
        return ("[bg]eq=eval=frame:brightness='0.028*sin(2*PI*t*1.6)+0.014*sin(2*PI*t*4.1)'"
                ":saturation=1.04[out]")
    op = STRENGTH.get(kind, 0.7)
    return (f"[1:v]scale={w}:{h}:flags=bicubic,format=gbrp[fx];[bg]format=gbrp[b];"
            f"[b][fx]blend=all_mode=screen:all_opacity={op},format=yuv420p[out]")
