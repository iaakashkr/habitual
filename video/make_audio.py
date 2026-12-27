"""Voiceover for the demo video: Microsoft Edge neural TTS (en-IN, male), one clip + subtitles per scene."""

import asyncio
import json
from pathlib import Path

import edge_tts

HERE = Path(__file__).resolve().parent
OUT = HERE / "out"
VOICE = "en-IN-PrabhatNeural"


async def main() -> None:
    OUT.mkdir(exist_ok=True)
    for seg in json.loads((HERE / "script.json").read_text(encoding="utf-8")):
        comm = edge_tts.Communicate(seg["text"], VOICE, rate="+4%")
        subs = edge_tts.SubMaker()
        with open(OUT / f"{seg['id']}.mp3", "wb") as f:
            async for chunk in comm.stream():
                if chunk["type"] == "audio":
                    f.write(chunk["data"])
                elif chunk["type"] in ("WordBoundary", "SentenceBoundary"):
                    subs.feed(chunk)
        (OUT / f"{seg['id']}.srt").write_text(subs.get_srt(), encoding="utf-8")
        print("ok", seg["id"])


if __name__ == "__main__":
    asyncio.run(main())
