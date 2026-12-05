"""Render each slide of docs/slides/slides.html to a 1920x1080 PNG (Playwright + the installed Chrome)."""
from pathlib import Path

from playwright.sync_api import sync_playwright

HERE = Path(__file__).parent
out = HERE / "slides"
out.mkdir(exist_ok=True)
with sync_playwright() as p:
    b = p.chromium.launch(channel="chrome", headless=False, args=["--headless=new", "--hide-scrollbars"])
    pg = b.new_page(viewport={"width": 1280, "height": 720}, device_scale_factor=1.5)
    pg.goto((HERE.parents[1] / "docs" / "slides" / "slides.html").as_uri())
    pg.add_style_tag(content="html,body{overflow:hidden!important} ::-webkit-scrollbar{display:none}")
    pg.wait_for_timeout(500)
    for n in range(1, 11):
        pg.locator(f'section[data-n="{n}"]').screenshot(path=str(out / f"slide{n:02d}.png"))
        print("slide", n)
    b.close()
