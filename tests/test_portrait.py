from pathlib import Path
import os
import shutil
from playwright.sync_api import sync_playwright

url = Path(os.environ.get('TRACEANIMATOR_FILE', str(Path(__file__).resolve().parents[1] / 'index.html'))).resolve().as_uri()
with sync_playwright() as p:
    browser = p.chromium.launch(executable_path=shutil.which('chromium') or shutil.which('chromium-browser'), args=['--no-sandbox'])
    for width, height in [(320, 568), (360, 640), (390, 844), (412, 915)]:
        context = browser.new_context(viewport={'width': width, 'height': height}, is_mobile=True, has_touch=True)
        page = context.new_page()
        errors = []
        page.on('pageerror', lambda error: errors.append(str(error)))
        page.goto(url)
        dimensions = page.evaluate('''() => ({width:document.body.scrollWidth,height:document.body.scrollHeight,viewportWidth:innerWidth,viewportHeight:innerHeight})''')
        assert dimensions['width'] <= width and dimensions['height'] <= height, dimensions
        for selector in ['#stage', '#time', '#play', '#add', '#remove', '#duration', '#slider-x', '#slider-y', '#slider-rotation', '#slider-scale', '#slider-opacity', '[data-select-property=x]', '[data-select-property=y]', '[data-select-property=rotation]', '[data-select-property=scale]', '[data-select-property=opacity]', '#ta-mouse-toggle']:
            locator = page.locator(selector)
            locator.scroll_into_view_if_needed()
            box = locator.bounding_box()
            assert box and box['x'] >= 0 and box['y'] >= 0 and box['x'] + box['width'] <= width + 1 and box['y'] + box['height'] <= height + 1, (selector, box)
        assert page.locator('#stage').bounding_box()['height'] >= 50
        page.locator('#ta-mouse-toggle').click()
        cdp = context.new_cdp_session(page)
        def point(x, y, id=1): return {'x':x,'y':y,'id':id,'radiusX':2,'radiusY':2,'force':1}
        def touch(kind, pts): cdp.send('Input.dispatchTouchEvent', {'type':kind, 'touchPoints':pts})
        # Touching the toolbar, stage, timeline and an explicit property button moves the cursor instead of activating them.
        for selector in ['#example', '#stage', '#time', '[data-select-property=opacity]']:
            locator=page.locator(selector);locator.scroll_into_view_if_needed();box=locator.bounding_box()
            sx=box['x']+min(10,box['width']/3); sy=box['y']+box['height']/2
            before=page.locator('#ta-cursor').bounding_box()
            touch('touchStart',[point(sx,sy)]);touch('touchMove',[point(sx+8,sy)]);touch('touchEnd',[])
            after=page.locator('#ta-cursor').bounding_box()
            assert after['x'] > before['x']+5, (selector,before,after)
        assert page.locator('#selection').inner_text()=='Nenhuma forma selecionada'
        assert float(page.locator('#time').input_value())==0
        # A property button is inert without a selected object. Load and select
        # one, then explicitly enable opacity before testing virtual-key focus.
        sample=b'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 100 100"><rect id="focus-target" x="10" y="10" width="30" height="30"/></svg>'
        page.locator('#file').set_input_files({'name':'focus.svg','mimeType':'image/svg+xml','buffer':sample})
        page.wait_for_function("svg && svg.querySelector('#focus-target')")
        page.evaluate("choose({target:svg.querySelector('#focus-target'),stopPropagation(){}})")
        page.locator('[data-select-property=opacity]').click()
        page.locator('[data-number-for=number-opacity]').click()
        page.evaluate('document.activeElement.blur()')
        target_locator=page.locator('#number-opacity');target_locator.scroll_into_view_if_needed()
        target=target_locator.bounding_box()
        tx,ty=target['x']+target['width']/2,target['y']+target['height']/2
        for _ in range(30):
            cur=page.locator('#ta-cursor').bounding_box(); dx=tx-cur['x'];dy=ty-cur['y']
            if abs(dx)<2 and abs(dy)<2:break
            dx=max(-25,min(25,dx/1.6));dy=max(-25,min(25,dy/1.6))
            touch('touchStart',[point(20,90,2)]);touch('touchMove',[point(20+dx,90+dy,2)]);touch('touchEnd',[])
        else: raise AssertionError('Ponteiro não chegou à propriedade')
        key=page.locator('.ta-key[data-code="0"] .ta-press').bounding_box()
        touch('touchStart',[point(key['x']+key['width']/2,key['y']+key['height']/2)]);touch('touchEnd',[])
        assert page.locator('#number-opacity').evaluate('(e)=>document.activeElement===e')
        assert page.evaluate("TracePropertySelection.selected()==='opacity'")
        assert not errors, errors
        context.close()
    browser.close()
print('PASS: tela em pé, propriedades visíveis, cursor por toda a área, toque sem cliques acidentais e foco pelo botão L')
