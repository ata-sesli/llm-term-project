"""Record the live demo of the real Streamlit app (silent screen recording, Playwright + Chrome)."""
import base64
import json
import time
from pathlib import Path

from playwright.sync_api import sync_playwright

HERE = Path(__file__).parent
URL = "http://localhost:8501"
W, H = 1600, 900
Q1 = "Geçen ay şubelere göre ciro"
Q2 = "kadikoy subesinde gecen ay en cok satilan 3 urun"
marks = []
t0 = time.perf_counter()


def mark(name):
    marks.append((name, round(time.perf_counter() - t0, 2)))
    print(marks[-1], flush=True)


def scroll_main(pg, dy, steps=12):
    for _ in range(steps):
        pg.evaluate("dy => (document.querySelector('[data-testid=stMain]') || document.scrollingElement)"
                    ".scrollBy(0, dy)", dy / steps)
        pg.wait_for_timeout(40)


def wait_done(pg):
    pg.wait_for_timeout(600)
    pg.wait_for_function("() => !document.body.innerText.includes('SQL üretiliyor')", timeout=120_000)
    pg.wait_for_timeout(800)


def ask(pg, q):
    box = pg.get_by_role("textbox", name="Soru").first
    box.click()
    box.press("Control+A")
    box.press("Delete")
    box.type(q, delay=55)
    pg.wait_for_timeout(400)
    pg.get_by_role("button", name="Sorgula").click()
    mark(f"ask:{q}")
    wait_done(pg)
    mark("answer")


with sync_playwright() as p:
    b = p.chromium.launch(channel="chrome", headless=False, args=["--headless=new", "--hide-scrollbars"])
    # warm-up (not recorded): loads the model into GPU memory
    w = b.new_page(viewport={"width": W, "height": H})
    w.goto(URL)
    w.get_by_role("textbox", name="Soru").first.wait_for(timeout=60_000)
    ask(w, "Kaç şube var?")
    w.close()
    marks.clear()

    ctx = b.new_context(viewport={"width": W, "height": H})
    pg = ctx.new_page()
    frames_dir = HERE / "rec"
    frames_dir.mkdir(exist_ok=True)
    frames = []
    cdp = ctx.new_cdp_session(pg)

    def on_frame(params):
        i = len(frames)
        f = frames_dir / f"f{i:05d}.jpg"
        f.write_bytes(base64.b64decode(params["data"]))
        frames.append((params["metadata"]["timestamp"], f.name))
        cdp.send("Page.screencastFrameAck", {"sessionId": params["sessionId"]})

    cdp.on("Page.screencastFrame", on_frame)
    t0 = time.perf_counter()
    epoch0 = time.time()
    cdp.send("Page.startScreencast", {"format": "jpeg", "quality": 92, "maxWidth": W, "maxHeight": H,
                                      "everyNthFrame": 1})
    pg.goto(URL)
    pg.get_by_role("textbox", name="Soru").first.wait_for(timeout=60_000)
    pg.wait_for_timeout(1500)
    mark("ready")

    # 1) normal question -> SQL, table, bar chart
    ask(pg, Q1)
    pg.wait_for_timeout(2500)
    scroll_main(pg, 520)
    pg.wait_for_timeout(3500)
    mark("q1 chart shown")
    scroll_main(pg, -520)
    pg.wait_for_timeout(500)

    # 2) hard question without Turkish characters -> pipeline steps show the value match
    ask(pg, Q2)
    pg.wait_for_timeout(2500)
    scroll_main(pg, 450)
    pg.wait_for_timeout(1500)
    pg.get_by_text("Pipeline adımları").first.click()
    pg.wait_for_timeout(800)
    pg.get_by_text("Pipeline adımları").first.scroll_into_view_if_needed()
    pg.wait_for_timeout(4000)
    mark("q2 trace shown")
    scroll_main(pg, -2000, steps=16)
    pg.wait_for_timeout(600)

    # 3) method comparison on the hard question
    pg.get_by_role("tab", name="Yöntem karşılaştırma").click()
    pg.wait_for_timeout(1200)
    cbox = pg.locator("input[aria-label=\"Soru\"]:visible").first
    cbox.click()
    cbox.press("Control+A")
    cbox.press("Delete")
    cbox.type(Q2, delay=30)
    pg.wait_for_timeout(400)
    pg.get_by_role("button", name="Karşılaştır", exact=True).click()
    mark("compare start")
    pg.wait_for_function("() => document.body.innerText.includes('Son karşılaştırmanın sonuçları')",
                         timeout=240_000)
    pg.wait_for_timeout(1500)
    mark("compare done")
    scroll_main(pg, 380)
    pg.wait_for_timeout(5000)
    mark("end")
    cdp.send("Page.stopScreencast")
    end_epoch = time.time()
    ctx.close()
    b.close()

(HERE / "marks.json").write_text(json.dumps({"epoch0": epoch0, "end": end_epoch, "marks": marks, "frames": frames},
                                            ensure_ascii=False, indent=1), encoding="utf-8")
print("frames", len(frames))
