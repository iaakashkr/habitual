"""Screenshots of each tab for design review (app must run on localhost:8501)."""

from pathlib import Path

from playwright.sync_api import sync_playwright

OUT = Path(__file__).resolve().parent / "out" / "screens"
OUT.mkdir(parents=True, exist_ok=True)

with sync_playwright() as p:
    b = p.chromium.launch()
    page = b.new_page(viewport={"width": 1600, "height": 900})
    page.goto("http://localhost:8501")
    page.wait_for_timeout(15000)
    for tab in ["Report", "Utility", "Operator", "Track record"]:
        page.get_by_role("tab", name=tab).click()
        page.wait_for_timeout(6000)
        page.screenshot(path=str(OUT / f"{tab.lower().replace(' ', '_')}.png"))
        print("saved", tab)
    b.close()
