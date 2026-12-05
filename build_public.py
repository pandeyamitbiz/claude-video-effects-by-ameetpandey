"""Build the public repo layout and the claude.ai skill zip into dist_public/.

  python build_public.py [--repo owner/name]

dist_public/
  README.md  LICENSE  .claude-plugin/marketplace.json  .claude-plugin/plugin.json
  skills/ameetfx/   SKILL.md EFFECTS.md fx.py preview.py ameetfx/ models/ fonts/ requirements.txt
  ameetfx-skill.zip (ameetfx/ at the zip root: upload in Claude > Settings > Capabilities > Skills)
"""
import argparse
import json
import os
import shutil
import sys
import zipfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)


def effects_md():
    from ameetfx import REGISTRY
    kinds = {"camera": "Camera moves", "look": "Looks", "overlay": "Overlays", "transition": "Transitions",
             "person": "Person-aware (cut-out of you)"}
    out = ["# ameetfx effects\n", "Type them as `/name time text` (see SKILL.md). By ameetbuilds: ameetpandey.com.\n"]
    for k, title in kinds.items():
        out.append(f"\n## {title}\n\n| Effect | What it does | Options | Default length |\n|---|---|---|---|")
        for e in REGISTRY.values():
            if e.kind == k and not e.name.startswith("_"):
                out.append(f"| `/{e.name}` | {e.summary} | {e.options or '-'} | {e.default_dur:g}s |")
    return "\n".join(out) + "\n"


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--repo", default="OWNER/REPO"); a = ap.parse_args()
    dst = os.path.join(HERE, "dist_public")
    shutil.rmtree(dst, ignore_errors=True)
    sk = os.path.join(dst, "skills", "ameetfx")
    os.makedirs(os.path.join(sk, "ameetfx"))
    for f in ("SKILL.md", "fx.py", "preview.py", "requirements.txt"):
        shutil.copy(os.path.join(HERE, f), sk)
    for f in os.listdir(os.path.join(HERE, "ameetfx")):
        if f.endswith(".py"): shutil.copy(os.path.join(HERE, "ameetfx", f), os.path.join(sk, "ameetfx"))
    for d in ("models", "fonts"):  # README plus any licensed files placed there
        shutil.copytree(os.path.join(HERE, d), os.path.join(sk, d), ignore=shutil.ignore_patterns("*.tmp"))
    with open(os.path.join(sk, "EFFECTS.md"), "w", encoding="utf-8") as fh: fh.write(effects_md())
    with open(os.path.join(sk, "requirements.txt"), "w") as fh: fh.write("numpy\nopencv-python-headless\npillow\nimageio-ffmpeg\n")
    shutil.copy(os.path.join(HERE, "public", "README.md"), dst)
    shutil.copy(os.path.join(HERE, "public", "LICENSE"), dst)
    shutil.copy(os.path.join(HERE, "public", "LICENSE"), sk)
    meta = {"name": "ameetfx", "description": "76 video effects for talking-head reels, by ameetbuilds",
            "version": "1.0.0", "author": {"name": "Ameet Pandey", "url": "https://ameetpandey.com"},
            "homepage": f"https://github.com/{a.repo}"}
    os.makedirs(os.path.join(dst, ".claude-plugin"))
    with open(os.path.join(dst, ".claude-plugin", "plugin.json"), "w") as fh: json.dump(meta, fh, indent=2)
    market = {"name": "ameetbuilds", "owner": {"name": "Ameet Pandey", "url": "https://ameetpandey.com"},
              "plugins": [{"name": "ameetfx", "source": "./", "description": meta["description"], "version": meta["version"]}]}
    with open(os.path.join(dst, ".claude-plugin", "marketplace.json"), "w") as fh: json.dump(market, fh, indent=2)
    for p in (os.path.join(dst, "README.md"),):
        s = open(p, encoding="utf-8").read().replace("OWNER/REPO", a.repo); open(p, "w", encoding="utf-8").write(s)
    z = os.path.join(dst, "ameetfx-skill.zip")
    with zipfile.ZipFile(z, "w", zipfile.ZIP_DEFLATED) as zf:
        for root, _, files in os.walk(sk):
            for f in files:
                full = os.path.join(root, f)
                zf.write(full, os.path.join("ameetfx", os.path.relpath(full, sk)))
    print("built", dst, "| zip", os.path.getsize(z) // 1024, "KB")


if __name__ == "__main__":
    main()
