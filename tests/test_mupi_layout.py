from pathlib import Path
import os, shutil
from playwright.sync_api import sync_playwright
ROOT=Path(__file__).resolve().parents[1]
FILE=Path(os.environ.get('TRACEANIMATOR_FILE', ROOT/'index.html')).resolve().as_uri()
SVG=b'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 100 100"><rect id="shape" x="10" y="10" width="30" height="30"/></svg>'
with sync_playwright() as p:
 b=p.chromium.launch(executable_path=shutil.which('chromium') or shutil.which('chromium-browser'),args=['--no-sandbox'])
 for width,height in [(320,568),(360,800),(390,844),(1024,768)]:
  ctx=b.new_context(viewport={'width':width,'height':height},is_mobile=width<700,has_touch=width<700)
  page=ctx.new_page(); page.set_default_timeout(5000); errors=[]
  page.on('pageerror',lambda e:errors.append(str(e)))
  page.goto(FILE)
  assert page.locator('#mupi-panel').is_hidden()
  assert page.locator('.property-controls').is_visible()
  page.locator('#file').set_input_files({'name':'shape.svg','mimeType':'image/svg+xml','buffer':SVG})
  page.wait_for_function('svg !== null')
  page.evaluate("choose({target:svg.querySelector('#shape'),stopPropagation(){}})")
  for name in ['x','y','rotation','scale','opacity']:
   el=page.locator('#slider-'+name);el.scroll_into_view_if_needed()
   box=el.bounding_box();assert box and box['height']>=20,(width,name,box)
   hittable=el.evaluate('''el=>{const r=el.getBoundingClientRect();const e=document.elementFromPoint(r.left+r.width/2,r.top+r.height/2);return e===el || el.contains(e)}''')
   assert hittable,(width,name,'slider covered')
  page.locator('#view-mupi').click()
  assert page.locator('#mupi-panel').is_visible() and page.locator('.property-controls').is_hidden()
  assert page.locator('#mupi-enter').is_disabled()
  page.locator('[data-mupi-prop=x]').click()
  page.locator('#mupi-enter').click()
  slider=page.locator('#mupi-delta-range');slider.scroll_into_view_if_needed()
  slider.evaluate("e=>{e.value=25;e.dispatchEvent(new Event('input',{bubbles:true}))}")
  assert page.locator('#mupi-apply').is_enabled()
  assert page.evaluate('selected.frames[0].x')==0
  page.locator('#view-properties').click()
  assert page.locator('#mupi-panel').is_hidden() and page.locator('#slider-x').is_visible()
  assert page.evaluate('selected.frames[0].x')==0
  page.locator('#view-mupi').click()
  assert page.locator('#mupi-editor').is_hidden(), 'mudança de aba precisa cancelar a prévia'
  assert page.locator('#mupi-enter').is_disabled()
  page.locator('[data-mupi-prop=x]').click()
  page.locator('#mupi-enter').click();page.locator('#mupi-delta-range').evaluate("e=>{e.value=25;e.dispatchEvent(new Event('input',{bubbles:true}))}")
  page.locator('#mupi-apply').click()
  assert page.evaluate('selected.frames[0].x')==25
  page.locator('#view-properties').click()
  assert page.locator('#slider-x').is_visible()
  assert not errors,(width,errors)
  ctx.close()
 b.close()
print('PASS: propriedades, alternância, toque/rolagem, prévia e aplicação em 320, 360, 390 e 1024 px')
