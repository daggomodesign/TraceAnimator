from pathlib import Path
import os
import shutil
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
URL = Path(os.environ.get('TRACEANIMATOR_FILE', ROOT / 'index.html')).resolve().as_uri()
SVG = b'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 100 100"><rect id="shape" x="20" y="20" width="30" height="30" fill="red"/></svg>'

with sync_playwright() as p:
    browser = p.chromium.launch(executable_path=shutil.which('chromium') or shutil.which('chromium-browser'), args=['--no-sandbox'])
    for width, height in [(320, 568), (390, 844)]:
        context = browser.new_context(viewport={'width': width, 'height': height}, is_mobile=True, has_touch=True)
        page = context.new_page()
        errors = []
        page.on('pageerror', lambda error: errors.append(str(error)))
        page.goto(URL)

        # Arrow controls are gone; fine-range sliders and optional numeric edits remain.
        assert page.locator('.precision-arrows, .precision-arrow, .precision-toggle').count() == 0
        assert page.get_by_text('Setas', exact=True).count() == 0
        for prop, minimum, maximum in [
            ('x', '-100', '100'), ('y', '-100', '100'),
            ('rotation', '-180', '180'), ('scale', '1', '300'), ('opacity', '0', '100')
        ]:
            slider = page.locator(f'#slider-{prop}')
            assert slider.get_attribute('min') == minimum
            assert slider.get_attribute('max') == maximum
            assert slider.get_attribute('step') == '0.1'
            assert slider.is_disabled()
            assert page.locator(f'#number-{prop}').is_hidden()

        page.locator('#file').set_input_files({'name': 'precision.svg', 'mimeType': 'image/svg+xml', 'buffer': SVG})
        page.wait_for_function("svg && svg.querySelector('#shape')")
        page.locator('#shape').click(force=True)
        page.wait_for_function("selected !== null")
        page.locator('[data-select-property="x"]').click()
        page.wait_for_function("selected && !document.querySelector('#slider-x').disabled")
        assert not page.evaluate('document.documentElement.scrollWidth > window.innerWidth'), width

        before_frames = page.evaluate('selected.frames.length')
        slider_x = page.locator('#slider-x')
        slider_x.evaluate("e=>{e.value='12.3';e.dispatchEvent(new Event('input',{bubbles:true}))}")
        assert abs(float(page.locator('#number-x').input_value()) - 12.3) < 1e-7
        assert page.evaluate('selected.frames.length') == before_frames

        # Explicit numeric editing remains optional and extends translation range as needed.
        page.locator('[data-number-for="number-x"]').click()
        number_x = page.locator('#number-x')
        assert number_x.is_visible()
        number_x.fill('1200')
        assert float(number_x.input_value()) == 1200
        assert float(slider_x.get_attribute('max')) >= 1200
        page.locator('[data-number-for="number-x"]').evaluate('e => e.click()')
        assert number_x.is_hidden()
        assert page.evaluate('selected.frames.length') == before_frames
        assert not errors, errors
        context.close()
    browser.close()

print('PASS: sem setas, sliders de passo fino, edição numérica opcional, sem quadros implícitos e layout móvel')
