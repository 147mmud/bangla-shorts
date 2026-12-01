"""Word-level timing: WHEN each word of the script is spoken in the voice-over.

Used for subtitles that change exactly with the voice (and later for karaoke-style captions).

How it works, sentence by sentence:
1. A free speech model (Whisper, via faster-whisper, runs on CPU) listens to the sentence's
   voice and says which words it heard and when. The script text is given to it as a hint.
2. The heard words are matched to the script's own words (the script's spelling always wins).
3. Words it could not match get times in between their matched neighbours, by word length.
If Whisper is not installed or fails, every word still gets a time, spread over the part of the
sentence where there is actual sound (not over the silence before/after it).

Settings (config.yml, optional):
    word_timing: true            # false = skip Whisper, only the simple spread
    word_timing_model: small     # tiny / base / small / medium (bigger = better but slower)
    word_timing_skip: [bn, ar, ur]   # languages where Whisper is not used (tested 2 Dec 2026:
                                     # Whisper 'small' does not understand Bangla - it heard nonsense)
    word_timing_align: true          # for those languages: MMS forced alignment (ctc-forced-aligner),
                                     # which lines the KNOWN script up with the voice (tested: works for Bangla)
A sentence where Whisper recognised under 40% of the script's words is treated as not understood
and gets the simple spread instead.
"""
import difflib
import unicodedata

import numpy as np

_MODEL = {"name": None, "model": None, "failed": False}
_ALIGN = {"model": None, "tok": None, "failed": False}
ISO3 = {"bn": "ben", "ar": "ara", "ur": "urd", "hi": "hin", "ne": "nep", "ta": "tam", "te": "tel", "mr": "mar",
        "gu": "guj", "pa": "pan", "en": "eng", "es": "spa", "fr": "fra", "de": "deu", "it": "ita", "pt": "por",
        "id": "ind", "ms": "msa", "tr": "tur", "ru": "rus", "ko": "kor"}
NO_SPACE_LANGS = {"ja", "zh"}
SKIP_DEFAULT = ["bn", "ar", "ur"]
MIN_MATCH = 0.4


def log(*a):
    print("[word-timing]", *a, flush=True)


# ------------------------------------------------------------- helpers ----
def norm(word):
    """Lower case, no punctuation/marks like । , ? ! " -> for comparing words."""
    w = unicodedata.normalize("NFC", word).lower()
    w = "".join(ch for ch in w if not unicodedata.category(ch).startswith(("P", "S")))
    return w.replace("‌", "").replace("‍", "").strip()


def voiced_region(audio, sr):
    """Start/end (seconds) of the part of the clip that actually has sound."""
    n = len(audio)
    if n == 0:
        return 0.0, 0.0
    hop = max(1, int(sr * 0.01))
    frames = n // hop
    if frames < 3:
        return 0.0, n / sr
    e = np.sqrt(np.mean(audio[: frames * hop].reshape(frames, hop) ** 2, axis=1))
    peak = float(e.max())
    if peak <= 0:
        return 0.0, n / sr
    on = np.where(e > peak * 0.06)[0]
    if len(on) == 0:
        return 0.0, n / sr
    return float(max(0.0, on[0] * hop / sr - 0.02)), float(min(n / sr, (on[-1] + 1) * hop / sr + 0.02))


def spread(tokens, start, end):
    """Give tokens back-to-back times between start and end, longer words get more time."""
    weights = [max(1, len(norm(t)) or len(t)) + 1 for t in tokens]
    total = float(sum(weights)) or 1.0
    out, t = [], start
    for w in weights:
        d = (end - start) * w / total
        out.append((t, t + d))
        t += d
    return out


def _resample_16k(audio, sr):
    if sr == 16000:
        return audio.astype(np.float32)
    n = int(round(len(audio) * 16000 / sr))
    x = np.linspace(0, len(audio) - 1, n)
    return np.interp(x, np.arange(len(audio)), audio).astype(np.float32)


def _model(cfg):
    name = str(cfg.get("word_timing_model", "small"))
    if _MODEL["failed"]:
        return None
    if _MODEL["model"] is not None and _MODEL["name"] == name:
        return _MODEL["model"]
    try:
        from faster_whisper import WhisperModel
        log(f"Loading Whisper '{name}' (first run downloads it, about a minute)")
        _MODEL["model"] = WhisperModel(name, device="cpu", compute_type="int8")
        _MODEL["name"] = name
        return _MODEL["model"]
    except Exception as e:  # noqa: BLE001 - simple spread still works
        log("Whisper not available, using the simple spread:", str(e)[:200])
        _MODEL["failed"] = True
        return None


def aligned_words(audio, sr, text, lang):
    """MMS forced alignment: the script's own words with their times. [(word, start, end)] or None."""
    if _ALIGN["failed"]:
        return None
    try:
        import torch
        import ctc_forced_aligner as cfa
        if _ALIGN["model"] is None:
            log("Loading the MMS aligner (first run downloads it, about a minute)")
            _ALIGN["model"], _ALIGN["tok"] = cfa.load_alignment_model("cpu", dtype=torch.float32)
    except Exception as e:  # noqa: BLE001
        log("MMS aligner not available, using the simple spread:", str(e)[:200])
        _ALIGN["failed"] = True
        return None
    wave = torch.from_numpy(_resample_16k(audio, sr))
    em, stride = cfa.generate_emissions(_ALIGN["model"], wave, batch_size=4)
    toks, txt = cfa.preprocess_text(text, romanize=True, language=ISO3.get(lang, "eng"))
    seg, scores, blank = cfa.get_alignments(em, toks, _ALIGN["tok"])
    spans = cfa.get_spans(toks, seg, blank)
    res = cfa.postprocess_results(txt, spans, stride, scores)
    return [(str(w["text"]), float(w["start"]), float(w["end"])) for w in res if str(w.get("text", "")).strip()]


def heard_words(model, audio, sr, text, lang):
    """Whisper's words for one sentence: [(word, start, end), ...] in seconds from the clip start."""
    segs, _ = model.transcribe(
        _resample_16k(audio, sr), language=lang or None, word_timestamps=True,
        initial_prompt=text[:200], beam_size=5, vad_filter=False,
        condition_on_previous_text=False, temperature=0.0,
    )
    out = []
    for s in segs:
        for w in (s.words or []):
            if w.word and w.word.strip():
                out.append((w.word.strip(), float(w.start), float(w.end)))
    return out


def match(tokens, heard, v0, v1):
    """Times for each script token from Whisper's heard words. Returns (times, matched_count)."""
    times = [None] * len(tokens)
    a = [norm(t) for t in tokens]
    b = [norm(w) for w, _, _ in heard]
    exact = 0
    sm = difflib.SequenceMatcher(None, a, b, autojunk=False)
    for op, i1, i2, j1, j2 in sm.get_opcodes():
        if op == "equal":
            for k in range(i2 - i1):
                times[i1 + k] = (heard[j1 + k][1], heard[j1 + k][2])
                exact += 1
        elif op == "replace":
            # misheard words: same count -> one to one; otherwise share the heard stretch by length
            if i2 - i1 == j2 - j1:
                for k in range(i2 - i1):
                    times[i1 + k] = (heard[j1 + k][1], heard[j1 + k][2])
            else:
                for k, ts in enumerate(spread(tokens[i1:i2], heard[j1][1], heard[j2 - 1][2])):
                    times[i1 + k] = ts
    # gaps (words Whisper did not hear at all): in between the neighbours
    i = 0
    while i < len(times):
        if times[i] is not None:
            i += 1
            continue
        j = i
        while j < len(times) and times[j] is None:
            j += 1
        lo = times[i - 1][1] if i > 0 else v0
        hi = times[j][0] if j < len(times) else v1
        if hi - lo < 0.06 * (j - i):  # no room: borrow from the neighbours' edges
            lo = min(lo, hi - 0.06 * (j - i))
        for k, ts in enumerate(spread(tokens[i:j], lo, max(hi, lo + 0.06 * (j - i)))):
            times[i + k] = ts
        i = j
    return times, exact


def tidy(times, v0, v1):
    """In order, no overlaps, inside the sound, each word at least 60 ms."""
    out, prev = [], v0
    for s, e in times:
        s = max(s, prev, v0)
        e = max(e, s + 0.06)
        out.append([s, e])
        prev = s
    for k in range(len(out) - 1):  # end each word no later than the next one starts
        out[k][1] = max(out[k][0] + 0.03, min(out[k][1], out[k + 1][0]))
    if out:
        out[-1][1] = max(out[-1][0] + 0.06, min(out[-1][1], v1 + 0.15))
    return out


# --------------------------------------------------------------- main ----
def sentence_words(audio, sr, text, offset, cfg):
    """All words of one sentence with absolute times. Returns (words, method, match_ratio)."""
    lang = cfg.get("language", "bn")
    tokens = text.split()
    if not tokens:
        return [], "none", 0.0
    v0, v1 = voiced_region(audio, sr)
    method, ratio, times = "spread", 0.0, None
    skip = set(cfg.get("word_timing_skip", SKIP_DEFAULT) or [])
    if cfg.get("word_timing", True) and lang not in NO_SPACE_LANGS and lang not in skip:
        model = _model(cfg)
        if model is not None:
            try:
                heard = heard_words(model, audio, sr, text, lang)
                if heard:
                    times, exact = match(tokens, heard, v0, v1)
                    ratio = exact / len(tokens)
                    method = "whisper"
                    if ratio < MIN_MATCH:  # Whisper did not understand this voice
                        log(f"Whisper recognised only {ratio:.0%} of the words, using the simple spread")
                        times, method = None, "spread"
            except Exception as e:  # noqa: BLE001
                log("Whisper failed on a sentence, using the simple spread:", str(e)[:200])
    if times is None and lang in skip and cfg.get("word_timing_align", True) and lang not in NO_SPACE_LANGS:
        try:
            got = aligned_words(audio, sr, text, lang)
            if got:
                times, exact = match(tokens, got, v0, v1)
                ratio = exact / len(tokens)
                method = "mms"
                if ratio < 0.6:  # the aligner's words did not line up with the script
                    times, method = None, "spread"
        except Exception as e:  # noqa: BLE001
            log("MMS alignment failed on a sentence, using the simple spread:", str(e)[:200])
            times, method = None, "spread"
    if times is None:
        times = spread(tokens, v0, v1)
    times = tidy(times, v0, v1)
    words = [{"w": t, "s": round(float(offset + s), 3), "e": round(float(offset + e), 3)} for t, (s, e) in zip(tokens, times)]
    return words, method, ratio


def chunk_cues(chunks, words, s_start, s_end):
    """Subtitle pieces timed by their own words: each piece shows from its first word until the next
    piece's first word. Returns None if the pieces don't line up with the words."""
    counts = [len(c.split()) for c in chunks]
    if sum(counts) != len(words) or not all(counts):
        return None
    cues, k = [], 0
    starts = []
    for n in counts:
        starts.append(words[k]["s"])
        k += n
    for i, c in enumerate(chunks):
        a = s_start if i == 0 else starts[i]
        b = starts[i + 1] if i + 1 < len(chunks) else s_end
        cues.append((a, max(b, a + 0.2), c))
    return cues
