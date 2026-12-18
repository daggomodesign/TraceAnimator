from pathlib import Path
import shutil
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
BUNDLE = ROOT / 'dist' / 'TraceAnimator-v0.18.13-gravity-panel-experimental.html'


def test_gravity_panel_mobile_desktop_navigation_and_layout():
    browser_bin = shutil.which('chromium') or shutil.which('chromium-browser')
    assert browser_bin and BUNDLE.exists()
    with sync_playwright() as p:
        browser = p.chromium.launch(executable_path=browser_bin, args=['--no-sandbox'])
        for viewport in ({'width': 320, 'height': 720}, {'width': 390, 'height': 844}, {'width': 1280, 'height': 900}):
            page = browser.new_page(viewport=viewport)
            errors = []
            page.on('pageerror', lambda e: errors.append(str(e)))
            page.goto(BUNDLE.as_uri())
            svg = '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 100 100"><circle id="ball" cx="50" cy="50" r="20" fill="red"/></svg>'
            page.locator('#file').set_input_files({'name': 'ball.svg', 'mimeType': 'image/svg+xml', 'buffer': svg.encode()})
            page.locator('#ball').click()

            page.locator('#gravity-open').click()
            assert page.locator('#gravity-panel').is_visible()
            assert page.locator('#gravity-panel').evaluate("e=>e.parentElement.id") == 'ta-properties-panel'
            assert page.locator('.property-controls').evaluate("e=>getComputedStyle(e).display") == 'none'
            layout = page.evaluate("""() => {
              const rect = e => { const r=e.getBoundingClientRect(); return {x:r.x,y:r.y,right:r.right,bottom:r.bottom,width:r.width,height:r.height}; };
              const stage=rect(document.querySelector('#stage'));
              const pane=rect(document.querySelector('#gravity-panel'));
              const aside=rect(document.querySelector('main>aside'));
              const head=rect(document.querySelector('.gravity-head'));
              const content=rect(document.querySelector('.gravity-content'));
              const footer=rect(document.querySelector('.gravity-footer'));
              const buttons=[...document.querySelectorAll('.gravity-actions button')].filter(e=>e.offsetParent).map(rect);
              const contentEl=document.querySelector('.gravity-content');
              document.querySelector('.gravity-advanced summary').click();
              document.querySelector('.gravity-presets-disclosure summary').click();
              contentEl.scrollTop=contentEl.scrollHeight;
              return {width:innerWidth,docWidth:document.documentElement.scrollWidth,stage,pane,aside,head,content,footer,buttons,scrollTop:contentEl.scrollTop,scrollHeight:contentEl.scrollHeight,clientHeight:contentEl.clientHeight,bodyClass:document.body.className};
            }""")
            assert layout['docWidth'] <= layout['width'], layout
            assert layout['stage']['width'] > 0 and layout['stage']['height'] > 40, layout
            assert layout['pane']['width'] > 0 and layout['aside']['width'] > 0, layout
            assert layout['head']['bottom'] <= layout['content']['y'] + 1, layout
            assert layout['content']['bottom'] <= layout['footer']['y'] + 1, layout
            assert layout['scrollTop'] > 0, layout
            assert all(b['x'] >= layout['pane']['x']-1 and b['right'] <= layout['pane']['right']+1 for b in layout['buttons']), layout
            assert all(not (a['x'] < b['right'] and a['right'] > b['x'] and a['y'] < b['bottom'] and a['bottom'] > b['y']) for i,a in enumerate(layout['buttons']) for b in layout['buttons'][i+1:]), layout

            page.locator('#gravity-back').click()
            assert not page.locator('#gravity-panel').is_visible()
            assert not page.locator('body').evaluate("e=>e.classList.contains('ta-gravity-open')")
            if viewport['width'] < 700:
                page.locator('#ta-properties-toggle').click()
                assert page.locator('body').evaluate("e=>e.classList.contains('ta-properties-open')")
                page.locator('#gravity-open').click()
                assert page.locator('#gravity-panel').is_visible()
                page.locator('#gravity-back').click()
                assert page.locator('body').evaluate("e=>e.classList.contains('ta-properties-open')")
                assert page.locator('.property-controls').is_visible()
                page.locator('#ta-properties-close').click()
                assert not page.locator('body').evaluate("e=>e.classList.contains('ta-properties-open')")
            assert not errors, errors
            page.close()
        browser.close()


def test_gravity_preview_apply_undo_remain_integrated():
    browser_bin = shutil.which('chromium') or shutil.which('chromium-browser')
    with sync_playwright() as p:
        browser = p.chromium.launch(executable_path=browser_bin, args=['--no-sandbox'])
        page = browser.new_page(viewport={'width': 390, 'height': 844})
        errors = []
        page.on('pageerror', lambda e: errors.append(str(e)))
        page.goto(BUNDLE.as_uri())
        svg = '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 100 100"><circle id="ball" cx="50" cy="50" r="20" fill="red"/></svg>'
        page.locator('#file').set_input_files({'name': 'ball.svg', 'mimeType': 'image/svg+xml', 'buffer': svg.encode()})
        page.locator('#ball').click()
        page.locator('#time').evaluate("e=>{e.value=.5;e.dispatchEvent(new Event('input',{bubbles:true}))}")
        page.locator('#add').click()
        assert page.evaluate('selected.frames.map(f=>f.t)') == [0, .5]
        page.locator('#gravity-open').click()
        page.locator('.gravity-presets-disclosure summary').click()
        page.locator('[data-mass-kg="0.00005"]').click()
        page.locator('#mass-unit').select_option('mg')
        assert '50' in page.locator('#mass-readout').inner_text()
        before = page.evaluate('JSON.stringify(selected.frames)')
        page.locator('#gravity-preview').click()
        assert page.locator('#gravity-apply').is_enabled(), page.locator('#gravity-status').inner_text()
        assert page.evaluate('JSON.stringify(selected.frames)') == before
        page.locator('#gravity-apply').click()
        frames = page.evaluate('selected.frames')
        assert len(frames) > 2
        assert 0 in [f['t'] for f in frames] and .5 in [f['t'] for f in frames]
        assert any(f.get('scaleX', 100) > 100 and f.get('scaleY', 100) < 100 for f in frames)
        page.locator('#gravity-back').click()
        page.locator('#ta-undo').click()
        page.locator('#ball').click(force=True)
        assert page.evaluate('selected.frames.map(f=>f.t)') == [0, .5]
        page.locator('#ta-redo').click()
        page.locator('#ball').click(force=True)
        assert len(page.evaluate('selected.frames')) > 2
        assert not errors, errors
        browser.close()
