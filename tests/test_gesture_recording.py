from pathlib import Path
import json
import os
import shutil
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
URL = Path(os.environ.get('TRACEANIMATOR_FILE', ROOT / 'index.html')).resolve().as_uri()
SVG = b'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 240 160">
  <g id="outer" transform="translate(8 4)"><rect id="shape" x="20" y="20" width="50" height="40" fill="#7040c0" opacity="0.7"/></g>
  <circle id="other" cx="150" cy="60" r="18" fill="#e05050"/>
</svg>'''

with sync_playwright() as p:
    chromium = p.chromium.launch(executable_path=shutil.which('chromium') or shutil.which('chromium-browser'), args=['--no-sandbox'])
    page = chromium.new_page(accept_downloads=True, viewport={'width': 800, 'height': 700})
    errors = []
    page.on('pageerror', lambda error: errors.append(str(error)))
    page.goto(URL)
    page.locator('#file').set_input_files({'name': 'gesture.svg', 'mimeType': 'image/svg+xml', 'buffer': SVG})
    page.wait_for_function("document.querySelector('#status').textContent.includes('Desenho aberto')")
    page.evaluate("choose({target:svg.querySelector('#shape'),stopPropagation(){}})")
    if page.locator('#ta-gesture-record').count() == 0:
        page.add_script_tag(path=str(ROOT / 'src' / 'gesture-recording.js'))
    assert page.locator('#ta-gesture-record').count() == 1
    # Drag recording is deliberately gated to a chosen position axis.
    page.locator('[data-select-property=x]').click()

    # Preserve unrelated data, set the intended duration, and instrument the
    # real application history API rather than replacing its public reference.
    page.evaluate("""() => {
      duration.value='4';duration.dispatchEvent(new Event('change',{bubbles:true}));
      window.historyCalls=[];
      const realBegin=historyAPI.begin.bind(historyAPI), realCommit=historyAPI.commit.bind(historyAPI);
      historyAPI.begin=label=>{historyCalls.push('begin:'+label);return realBegin(label)};
      historyAPI.commit=()=>{historyCalls.push('commit');return realCommit()};
      time.value='0.5';time.dispatchEvent(new Event('input',{bubbles:true}));
      selected.frames.push({t:0.8,x:6,y:9,rotation:24,scale:118,opacity:72,extra:'inside-kept'},{t:3.8,x:17,y:8,rotation:31,scale:125,opacity:63,extra:'outside-kept'});selected.frames.sort((a,b)=>a.t-b.t);refresh();
      document.querySelector('#ta-gesture-record').click();
    }""")
    sx, sy = page.evaluate("""() => {const el=svg.querySelector('#shape'),p=svg.createSVGPoint();p.x=25;p.y=25;const q=p.matrixTransform(el.getScreenCTM());return [q.x,q.y]}""")
    page.mouse.move(sx, sy)
    page.mouse.down()
    page.wait_for_timeout(130)
    page.mouse.move(sx + 36, sy + 18, steps=5)
    page.wait_for_timeout(260)
    page.mouse.up()
    paused = page.evaluate("""() => ({frames:selected.frames.map(f=>({...f})),time:Number(time.value),armed:TraceAnimatorGestureRecording.armed,
      calls:historyCalls.slice(),other:tracks.size,selected:selected.element.id,axis:TracePropertySelection.selected()})""")
    assert paused['selected'] == 'shape' and paused['other'] == 1, paused
    assert paused['armed'] and paused['calls'] == ['begin:Gravação ao vivo'], paused
    assert 0.5 < paused['time'] < 1, paused
    # Releasing the pointer pauses without ending the armed session or history edit.
    state = page.evaluate("""() => ({frames:selected.frames.map(f=>({...f})),time:Number(time.value),armed:TraceAnimatorGestureRecording.armed,
      calls:historyCalls.slice(),other:tracks.size,selected:selected.element.id,previewX:Number(document.querySelector('#number-x').value)})""")
    assert state['selected'] == 'shape' and state['other'] == 1, state
    assert state['armed'] and state['calls'] == ['begin:Gravação ao vivo'], state
    assert 0.5 < state['time'] < 1 and state['previewX'] > 15, state
    # Samples are buffered until the armed session is explicitly stopped.
    assert len(state['frames']) == 3 and state['frames'][-1]['t'] == 3.8, state

    # A second touchscreen gesture resumes the same armed session at its paused time.
    touch_start_time = state['time']
    tx, ty = page.evaluate("""() => {const el=svg.querySelector('#shape'),p=svg.createSVGPoint();p.x=25;p.y=25;const q=p.matrixTransform(el.getScreenCTM());return [q.x,q.y]}""")
    cdp = page.context.new_cdp_session(page)
    cdp.send('Emulation.setTouchEmulationEnabled', {'enabled': True, 'configuration': 'mobile'})
    cdp.send('Input.dispatchTouchEvent', {'type': 'touchStart', 'touchPoints': [{'x': tx, 'y': ty, 'id': 1}]})
    page.wait_for_timeout(120)
    cdp.send('Input.dispatchTouchEvent', {'type': 'touchMove', 'touchPoints': [{'x': tx + 35, 'y': ty + 15, 'id': 1}]})
    page.wait_for_timeout(260)
    cdp.send('Input.dispatchTouchEvent', {'type': 'touchEnd', 'touchPoints': []})
    cdp.send('Emulation.setTouchEmulationEnabled', {'enabled': False})
    touch_paused = page.evaluate("""() => ({frames:selected.frames.map(f=>({...f})),calls:historyCalls.slice(),recording:TraceAnimatorGestureRecording.recording,time:Number(time.value),previewX:Number(document.querySelector('#number-x').value)})""")
    assert touch_paused['calls'] == ['begin:Gravação ao vivo'], touch_paused
    assert touch_paused['recording'] and touch_start_time < touch_paused['time'] <= touch_start_time + 1.5, touch_paused
    assert touch_paused['previewX'] > state['previewX'], touch_paused
    page.locator('#ta-gesture-record').click()
    touch = page.evaluate("""() => ({frames:selected.frames.map(f=>({...f})),calls:historyCalls.slice(),recording:TraceAnimatorGestureRecording.recording})""")
    assert touch['calls'] == ['begin:Gravação ao vivo', 'commit'], touch
    assert not touch['recording'] and any(touch_start_time < f['t'] <= touch_paused['time'] for f in touch['frames']), touch
    frames = touch['frames']
    assert len(frames) >= 5 and all(frames[i]['t'] < frames[i+1]['t'] for i in range(len(frames)-1)), frames
    assert all(abs(round(f['t'] * 10) - f['t'] * 10) < 1e-6 for f in frames if 0.5 <= f['t'] <= 0.9), frames
    untouched = next(f for f in frames if f['t'] == 3.8)
    assert (untouched['x'], untouched['y'], untouched['rotation'], untouched['scale'], untouched['opacity'], untouched['extra']) == (17, 8, 31, 125, 63, 'outside-kept'), untouched
    retained = next(f for f in frames if f['t'] == 0.8)
    assert (retained['rotation'], retained['scale'], retained['opacity'], retained['extra']) == (24, 118, 72, 'inside-kept'), retained
    assert sum(0.5 <= f['t'] <= 1 for f in frames) <= 7, frames
    assert max(f['t'] for f in frames if f['t'] <= 0.9) <= 1, frames
    assert frames[-1]['t'] == 3.8, frames

    # Mouse-touch sends synthetic MouseEvents, not trusted hardware events.
    page.evaluate("""() => {time.value='2.7';time.dispatchEvent(new Event('input',{bubbles:true}));document.querySelector('#ta-gesture-record').click()}""")
    vx, vy = page.evaluate("""() => {const el=svg.querySelector('#shape'),p=svg.createSVGPoint();p.x=25;p.y=25;const q=p.matrixTransform(el.getScreenCTM());return [q.x,q.y]}""")
    page.evaluate("""p=>{const e=document.elementFromPoint(p.x,p.y);e.dispatchEvent(new MouseEvent('mousedown',{bubbles:true,cancelable:true,button:0,buttons:1,clientX:p.x,clientY:p.y}))}""", {'x': vx, 'y': vy})
    page.wait_for_timeout(130)
    page.evaluate("""p=>{const x=p.x+28,y=p.y+12,e=document.elementFromPoint(x,y);e.dispatchEvent(new MouseEvent('mousemove',{bubbles:true,cancelable:true,button:0,buttons:1,clientX:x,clientY:y}))}""", {'x': vx, 'y': vy})
    page.wait_for_timeout(140)
    page.evaluate("""p=>document.dispatchEvent(new MouseEvent('mouseup',{bubbles:true,cancelable:true,button:0,buttons:0,clientX:p.x+28,clientY:p.y+12}))""", {'x': vx, 'y': vy})
    virtual_paused = page.evaluate("""() => ({frames:selected.frames.map(f=>({...f})),calls:historyCalls.slice(),recording:TraceAnimatorGestureRecording.recording,normalDrag:!!dragState,time:Number(time.value)})""")
    assert virtual_paused['calls'][-1:] == ['begin:Gravação ao vivo'], virtual_paused
    assert virtual_paused['recording'] and not virtual_paused['normalDrag'] and 2.7 < virtual_paused['time'] <= 3.5, virtual_paused
    page.locator('#ta-gesture-record').click()
    virtual = page.evaluate("""() => ({frames:selected.frames.map(f=>({...f})),calls:historyCalls.slice(),recording:TraceAnimatorGestureRecording.recording,normalDrag:!!dragState})""")
    assert virtual['calls'][-2:] == ['begin:Gravação ao vivo', 'commit'], virtual
    assert not virtual['recording'] and not virtual['normalDrag'] and any(2.7 < f['t'] <= 3.5 for f in virtual['frames']), virtual

    # A long hold is clipped exactly at the project duration.
    page.evaluate("""() => {time.value='3.9';time.dispatchEvent(new Event('input',{bubbles:true}));document.querySelector('#ta-gesture-record').click()}""")
    bx, by = page.evaluate("""() => {const el=svg.querySelector('#shape'),p=svg.createSVGPoint();p.x=25;p.y=25;const q=p.matrixTransform(el.getScreenCTM());return [q.x,q.y]}""")
    page.evaluate("""p=>document.elementFromPoint(p.x,p.y).dispatchEvent(new MouseEvent('mousedown',{bubbles:true,cancelable:true,button:0,buttons:1,clientX:p.x,clientY:p.y}))""", {'x': bx, 'y': by})
    page.wait_for_timeout(40)
    page.evaluate("""p=>document.elementFromPoint(p.x+18,p.y+10).dispatchEvent(new MouseEvent('mousemove',{bubbles:true,cancelable:true,button:0,buttons:1,clientX:p.x+18,clientY:p.y+10}))""", {'x': bx, 'y': by})
    page.wait_for_timeout(220)
    boundary = page.evaluate("""() => ({frames:selected.frames.map(f=>({...f})),calls:historyCalls.slice(),recording:TraceAnimatorGestureRecording.recording,time:Number(time.value)})""")
    assert not boundary['recording'] and boundary['time'] == 4, boundary
    assert all(f['t'] <= 4 for f in boundary['frames']) and any(f['t'] == 4 for f in boundary['frames']), boundary
    assert boundary['calls'][-2:] == ['begin:Gravação ao vivo', 'commit'], boundary
    assert not errors, errors

    # Save project proves the added motion stays in the application's native editable format.
    with page.expect_download() as download:
        page.locator('#save-project').click()
    target = '/tmp/test-gesture-recording.traceanimator'
    download.value.save_as(target)
    project = json.loads(Path(target).read_text())
    assert project['format'] == 'traceanimator' and len(project['tracks']) == 1
    assert len(project['tracks'][0]['frames']) >= len(touch['frames'])
    chromium.close()

print('PASS: gravação temporal por mouse e toque real, atributos e quadros fora do trecho preservados, projeto editável')
