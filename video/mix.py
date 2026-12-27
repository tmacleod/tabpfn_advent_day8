"""Mix the film's sound: voices, the real heart's beeps, effects made here, and music that stops on the freeze. -> build/mix.wav"""
import json
import subprocess
from pathlib import Path

import numpy as np

H = Path(__file__).parent
SR = 48_000
MUSIC = H / "build" / "art" / "music1.mp3"
T, D = (json.loads((H / "build" / n).read_text()) for n in ("timeline.json", "data.json"))
N = int(T["end"] * SR)
rng = np.random.default_rng(0)


def read(path):
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", str(path), "-ac", "1", "-ar", str(SR), "-f", "f32le", "-"], capture_output=True, check=True).stdout
    return np.frombuffer(raw, "f4").copy()


def put(track, a, t, gain=1.0):
    i = int(t * SR)
    a = a[max(0, -i):max(0, N - i)]
    i = max(i, 0)
    track[i:i + len(a)] += gain * a


def env(n, attack, decay):
    t = np.arange(n) / SR
    return np.minimum(t / attack, 1) * np.exp(-np.maximum(t - attack, 0) / decay)


def tone(f, d, attack=.004, decay=.05):
    n = int(d * SR)
    return np.sin(2 * np.pi * f * np.arange(n) / SR) * env(n, attack, decay)


def noise(d, decay, lo=1):
    n = int(d * SR)
    x = rng.normal(0, 1, n)
    return np.convolve(x, np.ones(lo) / lo, "same") * np.sqrt(lo) * env(n, .002, decay)


def clunk(up=True):
    return .5 * noise(.35, .03, 20) + .9 * tone(85 if up else 65, .35, .002, .07) + .35 * tone(1180 if up else 820, .35, .001, .05)


voice, fx, music = np.zeros(N), np.zeros(N), np.zeros(N)
line = {l["i"]: l for l in T["lines"]}
for i, l in line.items():
    a = read(H / "build" / "audio" / f"{i:02d}.wav")
    loud = a[np.abs(a) > .02 * np.abs(a).max()]
    put(voice, a * .11 / np.sqrt(np.mean(loud ** 2)), l["start"])
S = T["scenes"]
for b in D["clips"][0]["beats"]:  # same offset as the opening trace in film.js
    t = b["t"] - 5.4 + .4
    if .3 < t < S["switch"] - .3:
        put(fx, tone(820, .12), t, .30 if t < line[0]["start"] - .1 else .10)
throw = line[7]["start"] + line[7]["dur"] - .75
put(fx, clunk(), throw, .5)
hum = np.sin(2 * np.pi * np.cumsum(np.linspace(110, 330, int((line[8]["start"] - throw - .2) * SR))) / SR)
put(fx, hum * np.linspace(0, 1, len(hum)) ** 1.5 * .07, throw)
for k in np.linspace(0, 1, 13)[:-1]:
    put(fx, tone(1900, .05, .001, .008), throw + .1 + k * (line[8]["start"] - throw - .35), .12)
put(fx, tone(1320, .7, .003, .22) + tone(1980, .7, .003, .16), line[8]["start"] - .12, .10)
for k in range(9):  # switches slammed all over the workshop, and party poppers
    put(fx, clunk(k % 2), S["party"] + .15 + .42 * k + .1 * rng.random(), .16)
for k in (0, .5, 1.3, 2.6):
    put(fx, noise(.4, .035, 3), S["party"] + k, .10)
flat = np.sin(2 * np.pi * 820 * np.arange(int(1.95 * SR)) / SR)
flat *= np.minimum(1, np.minimum(np.arange(len(flat)), np.arange(len(flat))[::-1]) / (.012 * SR))
put(fx, flat, S["freeze"], .085)
put(fx, clunk(False), line[12]["start"] + 1.35, .5)
for k in range(9):
    put(fx, tone(1500 + 60 * k, .06, .001, .012), line[17]["start"] + 4.0 + k * 1.4 / 9, .13)
for k in (0, .8, 1.6, 2.05):  # the last one comes early
    put(fx, tone(820, .14), line[22]["start"] + line[22]["dur"] + .45 + k, .22)

m = read(MUSIC)
lv = np.sqrt(np.convolve(m ** 2, np.ones(SR // 10) / (SR // 10), "same"))
quiet = lv < 10 ** (-42 / 20)
stop = next(i for i in range(60 * SR, 90 * SR, 480) if quiet[i:i + SR].all())
again = next(i for i in range(stop + SR, 100 * SR, 480) if not quiet[i])
last = max(i for i in range(100 * SR, len(m), 480) if not quiet[i])
f0, back = int(S["freeze"] * SR), int((line[22]["start"] + line[22]["dur"] + .3) * SR)
a, z = int((S["switch"] - .2) * SR), f0
seg = m[stop - (z - a):stop].copy()
seg[:SR] *= np.linspace(0, 1, SR)
seg[-int(.03 * SR):] *= np.linspace(1, 0, int(.03 * SR))
music[a:z] += seg
seg = m[again:last]
music[back - len(seg):back] += seg[:back - (back - len(seg))]
print(f"music stops at {stop / SR:.1f}, returns {again / SR:.1f}, ends {last / SR:.1f}; second part starts in the film at {(back - len(seg)) / SR:.1f}")
speech = np.convolve(np.abs(voice), np.ones(SR // 5) / (SR // 5), "same")
duck = 1 - .5 * np.clip(speech / .03, 0, 1)
duck = np.convolve(duck, np.ones(SR // 4) / (SR // 4), "same")
lift = np.ones(N)
lift[int(S["party"] * SR):f0] = 1.7
music *= .34 * duck * lift
mix = voice + fx + music
print("peak", np.abs(mix).max().round(2), "voice/music dB while speaking", round(20 * np.log10(np.sqrt(np.mean(voice[speech > .03] ** 2)) / np.sqrt(np.mean(music[speech > .03] ** 2))), 1))
mix = np.tanh(mix * 1.1) / 1.1
subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "f32le", "-ar", str(SR), "-ac", "1", "-i", "-", "-af", "loudnorm=I=-15:TP=-1.5:LRA=11", "-ar", str(SR), "-ac", "2", str(H / "build" / "mix.wav")],
               input=mix.astype("f4").tobytes(), check=True)
