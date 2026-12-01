"""One-off: MMS forced alignment for Bangla (branch bangla-align only)."""
import asyncio, inspect, subprocess, sys, time, traceback
from pathlib import Path
import numpy as np, soundfile as sf
ROOT = Path(__file__).resolve().parent.parent
out = ["# Bangla alignment test", ""]
try:
    import ctc_forced_aligner as cfa
    out.append("functions: " + ", ".join(n for n in dir(cfa) if not n.startswith("_")))
    for n in ("load_alignment_model", "generate_emissions", "preprocess_text", "get_alignments", "get_spans", "postprocess_results"):
        if hasattr(cfa, n):
            out.append(f"- {n}{inspect.signature(getattr(cfa, n))}")
    import torch, edge_tts
    samples = [("Nafse OmniVoice", ROOT / "voice/channel_voice.wav", (ROOT / "voice/channel_voice.txt").read_text(encoding="utf-8").strip())]
    t = "বিপদে ধৈর্য ধরুন, কারণ আল্লাহ ধৈর্যশীলদের সাথে আছেন এবং তিনি কখনো তাদের ছেড়ে যান না।"
    asyncio.run(edge_tts.Communicate(t, "bn-BD-PradeepNeural").save("/tmp/e.mp3"))
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", "/tmp/e.mp3", "-ac", "1", "-ar", "24000", "/tmp/e.wav"], check=True)
    samples.append(("Edge bn", Path("/tmp/e.wav"), t))
    t0 = time.time()
    model, tok = cfa.load_alignment_model("cpu", dtype=torch.float32)
    out.append(f"model load {time.time()-t0:.1f}s")
    for name, wav, text in samples:
        a, sr = sf.read(str(wav), dtype="float32")
        n = int(round(len(a) * 16000 / sr))
        a16 = np.interp(np.linspace(0, len(a) - 1, n), np.arange(len(a)), a).astype(np.float32)
        wave = torch.from_numpy(a16)
        t0 = time.time()
        em, stride = cfa.generate_emissions(model, wave, batch_size=4)
        ts, txs = cfa.preprocess_text(text, romanize=True, language="ben")
        seg, sc, blank = cfa.get_alignments(em, ts, tok)
        spans = cfa.get_spans(ts, seg, blank)
        words = cfa.postprocess_results(txs, spans, stride, sc)
        out += [f"## {name} ({len(a)/sr:.1f}s audio, {time.time()-t0:.1f}s)", "",
                " ".join(f"{w['text']}[{w['start']:.2f}-{w['end']:.2f}]" for w in words), ""]
except Exception:
    out.append("ERROR:\n```\n" + traceback.format_exc() + "\n```")
Path(ROOT / "word-timing-test" / "align_results.md").write_text("\n".join(out), encoding="utf-8")
print("\n".join(out))
