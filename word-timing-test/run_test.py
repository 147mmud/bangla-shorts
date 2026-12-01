"""One-off check of word timing with the real Whisper model on GitHub (branch word-timing only)."""
import asyncio, subprocess, sys, time
from pathlib import Path
import soundfile as sf
ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "maker"))
import word_timing as wt

samples = [("Vistara (OmniVoice, en)", "voice/vistara/en/channel_voice", "en"),
           ("Nafse (OmniVoice, bn)", "voice/channel_voice", "bn")]
import edge_tts
extra = [("Edge bn", "বিপদে ধৈর্য ধরুন, কারণ আল্লাহ ধৈর্যশীলদের সাথে আছেন এবং তিনি কখনো তাদের ছেড়ে যান না।", "bn-BD-PradeepNeural", "bn"),
         ("Edge en", "Small habits, repeated every single day, quietly build the person you become.", "en-US-JennyNeural", "en")]
for name, text, voice, lang in extra:
    stem = Path("/tmp") / name.replace(" ", "_")
    asyncio.run(edge_tts.Communicate(text, voice).save(str(stem) + ".mp3"))
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(stem) + ".mp3", "-ac", "1", "-ar", "24000", str(stem) + ".wav"], check=True)
    Path(str(stem) + ".txt").write_text(text, encoding="utf-8")
    samples.append((name, str(stem), lang))

out = ["# Word timing test", ""]
for model in ("small",):
    for name, stem, lang in samples:
        p = Path(stem) if Path(stem).is_absolute() else ROOT / stem
        a, sr = sf.read(str(p) + ".wav", dtype="float32")
        text = Path(str(p) + ".txt").read_text(encoding="utf-8").strip()
        cfg = {"language": lang, "word_timing_model": model}
        t0 = time.time()
        m = wt._model(cfg)
        heard = wt.heard_words(m, a, sr, text, lang)
        words, method, ratio = wt.sentence_words(a, sr, text, 0.0, cfg)
        out += [f"## {name} | model {model} | {method} | matched {ratio:.0%} | {time.time()-t0:.1f}s | audio {len(a)/sr:.1f}s", "",
                "Heard: " + " ".join(f"{w}[{s:.2f}-{e:.2f}]" for w, s, e in heard), "",
                "Final: " + " ".join(f"{w['w']}[{w['s']:.2f}-{w['e']:.2f}]" for w in words), ""]
Path(ROOT / "word-timing-test" / "results.md").write_text("\n".join(out), encoding="utf-8")
print("\n".join(out))
# rerun
