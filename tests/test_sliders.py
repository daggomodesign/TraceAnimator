from pathlib import Path
from playwright.sync_api import sync_playwright
import json,os,shutil
url=Path(os.environ.get('TRACEANIMATOR_FILE',Path(__file__).resolve().parents[1]/'index.html')).resolve().as_uri()
with sync_playwright() as p:
 b=p.chromium.launch(executable_path=shutil.which('chromium'),args=['--no-sandbox'])
 for width,height in [(320,568),(360,640),(390,844),(412,915)]:
  page=b.new_page(viewport={'width':width,'height':height},is_mobile=True,has_touch=True,accept_downloads=True);errors=[];page.on('pageerror',lambda e:errors.append(str(e)));page.goto(url)
  assert page.evaluate("document.body.scrollWidth <= innerWidth")
  for s in ['#stage','#time','#slider-x','#slider-y','#slider-rotation','#slider-scale','#slider-opacity']:
   locator=page.locator(s);locator.scroll_into_view_if_needed()
   box=locator.bounding_box();assert box and box['x']>=0 and box['y']>=0 and box['x']+box['width']<=width+1 and box['y']+box['height']<=height+1,(width,s,box)
  assert page.locator('#stage').bounding_box()['height']>=50
  assert all(page.locator('#number-'+name).is_hidden() for name in ['x','y','rotation','scale','opacity'])
  # Use a simple static drawing so interpolation starts from the default pose.
  source='<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 100 100"><rect id="shape" x="20" y="20" width="30" height="30" fill="red"/></svg>'
  page.locator('#file').set_input_files({'name':'shape.svg','mimeType':'image/svg+xml','buffer':source.encode()});page.wait_for_function("svg && svg.querySelector('#shape')")
  page.locator('#shape').click(force=True)
  page.wait_for_function("selected !== null")
  assert page.locator('#slider-x').is_disabled()
  page.locator('[data-select-property=x]').click()
  assert page.locator('#slider-x').is_enabled()
  before=page.evaluate('selected.frames.length')
  # User manipulates the range control; preview changes immediately without a keyframe.
  for name,value in [('x',30),('y',-20),('rotation',45),('scale',150),('opacity',40)]:
   page.locator('[data-select-property='+name+']').click()
   page.locator('#slider-'+name).evaluate('(e,v)=>{e.value=String(v);e.dispatchEvent(new Event("input",{bubbles:true}))}',value)
   assert abs(float(page.locator('#number-'+name).input_value())-value)<0.02,(name,value)
  assert page.evaluate('selected.frames.length')==before
  assert 'translate(30 -20)' in page.evaluate('selected.outer.getAttribute("transform")')
  page.locator('#time').evaluate("e=>{e.value=1;e.dispatchEvent(new Event('input',{bubbles:true}))}")
  for name,value in [('x',30),('y',-20),('rotation',45),('scale',150),('opacity',40)]:
   page.locator('[data-select-property='+name+']').click()
   page.locator('#slider-'+name).evaluate('(e,v)=>{e.value=String(v);e.dispatchEvent(new Event("input",{bubbles:true}))}',value)
  page.click('#add');assert page.evaluate('selected.frames.length')==before+1
  page.locator('#time').evaluate("e=>{e.value=0.5;e.dispatchEvent(new Event('input',{bubbles:true}))}")
  assert abs(float(page.locator('#slider-x').input_value())-15)<0.02
  page.locator('[data-select-property=x]').click();page.locator('[data-number-for=number-x]').click();page.locator('#number-x').fill('1200');assert float(page.locator('#slider-x').input_value())==1200
  page.locator('[data-number-for=number-x]').click();assert page.locator('#number-x').is_hidden()
  page.locator('#time').evaluate("e=>{e.value=1;e.dispatchEvent(new Event('input',{bubbles:true}))}")
  with page.expect_download() as dl:page.click('#save-project')
  path='/tmp/test-sliders.traceanimator';dl.value.save_as(path);data=json.loads(Path(path).read_text());assert any(any(f['x']==30 and f['rotation']==45 for f in t['frames']) for t in data['tracks'])
  page.reload();page.locator('#project-file').set_input_files(path);page.wait_for_function("document.querySelector('#status').textContent.includes('Projeto aberto')");assert page.evaluate('tracks.size')>0
  assert not errors,errors;page.close()
 b.close()
print('PASS: sliders, preview, valores precisos, quadros, layout e projeto em quatro tamanhos')
