#!/usr/bin/env python3
"""Change a finished video's text WITHOUT remaking its voice or pictures.

Put an edited template in  edits/<release-tag>.json  (a copy of templates/<release-tag>.json with
the text, colours, sizes, positions or timings changed). This script then:
1. downloads the video's clean copy (no text), 2. draws the edited text on it,
3. publishes the new video (a new download link), 4. if the old video is still waiting in the
YouTube posting line, swaps it for the new one, 5. saves the edit into templates/ and removes edits/.

    python maker/rerender.py            # every file in edits/
"""
import json
import os
import shutil
import subprocess
import sys
import tempfile
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import template  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent


def log(*a):
    print("[rerender]", *a, flush=True)


def download(url, dest):
    req = urllib.request.Request(url, headers={"User-Agent": "shorts-bot"})
    with urllib.request.urlopen(req, timeout=300) as r, open(dest, "wb") as f:
        shutil.copyfileobj(r, f)


def swap_link(old, new):
    """The waiting posting line and the saved post info point to the new video."""
    n = 0
    files = list((ROOT / "feeds" / "pending").glob("*.json")) + list((ROOT / "meta").glob("*.json"))
    files += [ROOT / "results.md"]  # Shorts Studio's download button shows the new video
    for p in files:
        if not p.exists():
            continue
        t = p.read_text(encoding="utf-8")
        if old in t:
            p.write_text(t.replace(old, new), encoding="utf-8")
            n += 1
    return n


def redo(edit_path: Path):
    tpl = json.loads(edit_path.read_text(encoding="utf-8"))
    tag = tpl.get("tag") or edit_path.stem
    saved = ROOT / "templates" / f"{tag}.json"
    base = json.loads(saved.read_text(encoding="utf-8")) if saved.exists() else {}
    clean = tpl.get("clean") or base.get("clean")
    if not clean:
        raise RuntimeError("This video has no clean copy (made before templates existed) - it can't be re-drawn.")
    tmp = Path(tempfile.mkdtemp(prefix="rerender_"))
    try:
        log("Downloading the clean copy:", clean)
        download(clean, tmp / "clean.mp4")
        template.to_ass(tpl, tmp / "subs.ass")
        fonts = ROOT / "fonts"
        fonts.mkdir(exist_ok=True)
        name = Path((base.get("link") or tpl.get("link") or f"{tag}.mp4").split("/")[-1]).stem
        out = tmp / f"{name}.mp4"
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", "clean.mp4",
                        "-vf", f"ass=subs.ass:fontsdir={fonts},format=yuv420p",
                        "-c:v", "libx264", "-preset", "medium", "-crf", "18", "-maxrate", "14M", "-bufsize", "28M",
                        "-c:a", "copy", "-movflags", "+faststart", out.name], cwd=tmp, check=True)
        new_link = ""
        if os.environ.get("GH_TOKEN"):
            ntag = f"{tag}-edit-{datetime.now(timezone.utc):%Y%m%d-%H%M%S}"
            r = subprocess.run(["gh", "release", "create", ntag, str(out), "--title", f"Edited: {name}"[:100],
                                "--notes", f"Text changed from {tag}"], cwd=ROOT, capture_output=True, text=True)
            if r.returncode != 0:
                raise RuntimeError("Release upload failed: " + r.stderr[-400:])
            new_link = f"https://github.com/{os.environ.get('GITHUB_REPOSITORY', '')}/releases/download/{ntag}/{out.name}"
        else:
            (ROOT / "output").mkdir(exist_ok=True)
            shutil.copy2(out, ROOT / "output" / out.name)
            log("No GH_TOKEN - saved to output/ only")
        old_link = base.get("link") or tpl.get("link") or ""
        if new_link and old_link:
            n = swap_link(old_link, new_link)
            log("Posting line updated" if n else "Not in the posting line (already posted or hand upload)")
        history = list(base.get("versions", [])) + ([old_link] if old_link else [])
        new_tag = new_link.split("/releases/download/")[1].split("/")[0] if new_link else tag
        tpl.update({"tag": new_tag, "clean": clean, "link": new_link or old_link, "versions": history})
        saved.parent.mkdir(exist_ok=True)
        template.save(tpl, saved.with_name(f"{new_tag}.json"))  # the next edit finds it by the new link
        if new_tag != tag and saved.exists():
            saved.unlink()
        edit_path.unlink()
        log("DONE ->", new_link or out.name)
        return new_link
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def main():
    edits = sorted((ROOT / "edits").glob("*.json")) if (ROOT / "edits").is_dir() else []
    if not edits:
        log("No edits waiting")
        return
    for e in edits:
        try:
            redo(e)
        except Exception as ex:  # noqa: BLE001 - keep going with the other edits
            log("FAILED", e.name, ex)
            fail = ROOT / "edits" / "failed"
            fail.mkdir(parents=True, exist_ok=True)
            (fail / f"{e.stem}.error.txt").write_text(str(ex), encoding="utf-8")
            e.rename(fail / e.name)


if __name__ == "__main__":
    main()
