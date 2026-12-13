#!/usr/bin/env python3
"""Make the voices in voices/library.yml (once each) + a short sample of every voice.

voices/<id>/voice.wav + voice.txt   -> the voice itself (always sounds the same afterwards)
voices/<id>/sample_bn.mp3, sample_en.mp3 -> what Shorts Studio plays when you press ▶
voices/index.json                   -> the list Shorts Studio shows
Voices that are already made are skipped, so adding a new voice only makes that one.
"""
import json
import os
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import voices  # noqa: E402

ROOT = voices.ROOT
SR = 24000
DESIGN_TEXT = {"bn": "আসসালামু আলাইকুম। আজ আমরা এমন একটি কথা শুনব, যা আমাদের হৃদয়কে শান্ত করবে।"}
SAMPLE = {
    "bn": "আমার নাম {name}। আপনার ভিডিওর গল্প, উপদেশ আর কথা আমি এই কণ্ঠে বলব।",
    "en": "Hello! This is how I sound when I tell your story. I hope you like my voice.",
}


def log(*a):
    print("[voices]", *a, flush=True)


def to_mp3(audio, out):
    import soundfile as sf
    wav = out.with_suffix(".tmp.wav")
    sf.write(wav, audio, SR)
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(wav), "-ac", "1", "-ar", "24000",
                    "-b:a", "48k", str(out)], check=True)
    wav.unlink(missing_ok=True)


def main():
    import soundfile as sf
    import torch
    from omnivoice import OmniVoice
    torch.set_num_threads(os.cpu_count() or 2)
    lib = voices.load_library()
    todo = [v for v in lib.values() if not (ROOT / "voices" / v["id"] / "sample_en.mp3").exists()]
    if todo:
        log("Loading OmniVoice ...")
        model = OmniVoice.from_pretrained("k2-fsa/OmniVoice", device_map="cpu", dtype=torch.float32, asr_device="cpu")
    for v in todo:
        vid, d = v["id"], ROOT / "voices" / v["id"]
        d.mkdir(parents=True, exist_ok=True)
        try:
            wav, txt = voices.voice_files(vid)
            if not wav:
                if v.get("file"):
                    log(f"{vid}: the channel voice file {v['file']} does not exist yet - skipped")
                    continue
                log(f"{vid}: designing '{v.get('style')}'")
                audio = model.generate(text=DESIGN_TEXT["bn"], language="bn", instruct=v.get("style") or None, num_step=32)[0]
                sf.write(d / "voice.wav", audio, SR)
                (d / "voice.txt").write_text(DESIGN_TEXT["bn"], encoding="utf-8")
                wav, txt = d / "voice.wav", d / "voice.txt"
            prompt = model.create_voice_clone_prompt(ref_audio=str(wav), ref_text=txt.read_text(encoding="utf-8").strip())
            for lang, text in SAMPLE.items():
                log(f"{vid}: sample {lang}")
                a = model.generate(text=text.format(name=v.get("name", vid)), language=lang, voice_clone_prompt=prompt, num_step=32)[0]
                to_mp3(a, d / f"sample_{lang}.mp3")
        except Exception as e:  # noqa: BLE001 - one bad voice must not stop the others
            log(f"{vid}: FAILED -> {e}")
    index = []
    for v in voices.load_library().values():
        d = ROOT / "voices" / v["id"]
        index.append({"id": v["id"], "name": v.get("name", v["id"]), "about": v.get("about", ""), "style": v.get("style", ""),
                      "ready": bool(voices.voice_files(v["id"])[0]),
                      "samples": [l for l in ("bn", "en") if (d / f"sample_{l}.mp3").exists()]})
    (ROOT / "voices" / "index.json").write_text(json.dumps(index, ensure_ascii=False, indent=1), encoding="utf-8")
    log(f"{sum(1 for x in index if x['samples'])}/{len(index)} voices have samples")
    subprocess.run(["git", "add", "voices"], cwd=ROOT, check=True)
    if subprocess.run(["git", "diff", "--cached", "--quiet"], cwd=ROOT).returncode:
        subprocess.run(["git", "commit", "-q", "-m", "Voice library: new voices and samples [skip ci]"], cwd=ROOT, check=True)
        for _ in range(5):
            if subprocess.run(["git", "push", "-q"], cwd=ROOT).returncode == 0:
                break
            subprocess.run(["git", "pull", "-q", "--rebase"], cwd=ROOT)
    return 0


if __name__ == "__main__":
    sys.exit(main())
