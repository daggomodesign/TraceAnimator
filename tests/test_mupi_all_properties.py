from pathlib import Path
import os, shutil
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
URL = Path(os.environ.get('TRACEANIMATOR_FILE', ROOT / 'index.html')).resolve().as_uri()
SVG = b'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 240 160"><rect id="shape" x="10" y="20" width="24" height="18"/><circle id="other" cx="100" cy="60" r="12"/></svg>'
PROPS = ['x', 'y', 'rotation', 'scale', 'opacity']

with sync_playwright() as p:
    browser = p.chromium.launch(executable_path=shutil.which('chromium') or shutil.which('chromium-browser'), args=['--no-sandbox'])
    context = browser.new_context(viewport={'width': 390, 'height': 844}, is_mobile=True, has_touch=True)
    page = context.new_page()
    errors = []
    page.on('pageerror', lambda error: errors.append(str(error)))
    page.goto(URL)
    page.locator('#view-mupi').click()
    assert page.locator('#mupi-enter').is_disabled()
    assert all(page.locator(f'[data-mupi-prop="{prop}"]').is_disabled() for prop in PROPS)
    page.locator('#file').set_input_files({'name': 'mupi.svg', 'mimeType': 'image/svg+xml', 'buffer': SVG})
    page.wait_for_function('svg !== null')
    page.evaluate('''() => {
      choose({target:svg.querySelector('#other'),stopPropagation(){}});
      choose({target:svg.querySelector('#shape'),stopPropagation(){}});
      selected.frames=[
        {t:0,x:10,y:2,rotation:3,scale:100,opacity:10},
        {t:5,x:10,y:4,rotation:6,scale:200,opacity:40},
        {t:12,x:40,y:8,rotation:12,scale:999,opacity:90}
      ];
      duration.value=12;time.max=12;refresh();historyAPI.clear();
    }''')

    def frames():
        return page.evaluate("JSON.parse(JSON.stringify([...tracks.values()].find(t=>t.element.id==='shape').frames))")

    def edit(prop, value, should_apply=True):
        page.locator(f'[data-mupi-prop="{prop}"]').click()
        assert page.locator('#mupi-enter').is_enabled()
        page.locator('#mupi-enter').click()
        assert page.locator('#mupi-delta-range').is_enabled()
        base = frames()
        page.locator('#mupi-number-toggle').click()
        field = page.locator('#mupi-delta-number')
        field.fill(str(value))
        field.dispatch_event('input')
        assert frames() == base, f'{prop} preview mutated frames'
        if should_apply:
            assert page.locator('#mupi-apply').is_enabled(), (prop, page.locator('#mupi-preview-note').inner_text())
            page.locator('#mupi-apply').click()
            return base, frames()
        assert page.locator('#mupi-apply').is_disabled()
        page.locator('#mupi-cancel').click()
        assert frames() == base
        return base, base

    # The selected property is an explicit gate. Scrolling the panel without one cannot move a range.
    page.locator('#mupi-panel').evaluate('(el)=>el.scrollBy(0, 100)')
    assert page.locator('#mupi-enter').is_disabled()
    assert page.locator('#mupi-delta-range').is_disabled()
    page.locator('[data-mupi-prop="x"]').click()
    page.locator('#mupi-enter').click()
    touch_before = frames()
    slider = page.locator('#mupi-delta-range')
    slider.scroll_into_view_if_needed()
    box = slider.bounding_box()
    cdp = context.new_cdp_session(page)
    y = box['y'] + box['height'] / 2
    cdp.send('Input.dispatchTouchEvent', {'type': 'touchStart', 'touchPoints': [{'x': box['x'] + box['width'] * .5, 'y': y, 'id': 1}]})
    cdp.send('Input.dispatchTouchEvent', {'type': 'touchMove', 'touchPoints': [{'x': box['x'] + box['width'] * .72, 'y': y, 'id': 1}]})
    cdp.send('Input.dispatchTouchEvent', {'type': 'touchEnd', 'touchPoints': []})
    assert float(slider.input_value()) != 0, 'touch did not move the selected-property slider'
    assert frames() == touch_before
    page.locator('#mupi-cancel').click()
    page.locator('#mupi-clear-property').click()
    assert frames() == touch_before

    # Changing the selected property cancels an active preview but changes no model/history state.
    before = frames()
    page.locator('[data-mupi-prop="x"]').click()
    page.locator('#mupi-enter').click()
    page.locator('#mupi-number-toggle').click()
    page.locator('#mupi-delta-number').fill('5')
    page.locator('#mupi-delta-number').dispatch_event('input')
    page.locator('[data-mupi-prop="y"]').click()
    assert page.locator('#mupi-editor').is_hidden()
    assert frames() == before
    page.locator('#mupi-clear-property').click()
    assert page.locator('#mupi-enter').is_disabled()
    page.locator('[data-mupi-prop="scale"]').click()
    page.locator('#mupi-enter').click()
    page.locator('#mupi-number-toggle').click()
    page.locator('#mupi-delta-number').fill('0.5')
    page.locator('#mupi-delta-number').dispatch_event('input')
    page.locator('#mupi-clear-property').click()
    assert page.locator('#mupi-editor').is_hidden()
    assert page.locator('#mupi-enter').is_disabled()
    assert frames() == before and page.locator('#ta-undo').is_disabled()

    changes = [
        ('x', 25),
        ('y', -7),
        ('rotation', 30),
    ]
    states = []
    for prop, amount in changes:
        before, after = edit(prop, amount)
        states.append((prop, before, after, amount))

    # Scale's common legal interval is [-99, 1]; reject above max, then apply its lower boundary.
    page.locator('[data-mupi-prop="scale"]').click()
    page.locator('#mupi-enter').click()
    assert float(page.locator('#mupi-delta-range').get_attribute('min')) == -99
    assert float(page.locator('#mupi-delta-range').get_attribute('max')) == 1
    page.locator('#mupi-number-toggle').click()
    page.locator('#mupi-delta-number').fill('1.1')
    page.locator('#mupi-delta-number').dispatch_event('input')
    assert page.locator('#mupi-apply').is_disabled()
    assert frames() == states[-1][2]
    page.locator('#mupi-delta-number').fill('-99')
    page.locator('#mupi-delta-number').dispatch_event('input')
    assert page.locator('#mupi-apply').is_enabled()
    scale_before = frames()
    page.locator('#mupi-apply').click()
    scale_after = frames()
    assert [f['scale'] for f in scale_after] == [1, 101, 900]
    states.append(('scale', scale_before, scale_after, -99))

    # Opacity's intersection is [-10, 10]; reject outside, then hit the 100% upper boundary.
    page.locator('[data-mupi-prop="opacity"]').click()
    page.locator('#mupi-enter').click()
    assert float(page.locator('#mupi-delta-range').get_attribute('min')) == -10
    assert float(page.locator('#mupi-delta-range').get_attribute('max')) == 10
    page.locator('#mupi-number-toggle').click()
    page.locator('#mupi-delta-number').fill('10.1')
    page.locator('#mupi-delta-number').dispatch_event('input')
    assert page.locator('#mupi-apply').is_disabled()
    page.locator('#mupi-delta-number').fill('10')
    page.locator('#mupi-delta-number').dispatch_event('input')
    opacity_before = frames()
    page.locator('#mupi-apply').click()
    opacity_after = frames()
    assert [f['opacity'] for f in opacity_after] == [20, 50, 100]
    states.append(('opacity', opacity_before, opacity_after, 10))

    # Each edit preserves time and all non-target properties and remains one undoable action.
    for prop, before, after, amount in states:
        for old, new in zip(before, after):
            assert old['t'] == new['t']
            assert new[prop] == old[prop] + amount
            assert {k: v for k, v in new.items() if k != prop} == {k: v for k, v in old.items() if k != prop}
    final = frames()
    for prop, before, after, amount in reversed(states):
        assert page.locator('#ta-undo').is_enabled()
        page.locator('#ta-undo').click()
        assert frames() == before, f'undo failed for {prop}'
    for prop, before, after, amount in states:
        assert page.locator('#ta-redo').is_enabled()
        page.locator('#ta-redo').click()
        assert frames() == after, f'redo failed for {prop}'
    assert frames() == final

    # Switching objects or clearing selection resets the property choice and disables entry.
    page.evaluate("choose({target:svg.querySelector('#other'),stopPropagation(){}})")
    assert page.locator('#mupi-enter').is_enabled() is False
    assert page.locator('[data-mupi-prop="x"]').get_attribute('aria-pressed') == 'false'
    page.evaluate("selected=null;document.dispatchEvent(new Event('ta:selection'))")
    assert page.locator('#mupi-enter').is_disabled()
    assert all(page.locator(f'[data-mupi-prop="{prop}"]').is_disabled() for prop in PROPS)
    assert not errors, errors
    browser.close()
print('PASS: MUPI x/y/rotation/scale/opacity, limits, preview cancel, mobile gate, undo/redo and selection reset')
