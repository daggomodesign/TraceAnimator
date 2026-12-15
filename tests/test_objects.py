from pathlib import Path
import json, os, shutil, xml.etree.ElementTree as ET
from playwright.sync_api import sync_playwright
root=Path(__file__).resolve().parents[1]
url=Path(os.environ.get('TRACEANIMATOR_FILE',root/'index.html')).resolve().as_uri()
with sync_playwright() as p:
 b=p.chromium.launch(executable_path=shutil.which('chromium') or shutil.which('chromium-browser'),args=['--no-sandbox'])
 page=b.new_page(viewport={'width':360,'height':640},accept_downloads=True); errors=[]
 page.on('pageerror',lambda e:errors.append(str(e)));page.goto(url)
 page.click('#objects-open'); assert page.locator('.object-row').count()==18
 # Agrupa duas partes animadas adjacentes usando a interface.
 page.get_by_role('button',name='Marcar 6',exact=True).click();page.get_by_role('button',name='Marcar 5',exact=True).click();page.click('#object-group')
 assert 'agrupados' in page.locator('#objects-feedback').inner_text()
 assert page.evaluate("svg.querySelector('[id=\\\"6\\\"]').closest('[data-ta-group]').contains(svg.querySelector('[id=\\\"5\\\"]'))")
 assert page.evaluate('tracks.size')==16 and page.evaluate('[...tracks.values()].every(t=>t.frames.length===9)')
 page.locator('#object-new-name').fill('Cabeça');page.click('#object-rename');assert page.get_by_role('button',name='Cabeça',exact=True).count()==1
 # Entrar e sair preservam ordem de pintura e trilhas.
 page.get_by_role('button',name='7',exact=True).click();page.click('#object-indent');assert page.evaluate("svg.querySelector('[id=\\\"7\\\"]').closest('[data-ta-group]')!==null")
 page.click('#object-outdent');assert page.evaluate("svg.querySelector('[id=\\\"7\\\"]').closest('[data-ta-group]')===null")
 page.click('#object-forward');page.click('#object-back')
 page.click('#objects-close')
 with page.expect_download() as d:page.click('#save-project')
 proj=root/'dist/test-objects.traceanimator';d.value.save_as(str(proj));data=json.loads(proj.read_text());assert len(data['tracks'])==16 and 'Cabeça' in data['svg']
 with page.expect_download() as d:page.click('#export')
 f=root/'dist/test-objects.svg';d.value.save_as(str(f));e=ET.parse(f).getroot();assert sum(x.tag.endswith('animateTransform') for x in e.iter())==48
 page.reload();page.locator('#project-file').set_input_files(str(proj));page.wait_for_function("document.querySelector('#status').textContent.includes('Projeto aberto')");page.click('#objects-open');assert page.get_by_role('button',name='Cabeça',exact=True).count()==1
 page.get_by_role('button',name='Cabeça',exact=True).click();page.click('#object-ungroup');assert 'desfeito' in page.locator('#objects-feedback').inner_text();assert page.evaluate('tracks.size')==16
 page.get_by_role('button',name='6',exact=True).click();assert page.locator('#keys .key').count()==9
 rect=page.locator('#objects-panel').bounding_box();assert rect['y']>=0 and rect['x']>=0 and rect['y']+rect['height']<=640 and rect['x']+rect['width']<=360
 page.screenshot(path=str(root/'dist/preview-objects.png'));assert not errors,errors
 b.close()
print('PASS: painel, agrupamento, renomear, hierarquia, quadros, salvar/reabrir, SVG e viewport móvel')
