from pathlib import Path
import os,shutil
from playwright.sync_api import sync_playwright
url=Path(os.environ.get('TRACEANIMATOR_FILE',Path(__file__).resolve().parents[1]/'index.html')).resolve().as_uri()
with sync_playwright() as p:
 b=p.chromium.launch(executable_path=shutil.which('chromium'),args=['--no-sandbox']);c=b.new_context(viewport={'width':360,'height':640},is_mobile=True,has_touch=True);page=c.new_page();errors=[];page.on('pageerror',lambda e:errors.append(str(e)));page.goto(url)
 page.locator('#stage svg path').first.click(force=True);page.locator('[data-select-property=x]').click();page.wait_for_function("selected && !document.querySelector('#slider-x').disabled")
 page.locator('#ta-mouse-toggle').click();cdp=c.new_cdp_session(page)
 def point(x,y,id=1):return {'x':x,'y':y,'id':id,'radiusX':2,'radiusY':2,'force':1}
 def touch(kind,pts):cdp.send('Input.dispatchTouchEvent',{'type':kind,'touchPoints':pts})
 page.locator('#slider-x').scroll_into_view_if_needed()
 target=page.locator('#slider-x').bounding_box();tx=target['x']+target['width']*.75;ty=target['y']+target['height']/2
 for _ in range(40):
  cur=page.locator('#ta-cursor').bounding_box();dx=tx-cur['x'];dy=ty-cur['y']
  if abs(dx)<2 and abs(dy)<2:break
  dx=max(-25,min(25,dx/1.6));dy=max(-25,min(25,dy/1.6));touch('touchStart',[point(20,90,2)]);touch('touchMove',[point(20+dx,90+dy,2)]);touch('touchEnd',[])
 else:raise AssertionError('Ponteiro não chegou ao slider')
 before=float(page.locator('#number-x').input_value());key=page.locator('.ta-key[data-code="0"] .ta-press').bounding_box();touch('touchStart',[point(key['x']+key['width']/2,key['y']+key['height']/2)]);touch('touchEnd',[])
 after=float(page.locator('#number-x').input_value());assert abs(after-before)>1,(before,after)
 assert not errors,errors;c.close();b.close()
print('PASS: slider operado com cursor virtual e botão L')
