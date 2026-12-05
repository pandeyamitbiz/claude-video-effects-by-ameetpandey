"""ameetfx batch 6: more reel effects, written from scratch for ameetbuilds.
Loaded at the end of effects.py, so these register into the same REGISTRY.
"""
from __future__ import annotations

import math
import os
import random

import cv2
import numpy as np

from .core import (BRAND, blank, clamp, draw_on, ease_in_out, ease_out_back, ease_out_cubic, env, face_of,
                   fit_size, font, over, over_center, rgba_transform, text_rgba)
from .effects import U, clean_matte, effect, f, hexcol, person
from .effects_more import _cards


def _behind(img, layer_rgb, alpha, ctx):
    """Put an RGB layer (with HxW alpha 0..1) behind the person."""
    m = person(ctx)[..., None]; a = alpha[..., None] * (1 - m)
    return (img * (1 - a) + layer_rgb * a).astype(np.uint8)


def _head(ctx):
    W, H = ctx["W"], ctx["H"]
    return face_of(ctx) or (W / 2, H * 0.35, W * 0.25)


# ---------------------------------------------------------------- 1 chrome word
@effect("chrome-word", "person", "A shiny chrome 3D word sits behind your head, with a light sweep across it",
        "text (default EDIT), y (0-1, default 0.2), tint (hex, optional)", 3.0)
def chrome_word(img, t, d, o, ctx):
    W, H, u = ctx["W"], ctx["H"], U(ctx); st = ctx["state"]
    word = o.get("text", "EDIT").upper()
    if st.get("cw_key") != (word, W):
        m = text_rgba(word, "display", fit_size(word, "display", int(W * 0.9), int(380 * u)), (255, 255, 255), pad=int(30 * u))[..., 3]
        m = m.astype(np.float32) / 255; h, w = m.shape
        yy = np.linspace(0, 1, h, dtype=np.float32)[:, None]
        metal = 0.55 + 0.45 * np.cos(yy * math.pi * 2.6 + 0.6)          # silver bands
        gy, gx = np.gradient(cv2.GaussianBlur(m, (0, 0), 4 * u + 0.5))
        bevel = np.clip(0.5 - (gx + gy) * 18, 0, 1)                         # light from top-left
        shade = np.clip(metal * 0.65 + bevel * 0.55, 0, 1)
        face = np.dstack([shade * 235 + 12, shade * 238 + 12, shade * 245 + 10]).clip(0, 255)
        depth = int(16 * u); canvas = np.zeros((h + depth, w + depth, 4), np.float32)
        for k in range(depth, 0, -1):                                       # extrusion
            c = 40 + 50 * (1 - k / depth)
            sl = canvas[k:k + h, k:k + w]; a = m[..., None]
            sl[..., :3] = sl[..., :3] * (1 - a) + c * a; sl[..., 3:] = np.maximum(sl[..., 3:], a * 255)
        sl = canvas[:h, :w]; a = m[..., None]
        sl[..., :3] = sl[..., :3] * (1 - a) + face * a; sl[..., 3:] = np.maximum(sl[..., 3:], a * 255)
        st["cw_key"] = (word, W); st["cw"] = canvas; st["cw_m"] = m
    cw = st["cw"].copy(); h, w = st["cw_m"].shape
    sweep = ((t * 0.7) % 1.4 - 0.2) * w                                    # moving glint
    xx = np.arange(w, dtype=np.float32)[None, :]; yy = np.arange(h, dtype=np.float32)[:, None]
    glint = np.exp(-((xx + yy * 0.5 - sweep) / (40 * u)) ** 2) * st["cw_m"]
    cw[:h, :w, :3] = np.clip(cw[:h, :w, :3] + glint[..., None] * 160, 0, 255)
    if o.get("tint"): cw[..., :3] *= np.array(hexcol(o["tint"], (255, 255, 255)), np.float32) / 255
    p = ease_out_back(t / 0.35, 1.5); a = env(t, d, 0.02, 0.3)
    spr = rgba_transform(cw.astype(np.uint8), max(0.05, 0.7 + 0.3 * p))
    lay = blank(W, H); over_center(lay, spr, W / 2, f(o, "y", 0.2) * H)
    return _behind(img, lay[..., :3].astype(np.float32), lay[..., 3].astype(np.float32) / 255 * a, ctx)


# ---------------------------------------------------------------- 2 silk ribbon
@effect("silk-ribbon", "person", "A flowing silk ribbon waves across the frame behind you, twisting as it goes",
        "color (hex, default red), y (0-1, default 0.3), width (default 1)", 3.0)
def silk_ribbon(img, t, d, o, ctx):
    W, H, u = ctx["W"], ctx["H"], U(ctx)
    col = np.array(hexcol(o.get("color"), (200, 30, 50)), np.float32)
    base = f(o, "y", 0.3) * H; wid = 110 * u * f(o, "width", 1.0)
    grow = ease_out_cubic(t / 0.8); N = 140
    lay = np.zeros((H, W, 3), np.float32); al = np.zeros((H, W), np.float32)
    pts = []
    for i in range(N + 1):
        s = i / N; x = -0.1 * W + s * 1.2 * W
        y = base + math.sin(s * 5 + t * 2.2) * H * 0.07 + math.sin(s * 2.1 - t) * H * 0.05
        tw = math.cos(s * 7 - t * 3)                                        # twist: -1..1
        pts.append((x, y, tw))
    lim = int(N * grow)
    for i in range(lim):
        (x0, y0, t0), (x1, y1, t1) = pts[i], pts[i + 1]
        w0, w1 = wid * (0.15 + 0.85 * abs(t0)), wid * (0.15 + 0.85 * abs(t1))
        quad = np.array([(x0, y0 - w0 / 2), (x1, y1 - w1 / 2), (x1, y1 + w1 / 2), (x0, y0 + w0 / 2)], np.int32)
        light = 0.45 + 0.55 * (0.5 + 0.5 * t0) * (1 if t0 > 0 else 0.6)
        cv2.fillConvexPoly(lay, quad, tuple(float(v) for v in np.clip(col * light + 255 * 0.25 * max(0, t0) ** 6, 0, 255)), cv2.LINE_AA)
        cv2.fillConvexPoly(al, quad, 1.0, cv2.LINE_AA)
    al = cv2.GaussianBlur(al, (0, 0), 0.8) * env(t, d, 0.01, 0.4)
    return _behind(img, lay, al, ctx)


# ---------------------------------------------------------------- 3 app tiles
_GLYPHS = ["play", "camera", "chat", "note", "heart", "star", "spark", "mail"]


def _app_tile(kind, col, s):
    c = blank(s, s); im, dr = draw_on(c)
    dr.rounded_rectangle([0, 0, s - 1, s - 1], radius=int(s * 0.24), fill=col + (255,))
    w = (255, 255, 255, 255); m = s / 2; r = s * 0.24
    if kind == "play": dr.polygon([(m - r * 0.7, m - r), (m - r * 0.7, m + r), (m + r, m)], fill=w)
    elif kind == "camera":
        dr.rounded_rectangle([m - r * 1.3, m - r, m + r * 1.3, m + r], radius=int(r * 0.4), outline=w, width=max(2, s // 16))
        dr.ellipse([m - r * 0.5, m - r * 0.5, m + r * 0.5, m + r * 0.5], outline=w, width=max(2, s // 16))
    elif kind == "chat":
        dr.ellipse([m - r * 1.3, m - r, m + r * 1.3, m + r * 0.8], fill=w); dr.polygon([(m - r * 0.6, m + r * 0.5), (m - r, m + r * 1.3), (m, m + r * 0.6)], fill=w)
    elif kind == "note":
        dr.ellipse([m - r, m + r * 0.2, m - r * 0.1, m + r * 1.0], fill=w); dr.rectangle([m - r * 0.25, m - r * 1.1, m - r * 0.05, m + r * 0.6], fill=w)
        dr.polygon([(m - r * 0.05, m - r * 1.1), (m + r, m - r * 0.7), (m + r, m - r * 0.3), (m - r * 0.05, m - r * 0.7)], fill=w)
    elif kind == "heart":
        dr.ellipse([m - r * 1.1, m - r * 0.9, m, m + r * 0.2], fill=w); dr.ellipse([m, m - r * 0.9, m + r * 1.1, m + r * 0.2], fill=w)
        dr.polygon([(m - r * 1.05, m - r * 0.2), (m + r * 1.05, m - r * 0.2), (m, m + r * 1.2)], fill=w)
    elif kind == "star":
        dr.polygon([(m + math.cos(-math.pi / 2 + k * math.pi / 5) * (r * 1.2 if k % 2 == 0 else r * 0.5),
                     m + math.sin(-math.pi / 2 + k * math.pi / 5) * (r * 1.2 if k % 2 == 0 else r * 0.5)) for k in range(10)], fill=w)
    elif kind == "spark":
        for a in range(4):
            ang = a * math.pi / 4 * 2
            dr.polygon([(m + math.cos(ang) * r * 1.3, m + math.sin(ang) * r * 1.3), (m + math.cos(ang + 0.5) * r * 0.25, m + math.sin(ang + 0.5) * r * 0.25),
                        (m, m), (m + math.cos(ang - 0.5) * r * 0.25, m + math.sin(ang - 0.5) * r * 0.25)], fill=w)
    else:
        dr.rectangle([m - r * 1.2, m - r * 0.8, m + r * 1.2, m + r * 0.8], outline=w, width=max(2, s // 16))
        dr.line([(m - r * 1.2, m - r * 0.8), (m, m + r * 0.1), (m + r * 1.2, m - r * 0.8)], fill=w, width=max(2, s // 16))
    return np.array(im)


@effect("app-pop", "overlay", "App-style icon tiles pop in around your head one by one and float gently",
        "count (default 6), size (default 1)", 3.0)
def app_pop(img, t, d, o, ctx):
    W, H, u = ctx["W"], ctx["H"], U(ctx); st = ctx["state"]; n = int(f(o, "count", 6))
    if st.get("ap_key") != (n, o.get("size")):
        st["ap_key"] = (n, o.get("size"))
        pal = [(255, 59, 48), (225, 48, 108), (0, 122, 255), (52, 199, 89), (255, 149, 0), (88, 86, 214), BRAND["volt"], (20, 20, 24)]
        s = int(150 * u * f(o, "size", 1.0))
        st["ap"] = [_app_tile(_GLYPHS[i % len(_GLYPHS)], pal[i % len(pal)], s) for i in range(n)]
        cx, cy, fs = _head(ctx)
        st["ap_pos"] = [(cx + math.cos(a) * fs * 2.1, cy - fs * 0.2 + math.sin(a) * fs * 2.0)
                        for a in np.linspace(math.pi * 0.95, math.pi * 2.05, n)]
    out = img.copy(); a = env(t, d, 0.01, 0.3)
    for i, (tile, (x, y)) in enumerate(zip(st["ap"], st["ap_pos"])):
        q = ease_out_back(clamp((t - 0.12 * i) / 0.3), 2.2)
        if q <= 0: continue
        bob = math.sin(t * 2.5 + i) * 8 * u
        over_center(out, rgba_transform(tile, max(0.05, q), math.sin(t * 2 + i) * 6), clamp(x, 80 * u, W - 80 * u), y + bob, a)
    return out


# ---------------------------------------------------------------- 4 editor timeline
@effect("timeline-panel", "overlay", "A video-editor timeline panel above your head: clips on tracks, a playhead sweeping across",
        "y (0-1, default 0.1), text (title, default MY EDIT)", 3.0)
def timeline_panel(img, t, d, o, ctx):
    W, H, u = ctx["W"], ctx["H"], U(ctx); st = ctx["state"]
    cw, ch = int(W * 0.9), int(330 * u)
    if st.get("tp_key") != (W, o.get("text")):
        card = blank(cw, ch); im, dr = draw_on(card)
        dr.rounded_rectangle([0, 0, cw - 1, ch - 1], radius=int(24 * u), fill=(22, 22, 28, 238))
        dr.text((int(24 * u), int(18 * u)), o.get("text", "MY EDIT"), font=font("mono", int(26 * u)), fill=(200, 200, 210, 255))
        x0 = int(24 * u); x1 = cw - int(24 * u); ry = int(60 * u)
        for k in range(0, 21):
            x = x0 + (x1 - x0) * k / 20
            dr.line([(x, ry), (x, ry + (12 if k % 5 == 0 else 6) * u)], fill=(120, 120, 130, 255), width=1)
        rng = random.Random(2); cols = [(80, 150, 255), (255, 120, 80), BRAND["volt"], (120, 220, 140)]
        for tr in range(4):
            y = int(90 * u + tr * 54 * u); x = x0
            while x < x1 - 30 * u:
                w = rng.uniform(0.08, 0.25) * (x1 - x0); w = min(w, x1 - x)
                if tr == 3:  # audio waveform track
                    dr.rounded_rectangle([x, y, x + w - 6 * u, y + 42 * u], radius=int(8 * u), fill=(40, 70, 60, 255))
                    for k in range(int(w / (6 * u))):
                        hh = rng.uniform(4, 18) * u; xx = x + k * 6 * u + 3 * u
                        dr.line([(xx, y + 21 * u - hh), (xx, y + 21 * u + hh)], fill=(120, 220, 140, 255), width=max(1, int(2 * u)))
                else:
                    dr.rounded_rectangle([x, y, x + w - 6 * u, y + 42 * u], radius=int(8 * u), fill=cols[tr] + (255,))
                x += w + rng.uniform(0, 30) * u
        st["tp_key"] = (W, o.get("text")); st["tp"] = np.array(im); st["tp_x"] = (x0, x1)
    card = st["tp"].copy(); x0, x1 = st["tp_x"]
    px = int(x0 + (x1 - x0) * ((t / d * 1.1) % 1))
    cv2.line(card, (px, int(56 * u)), (px, ch - int(16 * u)), (255, 70, 70, 255), max(2, int(4 * u)), cv2.LINE_AA)
    cv2.circle(card, (px, int(56 * u)), int(9 * u), (255, 70, 70, 255), -1, cv2.LINE_AA)
    p = ease_out_back(t / 0.35, 1.3)
    return over_center(img.copy(), rgba_transform(card, max(0.05, p)), W / 2, f(o, "y", 0.1) * H + ch / 2, env(t, d, 0.05, 0.25))


# ---------------------------------------------------------------- 5 paper-craft world
def _paper_world(W, H, u):
    rng = np.random.default_rng(4)
    sky = np.zeros((H, W, 3), np.float32); yy = np.linspace(0, 1, H, dtype=np.float32)[:, None, None]
    sky[:] = np.array([200, 225, 240], np.float32) * (1 - yy * 0.25)
    grain = cv2.GaussianBlur(rng.normal(0, 1, (H // 2, W // 2)).astype(np.float32), (0, 0), 1.2)
    sky += cv2.resize(grain, (W, H))[..., None] * 6

    def cut(shape_mask, colr, sh=10):
        m = shape_mask.astype(np.float32)
        shadow = cv2.GaussianBlur(np.roll(np.roll(m, int(sh * u), 0), int(sh * u * 0.6), 1), (0, 0), 6 * u)[..., None]
        nonlocal sky
        sky = sky * (1 - 0.25 * shadow)
        tex = np.array(colr, np.float32) + cv2.resize(rng.normal(0, 5, (H // 4, W // 4)).astype(np.float32), (W, H))[..., None]
        sky = sky * (1 - m[..., None]) + tex * m[..., None]

    sun = np.zeros((H, W), np.uint8); cv2.circle(sun, (int(W * 0.2), int(H * 0.12)), int(70 * u), 1, -1); cut(sun, (250, 210, 70))
    for cx, cy, s in ((0.75, 0.1, 1.0), (0.3, 0.22, 0.8), (0.85, 0.3, 0.7)):
        cl = np.zeros((H, W), np.uint8)
        for dx, dy, r in ((-60, 10, 55), (0, -20, 75), (65, 5, 60), (-110, 30, 40), (115, 30, 42)):
            cv2.circle(cl, (int(cx * W + dx * u * s), int(cy * H + dy * u * s)), int(r * u * s), 1, -1)
        cv2.rectangle(cl, (int(cx * W - 150 * u * s), int(cy * H + 20 * u * s)), (int(cx * W + 157 * u * s), int(cy * H + 72 * u * s)), 1, -1)
        cut(cl, (250, 250, 248))
    for k, (base, amp, colr) in enumerate(((0.62, 0.06, (150, 190, 120)), (0.72, 0.05, (110, 160, 95)), (0.83, 0.04, (80, 130, 80)))):
        hill = np.zeros((H, W), np.uint8)
        pts = [(x, int(H * (base + amp * math.sin(x / W * 6.3 + k * 1.7)))) for x in range(0, W + 20, 20)]
        cv2.fillPoly(hill, [np.array(pts + [(W, H), (0, H)], np.int32)], 1); cut(hill, colr, 14)
    return np.clip(sky, 0, 255).astype(np.uint8)


@effect("paper-world", "person", "Your room becomes a cut-paper world (sun, clouds, hills) and you become a paper sticker in it",
        "outline (px at 1080, default 14)", 3.0)
def paper_world(img, t, d, o, ctx):
    W, H, u = ctx["W"], ctx["H"], U(ctx); st = ctx["state"]
    if st.get("pw_key") != W: st["pw"] = _paper_world(W, H, u); st["pw_key"] = W
    m = clean_matte(person(ctx), ctx); r = max(2, int(f(o, "outline", 14) * u))
    ol = cv2.dilate((m > 0.5).astype(np.uint8), cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * r + 1,) * 2)).astype(np.float32)
    ol = cv2.GaussianBlur(ol, (0, 0), 1.0 * u + 0.3)
    shadow = cv2.GaussianBlur(np.roll(np.roll(ol, int(12 * u), 0), int(8 * u), 1), (0, 0), 8 * u)[..., None]
    k = ease_out_cubic(t / 0.35) * (1 - ease_in_out((t - (d - 0.3)) / 0.3))
    scene = st["pw"].astype(np.float32) * (1 - 0.3 * shadow)
    scene = scene * (1 - ol[..., None]) + 250 * ol[..., None]
    scene = scene * (1 - m[..., None]) + img * m[..., None]
    return (img * (1 - k) + scene * k).astype(np.uint8)


# ---------------------------------------------------------------- 6 skyline
@effect("skyline", "person", "A glowing line-art city skyline draws itself in behind you while the room dims",
        "color (hex, default white), y (0-1 ground line, default 0.42)", 3.0)
def skyline(img, t, d, o, ctx):
    W, H, u = ctx["W"], ctx["H"], U(ctx); st = ctx["state"]
    ground = int(f(o, "y", 0.42) * H)
    if st.get("sk_key") != (W, ground):
        rng = random.Random(8); x = 0; segs = []
        while x < W:
            bw = int(rng.uniform(60, 140) * u); bh = int(rng.uniform(0.08, 0.3) * H)
            top = ground - bh
            segs += [((x, ground), (x, top)), ((x, top), (x + bw, top)), ((x + bw, top), (x + bw, ground))]
            if rng.random() < 0.3: segs.append(((x + bw // 2, top), (x + bw // 2, top - int(40 * u))))
            for wy in range(top + int(20 * u), ground - int(15 * u), int(34 * u)):
                for wx in range(x + int(14 * u), x + bw - int(20 * u), int(28 * u)):
                    if rng.random() < 0.35: segs.append(((wx, wy), (wx + int(10 * u), wy)))
            x += bw + int(rng.uniform(0, 12) * u)
        st["sk"] = segs; st["sk_key"] = (W, ground)
    segs = st["sk"]; p = ease_in_out(clamp(t / (d * 0.6))); n = int(len(segs) * p)
    col = hexcol(o.get("color"), (255, 255, 255))
    lay = np.zeros((H, W, 3), np.uint8)
    for a_, b_ in segs[:n]: cv2.line(lay, a_, b_, col, max(1, int(3 * u)), cv2.LINE_AA)
    cv2.line(lay, (0, ground), (int(W * p), ground), col, max(1, int(3 * u)), cv2.LINE_AA)
    glow = cv2.GaussianBlur(lay, (0, 0), 8 * u)
    k = env(t, d, 0.3, 0.3)
    room = (img.astype(np.float32) * (1 - 0.55 * k))
    bg = np.clip(room + (lay.astype(np.float32) + glow * 1.5) * k, 0, 255)
    m = person(ctx)[..., None]
    return (img * m + bg * (1 - m)).astype(np.uint8)


# ---------------------------------------------------------------- 7 notebook
@effect("notebook", "overlay", "A spiral notebook page slides in and your line writes itself in pen",
        "text (lines with |), title, side (left|right|center), y (0-1 top, default 0.04)", 3.5)
def notebook(img, t, d, o, ctx):
    W, H, u = ctx["W"], ctx["H"], U(ctx)
    lines = o.get("text", "1. hook in 2 sec|2. one idea|3. post daily").split("|"); title = o.get("title", "Notebook")
    cw = int(W * 0.56); lh = int(62 * u); ch = int(150 * u + lh * len(lines))
    card = blank(cw, ch); im, dr = draw_on(card)
    dr.rectangle([0, int(26 * u), cw - 1, ch - 1], fill=(253, 251, 244, 250))
    for y in range(int(120 * u), ch, lh): dr.line([(0, y), (cw, y)], fill=(170, 200, 235, 255), width=max(1, int(2 * u)))
    dr.line([(int(70 * u), int(26 * u)), (int(70 * u), ch)], fill=(235, 120, 120, 255), width=max(1, int(3 * u)))
    for x in range(int(40 * u), cw - int(20 * u), int(48 * u)):
        dr.ellipse([x, int(8 * u), x + int(18 * u), int(44 * u)], outline=(120, 120, 130, 255), width=max(2, int(4 * u)))
    sf = font("serif", int(52 * u))
    dr.text((int(90 * u), int(56 * u)), title, font=sf, fill=BRAND["blue"] + (255,))
    total = sum(len(l) for l in lines); n = int(total * clamp((t - 0.4) / max(0.5, total * 0.045)))
    hf = font("serif", int(44 * u))
    for i, l in enumerate(lines):
        seg = l[:max(0, n)]; n -= len(l)
        dr.text((int(90 * u), int(120 * u + i * lh + lh * 0.1)), seg, font=hf, fill=(30, 30, 60, 255))
    side = o.get("side", "right")
    cx = {"left": cw / 2 + 24 * u, "center": W / 2}.get(side, W - cw / 2 - 24 * u)
    p = ease_out_cubic(t / 0.4); a = env(t, d, 0.05, 0.25)
    rot = rgba_transform(np.array(im), 1.0, 3 * (1 - p) + (-2 if side == "right" else 2))
    return over_center(img.copy(), rot, cx, f(o, "y", 0.04) * H + ch / 2 - (1 - p) * 200 * u, a)


# ---------------------------------------------------------------- 8 word tunnel
@effect("word-tunnel", "person", "Words fly out of the distance behind your head toward the camera",
        "text (words with |), color (hex, default white)", 3.0)
def word_tunnel(img, t, d, o, ctx):
    W, H, u = ctx["W"], ctx["H"], U(ctx)
    words = o.get("text", "IDEA|SCRIPT|SHOOT|EDIT|POST|REPEAT").split("|"); col = hexcol(o.get("color"), (255, 255, 255))
    cx, cy, _ = _head(ctx); k = env(t, d, 0.2, 0.3)
    room = (img.astype(np.float32) * (1 - 0.7 * k)).astype(np.uint8)
    lay = blank(W, H); per = 0.35; rng = random.Random(6)
    angles = [rng.uniform(0, 2 * math.pi) for _ in range(40)]
    for i in range(40):
        life = (t - i * per * 0.5) / 1.6
        if not 0 < life < 1: continue
        z = life ** 2; s = 0.15 + 2.2 * z
        x = cx + math.cos(angles[i]) * W * 0.55 * z; y = cy + abs(math.sin(angles[i])) * H * 0.35 * z * (1 if i % 2 else -0.4)
        word = words[i % len(words)]
        tx = text_rgba(word, "display", int(110 * u), col, stroke=int(4 * u), stroke_color=(0, 0, 0))
        over_center(lay, rgba_transform(tx, s), x, y, min(1.0, min(1.0, life * 5), (1 - life) * 3))
    out = over(room, lay, 0, 0, k)
    m = person(ctx)[..., None]
    return (img * m + out * (1 - m)).astype(np.uint8)


# ---------------------------------------------------------------- 9 room swap
@effect("room-swap", "person", "Swap your room for another scene (an image you give, or a soft studio backdrop) with a wipe",
        "image (file path), color (backdrop hex if no image), blur (default 0)", 3.0)
def room_swap(img, t, d, o, ctx):
    W, H, u = ctx["W"], ctx["H"], U(ctx); st = ctx["state"]
    if st.get("rs_key") != (W, o.get("image"), o.get("color"), o.get("blur")):
        bg = None; p = o.get("image")
        if p and os.path.exists(p):
            im_ = cv2.imread(p)
            if im_ is not None:
                im_ = cv2.cvtColor(im_, cv2.COLOR_BGR2RGB); ih, iw = im_.shape[:2]; s = max(W / iw, H / ih)
                im_ = cv2.resize(im_, (int(iw * s) + 1, int(ih * s) + 1)); y0, x0 = (im_.shape[0] - H) // 2, (im_.shape[1] - W) // 2
                bg = im_[y0:y0 + H, x0:x0 + W].astype(np.float32)
        if bg is None:
            c = np.array(hexcol(o.get("color"), (40, 44, 60)), np.float32)
            yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
            r = np.sqrt(((xx - W * 0.5) / W) ** 2 + ((yy - H * 0.35) / H) ** 2)
            bg = c * (1.6 - 1.4 * np.clip(r, 0, 1))[..., None]
        if f(o, "blur", 0) > 0: bg = cv2.GaussianBlur(bg, (0, 0), f(o, "blur", 0) * u)
        st["rs"] = np.clip(bg, 0, 255); st["rs_key"] = (W, o.get("image"), o.get("color"), o.get("blur"))
    m = clean_matte(person(ctx), ctx)[..., None]
    k = ease_in_out(t / 0.5) * (1 - ease_in_out((t - (d - 0.4)) / 0.4))
    wipe = np.zeros((H, W, 1), np.float32); wipe[:, :int(W * k)] = 1
    bgm = (1 - m) * wipe
    return (img * (1 - bgm) + st["rs"] * bgm).astype(np.uint8)


# ---------------------------------------------------------------- 10 page fly
def _web_page(w, h, rng):
    c = blank(w, h); im, dr = draw_on(c)
    bgc = rng.choice([(250, 250, 250), (20, 20, 24), (255, 245, 230), (235, 240, 255)])
    ink = (20, 20, 24) if sum(bgc) > 400 else (240, 240, 245)
    acc = rng.choice([BRAND["volt"], BRAND["blue"], BRAND["red"], (40, 200, 120), (225, 48, 108)])
    dr.rounded_rectangle([0, 0, w - 1, h - 1], radius=int(w * 0.03), fill=bgc + (255,))
    dr.rectangle([0, 0, w, int(h * 0.08)], fill=acc + (255,))
    dr.rectangle([int(w * 0.07), int(h * 0.16), int(w * 0.75), int(h * 0.24)], fill=ink + (255,))
    dr.rectangle([int(w * 0.07), int(h * 0.3), int(w * 0.55), int(h * 0.34)], fill=ink + (140,))
    for i in range(3):
        x = int(w * (0.07 + i * 0.31))
        dr.rounded_rectangle([x, int(h * 0.45), x + int(w * 0.26), int(h * 0.8)], radius=int(w * 0.02), fill=acc + (200,))
    return np.array(im)


@effect("page-fly", "person", "Website pages lie on a 3D floor and stream toward the camera behind you",
        "images (folder of screenshots, optional), speed (default 1)", 3.0)
def page_fly(img, t, d, o, ctx):
    W, H, u = ctx["W"], ctx["H"], U(ctx); st = ctx["state"]
    if st.get("pf_key") != (W, o.get("images")):
        rng = random.Random(3); pw, ph = 420, 300; cols, rows = 3, 8
        tex = np.zeros((rows * (ph + 30), cols * (pw + 30), 4), np.uint8)
        pages = _cards(o, ctx, cols * rows, pw, ph) if o.get("images") else [_web_page(pw, ph, rng) for _ in range(cols * rows)]
        for i, pg in enumerate(pages):
            r, c = divmod(i, cols); over(tex, pg, 15 + c * (pw + 30), 15 + r * (ph + 30))
        st["pf"] = np.concatenate([tex, tex], 0); st["pf_key"] = (W, o.get("images")); st["pf_h"] = tex.shape[0]
    tex = st["pf"]; th = st["pf_h"]; tw = tex.shape[1]
    off = int((t * 260 * f(o, "speed", 1.0)) % th)
    win = tex[th - off: 2 * th - off][:int(th * 0.6)] if off else tex[:int(th * 0.6)]
    hh = win.shape[0]
    src = np.float32([[0, 0], [tw, 0], [tw, hh], [0, hh]])
    dst = np.float32([[W * 0.3, H * 0.16], [W * 0.7, H * 0.16], [W * 1.45, H * 1.02], [-W * 0.45, H * 1.02]])
    warped = cv2.warpPerspective(win, cv2.getPerspectiveTransform(src, dst), (W, H))
    fade = np.clip((np.arange(H, dtype=np.float32) - H * 0.16) / (H * 0.2), 0, 1)[:, None]
    a = warped[..., 3].astype(np.float32) / 255 * fade * env(t, d, 0.3, 0.3)
    room = img.astype(np.float32) * (1 - 0.6 * env(t, d, 0.3, 0.3))
    out = room * (1 - a[..., None]) + warped[..., :3] * a[..., None]
    m = person(ctx)[..., None]
    return (img * m + out * (1 - m)).astype(np.uint8)


# ---------------------------------------------------------------- 11 globe
@effect("globe", "person", "A dotted globe spins behind you and a glowing flight path arcs across it",
        "color (dots hex, default light blue), y (0-1 centre, default 0.32)", 3.5)
def globe(img, t, d, o, ctx):
    W, H, u = ctx["W"], ctx["H"], U(ctx); st = ctx["state"]
    if "gl" not in st:
        n = 1800; i = np.arange(n) + 0.5; phi = np.arccos(1 - 2 * i / n); th = math.pi * (1 + 5 ** 0.5) * i
        st["gl"] = np.stack([np.sin(phi) * np.cos(th), np.cos(phi), np.sin(phi) * np.sin(th)], 1).astype(np.float32)
    P = st["gl"]; R = W * 0.46; cx, cy = W / 2, f(o, "y", 0.32) * H
    ang = t * 0.5; ca, sa = math.cos(ang), math.sin(ang)
    x = P[:, 0] * ca + P[:, 2] * sa; z = -P[:, 0] * sa + P[:, 2] * ca; y = P[:, 1]
    k = env(t, d, 0.3, 0.3)
    lay = np.zeros((H, W, 3), np.float32); col = np.array(hexcol(o.get("color"), (150, 200, 255)), np.float32)
    for xi, yi, zi in zip(x, y, z):
        if zi < -0.1: continue
        b = 0.3 + 0.7 * max(0.0, zi)
        cv2.circle(lay, (int(cx + xi * R), int(cy - yi * R)), max(1, int(3 * u)), tuple(float(v) for v in col * b), -1, cv2.LINE_AA)
    p = clamp(t / (d * 0.7)); pts = []
    for s in np.linspace(0, p, 40):
        lon = -0.6 + 1.6 * s; lat = 0.3 + 0.25 * math.sin(s * math.pi)
        X = math.cos(lat) * math.sin(lon); Y = math.sin(lat); Z = math.cos(lat) * math.cos(lon)
        X2 = X * ca + Z * sa; Z2 = -X * sa + Z * ca; lift = 1 + 0.12 * math.sin(s * math.pi)
        if Z2 > -0.05: pts.append((int(cx + X2 * R * lift), int(cy - Y * R * lift)))
    if len(pts) > 1:
        cv2.polylines(lay, [np.array(pts, np.int32)], False, (255, 210, 60), max(2, int(5 * u)), cv2.LINE_AA)
        cv2.circle(lay, pts[-1], int(10 * u), (255, 255, 255), -1, cv2.LINE_AA)
    glow = cv2.GaussianBlur(lay, (0, 0), 6 * u)
    room = img.astype(np.float32) * (1 - 0.6 * k) * np.array([0.85, 0.85, 1.0], np.float32)
    bg = np.clip(room + (lay + glow) * k, 0, 255)
    m = person(ctx)[..., None]
    return (img * m + bg * (1 - m)).astype(np.uint8)


# ---------------------------------------------------------------- 12 ray burst
@effect("ray-burst", "person", "The room goes dark, golden rays burst from behind your head, a gold word shines above with sparkles",
        "text (default 42), color (hex, default gold)", 3.0)
def ray_burst(img, t, d, o, ctx):
    W, H, u = ctx["W"], ctx["H"], U(ctx); st = ctx["state"]
    gold = np.array(hexcol(o.get("color"), (255, 196, 80)), np.float32)
    cx, cy, fs = _head(ctx); k = env(t, d, 0.25, 0.3)
    if st.get("rb_key") != W:
        yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
        st["rb_ang"] = np.arctan2(yy - cy, xx - cx); st["rb_r"] = np.sqrt((xx - cx) ** 2 + (yy - cy) ** 2); st["rb_key"] = W
    ang, r = st["rb_ang"], st["rb_r"]
    rays = np.clip(np.cos(ang * 14 + t * 0.6) * 0.5 + 0.5, 0, 1) ** 3 * np.exp(-r / (W * 0.7)) * ease_out_cubic(t / 0.5)
    core = np.exp(-(r / (fs * 1.6)) ** 2)
    light = (rays * 0.9 + core * 0.8)[..., None] * gold
    room = img.astype(np.float32) * (1 - 0.7 * k)
    bg = np.clip(room + light * k, 0, 255)
    word = o.get("text", "42")
    tx = text_rgba(word, "serif", fit_size(word, "serif", int(W * 0.8), int(260 * u)), tuple(int(v) for v in gold))
    lay = blank(W, H); over_center(lay, rgba_transform(tx, 0.8 + 0.2 * ease_out_back(t / 0.4, 1.5)), cx, cy - fs * 1.6)
    bg = over(bg.astype(np.uint8), lay, 0, 0, k).astype(np.float32)
    rng = random.Random(12); spk = blank(W, H); im, dr = draw_on(spk)
    for i in range(30):
        x = rng.uniform(0.05, 0.95) * W; y = rng.uniform(0.02, 0.5) * H; ph = rng.uniform(0, 6)
        s = (0.5 + 0.5 * math.sin(t * 6 + ph)) * 16 * u
        dr.polygon([(x, y - s), (x + s * 0.25, y), (x, y + s), (x - s * 0.25, y)], fill=(255, 240, 200, 255))
        dr.polygon([(x - s, y), (x, y + s * 0.25), (x + s, y), (x, y - s * 0.25)], fill=(255, 240, 200, 255))
    bg = over(bg.astype(np.uint8), np.array(im), 0, 0, k).astype(np.float32)
    m = person(ctx)[..., None]
    lit = np.clip(img * (1 + 0.1 * k), 0, 255)
    return (lit * m + bg * (1 - m)).astype(np.uint8)


# ---------------------------------------------------------------- 13 toggles
@effect("toggles", "overlay", "An iPhone-style settings card flips its switches on, one row at a time",
        "text (rows with |), ticks (effect seconds with |), y (0-1 top, default 0.05), color (on hex, default green)", 3.0)
def toggles(img, t, d, o, ctx):
    W, H, u = ctx["W"], ctx["H"], U(ctx)
    rows = o.get("text", "One clip|Type /effects|Zero editing apps").split("|")
    ticks = [float(x) for x in o.get("ticks", "").split("|") if x] or [0.6 + i * 0.5 for i in range(len(rows))]
    on_col = hexcol(o.get("color"), (52, 199, 89))
    cw = int(W * 0.66); rh = int(92 * u); ch = int(rh * len(rows) + 20 * u)
    card = blank(cw, ch); im, dr = draw_on(card)
    dr.rounded_rectangle([0, 0, cw - 1, ch - 1], radius=int(30 * u), fill=(255, 255, 255, 245))
    bf = font("bold", fit_size(max(rows, key=len), "bold", int(cw * 0.6), int(40 * u)))
    for i, r in enumerate(rows):
        y = int(10 * u + i * rh)
        if i: dr.line([(int(30 * u), y), (cw - int(30 * u), y)], fill=(225, 225, 230, 255), width=max(1, int(2 * u)))
        dr.text((int(34 * u), y + rh / 2), r, font=bf, fill=(20, 20, 24, 255), anchor="lm")
        q = ease_in_out(clamp((t - ticks[min(i, len(ticks) - 1)]) / 0.22))
        sw, sh = int(110 * u), int(64 * u); sx = cw - int(34 * u) - sw; sy = int(y + rh / 2 - sh / 2)
        bgc = tuple(int(a + (b - a) * q) for a, b in zip((225, 225, 230), on_col))
        dr.rounded_rectangle([sx, sy, sx + sw, sy + sh], radius=sh // 2, fill=bgc + (255,))
        kx = sx + 4 * u + (sw - sh) * q
        dr.ellipse([kx, sy + 4 * u, kx + sh - 8 * u, sy + sh - 4 * u], fill=(255, 255, 255, 255), outline=(210, 210, 215, 255))
    p = ease_out_back(t / 0.35, 1.3)
    return over_center(img.copy(), rgba_transform(np.array(im), max(0.05, p)), W / 2, f(o, "y", 0.05) * H + ch / 2, env(t, d, 0.05, 0.25))


# ---------------------------------------------------------------- 14 LED board
_DOTS = {  # 5x7 dot font, one 5-bit row per entry
    "A": "0e 11 11 1f 11 11 11", "B": "1e 11 11 1e 11 11 1e", "C": "0e 11 10 10 10 11 0e", "D": "1e 11 11 11 11 11 1e",
    "E": "1f 10 10 1e 10 10 1f", "F": "1f 10 10 1e 10 10 10", "G": "0e 11 10 17 11 11 0f", "H": "11 11 11 1f 11 11 11",
    "I": "0e 04 04 04 04 04 0e", "J": "07 02 02 02 02 12 0c", "K": "11 12 14 18 14 12 11", "L": "10 10 10 10 10 10 1f",
    "M": "11 1b 15 15 11 11 11", "N": "11 19 15 13 11 11 11", "O": "0e 11 11 11 11 11 0e", "P": "1e 11 11 1e 10 10 10",
    "Q": "0e 11 11 11 15 12 0d", "R": "1e 11 11 1e 14 12 11", "S": "0f 10 10 0e 01 01 1e", "T": "1f 04 04 04 04 04 04",
    "U": "11 11 11 11 11 11 0e", "V": "11 11 11 11 11 0a 04", "W": "11 11 11 15 15 15 0a", "X": "11 11 0a 04 0a 11 11",
    "Y": "11 11 0a 04 04 04 04", "Z": "1f 01 02 04 08 10 1f", "0": "0e 11 13 15 19 11 0e", "1": "04 0c 04 04 04 04 0e",
    "2": "0e 11 01 02 04 08 1f", "3": "1f 02 04 02 01 11 0e", "4": "02 06 0a 12 1f 02 02", "5": "1f 10 1e 01 01 11 0e",
    "6": "06 08 10 1e 11 11 0e", "7": "1f 01 02 04 08 08 08", "8": "0e 11 11 0e 11 11 0e", "9": "0e 11 11 0f 01 02 0c",
    "!": "04 04 04 04 04 00 04", "?": "0e 11 01 02 04 00 04", ".": "00 00 00 00 00 00 04", "-": "00 00 00 1f 00 00 00",
    " ": "00 00 00 00 00 00 00", "%": "18 19 02 04 08 13 03", "+": "00 04 04 1f 04 04 00", "/": "01 01 02 04 08 10 10"}


def _dot_grid(lines):
    cols = max(len(l) for l in lines) * 6 + 1; grid = np.zeros((len(lines) * 9 + 1, cols), bool)
    for i, l in enumerate(lines):
        x0 = (cols - len(l) * 6) // 2 + 1
        for j, ch in enumerate(l):
            for r, hx in enumerate(_DOTS.get(ch, _DOTS["?"]).split()):
                v = int(hx, 16)
                for b in range(5): grid[1 + i * 9 + r, x0 + j * 6 + b] = bool(v >> (4 - b) & 1)
    return grid


@effect("led-board", "person", "The lights drop and an LED dot-matrix sign types itself out behind you",
        "text (lines with |, default NO|EDITOR), color (hex, default amber), y (0-1, default 0.16)", 3.0)
def led_board(img, t, d, o, ctx):
    W, H, u = ctx["W"], ctx["H"], U(ctx); st = ctx["state"]
    lines = o.get("text", "NO|EDITOR").upper().split("|"); col = hexcol(o.get("color"), (255, 186, 60))
    key = (tuple(lines), W)
    if st.get("led_key") != key:
        grid = _dot_grid(lines); rowsn, cols = grid.shape
        cell = min(W * 0.92 / cols, H * 0.3 / rowsn)
        st["led"] = (grid, cell); st["led_key"] = key
    grid, cell = st["led"]; rowsn, cols = grid.shape
    p = clamp((t - 0.2) / (d * 0.5)); shown = int(cols * p)
    k = env(t, d, 0.25, 0.3)
    lay = np.zeros((H, W, 3), np.float32)
    x0 = W / 2 - cols * cell / 2; y0 = f(o, "y", 0.16) * H - rowsn * cell / 2
    r = max(1, int(cell * 0.38))
    for yy in range(rowsn):
        for xx in range(cols):
            on = grid[yy, xx] and xx < shown
            c = col if on else (40, 28, 12)
            cv2.circle(lay, (int(x0 + xx * cell + cell / 2), int(y0 + yy * cell + cell / 2)), r, c, -1, cv2.LINE_AA)
    glow = cv2.GaussianBlur(lay, (0, 0), cell * 0.9)
    room = img.astype(np.float32) * (1 - 0.65 * k)
    bg = np.clip(room + (lay + glow * 1.4) * k, 0, 255)
    m = person(ctx)[..., None]
    return (img * m + bg * (1 - m)).astype(np.uint8)


# ---------------------------------------------------------------- 15 newspaper match cut
_FILLER = ("the creator economy shipped another update while every editor waited for the render and the "
           "studio kept building tools people actually use each day without any template or timeline at all "
           "because ideas move faster than apps and the best reel is the one you post today not tomorrow").split()


@effect("news-match", "person", "Newspaper pages cut fast behind you while one word stays locked in a red box",
        "text (the word, default BUILD), color (box hex, default red), y (0-1, default 0.18)", 2.5)
def news_match(img, t, d, o, ctx):
    W, H, u = ctx["W"], ctx["H"], U(ctx); st = ctx["state"]
    word = o.get("text", "BUILD"); col = hexcol(o.get("color"), (220, 30, 40))
    if st.get("nm_key") != (word, W):
        pages = []
        for seed in range(4):
            rng = random.Random(seed); pg = np.empty((H, W, 3), np.uint8); pg[:] = (238, 234, 224) if seed % 2 else (245, 243, 238)
            im, dr = draw_on(np.dstack([pg, np.full((H, W), 255, np.uint8)]))
            fsz = int(rng.choice([46, 54, 62]) * u); fn = font("serif", fsz); y = -rng.randint(0, 40)
            while y < H:
                x = -rng.randint(0, 200)
                while x < W:
                    w_ = rng.choice(_FILLER); dr.text((x, y), w_, font=fn, fill=(40, 40, 44, 255)); x += fn.getlength(w_ + " ")
                y += int(fsz * 1.25)
            pages.append(np.array(im)[..., :3])
        bf = font("display", int(110 * u)); bw = int(bf.getlength(word) + 50 * u); bh = int(150 * u)
        box = blank(bw, bh); im, dr = draw_on(box)
        dr.rectangle([0, 0, bw, bh], fill=col + (255,)); dr.text((bw / 2, bh / 2), word, font=bf, fill=(255, 255, 255, 255), anchor="mm")
        st["nm"] = (pages, np.array(im)); st["nm_key"] = (word, W)
    pages, box = st["nm"]
    page = pages[int(t / 0.22) % len(pages)].copy()
    over_center(page, box, W / 2, f(o, "y", 0.18) * H)
    k = ease_out_cubic(t / 0.15) * (1 - ease_in_out((t - (d - 0.2)) / 0.2))
    m = person(ctx)[..., None]; bgm = (1 - m) * k
    return (img * (1 - bgm) + page * bgm).astype(np.uint8)


# ---------------------------------------------------------------- 16 bento tiles
def _frost(out, x0, y0, w, h, r, u, a):
    H, W = out.shape[:2]
    xa, ya, xb, yb = max(0, x0), max(0, y0), min(W, x0 + w), min(H, y0 + h)
    if xa >= xb or ya >= yb: return
    reg = out[ya:yb, xa:xb]
    fr = cv2.GaussianBlur(reg, (0, 0), 20 * u).astype(np.float32) * 0.35 + 255 * 0.65
    mk = blank(xb - xa, yb - ya); im, dr = draw_on(mk)
    dr.rounded_rectangle([0, 0, mk.shape[1] - 1, mk.shape[0] - 1], radius=r, fill=(255, 255, 255, 255))
    m = np.array(im)[..., 3:4].astype(np.float32) / 255 * a
    out[ya:yb, xa:xb] = (reg * (1 - m) + fr * m).astype(np.uint8)


@effect("bento", "overlay", "Frosted glass bento tiles land under your chin: a donut chart, a big KPI and a mini bar chart",
        "donut (e.g. 29%::Retention), kpi (e.g. 672K::Views), bars (e.g. 197|140|124::Top reels), y (0-1, default 0.7)", 3.0)
def bento(img, t, d, o, ctx):
    W, H, u = ctx["W"], ctx["H"], U(ctx)
    dv, dl = (o.get("donut", "29%::Retention").split("::") + [""])[:2]
    kv, kl = (o.get("kpi", "672K::Views").split("::") + [""])[:2]
    bv, bl = (o.get("bars", "197|140|124::Top reels").split("::") + [""])[:2]
    a = env(t, d, 0.15, 0.3); out = img.copy(); y0 = int(f(o, "y", 0.7) * H - 160 * u)
    gap = int(18 * u); tw = int((W * 0.9 - 2 * gap) / 3); th = int(320 * u); x0 = int(W * 0.05)
    for i in range(3):
        q = ease_out_back(clamp((t - i * 0.12) / 0.35), 1.4)
        if q <= 0: continue
        x = x0 + i * (tw + gap); yy = int(y0 + (1 - q) * 120 * u)
        _frost(out, x, yy, tw, th, int(32 * u), u, a * clamp(q))
        lay = blank(tw, th); im, dr = draw_on(lay)
        dr.rounded_rectangle([0, 0, tw - 1, th - 1], radius=int(32 * u), outline=(255, 255, 255, 220), width=max(1, int(3 * u)))
        p = ease_in_out(clamp((t - 0.4 - i * 0.12) / 0.8))
        if i == 0:
            try: frac = float(dv.strip().rstrip("%")) / 100
            except ValueError: frac = 0.3
            r = int(tw * 0.32); c = (tw / 2, th * 0.45)
            dr.ellipse([c[0] - r, c[1] - r, c[0] + r, c[1] + r], outline=(210, 210, 215, 255), width=int(24 * u))
            dr.arc([c[0] - r, c[1] - r, c[0] + r, c[1] + r], -90, -90 + 360 * frac * p, fill=BRAND["blue"] + (255,), width=int(24 * u))
            dr.text(c, dv, font=font("display", int(46 * u)), fill=(20, 20, 24, 255), anchor="mm")
            lab = dl
        elif i == 1:
            dr.text((tw / 2, th * 0.45), kv, font=font("display", fit_size(kv, "display", int(tw * 0.85), int(110 * u))), fill=(20, 20, 24, 255), anchor="mm")
            lab = kl
        else:
            vals = [float(v) for v in bv.split("|") if v.strip()] or [1.0]; mx = max(vals)
            bw = tw * 0.6 / len(vals)
            for j, v in enumerate(vals):
                hh = (th * 0.5) * v / mx * p; bx = tw * 0.2 + j * bw
                dr.rounded_rectangle([bx + bw * 0.15, th * 0.72 - hh, bx + bw * 0.85, th * 0.72], radius=int(8 * u),
                                     fill=(BRAND["volt"] if j == 0 else (120, 120, 135)) + (255,))
            lab = bl
        dr.text((tw / 2, th - 40 * u), lab, font=font("bold", int(38 * u)), fill=(20, 20, 24, 255), anchor="mm")
        out = over(out, np.array(im), x, yy, a)
    return out


# ---------------------------------------------------------------- 17 step dots
@effect("step-dots", "overlay", "A step tracker at the top: numbered dots joined by a line, the current step lights up",
        "step (current, default 2), total (default 4), text (label, e.g. STEP 02), y (0-1, default 0.05)", 3.0)
def step_dots(img, t, d, o, ctx):
    W, H, u = ctx["W"], ctx["H"], U(ctx)
    n = int(f(o, "total", 4)); cur = int(f(o, "step", 2))
    cw = int(W * 0.9); ch = int(230 * u); card = blank(cw, ch); im, dr = draw_on(card)
    xs = [cw * (0.1 + 0.8 * i / max(1, n - 1)) for i in range(n)]; y = ch * 0.38
    dr.line([(xs[0], y), (xs[-1], y)], fill=(255, 255, 255, 140), width=max(2, int(8 * u)))
    p = ease_in_out(clamp((t - 0.2) / 0.5))
    reach = xs[max(0, cur - 2)] + (xs[cur - 1] - xs[max(0, cur - 2)]) * p
    dr.line([(xs[0], y), (reach, y)], fill=BRAND["volt"] + (255,), width=max(2, int(11 * u)))
    for i, x in enumerate(xs):
        active = i + 1 < cur or (i + 1 == cur and p > 0.95); r = int((52 if i + 1 == cur else 40) * u)
        dr.ellipse([x - r, y - r, x + r, y + r], fill=(BRAND["volt"] if active else (40, 40, 46)) + (255,), outline=(255, 255, 255, 255), width=max(1, int(3 * u)))
        dr.text((x, y), str(i + 1), font=font("display", int(46 * u)), fill=(BRAND["ink"] if active else (255, 255, 255)) + (255,), anchor="mm")
    dr.text((cw / 2, ch * 0.85), o.get("text", f"STEP {cur:02d}"), font=font("display", int(54 * u)), fill=(255, 255, 255, 255), anchor="mm",
            stroke_width=int(5 * u), stroke_fill=(0, 0, 0, 255))
    return over_center(img.copy(), np.array(im), W / 2, f(o, "y", 0.05) * H + ch / 2, env(t, d, 0.15, 0.25))


# ---------------------------------------------------------------- 18 colour frame
@effect("pop-frame", "camera", "Your shot shrinks into a framed window on a bright colour with twinkling stars, a label above and below",
        "color (hex, default magenta), text (above), sub (below), scale (default 0.62)", 3.0)
def pop_frame(img, t, d, o, ctx):
    W, H, u = ctx["W"], ctx["H"], U(ctx)
    k = ease_out_cubic(t / 0.35) * (1 - ease_in_out((t - (d - 0.3)) / 0.3))
    if k < 0.01: return img
    col = hexcol(o.get("color"), (225, 20, 150)); s = 1 - (1 - f(o, "scale", 0.62)) * k
    bg = np.empty_like(img); bg[:] = col
    rng = random.Random(9); stars = blank(W, H); im, dr = draw_on(stars)
    for i in range(8):
        x = rng.uniform(0.05, 0.95) * W; y = rng.uniform(0.05, 0.95) * H; R = (30 + 30 * (0.5 + 0.5 * math.sin(t * 4 + i))) * u
        dr.polygon([(x + math.cos(-math.pi / 2 + j * math.pi / 4) * (R if j % 2 == 0 else R * 0.35),
                     y + math.sin(-math.pi / 2 + j * math.pi / 4) * (R if j % 2 == 0 else R * 0.35)) for j in range(8)], fill=(255, 210, 235, 255))
    bg = over(bg, np.array(im), 0, 0, k)
    cw, chh = int(W * s), int(H * s); small = cv2.resize(img, (cw, chh), interpolation=cv2.INTER_AREA)
    b = int(8 * u); frame = np.full((chh + 2 * b, cw + 2 * b, 3), 255, np.uint8); frame[b:-b, b:-b] = small
    y0 = int(H / 2 - frame.shape[0] / 2); x0 = int(W / 2 - frame.shape[1] / 2)
    bg[max(0, y0):y0 + frame.shape[0], max(0, x0):x0 + frame.shape[1]] = frame[max(0, -y0):H - y0, max(0, -x0):W - x0]
    if o.get("text"):
        tx = text_rgba(o["text"].upper(), "display", fit_size(o["text"].upper(), "display", int(W * 0.86), int(90 * u)), (255, 255, 255))
        over_center(bg, tx, W / 2, y0 - tx.shape[0] / 2 - 10 * u, k)
    if o.get("sub"):
        tx = text_rgba(o["sub"], "serif", fit_size(o["sub"], "serif", int(W * 0.86), int(70 * u)), (255, 255, 255))
        over_center(bg, tx, W / 2, y0 + frame.shape[0] + tx.shape[0] / 2 + 10 * u, k)
    return (img * (1 - k) + bg * k).astype(np.uint8)
