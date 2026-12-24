import sys, json, pathlib
sys.path.insert(0,"maker")
import soundfile as sf, torch
import make_short as m
from faster_whisper import WhisperModel
out=pathlib.Path("out"); out.mkdir(exist_ok=True)
V={"a":("সদকা, আত্মীয়তার টান,",.95),"b":("সদকা আর আত্মীয়তার টান,",.88),"c":("সদকা, আত্তীয়তার টান।",.88)}
t=m.OmniVoiceTTS({"language":"bn","_voice_id":"nafse-kontho","voice_speed":0.9,"quality_steps":32},out)
for k,(s,sp) in V.items():
    t.speed=sp
    for seed in (3,11,29):
        torch.manual_seed(seed); sf.write(out/f"w7{k}_{seed}.wav",t.say(s),m.SR); print(k,seed,flush=True)
del t
w=WhisperModel("large-v3",device="cpu",compute_type="int8"); r={}
for p in sorted(out.glob("w7*.wav")):
    g=list(w.transcribe(str(p),language="bn",beam_size=5)[0]); r[p.name]=[" ".join(x.text for x in g),round(min([x.avg_logprob for x in g] or [-9]),2)]
(out/"check3.json").write_text(json.dumps(r,ensure_ascii=False,indent=1),encoding="utf-8")
