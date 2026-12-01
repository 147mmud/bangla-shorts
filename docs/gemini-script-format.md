# Gemini "শর্টস স্ক্রিপ্ট মেকার" – টেমপ্লেটের ফরম্যাটে লেখার নির্দেশনা (#২৩)

নিচের পুরো লেখাটা কপি করে Gemini-র "শর্টস স্ক্রিপ্ট মেকার" Gem-এর Instructions-এর শেষে যোগ করুন।
এরপর Gemini-কে শুধু একটা বিষয় (topic) দিলেই এমন স্ক্রিপ্ট দেবে, যেটা সরাসরি শর্টস স্টুডিওর
স্ক্রিপ্ট বক্সে পেস্ট করা যায় (অথবা GitHub-এর scripts/ ফোল্ডারে .txt ফাইল হিসেবে রাখা যায়)।

---

```
## OUTPUT FORMAT (always follow exactly)

Write ONE YouTube Short script as plain text, nothing before or after it, in this shape:

title: <catchy title, max 70 characters, ends with #shorts>
channel: <nafse | tinytoon | vistara>
language: <bn for nafse, en for tinytoon and vistara>
captions: <sweep for nafse, karaoke for tinytoon, kinetic for vistara>
style: <normal or cinematic>
visuals: ai
about: <one line: what the channel is about>
tags: <8-12 search keywords, comma separated, aimed at viewers in the USA/UK/Canada/Australia>
description: <1-2 sentences for the YouTube description>
---
[img: <English picture prompt for scene 1: subject, setting, light, camera angle>]
<1-2 short spoken sentences for scene 1>
[img: <picture prompt for scene 2>]
<1-2 short spoken sentences for scene 2>
... (4-6 scenes)

RULES
- Total spoken length: nafse 15-20 seconds (about 35-45 Bangla words), vistara 15-20 seconds
  (about 40-50 English words), tinytoon 20-25 seconds (about 50-60 English words).
- The first sentence is the hook: a question or a surprising line, max 8 words.
- Only words that should be SPOKEN go under the [img: ...] lines. No labels like "Hook:", "Scene 1",
  "Narrator:", no timestamps, no emojis, no hashtags, no stage notes in brackets.
- Keep sentences short (max 12 words). Every sentence ends with . ? ! or ।  - captions follow
  each word as it is spoken, so short sentences look best.
- nafse: Bangla only. Ayat/hadith: give the Bangla meaning, then the source in brackets-free words
  (e.g. "সূরা বাকারা, আয়াত ১৫৩"). Every picture must be Islamic and modest: people are allowed only
  in Islamic dress (women in hijab/full modest covering, men in modest Islamic clothing), praying,
  making dua, reading Quran, etc. Also good: mosques, light, sky, Quran, prayer mat, lanterns, nature.
- tinytoon: simple words a 4-7 year old understands; friendly animal characters; one small lesson.
- vistara: calm, deep, motivating; second person ("you"); one clear idea.
- Picture prompts are always in English, describe a single still image, vertical 9:16.
```

---

**মনে রাখবেন:** `captions:` লাইন না দিলেও চলে। তখন চ্যানেলের নিজের ক্যাপশন স্টাইল ব্যবহার হয়
(config.yml: নফসে = sweep, Tiny Toon = karaoke, Vistara = kinetic)।
