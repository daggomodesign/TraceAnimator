"""Regression coverage for the persistent canvas-adjacent transport bar."""
from pathlib import Path
import shutil

from playwright.sync_api import sync_playwright


ROOT = Path(__file__).resolve().parents[1]
FILE = (ROOT / "index.html").resolve().as_uri()
SVG = (
    b'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 120 80">'
    b'<rect id="shape" x="12" y="10" width="42" height="32" fill="#8055df"/>'
    b'<circle id="other" cx="88" cy="38" r="15" fill="#55b8df"/>'
    b'</svg>'
)
VIEWPORTS = [(320, 568, True), (390, 844, True), (1280, 900, False)]


def assert_on_screen(page, locator):
    box = locator.bounding_box()
    assert box and box["width"] > 0 and box["height"] > 0, box
    assert box["x"] >= -1 and box["x"] + box["width"] <= page.evaluate("innerWidth") + 1, box
    assert box["y"] >= -1 and box["y"] + box["height"] <= page.evaluate("innerHeight") + 1, box
    assert locator.evaluate(
        "el => { const r=el.getBoundingClientRect(); const h=document.elementFromPoint(r.left+r.width/2,r.top+r.height/2); return h===el || el.contains(h); }"
    ), box


def test_transport_is_below_timeline_persistent_and_functional():
    executable = shutil.which("chromium") or shutil.which("chromium-browser")
    assert executable, "Chromium is required for this regression check"
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(executable_path=executable, args=["--no-sandbox"])
        try:
            for width, height, touch in VIEWPORTS:
                context = browser.new_context(
                    viewport={"width": width, "height": height},
                    is_mobile=touch,
                    has_touch=touch,
                )
                page = context.new_page()
                page.set_default_timeout(6000)
                errors = []
                page.on("pageerror", lambda error: errors.append(str(error)))
                page.goto(FILE)
                page.locator("#file").set_input_files(
                    {"name": "transport.svg", "mimeType": "image/svg+xml", "buffer": SVG}
                )
                page.wait_for_function("svg && svg.querySelector('#shape')")
                shape = page.locator("#stage svg #shape")
                shape.tap() if touch else shape.click(force=True)
                page.wait_for_function("selected && selected.element.id === 'shape'")

                stage = page.locator("#stage")
                bar = page.locator(".ta-transport-bar")
                assert bar.is_visible()
                timeline = page.locator(".timeline")
                assert stage.evaluate("el => el.nextElementSibling === document.querySelector('.timeline')")
                assert timeline.evaluate("el => el.parentElement === document.querySelector('main > section.panel')")
                assert bar.evaluate("el => el.parentElement === document.querySelector('main')")
                assert timeline.bounding_box()["y"] + timeline.bounding_box()["height"] <= bar.bounding_box()["y"] + 1
                for selector in ("#play", "#add", "#remove", "#ta-undo", "#ta-redo", "#ta-gesture-record"):
                    control = bar.locator(selector)
                    assert control.count() == 1 and control.is_visible(), selector
                assert_on_screen(page, bar.locator("#play"))

                play = bar.locator("#play")
                play.click()
                assert play.get_attribute("data-playing") == "true"
                play.click()
                assert play.get_attribute("data-playing") == "false"

                before = page.evaluate("selected.frames.length")
                page.locator("#time").evaluate("el => {el.value='0.1';el.dispatchEvent(new Event('input',{bubbles:true}))}")
                bar.locator("#add").click()
                assert page.evaluate("selected.frames.length") == before + 1
                bar.locator("#remove").click()
                assert page.evaluate("selected.frames.length") == before

                page.locator("#objects-open").click()
                assert page.locator("#objects-panel").is_visible()
                assert bar.is_visible(), "Transport must remain visible in the Objects view"
                assert_on_screen(page, bar.locator("#play"))
                page.locator("#objects-close").click()

                property_toggle = page.locator("#ta-properties-toggle")
                if property_toggle.is_visible():
                    property_toggle.click()
                    assert bar.is_visible(), "Transport must remain visible in the Properties view"
                    assert not page.locator(".timeline").is_visible()
                    property_panel = page.locator("#ta-properties-panel")
                    assert property_panel.is_visible()
                    assert stage.bounding_box()["y"] + stage.bounding_box()["height"] <= property_panel.bounding_box()["y"] + 1
                    assert property_panel.bounding_box()["y"] + property_panel.bounding_box()["height"] <= bar.bounding_box()["y"] + 1
                    assert_on_screen(page, bar.locator("#add"))
                    property_toggle.click()
                page.locator("#objects-open").click()
                assert bar.is_visible()
                objects_panel = page.locator("#objects-panel")
                assert objects_panel.is_visible()
                if touch:
                    assert objects_panel.bounding_box()["y"] + objects_panel.bounding_box()["height"] <= bar.bounding_box()["y"] + 1
                assert_on_screen(page, bar.locator("#play"))
                assert not errors, (width, errors)
                context.close()
        finally:
            browser.close()
