"""Mobile E2E regression for gravity-preview invalidation and property editing."""
from pathlib import Path
import shutil
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
SVG = b'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 100 100"><circle id="ball" cx="50" cy="50" r="20" fill="red"/></svg>'


def test_mobile_gravity_preview_apply_undo_and_property_controls():
    with sync_playwright() as p:
        browser = p.chromium.launch(executable_path=shutil.which("chromium") or shutil.which("chromium-browser"), args=["--no-sandbox"])
        page = browser.new_page(viewport={"width": 390, "height": 844}, device_scale_factor=2, is_mobile=True, has_touch=True)
        errors = []
        page.on("pageerror", lambda error: errors.append(str(error)))
        page.goto(ROOT.joinpath("index.html").as_uri())
        page.set_default_timeout(8000)

        def tap(selector):
            target = page.locator(selector)
            target.scroll_into_view_if_needed()
            box = target.bounding_box()
            assert box, f"{selector} has no visible touch target"
            page.touchscreen.tap(box["x"] + box["width"] / 2, box["y"] + box["height"] / 2)

        def touch_slider(prop, target_value):
            slider = page.locator(f"#slider-{prop}")
            slider.scroll_into_view_if_needed()
            assert slider.is_enabled(), f"{prop} slider is not active"
            box = slider.bounding_box()
            low, high = float(slider.get_attribute("min")), float(slider.get_attribute("max"))
            target_x = box["x"] + 14 + (box["width"] - 28) * (target_value - low) / (high - low)
            y = box["y"] + box["height"] / 2
            current = float(slider.input_value())
            start_x = box["x"] + 14 + (box["width"] - 28) * (current - low) / (high - low)
            cdp = page.context.new_cdp_session(page)
            cdp.send("Input.dispatchTouchEvent", {"type": "touchStart", "touchPoints": [{"x": start_x, "y": y, "id": 1}]})
            cdp.send("Input.dispatchTouchEvent", {"type": "touchMove", "touchPoints": [{"x": target_x, "y": y, "id": 1}]})
            cdp.send("Input.dispatchTouchEvent", {"type": "touchEnd", "touchPoints": []})
            cdp.detach()
            return float(page.locator(f"#number-{prop}").input_value())

        page.locator("#file").set_input_files({"name": "ball.svg", "mimeType": "image/svg+xml", "buffer": SVG})
        page.locator("#ball").click(force=True)
        page.locator("#time").evaluate("e => { e.value = '.5'; e.dispatchEvent(new Event('input', {bubbles:true})); }")
        tap("#add")
        original = page.evaluate("JSON.stringify(selected.frames)")
        tap("#ta-properties-toggle")
        tap("#gravity-open")
        tap("#gravity-preview")
        assert page.locator("#gravity-apply").is_enabled()
        assert page.evaluate("JSON.stringify(selected.frames)") == original, "preview must not mutate keyframes"

        # A genuine touch edit must dismiss the read-only physics overlay; otherwise
        # the old preview can repaint Y/axis-scale and its bake becomes stale.
        tap("#gravity-back")
        tap('[data-mobile-prop="y"]')
        edited_y = touch_slider("y", 20)
        assert abs(edited_y - 20) < 2
        assert page.locator("#gravity-apply").is_disabled()
        assert "prévia descartada" in page.locator("#gravity-status").text_content().lower()
        tap("#add")
        saved_y = page.evaluate("selected.frames.find(f => Math.abs(f.t - Number(time.value)) < .001).y")
        assert abs(saved_y - edited_y) < .2

        # A fresh bake applies once, remains undoable, and leaves selection usable.
        tap("#gravity-open")
        tap("#gravity-preview")
        assert page.locator("#gravity-apply").is_enabled()
        tap("#gravity-apply")
        assert len(page.evaluate("selected.frames")) > 2
        assert page.locator("#gravity-apply").is_disabled()
        assert page.locator("#ta-undo").is_enabled()
        tap("#gravity-back")
        for prop, value in (("x", 25), ("y", 30), ("rotation", 45), ("scale", 150)):
            tap(f'[data-mobile-prop="{prop}"]')
            actual = touch_slider(prop, value)
            assert abs(actual - value) < 3, f"{prop} touch slider did not change"
            rendered = page.evaluate("prop => ({outer:selected.outer.getAttribute('transform'),rotation:selected.rot.getAttribute('transform'),scale:selected.scale.getAttribute('transform'),field:Number(document.querySelector('#number-'+prop).value)})", prop)
            assert abs(rendered["field"] - actual) < .2
            if prop in ("x", "y"):
                assert str(round(actual, 1)) in rendered["outer"]
            elif prop == "rotation":
                assert str(round(actual, 1)) in rendered["rotation"]
            else:
                assert rendered["scale"] != "scale(1 1)"

        applied_count = page.evaluate("selected.frames.length")
        tap("#ta-undo")
        assert page.evaluate("selected === null")
        assert page.locator("#ta-redo").is_enabled()
        page.locator("#ball").click(force=True)
        assert page.evaluate("selected.frames.length") < applied_count
        for prop, value in (("x", 12), ("y", 16), ("rotation", 20), ("scale", 125)):
            tap(f'[data-mobile-prop="{prop}"]')
            actual = touch_slider(prop, value)
            tap("#add")
            saved = page.evaluate("prop => selected.frames.find(f => Math.abs(f.t - Number(time.value)) < .001)[prop]", prop)
            assert abs(saved - actual) < .2, f"{prop} could not be saved after undo/reselection"

        assert not errors, errors
        browser.close()
