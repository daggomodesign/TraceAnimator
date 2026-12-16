"""Responsive MUPI space and touch interactions against the source index.html."""
from pathlib import Path
import os
import shutil

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
FILE = Path(os.environ.get("TRACEANIMATOR_FILE", ROOT / "index.html")).resolve().as_uri()
SVG = b'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 100 100"><rect id="shape" x="10" y="10" width="30" height="30"/></svg>'
VIEWPORTS = [(320, 568), (360, 800), (390, 844), (1024, 768)]


def test_mupi_mobile_space_scroll_preview_and_apply():
    executable = shutil.which("chromium") or shutil.which("chromium-browser")
    assert executable, "Chromium is required for the responsive MUPI check"

    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(executable_path=executable, args=["--no-sandbox"])
        try:
            for width, height in VIEWPORTS:
                context = browser.new_context(
                    viewport={"width": width, "height": height},
                    is_mobile=width < 700,
                    has_touch=width < 700,
                )
                page = context.new_page()
                page.set_default_timeout(5000)
                errors = []
                page.on("pageerror", lambda error: errors.append(str(error)))
                page.goto(FILE)
                page.locator("#file").set_input_files(
                    {"name": "shape.svg", "mimeType": "image/svg+xml", "buffer": SVG}
                )
                page.wait_for_function("svg !== null")
                page.evaluate("choose({target:svg.querySelector('#shape'),stopPropagation(){}})")

                stage_height = page.locator("#stage").evaluate("el => el.getBoundingClientRect().height")
                assert stage_height >= 50, (width, "stage clipped", stage_height)
                page.locator("#view-mupi").click()
                panel = page.locator("#mupi-panel")
                assert panel.is_visible()

                if width < 700:
                    layout = page.evaluate("""() => {
                      const aside = document.querySelector('aside.panel').getBoundingClientRect();
                      const panel = document.querySelector('#mupi-panel');
                      return {asideHeight: aside.height, client: panel.clientHeight,
                              scroll: panel.scrollHeight, overflowY: getComputedStyle(panel).overflowY};
                    }""")
                    assert layout["asideHeight"] >= (170 if width == 320 else 220), (width, layout)
                    assert layout["client"] > 0 and layout["scroll"] > layout["client"], (width, layout)
                    assert layout["overflowY"] == "auto", (width, layout)

                prop = page.locator('[data-mupi-prop="x"]')
                assert prop.evaluate("el => el.getBoundingClientRect().height") >= (44 if width < 700 else 42)
                prop.click()
                enter = page.locator("#mupi-enter")
                assert enter.evaluate("el => el.getBoundingClientRect().height") >= 42
                enter.click()

                # Scroll the constrained MUPI panel to its editor, then exercise
                # the slider's input path without relying on tiny viewport taps.
                slider = page.locator("#mupi-delta-range")
                slider.scroll_into_view_if_needed()
                assert slider.is_visible()
                assert slider.evaluate("""el => {
                  const r=el.getBoundingClientRect(), p=document.querySelector('#mupi-panel').getBoundingClientRect();
                  const x=r.left+r.width/2, y=r.top+r.height/2, hit=document.elementFromPoint(x,y);
                  return r.top>=p.top && r.bottom<=p.bottom && (hit===el || el.contains(hit));
                }""")
                assert slider.evaluate("el => el.getBoundingClientRect().height") >= 42
                slider.evaluate("el => {el.value='25'; el.dispatchEvent(new Event('input',{bubbles:true}));}")
                assert page.locator("#mupi-apply").is_enabled()
                assert page.evaluate("selected.frames[0].x") == 0
                preview = page.locator("#mupi-preview-note")
                preview.scroll_into_view_if_needed()
                assert preview.is_visible() and "25" in preview.inner_text()
                assert "25" in page.locator("#mupi-proposed").inner_text()

                # Cancel proves preview is non-destructive; then apply the same
                # delta and confirm the committed source model changes.
                page.locator("#mupi-cancel").scroll_into_view_if_needed()
                page.locator("#mupi-cancel").click()
                assert page.evaluate("selected.frames[0].x") == 0
                page.locator("#mupi-enter").click()
                slider = page.locator("#mupi-delta-range")
                slider.scroll_into_view_if_needed()
                slider.evaluate("el => {el.value='25'; el.dispatchEvent(new Event('input',{bubbles:true}));}")
                page.locator("#mupi-apply").scroll_into_view_if_needed()
                page.locator("#mupi-apply").click()
                assert page.evaluate("selected.frames[0].x") == 25, width

                page.locator("#view-properties").click()
                assert page.locator("#mupi-panel").is_hidden()
                assert page.locator("#slider-x").is_visible()
                assert not errors, (width, errors)
                context.close()
        finally:
            browser.close()
