"""Regression checks for the clean, touch-first TraceAnimator workspace.

The test deliberately uses the existing semantic controls/features (canvas,
properties, MUPI, objects and live recording), not implementation-specific
selectors for a proposed new layout.
"""
from pathlib import Path
import os
import re
import shutil

from playwright.sync_api import sync_playwright


ROOT = Path(__file__).resolve().parents[1]
FILE = Path(os.environ.get("TRACEANIMATOR_FILE", ROOT / "index.html")).resolve().as_uri()
SVG = (
    b'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 120 80">'
    b'<rect id="shape" x="12" y="10" width="42" height="32" fill="#8055df"/>'
    b'<circle id="other" cx="88" cy="38" r="15" fill="#55b8df"/>'
    b'</svg>'
)
VIEWPORTS = [(320, 568, True), (390, 844, True), (1280, 900, False)]
PROPERTY_NAMES = {"x", "y", "rotation", "scale", "opacity"}


def accessible_control(page, name):
    """Find a named switch via its accessible role, without assuming a new ID."""
    pattern = re.compile(rf"^{re.escape(name)}$", re.IGNORECASE)
    for role in ("button", "tab"):
        candidate = page.get_by_role(role, name=pattern).first
        if candidate.count() and candidate.is_visible():
            return candidate
    raise AssertionError(f"Painel '{name}' não tem controle acessível")


def mupi_panel_control(page, name):
    """Resolve the property/MUPI switch next to MUPI, not a workspace tab."""
    mupi = accessible_control(page, "MUPI")
    group = mupi.locator("xpath=ancestor::*[@role='group' or @role='tablist'][1]")
    pattern = re.compile(rf"^{re.escape(name)}$", re.IGNORECASE)
    if group.count():
        candidate = group.get_by_role("button", name=pattern).first
        if candidate.count() and candidate.is_visible():
            return candidate
    candidates = page.get_by_role("button", name=pattern)
    for index in range(candidates.count()):
        candidate = candidates.nth(index)
        if candidate.is_visible() and candidate.get_attribute("aria-pressed") == "false":
            return candidate
    if candidates.count() and candidates.first.is_visible():
        return candidates.first
    raise AssertionError(f"Painel '{name}' não tem controle acessível junto ao MUPI")


def workspace_control(page, name):
    """Return a workspace dock control if this UI exposes the optional dock."""
    navigation = page.get_by_role("navigation", name=re.compile("painel de trabalho", re.I))
    if not navigation.count():
        return None
    pattern = re.compile(rf"^{re.escape(name)}$", re.IGNORECASE)
    candidate = navigation.get_by_role("button", name=pattern).first
    return candidate if candidate.count() and candidate.is_visible() else None


def assert_reachable(page, locator, min_height=1):
    locator.scroll_into_view_if_needed()
    box = locator.bounding_box()
    assert box and box["width"] > 0 and box["height"] >= min_height, box
    width = page.evaluate("innerWidth")
    height = page.evaluate("innerHeight")
    assert box["x"] >= -1 and box["x"] + box["width"] <= width + 1, box
    assert box["y"] >= -1 and box["y"] + box["height"] <= height + 1, box
    # Guard against a control that is technically visible but covered by a
    # neighboring panel or overlay at its center.
    assert locator.evaluate("el => { const r=el.getBoundingClientRect(); "
                            "const h=document.elementFromPoint(r.left+r.width/2, "
                            "r.top+r.height/2); return h===el || el.contains(h); }"), box
    return box


def test_clean_workspace_panel_switching_touch_and_desktop():
    executable = shutil.which("chromium") or shutil.which("chromium-browser")
    assert executable, "Chromium is required for the workspace regression check"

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

                # Preserve a real drawing through panel changes, using the
                # existing SVG import and canvas-selection path.
                page.locator("#file").set_input_files(
                    {"name": "workspace.svg", "mimeType": "image/svg+xml", "buffer": SVG}
                )
                page.wait_for_function("typeof svg !== 'undefined' && svg && svg.querySelector('#shape')")
                shape = page.locator("#stage svg #shape")
                assert shape.count() == 1
                if touch:
                    shape.tap()
                else:
                    shape.click(force=True)
                page.wait_for_function("typeof selected !== 'undefined' && selected && selected.element.id === 'shape'")

                stage = page.locator("#stage")
                stage_box = stage.bounding_box()
                assert stage_box and stage_box["width"] >= min(width * 0.5, 260), (width, stage_box)
                assert stage_box["height"] >= (80 if touch else 180), (width, stage_box)
                assert stage_box["x"] >= -1 and stage_box["x"] + stage_box["width"] <= width + 1, (width, stage_box)
                assert page.locator("#time").count() == 1
                assert page.locator("#add").count() == 1
                assert page.locator("#ta-gesture-record").count() == 1

                # Object navigation remains available without losing the
                # drawing or hiding the canvas behind an unclosable panel.
                objects_button = page.get_by_role("button", name=re.compile(r"^Objetos$", re.I)).first
                assert objects_button.count() and objects_button.is_visible()
                assert_reachable(page, objects_button, 28)
                objects_button.click()
                objects_panel = page.locator('[role="dialog"][aria-label*="objetos" i], #objects-panel').first
                assert objects_panel.is_visible()
                assert page.locator("#objects-list").is_visible()
                assert page.locator("#objects-list button").count() >= 2
                close = page.get_by_role("button", name=re.compile(r"fechar objetos|close objects|fechar|close", re.I)).first
                assert close.count() and close.is_visible()
                assert_reachable(page, close, 24)
                close.click()
                assert not objects_panel.is_visible()
                assert page.evaluate("selected.element.id") == "shape"

                # If the workspace offers separate timeline/property docks,
                # exercise both through accessible names and ensure only the
                # chosen editing surface is exposed. Older layouts keep both
                # in the document and simply skip this optional dock check.
                timeline_switch = workspace_control(page, "Linha do tempo")
                props_dock_switch = workspace_control(page, "Propriedades")
                timeline = page.locator(".timeline").first
                aside = page.locator("main > aside.panel").first
                if timeline_switch and props_dock_switch:
                    timeline_switch.click()
                    assert timeline.is_visible() and not aside.is_visible()
                    assert stage.is_visible()
                    props_dock_switch.click()
                    assert aside.is_visible() and not timeline.is_visible()

                # Exactly the five established transforms survive workspace
                # reorganization. Switch with user-facing names, not guessed IDs.
                mupi_switch = accessible_control(page, "MUPI")
                mupi_panel_control(page, "Propriedades").click()
                props = page.locator(".property-controls").first
                assert props.is_visible()
                assert not page.locator("#mupi-panel").is_visible()
                sliders = page.locator("input[data-slider-prop]")
                assert {sliders.nth(i).get_attribute("data-slider-prop") for i in range(sliders.count())} == PROPERTY_NAMES
                for index in range(sliders.count()):
                    slider = sliders.nth(index)
                    assert slider.get_attribute("aria-label"), "Slider sem nome acessível"
                    assert_reachable(page, slider, 32 if touch else 1)

                # Entering MUPI requires an explicit property choice and remains
                # non-destructive until Apply; switching away restores properties.
                mupi_switch = accessible_control(page, "MUPI")
                mupi_switch.click()
                mupi = page.locator("#mupi-panel")
                assert mupi.is_visible()
                assert not props.is_visible()
                mupi_prop = page.locator("[data-mupi-prop='x']")
                assert mupi_prop.is_visible()
                assert_reachable(page, mupi_prop, 38 if touch else 1)
                enter = page.locator("#mupi-enter")
                assert enter.is_disabled()
                mupi_prop.click()
                assert enter.is_enabled()
                assert_reachable(page, enter, 40 if touch else 1)
                enter.click()
                mupi_slider = page.locator("#mupi-delta-range")
                assert mupi_slider.is_visible()
                assert_reachable(page, mupi_slider, 38 if touch else 1)
                original_x = page.evaluate("selected.frames[0].x")
                mupi_slider.evaluate("el => { el.value='12'; el.dispatchEvent(new Event('input',{bubbles:true})); }")
                assert page.evaluate("selected.frames[0].x") == original_x, "MUPI preview changed the project before Apply"
                cancel = page.locator("#mupi-cancel")
                assert_reachable(page, cancel, 38 if touch else 1)
                cancel.click()
                assert page.evaluate("selected.frames[0].x") == original_x
                mupi_panel_control(page, "Propriedades").click()
                assert props.is_visible() and not mupi.is_visible()
                assert {sliders.nth(i).get_attribute("data-slider-prop") for i in range(sliders.count())} == PROPERTY_NAMES

                # Live gesture recording is still present, keyboard/touch
                # reachable, and can be armed/disarmed without changing frames.
                if timeline_switch:
                    timeline_switch.click()
                    assert timeline.is_visible() and not aside.is_visible()
                record = page.locator("#ta-gesture-record")
                assert record.is_visible() and record.get_attribute("aria-pressed") == "false"
                assert_reachable(page, record, 28)
                frames_before = page.evaluate("JSON.stringify(selected.frames)")
                record.click()
                assert record.get_attribute("aria-pressed") == "true"
                assert page.evaluate("TraceAnimatorGestureRecording.armed")
                if props_dock_switch:
                    props_dock_switch.click()
                    stop = page.locator('#ta-stop-record')
                    assert_reachable(page, stop, 28)
                    stop.click()
                else:
                    record.click()
                assert record.get_attribute("aria-pressed") == "false"
                assert page.evaluate("JSON.stringify(selected.frames)") == frames_before

                # No horizontal overflow on the tested phone widths; canvas and
                # current editing surface remain on-screen after panel changes.
                if touch:
                    dimensions = page.evaluate("({doc:document.documentElement.scrollWidth, body:document.body.scrollWidth})")
                    assert dimensions["doc"] <= width + 1 and dimensions["body"] <= width + 1, (width, dimensions)
                    final_stage = stage.bounding_box()
                    assert final_stage and final_stage["height"] >= 80
                assert not errors, (width, errors)
                context.close()
        finally:
            browser.close()
