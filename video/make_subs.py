"""Subtitles for each narration clip from local faster-whisper timings, with names spelled right."""

import subprocess
import sys
from pathlib import Path

import numpy as np
from faster_whisper import WhisperModel

FIXES = {"C9's scout": "C9 Scout", "C9's Scout": "C9 Scout", "C9 scout": "C9 Scout", "Aspas": "aspas",
         "aspa's": "aspas", "operator": "Operator", "Operator's": "Operator", "Cloud 9": "Cloud9",
         "razor vine": "razorvine", "Razorvine": "razorvine", "self scout": "self-scout",
         "Vice's Razorwine": "Vyse's razorvine", "Razorwine": "razorvine", "by phase": "buy phase",
         "every theme": "every team", "C9Scout": "C9 Scout", "on split": "on Split", "A tower": "A Tower",
         "C main": "C Main", "utility tab": "Utility tab", "on Defence": "on defense", "defence": "defense",
         "switch to": "Switch to", "and the data": "And the data", "habitual": "Habitual",
         "Habitual's": "Habitual", "full buy rounds": "full-buy rounds", "full by rounds": "full-buy rounds", "says, plainly": "says plainly", "about tab": "About tab", "one page brief": "one-page brief", "Juni ": "Junie ", "Junie,": "Junie,", "Pie Charm": "PyCharm", "PyChum": "PyCharm", "Pychum": "PyCharm", "pie charm": "PyCharm", "Pycharm": "PyCharm", "air panel": "Air panel", "Air Panel": "Air panel"}


def fmt(t: float) -> str:
    return f"{int(t // 3600):02d}:{int(t % 3600 // 60):02d}:{int(t % 60):02d},{int(round(t % 1 * 1000)) % 1000:03d}"


def main(folder: Path) -> None:
    model = WhisperModel("small.en", device="cpu", compute_type="int8")
    for wav in sorted(folder.glob("s*_*.wav")):
        pcm = subprocess.run(["ffmpeg", "-v", "error", "-i", str(wav), "-ac", "1", "-ar", "16000", "-f", "f32le", "-"],
                             capture_output=True, check=True).stdout
        segments, _ = model.transcribe(np.frombuffer(pcm, dtype=np.float32), vad_filter=True)
        lines = []
        for i, seg in enumerate(segments, 1):
            text = seg.text.strip()
            for bad, good in FIXES.items():
                text = text.replace(bad, good)
            lines.append(f"{i}\n{fmt(seg.start)} --> {fmt(seg.end)}\n{text}\n")
        wav.with_suffix(".srt").write_text("\n".join(lines), encoding="utf-8")
        print("subs", wav.name, len(lines), "lines")


if __name__ == "__main__":
    main(Path(sys.argv[1]))
