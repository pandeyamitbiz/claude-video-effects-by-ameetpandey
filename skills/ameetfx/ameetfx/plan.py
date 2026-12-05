"""Turn a chat-style effect list into jobs.

  /snap-zoom 0:02  /word-behind 0:03-0:05 BUILD  /confetti 7.5 text="WE SHIPPED"  /signoff end

Each effect starts with /name. After it, in any order:
  a time      0:03 | 3 | 3.2s | 00:00:03.5 | start | end      (when it starts)
  a range     0:03-0:05 | 3-5.5                                (start and length)
  key=value   options from `python fx.py --list` (quote values with spaces)
  free words  become the text option ("BUILD", "ship it today")
An effect with no time follows the previous one (or starts at 0).
"""
from __future__ import annotations

import re
import shlex

from .core import Job
from .effects import REGISTRY

_T = r"(?:\d+:)?\d+:\d+(?:\.\d+)?|\d+(?:\.\d+)?s?"
ALIASES = {"zoom": "snap-zoom", "punch": "snap-zoom", "stamp": "shipped-stamp", "tape": "hazard-tape",
           "end-card": "signoff", "outro": "signoff", "behind": "word-behind", "sticker": "sticker-cut",
           "321": "countdown", "before-after": "wipe-compare", "checklist": "task-list", "follow": "follow-tap"}


def secs(s: str) -> float:
    s = s.strip().rstrip("s")
    parts = [float(p) for p in s.split(":")]
    v = 0.0
    for p in parts: v = v * 60 + p
    return v


def resolve(name: str) -> str:
    n = name.lower().strip().lstrip("/")
    n = ALIASES.get(n, n)
    if n in REGISTRY and not n.startswith("_"): return n
    import difflib
    names = [k for k in REGISTRY if not k.startswith("_")] + list(ALIASES)
    close = [ALIASES.get(c, c) for c in difflib.get_close_matches(n, names, 1, 0.6)]
    raise ValueError(f"unknown effect /{name}" + (f" (did you mean /{close[0]}?)" if close else "") +
                     ". See: python fx.py --list")


def parse_plan(text: str, duration: float | None = None) -> list[Job]:
    chunks = [c for c in re.split(r"(?:^|\s)/(?=[a-z0-9])", " " + text.strip(), flags=re.I) if c.strip()]
    jobs, cursor = [], 0.0
    for ch in chunks:
        toks = shlex.split(ch, posix=True)
        name = resolve(toks[0]); eff = REGISTRY[name]
        start, dur, opts, words = None, None, {}, []
        for tk in toks[1:]:
            low = tk.lower()
            if "=" in tk and not tk.startswith("="):
                k, _, v = tk.partition("="); opts[k] = v
            elif start is None and re.fullmatch(rf"({_T})-({_T})", low):
                a, b = re.fullmatch(rf"({_T})-({_T})", low).groups(); start, dur = secs(a), max(0.1, secs(b) - secs(a))
            elif start is None and re.fullmatch(rf"(?:at)?({_T})", low):
                start = secs(re.fullmatch(rf"(?:at)?({_T})", low).group(1))
            elif start is None and low in ("start", "begin"):
                start = 0.0
            elif start is None and low in ("end", "outro") and duration:
                start = max(0.0, duration - (dur or eff.default_dur))
            elif low in ("at", "from"):
                continue
            else:
                words.append(tk)
        if words and "text" not in opts: opts["text"] = " ".join(words)
        if start is None: start = cursor
        dur = dur or float(opts.pop("dur", eff.default_dur))
        jobs.append(Job(name, start, dur, opts)); cursor = start + dur
    return jobs


def describe(jobs: list[Job]) -> str:
    return "\n".join(f"{j.start:6.2f}s +{j.dur:.2f}s  /{j.name}  " + " ".join(f"{k}={v!r}" for k, v in j.opts.items())
                     for j in jobs)
