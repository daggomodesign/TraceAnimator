"""Playwright regression tests for the polished mobile workspace layout."""
from pathlib import Path
import shutil

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
URL = (ROOT / "index.html").as_uri()
VIEWPORTS = [(320, 568), (360, 720), (390, 844)]


def rects_overlap(a, b):
    return not (a["x"] + a["width"] <= b["x"] or b["x"] + b["width"] <= a["x"]
                or a["y"] + a["height"] <= b["y"] or b["y"] + b["height"] <= a["y"])


def test_mobile_workspace_controls_and_state_layouts(tmp_path):
    browser_path = shutil.which("chromium") or shutil.which("chromium-browser")
    assert browser_path, "Chromium não está instalado"
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(executable_path=browser_path, args=["--no-sandbox"])
        for width, height in VIEWPORTS:
            page = browser.new_page(viewport={"width": width, "height": height}, is_mobile=True, has_touch=True)
            errors = []
            page.on("pageerror", lambda error: errors.append(str(error)))
            page.goto(URL)
            page.set_default_timeout(7000)
            stage = page.locator("#stage")
            baseline_stage = stage.bounding_box()
            assert baseline_stage["height"] >= (100 if height == 568 else 160), (width, height, baseline_stage)
            timeline_box = page.locator(".timeline").bounding_box()
            transport_box = page.locator(".ta-transport-bar").bounding_box()
            assert stage.evaluate("e => e.nextElementSibling === document.querySelector('.timeline')")
            assert timeline_box["height"] >= (240 if height == 568 else 320), (width, height, timeline_box)
            assert timeline_box["y"] + timeline_box["height"] <= transport_box["y"] + 1
            assert page.evaluate("[document.documentElement.scrollWidth,document.documentElement.scrollHeight]") == [width, height]

            # The seven primary toolbar actions fit on one line and remain hittable.
            toolbar = page.locator("main>section>.top")
            assert toolbar.evaluate("e => getComputedStyle(e).display") == "grid"
            for selector in ["#objects-open", "#ta-properties-toggle", "#save-project", "#example", "#export"]:
                box = page.locator(selector).bounding_box()
                assert box and box["width"] >= 36 and box["height"] >= 36, (selector, box)
                assert box["x"] >= 0 and box["x"] + box["width"] <= width + 1, (selector, box)
            for label in page.locator("main>section>.top > label").all():
                box = label.bounding_box()
                assert label.is_visible() and box["height"] >= 36
                assert box["x"] + box["width"] <= width + 1, box

            # Expansion shares the header row without overlapping duration or title.
            title = page.locator(".timehead>strong").bounding_box()
            duration = page.locator(".timehead>label").bounding_box()
            dock = page.locator("#ta-dock-tabs").bounding_box()
            toggle = page.locator("#ta-timeline-toggle").bounding_box()
            assert not rects_overlap(title, duration), (width, title, duration)
            assert not rects_overlap(duration, dock), (width, duration, dock)
            assert abs((duration['y'] + duration['height'] / 2) - (dock['y'] + dock['height'] / 2)) <= 1, (width, duration, dock)
            assert toggle['width'] >= 42 and toggle['height'] >= 42, toggle
            assert page.locator("#ta-timeline-toggle").get_attribute("aria-label") == "Expandir linha do tempo"
            assert page.locator("#play").get_attribute("aria-label") == "Reproduzir animação"

            # Expanded view keeps the stage usable while revealing more track rows.
            page.locator("#ta-timeline-toggle").click()
            assert page.locator("body").evaluate("e => e.classList.contains('ta-timeline-expanded')")
            assert page.locator("#ta-timeline-toggle").get_attribute("aria-expanded") == "true"
            assert stage.bounding_box()["height"] >= 80
            expanded_tracks = page.locator(".ta-track-rows").bounding_box()
            assert expanded_tracks["height"] > 60
            page.screenshot(path=tmp_path / f"{width}x{height}-expanded.png")
            page.locator("#ta-timeline-toggle").click()

            # Record-stop remains visible and unobscured; the inspector has its own stop.
            page.locator(".ta-track-name").first.click()
            page.locator("#ta-gesture-record").click()
            assert page.locator("#ta-gesture-record").get_attribute("aria-pressed") == "true"
            stop = page.locator("#ta-stop-record")
            assert stop.is_visible() and stop.get_attribute("aria-label") == "Parar gravação"
            stop_box = stop.bounding_box()
            toggle_box = page.locator("#ta-timeline-toggle").bounding_box()
            assert stop_box["width"] >= 44 and stop_box["height"] >= 40
            assert not rects_overlap(stop_box, toggle_box), (width, stop_box, toggle_box)
            recording_duration = page.locator(".timehead>label").bounding_box()
            recording_dock = page.locator("#ta-dock-tabs").bounding_box()
            assert not rects_overlap(recording_duration, recording_dock), (width, recording_duration, recording_dock)
            assert abs((recording_duration['y'] + recording_duration['height'] / 2) - (recording_dock['y'] + recording_dock['height'] / 2)) <= 1
            page.screenshot(path=tmp_path / f"{width}x{height}-recording.png")
            page.locator("#ta-properties-toggle").click()
            property_stop = page.locator("#ta-properties-stop")
            assert property_stop.is_visible()
            assert property_stop.bounding_box()["height"] >= 36
            property_stop.click()
            assert page.locator("#ta-gesture-record").get_attribute("aria-pressed") == "false"
            assert page.locator("#ta-stop-record").is_hidden()
            assert not errors, errors
            page.screenshot(path=tmp_path / f"{width}x{height}-properties.png")
            page.close()
        browser.close()
