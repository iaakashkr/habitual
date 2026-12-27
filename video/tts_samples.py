"""Short voice samples so the user can pick the most natural one (Kokoro, local, Apache-2.0)."""

from pathlib import Path

import numpy as np
import soundfile as sf
from kokoro import KPipeline

OUT = Path(__file__).resolve().parent / "out" / "samples"
OUT.mkdir(parents=True, exist_ok=True)
TEXT = ("So, before every match, Cloud9's coaches sit and scrub through hours of VODs, right? "
        "Basically they want to know two things. Where does the other team put its utility, "
        "and where is their Operator player sitting?")

for lang, voice in [("a", "hm_omega"), ("a", "hm_psi"), ("h", "hm_omega"), ("a", "am_michael"), ("b", "bm_george")]:
    pipe = KPipeline(lang_code=lang, repo_id="hexgrad/Kokoro-82M")
    audio = [a for _, _, a in pipe(TEXT, voice=voice, speed=1.0)]
    wav = np.concatenate([np.asarray(a) for a in audio])
    path = OUT / f"sample_{lang}_{voice}.wav"
    sf.write(path, wav, 24000)
    print("ok", path.name, f"{len(wav) / 24000:.1f}s")
