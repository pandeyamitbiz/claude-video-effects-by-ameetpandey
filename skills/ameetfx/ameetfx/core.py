"""ameetfx core: frame I/O through ffmpeg, easing, text, compositing, person matte.

Original code for ameetbuilds (ameetpandey.com, instagram.com/ameetbuilds).
Needs: ffmpeg on PATH, numpy, opencv-python, pillow.
"""
from __future__ import annotations

import json
import math
import os
import subprocess
from dataclasses import dataclass, field
from functools import lru_cache

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont

# ---------------------------------------------------------------- tools
def _find_ffmpeg():
    """ffmpeg on PATH, else the static build from the imageio-ffmpeg pip package (cloud sandboxes)."""
    import shutil
    exe = shutil.which("ffmpeg")
    if exe: return exe
    try:
        import imageio_ffmpeg
        return imageio_ffmpeg.get_ffmpeg_exe()
    except ImportError:
        raise SystemExit("ffmpeg not found. Install it, or: pip install imageio-ffmpeg")

FFMPEG = _find_ffmpeg()

# ---------------------------------------------------------------- brand
BRAND = {
    "ink": (14, 14, 16),
    "paper": (246, 243, 236),
    "volt": (255, 212, 0),       # signature yellow
    "blue": (47, 107, 255),      # blueprint blue
    "red": (240, 64, 52),
    "handle": "@ameetbuilds",
    "site": "ameetpandey.com",
}

# ---------------------------------------------------------------- easing
def clamp(x, a=0.0, b=1.0):
    return a if x < a else b if x > b else x

def ease_out_cubic(x):
    x = clamp(x); return 1 - (1 - x) ** 3

def ease_in_out(x):
    x = clamp(x); return x * x * (3 - 2 * x)

def ease_out_back(x, s=1.7):
    x = clamp(x) - 1; return 1 + x * x * ((s + 1) * x + s)

def ease_out_elastic(x):
    x = clamp(x)
    if x in (0, 1): return x
    return 2 ** (-10 * x) * math.sin((x * 10 - 0.75) * (2 * math.pi) / 3) + 1

def env(t, d, fade_in=0.15, fade_out=0.15):
    """0..1 envelope: ramps in at the start and out at the end of an effect."""
    a = clamp(t / fade_in) if fade_in > 0 else 1
    b = clamp((d - t) / fade_out) if fade_out > 0 else 1
    return min(a, b)

# ---------------------------------------------------------------- fonts
FONT_DIRS = [os.path.join(os.path.dirname(__file__), "..", "fonts"), os.path.expandvars(r"%WINDIR%\Fonts"),
             "/usr/share/fonts/truetype/dejavu", "/usr/share/fonts/truetype/liberation", "/usr/share/fonts/TTF",
             "/usr/share/fonts", "/Library/Fonts", "/System/Library/Fonts/Supplemental"]
FONT_ROLES = {  # role -> candidates (first found wins). Drop OFL fonts in video_effects/fonts to override.
    "display": ["Anton-Regular.ttf", "seguibl.ttf", "impact.ttf", "DejaVuSans-Bold.ttf", "LiberationSans-Bold.ttf"],
    "bold": ["Inter-Bold.ttf", "segoeuib.ttf", "arialbd.ttf", "DejaVuSans-Bold.ttf", "LiberationSans-Bold.ttf"],
    "body": ["Inter-Regular.ttf", "segoeui.ttf", "arial.ttf", "DejaVuSans.ttf", "LiberationSans-Regular.ttf"],
    "mono": ["JetBrainsMono-Bold.ttf", "consolab.ttf", "cour.ttf", "DejaVuSansMono-Bold.ttf", "LiberationMono-Bold.ttf"],
    "serif": ["PlayfairDisplay-Italic.ttf", "georgiaz.ttf", "georgiai.ttf", "DejaVuSerif-BoldItalic.ttf", "LiberationSerif-BoldItalic.ttf"],
}

@lru_cache(maxsize=64)
def font(role: str, size: int) -> ImageFont.FreeTypeFont:
    for name in FONT_ROLES.get(role, [role]):
        for d in FONT_DIRS:
            p = os.path.join(d, name)
            if os.path.exists(p):
                return ImageFont.truetype(p, size)
    return ImageFont.load_default()

@lru_cache(maxsize=256)
def text_rgba(text: str, role: str, size: int, color=(255, 255, 255), stroke=0,
              stroke_color=(0, 0, 0), pad=8) -> np.ndarray:
    """Render text to a tight RGBA numpy image (cached)."""
    f = font(role, size)
    l, t, r, b = f.getbbox(text, stroke_width=stroke)
    w, h = r - l + pad * 2, b - t + pad * 2
    im = Image.new("RGBA", (max(1, w), max(1, h)), (0, 0, 0, 0))
    ImageDraw.Draw(im).text((pad - l, pad - t), text, font=f, fill=tuple(color) + (255,),
                            stroke_width=stroke, stroke_fill=tuple(stroke_color) + (255,))
    return np.array(im)

def fit_size(text, role, max_w, start):
    s = start
    while s > 10:
        l, _, r, _ = font(role, s).getbbox(text)
        if r - l <= max_w: return s
        s = int(s * 0.92)
    return s

# ---------------------------------------------------------------- compositing
def over(dst: np.ndarray, src: np.ndarray, x: int, y: int, alpha: float = 1.0, mask=None):
    """Alpha-composite RGBA `src` onto RGB `dst` at top-left (x, y), in place."""
    H, W = dst.shape[:2]; h, w = src.shape[:2]
    x0, y0, x1, y1 = max(0, x), max(0, y), min(W, x + w), min(H, y + h)
    if x0 >= x1 or y0 >= y1 or alpha <= 0: return dst
    s = src[y0 - y:y1 - y, x0 - x:x1 - x]
    a = s[..., 3:4].astype(np.float32) / 255.0 * alpha
    if mask is not None: a = a * mask[y0:y1, x0:x1, None]
    roi = dst[y0:y1, x0:x1, :3].astype(np.float32)
    dst[y0:y1, x0:x1, :3] = (roi * (1 - a) + s[..., :3].astype(np.float32) * a).astype(np.uint8)
    if dst.shape[2] == 4:  # RGBA target: grow its alpha too
        da = dst[y0:y1, x0:x1, 3:4].astype(np.float32) / 255.0
        dst[y0:y1, x0:x1, 3:4] = ((da + a * (1 - da)) * 255).astype(np.uint8)
    return dst

def over_center(dst, src, cx, cy, alpha=1.0, mask=None):
    h, w = src.shape[:2]
    return over(dst, src, int(cx - w / 2), int(cy - h / 2), alpha, mask)

def rgba_transform(src: np.ndarray, scale=1.0, angle=0.0) -> np.ndarray:
    if scale <= 0.01: return np.zeros((1, 1, 4), np.uint8)
    h, w = src.shape[:2]
    if scale != 1.0:
        src = cv2.resize(src, (max(1, int(w * scale)), max(1, int(h * scale))), interpolation=cv2.INTER_LINEAR)
    if angle:
        h, w = src.shape[:2]
        M = cv2.getRotationMatrix2D((w / 2, h / 2), angle, 1.0)
        c, s = abs(M[0, 0]), abs(M[0, 1])
        nw, nh = int(h * s + w * c), int(h * c + w * s)
        M[0, 2] += nw / 2 - w / 2; M[1, 2] += nh / 2 - h / 2
        src = cv2.warpAffine(src, M, (nw, nh), flags=cv2.INTER_LINEAR, borderValue=(0, 0, 0, 0))
    return src

def blank(w, h):
    return np.zeros((h, w, 4), np.uint8)

def draw_on(rgba: np.ndarray):
    im = Image.fromarray(rgba, "RGBA"); return im, ImageDraw.Draw(im)

def zoom(img, z, cx=0.5, cy=0.5):
    """Crop-zoom around normalised point (cx, cy). z >= 1."""
    if z <= 1.001: return img
    H, W = img.shape[:2]
    cw, ch = W / z, H / z
    x0 = clamp(cx * W - cw / 2, 0, W - cw); y0 = clamp(cy * H - ch / 2, 0, H - ch)
    M = np.float32([[z, 0, -x0 * z], [0, z, -y0 * z]])
    return cv2.warpAffine(img, M, (W, H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)

def shift(img, dx, dy):
    H, W = img.shape[:2]
    return cv2.warpAffine(img, np.float32([[1, 0, dx], [0, 1, dy]]), (W, H), borderMode=cv2.BORDER_REFLECT)

# ---------------------------------------------------------------- person matte + face
class Subject:
    """Lazy person matte (MODNet ONNX via OpenCV DNN) and face box (Haar cascade).

    Matte model: set AMEETFX_MATTE to a modnet.onnx path, or keep the Edits AI copy in
    %APPDATA%/Edits AI/cutout/modnet.onnx. Without a model, effects fall back to no-matte looks.
    """
    _net = None; _face = None

    @classmethod
    def model_path(cls):
        for p in [os.environ.get("AMEETFX_MATTE", ""),
                  os.path.join(os.path.dirname(__file__), "..", "models", "modnet.onnx"),
                  os.path.expandvars(r"%APPDATA%\Edits AI\cutout\modnet.onnx")]:
            if p and os.path.exists(p): return p
        return None

    @classmethod
    def available(cls):
        return cls.model_path() is not None

    @classmethod
    def matte(cls, img: np.ndarray) -> np.ndarray | None:
        """float32 HxW in 0..1, 1 = person."""
        if cls._net is None:
            p = cls.model_path()
            if not p: return None
            cls._net = cv2.dnn.readNetFromONNX(p)
        H, W = img.shape[:2]
        iw, ih = (288, 512) if H >= W else (512, 288)
        blob = cv2.dnn.blobFromImage(img, 1 / 127.5, (iw, ih), (127.5, 127.5, 127.5), swapRB=False)
        cls._net.setInput(blob)
        m = cls._net.forward()[0, 0]
        m = cv2.resize(m, (W, H), interpolation=cv2.INTER_LINEAR)
        return np.clip(m, 0, 1).astype(np.float32)

    @classmethod
    def face(cls, img: np.ndarray):
        """(cx, cy, size) in pixels of the largest face, or None."""
        H, W = img.shape[:2]; s = 360 / W
        small = cv2.resize(img, (360, int(H * s)))
        if cls._face is None:
            yunet = os.environ.get("AMEETFX_FACE") or os.path.join(os.path.dirname(__file__), "..", "models", "yunet.onnx")
            if hasattr(cv2, "FaceDetectorYN") and os.path.exists(yunet):
                cls._face = ("yunet", cv2.FaceDetectorYN.create(yunet, "", (360, int(H * s)), 0.7))
            elif hasattr(cv2, "CascadeClassifier"):
                cls._face = ("haar", cv2.CascadeClassifier(cv2.data.haarcascades + "haarcascade_frontalface_default.xml"))
            else:
                cls._face = ("matte", None)
        kind, det = cls._face
        if kind == "yunet":
            det.setInputSize((small.shape[1], small.shape[0]))
            _, fs = det.detect(cv2.cvtColor(small, cv2.COLOR_RGB2BGR))
            if fs is None or len(fs) == 0: return None
            x, y, w, h = max(fs[:, :4].tolist(), key=lambda f: f[2] * f[3])
            return ((x + w / 2) / s, (y + h / 2) / s, w / s)
        if kind == "haar":
            fs = det.detectMultiScale(cv2.cvtColor(small, cv2.COLOR_RGB2GRAY), 1.15, 5, minSize=(30, 30))
            if len(fs) == 0: return None
            x, y, w, h = max(fs, key=lambda f: f[2] * f[3])
            return ((x + w / 2) / s, (y + h / 2) / s, w / s)
        # No detector: estimate the head from the top of the person matte.
        m = cls.matte(img) if cls.available() else None
        if m is None: return None
        rows = np.where(m.max(1) > 0.5)[0]
        if len(rows) == 0: return None
        top = rows[0]; band = m[top:top + int(H * 0.12)] > 0.5
        xs = np.where(band.any(0))[0]
        if len(xs) == 0: return None
        w = (xs[-1] - xs[0]) * 0.9
        return (float(xs.mean()), top + w * 0.6, float(w))

# ---------------------------------------------------------------- video I/O
def probe(path):
    """(width, height, fps, duration) via OpenCV, so ffprobe is not needed."""
    cap = cv2.VideoCapture(path)
    W, H = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH)), int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
    fps = cap.get(cv2.CAP_PROP_FPS); n = cap.get(cv2.CAP_PROP_FRAME_COUNT); cap.release()
    if not W: raise SystemExit(f"cannot read video: {path}")
    if not fps or fps <= 0 or fps > 240: fps = 30.0
    return W, H, fps, (n / fps if n > 0 else 0.0)

@dataclass
class Job:
    name: str
    start: float
    dur: float
    opts: dict = field(default_factory=dict)

def render(src, dst, jobs: list[Job], width=None, t0=0.0, t1=None, fps=None, crf=18, log=print):
    """Decode src, run each frame through the active effects, encode dst with src audio."""
    from .effects import REGISTRY
    W0, H0, fps0, dur = probe(src)
    fps = fps or fps0
    W = width or W0; W -= W % 2; H = int(round(H0 * W / W0)); H -= H % 2
    t1 = dur if t1 is None else min(t1, dur)
    n = int((t1 - t0) * fps)
    dec = subprocess.Popen([FFMPEG, "-v", "error", "-ss", f"{t0}", "-t", f"{t1 - t0}", "-i", src,
                            "-vf", f"scale={W}:{H},fps={fps}", "-frames:v", str(n), "-f", "rawvideo", "-pix_fmt", "rgb24", "-"],
                           stdout=subprocess.PIPE)
    enc = subprocess.Popen([FFMPEG, "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24",
                            "-s", f"{W}x{H}", "-r", f"{fps}", "-i", "-", "-ss", f"{t0}", "-t", f"{t1 - t0}",
                            "-i", src, "-map", "0:v", "-map", "1:a?", "-c:v", "libx264", "-preset", "medium",
                            "-crf", str(crf), "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k",
                            "-shortest", "-movflags", "+faststart", dst], stdin=subprocess.PIPE)
    states = [dict() for _ in jobs]  # one cache per job, so two uses of an effect never share images or text
    for i in range(n):
        buf = dec.stdout.read(W * H * 3)
        if len(buf) < W * H * 3: break
        img = np.frombuffer(buf, np.uint8).reshape(H, W, 3).copy()
        t = t0 + i / fps
        ctx = {"W": W, "H": H, "fps": fps, "src": img, "time": t, "_matte": None, "state": None, "path": src}
        for j, st in zip(jobs, states):
            if j.start <= t < j.start + j.dur:
                ctx["state"] = st
                img = REGISTRY[j.name].fn(img, t - j.start, j.dur, j.opts, ctx)
        enc.stdin.write(np.ascontiguousarray(img, np.uint8).tobytes())
        if log and i % int(fps * 2) == 0: log(f"  {t:5.1f}s / {t1:.1f}s")
    enc.stdin.close(); enc.wait(); dec.stdout.close(); dec.wait()
    if enc.returncode != 0 or not os.path.exists(dst):
        raise SystemExit(f"ffmpeg failed to write {dst} (exit {enc.returncode})")
    return dst

def matte_of(ctx):
    """Cached matte of the ORIGINAL frame for this tick (None when no model)."""
    if ctx.get("_matte") is None:
        ctx["_matte"] = Subject.matte(ctx["src"]) if Subject.available() else False
    return ctx["_matte"] if ctx["_matte"] is not False else None

def face_of(ctx, every=0.2):
    """Smoothed face position, re-detected every `every` seconds."""
    st = ctx["state"]; t = ctx["time"]
    if "face_t" not in st or t - st["face_t"] >= every or t < st["face_t"]:
        f = Subject.face(ctx["src"]); st["face_t"] = t
        if f:
            old = st.get("face")
            st["face"] = f if old is None else tuple(o * 0.6 + n * 0.4 for o, n in zip(old, f))
    return st.get("face")
