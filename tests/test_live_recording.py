from pathlib import Path
import json
import os
import shutil

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
URL = Path(os.environ.get("TRACEANIMATOR_FILE", ROOT / "index.html")).resolve().as_uri()
SVG = b'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 240 160">
  <rect id="actor" x="20" y="20" width="42" height="32" fill="#7040c0"/>
  <circle id="other" cx="155" cy="65" r="18" fill="#e05050"/>
</svg>'''


def interpolated(frames, t, prop):
    if t <= frames[0]["t"]:
        return frames[0][prop]
    for left, right in zip(frames, frames[1:]):
        if left["t"] <= t <= right["t"]:
            ratio = (t - left["t"]) / (right["t"] - left["t"])
            return left[prop] + ratio * (right[prop] - left[prop])
    return frames[-1][prop]


def set_time(page, value):
    page.locator("#time").evaluate(
        "(e,v)=>{e.value=String(v);e.dispatchEvent(new Event('input',{bubbles:true}))}",
        value,
    )


def set_slider(page, name, value):
    page.locator(f"#slider-{name}").evaluate(
        "(e,v)=>{e.value=String(v);e.dispatchEvent(new Event('input',{bubbles:true}))}",
        value,
    )


with sync_playwright() as p:
    browser = p.chromium.launch(
        executable_path=shutil.which("chromium") or shutil.which("chromium-browser"),
        args=["--no-sandbox"],
    )
    page = browser.new_page(
        accept_downloads=True, viewport={"width": 390, "height": 844}
    )
    errors = []
    page.on("pageerror", lambda error: errors.append(str(error)))
    page.goto(URL)
    page.locator("#file").set_input_files(
        {"name": "live-recording.svg", "mimeType": "image/svg+xml", "buffer": SVG}
    )
    page.wait_for_function("document.querySelector('#status').textContent.includes('Desenho aberto')")

    # Build two ordinary animated tracks using the same visible slider controls
    # that live recording is expected to capture.
    page.evaluate("choose({target:svg.querySelector('#actor'),stopPropagation(){}})")
    if page.locator("#ta-gesture-record").count() == 0:
        page.add_script_tag(path=str(ROOT / "src" / "gesture-recording.js"))
    assert page.locator("#ta-gesture-record").count() == 1
    set_time(page, 2)
    for prop, value in (("x", 60), ("y", 24), ("rotation", 24), ("scale", 135), ("opacity", 68)):
        set_slider(page, prop, value)
    page.locator("#add").click()

    page.evaluate("choose({target:svg.querySelector('#other'),stopPropagation(){}})")
    set_time(page, 2)
    set_slider(page, "x", 84)
    set_slider(page, "y", -12)
    page.locator("#add").click()

    page.evaluate("choose({target:svg.querySelector('#actor'),stopPropagation(){}})")
    baseline = page.evaluate("selected.frames.map(f=>({...f}))")
    assert any(frame["t"] == 2 for frame in baseline), baseline
    set_time(page, 0.4)
    other_start = page.evaluate(
        "tracks.get(svg.querySelector('#other')).outer.getAttribute('transform')"
    )

    # Starting live recording must also start playback; no stage/object gesture
    # is sent anywhere in this test.
    page.locator("#ta-gesture-record").click()
    page.wait_for_function("Number(document.querySelector('#time').value) > 0.65", timeout=3000)
    moving_time = float(page.locator("#time").input_value())
    assert moving_time > 0.65, moving_time
    other_moving = page.evaluate(
        "tracks.get(svg.querySelector('#other')).outer.getAttribute('transform')"
    )
    assert other_moving != other_start, (other_start, other_moving)

    # Change two properties at distinct moments during playback. Other actor
    # properties are intentionally left to their existing interpolated values.
    set_slider(page, "x", 112)
    page.wait_for_timeout(220)
    set_slider(page, "rotation", 72)
    page.wait_for_timeout(220)
    page.locator("#ta-gesture-record").click()

    recorded = page.evaluate("selected.frames.map(f=>({...f}))")
    assert recorded != baseline, {"before": baseline, "after": recorded}
    captured = [frame for frame in recorded if 0.4 < frame["t"] < 1.5]
    assert captured, recorded
    assert any(frame["x"] >= 100 for frame in captured), captured
    assert any(frame["rotation"] >= 60 for frame in captured), captured
    for frame in captured:
        for prop in ("y", "scale", "opacity"):
            expected = interpolated(baseline, frame["t"], prop)
            assert abs(frame[prop] - expected) < 0.05, (prop, frame, expected, baseline)
    assert next(frame for frame in recorded if frame["t"] == 2) == next(
        frame for frame in baseline if frame["t"] == 2
    ), {"before": baseline, "after": recorded}
    assert recorded[0] == baseline[0], {"before": baseline, "after": recorded}

    # All samples made by one recording are one undoable edit; redo restores it.
    page.locator("#ta-undo").click()
    page.evaluate("choose({target:svg.querySelector('#actor'),stopPropagation(){}})")
    undone = page.evaluate("selected.frames.map(f=>({...f}))")
    assert undone == baseline, {"expected": baseline, "undo": undone}
    assert page.locator("#ta-redo").is_enabled()
    page.locator("#ta-redo").click()
    page.evaluate("choose({target:svg.querySelector('#actor'),stopPropagation(){}})")
    redone = page.evaluate("selected.frames.map(f=>({...f}))")
    assert redone == recorded, {"recorded": recorded, "redo": redone}

    with page.expect_download() as download:
        page.locator("#save-project").click()
    project_path = "/tmp/test-live-recording.traceanimator"
    download.value.save_as(project_path)
    saved = json.loads(Path(project_path).read_text())
    assert saved["format"] == "traceanimator" and len(saved["tracks"]) == 2
    # Track IDs in the project are wrapper IDs (numeric), ordered by creation.
    assert saved["tracks"][0]["frames"] == recorded, saved["tracks"]

    # A saved native project must restore both tracks and the complete recording.
    page.reload()
    page.locator("#project-file").set_input_files(project_path)
    page.wait_for_function("document.querySelector('#status').textContent.includes('Projeto aberto')")
    page.evaluate("choose({target:svg.querySelector('#actor'),stopPropagation(){}})")
    assert page.evaluate("selected.frames.map(f=>({...f}))") == recorded
    assert page.evaluate("tracks.size") == 2
    assert not errors, errors
    browser.close()

print("PASS: gravação em tempo real por sliders, reprodução de outras trilhas, histórico e reabertura do projeto")
