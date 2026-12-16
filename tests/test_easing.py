from pathlib import Path
import json
import os
import shutil
import xml.etree.ElementTree as ET

from playwright.sync_api import sync_playwright, expect

ROOT = Path(__file__).resolve().parents[1]
URL = Path(os.environ.get("TRACEANIMATOR_FILE", ROOT / "index.html")).resolve().as_uri()
SVG = b'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 240 160"><rect id="sol" x="20" y="20" width="40" height="30" fill="#a982ee"/></svg>'

with sync_playwright() as p:
    browser = p.chromium.launch(executable_path=shutil.which("chromium") or shutil.which("chromium-browser"), args=["--no-sandbox"])
    page = browser.new_page(accept_downloads=True, viewport={"width": 390, "height": 844})
    errors = []
    page.on("pageerror", lambda e: errors.append(str(e)))
    page.goto(URL)
    page.locator("#file").set_input_files({"name": "easing.svg", "mimeType": "image/svg+xml", "buffer": SVG})
    page.locator("#sol").click()
    page.locator("#ta-properties-toggle").click()
    assert page.locator("#ta-easing-apply").is_disabled()

    # Add a destination keyframe with a changed position.
    page.locator("#time").evaluate("e=>{e.value='1';e.dispatchEvent(new Event('input',{bubbles:true}))}")
    page.locator("#number-x").evaluate("e=>{e.value='100';e.dispatchEvent(new Event('input',{bubbles:true}))}")
    page.locator("#add").click()
    page.locator("#time").evaluate("e=>{e.value='0';e.dispatchEvent(new Event('input',{bubbles:true}))}")
    assert not page.locator("#ta-easing-apply").is_disabled()
    stage_height = page.locator("#stage").evaluate("e=>e.getBoundingClientRect().height")

    # Check all four named presets affect only the selected 0s -> 1s segment.
    expectations = {"linear": 50, "ease-in": 31.5, "ease-out": 68.5, "ease-in-out": 50}
    for mode, expected in expectations.items():
        page.locator("#ta-easing-mode").select_option(mode)
        page.locator("#ta-easing-apply").click()
        value = page.evaluate("at(selected,.5).x")
        assert abs(value - expected) < 1.5, (mode, value, expected)
        assert page.locator("#ta-easing-status").inner_text().startswith("Quadro 0,0 s → 1,0 s")
        assert page.locator("#stage").evaluate("e=>e.getBoundingClientRect().height") == stage_height

    # Undo/redo of easing is included in the bounded history.
    page.locator("#ta-undo").click()
    assert abs(page.evaluate("at([...tracks.values()][0],.5).x") - 68.5) < 1.5
    page.locator("#ta-redo").click()
    assert abs(page.evaluate("at([...tracks.values()][0],.5).x") - 50) < 1.5

    # Set ease-in again, verify the actual preview and project round trip.
    page.locator("#sol").click()
    page.locator("#ta-easing-mode").select_option("ease-in")
    page.locator("#ta-easing-apply").click()
    page.locator("#time").evaluate("e=>{e.value='.5';e.dispatchEvent(new Event('input',{bubbles:true}))}")
    assert abs(float(page.locator("#number-x").input_value()) - 31.5) < 1.5
    page.locator("#time").evaluate("e=>{e.value='0';e.dispatchEvent(new Event('input',{bubbles:true}))}")
    with page.expect_download() as download:
        page.locator("#save-project").click()
    project_path = "/tmp/traceanimator-easing.traceanimator"
    download.value.save_as(project_path)
    project = json.loads(Path(project_path).read_text())
    assert project["tracks"][0]["frames"][0]["easing"] == "ease-in"

    # Export uses SVG spline keyframes, with the chosen curve on the matching segment.
    with page.expect_download() as download:
        page.locator("#export").click()
    export_path = "/tmp/traceanimator-easing.svg"
    download.value.save_as(export_path)
    root = ET.parse(export_path).getroot()
    animations = root.findall(".//{http://www.w3.org/2000/svg}animateTransform")
    assert animations
    translation = next(a for a in animations if a.get("type") == "translate")
    assert translation.get("calcMode") == "spline"
    assert translation.get("keySplines").split(";")[0] == "0.42 0 1 1"

    page.reload()
    page.locator("#project-file").set_input_files(project_path)
    expect(page.locator("#status")).to_contain_text("Projeto aberto", timeout=5000)
    page.locator("#sol").click()
    assert abs(page.evaluate("at(selected,.5).x") - 31.5) < 1.5

    # A v1 project created before easing has no easing field and remains linear.
    legacy = json.loads(Path(project_path).read_text())
    for track in legacy["tracks"]:
        for frame in track["frames"]:
            frame.pop("easing", None)
    legacy_path = "/tmp/traceanimator-easing-legacy.traceanimator"
    Path(legacy_path).write_text(json.dumps(legacy))
    page.locator("#project-file").set_input_files(legacy_path)
    page.locator("#sol").click()
    assert abs(page.evaluate("at(selected,.5).x") - 50) < 0.01

    assert not errors, errors
    browser.close()

print("PASS: linear and three easing presets, scoped segment, undo/redo, preview, project compatibility/round-trip and SVG keySplines")
