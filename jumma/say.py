import sys, json, pathlib
sys.path.insert(0,"maker")
import numpy as np, soundfile as sf, torch
import make_short as m
L=["সপ্তাহের সেরা সকাল।",
"জুম্মার পবিত্রতা শুরু হয় গোসল ও পরিচ্ছন্নতা দিয়ে।",
"সূরা কাহফের আলো,",
"আর রাসুল সাল্লাল্লাহু আলাইহি ওয়া সাল্লামের ওপর দরুদে, ভরে ওঠে পুরো সপ্তাহ।",
"আগেভাগে মসজিদে যাওয়া,",
"আর খুতবার সময় পূর্ণ নীরবতা।",
"সদকা, আত্মীয়তার টান,",
"আর মাগরিবের আগের কবুলিয়াতের মুহূর্ত। এই হলো জুম্মা।",
"আল্লাহ আমাদের সবার জুম্মা কবুল করুন। আমিন।"]
out=pathlib.Path("out"); out.mkdir(exist_ok=True)
cfg={"language":"bn","_voice_id":"nafse-kontho","voice_speed":0.95,"quality_steps":32}
t=m.OmniVoiceTTS(cfg,out)
for take in (1,2):
    torch.manual_seed(take*7)
    for i,s in enumerate(L,1):
        a=t.say(s); sf.write(out/f"v{i}_t{take}.wav",a,m.SR); print(take,i,len(a)/m.SR,flush=True)
# transcribe back as a check
from faster_whisper import WhisperModel
w=WhisperModel("small",device="cpu",compute_type="int8")
r={}
for p in sorted(out.glob("*.wav")):
    r[p.name]=" ".join(x.text for x in w.transcribe(str(p),language="bn")[0])
(out/"check.json").write_text(json.dumps(r,ensure_ascii=False,indent=1),encoding="utf-8")
