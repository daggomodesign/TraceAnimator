from pathlib import Path
import shutil, os
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
URL = Path(os.environ.get('TRACEANIMATOR_FILE', ROOT / 'index.html')).resolve().as_uri()
SVG = b'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 240 160">
  <rect id="one" x="20" y="20" width="50" height="40" fill="#7040c0"/>
  <rect id="other" x="145" y="25" width="45" height="40" fill="#e05050"/>
</svg>'''

with sync_playwright() as p:
    browser = p.chromium.launch(
        executable_path=shutil.which('chromium') or shutil.which('chromium-browser'),
        args=['--no-sandbox'],
    )
    page = browser.new_page(viewport={'width': 800, 'height': 700})
    errors = []
    page.on('pageerror', lambda error: errors.append(str(error)))
    page.goto(URL)
    page.locator('#file').set_input_files({'name': 'repeat.svg', 'mimeType': 'image/svg+xml', 'buffer': SVG})
    page.wait_for_function("document.querySelector('#status').textContent.includes('Desenho aberto')")

    def choose(identifier):
        page.evaluate("id => choose({target:svg.querySelector('#'+id),stopPropagation(){}})", identifier)

    def screen_point(identifier):
        return page.evaluate("""id => {
          const el=svg.querySelector('#'+id),p=svg.createSVGPoint();
          const b=el.getBBox();p.x=b.x+5;p.y=b.y+5;
          const q=p.matrixTransform(el.getScreenCTM());return [q.x,q.y]
        }""", identifier)

    def mouse_drag(identifier, dx=26, dy=10):
        x, y = screen_point(identifier)
        page.mouse.move(x, y)
        page.mouse.down()
        page.wait_for_timeout(70)
        page.mouse.move(x + dx, y + dy, steps=4)
        page.wait_for_timeout(130)
        page.mouse.up()
        page.wait_for_timeout(40)

    choose('one')
    page.locator('#ta-view-timeline').click()
    page.locator('#ta-gesture-record').click()
    before = page.evaluate("selected.frames.map(f=>f.x)")
    mouse_drag('one')
    no_axis = page.evaluate("({armed:TraceAnimatorGestureRecording.armed,axis:TracePropertySelection.selected(),frames:selected.frames.map(f=>f.x)})")
    assert no_axis['armed'] and no_axis['axis'] is None and no_axis['frames'] == before, no_axis
    page.locator('#ta-view-timeline').click()
    page.locator('#ta-gesture-record').click()

    # Two sequential mouse drags must keep the selected object and the explicit X axis.
    page.locator('#ta-view-properties').click()
    page.locator('[data-select-property="x"]').click()
    page.locator('#ta-view-timeline').click()
    page.locator('#ta-gesture-record').click()
    mouse_drag('one')
    first = page.evaluate("({armed:TraceAnimatorGestureRecording.armed,selected:selected.element.id,axis:TracePropertySelection.selected()})")
    assert first == {'armed': True, 'selected': 'one', 'axis': 'x'}, first
    mouse_drag('one')
    second = page.evaluate("({armed:TraceAnimatorGestureRecording.armed,selected:selected.element.id,axis:TracePropertySelection.selected()})")
    assert second == {'armed': True, 'selected': 'one', 'axis': 'x'}, second

    # Repeat the same check with real touch events (including the compatibility click).
    cdp = page.context.new_cdp_session(page)
    cdp.send('Emulation.setTouchEmulationEnabled', {'enabled': True, 'configuration': 'mobile'})
    for _ in range(2):
        x, y = screen_point('one')
        cdp.send('Input.dispatchTouchEvent', {'type': 'touchStart', 'touchPoints': [{'x': x, 'y': y, 'id': 1}]})
        page.wait_for_timeout(70)
        cdp.send('Input.dispatchTouchEvent', {'type': 'touchMove', 'touchPoints': [{'x': x + 24, 'y': y + 8, 'id': 1}]})
        page.wait_for_timeout(130)
        cdp.send('Input.dispatchTouchEvent', {'type': 'touchEnd', 'touchPoints': []})
        page.wait_for_timeout(50)
        state = page.evaluate("({armed:TraceAnimatorGestureRecording.armed,selected:selected.element.id,axis:TracePropertySelection.selected()})")
        assert state == {'armed': True, 'selected': 'one', 'axis': 'x'}, state
    cdp.send('Emulation.setTouchEmulationEnabled', {'enabled': False})

    page.locator('#ta-view-timeline').click()
    page.locator('#ta-gesture-record').click()
    recorded = page.evaluate("({frames:selected.frames.map(f=>({...f})),x:TracePropertySelection.selected()})")
    assert recorded['x'] == 'x' and any(f['x'] != 0 for f in recorded['frames']), recorded
    assert len(recorded['frames']) >= 4, recorded

    # One recording is one undo transaction, even after several mouse and touch drags.
    assert page.locator('#ta-undo').is_enabled()
    page.locator('#ta-undo').click()
    assert page.evaluate("[...tracks.values()].every(t=>t.frames.every(f=>f.x===0))"), page.evaluate("[...tracks.values()].map(t=>t.frames)")

    # A drag aimed at a different object cannot move it; its explicit selection ends recording.
    choose('other')
    choose('one')
    page.locator('#ta-view-properties').click()
    page.locator('[data-select-property="x"]').click()
    page.locator('#ta-view-timeline').click()
    page.locator('#ta-gesture-record').click()
    mouse_drag('other')
    switched = page.evaluate("({armed:TraceAnimatorGestureRecording.armed,selected:selected.element.id,frames:tracks.get(svg.querySelector('#other')).frames.map(f=>({...f}))})")
    assert not switched['armed'] and switched['selected'] == 'other', switched
    assert all(f['x'] == 0 and f['y'] == 0 for f in switched['frames']), switched

    # Explicit deselection clears object/property and closes the armed transaction.
    choose('one')
    page.locator('#ta-view-properties').click()
    page.locator('[data-select-property="x"]').click()
    page.locator('#ta-view-timeline').click()
    page.locator('#ta-gesture-record').click()
    page.locator('#ta-view-properties').click()
    page.locator('#ta-deselect-object').click()
    deselected = page.evaluate("({armed:TraceAnimatorGestureRecording.armed,selected:!!selected,axis:TracePropertySelection.selected()})")
    assert deselected == {'armed': False, 'selected': False, 'axis': None}, deselected

    # Canceling an in-progress take restores the baseline instead of saving overlay motion.
    choose('one')
    page.locator('#ta-view-properties').click()
    page.locator('[data-select-property="x"]').click()
    page.locator('#ta-view-timeline').click()
    page.locator('#ta-gesture-record').click()
    mouse_drag('one')
    page.evaluate("TraceAnimatorGestureRecording.destroy()")
    cancelled = page.evaluate("({frames:tracks.get(svg.querySelector('#one')).frames.map(f=>({...f})),host:!!document.querySelector('#ta-gesture-controls')})")
    assert all(f['x'] == 0 and f['y'] == 0 for f in cancelled['frames']), cancelled
    assert not cancelled['host'], cancelled
    assert not errors, errors
    print('PASS: arrastes mouse/toque repetidos, eixo explícito, outro objeto, seleção, undo e cancelamento')
    browser.close()
