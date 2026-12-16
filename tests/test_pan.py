from pathlib import Path
import os
import shutil
from playwright.sync_api import sync_playwright
import json
with sync_playwright() as pw:
 browser=pw.chromium.launch(executable_path=shutil.which('chromium') or shutil.which('chromium-browser'),args=['--no-sandbox'])
 context=browser.new_context(viewport={'width':390,'height':844},is_mobile=True,has_touch=True,accept_downloads=True)
 page=context.new_page();errors=[];page.on('pageerror',lambda e:errors.append(str(e)))
 page.goto(Path(os.environ.get('TRACEANIMATOR_FILE', str(Path(__file__).resolve().parents[1] / 'index.html'))).resolve().as_uri());page.locator('#file').set_input_files(str(Path(__file__).parent/'fixture.svg'));page.locator('#ta-mouse-toggle').click()
 c=context.new_cdp_session(page)
 def p(x,y,id=1):return {'x':x,'y':y,'id':id,'radiusX':2,'radiusY':2,'force':1}
 def t(kind,pts):c.send('Input.dispatchTouchEvent',{'type':kind,'touchPoints':pts})
 def glide(tx,ty,extra=None):
  for _ in range(25):
   cur=page.locator('#ta-cursor').bounding_box();dx=tx-cur['x'];dy=ty-cur['y']
   if abs(dx)<2 and abs(dy)<2:return
   dx=max(-30,min(30,dx/1.6));dy=max(-24,min(24,dy/1.6))
   sx,sy=30,110
   fixed=[extra] if extra else []
   t('touchStart',fixed+[p(sx,sy,2)]);t('touchMove',fixed+[p(sx+dx,sy+dy,2)]);t('touchEnd',[p(sx+dx,sy+dy,2)] if fixed else [])
  raise AssertionError('Cursor failed to reach target')
 # Move cursor over the SVG, then keep M down while operating the pad.
 sol=page.locator('#sol').bounding_box();glide(sol['x']+sol['width']/2,sol['y']+sol['height']/2)
 cur=page.locator('#ta-cursor').bounding_box();x,y=cur['x'],cur['y'];svg_before=page.locator('#stage svg').evaluate('(e)=>new XMLSerializer().serializeToString(e)');before=page.locator('#sol').bounding_box()
 m=page.locator('.ta-key[data-code="1"] .ta-press').bounding_box();mx,my=m['x']+m['width']/2,m['y']+m['height']/2
 t('touchStart',[p(mx,my)]);glide(x+65,y+25,p(mx,my));t('touchEnd',[])
 after=page.locator('#sol').bounding_box();assert after['x']>before['x']+55,(before,after);assert after['y']>before['y']+15,(before,after)
 assert svg_before==page.locator('#stage svg').evaluate('(e)=>new XMLSerializer().serializeToString(e)')
 assert page.locator('#keys button').count()==0
 with page.expect_download() as d:page.locator('#save-project').click()
 d.value.save_as('/tmp/test-pan-project.json');project=json.load(open('/tmp/test-pan-project.json'));assert not project['tracks'];assert 'ta-pan' not in project['svg']
 assert page.locator('#ta-reset-view').count()==0
 # Reloading the SVG resets the temporary view offset without altering the art.
 page.locator('#file').set_input_files([]);page.locator('#file').set_input_files(str(Path(__file__).parent/'fixture.svg'))
 end=page.locator('#sol').bounding_box();assert abs(end['x']-before['x'])<1 and abs(end['y']-before['y'])<1
 assert not errors,errors
 print('PASS: arrastar palco, preservar arte e quadros, salvar sem deslocamento e redefinir ao abrir SVG')
 browser.close()
