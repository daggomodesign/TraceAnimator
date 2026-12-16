from pathlib import Path
import json
import os
import shutil
import xml.etree.ElementTree as ET
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
URL = Path(os.environ.get('TRACEANIMATOR_FILE', ROOT / 'index.html')).resolve().as_uri()
SVG = b'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 240 160">
  <g id="container" transform="translate(10 20)">
    <g id="animated-group" transform="translate(4 5)">
      <rect id="shape" x="0" y="0" width="36" height="22" fill="#7040c0"/>
    </g>
  </g>
</svg>'''

with sync_playwright() as p:
    browser = p.chromium.launch(executable_path=shutil.which('chromium') or shutil.which('chromium-browser'), args=['--no-sandbox'])
    page = browser.new_page(accept_downloads=True, viewport={'width': 390, 'height': 844})
    errors = []
    page.on('pageerror', lambda error: errors.append(str(error)))
    page.goto(URL)
    page.locator('#file').set_input_files({'name': 'pivot.svg', 'mimeType': 'image/svg+xml', 'buffer': SVG})
    page.evaluate("choose({target:svg.querySelector('#animated-group'),stopPropagation(){}})")
    page.locator('[data-select-property=rotation]').click()
    page.locator('[data-number-for=number-rotation]').click(force=True)
    page.locator('#number-rotation').fill('35')
    page.locator('[data-number-for=number-rotation]').evaluate('e => e.click()')
    page.locator('[data-select-property=scale]').click()
    page.locator('[data-number-for=number-scale]').click(force=True)
    page.locator('#number-scale').fill('150')
    page.locator('[data-number-for=number-scale]').evaluate('e => e.click()')
    page.locator('#add').click()
    before = page.locator('#animated-group').bounding_box()
    assert page.locator('[data-ta-pivot-handle]').count() == 1
    initial = page.evaluate("() => TraceAnimatorPivot.get(selected)")
    assert initial['space'] == 'immediate-parent-svg-user-units', initial

    # Edit the pivot with a real mouse drag; the current rendered pose must not jump.
    handle = page.locator('[data-ta-pivot-handle]')
    box = handle.bounding_box()
    page.mouse.move(box['x'] + box['width'] / 2, box['y'] + box['height'] / 2)
    page.mouse.down()
    page.mouse.move(box['x'] + box['width'] / 2 + 28, box['y'] + box['height'] / 2 + 16, steps=5)
    page.mouse.up()
    after = page.locator('#animated-group').bounding_box()
    moved = page.evaluate("() => TraceAnimatorPivot.get(selected)")
    assert (moved['x'], moved['y']) != (initial['x'], initial['y']), (initial, moved)
    assert abs(before['x'] - after['x']) < 1 and abs(before['y'] - after['y']) < 1, (before, after)

    page.locator('#time').evaluate("e=>{e.value=1;e.dispatchEvent(new Event('input',{bubbles:true}))}")
    page.locator('[data-select-property=x]').click()
    page.locator('[data-number-for=number-x]').click(force=True)
    page.locator('#number-x').fill('15')
    page.locator('[data-number-for=number-x]').evaluate('e => e.click()')
    page.locator('[data-select-property=rotation]').click()
    page.locator('[data-number-for=number-rotation]').click(force=True)
    page.locator('#number-rotation').fill('80')
    page.locator('[data-number-for=number-rotation]').evaluate('e => e.click()')
    page.locator('[data-select-property=scale]').click()
    page.locator('[data-number-for=number-scale]').click(force=True)
    page.locator('#number-scale').fill('200')
    page.locator('[data-number-for=number-scale]').evaluate('e => e.click()')
    page.locator('#add').click()

    with page.expect_download() as download:
        page.locator('#save-project').click()
    project_path = '/tmp/test-pivot.traceanimator'
    download.value.save_as(project_path)
    project = json.loads(Path(project_path).read_text())
    assert len(project['tracks']) == 1
    saved_track = project['tracks'][0]
    assert abs(saved_track['cx'] - moved['x']) < 1e-6 and abs(saved_track['cy'] - moved['y']) < 1e-6, saved_track
    assert '[data-ta-pivot-handle]' not in project['svg']

    page.reload()
    page.locator('#project-file').set_input_files(project_path)
    page.wait_for_function("document.querySelector('#status').textContent.includes('Projeto aberto')")
    page.evaluate("choose({target:svg.querySelector('#animated-group'),stopPropagation(){}})")
    restored = page.evaluate("() => TraceAnimatorPivot.get(selected)")
    assert abs(restored['x'] - moved['x']) < 1e-6 and abs(restored['y'] - moved['y']) < 1e-6, (moved, restored)
    assert page.locator('[data-ta-pivot-handle]').count() == 1

    with page.expect_download() as download:
        page.locator('#export').click()
    export_path = '/tmp/test-pivot.svg'
    download.value.save_as(export_path)
    exported_text = Path(export_path).read_text()
    exported = ET.parse(export_path).getroot()
    assert '[data-ta-pivot-handle]' not in exported_text
    animated = next(e for e in exported.iter() if e.attrib.get('id') == 'animated-group')
    rotations = [e for e in exported.iter() if e.tag.endswith('animateTransform') and e.attrib.get('type') == 'rotate']
    assert rotations and all(all(abs(float(value.split()[1])-restored['x'])<1e-6 and abs(float(value.split()[2])-restored['y'])<1e-6 for value in e.attrib.get('values','').split(';')) for e in rotations), exported_text
    assert not errors, errors
    browser.close()

print('PASS: arrasto real do pivô, pose sem salto, projeto e exportação de grupo animado')
