from pathlib import Path
import os, shutil
from playwright.sync_api import sync_playwright
ROOT=Path(__file__).resolve().parents[1]
url=Path(os.environ.get('TRACEANIMATOR_FILE',ROOT/'dist/TraceAnimator-v0.14.html')).resolve().as_uri()
with sync_playwright() as p:
 b=p.chromium.launch(executable_path=shutil.which('chromium'),args=['--no-sandbox']); page=b.new_page(viewport={'width':390,'height':844}); page.set_default_timeout(15000); errors=[]; page.on('pageerror',lambda e: errors.append(str(e)))
 page.goto(url)
 page.locator('#file').set_input_files({'name':'a.svg','mimeType':'image/svg+xml','buffer':b'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 200 100"><rect id="r" x="20" y="20" width="40" height="40" fill="red"/></svg>'})
 page.evaluate("choose({target:svg.querySelector('#r'),stopPropagation(){}})")
 page.locator('#ta-gesture-record').click()
 x,y=page.evaluate("()=>{let p=svg.createSVGPoint();p.x=30;p.y=30;let q=p.matrixTransform(svg.querySelector('#r').getScreenCTM());return [q.x,q.y]}")
 page.mouse.move(x,y);page.mouse.down();page.wait_for_timeout(130);page.mouse.move(x+25,y+10);page.wait_for_timeout(250)
 preview=page.evaluate("selected.outer.getAttribute('transform')")
 page.mouse.up(); after=page.evaluate("selected.frames.map(f=>({...f}))")
 assert len(after)>=3 and after[-1]['x']!=0,after
 assert preview and 'translate(0 0)' not in preview,preview
 assert page.locator('#ta-undo').is_enabled()
 page.locator('#ta-undo').click();assert page.evaluate("[...tracks.values()].every(t=>t.frames.every(f=>f.x===0))")
 page.locator('#ta-redo').click();assert page.evaluate("[...tracks.values()][0].frames.at(-1).x") == after[-1]['x']
 assert not errors,errors
 print('PASS: gesto completo, prévia, desfazer e refazer no HTML offline')
 b.close()
