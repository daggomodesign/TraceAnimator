from pathlib import Path
import os, shutil
from playwright.sync_api import sync_playwright
root=Path(__file__).resolve().parents[1]
url=Path(os.environ.get('TRACEANIMATOR_FILE',root/'index.html')).resolve().as_uri()
with sync_playwright() as p:
 b=p.chromium.launch(executable_path=shutil.which('chromium') or shutil.which('chromium-browser'),args=['--no-sandbox'])
 for w,h in [(320,568),(360,640),(390,844),(844,390),(1024,768)]:
  page=b.new_page(viewport={'width':w,'height':h});errors=[]
  page.on('pageerror',lambda e:errors.append(str(e)));page.goto(url)
  original=page.evaluate('svg.outerHTML');page.click('#objects-open')
  stage=page.locator('#stage').bounding_box();panel=page.locator('#objects-panel').bounding_box();lst=page.locator('#objects-list').bounding_box()
  assert stage['width']>=100 and stage['height']>=100 and lst['height']>=45,(w,h,stage,panel,lst)
  assert stage['y']+stage['height']<=panel['y'] or stage['x']+stage['width']<=panel['x'],(w,h,stage,panel)
  page.get_by_role('button',name='6',exact=True).click();page.wait_for_function("!document.querySelector('#objects-highlight').hidden")
  box=page.locator('#objects-highlight').bounding_box();target=page.locator('svg [id="6"]').bounding_box()
  assert abs(box['x']-target['x'])<2 and abs(box['y']-target['y'])<2,(box,target)
  assert page.locator('#objects-highlight span').inner_text()=='6'
  page.get_by_role('button',name='Marcar 5',exact=True).click();page.wait_for_function("document.querySelector('#objects-highlight span').textContent==='5'")
  assert page.get_by_role('button',name='Marcar 5',exact=True).get_attribute('aria-pressed')=='true'
  page.get_by_role('button',name='Layer 1',exact=True).click();page.wait_for_function("document.querySelector('#objects-highlight span').textContent==='Layer 1'")
  assert page.locator('#objects-highlight').is_visible()
  assert not page.evaluate("svg.outerHTML.includes('objects-highlight')")
  page.click('#objects-close');assert page.locator('#objects-highlight').is_hidden() and page.locator('#time').is_visible()
  assert not errors,errors
  page.close()
 b.close()
print('PASS: palco visível, lista, moldura em objetos e grupos, marcação, isolamento do SVG e retorno ao editor')
