"""Record each app scene with Playwright (the app must be running on localhost:8501)."""

import json
import os
import subprocess
import time
from pathlib import Path

from playwright.sync_api import Page, sync_playwright

HERE = Path(__file__).resolve().parent
OUT = HERE / "out"
VOICE = Path(os.environ.get("VOICE_DIR", OUT))
EXT = os.environ.get("VOICE_EXT", "mp3")
URL = "http://localhost:8501"
W, H = 1600, 900


def duration(mp3: Path) -> float:
    r = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(mp3)],
                       capture_output=True, text=True, check=True)
    return float(r.stdout.strip())


def settle(page: Page, extra: float = 1.0) -> None:
    page.wait_for_timeout(800)
    try:
        page.wait_for_selector('[data-testid="stStatusWidget"]', state="detached", timeout=60000)
    except Exception:
        pass
    page.wait_for_timeout(int(extra * 1000))


def selectbox(page: Page, label: str):
    return (page.locator('[data-testid="stSelectbox"]')
            .filter(has=page.locator('[data-testid="stWidgetLabel"]', has_text=label)).first)


def pick(page: Page, label: str, text: str) -> None:
    page.get_by_role("combobox", name=label, exact=True).first.click()
    page.keyboard.type(text, delay=60)
    page.wait_for_timeout(400)
    page.keyboard.press("Enter")
    settle(page)


def radio(page: Page, text: str) -> None:
    page.get_by_text(text, exact=True).first.click()
    settle(page)


def tab(page: Page, name: str) -> None:
    page.get_by_role("tab", name=name).click()
    settle(page, 1.5)


def scroll(page: Page, total_px: int, seconds: float) -> None:
    steps = max(1, int(seconds * 10))
    for _ in range(steps):
        page.mouse.wheel(0, total_px / steps)
        page.wait_for_timeout(100)


def setup_report(page: Page) -> None:
    pick(page, "Roster", "Cloud9")
    pick(page, "Scouting", "Opponent")
    pick(page, "Team", "NRG")
    pick(page, "Map", "Lotus")
    pick(page, "Side", "Defense")


def play_report(page: Page, d: float) -> None:
    page.mouse.move(1150, 330)
    page.wait_for_timeout(int(d * 450))
    scroll(page, 600, d * 0.35)
    page.wait_for_timeout(int(d * 150))


def setup_utility(page: Page) -> None:
    setup_report(page)
    tab(page, "Utility")


def play_utility(page: Page, d: float) -> None:
    page.wait_for_timeout(int(d * 200))
    page.get_by_role("combobox", name="Round time", exact=True).first.click()
    page.wait_for_timeout(700)
    page.get_by_role("option", name="setup (buy phase)").click()
    settle(page, 1.0)
    scroll(page, 700, d * 0.3)
    page.wait_for_timeout(int(d * 250))


def setup_economy(page: Page) -> None:
    setup_report(page)


def play_economy(page: Page, d: float) -> None:
    page.wait_for_timeout(int(d * 120))
    pick(page, "Round type", "Full buys")
    page.mouse.move(1150, 330)
    page.wait_for_timeout(int(d * 300))
    # Room below the page so the buttons can scroll above the burned-in subtitles.
    page.add_style_tag(content=".footer { margin-bottom: 320px; }")
    btn = page.get_by_role("button", name="Download brief (print to PDF)")
    btn.evaluate("e => e.scrollIntoView({block: \"center\", behavior: \"smooth\"})")
    page.wait_for_timeout(800)
    btn.hover()
    page.wait_for_timeout(int(d * 300))


def setup_operator(page: Page) -> None:
    pick(page, "Roster", "Cloud9")
    pick(page, "Scouting", "Opponent")
    pick(page, "Team", "MIBR (1)")
    pick(page, "Map", "Split")
    pick(page, "Side", "Defense")
    tab(page, "Operator")


def play_operator(page: Page, d: float) -> None:
    page.wait_for_timeout(int(d * 500))
    scroll(page, 350, d * 0.2)
    page.wait_for_timeout(int(d * 300))


def setup_self(page: Page) -> None:
    pick(page, "Roster", "Cloud9")
    pick(page, "Scouting", "Self-scout")
    pick(page, "Side", "Defense")


def play_self(page: Page, d: float) -> None:
    page.mouse.move(1150, 330)
    page.wait_for_timeout(int(d * 1000))


def setup_track(page: Page) -> None:
    setup_report(page)
    tab(page, "Track record")


def play_track(page: Page, d: float) -> None:
    page.wait_for_timeout(int(d * 450))
    scroll(page, 500, d * 0.3)
    page.wait_for_timeout(int(d * 250))


SCENES = {
    "report": (setup_report, play_report),
    "utility": (setup_utility, play_utility),
    "economy": (setup_economy, play_economy),
    "operator": (setup_operator, play_operator),
    "self": (setup_self, play_self),
    "track": (setup_track, play_track),
}


def main() -> None:
    script = json.loads((HERE / os.environ.get("SCRIPT", "script.json")).read_text(encoding="utf-8"))
    offsets = {}
    with sync_playwright() as p:
        browser = p.chromium.launch()
        warm = browser.new_page(viewport={"width": W, "height": H})
        warm.goto(URL)
        settle(warm, 3)
        for name, (setup, _) in SCENES.items():
            setup(warm)
        warm.close()
        for seg in script:
            if seg["scene"] not in SCENES:
                continue
            setup, play = SCENES[seg["scene"]]
            d = duration(VOICE / f"{seg['id']}.{EXT}") + 1.0
            ctx = browser.new_context(viewport={"width": W, "height": H}, record_video_dir=str(OUT / "raw"),
                                      record_video_size={"width": W, "height": H})
            t0 = time.monotonic()
            page = ctx.new_page()
            page.goto(URL)
            settle(page, 2)
            setup(page)
            page.mouse.move(W - 5, H - 5)
            settle(page, 1)
            ready = time.monotonic() - t0
            play(page, d)
            page.wait_for_timeout(500)
            video_path = page.video.path()
            ctx.close()
            target = OUT / f"{seg['id']}.webm"
            Path(video_path).replace(target)
            offsets[seg["id"]] = {"start": ready, "duration": d}
            print(seg["id"], "ready at", round(ready, 1), "s, length", round(d, 1))
        browser.close()
    (OUT / "offsets.json").write_text(json.dumps(offsets, indent=1), encoding="utf-8")


if __name__ == "__main__":
    main()
