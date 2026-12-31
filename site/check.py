from playwright.sync_api import sync_playwright

with sync_playwright() as p:
    browser = p.chromium.launch(executable_path='/usr/bin/chromium')
    page = browser.new_page()
    errors = []
    page.on("pageerror", lambda e: errors.append(e))
    for width in [1280,390]:
        page.set_viewport_size(dict(width=width,height=940))
        page.goto('http://127.0.0.1:8090/')
        page.screenshot(path=f'/tmp/home{width}.png',full_page=True)
        page.locator('input').fill("cyclic")
        assert page.locator('article a:visible').count() >= 1
        page.locator('input').fill("")
        assert page.locator('article a:visible').count() == 8
        links = page.locator('article a').evaluate_all('(links)=>links.map(l=>l.href)')
        for i,url in enumerate(links):
            page.goto(url)
            page.evaluate("document.fonts.ready")
            assert page.locator('.katex').count() and page.locator('img').evaluate('e=>e.naturalWidth>0')
            assert page.evaluate('document.documentElement.scrollWidth<=innerWidth'),url
            for target in page.evaluate("Array.from(document.links).filter(a=>a.origin===location.origin).map(a=>a.href)"):
                assert page.request.head(target).ok,target
            assert page.locator("pre").text_content()==page.request.get(page.locator("a[download]").evaluate("a=>a.href")).text()
            if i==3: page.screenshot(path=f'/tmp/nine{width}.png',full_page=True)
    assert not errors,errors
