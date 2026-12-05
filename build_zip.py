"""Refresh skills/ameetfx/EFFECTS.md and build the claude.ai skill zip.

  python build_zip.py          ->  dist/ameetfx-skill.zip  (ameetfx/ at the zip root)

Upload the zip in Claude > Settings > Capabilities > Skills, or attach it to a GitHub release.
"""
import os
import sys
import zipfile

HERE = os.path.dirname(os.path.abspath(__file__))
SK = os.path.join(HERE, "skills", "ameetfx")
sys.path.insert(0, SK)


def effects_md():
    from ameetfx import REGISTRY
    kinds = {"camera": "Camera moves", "look": "Looks", "overlay": "Overlays", "transition": "Transitions",
             "person": "Person-aware (cut-out of you)"}
    n = len([e for e in REGISTRY.values() if not e.name.startswith("_")])
    out = [f"# ameetfx effects ({n})\n", "Type them as `/name time text` (see SKILL.md). By ameetbuilds: ameetpandey.com.\n"]
    for k, title in kinds.items():
        out.append(f"\n## {title}\n\n| Effect | What it does | Options | Default length |\n|---|---|---|---|")
        for e in REGISTRY.values():
            if e.kind == k and not e.name.startswith("_"):
                out.append(f"| `/{e.name}` | {e.summary} | {e.options or '-'} | {e.default_dur:g}s |")
    return "\n".join(out) + "\n"


def main():
    with open(os.path.join(SK, "EFFECTS.md"), "w", encoding="utf-8") as fh: fh.write(effects_md())
    os.makedirs(os.path.join(HERE, "dist"), exist_ok=True)
    z = os.path.join(HERE, "dist", "ameetfx-skill.zip")
    with zipfile.ZipFile(z, "w", zipfile.ZIP_DEFLATED) as zf:
        for root, dirs, files in os.walk(SK):
            dirs[:] = [d for d in dirs if d != "__pycache__"]
            for f in files:
                full = os.path.join(root, f)
                zf.write(full, os.path.join("ameetfx", os.path.relpath(full, SK)))
        zf.write(os.path.join(HERE, "LICENSE"), "ameetfx/LICENSE")
    print("EFFECTS.md refreshed | zip", z, os.path.getsize(z) // 1024, "KB")


if __name__ == "__main__":
    main()
