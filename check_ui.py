#!/usr/bin/env python3
"""Headless smoke check for index.html.

Usage: python3 check_ui.py
Needs Chromium and Playwright (already installed on this sandbox).
"""
import sys
from pathlib import Path
from playwright.sync_api import sync_playwright

HERE = Path(__file__).resolve().parent
URL = (HERE / "index.html").as_uri()


def main():
    failures = []
    with sync_playwright() as p:
        browser = p.chromium.launch(executable_path="/usr/bin/chromium", args=["--no-sandbox"])
        page = browser.new_page(viewport={"width": 1440, "height": 900})
        errors = []
        page.on("pageerror", lambda e: errors.append(str(e)))
        page.on("console", lambda m: errors.append(m.text) if m.type == "error" else None)
        page.goto(URL)
        page.evaluate("localStorage.clear()")
        page.reload()
        page.wait_for_timeout(300)

        total = page.locator(".home-nums .v").first.inner_text()
        if total != "6,143":
            failures.append(f"home total {total!r} != 6,143")
        if page.locator(".card").count() != 4:
            failures.append("home should list four subjects")

        # every subject and chapter opens cleanly
        for sid in ("ds", "co", "os", "cn"):
            page.click(f'.subj[data-sid="{sid}"]')
            page.wait_for_timeout(80)
            n = page.locator(".chap").count()
            if n < 5:
                failures.append(f"{sid}: only {n} chapters in index")
            for i in range(n):
                page.click(f'.chap[data-ch="{i}"]')
                page.wait_for_timeout(30)
                title = page.locator(".doc-title").inner_text()
                if not title.strip():
                    failures.append(f"{sid}/{i}: empty title")

        # search + jump to a deep node
        page.fill("#q", "快速排序")
        page.wait_for_timeout(300)
        if page.locator(".res-item").count() == 0:
            failures.append("search '快速排序' returned nothing")
        else:
            page.locator(".res-item").first.click()
            page.wait_for_timeout(400)
            if page.evaluate("document.activeElement && document.activeElement.classList.contains('row')") is not True:
                failures.append("jump did not focus the target row")

        # marking a leaf
        page.click('[data-act="expand"]')
        page.wait_for_timeout(200)
        page.locator("#tree li.leaf > .row").first.click()
        page.wait_for_timeout(100)
        if page.locator("#markn").inner_text() == "0":
            failures.append("marking a leaf did not update the counter")

        # graph view toggles
        page.click('[data-act="graph"]')
        page.wait_for_timeout(150)
        page.locator(".gnode.d1 > .grow").first.click()
        if page.locator(".gnode.d1.open").count() == 0:
            failures.append("graph node did not expand")
        page.click('[data-act="back"]')
        page.wait_for_timeout(100)

        # no horizontal overflow at phone/tablet widths
        for width in (320, 360, 430, 820):
            page.set_viewport_size({"width": width, "height": 900})
            page.wait_for_timeout(80)
            sw, cw = page.evaluate("[document.documentElement.scrollWidth, document.documentElement.clientWidth]")
            if sw > cw:
                failures.append(f"horizontal overflow at {width}px: {sw} > {cw}")

        if errors:
            failures.append("JS errors: " + " | ".join(errors[:5]))
        browser.close()

    if failures:
        print("FAIL")
        for f in failures:
            print(" -", f)
        return 1
    print("ok: all UI checks passed")
    return 0


if __name__ == "__main__":
    sys.exit(main())
