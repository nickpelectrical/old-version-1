#!/usr/bin/env python3
"""Rebuild HANDOFFS/changes/HISTORY_*.md from git log per lane."""
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "HANDOFFS" / "changes"

LANES = {
    "01_PHOTOS_FRONTEND": ["templates/percfectstudios.html", "static/js/studio_jobs.js"],
    "01_PHOTOS_BACKEND": ["studio_task_handlers.py", "credit_wallet.py"],
    "02_CHARACTERS_FRONTEND": [
        "templates/percfect_character.html",
        "templates/partials/char_profile_modal.html",
        "static/js/character_profile.js",
        "templates/character_shop.html",
    ],
    "02_CHARACTERS_BACKEND": ["app.py", "studio_task_handlers.py"],
    "03_ARENA_FRONTEND": ["templates/percfect_arena.html", "templates/arena_street_picker.html"],
    "03_ARENA_BACKEND": ["app.py", "studio_task_handlers.py"],
    "04_MOTION_FRONTEND": ["templates/percfectmotion.html"],
    "04_MOTION_BACKEND": ["motion_analyzer", "studio_task_handlers.py", "app.py"],
    "05_FRONTEND_FRONTEND": [
        "templates/base.html",
        "static/js/user_library_sidebar.js",
        "templates/partials/user_library_sidebar.html",
        "templates/percfect_studio_hub.html",
    ],
    "05_FRONTEND_BACKEND": ["app.py"],
    "06_BACKEND_FRONTEND": ["static/js/studio_jobs.js"],
    "06_BACKEND_BACKEND": ["studio_jobs.py", "studio_enqueue.py", "xai_keys.py", "credit_wallet.py"],
    "07_SUPPORT_FRONTEND": [
        "static/js/vanessa_voice.js",
        "static/js/vanessa_popup.js",
        "templates/support.html",
        "templates/partials/vanessa_popup.html",
    ],
    "07_SUPPORT_BACKEND": ["app.py"],
}


def git_log(paths):
    seen = {}
    for p in paths:
        try:
            out = subprocess.check_output(
                ["git", "log", "--follow", "--format=%H|%ci|%an|%s", "--", p],
                cwd=ROOT,
                stderr=subprocess.DEVNULL,
                text=True,
            )
        except subprocess.CalledProcessError:
            continue
        for line in out.splitlines():
            if not line.strip():
                continue
            h, ci, an, subj = line.split("|", 3)
            if h not in seen:
                seen[h] = (ci[:10], an, subj, [])
            if p not in seen[h][3]:
                seen[h][3].append(p)
    return sorted(seen.values(), key=lambda x: x[0], reverse=True)


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    for lane, paths in LANES.items():
        rows = git_log(paths)
        lines = [
            f"# CHANGE HISTORY — {lane}",
            "",
            f"**Auto-built from git** · {len(rows)} commits",
            "",
            "Regenerate: `python3 scripts/build_handoff_history.py`",
            "",
            "New agent work → `sessions/YYYY-MM-DD_AGENTNAME_LANE.md` (see README.md).",
            "",
            "---",
            "",
        ]
        for date, author, subj, files in rows:
            fl = ", ".join(f"`{f}`" for f in sorted(files)[:3])
            if len(files) > 3:
                fl += f" (+{len(files) - 3})"
            lines.append(f"**{date} · {author} · {subj} ·** {fl}")
            lines.append("")
        (OUT / f"HISTORY_{lane}.md").write_text("\n".join(lines), encoding="utf-8")
        print(f"{lane}: {len(rows)} commits")


if __name__ == "__main__":
    main()