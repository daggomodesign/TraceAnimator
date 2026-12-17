from pathlib import Path
import os
import shutil
from playwright.sync_api import sync_playwright, expect

ROOT = Path(__file__).resolve().parents[1]
URL = Path(os.environ.get('TRACEANIMATOR_FILE', ROOT / 'index.html')).resolve().as_uri()
SVG = b'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 240 160"><rect id="sol" x="20" y="20" width="40" height="30" fill="#a982ee"/></svg>'

with sync_playwright() as p:
    browser = p.chromium.launch(executable_path=shutil.which('chromium') or shutil.which('chromium-browser'), args=['--no-sandbox'])
    page = browser.new_page(viewport={'width': 390, 'height': 844}, is_mobile=True, has_touch=True)
    errors = []
    page.on('pageerror', lambda e: errors.append(str(e)))
    page.goto(URL)
    info = page.locator('#ta-segment-info')
    expect(info).to_be_hidden()
    expect(page.locator('#ta-tracks')).to_be_visible()
    page.get_by_role('tab', name='Propriedades neste trecho').click()
    expect(info).to_be_visible()
    assert page.locator('#ta-tracks').bounding_box()['y'] < info.bounding_box()['y']
    assert page.locator('#ta-segment-tab').get_attribute('aria-selected') == 'true'
    for selector in ['.timeline .timehead', '.timeline .keynav', '.ta-time-row', '.ta-transport-bar']:
        expect(page.locator(selector)).to_be_hidden()
    page.get_by_role('tab', name='Linha do tempo', exact=True).click()
    expect(info).to_be_hidden()
    page.get_by_role('tab', name='Propriedades neste trecho').click()
    expect(info).to_be_visible()
    expect(page.locator('#ta-segment-status')).to_contain_text('Selecione um objeto')
    page.get_by_role('tab', name='Linha do tempo', exact=True).click()
    expect(page.locator('.timehead')).to_be_visible()
    expect(page.locator('.ta-transport-bar')).to_be_visible()
    assert page.locator('#ta-segment-info').get_attribute('aria-labelledby') == 'ta-segment-tab'
    assert page.locator('#ta-segment-status').get_attribute('aria-live') == 'polite'

    page.locator('#file').set_input_files({'name': 'segment.svg', 'mimeType': 'image/svg+xml', 'buffer': SVG})
    page.locator('#sol').click()
    page.locator('#ta-properties-toggle').click()
    expect(page.locator('#ta-segment-status')).to_contain_text('não há trecho seguinte')

    # Save source and destination complete poses; compare changes without claiming which were edited.
    page.locator('#number-x').evaluate("e=>{e.value='0';e.dispatchEvent(new Event('input',{bubbles:true}))}")
    page.locator('#number-y').evaluate("e=>{e.value='0';e.dispatchEvent(new Event('input',{bubbles:true}))}")
    page.locator('#add').click()
    page.locator('#time').evaluate("e=>{e.value='1';e.dispatchEvent(new Event('input',{bubbles:true}))}")
    page.locator('#number-x').evaluate("e=>{e.value='45';e.dispatchEvent(new Event('input',{bubbles:true}))}")
    page.locator('#number-y').evaluate("e=>{e.value='0';e.dispatchEvent(new Event('input',{bubbles:true}))}")
    page.locator('#number-rotation').evaluate("e=>{e.value='10';e.dispatchEvent(new Event('input',{bubbles:true}))}")
    page.locator('#add').click()
    page.locator('#time').evaluate("e=>{e.value='0';e.dispatchEvent(new Event('input',{bubbles:true}))}")
    expect(page.locator('#ta-segment-properties')).to_contain_text('Posição X')
    expect(page.locator('#ta-segment-properties')).to_contain_text('Varia')
    expect(page.locator('#ta-segment-properties')).to_contain_text('Posição Y')
    expect(page.locator('#ta-segment-properties')).to_contain_text('Não varia')
    expect(page.locator('#ta-segment-easing')).to_contain_text('Linear')

    # Newly introduced pose fields are discovered, and a missing counterpart is never defaulted.
    page.evaluate("selected.frames[0].scaleX=100; selected.frames[1].scaleX=120; selected.frames[0].scaleY=100; selected.frames[1].scaleY=100; selected.frames[0].deformation=[0,1]; selected.frames[1].deformation=[1,2]; document.dispatchEvent(new Event('ta:render'))")
    expect(page.locator('#ta-segment-properties')).to_contain_text('Escala X')
    expect(page.locator('#ta-segment-properties')).to_contain_text('Escala Y')
    expect(page.locator('#ta-segment-properties')).to_contain_text('Deformação')
    page.evaluate("delete selected.frames[1].scaleY; document.dispatchEvent(new Event('ta:render'))")
    expect(page.locator('#ta-segment-properties')).to_contain_text('Sem dados nos dois quadros: Escala Y')

    # A merely chosen easing is not reported as applied; the stored easing is.
    page.locator('#ta-easing-mode').select_option('ease-in')
    expect(page.locator('#ta-segment-easing')).to_contain_text('Linear')
    page.locator('#ta-easing-apply').click()
    expect(page.locator('#ta-segment-easing')).to_contain_text('Entrada suave')
    expect(page.locator('#ta-segment-easing')).to_contain_text('todas as propriedades que variam')

    # Last-frame and non-exact selection are distinct states; adding/removing updates the view.
    page.locator('#time').evaluate("e=>{e.value='1';e.dispatchEvent(new Event('input',{bubbles:true}))}")
    expect(page.locator('#ta-segment-status')).to_contain_text('não há trecho seguinte')
    page.locator('#remove').click()
    expect(page.locator('#ta-segment-status')).to_contain_text('Vá exatamente')
    page.locator('#time').evaluate("e=>{e.value='.5';e.dispatchEvent(new Event('input',{bubbles:true}))}")
    expect(page.locator('#ta-segment-status')).to_contain_text('Vá exatamente')
    assert not errors, errors
    browser.close()
print('PASS: mobile segment indicators, accessible live status, changed/constant/dynamic/missing properties, applied easing, non-exact/last frame, add/remove')
