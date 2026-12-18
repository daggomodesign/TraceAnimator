from pathlib import Path
import shutil
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]

def test_gravity_preview_apply_undo_mobile_inspector():
    browser_bin = shutil.which('chromium') or shutil.which('chromium-browser')
    assert browser_bin, 'Chromium not installed'
    with sync_playwright() as p:
        browser=p.chromium.launch(executable_path=browser_bin,args=['--no-sandbox'])
        page=browser.new_page(viewport={'width':390,'height':844})
        errors=[]; page.on('pageerror',lambda e:errors.append(str(e)))
        page.goto(ROOT.joinpath('index.html').as_uri())
        svg='<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 100 100"><circle id="ball" cx="50" cy="50" r="20" fill="red"/></svg>'
        page.locator('#file').set_input_files({'name':'ball.svg','mimeType':'image/svg+xml','buffer':svg.encode()})
        page.locator('#ball').click()
        page.locator('#time').evaluate("e=>{e.value=.5;e.dispatchEvent(new Event('input',{bubbles:true}))}")
        page.locator('#add').click()
        assert page.evaluate('selected.frames.map(f=>f.t)') == [0,.5]
        page.locator('#gravity-open').click()
        page.locator('.gravity-presets-disclosure summary').click()
        page.locator('[data-mass-kg="0.00005"]').click()
        page.locator('#mass-unit').select_option('mg')
        assert '50' in page.locator('#mass-readout').inner_text()
        before=page.evaluate('JSON.stringify(selected.frames)')
        page.locator('#gravity-preview').click()
        assert page.locator('#gravity-apply').is_enabled(), page.locator('#gravity-status').inner_text()
        assert page.evaluate('JSON.stringify(selected.frames)') == before
        page.locator('#gravity-apply').click()
        frames=page.evaluate('selected.frames')
        assert len(frames)>2
        assert 0 in [f['t'] for f in frames] and .5 in [f['t'] for f in frames]
        assert any(f.get('scaleX',100)>100 and f.get('scaleY',100)<100 for f in frames)
        page.locator('#gravity-back').click()
        page.locator('#ta-undo').click()
        page.locator('#ball').click(force=True)
        assert page.evaluate('selected.frames.map(f=>f.t)') == [0,.5]
        page.locator('#ta-redo').click()
        page.locator('#ball').click(force=True)
        assert len(page.evaluate('selected.frames')) > 2
        assert not errors, errors
        browser.close()
