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
  - [x] run_queue.py: uploads clean.mp4 into the same Release; saves templates/<tag>.json
  - [x] maker/rerender.py + .github/workflows/rerender.yml (tested locally)
  - [x] config.yml: caption_mode per channel (nafse sweep, tinytoon karaoke, vistara kinetic); script can say `captions: ...`
  - [ ] GitHub test on branch: scripts/test-captions-vistara.txt pushed (makes a video on branch captions-wip),
        then push edits/<tag>.json to test rerender; then merge to main and delete the test script/results
- [ ] #19 karaoke (mode exists in template.py; needs visual check + turning on per channel)
- [ ] #25/#22 Vistara kinetic test, Tiny Toon karaoke, Nafse sweep
- [ ] #24 Flow clips, #23 Gemini format, #21 editor, #26 Bangla timing, #27 TRADE IT service
