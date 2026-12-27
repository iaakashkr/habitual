"""Narration in the user's own voice (he asked for it), cloned locally with Chatterbox (MIT licence).

Usage: python video/clone_voice.py <reference.wav> [scene ids...]
"""

import json
import sys
from pathlib import Path

import torch
import torchaudio
from chatterbox.tts import ChatterboxTTS

HERE = Path(__file__).resolve().parent
OUT = HERE / "out" / "cloned"
OUT.mkdir(parents=True, exist_ok=True)

ref = sys.argv[1]
only = set(sys.argv[2:])
script = json.loads((HERE / "script_natural.json").read_text(encoding="utf-8"))
torch.manual_seed(7)
model = ChatterboxTTS.from_pretrained(device="cpu")
for seg in script:
    if only and seg["id"] not in only:
        continue
    pieces = []
    for sentence in seg["sentences"]:
        wav = model.generate(sentence, audio_prompt_path=ref, exaggeration=0.45, cfg_weight=0.5, temperature=0.7)
        pieces += [wav, torch.zeros(1, int(model.sr * 0.25))]
    audio = torch.cat(pieces, dim=1)
    torchaudio.save(str(OUT / f"{seg['id']}.wav"), audio, model.sr)
    print("ok", seg["id"], f"{audio.shape[1] / model.sr:.1f}s", flush=True)
