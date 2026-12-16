from pathlib import Path
import os
import shutil

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
URL = Path(os.environ.get("TRACEANIMATOR_FILE", ROOT / "index.html")).resolve().as_uri()
SVG = b'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 100 100"><rect id="shape" x="10" y="10" width="30" height="30"/></svg>'
PROPS = ["x", "y", "rotation", "scale", "opacity"]


def test_selected_property_opens_mupi_contextually_without_mutation():
    executable = shutil.which("chromium") or shutil.which("chromium-browser")
    assert executable, "Chromium is required for the contextual MUPI check"

    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(executable_path=executable, args=["--no-sandbox"])
        try:
            context = browser.new_context(
                viewport={"width": 390, "height": 844}, is_mobile=True, has_touch=True
            )
            page = context.new_page()
            errors = []
            page.on("pageerror", lambda error: errors.append(str(error)))
            page.goto(URL)
            page.locator("#file").set_input_files(
                {"name": "shape.svg", "mimeType": "image/svg+xml", "buffer": SVG}
            )
            page.wait_for_function("svg !== null")
            page.evaluate("choose({target:svg.querySelector('#shape'),stopPropagation(){}})")

            for prop in PROPS:
                card = page.locator(f"#slider-{prop}").locator(
                    "xpath=ancestor::section[contains(@class,'property-control')]"
                )
                shortcut = card.locator(".property-context")
                page.locator(f"[data-select-property='{prop}']").click()
                assert shortcut.is_visible(), prop
                assert shortcut.locator(".property-mupi-open").is_visible()
                assert shortcut.locator(".property-mupi-open").evaluate(
                    "el => getComputedStyle(el).minHeight"
                ) == "40px"
                for other in PROPS:
                    if other != prop:
                        other_shortcut = page.locator(f"#slider-{other}").locator(
                            "xpath=../preceding-sibling::div[contains(@class,'property-context')]"
                        )
                        assert other_shortcut.is_hidden(), (prop, other)

                before = page.evaluate("JSON.stringify(selected.frames)")
                shortcut.locator(".property-mupi-open").click()
                assert page.locator("#mupi-panel").is_visible()
                assert page.locator("#mupi-enter").is_enabled()
                assert page.locator("#mupi-editor").is_hidden()
                assert page.locator(f"[data-mupi-prop='{prop}']").get_attribute("aria-pressed") == "true"
                assert page.locator("#mupi-selection").inner_text() == "shape"
                assert page.evaluate("JSON.stringify(selected.frames)") == before
                assert page.locator(f"#slider-{prop}").is_disabled(), "regular slider selection should clear on MUPI entry"

                page.locator("#mupi-enter").click()
                assert page.locator("#mupi-delta-range").is_enabled()
                page.locator("#mupi-delta-range").evaluate(
                    "el => {el.value='5'; el.dispatchEvent(new Event('input',{bubbles:true}));}"
                )
                assert page.evaluate("JSON.stringify(selected.frames)") == before, "preview must remain non-destructive"
                page.locator("#mupi-cancel").click()
                assert page.evaluate("JSON.stringify(selected.frames)") == before
                assert page.locator("#mupi-editor").is_hidden()
                page.locator("#view-properties").click()
                assert page.locator(f"#slider-{prop}").is_visible()
                assert page.locator(f"#slider-{prop}").is_disabled()

            page.locator("[data-select-property='x']").click()
            page.evaluate("choose({target:svg.querySelector('#shape'),stopPropagation(){}})")
            assert page.locator(".property-context:visible").count() == 0, "object reselection clears explicit property"
            assert not errors, errors
            context.close()
        finally:
            browser.close()
