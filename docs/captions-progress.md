# Captions / template work - progress (for resuming)

Plan order (from the "শর্টস স্টুডিও – কাজের লিস্ট" sheet, rows #18-27):
#18 -> #20 -> #19 -> #25 (+#22 Vistara) -> #22 Tiny Toon/Nafse -> #24 -> #23 -> #21 -> #26 -> #27

Work branch: `captions-wip` (merged into main only after a GitHub test passes).

## Status
- [x] #18 word timing - on main since 2 Dec 2026 (maker/word_timing.py). Whisper for English;
      Bangla/Arabic/Urdu use the length-based spread (Whisper 'small' could not understand Bangla).
- [ ] #20 JSON template - IN PROGRESS
  - [x] maker/template.py: build() + to_ass() with modes line/karaoke/kinetic/sweep
  - [x] make_short.py: template drives the subtitles; same render also writes <name>.clean.mp4 (no text)
        and <name>.template.json
  - [ ] run_queue.py: upload clean.mp4 + template.json into the same Release; save templates/<tag>.json
  - [ ] maker/rerender.py + .github/workflows/rerender.yml: edits/<tag>.json -> new video from clean.mp4
  - [ ] GitHub test on branch, then merge
- [ ] #19 karaoke (mode exists in template.py; needs visual check + turning on per channel)
- [ ] #25/#22 Vistara kinetic test, Tiny Toon karaoke, Nafse sweep
- [ ] #24 Flow clips, #23 Gemini format, #21 editor, #26 Bangla timing, #27 TRADE IT service
