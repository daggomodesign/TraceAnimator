"""Integration tests for the touch-only pivot magnifier (run with pytest).

Set TRACEANIMATOR_FILE to a built offline HTML file to exercise that bundle;
otherwise the modular index.html is loaded. Touches use Chromium CDP so the
application receives trusted PointerEvents with pointerType="touch".
"""
from pathlib import Path
import json
import os
import shutil
import xml.etree.ElementTree as ET

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
URL = Path(os.environ.get("TRACEANIMATOR_FILE", ROOT / "index.html")).resolve().as_uri()
MAGNIFIER = "#ta-pivot-magnifier"
SVG = b'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 240 160">
  <g id="container" transform="translate(10 20)">
    <g id="animated-group" transform="translate(4 5)">
      <rect id="shape" x="8" y="7" width="94" height="66" fill="#7040c0"/>
      <circle cx="60" cy="40" r="12" fill="#f5c842"/>
    </g>
  </g>
</svg>'''


def _touch(cdp, kind, x=None, y=None):
    points = [] if kind in ("touchEnd", "touchCancel") else [
        {"x": x, "y": y, "id": 1, "radiusX": 3, "radiusY": 3, "force": 1}
    ]
    cdp.send("Input.dispatchTouchEvent", {"type": kind, "touchPoints": points})


def _pivot(page):
    return page.evaluate("() => TraceAnimatorPivot.get(selected)")


def _handle_center(page):
    box = page.locator("[data-ta-pivot-handle]").bounding_box()
    assert box is not None, "handle do pivô deve estar visível"
    return box["x"] + box["width"] / 2, box["y"] + box["height"] / 2


def _assert_lens_away_from_finger(page, x, y):
    box = page.locator(MAGNIFIER).bounding_box()
    assert box is not None and box["width"] > 0 and box["height"] > 0, "lupa visível durante o gesto"
    viewport = page.evaluate("() => ({width: innerWidth, height: innerHeight})")
    assert box["x"] >= 0 and box["y"] >= 0
    assert box["x"] + box["width"] <= viewport["width"] + 1
    assert box["y"] + box["height"] <= viewport["height"] + 1
    # The lens must not sit underneath the contact point (with a small safety margin).
    overlaps_finger = (
        box["x"] <= x + 12 and box["x"] + box["width"] >= x - 12
        and box["y"] <= y + 12 and box["y"] + box["height"] >= y - 12
    )
    assert not overlaps_finger, ("lupa não pode ficar escondida pelo dedo", box, (x, y))
    return box


def _assert_lens_gone(page):
    page.wait_for_function(
        """selector => {
          const e = document.querySelector(selector);
          if (!e) return true;
          const s = getComputedStyle(e);
          return s.display === 'none' || s.visibility === 'hidden' ||
                 Number(s.opacity) === 0 || e.getBoundingClientRect().width === 0;
        }""",
        arg=MAGNIFIER,
        timeout=2500,
    )


def test_touch_pivot_magnifier_tracks_drag_and_stays_out_of_saved_svg():
    with sync_playwright() as p:
        executable = shutil.which("chromium") or shutil.which("chromium-browser")
        browser = p.chromium.launch(executable_path=executable, args=["--no-sandbox"])
        try:
            context = browser.new_context(
                viewport={"width": 390, "height": 844},
                is_mobile=True,
                has_touch=True,
                accept_downloads=True,
            )
            page = context.new_page()
            page.set_default_timeout(10_000)
            page_errors = []
            page.on("pageerror", lambda error: page_errors.append(str(error)))
            page.goto(URL)
            page.locator("#file").set_input_files(
                {"name": "pivot-magnifier.svg", "mimeType": "image/svg+xml", "buffer": SVG}
            )
            page.wait_for_function("document.querySelector('#status').textContent.includes('Desenho aberto')")
            page.evaluate("choose({target:svg.querySelector('#animated-group'),stopPropagation(){}})")
            page.wait_for_function("selected && document.querySelector('[data-ta-pivot-handle]')")
            baseline = _pivot(page)
            assert baseline and baseline["space"] == "immediate-parent-svg-user-units", baseline

            # Real mouse input must continue to work without showing a touch loupe.
            mx, my = _handle_center(page)
            page.mouse.move(mx, my)
            page.mouse.down()
            page.mouse.move(mx + 28, my + 13, steps=4)
            assert page.locator(MAGNIFIER).count() == 0 or not page.locator(MAGNIFIER).is_visible()
            page.mouse.up()
            assert page.locator(MAGNIFIER).count() == 0 or not page.locator(MAGNIFIER).is_visible()
            page.locator("#ta-undo").click()
            page.evaluate("choose({target:svg.querySelector('#animated-group'),stopPropagation(){}})")
            page.wait_for_function(
                """expected => {
                  const p = TraceAnimatorPivot.get(selected);
                  return Math.abs(p.x-expected.x) < 1e-6 && Math.abs(p.y-expected.y) < 1e-6;
                }""",
                arg=baseline,
            )

            cdp = context.new_cdp_session(page)
            sx, sy = _handle_center(page)
            ex, ey = sx + 42, sy + 24
            # Predict the drag delta in the handle's immediate parent SVG units.
            expected_delta = page.evaluate(
                """([x1,y1,x2,y2]) => {
                  const inverse = selected.outer.parentElement.getScreenCTM().inverse();
                  const a = svg.createSVGPoint(), b = svg.createSVGPoint();
                  a.x=x1; a.y=y1; b.x=x2; b.y=y2;
                  const p=a.matrixTransform(inverse), q=b.matrixTransform(inverse);
                  return {x:q.x-p.x, y:q.y-p.y};
                }""",
                [sx, sy, ex, ey],
            )
            _touch(cdp, "touchStart", sx, sy)
            lens = page.locator(MAGNIFIER)
            lens.wait_for(state="visible")
            _assert_lens_away_from_finger(page, sx, sy)
            preview_at_start = lens.screenshot()
            _touch(cdp, "touchMove", ex, ey)
            page.wait_for_function(
                """expected => {
                  const p = TraceAnimatorPivot.get(selected);
                  return Math.abs(p.x-expected.x) < 1.5 && Math.abs(p.y-expected.y) < 1.5;
                }""",
                arg={"x": baseline["x"] + expected_delta["x"], "y": baseline["y"] + expected_delta["y"]},
            )
            moved = _pivot(page)
            assert abs(moved["x"] - baseline["x"]) > 1
            assert abs(moved["y"] - baseline["y"]) > 1
            # The live magnified view must react to the moving touch, not merely
            # remain as a static decoration on screen.
            preview_during_move = lens.screenshot()
            assert preview_during_move != preview_at_start, "conteúdo da lupa deve atualizar durante o arrasto"
            _assert_lens_away_from_finger(page, ex, ey)
            _touch(cdp, "touchEnd")
            _assert_lens_gone(page)

            # The completed touch gesture is one undoable pivot edit.
            page.locator("#ta-undo").click()
            page.evaluate("choose({target:svg.querySelector('#animated-group'),stopPropagation(){}})")
            page.wait_for_function(
                """expected => {
                  const p = TraceAnimatorPivot.get(selected);
                  return Math.abs(p.x-expected.x) < 1e-6 && Math.abs(p.y-expected.y) < 1e-6;
                }""",
                arg=baseline,
            )

            # Cancellation also dismisses the lens, without leaving a drag active.
            sx, sy = _handle_center(page)
            _touch(cdp, "touchStart", sx, sy)
            page.locator(MAGNIFIER).wait_for(state="visible")
            _assert_lens_away_from_finger(page, sx, sy)
            _touch(cdp, "touchCancel")
            _assert_lens_gone(page)
            after_cancel = _pivot(page)
            assert abs(after_cancel["x"] - baseline["x"]) < 1e-6
            assert abs(after_cancel["y"] - baseline["y"]) < 1e-6

            # Save and export while the overlay's DOM exists; it must remain external
            # to the SVG and must not leak into either serialized file format.
            with page.expect_download() as download:
                page.locator("#save-project").click()
            project_path = "/tmp/test-pivot-magnifier.traceanimator"
            download.value.save_as(project_path)
            project = json.loads(Path(project_path).read_text(encoding="utf-8"))
            assert project["format"] == "traceanimator"
            assert len(project["tracks"]) == 1
            assert MAGNIFIER[1:] not in project["svg"]
            assert page.locator("#stage svg").evaluate("e => !e.querySelector('#ta-pivot-magnifier')")
            ET.fromstring(project["svg"])

            with page.expect_download() as download:
                page.locator("#export").click()
            export_path = "/tmp/test-pivot-magnifier.svg"
            download.value.save_as(export_path)
            exported_text = Path(export_path).read_text(encoding="utf-8")
            assert MAGNIFIER[1:] not in exported_text
            ET.parse(export_path)
            assert not page_errors, page_errors
        finally:
            browser.close()


if __name__ == "__main__":
    test_touch_pivot_magnifier_tracks_drag_and_stays_out_of_saved_svg()
    print("PASS: lupa touch do pivô, drag/CDP, undo/cancel e exportações SVG limpas")
