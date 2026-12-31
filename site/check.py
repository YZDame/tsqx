"""Check a built or published VitePress project, including its base URL."""
import sys
from pathlib import Path
from shutil import which
from urllib.parse import urlsplit
from playwright.sync_api import sync_playwright

base = sys.argv[1]
assert base.endswith('/tsqx-guide/')
with sync_playwright() as p:
    browser = p.chromium.launch(executable_path=which('chromium'))
    page = browser.new_page(viewport=dict(width=1440, height=1000))
    page.set_default_timeout(10000)
    errors = []
    page.on('pageerror', lambda e: errors.append(e))
    page.on('response', lambda r: errors.append(r.url) if r.status >= 400 else None)
    page.goto(base)
    page.locator('.VPNavBarSearch button').first.click()
    for term, target in [('九点圆','lesson-4'), ('第二交点','ai'), ('check_perp','lesson-1'), ('断言','checks')]:
        page.locator('.search-input').fill(term)
        page.locator(f'.results a[href*="/{target}.html"]').first.wait_for()
    page.keyboard.press('Escape')
    page.locator('.VPNavBarAppearance button').first.click()
    page.locator('html.dark').wait_for()
    page.locator('.VPNavBarAppearance button').first.click()
    page.locator('html:not(.dark)').wait_for()
    pages = page.locator('.VPSidebar a').evaluate_all('a=>[...new Set(a.map(l=>l.href))]')
    assert len(pages)==16,pages
    targets=set()
    for width in [1440,390,320]:
        page.set_viewport_size(dict(width=width,height=1000))
        for url in pages:
            page.goto(url,wait_until='domcontentloaded')
            page.locator('main h1').wait_for()
            page.evaluate('document.fonts.ready')
            assert page.evaluate('document.documentElement.scrollWidth<=innerWidth'), (url,width)
            if width==1440:
                targets.update(page.evaluate("Array.from(document.links).filter(a=>a.origin===location.origin).map(a=>a.href.split('#')[0])"))
                assert page.evaluate("Array.from(document.querySelectorAll('main a.header-anchor')).every(a=>document.getElementById(decodeURIComponent(a.hash.slice(1))))"),url
                assert not page.locator('mjx-merror,[data-mml-node=merror]').count()
                if any(name in url for name in ('lesson-', 'syntax.html','ai.html')):
                    assert page.locator('mjx-container svg').count(),url
                for img in page.locator('main img').all():
                    img.scroll_into_view_if_needed()
                    page.wait_for_function('Array.from(document.querySelectorAll("main img")).every(i=>i.naturalWidth>0)')
                if 'lesson-' in url or 'ai.html' in url:
                    href=page.locator('.tsqx-example a').evaluate('e=>e.href')
                    assert page.request.get(href).body()==Path('book/examples/figures',href.split('/')[-1]).read_bytes()
                    assert page.locator('.language-tsqx pre .line span').count()>5
            if width==390 and 'lesson-4' in url:
                page.locator('.VPLocalNav button.menu').click()
                page.locator('.VPSidebar.open').wait_for()
                page.keyboard.press('Escape')
            if width<500 and 'lesson-4' in url:
                assert page.locator('.language-tsqx pre').last.evaluate('e=>{e.scrollLeft=100;return e.scrollLeft>0}')
            if width!=320 and url in (base,base+'syntax.html',base+'ai.html',base+'lesson-4.html'):
                name={base:'home',base+'syntax.html':'syntax',base+'ai.html':'ai',base+'lesson-4.html':'nine'}[url]
                page.evaluate('scrollTo(0,0)')
                page.wait_for_timeout(350)
                page.screenshot(path=f'/tmp/docs-{name}{width}.png')
    for target in sorted(targets):
        assert target.startswith(base) and page.request.head(target).ok,target
    assert page.request.get(base+'manual.pdf').body()==Path('book/examples/tsqx_example.pdf').read_bytes()
    assert not errors,errors
    print('16 pages, 3 viewport widths,',len(targets),'local targets passed')
