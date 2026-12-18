from pathlib import Path
import json
import shutil
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]


def test_axis_deformation_roundtrip_legacy_and_svg_export():
    browser_bin = shutil.which('chromium') or shutil.which('chromium-browser')
    assert browser_bin, 'Chromium not installed'
    with sync_playwright() as p:
        browser = p.chromium.launch(executable_path=browser_bin, args=['--no-sandbox'])
        page = browser.new_page(viewport={'width': 1280, 'height': 900}, accept_downloads=True)
        errors = []
        page.on('pageerror', lambda error: errors.append(str(error)))
        page.goto(ROOT.joinpath('index.html').as_uri())
        source = '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 100 100"><ellipse id="ball" cx="50" cy="50" rx="20" ry="20" fill="red"/></svg>'
        page.locator('#file').set_input_files({'name': 'ball.svg', 'mimeType': 'image/svg+xml', 'buffer': source.encode()})
        page.locator('#ball').click()

        def set_axis(axis, value):
            page.locator(f'[data-select-property=scale{axis}]').click()
            page.locator(f'#slider-scale{axis}').evaluate(
                '(el, value) => { el.value = String(value); el.dispatchEvent(new Event("input", {bubbles:true})); }', value
            )

        page.locator('[data-select-property=rotation]').click()
        page.locator('#slider-rotation').evaluate(
            '(el) => { el.value = "20"; el.dispatchEvent(new Event("input", {bubbles:true})); }'
        )
        set_axis('X', 130)
        set_axis('Y', 75)
        page.locator('#add').click()  # key at t=0
        page.locator('#time').evaluate("el => { el.value = 2; el.dispatchEvent(new Event('input', {bubbles:true})); }")
        page.locator('[data-select-property=rotation]').click()
        page.locator('#slider-rotation').evaluate(
            '(el) => { el.value = "40"; el.dispatchEvent(new Event("input", {bubbles:true})); }'
        )
        set_axis('X', 160)
        set_axis('Y', 50)
        page.locator('#add').click()  # key at t=2
        assert page.evaluate('selected.scale.getAttribute("transform")') == 'scale(1.6 0.5)'
        page.locator('#time').evaluate("el => { el.value = 1; el.dispatchEvent(new Event('input', {bubbles:true})); }")
        rendered = page.evaluate('selected.scale.getAttribute("transform")')
        assert rendered.startswith('scale(') and '1.45' in rendered and '0.625' in rendered, rendered
        # Pivot dragging must preserve the visible pose even when X and Y scales differ.
        before = page.locator('#ball').bounding_box()
        handle = page.locator('[data-ta-pivot-handle]')
        handle_box = handle.bounding_box()
        page.mouse.move(handle_box['x'] + handle_box['width'] / 2, handle_box['y'] + handle_box['height'] / 2)
        page.mouse.down()
        page.mouse.move(handle_box['x'] + handle_box['width'] / 2 + 24, handle_box['y'] + handle_box['height'] / 2 + 15, steps=5)
        page.mouse.up()
        after = page.locator('#ball').bounding_box()
        assert abs(before['x'] - after['x']) < 1 and abs(before['y'] - after['y']) < 1, (before, after)

        with page.expect_download() as download:
            page.locator('#save-project').click()
        project_path = Path('/tmp/traceanimator-axis.traceanimator')
        download.value.save_as(project_path)
        project = json.loads(project_path.read_text())
        assert project['version'] == 1
        frames = project['tracks'][0]['frames']
        assert (frames[0]['scaleX'], frames[0]['scaleY']) == (130, 75)
        assert (frames[1]['scaleX'], frames[1]['scaleY']) == (145, 62.5)  # pivot-preservation key at t=1
        assert (frames[2]['scaleX'], frames[2]['scaleY']) == (160, 50)

        with page.expect_download() as download:
            page.locator('#export').click()
        svg_path = Path('/tmp/traceanimator-axis.svg')
        download.value.save_as(svg_path)
        exported = svg_path.read_text()
        assert 'animateTransform' in exported and '1.3 0.75' in exported and '1.6 0.5' in exported

        # Old v1 project records have neither axis property; both must be identity multipliers.
        legacy = json.loads(json.dumps(project))
        for track in legacy['tracks']:
            for frame in track['frames']:
                frame.pop('scaleX', None)
                frame.pop('scaleY', None)
        page.locator('#project-file').set_input_files({
            'name': 'legacy.traceanimator', 'mimeType': 'application/json',
            'buffer': json.dumps(legacy).encode()
        })
        assert 'Projeto aberto' in page.locator('#status').inner_text()
        page.locator('#ball').click(force=True)
        assert page.evaluate('at(selected, 0).scaleX') == 100
        assert page.evaluate('at(selected, 0).scaleY') == 100
        page.locator('#time').evaluate("el => { el.value = 0; el.dispatchEvent(new Event('input', {bubbles:true})); }")
        assert page.evaluate('selected.scale.getAttribute("transform")') == 'scale(1 1)'

        # MUPI's safe uniform-offset tool now understands the new percentages too.
        page.locator('#view-mupi').click()
        page.locator('[data-mupi-prop="scaleX"]').click()
        page.locator('#mupi-enter').click()
        page.locator('#mupi-delta-range').evaluate(
            '(el) => { el.value = "5"; el.dispatchEvent(new Event("input", {bubbles:true})); }'
        )
        page.locator('#mupi-apply').click()
        assert page.evaluate('selected.frames[0].scaleX') == 105
        assert page.evaluate('selected.frames[0].scaleY') == 100
        assert not errors, errors
        browser.close()
