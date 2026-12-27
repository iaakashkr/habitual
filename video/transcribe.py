"""Transcribe a voice recording with word timestamps (local faster-whisper) and report loudness/silences."""

import json
import subprocess
import sys
from pathlib import Path

import numpy as np
from faster_whisper import WhisperModel

path = Path(sys.argv[1])
pcm = subprocess.run(["ffmpeg", "-v", "error", "-i", str(path), "-ac", "1", "-ar", "16000", "-f", "f32le", "-"],
                     capture_output=True, check=True).stdout
audio = np.frombuffer(pcm, dtype=np.float32)
model = WhisperModel("small.en", device="cpu", compute_type="int8")
segments, info = model.transcribe(audio, word_timestamps=True, vad_filter=True)
words = []
for seg in segments:
    print(f"[{seg.start:6.2f} - {seg.end:6.2f}] {seg.text.strip()}")
    words += [{"w": w.word, "s": round(w.start, 2), "e": round(w.end, 2), "p": round(w.probability, 2)} for w in seg.words]
out = path.with_suffix(".words.json") if len(sys.argv) < 3 else Path(sys.argv[2])
out.write_text(json.dumps(words, indent=0), encoding="utf-8")
low = [w for w in words if w["p"] < 0.5]
print(f"\nwords: {len(words)}, unclear words: {len(low)} -> {[w['w'] for w in low][:15]}")
