from pathlib import Path
import os
import shutil
from playwright.sync_api import sync_playwright
import json
with sync_playwright() as p:
 b=p.chromium.launch(executable_path=shutil.which('chromium') or shutil.which('chromium-browser'),args=['--no-sandbox']);page=b.new_page(accept_downloads=True,viewport={'width':390,'height':844}); errors=[];page.on('pageerror',lambda e:errors.append(str(e)))
 page.goto(Path(os.environ.get('TRACEANIMATOR_FILE', str(Path(__file__).resolve().parents[1] / 'index.html'))).resolve().as_uri());page.locator('#file').set_input_files(str(Path(__file__).parent/'fixture.svg'));page.locator('#sol').click()
 page.locator('#time').evaluate("e=>{e.value=2;e.dispatchEvent(new Event('input',{bubbles:true}))}")
 page.locator('#ta-properties-toggle').click();page.locator('[data-mobile-prop=x]').click();page.locator('[data-number-for=number-x]').click();page.locator('[data-prop=x]').fill('120');page.locator('[data-mobile-prop=rotation]').click();page.locator('[data-number-for=number-rotation]').click();page.locator('[data-prop=rotation]').fill('45');page.locator('#add').click()
 with page.expect_download() as got: page.locator('#save-project').click()
 path='/tmp/test.traceanimator';got.value.save_as(path);pjson=json.load(open(path));assert len(pjson['tracks'])==1 and pjson['tracks'][0]['frames'][1]['x']==120
 page.reload();page.locator('#project-file').set_input_files(path);assert 'Projeto aberto' in page.locator('#status').inner_text(),page.locator('#status').inner_text()
 page.locator('#sol').click();assert '2,0' in page.locator('#keys').inner_text()
 page.locator('#time').evaluate("e=>{e.value=2;e.dispatchEvent(new Event('input',{bubbles:true}))}")
 assert float(page.locator('[data-prop=x]').input_value())==120 and float(page.locator('[data-prop=rotation]').input_value())==45
 with page.expect_download() as got: page.locator('#export').click()
 got.value.save_as('/tmp/test2.svg');assert '120' in open('/tmp/test2.svg').read()
 page.locator('#project-file').set_input_files({'name':'broken.traceanimator','mimeType':'application/json','buffer':b'{"format":"bogus"}'})
 assert 'Não foi possível' in page.locator('#status').inner_text();assert page.locator('#sol').count()==1
 assert not errors,errors
 print('PASS: salvar, recarregar, preservar quadros, exportar, rejeitar projeto inválido, sem erros de JavaScript')
 b.close()
