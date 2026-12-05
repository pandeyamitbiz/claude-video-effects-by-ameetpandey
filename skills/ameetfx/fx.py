"""ameetfx command line.

  python fx.py --list
  python fx.py IN.mp4 OUT.mp4 --fx "snap-zoom@2.0" --fx "word-behind@3.1+2.5 text=SHIP color=#FFD400"
  python fx.py IN.mp4 OUT.mp4 --plan "/snap-zoom 0:02 /word-behind 0:03-0:05 SHIP /signoff end"

Each --fx is NAME@START[+DURATION] then optional key=value options (quote values with spaces:
text="SHIP IT"). Times are seconds in the input video. --width renders smaller drafts (e.g. 540).
"""
import argparse
import os
import shlex
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from ameetfx import REGISTRY, Job, render  # noqa: E402


def parse_fx(spec):
    parts = shlex.split(spec, posix=True)
    head, opts = parts[0], {}
    for p in parts[1:]:
        k, _, v = p.partition("=")
        opts[k.strip()] = v
    name, _, when = head.partition("@")
    if name not in REGISTRY:
        sys.exit(f"unknown effect '{name}'. Run: python fx.py --list")
    start, _, dur = when.partition("+")
    return Job(name, float(start or 0), float(dur) if dur else REGISTRY[name].default_dur, opts)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("input", nargs="?"); ap.add_argument("output", nargs="?")
    ap.add_argument("--fx", action="append", default=[], help="NAME@START[+DUR] key=val ...")
    ap.add_argument("--plan", help='chat style: "/snap-zoom 0:02 /word-behind 0:03-0:05 SHIP /signoff end"')
    ap.add_argument("--dry-run", action="store_true", help="print the parsed plan and stop")
    ap.add_argument("--list", action="store_true")
    ap.add_argument("--width", type=int); ap.add_argument("--from", dest="t0", type=float, default=0.0)
    ap.add_argument("--to", dest="t1", type=float)
    a = ap.parse_args()
    if a.list or not a.input:
        print("ameetfx by ameetbuilds - ameetpandey.com - instagram.com/ameetbuilds\n")
        for e in (e for e in REGISTRY.values() if not e.name.startswith("_")):
            print(f"{e.name:14} [{e.kind:10}] {e.default_dur:.1f}s  {e.summary}\n{'':28}options: {e.options or '-'}")
        return
    jobs = [parse_fx(s) for s in a.fx]
    if a.plan:
        from ameetfx.core import probe
        from ameetfx.plan import describe, parse_plan
        total = probe(a.input)[3]
        try:
            jobs += parse_plan(a.plan, total)
        except ValueError as e:
            sys.exit(str(e))
        for j in jobs:
            if total and j.start >= total:
                print(f"warning: /{j.name} starts at {j.start:.1f}s, after the video ends ({total:.1f}s)")
    jobs.sort(key=lambda j: (REGISTRY[j.name].kind != "camera", j.start))  # camera moves first
    if a.dry_run or not a.output:
        from ameetfx.plan import describe
        print(describe(jobs)); return
    render(a.input, a.output, jobs, width=a.width, t0=a.t0, t1=a.t1)
    print("wrote", a.output)


if __name__ == "__main__":
    main()
