#!/usr/bin/env python3
"""Headless verification for the AI media vocabulary quiz page (v3).

Usage:  python3 _dev/verify.py
Needs:  playwright (chromium). If system libs are missing, set LD_LIBRARY_PATH
        to the directory holding the browser libraries.

v3 spec:
  - sound removed: no speechSynthesis / AudioContext / sound buttons anywhere
  - prompt practice: 6 steps per mode (image / video), richer chips
  - both Korean and English prompts assembled, each with its own copy button
  - Korean glossary line explaining every English keyword
Checks 390x844 (mobile) and 1280x800 (desktop), plus console errors,
horizontal overflow and the image files on disk.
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


def tap(page, sel):
    """Scroll the chip into the free band (below the sticky preview, above the
    bottom tab bar) and click it like a finger would."""
    page.eval_on_selector(sel, "e=>{const r=e.getBoundingClientRect(); window.scrollBy(0, r.top - window.innerHeight*0.62);}")
    page.wait_for_timeout(70)
    page.click(sel, timeout=5000)


def run(browser, width, height, tag):
    ctx = browser.new_context(viewport={"width": width, "height": height})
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
    check(page.eval_on_selector_all("#pane-glossary .card[data-id='tts'] .audiodemo", "e=>e.length") == 1,
          tag + " audio card keeps visual demo")

    srcs = page.eval_on_selector_all("img", "els=>[...new Set(els.map(i=>i.getAttribute('src')))]")
    missing = [s for s in srcs if s and not os.path.exists(os.path.join(ROOT, s))]
    check(not missing, tag + " all image paths exist on disk")

    # --- sound completely removed ---
    src = page.content()
    check(page.eval_on_selector_all("[data-sound]", "e=>e.length") == 0, tag + " no sound buttons")
    check(page.eval_on_selector_all("[data-lbl]", "e=>e.length") == 0, tag + " no sound labels")
    check("speechSynthesis" not in src, tag + " no speechSynthesis")
    check("AudioContext" not in src, tag + " no AudioContext")
    check("소리 듣기" not in src, tag + " no '소리 듣기' text")

    check(page.eval_on_selector_all("a[href*='youtube.com']", "e=>e.length") >= 3, tag + " youtube links")
    check(page.eval_on_selector_all("a[href*='cafe.naver.com/gptdohye']", "e=>e.length") >= 2, tag + " cafe links")

    page.click("[data-quick='1']")
    page.wait_for_timeout(250)
    n = page.eval_on_selector_all(".card", "e=>e.length")
    check(1 <= n < 32, tag + " quick chip filters (%d)" % n)
    page.click("[data-quick='1']")
    page.wait_for_timeout(200)

    # --- practice: image mode ---
    page.locator("[data-tab='practice']:visible").first.click()
    page.wait_for_timeout(250)
    check(page.eval_on_selector_all(".pstep", "e=>e.length") == 6, tag + " 6 steps (image)")
    check(page.eval_on_selector_all("#pPreview .pblock", "e=>e.length") == 2, tag + " KR + EN prompt boxes")

    tap(page, "[data-pick='topic'][data-idx='0']")
    tap(page, "[data-pick='style'][data-idx='4']")
    tap(page, "[data-pick='shot'][data-idx='2']")
    tap(page, "[data-pick='light'][data-idx='3']")
    tap(page, "[data-pick='lens'][data-idx='0']")
    tap(page, "[data-pick='ratio'][data-idx='1']")
    page.wait_for_timeout(250)
    kr = page.inner_text("#pPreview pre.krpre")
    en = page.inner_text("#pPreview pre.enpre")
    check("비 오는 날 카페 창가" in kr, tag + " KR prompt has topic")
    check("수채화 화풍" in kr and "로우 앵글 구도" in kr, tag + " KR prompt has style/shot")
    check("9:16 세로 비율" in kr, tag + " KR prompt has ratio")
    check("watercolor" in en and "low angle" in en and "9:16" in en, tag + " EN prompt built")
    check(page.eval_on_selector_all("#pPreview .pgloss li", "e=>e.length") == 6, tag + " 6 keyword gloss lines")
    if page.eval_on_selector("#pPreview .pgloss", "e=>e.dataset.open") != "true":
        tap(page, "#pPreview .pgloss-h")
        page.wait_for_timeout(200)
    check(page.eval_on_selector("#pPreview .pgloss", "e=>e.dataset.open") == "true", tag + " glossary toggles open")
    check("물감이 번지는 수채화" in page.inner_text("#pPreview .pgloss"), tag + " glossary explains EN keyword")

    tap(page, "[data-act='p-copy-kr']")
    page.wait_for_timeout(150)
    toast = page.inner_text("#toast")
    check(page.eval_on_selector("#toast", "e=>e.classList.contains('on')") and "복사" in toast,
          tag + " KR copy toast (%s)" % toast.strip())
    tap(page, "[data-act='p-copy-en']")
    page.wait_for_timeout(150)
    toast = page.inner_text("#toast")
    check(page.eval_on_selector("#toast", "e=>e.classList.contains('on')") and "복사" in toast,
          tag + " EN copy toast (%s)" % toast.strip())

    # --- practice: video mode ---
    page.click("[data-pmode='video']")
    page.wait_for_timeout(250)
    check(page.eval_on_selector_all(".pstep", "e=>e.length") == 6, tag + " 6 steps (video)")
    tap(page, "[data-pick='move'][data-idx='3']")
    page.wait_for_timeout(200)
    check("orbit" in page.inner_text("#pPreview pre.enpre"), tag + " video EN prompt built")
    check("오빗" in page.inner_text("#pPreview pre.krpre"), tag + " video KR prompt built")

    # --- custom topic lands first in both prompts ---
    page.click("[data-pmode='image']")
    page.wait_for_timeout(200)
    page.fill("[data-custom='topic']", "목동 카페에서 노트북 켠 강사")
    page.wait_for_timeout(200)
    krc = page.inner_text("#pPreview pre.krpre")
    enc = page.inner_text("#pPreview pre.enpre")
    check(krc.startswith("목동 카페에서 노트북 켠 강사"), tag + " custom text first in KR prompt")
    check(enc.startswith("목동 카페에서 노트북 켠 강사"), tag + " custom text first in EN prompt")

    check(not errors, tag + " no console errors " + str(errors[:3]))

    ctx.close()


def main():
    with sync_playwright() as p:
        browser = p.chromium.launch()
        try:
            for tag, w, h in [("390px", 390, 844), ("768px", 768, 1024), ("1280px", 1280, 800)]:
                run(browser, w, h, tag)
        finally:
            browser.close()
    print("FAILS:", fails)
    sys.exit(1 if fails else 0)


if __name__ == "__main__":
    main()
