"""Editable motion template: everything about a video's on-screen text in ONE JSON file.

Each video gets  templates/<release-tag>.json  with:
  style     - font, size, colours, position, animation and caption mode
  top_text  - the small text at the top
  cues      - every subtitle piece: start, end, text (+ optional per-piece changes: color, size, x, y, hide)
  words     - when each word is spoken (from word_timing.py)
  clean     - link to the same video WITHOUT text (voice, music and pictures already in it)

Change the text/colours/timing in the JSON and only the text layer is drawn again on top of the
clean video (maker/rerender.py) - no new voice or pictures are made.

Caption modes (style.caption_mode):
  line     - one piece at a time, pops in (the old look)
  karaoke  - the whole piece is shown, the word being spoken lights up and grows (#19)
  kinetic  - words appear one by one as they are spoken, the newest one big and coloured (#22, Vistara)
  sweep    - colour fills the line left to right while it is spoken (#22, Nafse ayat/hadith)
"""
import json
import unicodedata

W, H = 1080, 1920
RTL = ("ar", "ur", "fa", "he", "ps", "sd")
MODES = ("line", "karaoke", "kinetic", "sweep")
STYLE_KEYS = ("font", "font_size", "text_color", "highlight_color", "subtitle_position",
              "subtitle_anim", "caption_mode", "outline", "shadow", "word_scale")
VERSION = 1


# ------------------------------------------------------------- helpers ----
def _norm(w):
    w = unicodedata.normalize("NFC", w).lower()
    return "".join(ch for ch in w if not unicodedata.category(ch).startswith(("P", "S")))


def ass_time(t):
    cs = int(round(max(0.0, t) * 100))
    return f"{cs // 360000}:{cs // 6000 % 60:02d}:{cs // 100 % 60:02d}.{cs % 100:02d}"


def ass_color(c, alpha="00"):
    c = str(c or "#FFFFFF").lstrip("#")
    if len(c) != 6:
        c = "FFFFFF"
    return f"&H{alpha}{c[4:6]}{c[2:4]}{c[0:2]}&".upper()


def _clean(text):
    return str(text).replace("{", "(").replace("}", ")").replace("\\", "/").replace("\n", " ")


# --------------------------------------------------------------- build ----
def build(cues, words, sentences, cfg, title_text, seconds):
    """The template for a new video (cues = [(start, end, text)], words from word_timing)."""
    style = {k: cfg[k] for k in STYLE_KEYS if k in cfg}
    style.setdefault("font", "Noto Sans Bengali")
    style.setdefault("font_size", 82)
    style.setdefault("text_color", "#FFFFFF")
    style.setdefault("highlight_color", "#FFD75E")
    style.setdefault("subtitle_position", 62)
    style.setdefault("caption_mode", "line")
    if style["caption_mode"] not in MODES:
        style["caption_mode"] = "line"
    words = list(words or [])
    out_cues, k = [], 0
    for i, (a, b, text) in enumerate(cues):
        n = len(text.split())
        ids = list(range(k, k + n))
        ok = n and k + n <= len(words) and all(
            _norm(words[j]["w"]) == _norm(t) for j, t in zip(ids, text.split()))
        out_cues.append({"id": i + 1, "start": round(float(a), 3), "end": round(float(b), 3), "text": text,
                         "words": ids if ok else []})
        if ok:
            k += n
    return {
        "version": VERSION,
        "size": [W, H],
        "seconds": round(float(seconds), 2),
        "language": cfg.get("language", "bn"),
        "style": style,
        "top_text": {"text": title_text or "", "color": style["highlight_color"],
                     "size": int(int(style["font_size"]) * 0.75)},
        "cues": out_cues,
        "sentences": list(sentences or []),
        "words": words,
    }


def save(tpl, path):
    path.write_text(json.dumps(tpl, ensure_ascii=False, indent=1), encoding="utf-8")


# -------------------------------------------------------------- render ----
def _word_spans(tpl, cue):
    """(start, end, index-in-cue) of each word of the cue, or None if unknown."""
    ids = cue.get("words") or []
    words = tpl.get("words") or []
    toks = cue["text"].split()
    if not ids or len(ids) != len(toks) or max(ids) >= len(words):
        return None
    return [(float(words[j]["s"]), float(words[j]["e"]), n) for n, j in enumerate(ids)]


def to_ass(tpl, path, fontsdir_note=""):
    """Draw the template's text as an .ass subtitle file (burned onto the video by ffmpeg)."""
    st = tpl.get("style", {})
    fs = int(st.get("font_size", 82))
    col = ass_color(st.get("text_color", "#FFFFFF"))
    hl = ass_color(st.get("highlight_color", "#FFD75E"))
    pos_y = int(st.get("subtitle_position", 62))
    margin_v = int(H * (100 - pos_y) / 100)
    font = st.get("font", "Noto Sans Bengali")
    outline, shadow = int(st.get("outline", 6)), int(st.get("shadow", 3))
    scale = int(float(st.get("word_scale", 1.18)) * 100)
    rtl = tpl.get("language") in RTL
    enc = -1 if rtl else 1
    mode = st.get("caption_mode", "line")
    top = tpl.get("top_text") or {}
    lines = [
        "[Script Info]", "ScriptType: v4.00+", f"PlayResX: {W}", f"PlayResY: {H}",
        "WrapStyle: 0", "ScaledBorderAndShadow: yes", "",
        "[V4+ Styles]",
        "Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, "
        "Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, "
        "Shadow, Alignment, MarginL, MarginR, MarginV, Encoding",
        f"Style: Sub,{font},{fs},{col},{col},&H00000000,&H96000000,1,0,0,0,100,100,0,0,1,{outline},{shadow},2,90,90,{margin_v},{enc}",
        f"Style: Top,{font},{int(top.get('size', fs * 0.75))},{ass_color(top.get('color', st.get('highlight_color')))},"
        f"{col},&H00000000,&H96000000,1,0,0,0,100,100,0,0,1,4,2,8,80,80,150,{enc}",
        "", "[Events]",
        "Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text",
    ]
    cues = [c for c in tpl.get("cues", []) if not c.get("hide") and str(c.get("text", "")).strip()]
    end_all = max([float(c["end"]) for c in cues] + [float(tpl.get("seconds", 0)) - 0.6, 0.0]) + 0.6
    if str(top.get("text", "")).strip() and not top.get("hide"):
        lines.append(f"Dialogue: 0,{ass_time(0)},{ass_time(end_all)},Top,,0,0,0,,{_clean(top['text'])}")
    pop = (r"\fad(250,200)" if st.get("subtitle_anim") == "fade"
           else r"\fad(80,60)\fscx88\fscy88\t(0,140,\fscx100\fscy100)")
    mark = "‏" if rtl else ""

    for c in cues:
        a, b = float(c["start"]), float(c["end"])
        # this piece's own changes (from the editor)
        pre = ""
        if c.get("color"):
            pre += r"\1c" + ass_color(c["color"])
        if c.get("size"):
            pre += rf"\fs{int(c['size'])}"
        if c.get("x") is not None or c.get("y") is not None:
            x = int(W * float(c.get("x", 50)) / 100)
            y = int(H * float(c.get("y", pos_y)) / 100)
            pre += rf"\an2\pos({x},{y})"
        c_col = ass_color(c["color"]) if c.get("color") else col
        toks = [_clean(t) for t in str(c["text"]).split()]
        spans = _word_spans(tpl, c) if mode != "line" else None
        if mode == "line" or not spans:
            lines.append(f"Dialogue: 1,{ass_time(a)},{ass_time(b)},Sub,,0,0,0,,{{{pop}{pre}}}{mark}{_clean(c['text'])}{mark}")
            continue
        if mode == "sweep":  # colour fills the line while it is spoken
            v0, v1 = spans[0][0], spans[-1][1]
            lead = max(0, int(round((v0 - a) * 100)))
            fill = max(1, int(round((v1 - v0) * 100)))
            lines.append(f"Dialogue: 1,{ass_time(a)},{ass_time(b)},Sub,,0,0,0,,"
                         f"{{\\fad(150,150){pre}\\1c{hl}\\2c{c_col}\\k{lead}\\kf{fill}}}{mark}{' '.join(toks)}{mark}")
            continue
        # karaoke / kinetic: one event per word being spoken
        cuts = [a] + [s for s, _, _ in spans[1:]] + [b]
        cuts[1:-1] = [max(cuts[0], x) for x in cuts[1:-1]]
        for n in range(len(spans)):
            s, e = cuts[n], cuts[n + 1]
            if e - s < 0.01:
                continue
            parts = []
            for m, t in enumerate(toks):
                if m == n:
                    grow = r"\t(0,90,\fscx%d\fscy%d)" % (scale, scale) if mode == "karaoke" else (
                        r"\fscx70\fscy70\t(0,120,\fscx%d\fscy%d)" % (scale, scale))
                    parts.append(f"{{\\1c{hl}\\fscx100\\fscy100{grow}}}{t}{{\\1c{c_col}\\fscx100\\fscy100}}")
                elif mode == "kinetic" and m > n:
                    parts.append(f"{{\\alpha&HFF&}}{t}{{\\alpha&H00&}}")  # not spoken yet: keeps its place
                else:
                    parts.append(t)
            fade = r"\fad(80,0)" if n == 0 else ""
            if n == len(spans) - 1:
                fade = r"\fad(0,80)" if n else r"\fad(80,80)"
            lines.append(f"Dialogue: 1,{ass_time(s)},{ass_time(e)},Sub,,0,0,0,,{{{fade}{pre}}}{mark}{' '.join(parts)}{mark}")
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return path
