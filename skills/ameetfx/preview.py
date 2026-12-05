"""Render a short labelled preview of each effect, a montage and a contact sheet.

  python preview.py SOURCE.mp4 [--kinds camera,look,overlay,transition,person] [--only a,b] [--width 540]
Writes out/previews/<effect>.mp4, out/previews/_montage.mp4 and out/previews/_sheet.jpg
"""
import argparse, os, subprocess, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import cv2, numpy as np
from ameetfx import REGISTRY, Job, render
from ameetfx.core import FFMPEG, BRAND, over, text_rgba, probe
from ameetfx.effects import effect

DEMO = {  # options that show each effect off
    "snap-zoom": {"zoom": "1.4"}, "grade": {"look": "blueprint"},
    "hazard-tape": {"text": "WORK IN PROGRESS"}, "terminal": {"text": "claude build my-reel", "done": "> shipped in 4.2s"},
    "counter": {"from": "₹0", "to": "₹45,000", "text": "first salary"}, "blueprint": {"text": "reel v2 / 60s"},
    "word-behind": {"text": "BUILD"}, "pop-caption": {"text": "ZERO CODE"}, "arrow-point": {"text": "new jacket?"},
    "grid-room": {"text": "the build plan"}, "letterbox": {"text": "chapter 1 · the idea"}, "marker-word": {"text": "This took me 10 minutes", "word": "10 minutes"}, "chat-bubble": {"text": "Done. Your reel is ready to post."}, "ticker": {"text": "NEW AI TOOL DAILY|@ameetbuilds|ameetpandey.com"}, "sticker-cut": {"text": "SHIP"},
}

@effect("_label", "internal", "preview label")
def _label(img, t, d, o, ctx):
    u = ctx["W"] / 1080
    tag = text_rgba(o["text"], "mono", int(40 * u), BRAND["ink"], 0, pad=int(14 * u))
    bg = tag.copy(); bg[..., :3] = BRAND["volt"]; bg[..., 3] = 255
    out = over(img.copy(), bg, int(24 * u), int(24 * u)); return over(out, tag, int(24 * u), int(24 * u))

def main():
    ap = argparse.ArgumentParser(); ap.add_argument("src")
    ap.add_argument("--kinds", default="camera,look,overlay,transition"); ap.add_argument("--only", default="")
    ap.add_argument("--width", type=int, default=540); ap.add_argument("--out", default="out/previews")
    a = ap.parse_args(); os.makedirs(a.out, exist_ok=True)
    kinds = a.kinds.split(","); only = [x for x in a.only.split(",") if x]
    names = [n for n, e in REGISTRY.items() if (n in only if only else e.kind in kinds)]
    _, _, _, dur = probe(a.src); clips, thumbs = [], []
    for i, n in enumerate(names):
        e = REGISTRY[n]; lead = 0.4; length = max(2.4, e.default_dur + 0.9)
        t0 = (i * 3.1) % max(1, dur - length - 0.1)
        jobs = [Job(n, t0 + lead, e.default_dur, DEMO.get(n, {})), Job("_label", t0, length, {"text": n})]
        dst = os.path.join(a.out, f"{n}.mp4"); print("render", n)
        render(a.src, dst, jobs, width=a.width, t0=t0, t1=t0 + length, fps=30, crf=23, log=None)
        clips.append(dst)
        cap = cv2.VideoCapture(dst); cap.set(cv2.CAP_PROP_POS_MSEC, (lead + e.default_dur * 0.55) * 1000)
        ok, fr = cap.read(); cap.release()
        if ok: thumbs.append(cv2.resize(fr, (270, int(270 * fr.shape[0] / fr.shape[1]))))
    lst = os.path.join(a.out, "_list.txt")
    with open(lst, "w") as fh: fh.writelines(f"file '{os.path.abspath(c)}'\n" for c in clips)
    subprocess.run([FFMPEG, "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", lst, "-an", "-c:v", "libx264",
                    "-crf", "23", "-pix_fmt", "yuv420p", os.path.join(a.out, "_montage.mp4")], check=True)
    cols = 5; rows = [thumbs[i:i + cols] for i in range(0, len(thumbs), cols)]
    blank = np.zeros_like(thumbs[0]); rows[-1] += [blank] * (cols - len(rows[-1]))
    cv2.imwrite(os.path.join(a.out, "_sheet.jpg"), np.vstack([np.hstack(r) for r in rows]), [cv2.IMWRITE_JPEG_QUALITY, 85])
    print("done:", len(clips), "previews")

if __name__ == "__main__": main()
