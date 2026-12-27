"""Time the film from the real voice clips: build/timeline.json (line starts, scene starts, mouth openness per frame)."""
import json
from pathlib import Path

import numpy as np
import soundfile as sf

H = Path(__file__).parent
FPS = 30
BEFORE = {0: 4.6, 1: 1.0, 2: .2, 3: .7, 4: .3, 5: .8, 6: .3, 7: 1.4, 8: 2.4, 9: .6, 10: 2.2, 11: .9, 12: .7, 13: 1.0,
          14: 1.4, 15: .3, 16: .9, 17: 1.2, 18: .9, 19: 1.0, 20: .3, 21: .9, 22: .5}  # seconds of silence before each line
TAIL = 3.2

lines = json.loads((H / "lines.json").read_text())
t, out, scenes = 0.0, [], {}
for i, ln in enumerate(lines):
    a, sr = sf.read(H / "build" / "audio" / f"{i:02d}.wav")
    lead = BEFORE[i]
    if ln["scene"] not in scenes:  # the scene opens inside the pause before its first line
        scenes[ln["scene"]] = 0.0 if i == 0 else round(t + min(lead * .4, .4), 3)
    t += lead
    n = int(np.ceil(len(a) / sr * FPS))
    rms = np.array([np.sqrt(np.mean(a[int(k * sr / FPS):int((k + 1) * sr / FPS)] ** 2) + 1e-12) for k in range(n)])
    out.append(dict(i=i, who=ln["who"], scene=ln["scene"], text=ln["text"], start=round(t, 3), dur=round(len(a) / sr, 3),
                    mouth=[round(float(v), 2) for v in np.clip(rms / (np.percentile(rms, 95) + 1e-9), 0, 1)]))
    t += len(a) / sr
end = round(t + TAIL, 2)
(H / "build" / "timeline.json").write_text(json.dumps(dict(fps=FPS, end=end, scenes=scenes, lines=out)))
print(end, scenes)
print([(l["i"], l["start"], l["dur"]) for l in out])
