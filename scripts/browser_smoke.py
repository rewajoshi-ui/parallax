"""Optional: pip install playwright && python -m playwright install chromium."""
import os, subprocess, sys, time
from urllib.request import urlopen
from playwright.sync_api import sync_playwright

server=subprocess.Popen([sys.executable,"-m","uvicorn","parallax.web:app","--port","8765","--host","127.0.0.1"])
try:
    for _ in range(100):
        try:
            with urlopen("http://127.0.0.1:8765/",timeout=1): break
        except OSError: time.sleep(0.1)
    else: raise RuntimeError("App did not start")
    with sync_playwright() as p:
        browser=p.chromium.launch()
        page=browser.new_page(viewport={"width":1440,"height":1000})
        errors=[]
        page.on("pageerror",lambda e: errors.append(str(e)))
        page.goto("http://127.0.0.1:8765/")
        page.locator(".case").first.wait_for()
        page.locator("#run").click()
        page.wait_for_function("document.querySelector('#gate').textContent.includes('BLOCK')")
        assert page.locator("#passed").inner_text()=="4"
        assert page.locator("#failed").inner_text()=="2"
        assert "out of stock" in page.locator("#findings-list").inner_text()
        with page.expect_download() as d: page.locator("#download").click()
        assert d.value.suggested_filename=="parallax-stock-bug.json"
        page.select_option("#candidate","fixed")
        page.locator("#run").click()
        page.wait_for_function("document.querySelector('#gate').textContent.includes('PASS')")
        assert page.locator("#passed").inner_text()=="6"
        page.locator(".case").nth(4).click()
        assert "Price equals budget" in page.locator("#case-title").inner_text()
        page.set_viewport_size({"width":390,"height":844})
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
        assert not errors, errors
        browser.close()
        print("Browser smoke passed: blocked & fixed release, export, scenario selection, mobile layout.")
finally:
    server.terminate()
    server.wait(timeout=10)
