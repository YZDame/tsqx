"""Run against npm start, or pass a different local URL."""
import sys
from urllib.parse import urlsplit
from playwright.sync_api import sync_playwright

base = sys.argv[1] if len(sys.argv) > 1 else 'http://127.0.0.1:8090/'
with sync_playwright() as p:
    browser = p.chromium.launch(executable_path='/usr/bin/chromium')
    page = browser.new_page()
    errors = []
    page.on('pageerror', lambda e: errors.append(e))
    page.on('response', lambda r: errors.append(r.url) if r.status >= 400 else None)
    targets = set()
    for width in [1280, 390, 320]:
        page.set_viewport_size(dict(width=width, height=940))
        page.goto(base)
        page.screenshot(path=f'/tmp/home{width}.png', full_page=True)
        field = page.get_by_role('searchbox')
        for term, target in [('第二交点', 'ai'), ('cyclic', 'lesson-4'),
                             ('1:1', 'export'), ('unrecognized arguments', 'help'),
                             ('regular', 'syntax'), ('语义画笔', 'themes'),
                             ('命令行安装', 'start'), ('check_perp', 'checks')]:
            field.fill(term)
            assert page.locator(f'article a[href="{target}.html"]').is_visible(), term
        field.fill('no_such_lesson')
        assert page.get_by_role('status').is_visible()
        field.fill('')
        links = page.locator('article a:visible').evaluate_all('(links)=>links.map(l=>l.href)')
        assert len(set(links)) == 15
        for url in [base] + links:
            page.goto(url)
            page.evaluate('document.fonts.ready')
            assert page.evaluate('document.documentElement.scrollWidth<=innerWidth'), (width,url)
            assert page.evaluate('Array.from(document.images).every(i=>i.naturalWidth>0)')
            assert not page.locator('.katex-error').count()
            targets.update(page.evaluate('Array.from(document.links).filter(a=>a.origin===location.origin).map(a=>a.href)'))
            if any(name in url for name in ('lesson-', 'syntax.html', 'ai.html')):
                assert page.locator('.katex math').count(), url
            if 'lesson-' in url:
                assert page.locator('pre').text_content()==page.request.get(page.locator('a[download]').evaluate('a=>a.href')).text()
            if width < 500 and 'lesson-4' in url:
                assert page.locator('pre').evaluate('e=>{e.scrollLeft=100;return e.scrollLeft>0}')
                page.locator('pre').evaluate('e=>e.scrollLeft=0')
            for path, name in [('lesson-4','nine'),('syntax.html','syntax'),('ai.html','ai')]:
                if path in url:
                    page.screenshot(path=f'/tmp/{name}{width}.png',full_page=name=='nine')
    for target in sorted(targets):
        parts = urlsplit(target)
        if parts.fragment:
            page.goto(target)
            assert page.locator('#'+parts.fragment).count()==1,target
        else:
            assert page.request.head(target).ok,target
    assert not errors,errors
    print('16 pages, 3 viewport widths,',len(targets),'local targets passed')
