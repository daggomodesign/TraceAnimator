from pathlib import Path
import os
import shutil
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
url = Path(os.environ.get('TRACEANIMATOR_FILE', ROOT / 'index.html')).resolve().as_uri()
css = ROOT / 'styles' / 'precision.css'

with sync_playwright() as p:
    browser = p.chromium.launch(executable_path=shutil.which('chromium'), args=['--no-sandbox'])
    for width, height in [(320, 568), (360, 640), (390, 844)]:
        context = browser.new_context(viewport={'width': width, 'height': height}, is_mobile=True, has_touch=True)
        page = context.new_page()
        errors = []
        page.on('pageerror', lambda error: errors.append(str(error)))
        page.goto(url)
        for prop in ['x', 'y', 'rotation', 'scale', 'opacity']:
            assert page.locator(f'#slider-{prop} + .precision-arrows .precision-arrow').first.is_disabled()
        page.locator('#file').set_input_files({
            'name': 'precision.svg', 'mimeType': 'image/svg+xml',
            'buffer': b'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 100 100"><rect id="shape" x="20" y="20" width="30" height="30" fill="red"/></svg>'
        })
        page.wait_for_function("svg && svg.querySelector('#shape')")
        page.locator('#shape').click(force=True)
        page.wait_for_function("selected && !document.querySelector('#slider-x').disabled")

        # Each property's pair is touch-sized, labelled, and visibly declares its increment.
        for prop, unit in [('x', 'unidade SVG'), ('y', 'unidade SVG'), ('rotation', 'graus'), ('scale', '%'), ('opacity', '%')]:
            page.locator(f'.property-control:has(#slider-{prop}) .precision-toggle').click()
            group = page.locator(f'#slider-{prop} + .precision-arrows')
            assert group.count() == 1
            assert group.locator('.precision-arrow').count() == 2
            assert group.locator('.precision-step').inner_text().endswith(unit)
            for button in group.locator('.precision-arrow').all():
                box = button.bounding_box()
                assert box and box['width'] >= 44 and box['height'] >= 44, (width, prop, box)
        assert not page.evaluate('document.documentElement.scrollWidth > window.innerWidth'), width
        assert 'system-ui' in page.evaluate("getComputedStyle(document.body).fontFamily")

        before_frames = page.evaluate('selected.frames.length')
        for prop, initial in [('x', 0), ('y', 0), ('rotation', 0), ('scale', 100), ('opacity', 100)]:
            page.locator(f'.property-control:has(#slider-{prop}) .precision-toggle').click()
            field = page.locator(f'#number-{prop}')
            page.locator(f'#slider-{prop} + .precision-arrows button[data-direction="-1"]').click()
            assert abs(float(field.input_value()) - (initial - 0.1)) < 1e-7, prop
            page.locator(f'#slider-{prop} + .precision-arrows button[data-direction="1"]').click()
            assert abs(float(field.input_value()) - initial) < 1e-7, prop
        assert page.evaluate('selected.frames.length') == before_frames
        page.locator('.property-control:has(#slider-x) .precision-toggle').click()
        x = page.locator('#number-x')

        # Fixed natural ranges prevent edge touch from expanding/recalibrating the slider.
        range_x = page.locator('#slider-x')
        assert (range_x.get_attribute('min'), range_x.get_attribute('max'), range_x.get_attribute('step')) == ('-100', '100', '0.1')
        range_x.evaluate("e=>{e.value=e.max;e.dispatchEvent(new Event('input',{bubbles:true}))}")
        assert float(x.input_value()) == 100
        assert (range_x.get_attribute('min'), range_x.get_attribute('max')) == ('-100', '100')

        # Arrow steps at the boundary do not expand/recalibrate the range.
        page.locator('#slider-x + .precision-arrows button[data-direction="1"]').click()
        assert abs(float(x.input_value()) - 100.1) < 1e-7
        assert range_x.get_attribute('max') == '100'

        # Explicit numerical edits retain large values and may extend the thumb's
        # range so it can represent them; arrow edits never trigger this extension.
        page.locator('[data-number-for="number-x"]').click()
        x.fill('1200')
        assert float(x.input_value()) == 1200
        expanded_max = float(range_x.get_attribute('max'))
        assert expanded_max >= 1200 and float(range_x.input_value()) == 1200
        page.locator('#slider-x + .precision-arrows button[data-direction="1"]').click()
        assert abs(float(x.input_value()) - 1200.1) < 1e-7
        assert float(range_x.get_attribute('max')) == expanded_max
        assert page.evaluate('selected.frames.length') == before_frames

        assert not errors, errors
        context.close()
    browser.close()
print('PASS: mobile precision arrows, fixed slider ranges, numeric large values, accessibility, no implicit keyframes, and system font across three viewports')
