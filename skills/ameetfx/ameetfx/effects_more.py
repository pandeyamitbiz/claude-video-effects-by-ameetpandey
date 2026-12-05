"""ameetfx batch 5: common reel effects, written from scratch for ameetbuilds.
Loaded at the end of effects.py, so these register into the same REGISTRY.
"""
from __future__ import annotations

import glob
import math
import os
import random
import re
import subprocess

import cv2
import numpy as np

from .core import (FFMPEG, BRAND, blank, clamp, draw_on, ease_in_out, ease_out_back, ease_out_cubic, env, face_of,
                   fit_size, font, over, over_center, rgba_transform, text_rgba, zoom)
from .effects import U, _grade, arrow_point, effect, f, hexcol, person


def _cards(o, ctx, n, w, h):
    """Images from opts['images'] (a folder), else generated brand tiles. RGBA list, w x h, rounded."""
    u = U(ctx); out = []
    folder = o.get("images")
    if folder and os.path.isdir(folder):
        files = sorted(sum([glob.glob(os.path.join(folder, e)) for e in ("*.jpg", "*.jpeg", "*.png", "*.webp")], []))
        for p in files[:n]:
            im = cv2.imread(p, cv2.IMREAD_COLOR)
            if im is None: continue
            im = cv2.cvtColor(im, cv2.COLOR_BGR2RGB); ih, iw = im.shape[:2]; s = max(w / iw, h / ih)
            im = cv2.resize(im, (int(iw * s) + 1, int(ih * s) + 1))
            y0, x0 = (im.shape[0] - h) // 2, (im.shape[1] - w) // 2
            out.append(np.dstack([im[y0:y0 + h, x0:x0 + w], np.full((h, w), 255, np.uint8)]))
    pal = [BRAND["volt"], BRAND["blue"], BRAND["red"], (40, 200, 120), (250, 250, 250), (150, 90, 255)]
    i = 0
    while len(out) < n:
        c = blank(w, h); im, dr = draw_on(c); col = pal[i % len(pal)]
        dr.rectangle([0, 0, w, h], fill=col + (255,))
        ink = BRAND["ink"] if sum(col) > 400 else (255, 255, 255)
        dr.text((w / 2, h / 2), f"{i + 1:02d}", font=font("display", int(h * 0.32)), fill=ink + (255,), anchor="mm")
        out.append(np.array(im)); i += 1
    for c in out:
        m = blank(w, h); im, dr = draw_on(m)
        dr.rounded_rectangle([0, 0, w - 1, h - 1], radius=int(min(w, h) * 0.08), fill=(255, 255, 255, 255))
        c[..., 3] = np.minimum(c[..., 3], np.array(im)[..., 3])
    return out[:n]


def _num(s):
    m = re.match(r"^(\D*)([\d,.]+)(\D*)$", s.strip())
    return m.groups() if m else ("", "0", "")


@effect("wipe-compare", "look", "Before/after: a white divider sweeps across with the new look on one side, labels on top",
        "look (after: ink|mono|sunset|blueprint, default ink), text (labels with |, default BEFORE|AFTER)", 2.6)
def wipe_compare(img, t, d, o, ctx):
    W, H, u = ctx["W"], ctx["H"], U(ctx)
    after = _grade(img, o.get("look", "ink"))
    p = ease_in_out(clamp(t / (d * 0.5)))
    if t > d * 0.75: p *= 1 - ease_in_out((t - d * 0.75) / (d * 0.25))
    x = int(W * (1 - p)); out = img.copy(); out[:, x:] = after[:, x:]
    if 0 < x < W:
        out[:, max(0, x - int(3 * u)):x + int(3 * u)] = 255
        kn = blank(int(70 * u), int(70 * u)); im, dr = draw_on(kn)
        dr.ellipse([0, 0, kn.shape[1] - 1, kn.shape[0] - 1], fill=(255, 255, 255, 255))
        dr.text((kn.shape[1] / 2, kn.shape[0] / 2), "<>", font=font("bold", int(30 * u)), fill=BRAND["ink"] + (255,), anchor="mm")
        over_center(out, np.array(im), x, H * 0.5)
    labs = (o.get("text", "BEFORE|AFTER").split("|") + ["", ""])[:2]
    for lab, cx, show in ((labs[0], W * 0.2, x > W * 0.35), (labs[1], W * 0.8, x < W * 0.65)):
        if show and lab:
            over_center(out, text_rgba(lab.upper(), "bold", int(40 * u), (255, 255, 255), int(4 * u), (0, 0, 0)), cx, H * 0.08)
    return out


@effect("task-list", "overlay", "A checklist card beside you ticks off one item at a time",
        "text (items with |), title (default TODAY), ticks (effect seconds with |), side (left|right), y (0-1 top edge, default 0.03)", 4.0)
def task_list(img, t, d, o, ctx):
    W, H, u = ctx["W"], ctx["H"], U(ctx)
    items = o.get("text", "Write the hook|Shoot one take|Add effects|Post").split("|")
    ticks = [float(x) for x in o.get("ticks", "").split("|") if x] or [0.7 + i * (d - 1.1) / len(items) for i in range(len(items))]
    cw = int(W * 0.46); rh = int(62 * u); ch = int(96 * u + rh * len(items))
    card = blank(cw, ch); im, dr = draw_on(card)
    dr.rounded_rectangle([0, 0, cw - 1, ch - 1], radius=int(28 * u), fill=(255, 255, 255, 240))
    dr.text((int(30 * u), int(24 * u)), o.get("title", "TODAY").upper(), font=font("display", int(38 * u)), fill=BRAND["ink"] + (255,))
    bf = font("bold", fit_size(max(items, key=len), "bold", int(cw - 120 * u), int(32 * u)))
    for i, it in enumerate(items):
        y = int(86 * u + i * rh); done = t >= ticks[min(i, len(ticks) - 1)]
        bx, b = int(28 * u), int(38 * u)
        green = (40, 200, 120)
        dr.rounded_rectangle([bx, y + 8 * u, bx + b, y + 8 * u + b], radius=int(10 * u),
                             fill=(green if done else (255, 255, 255)) + (255,),
                             outline=(green if done else (180, 180, 190)) + (255,), width=max(2, int(3 * u)))
        if done:
            dr.line([(bx + 9 * u, y + 27 * u), (bx + 17 * u, y + 36 * u), (bx + 31 * u, y + 18 * u)], fill=(255, 255, 255, 255), width=max(2, int(6 * u)))
        tc = (150, 150, 158) if done else BRAND["ink"]
        dr.text((bx + b + 18 * u, y + 27 * u), it, font=bf, fill=tc + (255,), anchor="lm")
        if done:
            dr.line([(bx + b + 18 * u, y + 27 * u), (bx + b + 18 * u + bf.getlength(it), y + 27 * u)], fill=(150, 150, 158, 255), width=max(2, int(3 * u)))
    right = o.get("side", "right") != "left"
    p = ease_out_back(t / 0.35, 1.3); a = env(t, d, 0.05, 0.25)
    cx = W - cw / 2 - 24 * u if right else cw / 2 + 24 * u
    return over_center(img.copy(), rgba_transform(np.array(im), max(0.05, p)), cx, f(o, "y", 0.03) * H + ch / 2, a)


@effect("comment-type", "overlay", "A comment box types a reply and posts it; the comment pops up above",
        "text (comment, default LINK), name (default ameetbuilds), y (0-1, default 0.8)", 3.0)
def comment_type(img, t, d, o, ctx):
    W, H, u = ctx["W"], ctx["H"], U(ctx)
    msg = o.get("text", "LINK"); name = o.get("name", "ameetbuilds")
    cw, ch = int(W * 0.9), int(110 * u); y = f(o, "y", 0.8) * H
    t_type = 0.4 + len(msg) * 0.08; n = int(len(msg) * clamp((t - 0.4) / max(0.3, len(msg) * 0.08))); sent = t > t_type + 0.35
    a = env(t, d, 0.15, 0.25)

    def avatar(dr):
        dr.ellipse([int(20 * u), int(20 * u), int(90 * u), int(90 * u)], fill=BRAND["volt"] + (255,))
        dr.text((int(55 * u), int(55 * u)), name[:1].upper(), font=font("display", int(40 * u)), fill=BRAND["ink"] + (255,), anchor="mm")

    bar = blank(cw, ch); im, dr = draw_on(bar)
    dr.rounded_rectangle([0, 0, cw - 1, ch - 1], radius=ch // 2, fill=(28, 28, 32, 235)); avatar(dr)
    shown = "" if sent else msg[:n]; bf = font("bold", int(40 * u))
    dr.text((int(115 * u), ch / 2), shown or "Add a comment...", font=bf if shown else font("body", int(40 * u)),
            fill=(255, 255, 255, 255) if shown else (140, 140, 150, 255), anchor="lm")
    if shown and int(t * 3) % 2 == 0:
        x = int(118 * u + bf.getlength(shown)); dr.rectangle([x, ch * 0.3, x + 3 * u, ch * 0.7], fill=(255, 255, 255, 255))
    dr.text((cw - int(40 * u), ch / 2), "Post", font=font("bold", int(38 * u)), fill=(BRAND["volt"] if n else (90, 90, 100)) + (255,), anchor="rm")
    out = over_center(img.copy(), np.array(im), W / 2, y, a)
    if sent:
        p = ease_out_back((t - t_type - 0.35) / 0.35, 1.6)
        b = blank(cw, int(130 * u)); im2, dr2 = draw_on(b); avatar(dr2)
        dr2.text((int(115 * u), int(20 * u)), name + "  · now", font=font("bold", int(30 * u)), fill=(255, 255, 255, 255),
                 stroke_width=int(3 * u), stroke_fill=(0, 0, 0, 255))
        dr2.text((int(115 * u), int(60 * u)), msg, font=font("bold", int(44 * u)), fill=(255, 255, 255, 255),
                 stroke_width=int(4 * u), stroke_fill=(0, 0, 0, 255))
        out = over_center(out, rgba_transform(np.array(im2), max(0.05, p)), W / 2, y - 140 * u, a)
    return out


@effect("follow-tap", "overlay", "A Follow button pops up, a fingertip taps it and it flips to Following",
        "at (effect seconds of the tap, default 0.9), x, y (0-1, default 0.5, 0.82)", 2.2)
def follow_tap(img, t, d, o, ctx):
    W, H, u = ctx["W"], ctx["H"], U(ctx)
    at = f(o, "at", 0.9); done = t >= at
    bw, bh = int(380 * u), int(110 * u)
    b = blank(bw, bh); im, dr = draw_on(b)
    dr.rounded_rectangle([0, 0, bw - 1, bh - 1], radius=int(24 * u), fill=((60, 60, 68) if done else BRAND["blue"]) + (255,))
    dr.text((bw / 2, bh / 2), "Following" if done else "Follow", font=font("bold", int(48 * u)), fill=(255, 255, 255, 255), anchor="mm")
    press = 1 - 0.1 * math.sin(clamp((t - at + 0.05) / 0.2) * math.pi)
    p = ease_out_back(t / 0.3, 1.8); a = env(t, d, 0.05, 0.25)
    cx, cy = f(o, "x", 0.5) * W, f(o, "y", 0.82) * H
    out = over_center(img.copy(), rgba_transform(np.array(im), max(0.05, p * press)), cx, cy, a)
    if at - 0.4 < t < at + 0.4:
        k = 1 - abs(t - at) / 0.4; r = int((40 + 30 * (1 - k)) * u); fx = cx + bw * 0.2
        lay = blank(W, H); im2, dr2 = draw_on(lay)
        dr2.ellipse([fx - r, cy - r, fx + r, cy + r], fill=(255, 255, 255, int(150 * k)), outline=(255, 255, 255, int(255 * k)), width=max(2, int(4 * u)))
        out = over(out, np.array(im2), 0, 0, a)
    return out


@effect("freeze-point", "overlay", "The frame freezes with a flash, dims a little, and a marker arrow points at you with a label",
        "text (label, default THIS GUY), x, y (0-1 target, default beside your face), color (hex)", 2.0)
def freeze_point(img, t, d, o, ctx):
    W, H, u = ctx["W"], ctx["H"], U(ctx); st = ctx["state"]
    if "fz" not in st: st["fz"] = img.copy()
    still = (st["fz"].astype(np.float32) * 0.82).astype(np.uint8)
    if t < 0.08: still = np.clip(st["fz"].astype(np.int16) + int(150 * (1 - t / 0.08)), 0, 255).astype(np.uint8)
    fc = face_of(ctx) or (W / 2, H * 0.35, W * 0.25)
    tx_ = f(o, "x", (fc[0] + fc[2] * 0.7) / W); ty_ = f(o, "y", (fc[1] + fc[2] * 1.1) / H)
    return arrow_point(still, t, d, {"x": str(tx_), "y": str(ty_), "text": o.get("text", "THIS GUY"), "color": o.get("color", "")}, ctx)


@effect("key-rain", "person", "Keyboard keys rain down behind you and bounce once",
        "text (keys with |, default CTRL|C|V|Z|ESC|ENTER|TAB|AI), count (default 26)", 3.0)
def key_rain(img, t, d, o, ctx):
    W, H, u = ctx["W"], ctx["H"], U(ctx); st = ctx["state"]
    keys = o.get("text", "CTRL|C|V|Z|ESC|ENTER|TAB|AI").split("|"); n = int(f(o, "count", 26))
    if "kr" not in st:
        sprites = []
        for k in keys:
            fn = font("bold", int(46 * u)); w = int(max(120 * u, fn.getlength(k) + 60 * u)); h = int(120 * u)
            c = blank(w, h + int(14 * u)); im, dr = draw_on(c)
            dr.rounded_rectangle([0, int(14 * u), w - 1, h + int(13 * u)], radius=int(20 * u), fill=(170, 170, 178, 255))
            dr.rounded_rectangle([0, 0, w - 1, h - 1], radius=int(20 * u), fill=(250, 250, 252, 255))
            dr.text((w / 2, h / 2), k, font=fn, fill=BRAND["ink"] + (255,), anchor="mm"); sprites.append(np.array(im))
        rng = np.random.default_rng(9)
        st["kr"] = (sprites, rng.uniform(0.05, 0.95, n), rng.uniform(0, d * 0.6, n), rng.uniform(-40, 40, n),
                    rng.integers(0, len(keys), n), rng.uniform(0.7, 1.1, n))
    sprites, xs, t0s, rots, which, sc = st["kr"]
    lay = blank(W, H); floor = H * 0.86; g = 4200 * u
    for x, t0, r, w, s in zip(xs, t0s, rots, which, sc):
        lt = t - t0
        if lt < 0: continue
        y = -100 * u + 0.5 * g * lt * lt
        if y > floor:
            tb = math.sqrt(2 * (floor + 100 * u) / g); v = g * tb * 0.35; lb = lt - tb
            y = floor - max(0.0, v * lb - 0.5 * g * lb * lb)
        over_center(lay, rgba_transform(sprites[w], s, r + lt * 60), x * W, y)
    return over(img.copy(), lay, 0, 0, env(t, d, 0.01, 0.3), mask=1 - person(ctx))


@effect("countdown", "overlay", "A flip-clock tile counts 3, 2, 1 above your head, each number punching in",
        "from (default 3), y (0-1, default 0.12)", 3.0)
def countdown(img, t, d, o, ctx):
    W, H, u = ctx["W"], ctx["H"], U(ctx)
    n0 = max(1, int(f(o, "from", 3))); step = d / n0; i = min(n0 - 1, int(t / step)); lt = t - i * step
    tw, th = int(240 * u), int(280 * u)
    tile = blank(tw, th); im, dr = draw_on(tile)
    dr.rounded_rectangle([0, 0, tw - 1, th - 1], radius=int(34 * u), fill=BRAND["ink"] + (240,))
    dr.text((tw / 2, th / 2), str(n0 - i), font=font("display", int(210 * u)), fill=BRAND["volt"] + (255,), anchor="mm")
    dr.line([(0, th / 2), (tw, th / 2)], fill=(0, 0, 0, 255), width=max(2, int(5 * u)))
    s = 1.35 - 0.35 * ease_out_cubic(lt / 0.2)
    return over_center(img.copy(), rgba_transform(np.array(im), s), W / 2, f(o, "y", 0.12) * H, env(t, d, 0.05, 0.15))


@effect("tunnel", "camera", "The frame nests inside itself again and again, slowly spinning into the middle",
        "ratio (size of each copy, default 0.72), spin (degrees per level, default 6)", 2.5)
def tunnel(img, t, d, o, ctx):
    W, H = ctx["W"], ctx["H"]; k = env(t, d, 0.3, 0.3)
    r = f(o, "ratio", 0.72); spin = f(o, "spin", 6); out = img.copy(); grow = (t * 0.6) % 1
    ones = np.ones((H, W), np.float32)
    for lvl in range(1, 9):
        s = r ** (lvl - grow)
        if s * W < 8: break
        M = cv2.getRotationMatrix2D((W / 2, H / 2), spin * (lvl - grow) * k, s)
        small = cv2.warpAffine(img, M, (W, H), borderValue=(0, 0, 0))
        mask = cv2.warpAffine(ones, M, (W, H))[..., None] * k
        out = (out * (1 - mask) + small * mask).astype(np.uint8)
    return out


@effect("cover-mag", "person", "You become a magazine cover: big masthead behind your head, cover lines, issue tag",
        "text (masthead, default BUILDER), lines (with |), issue, color (masthead hex)", 3.0)
def cover_mag(img, t, d, o, ctx):
    W, H, u = ctx["W"], ctx["H"], U(ctx)
    k = env(t, d, 0.2, 0.3)
    name = o.get("text", "BUILDER").upper(); col = hexcol(o.get("color"), BRAND["red"])
    lay = blank(W, H)
    mh = text_rgba(name, "display", fit_size(name, "display", int(W * 0.94), int(330 * u)), col)
    over_center(lay, mh, W / 2, H * 0.03 + mh.shape[0] / 2)
    behind = over(img.copy(), lay, 0, 0, k, mask=1 - person(ctx))
    fr = blank(W, H); im, dr = draw_on(fr)
    dr.text((W - 40 * u, 30 * u), o.get("issue", "ISSUE 01"), font=font("mono", int(28 * u)), fill=(255, 255, 255, 255), anchor="ra",
            stroke_width=int(3 * u), stroke_fill=(0, 0, 0, 255))
    for i, l in enumerate(o.get("lines", "How I ship daily|Zero-code tools|Inside my studio").split("|")):
        p = ease_out_cubic((t - 0.3 - i * 0.15) / 0.35)
        if p <= 0: continue
        y = H * (0.52 + i * 0.07); x = 40 * u - (1 - p) * 300 * u
        dr.rectangle([x, y - 4 * u, x + 10 * u, y + 52 * u], fill=col + (255,))
        dr.text((x + 26 * u, y), l.upper(), font=font("display", int(44 * u)), fill=(255, 255, 255, 255), stroke_width=int(4 * u), stroke_fill=(0, 0, 0, 255))
    out = over(behind, np.array(im), 0, 0, k)
    bh = int(70 * u); bar = blank(W, bh); bar[..., :3] = BRAND["ink"]; bar[..., 3] = 230
    over(out, bar, 0, H - bh, k)
    return over_center(out, text_rgba(BRAND["handle"] + "  ·  " + BRAND["site"], "mono", int(30 * u), BRAND["volt"]), W / 2, H - bh / 2, k)


@effect("doodle", "overlay", "Marker doodles draw themselves around you: a loop round your head, stars, a squiggle, a word",
        "text (word, default WOW), color (hex, default volt)", 2.5)
def doodle(img, t, d, o, ctx):
    W, H, u = ctx["W"], ctx["H"], U(ctx)
    col = hexcol(o.get("color"), BRAND["volt"]) + (255,); lw = max(3, int(10 * u))
    cx, cy, s = face_of(ctx) or (W / 2, H * 0.35, W * 0.25)
    p = ease_in_out(clamp(t / (d * 0.6))); lay = blank(W, H); im, dr = draw_on(lay)
    pts = []
    for i in range(int(80 * p)):
        a_ = -math.pi / 2 + i / 80 * 2 * math.pi * 1.08; rr = s * (1.2 + 0.05 * math.sin(i * 0.5))
        pts.append((cx + math.cos(a_) * rr * 0.95, cy - s * 0.1 + math.sin(a_) * rr * 1.25))
    if len(pts) > 1: dr.line(pts, fill=col, width=lw, joint="curve")
    for j, (sx, sy) in enumerate([(cx - s * 1.8, cy - s * 1.1), (cx + s * 1.8, cy - s * 0.8), (cx + s * 1.6, cy + s * 1.5)]):
        q = clamp(p * 3 - j * 0.6)
        if q <= 0: continue
        R = 34 * u * ease_out_back(q, 2)
        star = [(sx + math.cos(-math.pi / 2 + k * math.pi / 5) * (R if k % 2 == 0 else R * 0.45),
                 sy + math.sin(-math.pi / 2 + k * math.pi / 5) * (R if k % 2 == 0 else R * 0.45)) for k in range(11)]
        dr.line(star, fill=col, width=max(2, lw // 2), joint="curve")
    m_ = int(40 * clamp(p * 1.4 - 0.4))
    sq = [(cx - s * 1.0 + i * s * 0.05, cy + s * 2.2 + math.sin(i * 0.8) * 14 * u) for i in range(m_)]
    if len(sq) > 1: dr.line(sq, fill=col, width=lw, joint="curve")
    word = o.get("text", "WOW")
    if p > 0.6:
        n2 = int(len(word) * clamp((p - 0.6) / 0.3))
        dr.text((max(30 * u, cx - s * 2.2), cy - s * 2.1), word[:n2], font=font("serif", int(90 * u)), fill=col,
                stroke_width=int(4 * u), stroke_fill=(0, 0, 0, 255))
    return over(img.copy(), np.array(im), 0, 0, env(t, d, 0.01, 0.3))


@effect("orbit-cards", "person", "Cards (your covers, or brand tiles) circle your head: in front when low, behind when high",
        "images (folder), count (default 8), speed (turns per second, default 0.25), size (default 1)", 4.0)
def orbit_cards(img, t, d, o, ctx):
    W, H, u = ctx["W"], ctx["H"], U(ctx); st = ctx["state"]
    n = int(f(o, "count", 8)); sz = f(o, "size", 1.0)
    if "oc" not in st: st["oc"] = _cards(o, ctx, n, int(170 * u * sz), int(255 * u * sz))
    fc = face_of(ctx) or (W / 2, H * 0.35, W * 0.25); cx, cy = fc[0], fc[1] - fc[2] * 0.1
    k = ease_out_cubic(t / 0.6) * (1 - ease_in_out((t - (d - 0.4)) / 0.4))
    R = W * 0.4 * k; tilt = 0.3
    items = []
    for i, c in enumerate(st["oc"]):
        a_ = 2 * math.pi * (i / n + t * f(o, "speed", 0.25)); z = math.sin(a_)
        items.append((z, cx + math.cos(a_) * R, cy + z * R * tilt, c))
    front, back = blank(W, H), blank(W, H)
    for z, x, y, c in sorted(items, key=lambda q: q[0]):
        over_center(front if z > 0 else back, rgba_transform(c, (0.72 + 0.28 * (z + 1) / 2) * max(0.05, k)), x, y)
    out = over(img.copy(), back, 0, 0, 1.0, mask=1 - person(ctx))
    return over(out, front, 0, 0, 1.0)


@effect("confetti", "person", "A word slams in above your head and confetti bursts out, some pieces behind you, some in front",
        "text (default LET'S GO), count (default 160)", 2.5)
def confetti(img, t, d, o, ctx):
    W, H, u = ctx["W"], ctx["H"], U(ctx); st = ctx["state"]; n = int(f(o, "count", 160))
    if "cf" not in st:
        rng = np.random.default_rng(21); fc = face_of(ctx) or (W / 2, H * 0.35, W * 0.25)
        st["cf"] = dict(o=(fc[0], fc[1] - fc[2] * 1.3), ang=rng.uniform(-math.pi, 0, n), spd=rng.uniform(900, 2200, n) * u,
                        spin=rng.uniform(-12, 12, n), col=rng.integers(0, 5, n), fr=rng.random(n) > 0.5, w=rng.uniform(10, 22, n) * u)
    c = st["cf"]; ox, oy = c["o"]; pal = [BRAND["volt"], BRAND["blue"], BRAND["red"], (40, 200, 120), (255, 255, 255)]
    front, back = blank(W, H), blank(W, H); imf, drf = draw_on(front); imb, drb = draw_on(back)
    drag = (1 - math.exp(-2.2 * t)) / 2.2
    for i in range(n):
        x = ox + math.cos(c["ang"][i]) * c["spd"][i] * drag; y = oy + math.sin(c["ang"][i]) * c["spd"][i] * drag + 700 * u * t * t
        w = c["w"][i]; h = w * 0.55 * abs(math.cos(t * c["spin"][i])); a_ = t * c["spin"][i]
        pts = [(x + dx * math.cos(a_) - dy * math.sin(a_), y + dx * math.sin(a_) + dy * math.cos(a_)) for dx, dy in ((-w, -h), (w, -h), (w, h), (-w, h))]
        (drf if c["fr"][i] else drb).polygon(pts, fill=pal[c["col"][i]] + (255,))
    a = env(t, d, 0.01, 0.4)
    out = over(img.copy(), np.array(imb), 0, 0, a, mask=1 - person(ctx))
    out = over(out, np.array(imf), 0, 0, a)
    word = o.get("text", "LET'S GO").upper()
    tx = text_rgba(word, "display", fit_size(word, "display", int(W * 0.86), int(170 * u)), (255, 255, 255), int(7 * u), BRAND["ink"])
    return over_center(out, rgba_transform(tx, 1.6 - 0.6 * ease_out_cubic(t / 0.18)), W / 2, max(tx.shape[0] / 2 + 30 * u, oy), a)


@effect("see-through", "overlay", "A colour block slams in with a giant word cut out of it, so you show through the letters",
        "text, color (block hex, default volt), y (0-1, default 0.5)", 2.0)
def see_through(img, t, d, o, ctx):
    W, H, u = ctx["W"], ctx["H"], U(ctx)
    word = o.get("text", "BUILD").upper(); col = hexcol(o.get("color"), BRAND["volt"])
    mask = text_rgba(word, "display", fit_size(word, "display", int(W * 0.92), int(560 * u)), (255, 255, 255), pad=0)[..., 3]
    holes = np.zeros((H, W), np.float32); h, w = mask.shape
    y0 = int(f(o, "y", 0.5) * H - h / 2); x0 = (W - w) // 2
    holes[max(0, y0):y0 + h, max(0, x0):x0 + w] = mask[max(0, -y0):min(h, H - y0), max(0, -x0):min(w, W - x0)] / 255.0
    p = ease_out_cubic(t / 0.2); q = ease_in_out((t - (d - 0.3)) / 0.3); s = 1.25 - 0.25 * p
    if s != 1: holes = cv2.warpAffine(holes, cv2.getRotationMatrix2D((W / 2, H / 2), 0, s), (W, H))
    cover = ((1 - holes) * p * (1 - q))[..., None]
    return (img * (1 - cover) + np.array(col, np.float32) * cover).astype(np.uint8)


@effect("speed-surge", "camera", "The camera surges in with radial motion blur while a speed readout ramps 1x to 4x and back",
        "to (top speed, default 4), zoom (default 1.35)", 1.6)
def speed_surge(img, t, d, o, ctx):
    W, H, u = ctx["W"], ctx["H"], U(ctx)
    k = math.sin(clamp(t / d) * math.pi); z = 1 + (clamp(f(o, "zoom", 1.35), 1, 2) - 1) * k
    fc = face_of(ctx); cx, cy = (fc[0] / W, fc[1] / H) if fc else (0.5, 0.42)
    acc = np.zeros(img.shape, np.float32)
    for i in range(6): acc += zoom(img, min(2.0, z * (1 + 0.06 * k * i / 6)), cx, cy)
    tx = text_rgba(f"{1 + (f(o, 'to', 4) - 1) * k:.1f}x", "display", int(120 * u), BRAND["volt"], int(6 * u), BRAND["ink"])
    return over_center((acc / 6).astype(np.uint8), tx, W / 2, H * 0.08, env(t, d, 0.1, 0.1))


@effect("halftone-reveal", "transition", "Your shot builds out of glowing dots, then snaps to the full picture",
        "cell (dot spacing at 1080, default 22), color (dot tint hex, optional)", 1.4)
def halftone_reveal(img, t, d, o, ctx):
    W, H, u = ctx["W"], ctx["H"], U(ctx)
    p = clamp(t / (d * 0.75)); cell = max(4, int(f(o, "cell", 22) * u)); gw, gh = W // cell, H // cell
    small = cv2.resize(img, (gw, gh), interpolation=cv2.INTER_AREA)
    lum = cv2.cvtColor(small, cv2.COLOR_RGB2GRAY).astype(np.float32) / 255
    canvas = np.zeros_like(img); tint = hexcol(o.get("color"), None) if o.get("color") else None
    rad = (cell * 0.5 * lum * (0.4 + 0.6 * p)).astype(int)
    for yy in range(gh):
        for xx in range(gw):
            if rad[yy, xx] > 0:
                c = tint or tuple(int(v) for v in small[yy, xx])
                cv2.circle(canvas, (xx * cell + cell // 2, yy * cell + cell // 2), int(rad[yy, xx]), c, -1, cv2.LINE_AA)
    dots = cv2.add(canvas, cv2.GaussianBlur(canvas, (0, 0), cell * 0.5))
    snap = ease_in_out((t - d * 0.75) / (d * 0.25))
    return cv2.addWeighted(dots, 1 - snap, img, snap, 0)


@effect("glass-stat", "overlay", "A frosted glass card under your chin: a line graph climbs while the number counts up",
        "text (label), from, to (e.g. 0 and 120K), y (0-1, default 0.68)", 3.0)
def glass_stat(img, t, d, o, ctx):
    W, H, u = ctx["W"], ctx["H"], U(ctx)
    cw, ch = int(W * 0.78), int(340 * u); x0, y0 = int(W / 2 - cw / 2), int(f(o, "y", 0.68) * H - ch / 2)
    a = env(t, d, 0.2, 0.3); p = ease_in_out(clamp((t - 0.3) / (d * 0.6)))
    out = img.copy()
    xa, ya, xb, yb = max(0, x0), max(0, y0), min(W, x0 + cw), min(H, y0 + ch)
    region = out[ya:yb, xa:xb]
    frosted = cv2.GaussianBlur(region, (0, 0), 24 * u).astype(np.float32) * 0.72 + 255 * 0.28
    rm = blank(xb - xa, yb - ya); im, dr = draw_on(rm)
    dr.rounded_rectangle([0, 0, rm.shape[1] - 1, rm.shape[0] - 1], radius=int(40 * u), fill=(255, 255, 255, 255))
    mk = (np.array(im)[..., 3:4].astype(np.float32) / 255) * a
    out[ya:yb, xa:xb] = (region * (1 - mk) + frosted * mk).astype(np.uint8)
    lay = blank(cw, ch); im2, dr2 = draw_on(lay)
    dr2.rounded_rectangle([0, 0, cw - 1, ch - 1], radius=int(40 * u), outline=(255, 255, 255, 200), width=max(2, int(3 * u)))
    dr2.text((int(40 * u), int(32 * u)), o.get("text", "Monthly views"), font=font("bold", int(36 * u)), fill=(30, 30, 36, 255))
    pre, num, suf = _num(o.get("to", "120K")); start = float(re.sub(r"[^\d.]", "", o.get("from", "0")) or 0)
    v = start + (float(num.replace(",", "")) - start) * p
    dr2.text((int(40 * u), int(80 * u)), f"{pre}{v:,.0f}{suf}", font=font("display", int(100 * u)), fill=BRAND["ink"] + (255,))
    pts = [(cw * 0.52 + s * cw * 0.4, ch * 0.8 - (s ** 1.6) * ch * 0.52 - math.sin(s * 9) * 8 * u)
           for s in (i / 40 for i in range(int(40 * p) + 1))]
    if len(pts) > 1:
        dr2.line(pts, fill=(40, 190, 110, 255), width=max(3, int(8 * u)), joint="curve")
        ex, ey = pts[-1]; dr2.ellipse([ex - 12 * u, ey - 12 * u, ex + 12 * u, ey + 12 * u], fill=(40, 190, 110, 255))
    return over(out, np.array(im2), x0, y0, a)


@effect("top-headline", "camera", "A headline card slides down from the top and pushes your shot into the lower part",
        "text (lines with |), mark (words to highlight), split (card share of height, default 0.34)", 3.0)
def top_headline(img, t, d, o, ctx):
    W, H, u = ctx["W"], ctx["H"], U(ctx)
    full_h = int(H * f(o, "split", 0.34))
    k = ease_out_cubic(t / 0.4) * (1 - ease_in_out((t - (d - 0.35)) / 0.35)); ch = int(full_h * k)
    if ch < 2: return img
    out = np.empty_like(img); out[:ch] = BRAND["paper"]
    top = int(ch * 0.55); out[ch:] = img[top:top + H - ch]
    full = blank(W, full_h); im, dr = draw_on(full)
    lines = o.get("text", "I replaced my editor|with 50 lines of code").split("|"); mark = o.get("mark", "50 lines")
    fn = font("display", fit_size(max(lines, key=len), "display", int(W * 0.88), int(84 * u)))
    lh = fn.getbbox("Hg")[3] + 16 * u; y = full_h / 2 - lh * len(lines) / 2 - 10 * u
    for l in lines:
        x = W / 2 - fn.getlength(l) / 2; i = l.find(mark) if mark else -1
        if i >= 0:
            mx0 = x + fn.getlength(l[:i]); dr.rectangle([mx0 - 8 * u, y + 6 * u, mx0 + fn.getlength(mark) + 8 * u, y + lh - 4 * u], fill=BRAND["volt"] + (255,))
        dr.text((x, y), l, font=fn, fill=BRAND["ink"] + (255,)); y += lh
    dr.text((W / 2, full_h - 36 * u), BRAND["handle"], font=font("mono", int(28 * u)), fill=(120, 120, 128, 255), anchor="mm")
    full = np.array(im)
    return over(out, full[full_h - ch:], 0, 0)


@effect("image-wall", "person", "A grid of your covers (or brand tiles) fills the wall behind you while a counter ticks up",
        "images (folder), count (default 12), text (label, default reels shipped), to (default 365)", 3.0)
def image_wall(img, t, d, o, ctx):
    W, H, u = ctx["W"], ctx["H"], U(ctx); st = ctx["state"]; n = int(f(o, "count", 12))
    cols = 3; cw = int(W / cols - 18 * u); chh = int(cw * 1.5)
    if "iw" not in st: st["iw"] = _cards(o, ctx, n, cw, chh)
    wall = np.empty((H, W, 3), np.uint8); wall[:] = BRAND["ink"]
    for i, c in enumerate(st["iw"]):
        q = ease_out_back(clamp((t - i * 0.08) / 0.3), 1.6)
        if q <= 0: continue
        r, cc = divmod(i, cols)
        over_center(wall, rgba_transform(c, max(0.05, q)), 9 * u + cc * (cw + 18 * u) + cw / 2, 9 * u + r * (chh + 18 * u) + chh / 2)
    k = ease_out_cubic(t / 0.3) * (1 - ease_in_out((t - (d - 0.3)) / 0.3))
    bgm = (1 - person(ctx)[..., None]) * k
    out = (img * (1 - bgm) + wall * bgm).astype(np.uint8)
    tx = text_rgba(f"{int(f(o, 'to', 365) * ease_out_cubic(clamp(t / (d * 0.7))))}", "display", int(170 * u), BRAND["volt"], int(7 * u), BRAND["ink"])
    lab = text_rgba(o.get("text", "reels shipped").upper(), "bold", int(44 * u), (255, 255, 255), int(4 * u), BRAND["ink"])
    over_center(out, tx, W / 2, H * 0.78, k)
    return over_center(out, lab, W / 2, H * 0.78 + tx.shape[0] * 0.55, k)


@effect("tier-rank", "overlay", "A tier list drops in and your pick flies into the S row",
        "item (your pick, default AI), others (items with |), title (default TOOLS TIER LIST), y (0-1, default 0.68)", 3.2)
def tier_rank(img, t, d, o, ctx):
    W, H, u = ctx["W"], ctx["H"], U(ctx)
    tiers = [("S", (255, 92, 92)), ("A", (255, 170, 80)), ("B", (255, 222, 90)), ("C", (150, 220, 110))]
    others = o.get("others", "Notes|Docs|Sheets|Mail|Chat|Maps").split("|"); pick = o.get("item", "AI")
    cw = int(W * 0.9); rh = int(110 * u); ch = int(90 * u + rh * len(tiers))
    card = blank(cw, ch); im, dr = draw_on(card)
    dr.rounded_rectangle([0, 0, cw - 1, ch - 1], radius=int(24 * u), fill=(22, 22, 26, 238))
    dr.text((cw / 2, int(45 * u)), o.get("title", "TOOLS TIER LIST"), font=font("display", int(46 * u)), fill=(255, 255, 255, 255), anchor="mm")
    cf = font("bold", int(32 * u))
    for i, (lab, col) in enumerate(tiers):
        y = int(90 * u + i * rh)
        dr.rectangle([0, y, int(110 * u), y + rh - 6 * u], fill=col + (255,))
        dr.text((int(55 * u), y + rh / 2), lab, font=font("display", int(60 * u)), fill=BRAND["ink"] + (255,), anchor="mm")
        x = int(130 * u)
        for it in (others[(i - 1)::3] if i else []):
            w = cf.getlength(it) + 36 * u
            dr.rounded_rectangle([x, y + 18 * u, x + w, y + rh - 24 * u], radius=int(14 * u), fill=(60, 60, 70, 255))
            dr.text((x + w / 2, y + rh / 2 - 3 * u), it, font=cf, fill=(230, 230, 235, 255), anchor="mm"); x += int(w + 14 * u)
    p = ease_out_cubic(t / 0.4); a = env(t, d, 0.05, 0.3)
    cy = f(o, "y", 0.68) * H - (1 - p) * H * 0.5
    out = over_center(img.copy(), np.array(im), W / 2, cy, a)
    fly = ease_out_back(clamp((t - 0.9) / 0.6), 1.5)
    if fly > 0:
        pf = font("display", int(44 * u)); w = int(pf.getlength(pick) + 50 * u); h = int(rh - 36 * u)
        chip = blank(w, h); im2, dr2 = draw_on(chip)
        dr2.rounded_rectangle([0, 0, w - 1, h - 1], radius=int(16 * u), fill=BRAND["volt"] + (255,))
        dr2.text((w / 2, h / 2), pick, font=pf, fill=BRAND["ink"] + (255,), anchor="mm")
        tx_, ty_ = W / 2 - cw / 2 + 130 * u + w / 2, cy - ch / 2 + 90 * u + rh / 2 - 3 * u
        sx, sy = W / 2, H * 0.98
        x = sx + (tx_ - sx) * fly; y = sy + (ty_ - sy) * fly - math.sin(clamp(fly) * math.pi) * 200 * u
        out = over_center(out, rgba_transform(np.array(im2), 1 + 0.4 * (1 - clamp(fly)), (1 - clamp(fly)) * 25), x, y, a)
    return out


@effect("waveform", "overlay", "A dark panel above your head shows your voice as bars that move with the audio",
        "color (hex, default volt), y (0-1, default 0.1)", 3.0)
def waveform(img, t, d, o, ctx):
    W, H, u = ctx["W"], ctx["H"], U(ctx); st = ctx["state"]
    if "wf" not in st:
        try:
            raw = subprocess.run([FFMPEG, "-v", "error", "-i", ctx["path"], "-ac", "1", "-ar", "8000", "-f", "s16le", "-"],
                                 capture_output=True, check=True).stdout
            st["wf"] = np.abs(np.frombuffer(raw, np.int16).astype(np.float32)) / 32768
        except Exception:
            st["wf"] = np.zeros(1, np.float32)
    a8 = st["wf"]; nb, win, now = 36, 1.2, ctx["time"]
    peak = max(1e-3, float(np.percentile(a8, 99)) if a8.size > 10 else 1.0)
    cw, ch = int(W * 0.84), int(190 * u)
    card = blank(cw, ch); im, dr = draw_on(card)
    dr.rounded_rectangle([0, 0, cw - 1, ch - 1], radius=int(30 * u), fill=(14, 14, 16, 225))
    col = hexcol(o.get("color"), BRAND["volt"]) + (255,); bw = (cw - 60 * u) / nb
    for i in range(nb):
        ts = now - win + i * win / nb; i0, i1 = int(ts * 8000), int((ts + win / nb) * 8000)
        seg = a8[max(0, i0):max(0, i1)]
        v = float(seg.mean()) / peak * 2.2 if seg.size else 0.0
        h = max(6 * u, min(1.0, v) * (ch - 60 * u)); x = 30 * u + i * bw
        dr.rounded_rectangle([x + bw * 0.2, ch / 2 - h / 2, x + bw * 0.8, ch / 2 + h / 2], radius=int(bw * 0.3), fill=col)
    return over_center(img.copy(), rgba_transform(np.array(im), max(0.05, ease_out_back(t / 0.3, 1.3))), W / 2, f(o, "y", 0.1) * H, env(t, d, 0.05, 0.25))
