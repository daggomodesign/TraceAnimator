from pathlib import Path
import os
import shutil
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
url = Path(os.environ.get('TRACEANIMATOR_FILE', ROOT / 'index.html')).resolve().as_uri()
with sync_playwright() as p:
    browser = p.chromium.launch(executable_path=shutil.which('chromium'), args=['--no-sandbox'])
    page = browser.new_page(viewport={'width': 390, 'height': 844})
    page.set_default_timeout(15000)
    errors = []
    page.on('pageerror', lambda error: errors.append(str(error)))
    page.goto(url)
    page.locator('#file').set_input_files({'name': 'a.svg', 'mimeType': 'image/svg+xml', 'buffer': b'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 200 100"><rect id="r" x="20" y="20" width="40" height="40" fill="red"/></svg>'})
    page.evaluate("choose({target:svg.querySelector('#r'),stopPropagation(){}})")
    page.locator('[data-select-property="x"]').click()
    page.locator('#ta-gesture-record').click()

    def drag():
        x, y = page.evaluate("""() => {
          const el=svg.querySelector('#r'),p=svg.createSVGPoint();p.x=25;p.y=25;
          const q=p.matrixTransform(el.getScreenCTM());return [q.x,q.y]
        }""")
        page.mouse.move(x, y)
        page.mouse.down()
        page.wait_for_timeout(100)
        page.mouse.move(x + 25, y + 10, steps=4)
        page.wait_for_timeout(180)
        page.mouse.up()
        page.wait_for_timeout(40)

    drag()
    first = page.evaluate("({armed:TraceAnimatorGestureRecording.armed,selected:selected.element.id,axis:TracePropertySelection.selected(),preview:selected.outer.getAttribute('transform')})")
    assert first['armed'] and first['selected'] == 'r' and first['axis'] == 'x', first
    assert first['preview'] and 'translate(0 0)' not in first['preview'], first

    # A second drag stays on the same track and retains the explicit property.
    drag()
    second = page.evaluate("({armed:TraceAnimatorGestureRecording.armed,selected:selected.element.id,axis:TracePropertySelection.selected()})")
    assert second == {'armed': True, 'selected': 'r', 'axis': 'x'}, second
    page.locator('#ta-gesture-record').click()
    after = page.evaluate("selected.frames.map(f=>({...f}))")
    assert len(after) >= 3 and any(frame['x'] != 0 for frame in after), after
    assert page.locator('#ta-undo').is_enabled()
    page.locator('#ta-undo').click()
    assert page.evaluate("[...tracks.values()].every(t=>t.frames.every(f=>f.x===0))")
    page.locator('#ta-redo').click()
    assert page.evaluate("[...tracks.values()].some(t=>t.frames.some(f=>f.x!==0))")
    assert not errors, errors
    print('PASS: gravação armada, re-arraste, prévia, desfazer e refazer no index.html')
    browser.close()
