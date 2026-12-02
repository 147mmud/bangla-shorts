# Captions / template work - progress (for resuming)

Plan order (from the "শর্টস স্টুডিও – কাজের লিস্ট" sheet, rows #18-27):
#18 -> #20 -> #19 -> #25 (+#22 Vistara) -> #22 Tiny Toon/Nafse -> #24 -> #23 -> #21 -> #26 -> #27

Work branch: `captions-wip` (merged into main only after a GitHub test passes).

## Status
- [x] #18 word timing - on main since 2 Dec 2026 (maker/word_timing.py). Whisper for English;
      Bangla/Arabic/Urdu use the length-based spread (Whisper 'small' could not understand Bangla).
- [x] #20 JSON template - on main since 2 Dec 2026 (tested on branch: video + text edit both worked)
  - [x] maker/template.py: build() + to_ass() with modes line/karaoke/kinetic/sweep
  - [x] make_short.py: template drives the subtitles; same render also writes <name>.clean.mp4 (no text)
        and <name>.template.json
  - [x] run_queue.py: uploads clean.mp4 into the same Release; saves templates/<tag>.json
  - [x] maker/rerender.py + .github/workflows/rerender.yml (tested locally)
  - [x] config.yml: caption_mode per channel (nafse sweep, tinytoon karaoke, vistara kinetic); script can say `captions: ...`
  - [x] GitHub test on branch captions-wip: Vistara kinetic video (Whisper 100%) + text edit (karaoke, typo, colour) OK
- [x] #19 karaoke - on (Tiny Toon). Checked on Bangla + English renders.
- [x] #25/#22 Vistara kinetic (tested on GitHub), Tiny Toon karaoke, Nafse sweep (checked locally)
- [x] #24 Flow clips: covered - Flow videos are finished by the same cloud code (same captions)
- [x] #23 Gemini format: docs/gemini-script-format.md (user pastes it into the Gem)
- [x] #21 editor: "✏️ লেখা" button in the claude.ai Shorts Studio artifact (fcc542b0...), writes edits/<tag>.json. Desktop copy of the page not updated yet (ask user where it is)
- [x] #26 Bangla timing: MMS forced alignment (ctc-forced-aligner) for bn/ar/ur - tested on GitHub: 100% of words, real pauses. Spread stays as fallback.
- [ ] #27 TRADE IT service - business step, not code (offer Bangla promo reels to clients)

## 2 Dec 2026 - Nafse picture rule changed (user)
Islamic images only; people allowed in modest Islamic dress (women in hijab). Done in: maker/ai_tools.py,
maker/make_short.py (NO_PEOPLE), docs/flow-agent.md, docs/gemini-script-format.md, claude.ai Shorts Studio.
Desktop\Claude outputs\shorts-studio.html updated too (2 Dec).

## GIF support (started 2 Dec 2026, branch gif-support)
- [x] maker: media_kind() sniffs GIF/clip by first bytes; own pictures, approval pictures (approve/<name>/sNN.gif)
      and my_images accept .gif (and short .mp4/.webm clips); GIF loops for its whole scene, fills 1080x1920.
      "like" mode on a GIF = used as it is. Tested locally (new short + approval flow).
- [x] Shorts Studio (desktop + claude.ai): GIF uploaded as it is (no JPEG conversion), drag & drop
      onto "নিজের ছবি" box and onto each approval card
- [x] GitHub test on branch gif-support: 2 GIFs (one saved as .jpg) moved in the video - merged to main 2 Dec
