from pathlib import Path
import json, os, shutil, xml.etree.ElementTree as ET
from playwright.sync_api import sync_playwright
root=Path(__file__).resolve().parents[1]
url=Path(os.environ.get('TRACEANIMATOR_FILE',root/'index.html')).resolve().as_uri()
source=ET.parse(root/'personagem-original.svg').getroot()
original={x.attrib['id']:(x.attrib['d'],x.attrib.get('fill')) for x in source.iter() if x.tag.endswith('path')}
with sync_playwright() as p:
 browser=p.chromium.launch(executable_path=shutil.which('chromium') or shutil.which('chromium-browser'),args=['--no-sandbox'])
 page=browser.new_page(accept_downloads=True,viewport={'width':390,'height':844});errors=[];page.on('pageerror',lambda e:errors.append(str(e)))
 page.goto(url)
 assert page.evaluate('tracks.size')==16
 shapes=page.locator('#stage svg path').evaluate_all("els=>Object.fromEntries(els.map(e=>[e.id,[e.getAttribute('d'),e.getAttribute('fill')]]))")
 assert {k:tuple(v) for k,v in shapes.items()}==original
 assert page.locator('#duration').input_value()=='4'
 initial=page.locator('#stage svg [id="16"]').evaluate('(e)=>e.parentElement.parentElement.parentElement.parentElement.getAttribute("transform")')
 page.locator('#time').evaluate("e=>{e.value=0.5;e.dispatchEvent(new Event('input',{bubbles:true}))}")
 mid=page.locator('#stage svg [id="16"]').evaluate('(e)=>e.parentElement.parentElement.parentElement.parentElement.getAttribute("transform")')
 assert initial!=mid,(initial,mid)
 assert page.evaluate("[...tracks.values()].every(t=>t.frames.length===9)")
 page.locator('#time').evaluate("e=>{e.value=0;e.dispatchEvent(new Event('input',{bubbles:true}))}")
 page.locator('#play').click();page.wait_for_timeout(700);assert float(page.locator('#time').input_value())>=0.5
 page.locator('#play').click();page.locator('#time').evaluate("e=>{e.value=0;e.dispatchEvent(new Event('input',{bubbles:true}))}")
 with page.expect_download() as d:page.locator('#save-project').click()
 project=root/'dist/personagem-animado.traceanimator';d.value.save_as(str(project));data=json.loads(project.read_text());assert len(data['tracks'])==16
 with page.expect_download() as d:page.locator('#export').click()
 output=root/'dist/personagem-animado.svg';d.value.save_as(str(output));export=ET.parse(output).getroot();assert len([x for x in export.iter() if x.tag.endswith('animateTransform')])==48
 exported={x.attrib['id']:(x.attrib['d'],x.attrib.get('fill')) for x in export.iter() if x.tag.endswith('path')};assert exported==original
 page.reload();page.locator('#project-file').set_input_files(str(project));page.wait_for_function("document.querySelector('#status').textContent.includes('Projeto aberto')");assert page.evaluate('tracks.size')==16
 page.locator('#time').evaluate("e=>{e.value=1;e.dispatchEvent(new Event('input',{bubbles:true}))}")
 assert page.locator('#stage svg [id="14"]').evaluate('(e)=>e.parentElement.parentElement.parentElement.parentElement.parentElement.getAttribute("transform")')=='translate(0 -9)'
 page.locator('#stage').screenshot(path=str(root/'dist/preview-personagem.png'))
 assert not errors,errors
 browser.close()
print('PASS: SVG original preservado, 16 trilhas, reprodução, projeto e exportação animada')
