"""End-to-end touch tests for live recording (run with pytest).

Set TRACEANIMATOR_FILE to a built offline HTML file to exercise that bundle;
otherwise the modular index.html is loaded. Chromium is emulated as a touch
screen, and touch input is dispatched through CDP so PointerEvents are trusted.
"""
from pathlib import Path
import os
import shutil

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
URL = Path(os.environ.get("TRACEANIMATOR_FILE", ROOT / "index.html")).resolve().as_uri()
SVG = b'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 240 160">
  <rect id="actor" x="20" y="20" width="42" height="32" fill="#7040c0"/>
</svg>'''


def _touch(cdp, kind, x=None, y=None):
    points = [] if kind == "touchEnd" else [
        {"x": x, "y": y, "id": 1, "radiusX": 3, "radiusY": 3, "force": 1}
    ]
    cdp.send("Input.dispatchTouchEvent", {"type": kind, "touchPoints": points})


def _slider_point(page, selector, value=None):
    """Return the actual thumb-center position, accounting for its CSS width."""
    return page.locator(selector).evaluate(
        """(el, wanted) => {
          const r = el.getBoundingClientRect();
          // Chromium reports the input width for this pseudo-element; use the
          // actual mobile thumb width rather than the misleading computed value.
          const thumb = 22;
          const min = Number(el.min), max = Number(el.max);
          const v = wanted === null ? Number(el.value) : wanted;
          const q = Math.max(0, Math.min(1, (v - min) / (max - min)));
          return {x: r.left + thumb / 2 + q * (r.width - thumb),
                  y: r.top + r.height / 2, value: Number(el.value),
                  min, max, thumb};
        }""",
        value,
    )


def _set_time(page, value):
    page.locator("#time").evaluate(
        "(el, v) => { el.value=String(v); el.dispatchEvent(new Event('input',{bubbles:true})); }",
        value,
    )


def _clock(page):
    return float(page.locator("#time").input_value())


def _assert_close(actual, expected, tolerance=0.001):
    assert abs(actual - expected) <= tolerance, (actual, expected, tolerance)


def _assert_frozen(page, expected, delay_ms=280):
    page.wait_for_timeout(delay_ms)
    actual = _clock(page)
    assert abs(actual - expected) <= 0.001, (
        "a gravação pausada/sem gesto deve manter a posição da timeline",
        expected,
        actual,
    )


def test_touch_arms_pauses_resumes_records_stage_undo_and_auto_stops():
    with sync_playwright() as p:
        executable = shutil.which("chromium") or shutil.which("chromium-browser")
        browser = p.chromium.launch(
            executable_path=executable,
            args=["--no-sandbox"],
        )

        try:
            context = browser.new_context(
                viewport={"width": 390, "height": 844},
                is_mobile=True,
                has_touch=True,
            )
            page = context.new_page()
            page.set_default_timeout(10_000)
            page_errors = []
            page.on("pageerror", lambda error: page_errors.append(str(error)))
            page.goto(URL)
            page.locator("#file").set_input_files(
                {"name": "touch-recording.svg", "mimeType": "image/svg+xml", "buffer": SVG}
            )
            page.wait_for_function("document.querySelector('#status').textContent.includes('Desenho aberto')")
            page.evaluate("choose({target:svg.querySelector('#actor'),stopPropagation(){}})")
            page.locator('[data-select-property="x"]').click()
            page.wait_for_function("selected && !document.querySelector('#slider-x').disabled")

            # Keep enough time for all manual gestures and a final automatic end.
            page.locator("#duration").fill("3")
            page.locator("#duration").press("Enter")
            page.wait_for_timeout(80)
            _set_time(page, 0.2)
            baseline = page.evaluate("selected.frames.map(f => ({...f}))")
            assert baseline
            before_arm = _clock(page)

            cdp = context.new_cdp_session(page)
            page.locator("#ta-gesture-record").click()
            assert page.locator("#ta-gesture-record").inner_text() != ""
            _assert_frozen(page, before_arm, 350)

            # Touch exactly the current slider thumb and hold: neither the range
            # value nor the playhead should jump/start until an actual drag.
            slider = page.locator("#slider-x")
            slider.scroll_into_view_if_needed()
            start_value = float(slider.input_value())
            start = _slider_point(page, "#slider-x")
            _touch(cdp, "touchStart", start["x"], start["y"])
            _assert_frozen(page, before_arm, 250)
            assert abs(float(slider.input_value()) - start_value) <= 0.15

            moved_value = min(start["max"] - 5, start_value + 35)
            moved = _slider_point(page, "#slider-x", moved_value)
            _touch(cdp, "touchMove", moved["x"], moved["y"])
            page.wait_for_function("Number(document.querySelector('#time').value) > 0.3", timeout=2500)
            page.wait_for_timeout(280)
            moving_time = _clock(page)
            assert moving_time > before_arm + 0.1, (before_arm, moving_time)
            assert float(slider.input_value()) > start_value + 10
            _touch(cdp, "touchEnd")
            paused_after_slider = _clock(page)
            _assert_frozen(page, paused_after_slider)

            # A fresh touch resumes at the paused point, rather than resetting
            # the recording clock to its initial position.
            start_again = _slider_point(page, "#slider-x")
            _touch(cdp, "touchStart", start_again["x"], start_again["y"])
            _assert_frozen(page, paused_after_slider, 180)
            resume_value = max(start_again["min"] + 5, float(slider.input_value()) - 30)
            resume_point = _slider_point(page, "#slider-x", resume_value)
            _touch(cdp, "touchMove", resume_point["x"], resume_point["y"])
            page.wait_for_timeout(300)
            resumed_time = _clock(page)
            assert resumed_time > paused_after_slider + 0.1, (paused_after_slider, resumed_time)
            _touch(cdp, "touchEnd")
            paused_after_resume = _clock(page)
            _assert_frozen(page, paused_after_resume)

            # Also exercise direct stage dragging: the selected SVG object must
            # be recordable by a touch pointer, not just by property sliders.
            shape = page.locator("#actor")
            shape.scroll_into_view_if_needed()
            box = shape.bounding_box()
            assert box is not None
            original_transform = page.evaluate("selected.outer.getAttribute('transform')")
            # The pivot handle overlays the centre of the shape.
            sx, sy = box["x"] + box["width"] * 0.2, box["y"] + box["height"] * 0.2
            _touch(cdp, "touchStart", sx, sy)
            _assert_frozen(page, paused_after_resume, 180)
            _touch(cdp, "touchMove", sx + 30, sy + 14)
            page.wait_for_timeout(300)
            dragged_time = _clock(page)
            assert dragged_time > paused_after_resume + 0.1, (paused_after_resume, dragged_time)
            moved_transform = page.evaluate("selected.outer.getAttribute('transform')")
            assert moved_transform != original_transform, (original_transform, moved_transform)
            _touch(cdp, "touchEnd")
            paused_after_stage = _clock(page)
            _assert_frozen(page, paused_after_stage)

            # Let the active recording reach its configured duration. It should
            # stop itself at the end, close its history transaction, and undo
            # every sample/gesture back to the original track.
            slider.scroll_into_view_if_needed()
            end_start = _slider_point(page, '#slider-x')
            end_move = _slider_point(page, '#slider-x', min(end_start['max'] - 5, end_start['value'] + 25))
            _touch(cdp, 'touchStart', end_start['x'], end_start['y'])
            _touch(cdp, 'touchMove', end_move['x'], end_move['y'])
            page.wait_for_function(
                "Number(document.querySelector('#time').value) >= Number(document.querySelector('#duration').value) - 0.001",
                timeout=5_000,
            )
            page.wait_for_function("document.querySelector('#ta-gesture-record').textContent.trim() === 'Gravar'")
            _touch(cdp, 'touchEnd')
            _assert_close(_clock(page), 3.0, 0.001)
            page.locator("#ta-undo").click()
            page.evaluate("choose({target:svg.querySelector('#actor'),stopPropagation(){}})")
            undone = page.evaluate("selected.frames.map(f => ({...f}))")
            assert undone == baseline, {"expected baseline": baseline, "after undo": undone}
            assert not page_errors, page_errors
        finally:
            browser.close()


if __name__ == "__main__":
    test_touch_arms_pauses_resumes_records_stage_undo_and_auto_stops()
    print("PASS: gravação por touch, pausa/retomada, palco, undo e fim automático")
