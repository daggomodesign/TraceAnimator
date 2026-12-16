from pathlib import Path
import os, shutil
from playwright.sync_api import sync_playwright

root = Path(__file__).resolve().parents[1]
url = Path(os.environ.get('TRACEANIMATOR_FILE', root / 'index.html')).resolve().as_uri()
svg_data = b'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 100 100"><rect id="shape" x="10" y="10" width="20" height="20"/></svg>'
with sync_playwright() as p:
    browser = p.chromium.launch(executable_path=shutil.which('chromium') or shutil.which('chromium-browser'), args=['--no-sandbox'])
    page = browser.new_page(viewport={'width':390,'height':844}, is_mobile=True, has_touch=True)
    errors=[]
    page.on('pageerror', lambda e: errors.append(str(e)))
    page.goto(url)
    page.locator('#file').set_input_files({'name':'test.svg','mimeType':'image/svg+xml','buffer':svg_data})
    page.wait_for_function('svg !== null')
    page.evaluate('''() => {
      choose({target:svg.querySelector('#shape'),stopPropagation(){}});
      const desc=document.createElementNS('http://www.w3.org/2000/svg','desc');
      desc.textContent='x'.repeat(3300000); svg.insertBefore(desc,svg.firstChild);
      historyAPI.clear();refresh();
    }''')
    before=page.evaluate('JSON.stringify(selected.frames)')
    page.locator('#view-mupi').click()
    page.locator('[data-mupi-prop=x]').click()
    page.locator('#mupi-enter').click()
    page.locator('#mupi-number-toggle').click()
    page.locator('#mupi-delta-number').fill('10')
    page.locator('#mupi-delta-number').dispatch_event('input')
    page.locator('#mupi-apply').click()
    assert page.evaluate('JSON.stringify(selected.frames)') == before
    assert 'grande demais' in page.locator('#status').inner_text().lower()
    assert not errors, errors
    browser.close()
print('PASS: oversized MUPI is rejected without changing frames')
