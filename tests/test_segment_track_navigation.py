from pathlib import Path
import os
import shutil
from playwright.sync_api import sync_playwright, expect

ROOT = Path(__file__).resolve().parents[1]
URL = Path(os.environ.get('TRACEANIMATOR_FILE', ROOT / 'index.html')).resolve().as_uri()

with sync_playwright() as p:
    browser = p.chromium.launch(executable_path=shutil.which('chromium'), args=['--no-sandbox'])
    for width, height, touch in [(320, 568, True), (390, 844, True), (844, 390, True), (1280, 900, False)]:
        page = browser.new_page(viewport={'width': width, 'height': height}, is_mobile=touch, has_touch=touch)
        errors = []
        page.on('pageerror', lambda e: errors.append(str(e)))
        page.goto(URL)
        page.wait_for_function('tracks.size > 2')
        dock = page.locator('.ta-segment-tabs')
        expect(dock).to_be_visible()
        rect = dock.bounding_box()
        assert abs(rect['y'] + rect['height'] - height) < 2
        page.locator('#ta-segment-tab').click()
        expect(page.locator('.ta-track-row:visible')).to_have_count(1)
        assert page.locator('.ta-track-row').count() > 2
        before_frames = page.evaluate('JSON.stringify([...tracks.values()].map(t => t.frames))')
        before_selected = page.evaluate('selected?.element?.id || null')
        previous = page.get_by_role('button', name='Faixa anterior')
        following = page.get_by_role('button', name='Próxima faixa')
        expect(previous).to_be_disabled()
        following.click()
        expect(page.locator('.ta-track-navigation output')).to_contain_text('2/')
        expect(page.locator('.ta-track-row:visible')).to_have_count(1)
        assert page.evaluate('JSON.stringify([...tracks.values()].map(t => t.frames))') == before_frames
        assert page.evaluate('selected?.element?.id || null') == before_selected
        previous.click()
        expect(previous).to_be_disabled()
        page.locator('.ta-track-row:visible .ta-track-key').first.click()
        expect(page.locator('#ta-segment-status')).to_contain_text('Quadro')
        page.locator('#ta-segment-easing').scroll_into_view_if_needed()
        easing = page.locator('#ta-segment-easing').bounding_box()
        rect = dock.bounding_box()
        assert easing['y'] >= 0 and easing['y'] + easing['height'] <= rect['y']
        page.locator('#ta-frames-tab').click()
        assert page.locator('.ta-track-row:visible').count() > 1
        page.locator('#objects-open').click()
        expect(dock).to_be_hidden()
        page.locator('#objects-close').click()
        expect(dock).to_be_visible()
        assert not errors, errors
        page.close()
    browser.close()
print('PASS: fixed dock, one track per view, arrows, accessibility, no timeline mutation, responsive and objects mode')
