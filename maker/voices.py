"""Named voice library (voices/library.yml) + who-says-what in a dialogue script.

Nothing here changes a video unless its script asks for it:
  voice_id: <id>                   -> the whole video in that voice
  voices: বাবা=murubbi; রাফি=chele-shishu   -> lines "বাবা: ..." / "রাফি: ..." in those voices
"""
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
LIB = ROOT / "voices" / "library.yml"
MARK = ""  # invisible marker put in front of each line of a dialogue (never read aloud)


def load_library():
    import yaml
    if not LIB.exists():
        return {}
    data = yaml.safe_load(LIB.read_text(encoding="utf-8")) or {}
    out = {}
    for v in data.get("voices") or []:
        vid = re.sub(r"[^a-z0-9_-]", "", str(v.get("id", "")).lower())
        if vid:
            out[vid] = {**v, "id": vid}
    return out


def voice_files(vid):
    """-> (voice.wav, voice.txt) of a library voice, or (None, None) if it is not made yet."""
    lib = load_library()
    v = lib.get(vid)
    if not v:
        return None, None
    if v.get("file"):  # a channel voice that already exists
        wav = ROOT / v["file"]
        txt = wav.with_suffix(".txt")
    else:
        wav, txt = ROOT / "voices" / vid / "voice.wav", ROOT / "voices" / vid / "voice.txt"
    return (wav, txt) if wav.exists() and txt.exists() else (None, None)


def edge_for(vid, lang):
    """Backup Microsoft voice (+ pitch) that is closest to a library voice."""
    v = load_library().get(vid) or {}
    name = v.get("edge") if lang == "bn" else (v.get("edge_en") if lang == "en" else None)
    return name, v.get("edge_pitch")


def parse_voices(text):
    """'বাবা=murubbi; রাফি=chele-shishu' -> {'বাবা': 'murubbi', 'রাফি': 'chele-shishu'}"""
    out = {}
    for part in re.split(r"[;,\n]+", str(text or "")):
        if "=" in part:
            k, v = part.split("=", 1)
            k, v = k.strip(), re.sub(r"[^a-z0-9_-]", "", v.strip().lower())
            if k and v:
                out[k] = v
    return out


def mark_speakers(body, speakers):
    """Lines 'Name: text' -> MARK<n>MARK text  (n = speaker number, 0 = narrator / default voice).
    Every line gets a marker so sentences know who says them."""
    names = list(speakers)
    rx = re.compile(r"^\s*(" + "|".join(re.escape(n) for n in sorted(names, key=len, reverse=True)) + r")\s*[:：]\s*(.*)$") if names else None
    out = []
    for line in body.split("\n"):
        if not line.strip() or re.match(r"^\s*\[(?:img|image|scene|ছবি|দৃশ্য)\s*:", line, re.I):
            out.append(line)
            continue
        m = rx.match(line) if rx else None
        k, text = (names.index(m.group(1)) + 1, m.group(2)) if m else (0, line)
        out.append(f"{MARK}{k}{MARK}{text}")
    return "\n".join(out)


def unmark(sentences, speakers):
    """-> (clean sentences, voice id per sentence or None for the default voice)"""
    names = list(speakers)
    clean, who, cur = [], [], 0
    for s in sentences:
        found = re.findall(MARK + r"(\d+)" + MARK, s)
        if found:
            cur = int(found[0])
        t = re.sub(MARK + r"\d+" + MARK, "", s).strip()
        if not t:
            continue
        clean.append(t)
        v = speakers[names[cur - 1]] if cur > 0 else None
        who.append(None if v in (None, "default", "channel") else v)
    return clean, who
