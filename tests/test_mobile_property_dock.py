"""Regression checks for the mobile inspector and canvas visibility."""
import os
import shutil
from pathlib import Path
import pytest
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
FILE = Path(os.environ.get('TRACEANIMATOR_FILE', ROOT / 'index.html')).resolve().as_uri()

@pytest.mark.parametrize('width,height', [(320, 568), (360, 720), (390, 844)])
def test_mobile_canvas_inspector_and_safe_mupi(width, height):
    with sync_playwright() as p:
        browser = p.chromium.launch(executable_path=shutil.which('chromium'), args=['--no-sandbox'])
        page = browser.new_page(viewport={'width': width, 'height': height}, is_mobile=True, has_touch=True)
        errors = []
        page.on('pageerror', lambda e: errors.append(str(e)))
        page.goto(FILE)
        page.set_default_timeout(7000)
        stage = page.locator('#stage')
        original = stage.bounding_box()
        assert original['height'] >= (175 if height == 568 else 300)
        assert page.locator('.timeline').is_visible()
        assert page.locator('main > aside').is_hidden()
        page.locator('#ta-properties-toggle').click()
        opened = stage.bounding_box()
        panel = page.locator('main > aside').bounding_box()
        # The larger inspector may use some canvas space, but both remain usable.
        assert opened['height'] >= 110
        assert panel['height'] >= 239
        assert panel['y'] >= opened['y'] + opened['height']
        assert panel['y'] + panel['height'] <= height + 1
        assert page.locator('.timeline').is_hidden()
        assert page.locator('.ta-property-mobile-picker button:disabled').count() == 5
        page.locator('#ta-properties-close').click()
        page.locator('.ta-track-name').first.click()
        page.locator('#ta-properties-toggle').click()
        page.locator('[data-mobile-prop=x]').click()
        assert page.locator('#slider-x').is_enabled()
        assert page.locator('#slider-y').is_disabled()
        slider = page.locator('#slider-x').bounding_box()
        container = page.locator('.property-controls').bounding_box()
        assert container['y'] <= slider['y'] and slider['y'] + slider['height'] <= container['y'] + container['height']
        page.locator('.property-active .property-mupi-open').click()
        page.locator('#mupi-enter').scroll_into_view_if_needed()
        page.locator('#mupi-enter').click()
        assert page.locator('#mupi-editor').is_visible()
        assert page.locator('#time').is_disabled()
        box = page.locator('#time').bounding_box()
        page.touchscreen.tap(box['x'] + box['width']/2, box['y'] + box['height']/2)
        assert page.locator('#mupi-editor').is_visible()
        page.locator('#ta-properties-close').click()
        assert page.locator('#mupi-editor').is_visible()
        assert 'cancele' in page.locator('#ta-property-message').inner_text()
        page.locator('#mupi-cancel').scroll_into_view_if_needed()
        page.locator('#mupi-cancel').click()
        page.locator('#ta-properties-close').click()
        assert page.locator('.timeline').is_visible()
        assert not errors
        browser.close()

@pytest.mark.parametrize('width,height', [(320, 568), (360, 720), (390, 844)])
def test_mobile_time_slider_and_icon_toolbar(width, height):
    with sync_playwright() as p:
        browser = p.chromium.launch(executable_path=shutil.which('chromium'), args=['--no-sandbox'])
        page = browser.new_page(viewport={'width': width, 'height': height}, is_mobile=True, has_touch=True)
        errors = []
        page.on('pageerror', lambda e: errors.append(str(e)))
        page.goto(FILE)
        page.set_default_timeout(7000)
        for selector in ('#objects-open', '#ta-properties-toggle', '#save-project', '#export'):
            button = page.locator(selector)
            assert button.get_attribute('aria-label')
            assert button.locator('svg').is_visible()
            assert button.bounding_box()['width'] >= 40
        stage_height = page.locator('#stage').bounding_box()['height']
        duration = page.locator('#duration')
        duration.fill('5')
        duration.dispatch_event('change')
        page.locator('#ta-properties-toggle').click()
        slider = page.locator('#time')
        assert page.locator('#ta-property-time').count() == 0
        assert page.locator('#ta-property-duration').count() == 0
        for element in (slider, page.locator('#clock')):
            box = element.bounding_box()
            assert box and box['x'] >= 0 and box['x'] + box['width'] <= width
            assert box['y'] >= 0 and box['y'] + box['height'] <= height
        assert page.locator('#stage').bounding_box()['height'] >= 110
        assert page.locator('main > aside').bounding_box()['height'] >= 239
        assert page.locator('#duration').input_value() == '5'
        assert slider.get_attribute('max') == '5'
        slider.evaluate("e => {e.value='2';e.dispatchEvent(new Event('input',{bubbles:true}))}")
        assert page.locator('#time').input_value() == '2'
        assert page.locator('#clock').inner_text().startswith('2,0')
        page.locator('#ta-properties-close').click()
        assert page.locator('#time').input_value() == '2'
        assert page.locator('#duration').input_value() == '5'
        page.locator('#example').click()
        page.locator('#ta-properties-toggle').click()
        assert page.locator('#duration').input_value() == '4'
        assert slider.get_attribute('max') == '4'
        assert not errors
        browser.close()
