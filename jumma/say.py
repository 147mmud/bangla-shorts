# check only: write down what each voice file says, with a large model
import json, pathlib
from faster_whisper import WhisperModel
w=WhisperModel("large-v3",device="cpu",compute_type="int8")
out=pathlib.Path("out"); out.mkdir(exist_ok=True); r={}
for p in sorted(pathlib.Path("jumma-out").glob("*.wav")):
    seg=list(w.transcribe(str(p),language="bn",beam_size=5)[0])
    r[p.name]=[" ".join(x.text for x in seg), round(min([x.avg_logprob for x in seg] or [-9]),2)]
    print(p.name,r[p.name],flush=True)
(out/"check2.json").write_text(json.dumps(r,ensure_ascii=False,indent=1),encoding="utf-8")
