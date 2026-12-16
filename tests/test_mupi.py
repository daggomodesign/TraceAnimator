from pathlib import Path
import os, shutil
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
URL = Path(os.environ.get('TRACEANIMATOR_FILE', ROOT / 'index.html')).resolve().as_uri()
SVG = b'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 240 160"><rect id="moving" x="10" y="20" width="24" height="18"/><circle id="other" cx="100" cy="60" r="12"/></svg>'
with sync_playwright() as p:
    browser = p.chromium.launch(executable_path=shutil.which('chromium') or shutil.which('chromium-browser'), args=['--no-sandbox'])
    context = browser.new_context(viewport={'width':390,'height':844}, is_mobile=True, has_touch=True, accept_downloads=True)
    page = context.new_page()
    errors=[]
    page.on('pageerror', lambda e: errors.append(str(e)))
    page.goto(URL)
    assert page.locator('#mupi-panel').is_hidden()
    assert page.locator('#slider-x').is_visible()
    page.locator('#view-mupi').click()
    assert page.locator('#mupi-enter').is_disabled()
    page.locator('#file').set_input_files({'name':'mupi.svg','mimeType':'image/svg+xml','buffer':SVG})
    page.wait_for_function("svg !== null")
    page.evaluate('''() => {
       choose({target:svg.querySelector('#other'),stopPropagation(){}});
       selected.frames=[{t:0,x:7,y:11,rotation:13,scale:100,opacity:100},{t:12,x:7,y:11,rotation:13,scale:100,opacity:100}];
       choose({target:svg.querySelector('#moving'),stopPropagation(){}});
       selected.frames=[{t:0,x:10,y:2,rotation:3,scale:110,opacity:80},
         {t:5,x:10,y:4,rotation:6,scale:120,opacity:70},
         {t:8,x:40,y:6,rotation:9,scale:130,opacity:60},
         {t:12,x:40,y:8,rotation:12,scale:140,opacity:50}];
       duration.value=12;time.max=12; refresh(); historyAPI.clear();
    }''')
    snapshot=lambda:page.evaluate("[...tracks.values()].map(t=>({id:t.element.id,frames:JSON.parse(JSON.stringify(t.frames))})).sort((a,b)=>a.id.localeCompare(b.id))")
    before=snapshot()
    # MUPI editing is gated until a property is explicitly chosen.
    assert page.locator('#mupi-property-picker').is_enabled()
    assert page.locator('#mupi-enter').is_disabled()
    assert 'Escolha explicitamente' in page.locator('#mupi-classification').inner_text()
    page.locator('[data-mupi-prop=x]').click()
    assert page.locator('#mupi-enter').is_enabled()
    assert '2 trecho(s) constante(s) e 1 dinâmico(s)' in page.locator('#mupi-classification').inner_text()
    def export():
        with page.expect_download() as dl: page.locator('#export').click()
        return Path(dl.value.path()).read_text()
    baseline=export()
    page.locator('#mupi-enter').click()
    slider=page.locator('#mupi-delta-range')
    slider.scroll_into_view_if_needed()
    box=slider.bounding_box(); y=box['y']+box['height']/2
    page.mouse.move(box['x']+box['width']*.5,y);page.mouse.down();page.mouse.move(box['x']+box['width']*.8,y,steps=8);page.mouse.up()
    assert float(slider.input_value()) != 0
    assert snapshot()==before
    assert page.evaluate("selected.outer.getAttribute('transform')") != 'translate(10 2)'
    page.locator('#mupi-cancel').click()
    assert snapshot()==before
    assert export()==baseline
    page.locator('#mupi-enter').click()
    slider.scroll_into_view_if_needed(); box=slider.bounding_box();y=box['y']+box['height']/2
    cdp=context.new_cdp_session(page)
    cdp.send('Input.dispatchTouchEvent',{'type':'touchStart','touchPoints':[{'x':box['x']+box['width']*.5,'y':y,'id':1}]})
    cdp.send('Input.dispatchTouchEvent',{'type':'touchMove','touchPoints':[{'x':box['x']+box['width']*.75,'y':y,'id':1}]})
    cdp.send('Input.dispatchTouchEvent',{'type':'touchEnd','touchPoints':[]})
    amount=float(slider.input_value());assert amount != 0, 'slider não respondeu ao toque'
    assert snapshot()==before
    # Export cancels the draft and must not leak it.
    assert export()==baseline
    assert snapshot()==before
    page.locator('#mupi-enter').click()
    page.locator('#mupi-delta-range').evaluate("e=>{e.value=25;e.dispatchEvent(new Event('input',{bubbles:true}))}")
    assert snapshot()==before
    page.locator('#mupi-apply').click()
    after=snapshot()
    b=next(x for x in before if x['id']=='moving')['frames'];a=next(x for x in after if x['id']=='moving')['frames']
    assert next(x for x in before if x['id']=='other')==next(x for x in after if x['id']=='other')
    for x,y in zip(b,a):
        assert abs(y['x']-x['x']-25)<1e-9
        assert {k:v for k,v in y.items() if k!='x'}=={k:v for k,v in x.items() if k!='x'}
    page.locator('#ta-undo').click(); assert snapshot()==before, (snapshot(), before, page.locator('#status').inner_text())
    page.locator('#ta-redo').click(); assert snapshot()==after
    # Undo/redo restores the SVG and tracks, not the transient selection.
    page.evaluate("choose({target:svg.querySelector('#moving'),stopPropagation(){}})")
    assert page.locator('#mupi-enter').is_disabled()
    # Bounded properties reject a delta that would push any frame out of range.
    page.locator('[data-mupi-prop=opacity]').click()
    page.locator('#mupi-enter').click()
    opacity_before=snapshot()
    page.locator('#mupi-number-toggle').click()
    page.locator('#mupi-delta-number').fill('21')
    assert page.locator('#mupi-apply').is_disabled()
    assert 'Valor rejeitado' in page.locator('#mupi-preview-note').inner_text()
    assert snapshot()==opacity_before
    page.locator('#mupi-cancel').click()
    assert snapshot()==opacity_before
    assert not errors, errors
    browser.close()
print('PASS: MUPI constant/dynamic, mouse, touch, preview, cancel, export, commit and undo/redo')
