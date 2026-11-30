"""Test real instant switching in isolated browser, no business writes."""
import os,time
from playwright.sync_api import sync_playwright, expect
BASE="http://127.0.0.1:8000"
with sync_playwright() as p:
    browser=p.chromium.launch()
    for width in (320,390,1440):
        page=browser.new_page(viewport={"width":width,"height":900})
        for _ in range(40):
            try:
                if page.goto(BASE+"/health/",timeout=3000).ok: break
            except Exception: time.sleep(1)
        page.goto(BASE+"/login/")
        page.locator("#username").fill("demo")
        page.locator("#password").fill(os.environ["DEMO_PASSWORD"])
        page.locator(".simple-login-card button[type=submit]").click()
        page.wait_for_url("**/workspace/")
        if page.locator("[data-cookie-reject]:visible").count(): page.locator("[data-cookie-reject]:visible").first.click()
        for code,label in (("tw","Adwuma sohwɛ beae"),("fr","Centre de gestion"),("en","Command centre")):
            control=page.locator(".topbar [data-language-switch]")
            expect(control).to_have_attribute("data-enhanced","true")
            with page.expect_navigation():
                control.locator("select").select_option(code)
            expect(page.locator("html")).to_have_attribute("lang",code)
            expect(page.locator(".page-heading h1")).to_have_text(label)
            expect(page.locator(".topbar [data-language-switch] button:visible")).to_have_count(0)
            box=page.locator(".topbar [data-language-switch]").bounding_box()
            assert box and box["height"]<=45,(width,box)
            if width<761: assert box["width"]<=70,(width,box)
            if code != "en":
                for path, english in (("/parties/?kind=supplier","The people behind your supply."),("/stock-counts/","Start an inventory verification"),("/search/","No matching products.")):
                    response=page.goto(BASE+path)
                    assert response and response.ok,(path,response.status if response else None)
                    expect(page.locator("html")).to_have_attribute("lang",code)
                    assert english not in page.locator("main").inner_text(),(path,english,code)
            page.goto(BASE+"/inventory/")
            expect(page.locator("html")).to_have_attribute("lang",code)
            page.goto(BASE+"/workspace/")
        print("PASS instant language selection",width,flush=True)
        page.close()
    browser.close()
