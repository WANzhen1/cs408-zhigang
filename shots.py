#!/usr/bin/env python3
"""Capture screenshots of the main states for visual review.

Usage: python3 shots.py [outdir]
Writes home.png, chapter.png, expanded.png, search.png, graph.png,
chapter-narrow.png and home-narrow.png.
"""
import sys
from pathlib import Path
from playwright.sync_api import sync_playwright

HERE = Path(__file__).resolve().parent
OUT = Path(sys.argv[1] if len(sys.argv) > 1 else "/tmp/408shots")
OUT.mkdir(parents=True, exist_ok=True)
URL = (HERE / "index.html").as_uri()


def shot(pg, name, full=False):
    pg.screenshot(path=str(OUT / name), full_page=full)
    print("saved", OUT / name)


with sync_playwright() as p:
    b = p.chromium.launch(executable_path="/usr/bin/chromium", args=["--no-sandbox"])
    pg = b.new_page(viewport={"width": 1440, "height": 900})
    pg.goto(URL)
    pg.evaluate("localStorage.clear()")
    pg.reload()
    pg.wait_for_timeout(250)
    shot(pg, "home.png")

    pg.click('.subj[data-sid="ds"]')
    pg.wait_for_timeout(250)
    shot(pg, "chapter.png")

    pg.click('[data-act="expand"]')
    pg.wait_for_timeout(300)
    shot(pg, "expanded.png")

    pg.fill("#q", "进程")
    pg.wait_for_timeout(400)
    shot(pg, "search.png")

    pg.fill("#q", "")
    pg.dispatch_event("#q", "input")
    pg.wait_for_timeout(300)
    pg.click('.subj[data-sid="os"]')
    pg.wait_for_timeout(200)
    pg.click('[data-act="graph"]')
    pg.wait_for_timeout(250)
    shot(pg, "graph.png")

    pg.set_viewport_size({"width": 820, "height": 1000})
    pg.click('[data-act="back"]')
    pg.wait_for_timeout(250)
    shot(pg, "chapter-narrow.png")
    pass
    pg.wait_for_timeout(200)

    pg.set_viewport_size({"width": 430, "height": 900})
    pg.evaluate("document.querySelector('.crumbs [data-act=home]').click()")
    pg.wait_for_timeout(250)
    shot(pg, "home-narrow.png")
    b.close()
print("done")
