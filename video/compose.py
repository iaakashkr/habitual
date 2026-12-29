"""Cut each recorded scene to its voiceover, add title/outro cards and burned-in subtitles, join them."""

import json
import os
import subprocess
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

HERE = Path(__file__).resolve().parent
OUT = HERE / "out"
VOICE = Path(os.environ.get("VOICE_DIR", OUT))
EXT = os.environ.get("VOICE_EXT", "mp3")
FINAL = os.environ.get("FINAL", "c9_scout_demo.mp4")
W, H = 1600, 900
BG, BLUE, TEXT, MUTED = "#0F1923", "#FF4655", "#ECE8E1", "#9AA3AB"
FONT_DIR = Path("C:/Windows/Fonts")
LEAD = 0.4  # seconds of picture before the voice starts
SUB_STYLE = ("FontName=Segoe UI,FontSize=15,PrimaryColour=&H00FFFFFF,OutlineColour=&H40000000,"
             "BackColour=&H40000000,BorderStyle=3,Outline=6,Shadow=0,MarginV=24")


def font(bold: bool, size: int) -> ImageFont.FreeTypeFont:
    return ImageFont.truetype(str(FONT_DIR / ("segoeuib.ttf" if bold else "segoeui.ttf")), size)


def card(path: Path, title_a: str, title_b: str, lines: list[str]) -> None:
    img = Image.new("RGB", (W, H), BG)
    d = ImageDraw.Draw(img)
    big = font(True, 96)
    wa = d.textlength(title_a, font=big)
    wb = d.textlength(title_b, font=big)
    x = (W - wa - wb) / 2
    d.text((x, 300), title_a, font=big, fill=TEXT)
    d.text((x + wa, 300), title_b, font=big, fill=BLUE)
    d.line([(W / 2 - 60, 440), (W / 2 + 60, 440)], fill=BLUE, width=3)
    y = 480
    for i, line in enumerate(lines):
        f = font(False, 34 if i == 0 else 26)
        d.text(((W - d.textlength(line, font=f)) / 2, y), line, font=f, fill=TEXT if i == 0 else MUTED)
        y += 60 if i == 0 else 44
    img.save(path)


def run(args: list[str]) -> None:
    subprocess.run(["ffmpeg", "-v", "error", "-y", *args], check=True, cwd=OUT)


def duration(p: Path) -> float:
    r = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(p)],
                       capture_output=True, text=True, check=True)
    return float(r.stdout.strip())


def shift_srt(src: Path, dst: Path, offset: float) -> None:
    def shift(ts: str) -> str:
        h, m, rest = ts.split(":")
        s, ms = rest.split(",")
        t = int(h) * 3600 + int(m) * 60 + int(s) + int(ms) / 1000 + offset
        return f"{int(t // 3600):02d}:{int(t % 3600 // 60):02d}:{int(t % 60):02d},{int(round(t % 1 * 1000)) % 1000:03d}"

    out = []
    for line in src.read_text(encoding="utf-8").splitlines():
        if " --> " in line:
            a, b = line.split(" --> ")
            line = f"{shift(a.strip())} --> {shift(b.strip())}"
        out.append(line)
    dst.write_text("\n".join(out) + "\n", encoding="utf-8")


def main() -> None:
    script = json.loads((HERE / os.environ.get("SCRIPT", "script.json")).read_text(encoding="utf-8"))
    offsets = json.loads((OUT / "offsets.json").read_text(encoding="utf-8"))
    card(OUT / "title.png", "HABIT", "UAL", ["VALORANT pre-match scouting for Cloud9 coaches",
                                              "Utility and Operator habits, with the evidence behind them"])
    card(OUT / "outro.png", "HABIT", "UAL", ["Pick an opponent. Pick a map. Know their setups.",
                                              "Sky's The Limit 2026 · Cloud9 x JetBrains"])
    shot = Image.open(HERE.parent / "docs" / "ai_showcase" / "2_junie_task3_result.png").convert("RGB")
    shot.thumbnail((W - 160, H - 230))
    tools = Image.new("RGB", (W, H), BG)
    ImageDraw.Draw(tools).text((80, 34), "Built in PyCharm  ·  Junie in the Air panel", font=font(True, 34), fill=TEXT)
    tools.paste(shot, ((W - shot.width) // 2, 100))
    tools.save(OUT / "tools.png")
    parts = []
    for seg in script:
        sid = seg["id"]
        audio = VOICE / f"{sid}.{EXT}"
        d = duration(audio) + LEAD + 0.6
        shift_srt(VOICE / f"{sid}.srt", OUT / f"{sid}_shift.srt", LEAD)
        subs = f"subtitles={sid}_shift.srt:force_style='{SUB_STYLE}'"
        if seg["scene"] in ("title", "outro", "tools"):
            video_in = ["-loop", "1", "-t", f"{d:.2f}", "-i", f"{seg['scene']}.png"]
        else:
            start = offsets[sid]["start"]
            video_in = ["-ss", f"{start:.2f}", "-t", f"{d:.2f}", "-i", f"{sid}.webm"]
        run([*video_in, "-i", str(audio),
             "-filter_complex", f"[0:v]scale={W}:{H},fps=30,format=yuv420p,{subs}[v];[1:a]adelay={int(LEAD * 1000)}|{int(LEAD * 1000)},apad[a]",
             "-map", "[v]", "-map", "[a]", "-t", f"{d:.2f}",
             "-c:v", "libx264", "-preset", "medium", "-crf", "20", "-c:a", "aac", "-b:a", "160k", "-ar", "48000",
             f"part_{sid}.mp4"])
        parts.append(f"part_{sid}.mp4")
    (OUT / "parts.txt").write_text("".join(f"file '{p}'\n" for p in parts), encoding="utf-8")
    run(["-f", "concat", "-safe", "0", "-i", "parts.txt", "-c", "copy", FINAL])
    print("video:", OUT / FINAL, f"{duration(OUT / FINAL):.1f}s")


if __name__ == "__main__":
    main()
