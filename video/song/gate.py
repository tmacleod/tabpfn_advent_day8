"""Check song takes before anyone hears them: tempo, where the kick stops, voice pitch, and which words can be heard.
Run with a venv that has demucs, librosa and faster-whisper:  python -I gate.py lyrics.txt take1.mp3 take2.mp3 ..."""
import difflib, re, subprocess, sys
from pathlib import Path
import librosa, numpy as np
from faster_whisper import WhisperModel

lyr, takes = Path(sys.argv[1]), [Path(p) for p in sys.argv[2:]]
sep = takes[0].parent / "sep"
todo = [t for t in takes if not (sep / "htdemucs" / t.stem / "vocals.wav").exists()]
if todo: subprocess.run([sys.executable, "-I", "-m", "demucs", "-n", "htdemucs", "-o", str(sep), *map(str, todo)], check=True, capture_output=True)
wm = WhisperModel("large-v3", device="cuda", compute_type="float16")
words = lambda s: re.findall(r"[a-z]+|\d+", s.lower())
sheet = words(re.sub(r"\[.*?\]", "", lyr.read_text()))
for t in takes:
    y, sr = librosa.load(t, sr=22050)
    S = np.abs(librosa.stft(y, n_fft=2048, hop_length=512)); f = librosa.fft_frequencies(sr=sr, n_fft=2048)
    tt = librosa.frames_to_time(np.arange(S.shape[1]), sr=sr, hop_length=512); low = S[(f > 35) & (f < 120)].sum(0)
    env = np.maximum(0, np.diff(low, prepend=low[0]))
    bpm = float(np.atleast_1d(librosa.feature.tempo(onset_envelope=env, sr=sr, start_bpm=142))[0])
    k = np.array([low[(tt >= s) & (tt < s + 2)].mean() for s in np.arange(0, len(y) / sr - 2, 2)]); k = 20 * np.log10(k / k.max() + 1e-9)
    print(f"\n== {t.name}: {len(y)/sr:.1f} s, about {bpm:.0f} BPM, brightness {np.median(librosa.feature.spectral_centroid(S=S, sr=sr)):.0f} Hz")
    print("   low end every 2 s (dB under peak):", " ".join(f"{i*2}:{v:.0f}" for i, v in enumerate(k)))
    v, _ = librosa.load(sep / "htdemucs" / t.stem / "vocals.wav", sr=16000)
    f0, on, _ = librosa.pyin(v, fmin=60, fmax=400, sr=16000, frame_length=1024, hop_length=320); ft = np.arange(len(f0)) * .02
    segs = list(wm.transcribe(v, language="en", condition_on_previous_text=False)[0])
    heard = words(" ".join(s.text for s in segs))
    hit = sum(m.size for m in difflib.SequenceMatcher(None, sheet, heard, autojunk=False).get_matching_blocks())
    for s in segs:
        m = (ft >= s.start) & (ft <= s.end) & on
        print(f"   {s.start:6.1f}-{s.end:5.1f} {np.median(f0[m]) if m.sum() > 3 else 0:4.0f} Hz | {s.text.strip()}")
    print(f"   words heard in order: {hit}/{len(sheet)} = {hit/len(sheet):.0%}")
