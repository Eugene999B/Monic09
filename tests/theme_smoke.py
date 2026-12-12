"""Read-only browser checks against the isolated DEBUG database."""
import os
import time
from playwright.sync_api import sync_playwright

BASE = "http://127.0.0.1:8000"
PUBLIC = ["/", "/market/", "/market/access/", "/market/account/login/", "/contact/", "/login/", "/forgot-password/"]
STAFF = ["/workspace/", "/sales/new/", "/purchasing/", "/inventory/", "/finance/", "/debts/", "/accounting/", "/communications/", "/settings/", "/account/"]

CONTRAST = """() => {
 const parse=s=>{const m=s.match(/^rgba?\\(([^)]+)\\)$/);return m?m[1].split(',').map(Number):null};
 const lum=c=>c.slice(0,3).map(v=>v/255).map(v=>v<=.04045?v/12.92:((v+.055)/1.055)**2.4).reduce((a,v,i)=>a+v*[.2126,.7152,.0722][i],0);
 const ratio=(a,b)=>(Math.max(lum(a),lum(b))+.05)/(Math.min(lum(a),lum(b))+.05);
 const bg=el=>{for(let p=el;p;p=p.parentElement){const s=getComputedStyle(p),c=parse(s.backgroundColor);if(s.backgroundImage!=='none')return null;if(c&&(c.length===3||c[3]===1))return c;}return null};
 return [...document.querySelectorAll('h1,h2,h3,label,th,td,input:not([type=hidden]):not([type=checkbox]):not([type=radio]),textarea,select,button[data-theme-toggle]')].filter(e=>e.getClientRects().length&&([...e.childNodes].some(n=>n.nodeType===3&&n.textContent.trim())||e.matches("input,textarea,select,button"))&&getComputedStyle(e).visibility==='visible'&&!e.disabled&&Number(getComputedStyle(e).opacity)>=.9).map(e=>{const s=getComputedStyle(e),f=parse(s.color),b=bg(e);return f&&b?{text:(e.textContent||e.getAttribute('placeholder')||e.tagName).trim().slice(0,65),ratio:ratio(f,b),required:parseFloat(s.fontSize)>=24||(parseFloat(s.fontSize)>=18.66&&parseInt(s.fontWeight)>=700)?3:4.5}:null}).filter(x=>x&&x.ratio+.03<x.required);
}"""

def visit(page,path):
    response=page.goto(BASE+path,wait_until="domcontentloaded")
    assert response and response.status < 400, (path,response.status if response else None)
    assert page.url.startswith(BASE+path), (path,page.url)
    if page.locator("[data-cookie-reject]").count() and page.locator("[data-cookie-reject]").first.is_visible():
        page.locator("[data-cookie-reject]").first.click()
    page.wait_for_timeout(150)

def check(page,path,width):
    visit(page,path)
    toggle=page.locator("[data-theme-toggle]:visible").first
    assert toggle.count(), ("theme switch missing",path,width)
    for expected in ("dark","light"):
        if page.locator("html").get_attribute("data-theme")!=expected:
            toggle.click()
        page.wait_for_timeout(180)
        assert page.locator("html").get_attribute("data-theme")==expected,(path,width,expected)
        assert toggle.get_attribute("aria-pressed")==str(expected=="dark").lower()
        issues=page.evaluate(CONTRAST)
        assert not issues,(path,width,expected,issues[:10])
    print(f"PASS {width}px {path} light and dark",flush=True)

with sync_playwright() as p:
    browser=p.chromium.launch()
    for width in (390,1440):
        page=browser.new_page(viewport={"width":width,"height":900})
        for retry in range(40):
            try:
                page.goto(BASE+"/health/",timeout=3000)
                break
            except Exception:
                time.sleep(1)
        for path in PUBLIC:
            check(page,path,width)
        visit(page, "/")
        assert page.locator("#home-product-search").is_visible(), "Homepage search missing"
        visit(page, "/market/")
        disclosure = page.locator("[data-mo9-filter]")
        assert disclosure.count() == 1, "Catalogue filter disclosure missing"
        assert (disclosure.get_attribute("open") is not None) == (width > 760), "Incorrect responsive filter state"
        if width <= 760:
            disclosure.locator("summary").click()
        assert disclosure.locator("input[name=min_price]").is_visible(), "Catalogue filters inaccessible"
        visit(page,"/login/")
        page.locator("[data-theme-toggle]:visible").first.click()
        page.locator("#username").fill("demo")
        page.locator("#password").fill(os.environ["DEMO_PASSWORD"])
        page.locator("button[type=submit]").click()
        page.wait_for_url("**/workspace/",timeout=10000)
        assert page.locator("html").get_attribute("data-theme")=="dark","Theme lost after login"
        for path in STAFF:
            check(page,path,width)
        page.close()
    browser.close()
