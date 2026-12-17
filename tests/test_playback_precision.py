"""Playback must interpolate between tenths, while manual scrubbing snaps."""
from pathlib import Path
import os
from playwright.sync_api import sync_playwright

path = Path(os.environ.get('TRACEANIMATOR_FILE', Path(__file__).resolve().parents[1] / 'index.html')).resolve()
with sync_playwright() as p:
    browser = p.chromium.launch(executable_path='/usr/bin/chromium', args=['--no-sandbox'])
    page = browser.new_page()
    errors = []
    page.on('pageerror', lambda exc: errors.append(str(exc)))
    page.goto(path.as_uri())
    page.wait_for_selector('#stage svg')
    # Observe real renders, rather than estimating device FPS from frame timing.
    page.evaluate('''() => {
      window.samples=[];
      document.addEventListener('ta:render', () => {
        const e=document.querySelector('#stage [data-trace-wrapper="1"]');
        window.samples.push({t:Number(document.querySelector('#time').value),
          transform:e && e.getAttribute('transform')});
      });
    }''')
    page.click('#play')
    page.wait_for_timeout(550)
    page.click('#play')
    data = page.evaluate('''() => ({samples:window.samples, paused:Number(document.querySelector('#time').value)})''')
    times = [s['t'] for s in data['samples'] if 0 < s['t'] < .55]
    poses = {s['transform'] for s in data['samples'] if 0 < s['t'] < .55}
    assert len(set(times)) >= 12, f'Too few distinct times: {times}'
    assert len(poses) >= 12, f'Too few distinct poses: {poses}'
    assert any(abs(t*10-round(t*10)) > .01 for t in times), 'Time still quantized to tenths'
    page.wait_for_timeout(100)
    assert abs(float(page.locator('#time').input_value()) - data['paused']) < 1e-9
    page.evaluate("""() => { const t=document.querySelector('#time'); t.value='0.26'; t.dispatchEvent(new Event('input',{bubbles:true})); }""")
    assert abs(float(page.locator('#time').input_value())-.3) < 1e-9
    assert not errors, errors
    print(f'PASS: {len(set(times))} distinct times, {len(poses)} poses; pause and scrubbing OK')
    browser.close()
