from pathlib import Path
import shutil

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
URL = (ROOT / "index.html").as_uri()
CSS = ROOT / "styles" / "compact-mobile.css"
PORTRAIT_VIEWPORTS = [(320, 568), (360, 640), (390, 844)]
OTHER_VIEWPORTS = [(844, 390), (640, 360), (1280, 900)]


def inject_compact_css(page):
    # The existing stylesheets are linked near the end of body; append the
    # local test stylesheet after them to model the integration link order.
    page.locator("body").evaluate(
        "(body, css) => { const style = document.createElement('style'); "
        "style.textContent = css; body.appendChild(style); }",
        CSS.read_text(encoding="utf-8"),
    )


def metrics(page):
    return page.evaluate("""() => {
      const box = (selector) => {
        const r = document.querySelector(selector).getBoundingClientRect();
        return {x:r.x, y:r.y, width:r.width, height:r.height};
      };
      return {
        stage: box('#stage'),
        document: {width:document.documentElement.scrollWidth,
                   height:document.documentElement.scrollHeight},
      };
    }""")


def test_compact_mobile_layout_and_controls():
    browser_path = shutil.which("chromium") or shutil.which("chromium-browser")
    assert browser_path, "Chromium não está instalado"
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(
            executable_path=browser_path, args=["--no-sandbox"]
        )
        measured = {}
        for width, height in PORTRAIT_VIEWPORTS:
            page = browser.new_page(
                viewport={"width": width, "height": height},
                is_mobile=True,
                has_touch=True,
            )
            page.goto(URL)
            page.evaluate("document.querySelector('link[href=\"styles/compact-mobile.css\"]')?.remove()")
            before = metrics(page)
            inject_compact_css(page)
            after = metrics(page)
            measured[(width, height)] = (before["stage"]["height"], after["stage"]["height"])

            # The compact stylesheet must not introduce page scrolling or clip
            # the stage and the basic toolbar/timeline controls.
            assert after["document"]["width"] <= width, (width, height, after)
            assert after["document"]["height"] <= height, (width, height, after)
            for selector in [
                "#stage", "#save-project", "#example",
                "#objects-open", "#export", "#ta-reset-view", "#time", "#play",
                "#add", "#remove", "#ta-undo", "#ta-redo", "#duration", "#ta-mouse-toggle",
            ]:
                box = page.locator(selector).bounding_box()
                assert box, (selector, width, height)
                assert box["x"] >= 0 and box["y"] >= 0, (selector, box)
                assert box["x"] + box["width"] <= width + 1, (selector, box)
                assert box["y"] + box["height"] <= height + 1, (selector, box)

            upload_labels = page.locator("main>section>.top > label").all()
            assert len(upload_labels) == 2
            for label in upload_labels:
                assert label.is_visible() and label.bounding_box()["height"] >= 32

            # Five large slider controls remain in an independently scrollable
            # panel; scroll each into view to check all five are reachable.
            controls = page.locator(".property-controls")
            assert controls.evaluate("e => getComputedStyle(e).overflowY") == "auto"
            assert controls.evaluate("e => e.scrollHeight > e.clientHeight")
            assert page.locator(".property-slider").count() == 5
            assert page.locator("aside h2").evaluate(
                "e => getComputedStyle(e, '::before').content"
            ).startswith('"Transformações')
            assert page.locator(".property-slider").first.evaluate(
                "e => getComputedStyle(e).touchAction"
            ) == "pan-y"

            for prop in ["x", "y", "rotation", "scale", "opacity"]:
                slider = page.locator(f"[data-slider-prop={prop}]")
                card = slider.locator("xpath=ancestor::section[contains(@class,'property-control')]")
                card.scroll_into_view_if_needed()
                slider_box = slider.bounding_box()
                panel_box = controls.bounding_box()
                assert slider_box and slider_box["height"] >= 34, (prop, slider_box)
                assert panel_box and slider_box["y"] >= panel_box["y"] - 1
                assert slider_box["y"] + slider_box["height"] <= panel_box["y"] + panel_box["height"] + 1
                toggle = card.locator(".number-toggle")
                numeric = card.locator(f"input[data-prop={prop}]")
                assert toggle.is_visible() and toggle.get_attribute("aria-controls") == numeric.get_attribute("id")
                # Controls are disabled until a drawing object is selected;
                # reveal the optional field for a layout-only check.
                numeric.evaluate("e => e.hidden = false")
                assert numeric.is_visible(), prop
                assert numeric.bounding_box()["height"] >= 25, prop
                numeric.evaluate("e => e.hidden = true")
                assert not numeric.is_visible(), prop

            # Exercise a real vertical touch scroll (not only scrollIntoView)
            # while the custom mouse/touch mode is still off.
            controls.evaluate("e => e.scrollTop = 0")
            panel_box = controls.bounding_box()
            cdp = page.context.new_cdp_session(page)
            x = panel_box["x"] + panel_box["width"] / 2
            y = panel_box["y"] + panel_box["height"] - 12
            point = {"x": x, "y": y, "id": 1, "radiusX": 2, "radiusY": 2, "force": 1}
            cdp.send("Input.dispatchTouchEvent", {"type": "touchStart", "touchPoints": [point]})
            point = {**point, "y": y - 60}
            cdp.send("Input.dispatchTouchEvent", {"type": "touchMove", "touchPoints": [point]})
            cdp.send("Input.dispatchTouchEvent", {"type": "touchEnd", "touchPoints": []})
            page.wait_for_timeout(50)
            assert controls.evaluate("e => e.scrollTop") > 0, (width, height, "touch scroll")
            cdp.detach()

            # The existing virtual mouse mode still activates independently of
            # the new scroll panel, and all five controls remain in its layout.
            page.locator("#ta-mouse-toggle").click()
            assert page.locator("#ta-mouse-toggle").get_attribute("aria-pressed") == "true"
            assert page.locator("html").evaluate("e => e.classList.contains('ta-mouse-active')")
            assert page.locator(".property-slider").count() == 5

            # Compare against the existing portrait layout: 320×568 and
            # 360×640 must gain meaningful usable stage height.
            before_h, after_h = measured[(width, height)]
            if width == 320:
                assert after_h >= before_h + 50, (before_h, after_h)
            elif width == 360:
                assert after_h >= before_h + 30, (before_h, after_h)
            else:
                assert after_h >= before_h - 1, (before_h, after_h)
            page.close()

        # Outside the portrait breakpoint the new stylesheet is inert,
        # including narrow landscape and desktop layouts.
        other_measured = {}
        for width, height in OTHER_VIEWPORTS:
            page = browser.new_page(
                viewport={"width": width, "height": height},
                is_mobile=width < 700,
                has_touch=width < 700,
            )
            page.goto(URL)
            page.evaluate("document.querySelector('link[href=\"styles/compact-mobile.css\"]')?.remove()")
            before = metrics(page)
            inject_compact_css(page)
            after = metrics(page)
            other_measured[(width, height)] = (before["stage"]["height"], after["stage"]["height"])
            assert abs(after["stage"]["height"] - before["stage"]["height"]) < 1, (
                width, height, before, after
            )
            assert after["document"] == before["document"], (width, height, before, after)
            page.close()
        browser.close()

    print("Stage height (before → after):")
    for viewport, heights in measured.items():
        print(f"  {viewport[0]}×{viewport[1]}: {heights[0]:.0f}px → {heights[1]:.0f}px")
    print("Other viewports (unchanged):")
    for viewport, heights in other_measured.items():
        print(f"  {viewport[0]}×{viewport[1]}: {heights[0]:.0f}px → {heights[1]:.0f}px")


if __name__ == "__main__":
    test_compact_mobile_layout_and_controls()
