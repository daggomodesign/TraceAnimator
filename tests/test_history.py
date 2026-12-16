from pathlib import Path
import json, os, shutil
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
URL = Path(os.environ.get("TRACEANIMATOR_FILE", ROOT / "index.html")).resolve().as_uri()
SVG = b'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 240 160"><rect id="background" width="240" height="160"/><circle id="sol" cx="120" cy="80" r="25" fill="#a982ee"/></svg>'

with sync_playwright() as p:
    browser = p.chromium.launch(executable_path=shutil.which("chromium") or shutil.which("chromium-browser"), args=["--no-sandbox"])
    page = browser.new_page(accept_downloads=True, viewport={"width": 390, "height": 844})
    errors = []
    page.on("pageerror", lambda e: errors.append(str(e)))
    page.goto(URL)
    page.locator("#file").set_input_files({"name": "history.svg", "mimeType": "image/svg+xml", "buffer": SVG})
    assert page.locator("#ta-undo").is_disabled() and page.locator("#ta-redo").is_disabled()

    # A keyframe add is one operation, with functional redo.
    page.evaluate("choose({target:svg.querySelector('#sol'),stopPropagation(){}})")
    page.locator("#time").evaluate("e=>{e.value=1;e.dispatchEvent(new Event('input',{bubbles:true}))}")
    page.locator("#ta-properties-toggle").click()
    page.locator('[data-mobile-prop="x"]').click()
    page.locator("[data-number-for=number-x]").click()
    page.locator("#number-x").fill("35")
    page.locator("#add").click()
    assert page.evaluate("selected.frames.length") == 2
    assert page.locator("#ta-undo").is_enabled()
    page.locator("#ta-undo").click()
    assert page.evaluate("tracks.size") == 0
    assert page.locator("#ta-redo").is_enabled()
    page.locator("#ta-redo").click()
    assert page.evaluate("[...tracks.values()][0].frames.length") == 2

    # A real stage drag is a single transaction (not one entry per mousemove).
    page.evaluate("choose({target:svg.querySelector('#sol'),stopPropagation(){}})")
    page.locator('[data-mobile-prop="x"]').click()
    drag_before = page.evaluate("JSON.stringify(selected.frames)")
    box = page.locator("#sol").bounding_box()
    page.mouse.move(box["x"] + box["width"] * 0.82, box["y"] + box["height"] / 2)
    page.mouse.down()
    page.mouse.move(box["x"] + box["width"] * 0.82 + 24, box["y"] + box["height"] / 2 + 8, steps=4)
    page.mouse.up()
    drag_after = page.evaluate("JSON.stringify([...tracks.values()][0].frames)")
    assert drag_after != drag_before
    page.locator("#ta-undo").click()
    assert page.evaluate("JSON.stringify([...tracks.values()][0].frames)") == drag_before
    page.locator("#ta-redo").click()
    assert page.evaluate("JSON.stringify([...tracks.values()][0].frames)") == drag_after

    # Pivot updates include both pivot coordinates and compensated frames.
    before = page.evaluate("TraceAnimatorPivot.get([...tracks.values()][0])")
    page.evaluate("TraceAnimatorPivot.set([...tracks.values()][0], 133, 91)")
    after = page.evaluate("TraceAnimatorPivot.get([...tracks.values()][0])")
    assert (after["x"], after["y"]) == (133, 91)
    page.locator("#ta-undo").click()
    undone = page.evaluate("TraceAnimatorPivot.get([...tracks.values()][0])")
    assert (undone["x"], undone["y"]) == (before["x"], before["y"])
    page.locator("#ta-redo").click()
    assert page.evaluate("TraceAnimatorPivot.get([...tracks.values()][0]).x") == 133

    # Object grouping changes hierarchy, and history restores exact membership.
    page.click("#objects-open")
    page.get_by_role("button", name="Marcar background", exact=True).click()
    page.get_by_role("button", name="Marcar sol", exact=True).click()
    page.click("#object-group")
    assert page.evaluate("svg.querySelector('#background').closest('[data-ta-group]')?.getAttribute('data-ta-group')") == "1"
    page.click("#objects-close")
    page.locator("#ta-undo").click()
    assert page.evaluate("!svg.querySelector('#background').closest('[data-ta-group]') && svg.querySelector('#sol').closest('[data-trace-wrapper]')!==null")
    page.locator("#ta-redo").click()
    assert page.evaluate("svg.querySelector('#background').closest('[data-ta-group]')?.getAttribute('data-ta-group')") == "1"
    if page.locator("#ta-properties-close").is_visible():
        page.locator("#ta-properties-close").click()

    # Duration is undoable and a new edit after undo invalidates redo.
    old_duration = float(page.locator("#duration").input_value())
    page.locator("#duration").fill("5")
    page.locator("#duration").press("Enter")
    assert float(page.locator("#duration").input_value()) == 5
    page.locator("#ta-undo").click()
    assert float(page.locator("#duration").input_value()) == old_duration
    page.locator("#duration").fill("6")
    page.locator("#duration").press("Enter")
    assert page.locator("#ta-redo").is_disabled()

    # Save/open retains hierarchy, tracks and pivot; opening clears history.
    with page.expect_download() as download:
        page.locator("#save-project").click()
    project_path = "/tmp/traceanimator-history.traceanimator"
    download.value.save_as(project_path)
    saved = json.loads(Path(project_path).read_text())
    assert len(saved["tracks"]) == 2 and any(t["cx"] == 133 for t in saved["tracks"])
    page.reload()
    page.locator("#project-file").set_input_files(project_path)
    page.wait_for_function("document.querySelector('#status').textContent.includes('Projeto aberto')")
    assert page.locator("#ta-undo").is_disabled() and page.locator("#ta-redo").is_disabled()
    assert page.evaluate("svg.querySelector('#background').closest('[data-ta-group]')?.getAttribute('data-ta-group')") == "1"
    page.evaluate("choose({target:svg.querySelector('#sol'),stopPropagation(){}})")
    assert page.evaluate("TraceAnimatorPivot.get(selected).x") == 133
    assert not errors, errors
    browser.close()

print("PASS: undo/redo keyframes, pivots, grouping, duration, redo invalidation and project round-trip")
