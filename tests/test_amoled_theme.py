"""The AMOLED theme changes the UI, never the user's colored artwork."""
import os
from pathlib import Path
import shutil
import pytest
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
FILE = (ROOT / os.environ.get('TRACEANIMATOR_FILE', 'index.html')).resolve().as_uri()
SVG = b'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 120 80"><rect id="shape" x="10" y="10" width="70" height="50" fill="#ff3366"/></svg>'

@pytest.mark.parametrize('width,height', [(320, 568), (360, 720), (390, 844), (1280, 900)])
def test_amoled_interface_and_artwork(width, height):
    with sync_playwright() as p:
        browser = p.chromium.launch(executable_path=shutil.which('chromium'), args=['--no-sandbox'])
        page = browser.new_page(viewport={'width': width, 'height': height}, is_mobile=width < 700, has_touch=width < 700)
        errors = []
        page.on('pageerror', lambda e: errors.append(str(e)))
        page.goto(FILE)
        def style(selector, prop):
            return page.locator(selector).evaluate('(e, p) => getComputedStyle(e)[p]', prop)
        assert style('body', 'backgroundColor') == 'rgb(0, 0, 0)'
        assert style('body', 'color') == 'rgb(255, 255, 255)'
        assert style('main > section.panel', 'backgroundColor') == 'rgb(0, 0, 0)'
        assert style('#export', 'backgroundColor') == 'rgb(255, 255, 255)'
        assert style('#export', 'color') == 'rgb(0, 0, 0)'
        page.locator('#file').set_input_files({'name':'art.svg', 'mimeType':'image/svg+xml', 'buffer':SVG})
        page.wait_for_selector('#stage svg #shape')
        assert style('#stage svg #shape', 'fill') == 'rgb(255, 51, 102)'
        assert style('#stage', 'backgroundImage') != 'none'
        if width < 700:
            page.locator('#ta-properties-toggle').click()
            assert page.locator('#clock').is_visible()
            assert style('main > aside.panel', 'backgroundColor') == 'rgb(0, 0, 0)'
            page.locator('#ta-properties-toggle').click()
        else:
            assert style('main > aside.panel', 'backgroundColor') == 'rgb(0, 0, 0)'
        page.locator('#objects-open').click()
        assert page.locator('#clock').is_visible()
        assert style('#objects-panel', 'backgroundColor') == 'rgb(0, 0, 0)'
        assert style('#stage svg #shape', 'fill') == 'rgb(255, 51, 102)'
        assert not errors
        browser.close()
