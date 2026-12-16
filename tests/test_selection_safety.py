from pathlib import Path
import shutil
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
SLIDERS = (ROOT / "src/sliders.js").read_text()
EDITOR = (ROOT / "src/editor-02.js").read_text()
CSS = (ROOT / "styles/editor.css").read_text() + (ROOT / "styles/compact-mobile.css").read_text()


def test_property_selection_is_explicit_and_single_property_only():
    assert "let selectedProperty = null" in SLIDERS
    assert "window.TracePropertySelection = selectionAPI" in SLIDERS
    assert "selected: () => selectedProperty" in SLIDERS
    assert "select(prop)" in SLIDERS and "clear()" in SLIDERS
    assert "selectedProperty !== control.prop" in SLIDERS
    assert "control.range.disabled = !active" in SLIDERS
    assert "control.field.disabled = !active" in SLIDERS
    assert "control.toggle.disabled = !active" in SLIDERS
    assert "dataset.selectProperty = prop" in SLIDERS
    assert "ta:selection" in SLIDERS and "selectionAPI.clear()" in SLIDERS


def test_object_deselection_preserves_tracks_and_notifies_listeners():
    assert "id='ta-deselect-object'" in EDITOR
    handler = EDITOR.split("deselectObjectButton.addEventListener('click',()=>{", 1)[1]
    handler = handler.split("});", 1)[0]
    assert "selected.element.classList.remove('selected')" in handler
    assert "selected=null" in handler
    assert "new Event('ta:selection')" in handler
    assert "refresh()" in handler and "pivotAPI.render()" in handler
    assert "tracks.delete" not in handler and "historyAPI.begin" not in handler


def test_touch_controls_are_large_and_property_list_scrolls_safely():
    assert "min-height:42px" in CSS
    assert "touch-action:pan-y" in CSS
    assert "overscroll-behavior:contain" in CSS
    assert "overflow-y:auto" in CSS
    assert "#ta-clear-property" in CSS and "#ta-deselect-object" in CSS


def test_selection_safety_in_chromium():
    url = (ROOT / "index.html").as_uri()
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(executable_path=shutil.which("chromium"), args=["--no-sandbox"])
        page = browser.new_page(viewport={"width": 360, "height": 760})
        errors = []
        page.on("pageerror", lambda error: errors.append(str(error)))
        page.goto(url)
        page.wait_for_function("window.TracePropertySelection")
        assert page.evaluate("[...document.querySelectorAll('[data-slider-prop]')].every(e=>e.disabled)")
        assert page.evaluate("TracePropertySelection.selected() === null")
        page.click("#example")
        geometry = page.evaluate("(() => {const e=document.querySelector('.property-controls'),r=document.querySelector('#ta-deselect-object').getBoundingClientRect();return {client:e.clientHeight,scroll:e.scrollHeight,button:r.height,touch:getComputedStyle(e).touchAction}})()")
        assert geometry["client"] > 0 and geometry["scroll"] > geometry["client"], geometry
        assert geometry["button"] > 0 and geometry["touch"] == "pan-y", geometry
        page.evaluate("choose({target:svg.querySelector('[id=\\\"6\\\"]'),stopPropagation(){}})")
        page.click("[data-select-property=x]")
        assert page.evaluate("TracePropertySelection.selected() === 'x' && !document.querySelector('#slider-x').disabled && document.querySelector('#slider-y').disabled")
        page.click("#ta-clear-property")
        assert page.evaluate("TracePropertySelection.selected() === null && [...document.querySelectorAll('[data-slider-prop]')].every(e=>e.disabled)")
        page.click("[data-select-property=y]")
        page.evaluate("choose({target:svg.querySelector('[id=\\\"7\\\"]'),stopPropagation(){}})")
        assert page.evaluate("TracePropertySelection.selected() === null && selected.element.id === '7'")
        before = page.evaluate("({count:tracks.size,frames:selected.frames.length})")
        page.click("#ta-deselect-object")
        after = page.evaluate("({selected:!!selected,count:tracks.size,frames:tracks.size ? [...tracks.values()].find(t=>t.element.id==='7').frames.length : -1,property:TracePropertySelection.selected()})")
        assert after == {"selected": False, "count": before["count"], "frames": before["frames"], "property": None}, after
        assert not errors, errors
        browser.close()
