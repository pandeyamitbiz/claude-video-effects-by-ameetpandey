"""ameetfx batch 7: full-look effects. Each one restyles the whole frame (background, grade, medium),
not just an overlay. Written from scratch for ameetbuilds. Loaded at the end of effects.py.
"""
from __future__ import annotations

import math
import random

import cv2
import numpy as np

from .core import (BRAND, blank, clamp, draw_on, ease_in_out, ease_out_back, ease_out_cubic, env, fit_size,
                   font, over, over_center, rgba_transform, text_rgba)
from .effects import U, clean_matte, effect, f, hexcol, person
from .effects_extra import _head


def _k(t, d, a=0.25, b=0.3):
    """Mix-in amount: eases in over a seconds and out over the last b seconds."""
    return ease_out_cubic(t / a) * (1 - ease_in_out((t - (d - b)) / b))


def _mix(img, styled, k):
    if k >= 0.999: return styled.astype(np.uint8)
    return (img.astype(np.float32) * (1 - k) + styled.astype(np.float32) * k).astype(np.uint8)


def _lum(img):
    return cv2.cvtColor(img, cv2.COLOR_RGB2GRAY).astype(np.float32) / 255


def _paper(H, W, col, seed=1, amt=7.0):
    rng = np.random.default_rng(seed)
    g = cv2.resize(rng.normal(0, 1, (H // 3 + 1, W // 3 + 1)).astype(np.float32), (W, H))
    return np.clip(np.array(col, np.float32)[None, None] + g[..., None] * amt, 0, 255)


# ---------------------------------------------------------------- 1 ascii
@effect("ascii-cam", "look", "The whole shot is redrawn as glowing text characters on black, like a terminal camera",
        "color (hex, default green; 'src' keeps the video colours), cell (px at 1080, default 14)", 2.0)
def ascii_cam(img, t, d, o, ctx):
    W, H, u = ctx["W"], ctx["H"], U(ctx); st = ctx["state"]
    c = max(5, int(f(o, "cell", 14) * u)); ramp = " .:-=+*#%@"
    if st.get("as_key") != c:
        tiles = []
        fn = font("mono", int(c * 1.15))
        for ch in ramp:
            tl = blank(c, c); im, dr = draw_on(tl); dr.text((c / 2, c / 2), ch, font=fn, fill=(255, 255, 255, 255), anchor="mm")
            tiles.append(np.array(im)[..., 3].astype(np.float32) / 255)
        st["as"] = np.stack(tiles); st["as_key"] = c
    tiles = st["as"]; h, w = H // c, W // c
    small = cv2.resize(img[:h * c, :w * c], (w, h), interpolation=cv2.INTER_AREA)
    L = np.clip((_lum(small) - 0.08) * 1.25, 0, 1)
    pm = cv2.resize(person(ctx)[:h * c, :w * c], (w, h), interpolation=cv2.INTER_AREA)
    L = np.clip(L * (0.3 + 0.7 * pm), 0, 0.999)                     # room fades back, you stay bright
    idx = (L * len(ramp)).astype(int)
    g = tiles[idx].transpose(0, 2, 1, 3).reshape(h * c, w * c)
    if o.get("color", "") == "src":
        colr = cv2.resize(small, (w * c, h * c), interpolation=cv2.INTER_NEAREST).astype(np.float32) * 1.3
    else:
        colr = np.array(hexcol(o.get("color"), (90, 255, 140)), np.float32)[None, None]
    out = np.zeros((H, W, 3), np.float32)
    out[:h * c, :w * c] = g[..., None] * colr
    out += cv2.GaussianBlur(out, (0, 0), 3 * u) * 0.6
    return _mix(img, np.clip(out, 0, 255), _k(t, d, 0.15, 0.2))


# ---------------------------------------------------------------- 2 riso
@effect("riso-print", "look", "Two-ink risograph print: pink and blue halftone dots, slightly off-register, on grainy paper",
        "ink1 (hex, default pink), ink2 (hex, default blue), dots (px at 1080, default 9)", 2.0)
def riso_print(img, t, d, o, ctx):
    W, H, u = ctx["W"], ctx["H"], U(ctx); st = ctx["state"]
    p = max(3.0, f(o, "dots", 9) * u)
    if st.get("ri_key") != (W, p):
        yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
        def screen(a):
            ca, sa = math.cos(a), math.sin(a); X = (xx * ca - yy * sa) * 2 * math.pi / p; Y = (xx * sa + yy * ca) * 2 * math.pi / p
            return (np.cos(X) * np.cos(Y)) * 0.5 + 0.5
        st["ri"] = (screen(math.radians(15)), screen(math.radians(75)), _paper(H, W, (244, 238, 226), 3))
        st["ri_key"] = (W, p)
    s1, s2, paper = st["ri"]
    L = _lum(img); r, g, b = [img[..., i].astype(np.float32) / 255 for i in range(3)]
    d1 = np.clip((1 - L) * 1.25 - 0.05, 0, 1)                         # shadows and mids -> pink
    d2 = np.clip((b - r) * 1.5 + (1 - L) ** 2 * 0.9, 0, 1)            # cool areas and deep shadows -> blue
    m1 = cv2.GaussianBlur((d1 > s1).astype(np.float32), (0, 0), 0.6)
    off = int(4 * u); m2 = np.roll(np.roll(cv2.GaussianBlur((d2 > s2).astype(np.float32), (0, 0), 0.6), off, 0), off, 1)
    i1 = np.array(hexcol(o.get("ink1"), (255, 72, 160)), np.float32) / 255
    i2 = np.array(hexcol(o.get("ink2"), (0, 110, 200)), np.float32) / 255
    out = paper * (1 - m1[..., None] * (1 - i1) * 0.95) * (1 - m2[..., None] * (1 - i2) * 0.9)
    return _mix(img, out, _k(t, d, 0.15, 0.2))


# ---------------------------------------------------------------- 3 banknote
@effect("banknote", "look", "Line-engraving like a currency note: wavy ink lines shade you, cream paper, ornate border and title",
        "text (title, default ONE CLIP), value (corner number, default 1), ink (hex, default dark green)", 2.0)
def banknote(img, t, d, o, ctx):
    W, H, u = ctx["W"], ctx["H"], U(ctx); st = ctx["state"]
    ink = np.array(hexcol(o.get("ink"), (28, 52, 40)), np.float32)
    if st.get("bn_key") != W:
        yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
        per = 7 * u
        st["bn_ph"] = (yy + np.sin(xx / (60 * u)) * 6 * u + np.sin(xx / (23 * u) + yy / (90 * u)) * 2 * u) / per
        paper = _paper(H, W, (236, 229, 206), 5, 5)
        frame = blank(W, H); im, dr = draw_on(frame); m = int(26 * u); col = tuple(int(v) for v in ink) + (255,)
        dr.rectangle([m, m, W - m, H - m], outline=col, width=max(2, int(4 * u)))
        dr.rectangle([m + 12 * u, m + 12 * u, W - m - 12 * u, H - m - 12 * u], outline=col, width=max(1, int(2 * u)))
        for cx, cy in ((m + 70 * u, m + 70 * u), (W - m - 70 * u, m + 70 * u), (m + 70 * u, H - m - 70 * u), (W - m - 70 * u, H - m - 70 * u)):
            R = 50 * u; dr.ellipse([cx - R, cy - R, cx + R, cy + R], fill=(236, 229, 206, 255), outline=col, width=max(2, int(3 * u)))
            dr.text((cx, cy), o.get("value", "1"), font=font("serif", int(60 * u)), fill=col, anchor="mm")
        title = o.get("text", "ONE CLIP").upper()
        dr.text((W / 2, m + 70 * u), title, font=font("serif", fit_size(title, "serif", int(W * 0.56), int(70 * u))), fill=col, anchor="mm")
        dr.text((W / 2, H - m - 70 * u), "AMEETBUILDS · SERIES 2026", font=font("mono", int(26 * u)), fill=(170, 40, 40, 255), anchor="mm")
        st["bn_fr"] = np.array(im); st["bn_paper"] = paper; st["bn_key"] = W
    L = cv2.GaussianBlur(_lum(img), (0, 0), 1.2)
    L = np.clip((L - 0.15) / 0.7, 0, 1)
    v = 0.5 + 0.5 * np.cos(2 * math.pi * st["bn_ph"])
    a = np.clip(((1 - L) ** 0.9 - v) * 4 + 0.5, 0, 1)                     # thicker lines where darker
    out = st["bn_paper"] * (1 - a[..., None]) + ink * a[..., None]
    out = over(out.astype(np.uint8), st["bn_fr"], 0, 0)
    return _mix(img, out, _k(t, d, 0.15, 0.2))


# ---------------------------------------------------------------- 4 retro game
def _px_sprite(rows, colmap, s):
    h, w = len(rows), len(rows[0]); a = np.zeros((h * s, w * s, 4), np.uint8)
    for y, r in enumerate(rows):
        for x, ch in enumerate(r):
            if ch in colmap: a[y * s:(y + 1) * s, x * s:(x + 1) * s] = colmap[ch] + (255,)
    return a


_COIN = ["..yyyy..", ".yYYYYy.", "yYYwYYYy", "yYYwYYYy", "yYYwYYYy", "yYYYYYYy", ".yYYYYy.", "..yyyy.."]
_HEART = [".rr.rr.", "rRRrRRr", "rRRRRRr", ".rRRRr.", "..rRr..", "...r..."]


@effect("retro-game", "look", "You enter an 8-bit game: pixelated shot, chunky colours, ground blocks, spinning coins and a score",
        "text (score label, default SCORE), block (px at 1080, default 9)", 3.0)
def retro_game(img, t, d, o, ctx):
    W, H, u = ctx["W"], ctx["H"], U(ctx); st = ctx["state"]
    b = max(3, int(f(o, "block", 9) * u))
    small = cv2.resize(img, (W // b, H // b), interpolation=cv2.INTER_AREA)
    small = (np.round(small.astype(np.float32) / 255 * 5) / 5 * 255)
    small = np.clip((small - 128) * 1.15 + 128, 0, 255).astype(np.uint8)
    out = cv2.resize(small, (small.shape[1] * b, small.shape[0] * b), interpolation=cv2.INTER_NEAREST)
    pad = np.zeros_like(img); pad[:out.shape[0], :out.shape[1]] = out[:H, :W]; out = pad
    if "rg" not in st:
        s = max(2, int(6 * u))
        st["rg"] = (_px_sprite(_COIN, {"y": (190, 120, 10), "Y": (255, 205, 40), "w": (255, 250, 210)}, s),
                    _px_sprite(_HEART, {"r": (120, 10, 30), "R": (240, 40, 70)}, s), s)
    coin, heart, s = st["rg"]
    gy = int(H * 0.86); bs = int(48 * u)
    for x in range(0, W, bs):                                          # ground blocks
        cv2.rectangle(out, (x, gy), (x + bs - 2, H), (150, 82, 40), -1)
        cv2.rectangle(out, (x, gy), (x + bs - 2, gy + int(12 * u)), (70, 190, 60), -1)
        cv2.rectangle(out, (x + int(10 * u), gy + int(24 * u)), (x + int(18 * u), gy + int(32 * u)), (110, 58, 28), -1)
    for i in range(6):                                                 # coins bob and flip
        x = W * (0.12 + i * 0.15); y = gy - 70 * u + math.sin(t * 5 + i) * 10 * u
        sx = abs(math.cos(t * 4 + i * 0.7)) * 0.85 + 0.15
        cimg = cv2.resize(coin, (max(2, int(coin.shape[1] * sx)), coin.shape[0]), interpolation=cv2.INTER_NEAREST)
        if i * 0.25 < t: over_center(out, cimg, x, y)
    for i in range(3): over(out, heart, int(W - (60 + i * 52) * u), int(30 * u))
    fn = font("mono", int(40 * u)); lab = f"{o.get('text', 'SCORE')} {int(clamp(t / d) * 4200):06d}"
    tx = text_rgba(lab, "mono", int(40 * u), (255, 255, 255), stroke=int(4 * u), stroke_color=(0, 0, 0))
    over(out, tx, int(28 * u), int(24 * u))
    return _mix(img, out, _k(t, d, 0.12, 0.2))


# ---------------------------------------------------------------- 5 projector
@effect("projector", "camera", "The room goes dark and your shot becomes a flickering projection on the wall, with a dusty light beam",
        "scale (picture size 0-1, default 0.72)", 3.0)
def projector(img, t, d, o, ctx):
    W, H, u = ctx["W"], ctx["H"], U(ctx)
    k = _k(t, d, 0.4, 0.35)
    if k < 0.01: return img
    s = 1 - (1 - f(o, "scale", 0.72)) * k
    rng = np.random.default_rng(int(t * 24))
    bg = np.zeros((H, W, 3), np.float32); bg[:] = (8, 9, 14)
    for _ in range(60):                                                # faint stars of dust in the dark
        x, y = rng.integers(0, W), rng.integers(0, H); cv2.circle(bg, (int(x), int(y)), 1, (60, 60, 70), -1)
    pw, ph = int(W * s), int(H * s)
    pic = cv2.resize(img, (pw, ph), interpolation=cv2.INTER_AREA).astype(np.float32)
    flick = 1.0 + rng.normal(0, 0.035)
    pic = np.clip((pic * 0.85 + 30) * np.array([0.95, 0.98, 1.05]) * flick, 0, 255)
    yy, xx = np.mgrid[0:ph, 0:pw].astype(np.float32)
    vig = 1 - 0.45 * (((xx - pw / 2) / (pw / 2)) ** 2 + ((yy - ph / 2) / (ph / 2)) ** 2) ** 1.5
    pic *= np.clip(vig, 0.2, 1)[..., None]
    x0, y0 = (W - pw) // 2, int(H * 0.08 * k + (H - ph) / 2 * (1 - k))
    glow = np.zeros((H, W, 3), np.float32); glow[y0:y0 + ph, x0:x0 + pw] = pic
    bg += cv2.GaussianBlur(glow, (0, 0), 30 * u) * 0.5
    bg[y0:y0 + ph, x0:x0 + pw] = pic
    beam = np.zeros((H, W), np.float32)                                # cone from the lens below to the picture
    lens = (W // 2, H + int(40 * u))
    cv2.fillConvexPoly(beam, np.array([lens, (x0 + int(pw * 0.15), y0 + ph), (x0 + int(pw * 0.85), y0 + ph)], np.int32), 1.0)
    beam = cv2.GaussianBlur(beam, (0, 0), 18 * u) * 0.22
    dust = np.zeros((H, W), np.float32)
    rr = random.Random(4)
    for i in range(70):
        y = (rr.uniform(0, 1) - t * rr.uniform(0.02, 0.08)) % 1
        yy_ = int(y0 + ph + (H - y0 - ph) * y); xx_ = int(W / 2 + rr.uniform(-0.5, 0.5) * pw * 0.7 * (1 - y))
        cv2.circle(dust, (xx_, yy_), max(1, int(2 * u)), 1.0, -1)
    bg += (beam + dust * 0.5 * beam * 4)[..., None] * np.array([230, 230, 255], np.float32)
    return _mix(img, np.clip(bg, 0, 255), k)


# ---------------------------------------------------------------- 6 scope screen
@effect("scope-screen", "person", "Your room turns into a dark green CRT grid and a glowing graph line draws up behind you",
        "text (value label, default +128%), color (hex, default phosphor green)", 3.0)
def scope_screen(img, t, d, o, ctx):
    W, H, u = ctx["W"], ctx["H"], U(ctx); st = ctx["state"]
    col = np.array(hexcol(o.get("color"), (90, 255, 150)), np.float32)
    if st.get("sc_key") != W:
        bg = np.zeros((H, W, 3), np.float32); bg[:] = (6, 22, 14)
        gs = int(64 * u)
        for x in range(0, W, gs): cv2.line(bg, (x, 0), (x, H), (22, 70, 44), 1)
        for y in range(0, H, gs): cv2.line(bg, (0, y), (W, y), (22, 70, 44), 1)
        yy = np.arange(H, dtype=np.float32)[:, None]
        bg *= (0.9 + 0.1 * np.cos(yy * math.pi / (3 * u)))[..., None]     # scanlines
        st["sc"] = bg; st["sc_key"] = W
    bg = st["sc"].copy()
    p = ease_in_out(clamp((t - 0.2) / (d * 0.6)))
    n = 60; pts = []
    for i in range(int(n * p) + 1):
        s = i / n; x = W * (0.06 + 0.88 * s)
        y = H * (0.42 - 0.3 * s ** 1.6) + math.sin(s * 18) * 12 * u + math.sin(s * 47) * 5 * u
        pts.append((int(x), int(y)))
    lay = np.zeros((H, W, 3), np.float32)
    if len(pts) > 1:
        cv2.polylines(lay, [np.array(pts, np.int32)], False, tuple(float(v) for v in col), max(2, int(5 * u)), cv2.LINE_AA)
        cv2.circle(lay, pts[-1], int(11 * u), (255, 255, 255), -1, cv2.LINE_AA)
        if p > 0.95:
            tx = text_rgba(o.get("text", "+128%"), "mono", int(54 * u), tuple(int(v) for v in col))
            over_center(lay, tx, min(W - tx.shape[1] / 2 - 20 * u, pts[-1][0]), pts[-1][1] - 50 * u)
    bg = np.clip(bg + lay + cv2.GaussianBlur(lay, (0, 0), 10 * u) * 1.4, 0, 255)
    m = clean_matte(person(ctx), ctx)[..., None]
    styled = img * m + bg * (1 - m)
    return _mix(img, styled, _k(t, d, 0.3, 0.3))


# ---------------------------------------------------------------- 7 color pick
def _dropper(s):
    c = blank(s, s); im, dr = draw_on(c)
    dr.line([(s * 0.12, s * 0.88), (s * 0.62, s * 0.38)], fill=(255, 255, 255, 255), width=max(3, s // 9))
    dr.line([(s * 0.12, s * 0.88), (s * 0.62, s * 0.38)], fill=(30, 30, 30, 255), width=max(1, s // 22))
    dr.rounded_rectangle([s * 0.55, s * 0.08, s * 0.92, s * 0.45], radius=int(s * 0.1), fill=(30, 30, 30, 255), outline=(255, 255, 255, 255), width=2)
    return np.array(im)


@effect("color-pick", "look", "An eyedropper taps a spot, then the whole frame floods with that colour from the tap point, with a hex swatch",
        "color (hex to force; default the colour under the tap), x, y (tap point 0-1, default 0.5, 0.55)", 2.5)
def color_pick(img, t, d, o, ctx):
    W, H, u = ctx["W"], ctx["H"], U(ctx); st = ctx["state"]
    tx_, ty_ = f(o, "x", 0.5) * W, f(o, "y", 0.55) * H; tap = 0.45
    if "cp" not in st and t >= tap:
        c = o.get("color")
        if c: st["cp"] = hexcol(c, (255, 170, 0))
        else:
            patch = ctx["src"][int(ty_) - 6:int(ty_) + 6, int(tx_) - 6:int(tx_) + 6].reshape(-1, 3).mean(0)
            hsv = cv2.cvtColor(np.uint8([[patch]]), cv2.COLOR_RGB2HSV)[0, 0].astype(int)
            hsv[1] = max(hsv[1], 150); hsv[2] = max(hsv[2], 200)               # make the pick vivid enough to read
            st["cp"] = tuple(int(v) for v in cv2.cvtColor(np.uint8([[hsv]]), cv2.COLOR_HSV2RGB)[0, 0])
    out = img.copy()
    if "cp" in st:
        col = np.array(st["cp"], np.float32)
        L = _lum(img)[..., None]
        tint = np.clip(np.where(L < 0.5, 2 * L * col, 255 - 2 * (1 - L) * (255 - col)), 0, 255)   # overlay blend
        r = ease_out_cubic((t - tap) / 0.6) * math.hypot(W, H)
        yy, xx = np.ogrid[0:H, 0:W]
        mask = np.clip((r - np.sqrt((xx - tx_) ** 2 + (yy - ty_) ** 2)) / (40 * u), 0, 1)[..., None] * (1 - ease_in_out((t - (d - 0.3)) / 0.3))
        out = (img * (1 - mask * 0.85) + tint * mask * 0.85).astype(np.uint8)
        hexs = "#%02X%02X%02X" % tuple(st["cp"])
        sw = blank(int(250 * u), int(76 * u)); im, dr = draw_on(sw)
        dr.rounded_rectangle([0, 0, sw.shape[1] - 1, sw.shape[0] - 1], radius=int(16 * u), fill=(255, 255, 255, 245))
        dr.rounded_rectangle([10 * u, 10 * u, 66 * u, 66 * u], radius=int(10 * u), fill=tuple(st["cp"]) + (255,))
        dr.text((82 * u, 38 * u), hexs, font=font("mono", int(34 * u)), fill=(20, 20, 24, 255), anchor="lm")
        over_center(out, rgba_transform(np.array(im), max(0.05, ease_out_back((t - tap) / 0.3, 1.6))), tx_ + 150 * u, ty_ + 90 * u, env(t, d, 0.01, 0.25))
    s = int(110 * u); p = ease_in_out(t / tap)
    cx, cy = tx_ + (1 - p) * W * 0.3, ty_ + (1 - p) * H * 0.2
    if t < tap + 0.5:
        over(out, _dropper(s), int(cx - s * 0.12), int(cy - s * 0.88), 1 - clamp((t - tap - 0.2) / 0.3))
    return out


# ---------------------------------------------------------------- 8 frame pop
@effect("frame-pop", "person", "Cream paper page, your shot sits in a photo frame and your head breaks out over its top edge",
        "text (caption under the frame, default made in one clip), color (paper hex)", 3.0)
def frame_pop(img, t, d, o, ctx):
    W, H, u = ctx["W"], ctx["H"], U(ctx); st = ctx["state"]
    k = _k(t, d, 0.35, 0.3)
    if k < 0.01: return img
    if st.get("fp_key") != W:
        st["fp"] = _paper(H, W, hexcol(o.get("color"), (238, 230, 214)), 7, 4); st["fp_key"] = W
    s = 1 - 0.2 * k; sw, sh = int(W * s), int(H * s)
    x0, y0 = (W - sw) // 2, int(H * 0.05 * k)
    shot = cv2.resize(img, (sw, sh), interpolation=cv2.INTER_AREA)
    m = cv2.resize(clean_matte(person(ctx), ctx), (sw, sh))
    out = st["fp"].copy()
    wy0 = y0 + int(sh * 0.4 * k); wy1 = y0 + int(sh * 0.82)              # window: starts below the head
    out[wy0:wy1, x0:x0 + sw] = shot[wy0 - y0:wy1 - y0]
    cv2.rectangle(out, (x0, wy0), (x0 + sw - 1, wy1), (40, 30, 30), max(2, int(5 * u)))
    reg = out[y0:y0 + sh, x0:x0 + sw]
    mm = m[..., None].copy(); mm[wy1 - y0:] = 0                            # person pops out above, not below
    out[y0:y0 + sh, x0:x0 + sw] = reg * (1 - mm) + shot * mm
    lay = blank(W, H); im, dr = draw_on(lay)
    dr.text((W / 2, wy1 + 70 * u), o.get("text", "made in one clip"), font=font("serif", int(76 * u)), fill=(140, 30, 50, 255), anchor="mm")
    dr.text((x0 + 4 * u, wy1 + 12 * u), "Nº 07", font=font("mono", int(24 * u)), fill=(60, 50, 50, 255))
    dr.text((x0 + sw - 4 * u, wy1 + 12 * u), "@AMEETBUILDS", font=font("mono", int(24 * u)), fill=(60, 50, 50, 255), anchor="ra")
    out = over(out.astype(np.uint8), np.array(im), 0, 0)
    return _mix(img, out, k)


# ---------------------------------------------------------------- 9 pastel pop
@effect("pastel-pop", "person", "Your room becomes a soft pastel backdrop with a giant word behind you; you get a light, airy grade",
        "text (default PASTEL), color (backdrop hex, default lavender)", 3.0)
def pastel_pop(img, t, d, o, ctx):
    W, H, u = ctx["W"], ctx["H"], U(ctx); st = ctx["state"]
    word = o.get("text", "PASTEL").upper(); key = (W, word, o.get("color"))
    if st.get("pp_key") != key:
        c = np.array(hexcol(o.get("color"), (196, 182, 245)), np.float32)
        yy = np.linspace(0, 1, H, dtype=np.float32)[:, None, None]
        bg = c * (1.06 - 0.16 * yy) + np.zeros((H, W, 3), np.float32)
        st["pp"] = np.clip(bg, 0, 255)
        st["pp_tx"] = text_rgba(word, "display", fit_size(word, "display", int(W * 0.96), int(420 * u)), (255, 255, 255))
        st["pp_key"] = key
    k = _k(t, d, 0.3, 0.3)
    bg = st["pp"].copy().astype(np.uint8)
    over_center(bg, rgba_transform(st["pp_tx"], 0.85 + 0.15 * ease_out_back(t / 0.5, 1.4)), W / 2, H * 0.2, 0.92)
    m = clean_matte(person(ctx), ctx)[..., None]
    airy = np.clip(img.astype(np.float32) * 0.9 + 28, 0, 255)               # lift blacks, softer contrast
    styled = airy * m + bg * (1 - m)
    return _mix(img, styled, k)


# ---------------------------------------------------------------- 10 film strip
@effect("film-strip", "look", "A contact sheet of your clip on film: nine frames from the last seconds, one circled in red, two crossed out",
        "pick (which frame is circled 1-9, default 5)", 3.0)
def film_strip(img, t, d, o, ctx):
    W, H, u = ctx["W"], ctx["H"], U(ctx); st = ctx["state"]
    hist = st.setdefault("fs", [])
    th = int((H - 6 * 70 * u) / 3); tw = min(W // 3 - int(22 * u), int(th * W / H)); th = int(tw * H / W)
    if not hist or t - hist[-1][0] >= 0.12:
        hist.append((t, cv2.resize(img, (tw, th), interpolation=cv2.INTER_AREA)))
        del hist[:-9]
    out = np.zeros((H, W, 3), np.uint8); out[:] = (24, 21, 18)
    gx = (W - 3 * tw) // 4; top = int((H - 3 * th - 2 * 70 * u) / 2)
    pick = int(f(o, "pick", 5)) - 1
    rects = []
    for i in range(9):
        r, c = divmod(i, 3); x = gx + c * (tw + gx); y = top + r * (th + int(70 * u))
        frm = hist[-1][1] if i == pick else hist[min(len(hist) - 1, (i * 7) % max(1, len(hist)))][1]
        out[y:y + th, x:x + tw] = cv2.convertScaleAbs(frm, alpha=0.95, beta=8)
        rects.append((x, y))
        for hx in range(x, x + tw, int(26 * u)):                            # sprocket holes
            cv2.rectangle(out, (hx + int(6 * u), y - int(26 * u)), (hx + int(16 * u), y - int(12 * u)), (200, 190, 170), -1)
        cv2.putText(out, f"{i + 1:02d}A", (x, y + th + int(26 * u)), cv2.FONT_HERSHEY_SIMPLEX, 0.6 * u, (230, 170, 60), 1, cv2.LINE_AA)
    red = (225, 40, 40); w = max(3, int(7 * u))
    p = ease_in_out(clamp((t - 0.4) / 0.6))
    x, y = rects[pick]
    cv2.ellipse(out, (x + tw // 2, y + th // 2), (int(tw * 0.62), int(th * 0.58)), -8, 0, 360 * p, red, w, cv2.LINE_AA)
    for j, q in ((1, 1.1), (7, 1.4)):
        pq = clamp((t - q) / 0.25)
        if pq <= 0 or j == pick: continue
        x, y = rects[j]
        cv2.line(out, (x + 10, y + 10), (int(x + 10 + (tw - 20) * pq), int(y + 10 + (th - 20) * pq)), red, w, cv2.LINE_AA)
        if pq >= 1: cv2.line(out, (x + tw - 10, y + 10), (x + 10, y + th - 10), red, w, cv2.LINE_AA)
    return _mix(img, out, _k(t, d, 0.2, 0.25))


# ---------------------------------------------------------------- 11 sketch board
@effect("sketch-board", "person", "Your room becomes a whiteboard and a hand-drawn flow (boxes and arrows) sketches itself behind you",
        "text (box labels with |, default RAW CLIP|CLAUDE|REEL)", 3.5)
def sketch_board(img, t, d, o, ctx):
    W, H, u = ctx["W"], ctx["H"], U(ctx); st = ctx["state"]
    labels = (o.get("text", "RAW CLIP|CLAUDE|REEL").upper().split("|") + ["", "", ""])[:3]
    if st.get("sb_key") != W:
        bg = _paper(H, W, (248, 248, 246), 9, 3)
        for x in range(0, W, int(40 * u)): bg[:, x] *= 0.985
        for y in range(0, H, int(40 * u)): bg[y, :] *= 0.985
        st["sb"] = bg; st["sb_key"] = W
    bg = st["sb"].copy().astype(np.uint8)
    ink = (25, 25, 30); w = max(2, int(5 * u)); fn = font("mono", int(40 * u))
    boxes = [(0.05, 0.05), (0.58, 0.05), (0.58, 0.25)]
    bw, bh = int(W * 0.37), int(110 * u)
    rng = random.Random(3)
    steps = [("box", 0), ("arrow", (0, 1)), ("box", 1), ("arrow", (1, 2)), ("box", 2)]
    per = (d * 0.7) / len(steps)
    for i, (kind, a) in enumerate(steps):
        p = clamp((t - 0.25 - i * per) / per)
        if p <= 0: break
        if kind == "box":
            x, y = int(boxes[a][0] * W), int(boxes[a][1] * H)
            pts = [(x, y), (x + bw, y), (x + bw, y + bh), (x, y + bh), (x, y)]
            seg = p * 4
            for j in range(4):
                q = clamp(seg - j)
                if q <= 0: break
                (ax, ay), (bx, by) = pts[j], pts[j + 1]
                jit = rng.randint(-3, 3) * u
                cv2.line(bg, (int(ax), int(ay + jit)), (int(ax + (bx - ax) * q), int(ay + (by - ay) * q + jit)), ink, w, cv2.LINE_AA)
            if p >= 1:
                lab = text_rgba(labels[a], "mono", fit_size(labels[a], "mono", bw - int(30 * u), int(40 * u)), ink)
                over_center(bg, lab, x + bw / 2, y + bh / 2)
        else:
            s, e = a
            if s == 0: x0, y0, x1, y1 = boxes[0][0] * W + bw + 10 * u, boxes[0][1] * H + bh / 2, boxes[1][0] * W - 14 * u, boxes[1][1] * H + bh / 2
            else: x0, y0, x1, y1 = boxes[1][0] * W + bw / 2, boxes[1][1] * H + bh + 10 * u, boxes[2][0] * W + bw / 2, boxes[2][1] * H - 14 * u
            xe, ye = x0 + (x1 - x0) * p, y0 + (y1 - y0) * p
            cv2.line(bg, (int(x0), int(y0)), (int(xe), int(ye)), (40, 90, 230), w, cv2.LINE_AA)
            if p >= 1: cv2.arrowedLine(bg, (int(x0), int(y0)), (int(x1), int(y1)), (40, 90, 230), w, cv2.LINE_AA, tipLength=0.25)
    m = clean_matte(person(ctx), ctx)[..., None]
    styled = img * m + bg * (1 - m)
    return _mix(img, styled, _k(t, d, 0.25, 0.3))


# ---------------------------------------------------------------- 12 sticker drop
def _bounce(p):
    p = clamp(p)
    if p < 1 / 2.75: return 7.5625 * p * p
    if p < 2 / 2.75: p -= 1.5 / 2.75; return 7.5625 * p * p + 0.75
    if p < 2.5 / 2.75: p -= 2.25 / 2.75; return 7.5625 * p * p + 0.9375
    p -= 2.625 / 2.75; return 7.5625 * p * p + 0.984375


@effect("sticker-drop", "overlay", "Word stickers drop in from the top, bounce and pile up around you at different angles",
        "text (words with |)", 3.0)
def sticker_drop(img, t, d, o, ctx):
    W, H, u = ctx["W"], ctx["H"], U(ctx); st = ctx["state"]
    words = o.get("text", "HOOK|CAPTIONS|B-ROLL|COLOUR|SOUND|CUTS|ZOOMS|EXPORT").split("|")
    if st.get("sd_key") != tuple(words):
        rng = random.Random(11); items = []
        styles = [((14, 14, 16), (255, 255, 255), "display"), ((255, 255, 255), (14, 14, 16), "serif"),
                  (BRAND["volt"], (14, 14, 16), "display"), ((240, 64, 52), (255, 255, 255), "bold")]
        for i, wd in enumerate(words):
            bgc, fg, role = styles[i % len(styles)]
            tx = text_rgba(wd if role == "serif" else wd.upper(), role, int(58 * u), fg)
            pad = int(16 * u); card = blank(tx.shape[1] + 2 * pad, tx.shape[0] + pad)
            im, dr = draw_on(card); dr.rectangle([0, 0, card.shape[1], card.shape[0]], fill=bgc + (255,))
            card = over(np.array(im), tx, pad, pad // 2)
            side = -1 if i % 2 == 0 else 1
            x = W / 2 + side * rng.uniform(0.22, 0.4) * W
            floor = H * rng.uniform(0.32, 0.8)
            items.append((card, x, floor, rng.uniform(-25, 25), rng.uniform(-60, 60)))
        st["sd"] = items; st["sd_key"] = tuple(words)
    out = img.copy(); a = env(t, d, 0.01, 0.3)
    for i, (card, x, floor, ang, spin) in enumerate(st["sd"]):
        p = (t - i * 0.14) / 0.9
        if p <= 0: continue
        y = -100 * u + (floor + 100 * u) * _bounce(p)
        over_center(out, rgba_transform(card, 1.0, ang + spin * (1 - clamp(p))), x, y, a)
    return out


# ---------------------------------------------------------------- 13 uninstall bar
@effect("uninstall-bar", "overlay", "An 'Uninstalling' card fills its progress bar while the whole frame breaks into pixels and colour glitches",
        "text (what is uninstalling, default editing apps), y (0-1, default 0.08)", 2.0)
def uninstall_bar(img, t, d, o, ctx):
    W, H, u = ctx["W"], ctx["H"], U(ctx)
    p = ease_in_out(clamp((t - 0.15) / (d * 0.7)))
    out = img
    g = clamp((p - 0.25) / 0.75) * (1 - ease_in_out((t - (d - 0.15)) / 0.15))
    if g > 0:
        b = max(1, int((4 + 40 * g ** 1.5) * u))
        small = cv2.resize(img, (max(1, W // b), max(1, H // b)), interpolation=cv2.INTER_AREA)
        pix = cv2.resize(small, (W, H), interpolation=cv2.INTER_NEAREST)
        sh = int(14 * u * g); pix = pix.copy()
        pix[..., 0] = np.roll(pix[..., 0], sh, 1); pix[..., 2] = np.roll(pix[..., 2], -sh, 1)
        rng = np.random.default_rng(int(t * 30))
        for _ in range(int(6 * g)):                                       # torn horizontal bands
            y = rng.integers(0, H - 40); hh = int(rng.integers(8, 40) * u)
            pix[y:y + hh] = np.roll(pix[y:y + hh], int(rng.integers(-60, 60) * u), 1)
        out = _mix(img, pix, min(1.0, g * 1.4))
    cw, ch = int(W * 0.8), int(150 * u)
    card = blank(cw, ch); im, dr = draw_on(card)
    dr.rounded_rectangle([0, 0, cw - 1, ch - 1], radius=int(26 * u), fill=(250, 250, 252, 240))
    dr.text((int(34 * u), int(44 * u)), f"Uninstalling: {o.get('text', 'editing apps')}", font=font("bold", int(38 * u)), fill=(20, 20, 24, 255), anchor="lm")
    bx0, by0, bx1 = int(34 * u), int(92 * u), cw - int(34 * u)
    dr.rounded_rectangle([bx0, by0, bx1, by0 + int(20 * u)], radius=int(10 * u), fill=(220, 222, 228, 255))
    dr.rounded_rectangle([bx0, by0, bx0 + max(int(20 * u), int((bx1 - bx0) * p)), by0 + int(20 * u)], radius=int(10 * u), fill=BRAND["blue"] + (255,))
    q = ease_out_back(t / 0.3, 1.3)
    return over_center(out.copy(), rgba_transform(np.array(im), max(0.05, q)), W / 2, f(o, "y", 0.08) * H + ch / 2, env(t, d, 0.05, 0.2))


# ---------------------------------------------------------------- 14 unlock badge
def _trophy(s):
    c = blank(s, s); im, dr = draw_on(c); g = (255, 196, 60, 255); m = s / 2
    dr.ellipse([m - s * 0.46, m - s * 0.46, m + s * 0.46, m + s * 0.46], fill=(60, 44, 10, 255), outline=g, width=max(2, s // 20))
    dr.pieslice([m - s * 0.2, m - s * 0.32, m + s * 0.2, m + s * 0.12], 0, 180, fill=g)
    dr.rectangle([m - s * 0.2, m - s * 0.32, m + s * 0.2, m - s * 0.1], fill=g)
    for sx in (-1, 1):
        dr.arc([m + sx * s * 0.2 - s * 0.1, m - s * 0.28, m + sx * s * 0.2 + s * 0.1, m - s * 0.04], 90 if sx > 0 else -90, 270 if sx > 0 else 90, fill=g, width=max(2, s // 22))
    dr.rectangle([m - s * 0.04, m + s * 0.1, m + s * 0.04, m + s * 0.22], fill=g)
    dr.rectangle([m - s * 0.15, m + s * 0.22, m + s * 0.15, m + s * 0.3], fill=g)
    return np.array(im)


@effect("unlock-badge", "overlay", "A game-style 'achievement unlocked' toast slides down with a gold trophy and sparkles",
        "text (default New skill unlocked), sub (small caps line, default ACHIEVEMENT UNLOCKED), y (0-1, default 0.06)", 2.5)
def unlock_badge(img, t, d, o, ctx):
    W, H, u = ctx["W"], ctx["H"], U(ctx)
    cw, ch = int(W * 0.8), int(170 * u)
    card = blank(cw, ch); im, dr = draw_on(card)
    dr.rounded_rectangle([0, 0, cw - 1, ch - 1], radius=int(40 * u), fill=(20, 18, 14, 240), outline=(255, 196, 60, 255), width=max(2, int(4 * u)))
    dr.text((int(170 * u), int(56 * u)), o.get("sub", "ACHIEVEMENT UNLOCKED"), font=font("mono", int(26 * u)), fill=(255, 196, 60, 255), anchor="lm")
    txt = o.get("text", "New skill unlocked")
    dr.text((int(170 * u), int(108 * u)), txt, font=font("bold", fit_size(txt, "bold", cw - int(200 * u), int(48 * u))), fill=(255, 255, 255, 255), anchor="lm")
    card = over(np.array(im), _trophy(int(120 * u)), int(28 * u), int(25 * u))
    p = ease_out_back(t / 0.4, 1.4); out = img.copy(); a = env(t, d, 0.01, 0.3)
    y = f(o, "y", 0.06) * H + ch / 2 - (1 - p) * 260 * u
    over_center(out, card, W / 2, y, a)
    rng = random.Random(5); spk = blank(W, H); im2, dr2 = draw_on(spk)
    for i in range(14):
        x = W / 2 + rng.uniform(-0.48, 0.48) * W; yy = y + rng.uniform(-1.0, 1.2) * ch
        s = max(0.0, math.sin(t * 7 + i)) * 14 * u
        dr2.polygon([(x, yy - s), (x + s * 0.25, yy), (x, yy + s), (x - s * 0.25, yy)], fill=(255, 220, 120, 255))
        dr2.polygon([(x - s, yy), (x, yy + s * 0.25), (x + s, yy), (x, yy - s * 0.25)], fill=(255, 220, 120, 255))
    return over(out, np.array(im2), 0, 0, a * clamp((t - 0.25) / 0.2))


# ---------------------------------------------------------------- 15 prompt box
@effect("prompt-box", "overlay", "A chat prompt bar types your command while the room behind you blurs; the send button pulses when done",
        "text (the prompt, default /effects make me pop), y (0-1, default 0.06)", 3.0)
def prompt_box(img, t, d, o, ctx):
    W, H, u = ctx["W"], ctx["H"], U(ctx)
    msg = o.get("text", "/effects make me pop")
    k = _k(t, d, 0.3, 0.3)
    m = person(ctx)[..., None]
    soft = cv2.GaussianBlur(img, (0, 0), 14 * u).astype(np.float32) * 0.8
    out = (img * (1 - (1 - m) * k) + soft * (1 - m) * k).astype(np.uint8)
    n = int(len(msg) * clamp((t - 0.3) / max(0.4, len(msg) * 0.05)))
    cw, ch = int(W * 0.88), int(150 * u)
    card = blank(cw, ch); im, dr = draw_on(card)
    dr.rounded_rectangle([0, 0, cw - 1, ch - 1], radius=int(34 * u), fill=(30, 30, 34, 238), outline=(80, 80, 90, 255), width=max(1, int(2 * u)))
    shown = msg[:n] + ("_" if (t * 2.5) % 1 < 0.6 else " ")
    dr.text((int(36 * u), int(60 * u)), shown, font=font("mono", fit_size(msg + "_", "mono", cw - int(170 * u), int(40 * u))), fill=(245, 245, 245, 255), anchor="lm")
    dr.text((int(36 * u), int(112 * u)), "Claude  ·  ameetfx", font=font("body", int(26 * u)), fill=(150, 150, 160, 255), anchor="lm")
    done = n >= len(msg); pulse = 1 + 0.15 * max(0.0, math.sin((t - 0.3 - len(msg) * 0.05) * 9)) if done else 1
    R = 38 * u * pulse; bx, by = cw - 70 * u, ch / 2
    dr.ellipse([bx - R, by - R, bx + R, by + R], fill=(255, 120, 60, 255) if done else (110, 110, 120, 255))
    dr.line([(bx, by + R * 0.45), (bx, by - R * 0.45)], fill=(255, 255, 255, 255), width=max(2, int(5 * u)))
    dr.line([(bx - R * 0.35, by - R * 0.1), (bx, by - R * 0.45), (bx + R * 0.35, by - R * 0.1)], fill=(255, 255, 255, 255), width=max(2, int(5 * u)))
    q = ease_out_back(t / 0.35, 1.3)
    return over_center(out, rgba_transform(np.array(im), max(0.05, q)), W / 2, f(o, "y", 0.06) * H + ch / 2, env(t, d, 0.05, 0.25))
