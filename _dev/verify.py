#!/usr/bin/env python3
"""Headless verification for the AI media vocabulary quiz page (v2).

Usage:  python3 _dev/verify.py
Needs:  playwright (chromium). If system libs are missing, set LD_LIBRARY_PATH
        to the directory holding the browser libraries.
Checks 390px / 768px / 1280px layouts, 32 term cards, real-sound buttons,
        quick keyword chips, the image/video prompt builder, and console errors.
"""
import os
import sys

from playwright.sync_api import sync_playwright

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
URL = "file://" + os.path.join(ROOT, "index.html")

fails = []


def check(cond, label):
    print(("PASS  " if cond else "FAIL  ") + label)
    if not cond:
        fails.append(label)


def run(p, width, height, tag):
    ctx = p.chromium.new_context(viewport={"width": width, "height": height})
    page = ctx.new_page()
    errors = []
    page.on("pageerror", lambda e: errors.append(str(e)))
    page.on("console", lambda m: errors.append(m.type + ": " + m.text) if m.type == "error" else None)
    page.goto(URL)
    page.wait_for_timeout(900)

    check(page.title() == "AI 이미지·영상·음성 핵심 용어 퀴즈", tag + " title")
    check(page.eval_on_selector("html", "e=>e.hasAttribute('data-wide')"), tag + " html[data-wide]")
    check(page.eval_on_selector_all(".card", "e=>e.length") == 32, tag + " 32 term cards")
    check(page.eval_on_selector_all(".demo", "e=>e.length") == 21, tag + " 21 motion demos")
    check(page.eval_on_selector_all(".card .media > img", "e=>e.length") == 11, tag + " 11 example images")
    check(page.evaluate("()=>document.documentElement.scrollWidth<=document.documentElement.clientWidth"),
          tag + " no horizontal overflow")

    srcs = page.eval_on_selector_all("img", "els=>[...new Set(els.map(i=>i.getAttribute('src')))]")
    missing = [s for s in srcs if s and not os.path.exists(os.path.join(ROOT, s))]
    check(not missing, tag + " all image paths exist on disk")

    check(page.eval_on_selector_all("[data-sound]", "e=>e.length") >= 10, tag + " sound buttons present")
    check(page.eval_on_selector_all("a[href*='youtube.com']", "e=>e.length") >= 3, tag + " youtube links")
    check(page.eval_on_selector_all("a[href*='cafe.naver.com/gptdohye']", "e=>e.length") >= 2, tag + " cafe links")

    page.click("[data-quick='1']")
    page.wait_for_timeout(250)
    n = page.eval_on_selector_all(".card", "e=>e.length")
    check(1 <= n < 32, tag + " quick chip filters (%d)" % n)
    page.click("[data-quick='1']")
    page.wait_for_timeout(200)

    page.locator("[data-tab='practice']:visible").first.click()
    page.wait_for_timeout(250)
    check(page.eval_on_selector_all(".pstep", "e=>e.length") == 5, tag + " 5 practice steps (image)")
    page.click("[data-pick='style'][data-idx='4']")
    page.click("[data-pick='shot'][data-idx='1']")
    page.wait_for_timeout(200)
    txt = page.inner_text("#pPreview pre")
    check("watercolor" in txt and "low angle" in txt, tag + " image prompt built")
    page.click("[data-pmode='video']")
    page.wait_for_timeout(250)
    page.click("[data-pick='move'][data-idx='2']")
    page.wait_for_timeout(200)
    check("orbit" in page.inner_text("#pPreview pre"), tag + " video prompt built")
    check(not errors, tag + " no console errors " + str(errors[:3]))

    ctx.close()


def main():
    with sync_playwright() as p:
        browser = p.chromium.launch()
        try:
            for tag, w, h in [("390px", 390, 844), ("768px", 768, 1024), ("1280px", 1280, 800)]:
                class _P:
                    chromium = browser
                run(_P, w, h, tag)
        finally:
            browser.close()
    print("FAILS:", fails)
    sys.exit(1 if fails else 0)


if __name__ == "__main__":
    main()
