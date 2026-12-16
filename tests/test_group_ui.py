from pathlib import Path
from playwright.sync_api import sync_playwright
import shutil,os
root=Path(__file__).resolve().parents[1]
url=Path(os.environ.get('TRACEANIMATOR_FILE',root/'index.html')).resolve().as_uri()
source='''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 200 200"><g id="grupo"><rect id="a" x="20" y="20" width="40" height="40" fill="red"/><rect id="b" x="80" y="20" width="40" height="40" fill="blue"/></g></svg>'''
with sync_playwright() as p:
 browser=p.chromium.launch(executable_path=shutil.which('chromium'),args=['--no-sandbox'])
 page=browser.new_page(viewport={'width':360,'height':640},accept_downloads=True);errors=[]
 page.on('pageerror',lambda e:errors.append(str(e)));page.goto(url)
 page.locator('#file').set_input_files({'name':'group.svg','mimeType':'image/svg+xml','buffer':source.encode()});page.wait_for_function("svg && svg.querySelector('#grupo')")
 page.click('#objects-open');page.get_by_role('button',name='grupo',exact=True).click();assert page.evaluate("selected.element.id==='grupo'")
 page.click('#objects-close');page.locator('#time').evaluate("e=>{e.value=1;e.dispatchEvent(new Event('input',{bubbles:true}))}")
 page.locator('[data-select-property=rotation]').click();page.locator('[data-number-for=number-rotation]').click();page.locator('[data-prop=rotation]').fill('30');page.click('#add');assert page.evaluate('selected.frames.length')==2
 page.click('#objects-open');page.click('#object-ungroup');assert 'animação' in page.locator('#objects-feedback').inner_text();assert page.evaluate("svg.querySelector('#grupo')!==null&&tracks.has(svg.querySelector('#grupo'))")
 page.click('#objects-close');page.locator('#time').evaluate("e=>{e.value=2;e.dispatchEvent(new Event('input',{bubbles:true}))}")
 # A drag is gated until the user explicitly chooses a position axis.
 page.locator('#ta-clear-property').click();assert page.evaluate('TracePropertySelection.selected()===null')
 box=page.locator('#a').bounding_box();x=box['x']+box['width']/2;y=box['y']+box['height']/2
 page.mouse.move(x,y);page.mouse.down();page.mouse.move(x+20,y+10,steps=5);page.mouse.up()
 assert page.evaluate("selected.element.id==='grupo'&&selected.frames.length===2&&selected.frames.at(-1).x===0")
 # Drag a child of the selected group: the group, not the child, gains a keyframe.
 page.locator('[data-select-property=x]').click();assert page.evaluate("TracePropertySelection.selected()==='x'")
 page.mouse.move(x,y);page.mouse.down();page.mouse.move(x+20,y+10,steps=5);page.mouse.up()
 state=page.evaluate("({id:selected?.element.id,frames:selected?.frames.length,x:selected?.frames.at(-1).x,tracks:tracks.size})")
 assert state['id']=='grupo' and state['frames']==3 and state['x']!=0 and state['tracks']==1,state
 with page.expect_download() as dl:page.click('#save-project')
 file='/tmp/ta-ui-group.traceanimator';dl.value.save_as(file)
 page.reload();page.locator('#project-file').set_input_files(file);page.wait_for_function("document.querySelector('#status').textContent.includes('Projeto aberto')")
 assert page.evaluate("tracks.size===1&&[...tracks.values()][0].element.id==='grupo'&&[...tracks.values()][0].frames.length===3")
 assert not errors,errors
 browser.close()
print('PASS: seleção, quadros, proteção, arrasto do grupo e reabertura pelo painel')
