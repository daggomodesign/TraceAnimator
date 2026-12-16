from pathlib import Path
import json
import os
import shutil
import xml.etree.ElementTree as ET
from playwright.sync_api import sync_playwright

root = Path(__file__).resolve().parents[1]
url = Path(os.environ.get('TRACEANIMATOR_FILE', root / 'index.html')).resolve().as_uri()
source = '''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 240 160">
  <g id="parent" transform="translate(10 20)">
    <g id="child" transform="translate(4 5)">
      <path id="leaf" d="M0 0h30v20H0z" fill="#7040c0"/>
      <circle id="sibling" cx="48" cy="12" r="8"/>
    </g>
  </g>
</svg>'''

with sync_playwright() as p:
    browser = p.chromium.launch(executable_path=shutil.which('chromium') or shutil.which('chromium-browser'), args=['--no-sandbox'])
    page = browser.new_page(accept_downloads=True, viewport={'width': 390, 'height': 844})
    errors = []
    page.on('pageerror', lambda error: errors.append(str(error)))
    page.goto(url)
    page.locator('#file').set_input_files({'name': 'nested.svg', 'mimeType': 'image/svg+xml', 'buffer': source.encode()})
    page.wait_for_function("document.querySelector('#status').textContent.includes('Desenho aberto')")

    def set_property(prop, value):
        # Selection is explicit and only one property can be edited at a time.
        page.locator(f'[data-select-property={prop}]').click()
        page.locator(f'#slider-{prop}').evaluate(
            '(e,v)=>{e.value=String(v);e.dispatchEvent(new Event("input",{bubbles:true}))}',
            value,
        )

    # Existing leaf animation remains independent; then animate both nested groups.
    page.locator('#leaf').click()
    page.locator('#time').evaluate("e=>{e.value=1;e.dispatchEvent(new Event('input',{bubbles:true}))}")
    set_property('x', 12)
    set_property('rotation', 15)
    page.locator('#add').click()

    page.evaluate("choose({target:svg.querySelector('#child'),stopPropagation(){}})")
    set_property('x', 23)
    set_property('y', 7)
    set_property('rotation', 30)
    page.locator('#add').click()

    page.evaluate("choose({target:svg.querySelector('#parent'),stopPropagation(){}})")
    set_property('x', 41)
    set_property('y', -6)
    set_property('rotation', 45)
    page.locator('#add').click()

    state = page.evaluate("""() => {
      const byId=id=>[...tracks.values()].find(t=>t.element.getAttribute('id')===id);
      const leaf=byId('leaf'),child=byId('child'),parent=byId('parent');
      return {count:tracks.size,tags:[...tracks.values()].map(t=>t.element.localName),
        ids:[leaf.element.id,child.element.id,parent.element.id],
        hierarchy:parent.element.contains(child.element)&&child.element.contains(leaf.element),
        centers:[leaf,child,parent].map(t=>[t.cx,t.cy]),
        frames:[leaf,child,parent].map(t=>t.frames.map(f=>({t:f.t,x:f.x,y:f.y,rotation:f.rotation}))),
        transforms:[leaf,child,parent].map(t=>t.outer.getAttribute('transform'))};
    }""")
    assert state['count'] == 3 and state['ids'] == ['leaf', 'child', 'parent'], state
    assert state['tags'] == ['path', 'g', 'g'] and state['hierarchy'], state
    assert state['centers'] == [[15, 10], [32, 15], [42, 35]], state['centers']
    assert [f[-1]['x'] for f in state['frames']] == [12, 23, 41], state
    assert [f[-1]['rotation'] for f in state['frames']] == [15, 30, 45], state
    assert state['transforms'] == ['translate(12 0)', 'translate(23 7)', 'translate(41 -6)'], state

    with page.expect_download() as downloaded:
        page.locator('#save-project').click()
    project_path = '/tmp/test-group-animation.traceanimator'
    downloaded.value.save_as(project_path)
    project = json.loads(Path(project_path).read_text())
    assert len(project['tracks']) == 3
    project_svg = ET.fromstring(project['svg'])
    project_groups = {e.attrib.get('id'): e for e in project_svg.iter() if e.attrib.get('id') in {'parent', 'child', 'leaf'}}
    assert project_groups['parent'].find('.//{http://www.w3.org/2000/svg}g[@id="child"]') is project_groups['child']
    assert project_groups['child'].find('.//{http://www.w3.org/2000/svg}path[@id="leaf"]') is project_groups['leaf']
    wrapper_targets = []
    for item in project['tracks']:
        wrapper = next(e for e in project_svg.iter() if e.attrib.get('data-ta-project') == item['id'])
        target = wrapper[0][0][0][0][0]
        wrapper_targets.append(target.tag.rsplit('}', 1)[-1])
        assert target.tag.rsplit('}', 1)[-1] in {'path', 'g'}
    assert wrapper_targets == ['path', 'g', 'g'], wrapper_targets

    page.reload()
    page.locator('#project-file').set_input_files(project_path)
    page.wait_for_function("document.querySelector('#status').textContent.includes('Projeto aberto')")
    restored = page.evaluate("""() => {
      const byId=id=>[...tracks.values()].find(t=>t.element.getAttribute('id')===id);
      const leaf=byId('leaf'),child=byId('child'),parent=byId('parent');
      return {count:tracks.size,hierarchy:parent.element.contains(child.element)&&child.element.contains(leaf.element),
        frames:[leaf.frames.at(-1),child.frames.at(-1),parent.frames.at(-1)],
        ownerTags:[leaf,child,parent].map(t=>t.element.localName)};
    }""")
    assert restored['count'] == 3 and restored['hierarchy'] and restored['ownerTags'] == ['path', 'g', 'g'], restored
    assert [f['x'] for f in restored['frames']] == [12, 23, 41], restored
    assert [f['rotation'] for f in restored['frames']] == [15, 30, 45], restored

    with page.expect_download() as downloaded:
        page.locator('#export').click()
    export_path = '/tmp/test-group-animation.svg'
    downloaded.value.save_as(export_path)
    exported = ET.parse(export_path).getroot()
    exported_groups = {e.attrib.get('id'): e for e in exported.iter() if e.attrib.get('id') in {'parent', 'child', 'leaf'}}
    assert exported_groups['parent'].find('.//{http://www.w3.org/2000/svg}g[@id="child"]') is exported_groups['child']
    assert exported_groups['child'].find('.//{http://www.w3.org/2000/svg}path[@id="leaf"]') is exported_groups['leaf']
    assert sum(e.tag.endswith('animateTransform') for e in exported.iter()) == 9
    assert sum(e.tag.endswith('animate') for e in exported.iter()) == 3
    assert all(len([e for e in exported.iter() if e.attrib.get('id') == i]) == 1 for i in ('parent', 'child', 'leaf'))
    assert not errors, errors
    browser.close()

print('PASS: grupos SVG aninhados, trilhas de pai e filho, pivot, projeto e exportação mantêm hierarquia e animações existentes')
