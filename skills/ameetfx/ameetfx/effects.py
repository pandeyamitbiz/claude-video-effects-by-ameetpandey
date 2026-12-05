"""ameetfx effects. Each effect: fn(img, t, d, opts, ctx) -> img
  img  : HxWx3 uint8 RGB frame (already changed by earlier effects)
  t, d : seconds since the effect started, and its total length
  opts : string options from the CLI (text=..., color=..., ...)
  ctx  : W, H, fps, src (untouched frame), time, state (per-render dict)
Original code for ameetbuilds. Sizes are written for 1080 wide and scaled by u = W/1080.
"""
from __future__ import annotations

import math
import random
from dataclasses import dataclass

import cv2
import numpy as np

from .core import (BRAND, blank, clamp, draw_on, ease_in_out, ease_out_back, ease_out_cubic,
                   ease_out_elastic, env, face_of, fit_size, font, matte_of, over, over_center,
                   rgba_transform, shift, text_rgba, zoom)


@dataclass
class Effect:
    name: str
    fn: object
    kind: str          # camera | look | overlay | transition | person
    summary: str
    options: str
    default_dur: float


REGISTRY: dict[str, Effect] = {}


def effect(name, kind, summary, options="", dur=2.0):
    def wrap(fn):
        REGISTRY[name] = Effect(name, fn, kind, summary, options, dur)
        return fn
    return wrap


def hexcol(v, default):
    if not v: return default
    v = v.lstrip("#")
    return tuple(int(v[i:i + 2], 16) for i in (0, 2, 4))


def U(ctx): return ctx["W"] / 1080.0


def f(o, k, d):
    try: return float(o.get(k, d))
    except (TypeError, ValueError): return d


# ================================================================ camera
@effect("snap-zoom", "camera", "Fast punch-in that overshoots and settles, with a motion-blur smear on the snap",
        "zoom (1.1-2, default 1.35), x, y (0-1 focus, default face or centre)", 1.2)
def snap_zoom(img, t, d, o, ctx):
    z = f(o, "zoom", 1.35); z = clamp(z, 1.0, 2.0)
    fc = face_of(ctx)
    cx = f(o, "x", fc[0] / ctx["W"] if fc else 0.5); cy = f(o, "y", fc[1] / ctx["H"] if fc else 0.45)
    p = ease_out_back(t / 0.22, 2.2) if t < 0.5 else 1.0
    out_p = ease_in_out((t - (d - 0.25)) / 0.25) if t > d - 0.25 else 0
    cur = 1 + (z - 1) * p * (1 - out_p)
    frame = zoom(img, cur, cx, cy)
    if t < 0.18:  # smear: blend a few zoom steps
        acc = frame.astype(np.float32)
        for k in (0.94, 0.88):
            acc += zoom(img, 1 + (cur - 1) * k, cx, cy)
        frame = (acc / 3).astype(np.uint8)
    return frame


@effect("slow-push", "camera", "Slow cinematic push-in, eased, never past 1.2x",
        "zoom (default 1.15), x, y", 3.0)
def slow_push(img, t, d, o, ctx):
    z = clamp(f(o, "zoom", 1.15), 1.0, 1.2)
    return zoom(img, 1 + (z - 1) * ease_in_out(t / d), f(o, "x", 0.5), f(o, "y", 0.42))


@effect("shake", "camera", "Hand-held impact shake that decays", "amount (px at 1080, default 22)", 0.6)
def shake(img, t, d, o, ctx):
    a = f(o, "amount", 22) * U(ctx) * (1 - t / d) ** 2
    return zoom(shift(img, a * math.sin(t * 73), a * math.cos(t * 59)), 1.04)


# ================================================================ looks
def _grade(img, look):
    x = img.astype(np.float32) / 255.0
    if look == "mono":
        g = x @ np.array([0.3, 0.59, 0.11], np.float32)
        g = np.clip((g - 0.5) * 1.25 + 0.5, 0, 1); x = np.repeat(g[..., None], 3, 2)
    elif look == "sunset":
        x = np.clip(x * [1.08, 0.98, 0.86] + [0.03, 0.0, -0.02], 0, 1); x = x ** 0.95
    elif look == "blueprint":
        g = (x @ np.array([0.3, 0.59, 0.11], np.float32))[..., None]
        dark = np.array([8, 30, 92], np.float32) / 255; light = np.array([200, 226, 255], np.float32) / 255
        x = dark + (light - dark) * np.clip((g - 0.1) * 1.3, 0, 1)
    else:  # ink: punchy contrast, deep blacks, a touch of teal in the shadows
        x = np.clip((x - 0.5) * 1.18 + 0.5, 0, 1)
        sh = (1 - x.mean(2, keepdims=True)) ** 2
        x = np.clip(x + sh * np.array([-0.03, 0.01, 0.04], np.float32), 0, 1)
    return (x * 255).astype(np.uint8)


@effect("grade", "look", "Colour look: ink (punchy), mono, sunset (warm), blueprint (blue duotone)",
        "look (ink|mono|sunset|blueprint), mix (0-1)", 3.0)
def grade(img, t, d, o, ctx):
    mix = f(o, "mix", 1.0) * env(t, d, 0.25, 0.25)
    g = _grade(img, o.get("look", "ink"))
    return cv2.addWeighted(img, 1 - mix, g, mix, 0)


@effect("film", "look", "Soft film finish: grain, vignette, gate weave, warm highlights",
        "grain (0-1, default 0.5)", 3.0)
def film(img, t, d, o, ctx):
    H, W = img.shape[:2]; st = ctx["state"]
    if "vig" not in st:
        yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
        r = np.sqrt(((xx - W / 2) / (W / 2)) ** 2 + ((yy - H / 2) / (H / 2)) ** 2)
        st["vig"] = np.clip(1.15 - 0.45 * r ** 2, 0.45, 1)[..., None]
    x = img.astype(np.float32) * st["vig"] * [1.03, 1.0, 0.95]
    rng = np.random.default_rng(int(ctx["time"] * 1000))
    gsz = (H // 2, W // 2)
    gr = cv2.resize(rng.normal(0, 1, gsz).astype(np.float32), (W, H))[..., None]
    x += gr * 14 * f(o, "grain", 0.5)
    out = np.clip(x, 0, 255).astype(np.uint8)
    return shift(out, 0, math.sin(ctx["time"] * 9) * 1.2 * U(ctx))


# ================================================================ overlays (no person needed)
@effect("hazard-tape", "overlay", "Yellow and black caution tape whips across with your line on it",
        "text, y (0-1, default 0.72), angle (default -6)", 2.2)
def hazard_tape(img, t, d, o, ctx):
    W, H, u = ctx["W"], ctx["H"], U(ctx)
    text = o.get("text", "UNDER CONSTRUCTION").upper()
    bw, bh = int(W * 1.5), int(150 * u)
    st = ctx["state"]
    key = ("tape", text, W)
    if st.get("tape_key") != key:
        band = blank(bw, bh); im, dr = draw_on(band)
        dr.rectangle([0, 0, bw, bh], fill=BRAND["volt"] + (255,))
        stripe = int(34 * u)
        for x in range(-bh, bw + bh, stripe * 2):
            for yy0, yy1 in ((0, int(22 * u)), (bh - int(22 * u), bh)):
                dr.polygon([(x, yy1), (x + stripe, yy1), (x + stripe + (yy1 - yy0), yy0), (x + (yy1 - yy0), yy0)],
                           fill=BRAND["ink"] + (255,))
        band = np.array(im)
        size = fit_size(text, "display", int(W * 0.86), int(92 * u))
        tx = text_rgba(text, "display", size, BRAND["ink"])
        over_center(band, tx, bw // 2, bh // 2)
        st["tape_key"] = key; st["tape"] = band
    band = st["tape"]
    p = ease_out_cubic(t / 0.35); q = ease_in_out((t - (d - 0.3)) / 0.3)
    ang = f(o, "angle", -6)
    rot = rgba_transform(band, 1.0, ang)
    cx = W / 2 + (1 - p) * -W * 1.3 + q * W * 1.3
    cy = f(o, "y", 0.72) * H
    out = img.copy()
    shadow = rot.copy(); shadow[..., :3] = 0
    over_center(out, shadow, cx + 10 * u, cy + 14 * u, 0.35)
    return over_center(out, rot, cx, cy)


@effect("shipped-stamp", "overlay", "A rubber stamp slams down (SHIPPED by default) with a little shake",
        "text, color (hex), angle (default -12), y (0-1, default 0.35)", 1.6)
def shipped_stamp(img, t, d, o, ctx):
    W, H, u = ctx["W"], ctx["H"], U(ctx)
    text = o.get("text", "SHIPPED").upper(); col = hexcol(o.get("color"), BRAND["red"])
    st = ctx["state"]
    if st.get("stamp_key") != (text, col, W):
        size = fit_size(text, "display", int(W * 0.62), int(170 * u))
        tx = text_rgba(text, "display", size, col)
        pw, ph = tx.shape[1] + int(70 * u), tx.shape[0] + int(40 * u)
        card = blank(pw, ph); im, dr = draw_on(card)
        b = int(12 * u)
        dr.rounded_rectangle([b // 2, b // 2, pw - b // 2, ph - b // 2], radius=int(24 * u), outline=col + (255,), width=b)
        card = np.array(im); over_center(card, tx, pw // 2, ph // 2)
        rng = np.random.default_rng(7)  # worn ink texture
        holes = (rng.random(card.shape[:2]) > 0.93).astype(np.float32)
        holes = cv2.GaussianBlur(holes, (0, 0), 1.6 * u + 0.1) > 0.25
        card[..., 3] = (card[..., 3] * np.where(holes, 0.35, 1.0)).astype(np.uint8)
        st["stamp_key"] = (text, col, W); st["stamp"] = card
    p = clamp(t / 0.16)
    s = 2.4 - 1.4 * ease_out_cubic(p)
    a = clamp(t / 0.08) * (1 - clamp((t - (d - 0.25)) / 0.25))
    rot = rgba_transform(st["stamp"], s, f(o, "angle", -12))
    out = shake(img, t - 0.16, 0.5, {"amount": 18}, ctx) if 0.16 <= t < 0.66 else img.copy()
    return over_center(out, rot, W / 2, f(o, "y", 0.35) * H, 0.92 * a)


@effect("terminal", "overlay", "A dark terminal card types your command, then prints a green done line",
        "text (the command), done (result line), y (0-1, default 0.7)", 3.0)
def terminal(img, t, d, o, ctx):
    W, H, u = ctx["W"], ctx["H"], U(ctx)
    cmd = o.get("text", "npm run build"); done = o.get("done", "> built in 1.2s")
    cw, chh = int(W * 0.84), int(260 * u)
    p = ease_out_back(t / 0.35, 1.2); a = env(t, d, 0.12, 0.25)
    card = blank(cw, chh); im, dr = draw_on(card)
    dr.rounded_rectangle([0, 0, cw - 1, chh - 1], radius=int(28 * u), fill=(18, 18, 22, 238), outline=(60, 60, 70, 255), width=max(1, int(2 * u)))
    for i, c in enumerate([(255, 95, 87), (255, 189, 46), (40, 200, 64)]):
        r = int(11 * u); x = int(36 * u + i * 32 * u); dr.ellipse([x - r, int(36 * u) - r, x + r, int(36 * u) + r], fill=c + (255,))
    dr.text((cw - int(36 * u), int(24 * u)), BRAND["handle"], font=font("mono", int(24 * u)), fill=(120, 120, 130, 255), anchor="ra")
    typing = clamp((t - 0.35) / max(0.3, len(cmd) * 0.045))
    shown = cmd[:int(len(cmd) * typing)]
    cursor = "▌" if (int(t * 3) % 2 == 0 or typing < 1) else " "
    mf = font("mono", int(44 * u))
    dr.text((int(36 * u), int(92 * u)), "$ ", font=mf, fill=BRAND["volt"] + (255,))
    dr.text((int(36 * u + mf.getlength("$ ")), int(92 * u)), shown + (cursor if typing < 1 or t < 0.35 + len(cmd) * 0.045 + 0.3 else ""), font=mf, fill=(235, 235, 240, 255))
    if t > 0.35 + len(cmd) * 0.045 + 0.35:
        dr.text((int(36 * u), int(170 * u)), done, font=mf, fill=(80, 220, 120, 255))
    card = rgba_transform(np.array(im), 0.85 + 0.15 * p)
    return over_center(img.copy(), card, W / 2, f(o, "y", 0.7) * H, a)


@effect("build-bar", "overlay", "A chunky progress bar fills to 100% while the label counts, then flips to DONE",
        "text (label, default BUILDING), y (0-1, default 0.8)", 2.5)
def build_bar(img, t, d, o, ctx):
    W, H, u = ctx["W"], ctx["H"], U(ctx)
    label = o.get("text", "BUILDING").upper()
    a = env(t, d, 0.15, 0.2); fill_p = ease_in_out(clamp((t - 0.2) / (d * 0.6)))
    bw, bh = int(W * 0.8), int(64 * u)
    card = blank(bw, bh + int(80 * u)); im, dr = draw_on(card)
    pct = int(round(fill_p * 100)); doneflag = pct >= 100
    lf = font("display", int(56 * u))
    dr.text((0, 0), ("DONE" if doneflag else label + "…"), font=lf, fill=(255, 255, 255, 255), stroke_width=int(3 * u), stroke_fill=(0, 0, 0, 255))
    dr.text((bw, 0), f"{pct}%", font=lf, fill=BRAND["volt"] + (255,), anchor="ra", stroke_width=int(3 * u), stroke_fill=(0, 0, 0, 255))
    y0 = int(74 * u); b = max(2, int(5 * u))
    dr.rounded_rectangle([0, y0, bw - 1, y0 + bh], radius=bh // 2, fill=(0, 0, 0, 170), outline=(255, 255, 255, 255), width=b)
    fw = int((bw - 4 * b) * fill_p)
    if fw > bh // 2:
        dr.rounded_rectangle([2 * b, y0 + 2 * b, 2 * b + fw, y0 + bh - 2 * b], radius=(bh - 4 * b) // 2,
                             fill=((80, 220, 120) if doneflag else BRAND["volt"]) + (255,))
    pop = 1 + 0.08 * math.sin(clamp((t - (0.2 + d * 0.6)) / 0.25) * math.pi)
    card = rgba_transform(np.array(im), pop)
    return over_center(img.copy(), card, W / 2, f(o, "y", 0.8) * H, a)


@effect("counter", "overlay", "Big number counts up with a label under it, ends with a pop",
        "from, to (numbers, prefix/suffix kept: 0 -> 10K, ₹0 -> ₹45,000), text (label), y", 2.2)
def counter(img, t, d, o, ctx):
    import re
    W, H, u = ctx["W"], ctx["H"], U(ctx)
    to_s = o.get("to", "10K"); fr_s = o.get("from", "0")
    m = re.match(r"^(\D*)([\d,.]+)(\D*)$", to_s); pre, num, suf = (m.groups() if m else ("", "100", ""))
    target = float(num.replace(",", "")); start = float(re.sub(r"[^\d.]", "", fr_s) or 0)
    p = ease_out_cubic(clamp(t / (d * 0.65)))
    v = start + (target - start) * p
    dec = len(num.split(".")[1]) if "." in num else 0
    s = f"{v:,.{dec}f}" if "," in num else f"{v:.{dec}f}"
    txt = pre + s + suf
    size = int(230 * u)
    big = text_rgba(txt, "display", size, BRAND["volt"], int(6 * u), BRAND["ink"])
    pop = 1 + 0.12 * math.sin(clamp((t - d * 0.65) / 0.2) * math.pi)
    a = env(t, d, 0.1, 0.2)
    out = img.copy(); cy = f(o, "y", 0.3) * H
    over_center(out, rgba_transform(big, pop * (0.7 + 0.3 * ease_out_back(t / 0.3))), W / 2, cy, a)
    if o.get("text"):
        lab = text_rgba(o["text"].upper(), "bold", int(54 * u), (255, 255, 255), int(4 * u), BRAND["ink"])
        over_center(out, lab, W / 2, cy + size * 0.62, a * clamp((t - 0.2) / 0.2))
    return out


@effect("blueprint", "overlay", "Blueprint mode: blue duotone, a grid draws itself in, a dimension line measures your label",
        "text (the measured label), y (0-1, default 0.22)", 2.8)
def blueprint(img, t, d, o, ctx):
    W, H, u = ctx["W"], ctx["H"], U(ctx)
    mix = env(t, d, 0.3, 0.3)
    out = cv2.addWeighted(img, 1 - mix, _grade(img, "blueprint"), mix, 0)
    lay = blank(W, H); im, dr = draw_on(lay)
    step = int(90 * u); gp = ease_out_cubic(t / 0.8)
    for i, x in enumerate(range(0, W, step)):
        L = int(H * clamp(gp * 1.6 - i * 0.04)); dr.line([(x, 0), (x, L)], fill=(200, 226, 255, 70), width=max(1, int(2 * u)))
    for i, y in enumerate(range(0, H, step)):
        L = int(W * clamp(gp * 1.6 - i * 0.03)); dr.line([(0, y), (L, y)], fill=(200, 226, 255, 70), width=max(1, int(2 * u)))
    label = o.get("text", "v1.0 — built by ameet").upper()
    yy = int(f(o, "y", 0.22) * H); x0, x1 = int(W * 0.1), int(W * 0.9)
    lp = ease_in_out(clamp((t - 0.4) / 0.6)); xm = int(x0 + (x1 - x0) * lp)
    lw = max(2, int(4 * u)); wht = (235, 245, 255, 255)
    if lp > 0:
        dr.line([(x0, yy - int(40 * u)), (x0, yy + int(40 * u))], fill=wht, width=lw)
        dr.line([(x0, yy), (xm, yy)], fill=wht, width=lw)
        dr.polygon([(x0, yy), (x0 + int(26 * u), yy - int(14 * u)), (x0 + int(26 * u), yy + int(14 * u))], fill=wht)
    if lp >= 1:
        dr.line([(x1, yy - int(40 * u)), (x1, yy + int(40 * u))], fill=wht, width=lw)
        dr.polygon([(x1, yy), (x1 - int(26 * u), yy - int(14 * u)), (x1 - int(26 * u), yy + int(14 * u))], fill=wht)
        mf = font("mono", fit_size(label, "mono", int((x1 - x0) * 0.8), int(46 * u)))
        n = int(len(label) * clamp((t - 1.0) / 0.5))
        dr.text((W // 2, yy - int(26 * u)), label[:n], font=mf, fill=wht, anchor="md")
    return over(out, np.array(im), 0, 0, mix)


@effect("signoff", "overlay", "ameetbuilds sign-off: handle and site slide up with a yellow underline wipe",
        "text (handle, default @ameetbuilds), sub (default ameetpandey.com), y (0-1, default 0.86)", 2.5)
def signoff(img, t, d, o, ctx):
    W, H, u = ctx["W"], ctx["H"], U(ctx)
    handle = o.get("text", BRAND["handle"]); sub = o.get("sub", BRAND["site"])
    a = env(t, d, 0.2, 0.3); p = ease_out_back(t / 0.45, 1.4)
    cy = f(o, "y", 0.86) * H + (1 - p) * 80 * u
    h = text_rgba(handle, "display", int(96 * u), (255, 255, 255), int(5 * u), BRAND["ink"])
    s = text_rgba(sub.upper(), "mono", int(36 * u), BRAND["volt"], int(3 * u), BRAND["ink"])
    out = img.copy()
    over_center(out, h, W / 2, cy, a)
    lw = int(h.shape[1] * 0.9 * ease_out_cubic((t - 0.25) / 0.4))
    if lw > 0:
        bar = blank(lw, int(12 * u)); bar[...] = BRAND["volt"] + (255,)
        over(out, bar, int(W / 2 - h.shape[1] * 0.45), int(cy + h.shape[0] / 2 - 4 * u), a)
    over_center(out, s, W / 2, cy + h.shape[0] / 2 + 46 * u, a * clamp((t - 0.4) / 0.3))
    return out


# ================================================================ transitions
@effect("glitch", "transition", "Digital glitch hit: RGB split, sliced rows, a frame of static. Use on a cut",
        "amount (0-1, default 0.8)", 0.5)
def glitch(img, t, d, o, ctx):
    W, H, u = ctx["W"], ctx["H"], U(ctx)
    k = math.sin(clamp(t / d) * math.pi) * f(o, "amount", 0.8)
    rng = random.Random(int(ctx["time"] * 60))
    sh = int(26 * u * k)
    out = img.copy()
    out[..., 0] = np.roll(img[..., 0], sh, 1); out[..., 2] = np.roll(img[..., 2], -sh, 1)
    for _ in range(int(10 * k)):
        y = rng.randrange(0, H); hh = rng.randrange(int(8 * u) + 1, int(90 * u) + 2)
        out[y:y + hh] = np.roll(out[y:y + hh], rng.randrange(-int(120 * u) - 1, int(120 * u) + 1), 1)
    if k > 0.7 and rng.random() < 0.4:
        noise = np.random.default_rng(rng.randrange(1 << 30)).integers(0, 255, (H // 4, W // 4), np.uint8)
        noise = cv2.resize(noise, (W, H), interpolation=cv2.INTER_NEAREST)[..., None]
        out = cv2.addWeighted(out, 0.75, np.repeat(noise, 3, 2), 0.25, 0)
    return out


@effect("flash-cut", "transition", "White flash with a zoom kick, peaks mid-way. Put its middle on a cut",
        "color (hex, default white)", 0.4)
def flash_cut(img, t, d, o, ctx):
    k = math.sin(clamp(t / d) * math.pi) ** 2
    col = np.array(hexcol(o.get("color"), (255, 255, 255)), np.float32)
    z = zoom(img, 1 + 0.12 * k)
    return (z.astype(np.float32) * (1 - k) + col * k).astype(np.uint8)


@effect("whip", "transition", "Whip pan: a fast horizontal smear that hides a cut", "dir (left|right)", 0.35)
def whip(img, t, d, o, ctx):
    W, u = ctx["W"], U(ctx)
    k = math.sin(clamp(t / d) * math.pi)
    sgn = -1 if o.get("dir", "left") == "left" else 1
    moved = shift(img, sgn * W * 0.35 * ease_in_out(t / d) * k, 0)
    ks = max(1, int(140 * u * k)) | 1
    return cv2.blur(moved, (ks, 1)) if ks > 1 else moved


# ================================================================ person-aware
def _fallback_matte(ctx):
    """Soft centre-bottom ellipse so person effects still render without a model."""
    W, H = ctx["W"], ctx["H"]; st = ctx["state"]
    if "fm" not in st:
        m = np.zeros((H, W), np.float32)
        cv2.ellipse(m, (W // 2, int(H * 0.72)), (int(W * 0.34), int(H * 0.42)), 0, 0, 360, 1, -1)
        cv2.circle(m, (W // 2, int(H * 0.36)), int(W * 0.17), 1, -1)
        st["fm"] = cv2.GaussianBlur(m, (0, 0), W * 0.02)
    return st["fm"]


def person(ctx):
    m = matte_of(ctx)
    return m if m is not None else _fallback_matte(ctx)


@effect("word-behind", "person", "A giant word drops in BEHIND you (you stay in front of it)",
        "text, color (hex, default volt yellow), y (0-1, default 0.2), font (display|serif)", 2.5)
def word_behind(img, t, d, o, ctx):
    W, H, u = ctx["W"], ctx["H"], U(ctx)
    text = o.get("text", "BUILD").upper() if o.get("font", "display") == "display" else o.get("text", "build")
    col = hexcol(o.get("color"), BRAND["volt"]); role = o.get("font", "display")
    size = fit_size(text, role, int(W * 0.94), int(420 * u))
    tx = text_rgba(text, role, size, col)
    p = ease_out_back(t / 0.4, 1.6); a = env(t, d, 0.08, 0.25)
    bg = over_center(img.copy(), rgba_transform(tx, 0.6 + 0.4 * p), W / 2, f(o, "y", 0.2) * H - (1 - p) * 120 * u, a)
    m = person(ctx)[..., None]
    return (img * m + bg * (1 - m)).astype(np.uint8)


@effect("spotlight", "person", "Room goes dark and soft, you stay bright and sharp",
        "dim (0-1, default 0.7), blur (default 18)", 2.5)
def spotlight(img, t, d, o, ctx):
    W, u = ctx["W"], U(ctx)
    k = env(t, d, 0.3, 0.3)
    b = max(1, int(f(o, "blur", 18) * u * k))
    bg = cv2.GaussianBlur(img, (0, 0), b) if b > 1 else img
    bg = (bg.astype(np.float32) * (1 - f(o, "dim", 0.7) * k))
    m = person(ctx)[..., None]
    lit = np.clip(img.astype(np.float32) * (1 + 0.08 * k), 0, 255)
    return (lit * m + bg * (1 - m)).astype(np.uint8)


def clean_matte(m, ctx):
    """Sticker-grade matte: steady over time, one solid shape with no holes or specks,
    a smooth outline and an edge pulled in slightly so no wall colour fringes through."""
    W, H, u = ctx["W"], ctx["H"], U(ctx)
    st = ctx["state"]
    prev = st.get("cm_prev")
    if prev is not None and prev.shape == m.shape:
        m = 0.55 * m + 0.45 * prev  # damp flicker between frames
    st["cm_prev"] = m
    hard = (m > 0.5).astype(np.uint8)
    k = lambda r: cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * r + 1, 2 * r + 1))
    hard = cv2.morphologyEx(hard, cv2.MORPH_OPEN, k(max(1, int(4 * u))))     # drop specks
    hard = cv2.morphologyEx(hard, cv2.MORPH_CLOSE, k(max(2, int(14 * u))))   # bridge small gaps
    n, lab, stats, _ = cv2.connectedComponentsWithStats(hard, 8)
    if n > 1:  # keep the person (largest blob) plus any big second blob (e.g. a raised hand)
        areas = stats[1:, cv2.CC_STAT_AREA]; big = areas.max()
        keep = [i + 1 for i, a in enumerate(areas) if a >= big * 0.15]
        hard = np.isin(lab, keep).astype(np.uint8)
    cnts, _ = cv2.findContours(hard, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)
    solid = np.zeros_like(hard); cv2.drawContours(solid, cnts, -1, 1, -1)    # fill holes
    sm = cv2.GaussianBlur(solid.astype(np.float32), (0, 0), 5 * u + 0.5)     # smooth the outline
    solid = (sm > 0.5).astype(np.uint8)
    solid = cv2.erode(solid, k(max(1, int(3 * u))))                          # eat the halo
    return cv2.GaussianBlur(solid.astype(np.float32), (0, 0), 1.0 * u + 0.3)


@effect("sticker-cut", "person", "You become a sticker: white outline and shadow, on a yellow backdrop with your word",
        "color (backdrop hex), text (optional word behind)", 2.5)
def sticker_cut(img, t, d, o, ctx):
    W, H, u = ctx["W"], ctx["H"], U(ctx)
    m = person(ctx)
    k = ease_out_back(t / 0.3, 1.4) * (1 - clamp((t - (d - 0.2)) / 0.2))
    col = np.array(hexcol(o.get("color"), BRAND["volt"]), np.float32)
    bg = np.empty_like(img, dtype=np.float32); bg[:] = col
    if o.get("text"):
        b8 = bg.astype(np.uint8)
        tx = text_rgba(o["text"].upper(), "display", fit_size(o["text"].upper(), "display", int(W * 0.94), int(380 * u)), BRAND["ink"])
        bg = over_center(b8, tx, W / 2, H * 0.2).astype(np.float32)
    m = clean_matte(m, ctx)
    r = max(2, int(16 * u))
    hard = (m > 0.5).astype(np.uint8)
    outline = cv2.dilate(hard, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * r + 1, 2 * r + 1))).astype(np.float32)
    outline = cv2.GaussianBlur(outline, (0, 0), 1.2 * u + 0.3)
    sh = cv2.warpAffine(outline, np.float32([[1, 0, 14 * u], [0, 1, 20 * u]]), (W, H), borderValue=0)
    shadow = cv2.GaussianBlur(sh, (0, 0), 10 * u)[..., None]
    comp = bg * (1 - 0.35 * shadow)
    comp = comp * (1 - outline[..., None]) + 255 * outline[..., None]
    comp = comp * (1 - m[..., None]) + img * m[..., None]
    out = (img.astype(np.float32) * (1 - clamp(k)) + comp * clamp(k)).astype(np.uint8)
    return out


@effect("viewfinder", "person", "Camera viewfinder locks on your face: corner brackets, REC dot, timecode, tag",
        "text (tag, default BUILDER MODE)", 2.5)
def viewfinder(img, t, d, o, ctx):
    W, H, u = ctx["W"], ctx["H"], U(ctx)
    fc = face_of(ctx) or (W / 2, H * 0.36, W * 0.3)
    cx, cy, s = fc; s *= 1.5
    k = ease_out_back(t / 0.3, 1.8); a = env(t, d, 0.05, 0.2)
    half = s * (1.6 - 0.6 * k) / 2
    lay = blank(W, H); im, dr = draw_on(lay)
    L = int(half * 0.35); lw = max(2, int(6 * u)); c = (255, 255, 255, 255)
    for sx in (-1, 1):
        for sy in (-1, 1):
            x, y = cx + sx * half, cy + sy * half
            dr.line([(x, y), (x - sx * L, y)], fill=c, width=lw); dr.line([(x, y), (x, y - sy * L)], fill=c, width=lw)
    tag = o.get("text", "BUILDER MODE").upper()
    tf = font("mono", int(34 * u))
    tw = tf.getlength(tag) + 28 * u
    ty = cy - half - 64 * u
    dr.rectangle([cx - half, ty, cx - half + tw, ty + 50 * u], fill=BRAND["volt"] + (255,))
    dr.text((cx - half + 14 * u, ty + 25 * u), tag, font=tf, fill=BRAND["ink"] + (255,), anchor="lm")
    if int(t * 2.5) % 2 == 0:
        dr.ellipse([60 * u, 80 * u, 92 * u, 112 * u], fill=(240, 40, 40, 255))
    dr.text((108 * u, 96 * u), "REC", font=font("mono", int(36 * u)), fill=c, anchor="lm")
    secs = ctx["time"]; tc = f"00:{int(secs) // 60:02d}:{int(secs) % 60:02d}:{int((secs % 1) * ctx['fps']):02d}"
    dr.text((W - 60 * u, 96 * u), tc, font=font("mono", int(36 * u)), fill=c, anchor="rm")
    return over(img.copy(), np.array(im), 0, 0, a)


# ================================================================ batch 2
@effect("pop-caption", "overlay", "One keyword pops in big at the lower third on a yellow block, tilted a touch",
        "text, y (0-1, default 0.7), color (block hex)", 1.4)
def pop_caption(img, t, d, o, ctx):
    W, H, u = ctx["W"], ctx["H"], U(ctx)
    text = o.get("text", "NO CODE").upper(); col = hexcol(o.get("color"), BRAND["volt"])
    st = ctx["state"]
    if st.get("pc_key") != (text, col, W):
        tx = text_rgba(text, "display", fit_size(text, "display", int(W * 0.78), int(150 * u)), BRAND["ink"])
        pw, ph = tx.shape[1] + int(60 * u), tx.shape[0] + int(24 * u)
        card = blank(pw, ph); im, dr = draw_on(card)
        dr.rounded_rectangle([0, 0, pw - 1, ph - 1], radius=int(18 * u), fill=col + (255,))
        card = np.array(im); over_center(card, tx, pw // 2, ph // 2)
        st["pc_key"] = (text, col, W); st["pc"] = card
    s = ease_out_elastic(clamp(t / 0.45)) if t < 0.45 else 1.0
    s *= 1 - ease_in_out((t - (d - 0.15)) / 0.15)
    return over_center(img.copy(), rgba_transform(st["pc"], max(0.02, s), -3), W / 2, f(o, "y", 0.7) * H)


@effect("lower-third", "overlay", "Name card slides in from the left: name, role, yellow accent bar",
        "text (name, default Ameet Pandey), sub (role, default builds with AI · @ameetbuilds), y (default 0.74)", 3.0)
def lower_third(img, t, d, o, ctx):
    W, H, u = ctx["W"], ctx["H"], U(ctx)
    name = o.get("text", "Ameet Pandey"); sub = o.get("sub", "builds with AI · " + BRAND["handle"])
    nf, sf = font("display", int(76 * u)), font("bold", int(36 * u))
    w = int(max(nf.getlength(name), sf.getlength(sub)) + 90 * u); h = int(170 * u)
    card = blank(w, h); im, dr = draw_on(card)
    dr.rectangle([0, 0, w, h], fill=(14, 14, 16, 225))
    dr.rectangle([0, 0, int(16 * u), h], fill=BRAND["volt"] + (255,))
    dr.text((int(50 * u), int(22 * u)), name, font=nf, fill=(255, 255, 255, 255))
    dr.text((int(52 * u), int(118 * u)), sub, font=sf, fill=BRAND["volt"] + (255,))
    card = np.array(im)
    p = ease_out_cubic(t / 0.4); q = ease_in_out((t - (d - 0.3)) / 0.3)
    vis = int(w * p * (1 - q))
    if vis < 2: return img
    return over(img.copy(), card[:, w - vis:], int(48 * u), int(f(o, "y", 0.74) * H))


@effect("arrow-point", "overlay", "A marker arrow draws itself toward a spot, with a handwritten-style label",
        "x, y (0-1 target, default 0.62, 0.5), text (label), color (hex)", 2.2)
def arrow_point(img, t, d, o, ctx):
    W, H, u = ctx["W"], ctx["H"], U(ctx)
    tx_, ty_ = f(o, "x", 0.62) * W, f(o, "y", 0.5) * H
    col = hexcol(o.get("color"), BRAND["volt"]) + (255,)
    # start low and to the side, bowing downward, so the stroke stays clear of the face
    sx, sy = W * 0.14 if tx_ > W / 2 else W * 0.86, min(H * 0.9, ty_ + H * 0.18)
    cx, cy = (sx + tx_) / 2, sy + H * 0.02
    p = ease_out_cubic(t / 0.55); a = env(t, d, 0.01, 0.25)
    pts = [((1 - s) ** 2 * sx + 2 * (1 - s) * s * cx + s * s * tx_, (1 - s) ** 2 * sy + 2 * (1 - s) * s * cy + s * s * ty_)
           for s in np.linspace(0, p, 40)]
    lay = blank(W, H); im, dr = draw_on(lay); lw = max(3, int(12 * u))
    dr.line(pts, fill=(0, 0, 0, 200), width=lw + int(6 * u), joint="curve")
    dr.line(pts, fill=col, width=lw, joint="curve")
    if p > 0.95:
        (x1, y1), (x2, y2) = pts[-4], pts[-1]; ang = math.atan2(y2 - y1, x2 - x1); L = 46 * u
        for da in (2.6, -2.6):
            dr.line([(x2, y2), (x2 + L * math.cos(ang + da), y2 + L * math.sin(ang + da))], fill=col, width=lw)
    label = o.get("text", "this part")
    lf = font("serif", int(64 * u)); n = int(len(label) * clamp((t - 0.3) / 0.4))
    left = sx < W / 2
    lx = max(30 * u, sx - 60 * u) if left else min(W - 30 * u, sx + 60 * u)
    dr.text((lx, sy + 30 * u), label[:n], font=lf, fill=col, anchor="la" if left else "ra",
            stroke_width=int(4 * u), stroke_fill=(0, 0, 0, 255))
    return over(img.copy(), np.array(im), 0, 0, a)


@effect("halo", "person", "A glowing rim of colour hugs your outline while the room dims a little",
        "color (hex, default volt), glow (px at 1080, default 26)", 2.5)
def halo(img, t, d, o, ctx):
    W, H, u = ctx["W"], ctx["H"], U(ctx)
    k = env(t, d, 0.3, 0.3); m = clean_matte(person(ctx), ctx)
    col = np.array(hexcol(o.get("color"), BRAND["volt"]), np.float32)
    g = f(o, "glow", 26) * u
    edge = cv2.GaussianBlur(m, (0, 0), g) * 1.8
    pulse = 0.85 + 0.15 * math.sin(t * 6)
    glow = np.clip(edge * (1 - m) * pulse, 0, 1)[..., None] * k
    x = img.astype(np.float32) * (1 - 0.35 * k * (1 - m[..., None]))
    x = x * (1 - glow) + col * glow
    return np.clip(x, 0, 255).astype(np.uint8)


@effect("echo", "person", "Ghost copies of you trail out to both sides, behind you, then fold back in",
        "count (per side, default 2), color (tint hex)", 2.0)
def echo(img, t, d, o, ctx):
    W, H, u = ctx["W"], ctx["H"], U(ctx)
    m = clean_matte(person(ctx), ctx); k = math.sin(clamp(t / d) * math.pi)
    n = int(f(o, "count", 2)); tint = np.array(hexcol(o.get("color"), BRAND["volt"]), np.float32)
    out = img.astype(np.float32)
    subj = ctx["src"].astype(np.float32)
    for i in range(n, 0, -1):
        for sgn in (-1, 1):
            dx = sgn * i * W * 0.13 * ease_out_back(k, 1.2)
            mm = cv2.warpAffine(m, np.float32([[1, 0, dx], [0, 1, 0]]), (W, H))[..., None] * (0.55 / i) * k
            ss = cv2.warpAffine(subj, np.float32([[1, 0, dx], [0, 1, 0]]), (W, H))
            ss = ss * 0.5 + tint * 0.5
            out = out * (1 - mm) + ss * mm
    mf = m[..., None]
    return np.clip(out * (1 - mf) + img * mf, 0, 255).astype(np.uint8)


@effect("color-pop", "person", "The room drains to black and white, you stay in full colour",
        "tint (optional hex for the room)", 2.5)
def color_pop(img, t, d, o, ctx):
    k = env(t, d, 0.25, 0.25); m = person(ctx)[..., None] * 0.97
    g = cv2.cvtColor(cv2.cvtColor(img, cv2.COLOR_RGB2GRAY), cv2.COLOR_GRAY2RGB).astype(np.float32)
    if o.get("tint"): g = g * (np.array(hexcol(o["tint"], (255, 255, 255)), np.float32) / 255)
    bg = img * (1 - k) + g * k
    return np.clip(img * m + bg * (1 - m), 0, 255).astype(np.uint8)


@effect("grid-room", "person", "Your room becomes blueprint grid paper; you stay in front, a label sits above",
        "text (label above, optional), color (paper hex, default blueprint blue)", 2.8)
def grid_room(img, t, d, o, ctx):
    W, H, u = ctx["W"], ctx["H"], U(ctx)
    st = ctx["state"]; col = hexcol(o.get("color"), (16, 52, 140))
    if st.get("gr_key") != (W, col):
        paper = np.empty((H, W, 3), np.uint8); paper[:] = col
        step = int(54 * u)
        for i, x in enumerate(range(0, W, step)):
            cv2.line(paper, (x, 0), (x, H), (90, 130, 220) if i % 5 else (150, 185, 255), 1 if i % 5 else max(2, int(2 * u)))
        for i, y in enumerate(range(0, H, step)):
            cv2.line(paper, (0, y), (W, y), (90, 130, 220) if i % 5 else (150, 185, 255), 1 if i % 5 else max(2, int(2 * u)))
        st["gr_key"] = (W, col); st["gr"] = paper
    paper = st["gr"].copy()
    if o.get("text"):
        lab = o["text"].upper()
        tx = text_rgba(lab, "mono", fit_size(lab, "mono", int(W * 0.86), int(70 * u)), (235, 245, 255))
        over_center(paper, tx, W / 2, H * 0.12, clamp((t - 0.3) / 0.3))
    k = ease_out_cubic(t / 0.35) * (1 - ease_in_out((t - (d - 0.3)) / 0.3))
    wipe = np.zeros((H, W), np.float32); wipe[: int(H * k)] = 1
    m = clean_matte(person(ctx), ctx)
    bgm = (wipe * (1 - m))[..., None]
    return (img * (1 - bgm) + paper * bgm).astype(np.uint8)


@effect("spark-burst", "person", "Yellow sparks burst out from behind you (they pass behind your body)",
        "count (default 140), color (hex)", 1.6)
def spark_burst(img, t, d, o, ctx):
    W, H, u = ctx["W"], ctx["H"], U(ctx)
    st = ctx["state"]; n = int(f(o, "count", 140))
    if "sp" not in st:
        fc = face_of(ctx) or (W / 2, H * 0.35, W * 0.25)
        rng = np.random.default_rng(11)
        ang = rng.uniform(0, 2 * math.pi, n); spd = rng.uniform(0.35, 1.0, n) * W * 0.75
        st["sp"] = (fc[0], fc[1], ang, spd, rng.uniform(6, 16, n) * u)
    ox, oy, ang, spd, size = st["sp"]
    col = hexcol(o.get("color"), BRAND["volt"])
    lay = blank(W, H); im, dr = draw_on(lay)
    for a, s, r in zip(ang, spd, size):
        dist = s * ease_out_cubic(t / d); x = ox + math.cos(a) * dist; y = oy + math.sin(a) * dist + 0.5 * 900 * u * t * t
        tail = 0.12 * s * (1 - t / d)
        dr.line([(x, y), (x - math.cos(a) * tail, y - math.sin(a) * tail)], fill=col + (255,), width=max(1, int(r * (1 - t / d) + 1)))
    lay = np.array(im)
    m = person(ctx)
    return over(img.copy(), lay, 0, 0, env(t, d, 0.02, 0.4), mask=1 - m)


@effect("zoom-blur", "transition", "Radial zoom-blur rush into the centre, peaks mid-way. Put its middle on a cut",
        "x, y (0-1 centre)", 0.45)
def zoom_blur(img, t, d, o, ctx):
    k = math.sin(clamp(t / d) * math.pi)
    cx, cy = f(o, "x", 0.5), f(o, "y", 0.45)
    acc = np.zeros(img.shape, np.float32); steps = 8
    for i in range(steps):
        acc += zoom(img, 1 + 0.35 * k * i / steps, cx, cy)
    return (acc / steps).astype(np.uint8)


@effect("ticker", "overlay", "A news-style ticker crawls along the bottom in yellow and black",
        "text (items with |), y (0-1, default 0.9), speed (px/s at 1080, default 260)", 4.0)
def ticker(img, t, d, o, ctx):
    W, H, u = ctx["W"], ctx["H"], U(ctx)
    items = [s.strip().upper() for s in o.get("text", "NEW REEL EVERY DAY|" + BRAND["handle"] + "|" + BRAND["site"]).split("|")]
    st = ctx["state"]; key = (tuple(items), W)
    if st.get("tk_key") != key:
        line = "   ■   ".join(items) + "   ■   "
        tx = text_rgba(line, "bold", int(46 * u), BRAND["ink"])
        st["tk_key"] = key; st["tk"] = np.concatenate([tx] * (int(W * 2 / tx.shape[1]) + 3), 1)
    strip = st["tk"]; bh = int(78 * u)
    p = ease_out_cubic(t / 0.3) * (1 - ease_in_out((t - (d - 0.3)) / 0.3))
    y = int(f(o, "y", 0.9) * H)
    out = img.copy()
    bar = blank(W, bh); bar[..., :3] = BRAND["volt"]; bar[..., 3] = 255
    over(out, bar, 0, y, p)
    tag = text_rgba("LIVE", "display", int(46 * u), BRAND["volt"], pad=int(14 * u)); tag[..., 3] = np.maximum(tag[..., 3], 0)
    off = int((t * f(o, "speed", 260) * u) % (strip.shape[1] / 3))
    over(out, strip[:, off:off + W], 0, y + (bh - strip.shape[0]) // 2, p)
    box = blank(tag.shape[1] + int(10 * u), bh); box[..., :3] = BRAND["ink"]; box[..., 3] = 255
    over(out, box, 0, y, p); over(out, tag, int(5 * u), y + (bh - tag.shape[0]) // 2, p)
    return out


@effect("card-frame", "camera", "Your shot shrinks into a rounded card on an ink background, handle above it",
        "text (above, default @ameetbuilds), scale (default 0.8)", 2.5)
def card_frame(img, t, d, o, ctx):
    W, H, u = ctx["W"], ctx["H"], U(ctx)
    k = ease_out_cubic(t / 0.4) * (1 - ease_in_out((t - (d - 0.35)) / 0.35))
    s = 1 - (1 - f(o, "scale", 0.8)) * k
    if s > 0.995: return img
    bg = np.empty_like(img); bg[:] = BRAND["ink"]
    cw, ch = int(W * s), int(H * s)
    small = cv2.resize(img, (cw, ch), interpolation=cv2.INTER_AREA)
    rgba = np.dstack([small, np.zeros((ch, cw), np.uint8)])
    mask = np.zeros((ch, cw), np.uint8); r = int(48 * u)
    im, dr = draw_on(np.zeros((ch, cw, 4), np.uint8))
    dr.rounded_rectangle([0, 0, cw - 1, ch - 1], radius=r, fill=(255, 255, 255, 255))
    rgba[..., 3] = np.array(im)[..., 3]
    border = blank(cw + int(12 * u), ch + int(12 * u)); bim, bdr = draw_on(border)
    bdr.rounded_rectangle([0, 0, border.shape[1] - 1, border.shape[0] - 1], radius=r + int(6 * u), fill=BRAND["volt"] + (255,))
    cy = H / 2 + H * 0.05 * k
    over_center(bg, np.array(bim), W / 2, cy, k); over_center(bg, rgba, W / 2, cy)
    hd = text_rgba(o.get("text", BRAND["handle"]), "display", int(70 * u), (255, 255, 255))
    over_center(bg, hd, W / 2, cy - ch / 2 - 60 * u, k)
    return bg


# ================================================================ batch 3
@effect("chat-bubble", "overlay", "An AI chat bubble pops in beside your head: typing dots, then the reply types out",
        "text (reply), side (left|right, default right), y (0-1, default 0.2), name (default AI)", 3.0)
def chat_bubble(img, t, d, o, ctx):
    W, H, u = ctx["W"], ctx["H"], U(ctx)
    msg = o.get("text", "Done. Your app is live."); name = o.get("name", "AI")
    right = o.get("side", "right") != "left"
    bf = font("bold", int(42 * u)); nf = font("mono", int(26 * u))
    maxw = int(W * 0.56); words, lines, cur = msg.split(), [], ""
    for w_ in words:
        if bf.getlength((cur + " " + w_).strip()) > maxw - 60 * u and cur: lines.append(cur); cur = w_
        else: cur = (cur + " " + w_).strip()
    lines.append(cur)
    lh = int(56 * u); bw = int(min(maxw, max(bf.getlength(l) for l in lines) + 64 * u)); bh = int(len(lines) * lh + 90 * u)
    p = ease_out_back(t / 0.3, 1.8); a = env(t, d, 0.05, 0.25)
    card = blank(bw, bh + int(30 * u)); im, dr = draw_on(card)
    dr.rounded_rectangle([0, 0, bw - 1, bh - 1], radius=int(34 * u), fill=(255, 255, 255, 250))
    tx = bw - int(60 * u) if right else int(60 * u)
    dr.polygon([(tx - 20 * u, bh - 2), (tx + 20 * u, bh - 2), (tx + (30 if not right else -30) * u, bh + 28 * u)], fill=(255, 255, 255, 250))
    dr.ellipse([int(28 * u), int(22 * u), int(56 * u), int(50 * u)], fill=BRAND["volt"] + (255,))
    dr.text((int(68 * u), int(36 * u)), name, font=nf, fill=(110, 110, 120, 255), anchor="lm")
    typing_end = 0.3 + 0.7
    if t < typing_end:
        for i in range(3):
            yy = 74 * u + lh / 2 - 6 * u * abs(math.sin(t * 8 + i * 0.9)); xx = 40 * u + i * 30 * u
            dr.ellipse([xx, yy - 9 * u, xx + 18 * u, yy + 9 * u], fill=(150, 150, 160, 255))
    else:
        n = int(len(msg) * clamp((t - typing_end) / max(0.3, len(msg) * 0.03))); left_ = n
        for i, l in enumerate(lines):
            seg = l[:max(0, left_)]; left_ -= len(l) + 1
            dr.text((int(32 * u), int(70 * u + i * lh)), seg, font=bf, fill=BRAND["ink"] + (255,))
    card = rgba_transform(np.array(im), max(0.05, p))
    fc = face_of(ctx) or (W / 2, H * 0.35, W * 0.28)
    cx = fc[0] + (fc[2] * 0.6 + bw / 2) * (1 if right else -1)
    cx = clamp(cx, bw / 2 + 24 * u, W - bw / 2 - 24 * u)
    return over_center(img.copy(), card, cx, f(o, "y", 0.2) * H, a)


@effect("code-rain", "person", "Lines of code scroll up the wall behind you, softly lit in yellow",
        "text (optional lines with |), dim (room darkening 0-1, default 0.5)", 3.0)
def code_rain(img, t, d, o, ctx):
    W, H, u = ctx["W"], ctx["H"], U(ctx)
    st = ctx["state"]
    if "cr" not in st:
        src = [s for s in o.get("text", "").split("|") if s] or [
            "const reel = await build(idea)", "if (hook.weak) rewrite(hook)", "for (const cut of beats) zoom(cut)",
            "deploy --prod", "git commit -m 'ship it'", "ai.generate({ style: 'ameetbuilds' })",
            "export default function Studio()", "await render(video, { fps: 30 })", "npm run build", "// TODO: sleep"]
        rng = random.Random(5); lines = [rng.choice(src) for _ in range(60)]
        mf = font("mono", int(34 * u)); lh = int(54 * u)
        tall = blank(W, lh * len(lines)); im, dr = draw_on(tall)
        for i, l in enumerate(lines):
            c = BRAND["volt"] + (220,) if i % 4 == 0 else (230, 230, 235, 150)
            dr.text((int(40 * u + (i * 37 % 5) * 30 * u), i * lh), l, font=mf, fill=c)
        st["cr"] = np.array(im)
    k = env(t, d, 0.3, 0.3)
    bg = (img.astype(np.float32) * (1 - f(o, "dim", 0.5) * k)).astype(np.uint8)
    tall = st["cr"]; off = int((t * 120 * u) % max(1, tall.shape[0] - H))
    over(bg, tall[off:off + H], 0, 0, k)
    m = person(ctx)[..., None]
    return (img * m + bg * (1 - m)).astype(np.uint8)


@effect("headline", "overlay", "Two-line headline at the top: line one slides from the left, line two (yellow) from the right",
        "text (two lines with |), y (0-1, default 0.1)", 2.8)
def headline(img, t, d, o, ctx):
    W, H, u = ctx["W"], ctx["H"], U(ctx)
    parts = (o.get("text", "I BUILT THIS|IN ONE NIGHT").upper().split("|") + [""])[:2]
    a = env(t, d, 0.01, 0.25); out = img.copy(); y = f(o, "y", 0.1) * H
    for i, (line, col) in enumerate(zip(parts, [(255, 255, 255), BRAND["volt"]])):
        if not line: continue
        tx = text_rgba(line, "display", fit_size(line, "display", int(W * 0.9), int(120 * u)), col, int(6 * u), BRAND["ink"])
        p = ease_out_cubic((t - i * 0.15) / 0.4); sgn = -1 if i == 0 else 1
        over_center(out, tx, W / 2 + sgn * (1 - p) * W, y + i * tx.shape[0] * 0.95, a)
    return out


@effect("scan", "person", "A scanner line sweeps down you; the part already scanned glows with a blueprint tint",
        "color (hex, default blueprint blue), text (tag, default SCANNING)", 2.2)
def scan(img, t, d, o, ctx):
    W, H, u = ctx["W"], ctx["H"], U(ctx)
    col = np.array(hexcol(o.get("color"), (80, 160, 255)), np.float32)
    p = ease_in_out(clamp(t / (d * 0.75))); a = env(t, d, 0.05, 0.3)
    y = int(p * H); m = person(ctx)
    band = np.zeros((H, W), np.float32); band[:y] = 1
    tint = (m * band * 0.45 * a)[..., None]
    x = img.astype(np.float32) * (1 - tint) + col * tint
    yy = np.arange(H, dtype=np.float32)[:, None]
    glow = np.exp(-((yy - y) / (10 * u)) ** 2) * a
    x = x * (1 - glow[..., None] * 0.8) + np.array([235, 245, 255], np.float32) * glow[..., None] * 0.8
    out = np.clip(x, 0, 255).astype(np.uint8)
    tag = f'{o.get("text", "SCANNING").upper()} {int(p * 100)}%'
    tx = text_rgba(tag, "mono", int(34 * u), (235, 245, 255), int(3 * u), (0, 0, 0))
    return over(out, tx, int(36 * u), int(clamp(y - 50 * u, 20 * u, H - 80 * u)), a)


@effect("beat-pulse", "camera", "The frame pulses a small zoom on every beat (set bpm to your music)",
        "bpm (default 120), amount (default 0.05)", 4.0)
def beat_pulse(img, t, d, o, ctx):
    period = 60 / f(o, "bpm", 120); ph = (t % period) / period
    return zoom(img, 1 + f(o, "amount", 0.05) * (1 - ease_out_cubic(ph / 0.6)) * env(t, d, 0.1, 0.1))


@effect("pixel-reveal", "transition", "Starts as big pixels and sharpens into the shot. Put it at the start of a cut",
        "block (start size at 1080, default 90)", 0.7)
def pixel_reveal(img, t, d, o, ctx):
    W, H, u = ctx["W"], ctx["H"], U(ctx)
    b = int(f(o, "block", 90) * u * (1 - ease_in_out(t / d)) ** 2)
    if b < 2: return img
    small = cv2.resize(img, (max(1, W // b), max(1, H // b)), interpolation=cv2.INTER_AREA)
    return cv2.resize(small, (W, H), interpolation=cv2.INTER_NEAREST)


@effect("letterbox", "camera", "Cinematic bars slide in, with a small chapter title in the bottom bar",
        "text (chapter title), size (bar height share, default 0.13)", 3.0)
def letterbox(img, t, d, o, ctx):
    W, H, u = ctx["W"], ctx["H"], U(ctx)
    k = ease_out_cubic(t / 0.4) * (1 - ease_in_out((t - (d - 0.4)) / 0.4))
    bh = int(H * f(o, "size", 0.13) * k); out = img.copy()
    if bh > 0:
        out[:bh] = 0; out[H - bh:] = 0
    if o.get("text") and bh > 20 * u:
        tx = text_rgba(o["text"].upper(), "mono", int(38 * u), BRAND["volt"])
        over_center(out, tx, W / 2, H - bh / 2, clamp((t - 0.35) / 0.3) * k)
    return out


@effect("sticky-note", "overlay", "A yellow sticky note slaps onto the frame beside your head, with tape and your note",
        "text (use | for new lines), side (left|right), y (0-1, default 0.2)", 2.8)
def sticky_note(img, t, d, o, ctx):
    W, H, u = ctx["W"], ctx["H"], U(ctx)
    lines = o.get("text", "ship it|today").split("|")
    s = int(330 * u); card = blank(s + int(30 * u), s + int(40 * u)); im, dr = draw_on(card)
    dr.rectangle([int(18 * u), int(26 * u), s + int(18 * u), s + int(26 * u)], fill=(0, 0, 0, 60))
    dr.rectangle([0, int(14 * u), s, s + int(14 * u)], fill=(255, 221, 64, 255))
    dr.rectangle([s // 2 - int(60 * u), 0, s // 2 + int(60 * u), int(36 * u)], fill=(245, 245, 235, 190))
    sf = font("serif", fit_size(max(lines, key=len), "serif", int(s * 0.82), int(70 * u)))
    for i, l in enumerate(lines):
        dr.text((s // 2, int(14 * u + s * (i + 1) / (len(lines) + 1))), l, font=sf, fill=(30, 30, 40, 255), anchor="mm")
    right = o.get("side", "right") != "left"
    p = clamp(t / 0.18); sc = 1.5 - 0.5 * ease_out_cubic(p)
    rot = rgba_transform(np.array(im), sc, (-7 if right else 7) + (1 - p) * 10)
    a = clamp(t / 0.06) * (1 - clamp((t - (d - 0.25)) / 0.25))
    cx = W * (0.78 if right else 0.22)
    return over_center(img.copy(), rot, cx, f(o, "y", 0.2) * H, a)


@effect("bar-chart", "overlay", "A three-bar chart grows up from a dark card, values count with them",
        "text (labels with |), values (numbers with |), title, y (0-1, default 0.72)", 3.0)
def bar_chart(img, t, d, o, ctx):
    W, H, u = ctx["W"], ctx["H"], U(ctx)
    labels = o.get("text", "Week 1|Week 2|Week 3").split("|")
    vals = [float(v) for v in o.get("values", "12|38|95").split("|")][:len(labels)]
    cw, ch = int(W * 0.82), int(470 * u)
    card = blank(cw, ch); im, dr = draw_on(card)
    dr.rounded_rectangle([0, 0, cw - 1, ch - 1], radius=int(30 * u), fill=(16, 16, 20, 235))
    dr.text((int(36 * u), int(30 * u)), o.get("title", "Followers (K)"), font=font("bold", int(38 * u)), fill=(235, 235, 240, 255))
    n = len(vals); gap = cw / (n + 1); top, base = int(110 * u), ch - int(70 * u); mx = max(vals) or 1
    for i, (lab, v) in enumerate(zip(labels, vals)):
        p = ease_out_back(clamp((t - 0.25 - i * 0.18) / 0.5), 1.3)
        h = (base - top - 40 * u) * v / mx * p; x = gap * (i + 1); bw = gap * 0.55
        col = BRAND["volt"] if i == n - 1 else (120, 120, 135)
        if h > 2: dr.rounded_rectangle([x - bw / 2, base - h, x + bw / 2, base], radius=int(12 * u), fill=col + (255,))
        dr.text((x, base - h - 10 * u), f"{v * clamp(p):.0f}", font=font("display", int(40 * u)), fill=(255, 255, 255, 255), anchor="md")
        dr.text((x, base + 16 * u), lab, font=font("body", int(30 * u)), fill=(170, 170, 180, 255), anchor="ma")
    a = env(t, d, 0.15, 0.25)
    return over_center(img.copy(), rgba_transform(np.array(im), 0.9 + 0.1 * ease_out_cubic(t / 0.3)), W / 2, f(o, "y", 0.72) * H, a)


@effect("outline-trace", "person", "A neon line traces around your outline, then holds and glows",
        "color (hex, default volt), width (px at 1080, default 8)", 2.5)
def outline_trace(img, t, d, o, ctx):
    W, H, u = ctx["W"], ctx["H"], U(ctx)
    m = clean_matte(person(ctx), ctx)
    cnts, _ = cv2.findContours((m > 0.5).astype(np.uint8), cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)
    if not cnts: return img
    c = max(cnts, key=cv2.contourArea)[:, 0, :]
    top = int(np.argmin(c[:, 1])); c = np.roll(c, -top, 0)       # start at the top of the head
    p = ease_in_out(clamp(t / (d * 0.6))); n = max(2, int(len(c) * p))
    col = hexcol(o.get("color"), BRAND["volt"]); lw = max(2, int(f(o, "width", 8) * u))
    lay = np.zeros((H, W, 3), np.uint8)
    seg = c[:n]; e = int(4 * u) + 2   # skip stretches that run along the frame edge
    on = (seg[:, 0] > e) & (seg[:, 0] < W - e) & (seg[:, 1] > e) & (seg[:, 1] < H - e)
    runs, cur = [], []
    for ok, pt in zip(on, seg):
        if ok: cur.append(pt)
        elif cur: runs.append(cur); cur = []
    if cur: runs.append(cur)
    cv2.polylines(lay, [np.array(r, np.int32).reshape(-1, 1, 2) for r in runs if len(r) > 1], False, col, lw, cv2.LINE_AA)
    glow = cv2.GaussianBlur(lay, (0, 0), 12 * u)
    a = env(t, d, 0.01, 0.3)
    x = img.astype(np.float32) + (glow.astype(np.float32) * 1.6 + lay) * a
    return np.clip(x, 0, 255).astype(np.uint8)


@effect("cursor-click", "overlay", "A mouse cursor glides to a button and clicks it; the button presses and ripples",
        "text (button, default Generate), y (0-1, default 0.78), color (hex)", 2.4)
def cursor_click(img, t, d, o, ctx):
    W, H, u = ctx["W"], ctx["H"], U(ctx)
    label = o.get("text", "Generate"); col = hexcol(o.get("color"), BRAND["volt"])
    bf = font("display", int(58 * u)); bw = int(bf.getlength(label) + 120 * u); bh = int(120 * u)
    bx, by = W / 2, f(o, "y", 0.78) * H
    click = 1.0; pressed = 1 - 0.08 * math.sin(clamp((t - click) / 0.2) * math.pi)
    a = env(t, d, 0.15, 0.25)
    btn = blank(bw, bh); im, dr = draw_on(btn)
    done = t > click + 0.15
    dr.rounded_rectangle([0, 0, bw - 1, bh - 1], radius=bh // 2, fill=((80, 220, 120) if done else col) + (255,))
    dr.text((bw / 2, bh / 2), ("✓ " if False else "") + label, font=bf, fill=BRAND["ink"] + (255,), anchor="mm")
    out = over_center(img.copy(), rgba_transform(np.array(im), pressed * (0.8 + 0.2 * ease_out_back(t / 0.3))), bx, by, a)
    if t > click:  # ripple
        rp = clamp((t - click) / 0.5); lay = blank(W, H); im2, dr2 = draw_on(lay); r = bw * 0.5 + rp * 120 * u
        dr2.rounded_rectangle([bx - r, by - bh / 2 - rp * 60 * u, bx + r, by + bh / 2 + rp * 60 * u], radius=int(bh / 2 + rp * 60 * u),
                              outline=col + (int(255 * (1 - rp)),), width=max(2, int(6 * u)))
        out = over(out, np.array(im2), 0, 0, a)
    sx, sy = W * 0.85, H * 0.95; mv = ease_in_out(clamp((t - 0.2) / (click - 0.2)))
    px, py = sx + (bx + bw * 0.15 - sx) * mv, sy + (by + 10 * u - sy) * mv
    s = 1.0 * u * (0.85 if abs(t - click) < 0.1 else 1)
    arrow = [(0, 0), (0, 60), (16, 46), (28, 72), (38, 67), (26, 42), (46, 42)]
    lay = blank(W, H); im3, dr3 = draw_on(lay)
    pts = [(px + x * s * 1.3, py + y * s * 1.3) for x, y in arrow]
    dr3.polygon(pts, fill=(255, 255, 255, 255), outline=(0, 0, 0, 255), width=max(2, int(4 * u)))
    return over(out, np.array(im3), 0, 0, a)


# ================================================================ batch 4
def _wrap(text, fnt, maxw):
    words, lines, cur = text.split(), [], ""
    for w_ in words:
        if fnt.getlength((cur + " " + w_).strip()) > maxw and cur: lines.append(cur); cur = w_
        else: cur = (cur + " " + w_).strip()
    return lines + [cur]


@effect("typewriter", "overlay", "Your line types out letter by letter at the lower third, with a blinking cursor",
        "text, y (0-1, default 0.72), font (mono|serif|bold)", 3.0)
def typewriter(img, t, d, o, ctx):
    W, H, u = ctx["W"], ctx["H"], U(ctx)
    text = o.get("text", "Build in public. Every day."); role = o.get("font", "mono")
    fn = font(role, int(58 * u)); lines = _wrap(text, fn, W * 0.84)
    n = int(len(text) * clamp((t - 0.1) / max(0.4, len(text) * 0.05))); a = env(t, d, 0.01, 0.25)
    lay = blank(W, H); im, dr = draw_on(lay); y = f(o, "y", 0.72) * H; left = n
    for i, l in enumerate(lines):
        seg = l[:max(0, left)]; left -= len(l) + 1
        cur = "_" if (left < 0 and seg != l or (i == len(lines) - 1 and int(t * 3) % 2 == 0)) and len(seg) < len(l) + 1 else ""
        dr.text((W / 2 - fn.getlength(l) / 2, y + i * 76 * u), seg + cur, font=fn, fill=(255, 255, 255, 255),
                stroke_width=int(5 * u), stroke_fill=(0, 0, 0, 255))
        if left < 0: break
    return over(img.copy(), np.array(im), 0, 0, a)


@effect("marker-word", "overlay", "A short line appears and a yellow marker swipes behind one key word",
        "text (the line), word (the word to mark), y (0-1, default 0.74)", 2.6)
def marker_word(img, t, d, o, ctx):
    W, H, u = ctx["W"], ctx["H"], U(ctx)
    text = o.get("text", "This took me 10 minutes"); key = o.get("word", text.split()[-2] if len(text.split()) > 1 else text)
    fn = font("bold", fit_size(text, "bold", int(W * 0.86), int(72 * u)))
    tw = fn.getlength(text); x0 = W / 2 - tw / 2; y = f(o, "y", 0.74) * H
    a = env(t, d, 0.15, 0.25)
    lay = blank(W, H); im, dr = draw_on(lay)
    i = text.find(key)
    if i >= 0:
        kx0 = x0 + fn.getlength(text[:i]); kx1 = kx0 + fn.getlength(key)
        p = ease_out_cubic((t - 0.35) / 0.35); asc = fn.getbbox("Hg")
        if p > 0:
            dr.polygon([(kx0 - 12 * u, y + asc[1] + 2 * u), (kx0 - 12 * u + (kx1 - kx0 + 24 * u) * p, y + asc[1] - 4 * u),
                        (kx0 - 12 * u + (kx1 - kx0 + 24 * u) * p, y + asc[3] + 6 * u), (kx0 - 12 * u, y + asc[3] + 10 * u)],
                       fill=BRAND["volt"] + (255,))
    marked = i >= 0 and t > 0.35
    if not marked:
        dr.text((x0, y), text, font=fn, fill=(255, 255, 255, 255), stroke_width=int(5 * u), stroke_fill=(0, 0, 0, 255))
    else:  # draw the line in three pieces so the marked word has no white outline
        pre, post = text[:i], text[i + len(key):]
        dr.text((x0, y), pre, font=fn, fill=(255, 255, 255, 255), stroke_width=int(5 * u), stroke_fill=(0, 0, 0, 255))
        dr.text((kx1, y), post, font=fn, fill=(255, 255, 255, 255), stroke_width=int(5 * u), stroke_fill=(0, 0, 0, 255))
        dr.text((kx0, y), key, font=fn, fill=BRAND["ink"] + (255,))
    return over(img.copy(), np.array(im), 0, 0, a)


@effect("cross-out", "overlay", "A word lands, then a red line slashes through it (for myths and wrong answers)",
        "text, color (line hex), y (0-1, default 0.13)", 2.0)
def cross_out(img, t, d, o, ctx):
    W, H, u = ctx["W"], ctx["H"], U(ctx)
    text = o.get("text", "10 HOURS").upper(); col = hexcol(o.get("color"), BRAND["red"])
    tx = text_rgba(text, "display", fit_size(text, "display", int(W * 0.8), int(200 * u)), (255, 255, 255), int(7 * u), BRAND["ink"])
    a = env(t, d, 0.01, 0.25); s = 1.3 - 0.3 * ease_out_cubic(t / 0.2)
    out = over_center(img.copy(), rgba_transform(tx, s), W / 2, f(o, "y", 0.13) * H, a)
    p = ease_out_cubic((t - 0.5) / 0.25)
    if p > 0:
        h, w = tx.shape[:2]; cx, cy = W / 2, f(o, "y", 0.13) * H
        x0, y0 = cx - w * 0.52, cy + h * 0.15; x1, y1 = cx + w * 0.52, cy - h * 0.15
        lay = blank(W, H); im, dr = draw_on(lay)
        dr.line([(x0, y0), (x0 + (x1 - x0) * p, y0 + (y1 - y0) * p)], fill=col + (255,), width=max(4, int(22 * u)))
        out = over(out, np.array(im), 0, 0, a)
    return out


@effect("vhs", "look", "Retro tape look: colour bleed, tracking wobble, scan lines and a PLAY stamp",
        "text (corner stamp, default PLAY)", 3.0)
def vhs(img, t, d, o, ctx):
    W, H, u = ctx["W"], ctx["H"], U(ctx)
    k = env(t, d, 0.15, 0.15); x = img.copy()
    sh = int(9 * u * k)
    x[..., 0] = np.roll(img[..., 0], sh, 1); x[..., 2] = np.roll(img[..., 2], -sh // 2, 1)
    x = cv2.GaussianBlur(x, (0, 0), 1.2 * u + 0.2)
    rng = random.Random(int(ctx["time"] * 30))
    ty = int((ctx["time"] * 0.4 % 1) * H); band = int(40 * u)
    x[ty:ty + band] = np.roll(x[ty:ty + band], int(rng.uniform(-30, 30) * u * k), 1)
    lines = np.ones((H, 1, 1), np.float32); lines[::max(2, int(4 * u))] = 1 - 0.18 * k
    x = np.clip(x.astype(np.float32) * lines * [1.02, 0.98, 1.06], 0, 255).astype(np.uint8)
    tag = o.get("text", "PLAY")
    tx = text_rgba(tag, "mono", int(52 * u), (240, 240, 240), int(3 * u), (0, 0, 0))
    over(x, tx, int(50 * u), int(60 * u), k)
    secs = int(ctx["time"]); stamp = text_rgba(f"DEC 05 2026  00:{secs // 60:02d}:{secs % 60:02d}", "mono", int(40 * u), (240, 240, 240), int(3 * u), (0, 0, 0))
    return over(x, stamp, int(50 * u), int(H - 160 * u), k)


@effect("duotone", "look", "Pop-art two-colour map: shadows ink, highlights yellow (or any two colours)",
        "dark (hex), light (hex), mix (0-1)", 2.5)
def duotone(img, t, d, o, ctx):
    k = f(o, "mix", 1.0) * env(t, d, 0.2, 0.2)
    dark = np.array(hexcol(o.get("dark"), BRAND["ink"]), np.float32); light = np.array(hexcol(o.get("light"), BRAND["volt"]), np.float32)
    g = (cv2.cvtColor(img, cv2.COLOR_RGB2GRAY).astype(np.float32) / 255)[..., None]
    g = np.clip((g - 0.15) * 1.4, 0, 1)
    duo = dark + (light - dark) * g
    return (img * (1 - k) + duo * k).astype(np.uint8)


@effect("mirror", "look", "Left half reflects onto the right for a symmetric, surreal look", "side (left|right)", 2.0)
def mirror(img, t, d, o, ctx):
    W = ctx["W"]; out = img.copy(); h = W // 2
    if o.get("side", "left") == "left": out[:, W - h:] = img[:, :h][:, ::-1]
    else: out[:, :h] = img[:, W - h:][:, ::-1]
    return out


@effect("spin-in", "transition", "The new shot spins and zooms in from small. Put it at the start of a cut",
        "turns (default 0.25)", 0.5)
def spin_in(img, t, d, o, ctx):
    W, H = ctx["W"], ctx["H"]; p = ease_out_cubic(t / d)
    if p >= 0.999: return img
    s = 0.3 + 0.7 * p; ang = (1 - p) * 360 * f(o, "turns", 0.25)
    M = cv2.getRotationMatrix2D((W / 2, H / 2), ang, s)
    bg = cv2.GaussianBlur(cv2.resize(img, (W // 8, H // 8)), (0, 0), 3); bg = cv2.resize(bg, (W, H))
    return cv2.warpAffine(img, M, (W, H), dst=bg, borderMode=cv2.BORDER_TRANSPARENT)


@effect("swipe-up", "transition", "Feed-style swipe: the frame flies up and the shot snaps back in from below",
        "", 0.45)
def swipe_up(img, t, d, o, ctx):
    H = ctx["H"]; p = t / d
    dy = -H * ease_in_out(p / 0.5) if p < 0.5 else H * (1 - ease_out_cubic((p - 0.5) / 0.5))
    out = cv2.GaussianBlur(cv2.resize(img, (img.shape[1] // 8, H // 8)), (0, 0), 2)
    out = (cv2.resize(out, (img.shape[1], H)) * 0.55).astype(np.uint8); dy = int(dy)
    if dy <= 0: out[:H + dy] = img[-dy:]
    else: out[dy:] = img[:H - dy]
    return out


@effect("notification", "overlay", "A phone-style notification drops from the top with an app name, title and line",
        "text (message), title, app (default ameetbuilds)", 2.8)
def notification(img, t, d, o, ctx):
    W, H, u = ctx["W"], ctx["H"], U(ctx)
    app = o.get("app", "ameetbuilds"); title = o.get("title", "New follower"); msg = o.get("text", "Your reel just crossed 100K views")
    cw, ch = int(W * 0.9), int(200 * u)
    card = blank(cw, ch); im, dr = draw_on(card)
    dr.rounded_rectangle([0, 0, cw - 1, ch - 1], radius=int(44 * u), fill=(245, 245, 247, 242))
    dr.rounded_rectangle([int(30 * u), int(34 * u), int(110 * u), int(114 * u)], radius=int(20 * u), fill=BRAND["ink"] + (255,))
    dr.text((int(70 * u), int(74 * u)), "a", font=font("display", int(54 * u)), fill=BRAND["volt"] + (255,), anchor="mm")
    dr.text((int(136 * u), int(34 * u)), app.upper(), font=font("bold", int(26 * u)), fill=(120, 120, 128, 255))
    dr.text((cw - int(36 * u), int(34 * u)), "now", font=font("body", int(26 * u)), fill=(120, 120, 128, 255), anchor="ra")
    dr.text((int(136 * u), int(70 * u)), title, font=font("bold", int(40 * u)), fill=(20, 20, 24, 255))
    mf = font("body", int(34 * u)); line = _wrap(msg, mf, cw - 170 * u)[0]
    dr.text((int(136 * u), int(122 * u)), line, font=mf, fill=(60, 60, 68, 255))
    p = ease_out_back(t / 0.4, 1.2); q = ease_in_out((t - (d - 0.35)) / 0.35)
    y = -ch + (ch + 90 * u) * p - (ch + 120 * u) * q
    return over(img.copy(), np.array(im), int((W - cw) / 2), int(y))


@effect("emoji-float", "person", "Emojis float up behind you and fade (fire, rocket, sparkles by default)",
        "text (emojis, default 🔥🚀✨), count (default 18)", 3.0)
def emoji_float(img, t, d, o, ctx):
    W, H, u = ctx["W"], ctx["H"], U(ctx)
    st = ctx["state"]; ems = list(o.get("text", "🔥🚀✨")); n = int(f(o, "count", 18))
    if "ef" not in st:
        from PIL import Image, ImageDraw, ImageFont
        import os
        path = os.path.expandvars(r"%WINDIR%\Fonts\seguiemj.ttf")
        sprites = []
        for e in ems:
            try:
                fnt = ImageFont.truetype(path, 109); im = Image.new("RGBA", (150, 150), (0, 0, 0, 0))
                ImageDraw.Draw(im).text((75, 75), e, font=fnt, embedded_color=True, anchor="mm"); sprites.append(np.array(im))
            except OSError:
                sprites.append(text_rgba(e, "bold", 100, BRAND["volt"]))
        rng = np.random.default_rng(3)
        st["ef"] = (sprites, rng.uniform(0.05, 0.95, n), rng.uniform(0, d * 0.6, n), rng.uniform(0.6, 1.2, n), rng.integers(0, len(sprites), n))
    sprites, xs, t0s, sc, which = st["ef"]
    lay = blank(W, H)
    for x, t0, s, w in zip(xs, t0s, sc, which):
        lt = t - t0
        if lt < 0: continue
        y = H * 1.05 - lt * H * 0.45 * s
        a = clamp(lt / 0.2) * clamp(1 - (lt - 1.2) / 0.6)
        sp = rgba_transform(sprites[w], s * u * 1.1, math.sin(lt * 3 + x * 9) * 15)
        over_center(lay, sp, x * W + math.sin(lt * 2 + x * 7) * 30 * u, y, a)
    return over(img.copy(), lay, 0, 0, env(t, d, 0.01, 0.3), mask=1 - person(ctx))


@effect("price-tag", "overlay", "A price tag swings in on a string and settles beside you",
        "text (price, default ₹0), sub (small line, default FREE TOOL), side (left|right), y (0-1, default 0.42)", 2.6)
def price_tag(img, t, d, o, ctx):
    W, H, u = ctx["W"], ctx["H"], U(ctx)
    price = o.get("text", "₹0"); sub = o.get("sub", "FREE TOOL").upper()
    tw, th = int(300 * u), int(190 * u)
    card = blank(tw + int(60 * u), th + int(20 * u)); im, dr = draw_on(card)
    ox = int(60 * u)
    dr.polygon([(ox, int(10 * u)), (ox + tw, int(10 * u)), (ox + tw, th + int(10 * u)), (ox, th + int(10 * u)), (int(6 * u), th // 2 + int(10 * u))],
               fill=BRAND["volt"] + (255,))
    dr.ellipse([int(34 * u), th // 2, int(54 * u), th // 2 + int(20 * u)], fill=(0, 0, 0, 0))
    dr.text((ox + tw / 2, int(80 * u)), price, font=font("display", int(96 * u)), fill=BRAND["ink"] + (255,), anchor="mm")
    dr.text((ox + tw / 2, int(160 * u)), sub, font=font("mono", int(32 * u)), fill=BRAND["ink"] + (255,), anchor="mm")
    swing = 25 * math.exp(-3 * t) * math.cos(t * 9)
    p = ease_out_back(t / 0.35, 1.4); a = env(t, d, 0.05, 0.25)
    right = o.get("side", "right") != "left"
    rot = rgba_transform(np.array(im), max(0.05, p), swing + (-8 if right else 8))
    return over_center(img.copy(), rot, W * (0.78 if right else 0.22), f(o, "y", 0.42) * H, a)


@effect("timer", "overlay", "A countdown ring drains with the seconds left in the middle",
        "from (seconds shown, default effect length), x, y (0-1, default 0.82, 0.14)", 5.0)
def timer(img, t, d, o, ctx):
    W, H, u = ctx["W"], ctx["H"], U(ctx)
    total = f(o, "from", d); left = max(0.0, total * (1 - t / d))
    r = int(110 * u); s = 2 * r + int(30 * u)
    ring = blank(s, s); im, dr = draw_on(ring); c = s / 2; lw = max(4, int(18 * u))
    dr.ellipse([c - r, c - r, c + r, c + r], fill=(14, 14, 16, 210), outline=(60, 60, 70, 255), width=lw)
    dr.arc([c - r, c - r, c + r, c + r], -90, -90 + 360 * (left / total), fill=(BRAND["red"] if left < 3 else BRAND["volt"]) + (255,), width=lw)
    dr.text((c, c), f"{math.ceil(left)}", font=font("display", int(110 * u)), fill=(255, 255, 255, 255), anchor="mm")
    a = env(t, d, 0.15, 0.2); pop = ease_out_back(t / 0.3, 1.6)
    return over_center(img.copy(), rgba_transform(np.array(im), max(0.05, pop)), f(o, "x", 0.82) * W, f(o, "y", 0.14) * H, a)


@effect("quote-card", "overlay", "A quote card rises at the bottom: big quote mark, your line in serif, the name under it",
        "text (quote), name (default @ameetbuilds), y (0-1, default 0.76)", 3.5)
def quote_card(img, t, d, o, ctx):
    W, H, u = ctx["W"], ctx["H"], U(ctx)
    q = o.get("text", "Ideas are cheap. Shipping is everything."); name = o.get("name", BRAND["handle"])
    cw = int(W * 0.86); sf = font("serif", int(60 * u)); lines = _wrap(q, sf, cw - 120 * u)
    ch = int(150 * u + len(lines) * 74 * u + 60 * u)
    card = blank(cw, ch); im, dr = draw_on(card)
    dr.rounded_rectangle([0, 0, cw - 1, ch - 1], radius=int(32 * u), fill=(250, 247, 240, 245))
    dr.text((int(44 * u), int(10 * u)), "“", font=font("serif", int(190 * u)), fill=BRAND["volt"] + (255,))
    for i, l in enumerate(lines):
        dr.text((int(60 * u), int(120 * u + i * 74 * u)), l, font=sf, fill=BRAND["ink"] + (255,))
    dr.text((int(60 * u), ch - int(70 * u)), "— " + name, font=font("bold", int(36 * u)), fill=(110, 110, 118, 255))
    p = ease_out_cubic(t / 0.45); a = env(t, d, 0.1, 0.3)
    return over_center(img.copy(), np.array(im), W / 2, f(o, "y", 0.76) * H + (1 - p) * 140 * u, a)


@effect("bg-zoom", "person", "The room pushes in and blurs while you stay put, like a dolly zoom",
        "zoom (default 1.35), blur (default 6)", 2.5)
def bg_zoom(img, t, d, o, ctx):
    u = U(ctx); k = ease_in_out(clamp(t / (d * 0.7))) * (1 - ease_in_out((t - (d - 0.3)) / 0.3))
    m = person(ctx); z = 1 + (f(o, "zoom", 1.35) - 1) * k
    clean = img
    if k > 0.01:  # paint the person out of the room first, so no giant ghost of you shows behind
        W, H = ctx["W"], ctx["H"]; sw, sh = W // 4, H // 4
        hole = cv2.dilate((cv2.resize(m, (sw, sh)) > 0.2).astype(np.uint8), np.ones((9, 9), np.uint8))
        small = cv2.inpaint(cv2.resize(img, (sw, sh)), hole * 255, 7, cv2.INPAINT_TELEA)
        fill = cv2.GaussianBlur(cv2.resize(small, (W, H)), (0, 0), 6 * u)
        hm = cv2.GaussianBlur(cv2.resize(hole.astype(np.float32), (W, H)), (0, 0), 4 * u)[..., None]
        clean = (img * (1 - hm) + fill * hm).astype(np.uint8)
    bg = zoom(clean, z, 0.5, 0.4)
    b = f(o, "blur", 6) * u * k
    if b > 0.5: bg = cv2.GaussianBlur(bg, (0, 0), b)
    mm = m[..., None]
    return (img * mm + bg * (1 - mm)).astype(np.uint8)


@effect("neon-word", "person", "A neon sign word flickers on behind you and hums with a soft glow",
        "text, color (hex, default hot pink), y (0-1, default 0.18)", 3.0)
def neon_word(img, t, d, o, ctx):
    W, H, u = ctx["W"], ctx["H"], U(ctx)
    text = o.get("text", "build"); col = hexcol(o.get("color"), (255, 70, 170))
    fn = font("serif", fit_size(text, "serif", int(W * 0.8), int(260 * u)))
    lay = blank(W, H); im, dr = draw_on(lay); y = f(o, "y", 0.18) * H
    dr.text((W / 2, y), text, font=fn, fill=(255, 235, 245, 255), anchor="mm", stroke_width=int(4 * u), stroke_fill=col + (255,))
    core = np.array(im)
    glow = cv2.GaussianBlur(core, (0, 0), 22 * u); glow[..., :3] = col
    flick = 1.0 if t > 0.6 else (1.0 if int(t * 25) % 3 else 0.15)
    hum = 0.9 + 0.1 * math.sin(t * 40)
    a = env(t, d, 0.02, 0.3) * flick * hum
    room = (img.astype(np.float32) * (1 - 0.35 * env(t, d, 0.2, 0.3))).astype(np.uint8)
    out = over(room, glow, 0, 0, a * 0.9); out = over(out, core, 0, 0, a)
    m = person(ctx)[..., None]
    return (img * m + out * (1 - m)).astype(np.uint8)


from . import effects_more  # noqa: E402,F401  (registers batch 5)
from . import effects_extra  # noqa: E402,F401  (registers batch 6)
from . import effects_looks  # noqa: E402,F401  (registers batch 7)
