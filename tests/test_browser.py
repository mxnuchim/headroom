"""The main journeys in a real browser: introduction, navigation, filters, charts, planner, upload, phone."""

import os
import re
import socket
import threading
import time

import pytest

pytest.importorskip("playwright", reason="install the ui group to run browser tests")
import uvicorn
from playwright.sync_api import Error, expect, sync_playwright

from headroom.api import app

pytestmark = pytest.mark.browser
SCREENS = ("/", "/app", "/app/fleet", "/app/units/40", "/app/planner", "/app/check", "/app/evidence")


@pytest.fixture(scope="module")
def site():
    """A service started for the tests, or the one at HEADROOM_URL (the live demo, for example)."""
    if running := os.environ.get("HEADROOM_URL"):
        yield running
        return
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        port = s.getsockname()[1]
    server = uvicorn.Server(uvicorn.Config(app, port=port, log_level="warning"))
    thread = threading.Thread(target=server.run, daemon=True)
    thread.start()
    until = time.time() + 180
    while not server.started and time.time() < until:
        time.sleep(0.1)
    assert server.started
    yield f"http://127.0.0.1:{port}"
    server.should_exit = True
    thread.join(10)


@pytest.fixture(scope="module")
def browser():
    with sync_playwright() as p:
        try:
            b = p.chromium.launch(executable_path=os.environ.get("HEADROOM_CHROME"))
        except Error:
            pytest.skip("no browser: run `playwright install chromium` or set HEADROOM_CHROME")
        yield b
        b.close()


@pytest.fixture
def visit(site, browser):
    """Open a page; the test fails if the browser reports any error or warning."""
    opened, problems = [], []

    def go(path, width=1366, height=820, **options):
        context = browser.new_context(
            viewport={"width": width, "height": height}, base_url=site, accept_downloads=True, **options
        )
        page = context.new_page()
        page.set_default_timeout(20_000)
        page.on("console", lambda m: problems.append(m.text) if m.type in ("error", "warning") else None)
        page.on("pageerror", lambda e: problems.append(str(e)))
        page.goto(path)
        opened.append(context)
        return page

    yield go
    for context in opened:
        context.close()
    assert not problems, problems


def test_introduction_leads_into_the_app(visit):
    page = visit("/")
    expect(page.get_by_role("heading", level=1)).to_contain_text("before the next shutdown")
    expect(page.locator("#hero-chart .u")).to_have_count(100)
    expect(page.locator("#flsum")).to_contain_text("34 units reach below it")
    page.get_by_role("button", name="Best guess").click()
    expect(page.locator("#verdict")).to_contain_text("could have come too late")
    page.get_by_role("link", name="Explore the demo fleet").first.click()
    expect(page.get_by_role("heading", level=1)).to_have_text("Fleet overview")


def test_navigation_and_back(visit):
    page = visit("/app")
    menu, title = page.get_by_role("navigation", name="Main"), page.get_by_role("heading", level=1)
    for link, heading in (("Fleet", "Fleet"), ("Planner", "Shutdown planner"),
                          ("Check a unit", "Check a unit"), ("Evidence", "How far to trust it")):  # fmt: skip
        menu.get_by_role("link", name=link).click()
        expect(title).to_have_text(heading)
        expect(menu.get_by_role("link", name=link)).to_have_attribute("aria-current", "page")
    page.go_back()
    expect(title).to_have_text("Check a unit")


def test_overview_numbers_agree_and_open_the_list(visit):
    page = visit("/app")
    numbers = page.locator(".kpi .n")
    expect(numbers).to_have_text(["34", "19", "47", "6"])
    assert sum(int(t) for t in page.locator(".due b").all_inner_texts()) == 100
    page.get_by_role("button", name="Plan ahead").click()
    expect(page.locator(".u.dim")).to_have_count(81)
    page.locator("a.kpi.book").click()
    expect(page).to_have_url(re.compile(r"/app/fleet\?status=book$"))
    expect(page.locator(".pager .note")).to_have_text("Showing 1 to 20 of 34 units")


def test_chart_reads_out_by_mouse_and_keyboard(visit):
    page = visit("/app")
    chart = page.locator(".headroom")
    expect(chart.locator(".u")).to_have_count(100)
    chart.hover(position={"x": 48, "y": 200})
    expect(page.locator("#tip")).to_contain_text("Unit 34: Book now")
    page.mouse.move(0, 0)
    chart.focus()
    page.keyboard.press("ArrowRight")
    expect(page.locator("#tip")).to_contain_text("Unit 34")
    page.keyboard.press("Enter")
    expect(page.get_by_role("heading", level=1)).to_have_text("Unit 34")


def test_fleet_filter_search_sort_pages_and_download(visit):
    page = visit("/app/fleet")
    rows, note = page.locator("tbody tr"), page.locator(".pager .note")
    expect(rows).to_have_count(20)
    page.get_by_role("button", name="Next").click()
    expect(note).to_have_text("Showing 21 to 40 of 100 units")
    page.get_by_role("button", name=re.compile("^Keep running")).click()
    expect(note).to_have_text("Showing 1 to 20 of 47 units")
    page.get_by_role("button", name=re.compile("^All")).click()
    page.get_by_role("button", name="Cycles left").click()
    page.get_by_role("button", name="Cycles left").click()
    expect(page.locator("th[aria-sort]")).to_have_attribute("aria-sort", "descending")
    expect(rows.first.locator(".c-left")).to_have_text("125 or more")
    page.get_by_label("Search units").fill("unit 40")
    expect(rows).to_have_count(1)
    with page.expect_download() as got:
        page.get_by_role("button", name="Download this list").click()
    assert got.value.path().read_text().splitlines()[1].startswith("40,Book now,37,27,47")
    page.get_by_label("Search units").fill("zzz")
    expect(page.get_by_role("heading", name="No units match")).to_be_visible()
    page.get_by_role("button", name="Clear filters").click()
    expect(rows).to_have_count(20)


def test_unit_page_controls(visit):
    page = visit("/app/units/40")
    expect(page.locator(".answer")).to_contain_text("Likely range: 27 to 47 cycles")
    expect(page.locator(".trends .line:not(.raw)")).to_have_count(4)
    expect(page.locator(".chart").first).to_contain_text("Cycle 1")
    page.get_by_role("button", name="Last 30").click()
    expect(page.locator(".chart").first).to_contain_text("Cycle 104")
    page.get_by_label("Show likely range").uncheck()
    expect(page.locator(".area")).to_have_count(0)
    page.get_by_text("Show the estimates as a table").click()
    expect(page.locator("details tbody tr")).to_have_count(133)


def test_go_to_unit_and_unknown_addresses(visit):
    page = visit("/app")
    box = page.get_by_label("Go to a unit by number")
    box.fill("999")
    box.press("Enter")
    expect(page.locator("#toast")).to_contain_text("units 1 to 100")
    box.fill("7")
    box.press("Enter")
    expect(page.get_by_role("heading", level=1)).to_have_text("Unit 7")
    page.goto("/app/units/500")
    expect(page.get_by_role("heading", name="There is no unit 500")).to_be_visible()
    page.goto("/app/nothing")
    expect(page.get_by_role("heading", name="Page not found")).to_be_visible()


def test_planner_moves_the_line_and_keeps_its_address(visit):
    page = visit("/app/planner")
    result, book = page.locator(".result"), page.locator(".trio .n").first
    expect(result).to_contain_text("up to 34 cycles to arrange. 34 units")
    page.get_by_role("button", name="Long-lead parts").click()
    expect(result).to_contain_text("up to 59 cycles")
    expect(book).to_have_text("51")
    expect(page).to_have_url(re.compile(r"notice=45&gap=14"))
    page.reload()
    expect(result).to_contain_text("51 units")
    page.get_by_label("Notice a job needs").press("ArrowRight")
    expect(result).to_contain_text("up to 60 cycles")
    page.get_by_role("button", name="Reset to standard").click()
    expect(book).to_have_text("34")
    expect(page.get_by_text("nothing changes")).to_be_visible()


def test_check_a_unit_with_good_and_bad_files(visit):
    page = visit("/app/check")
    page.get_by_role("button", name="Check this example").click()
    expect(page.locator(".answer")).to_contain_text("Likely range: 27 to 47 cycles")
    bad = {"name": "bad.csv", "mimeType": "text/csv", "buffer": b"cycle,s2\n1,2\n"}
    page.locator("#file").set_input_files(bad)
    expect(page.get_by_role("alert")).to_contain_text("Missing: s3")
    expect(page.locator(".answer")).to_have_count(0)


def test_evidence_controls(visit):
    page = visit("/app/evidence")
    expect(page.locator(".truth .p")).to_have_count(100)
    page.get_by_role("button", name="Only the 4 outside their range").click()
    expect(page.locator(".truth .p.dim")).to_have_count(96)
    page.get_by_role("button", name="3 jobs").click()
    expect(page.locator(".result")).to_contain_text("costs 3 planned jobs")


def test_colours_and_menu_are_remembered(visit):
    page = visit("/app", color_scheme="light")
    page.get_by_role("button", name="Switch to dark colours").click()
    page.get_by_role("button", name="Collapse menu").click()
    page.reload()
    expect(page.locator("html")).to_have_attribute("data-theme", "dark")
    expect(page.locator(".shell.shut")).to_be_visible()


def test_status_changes_open(visit):
    page = visit("/app")
    page.get_by_role("button", name="Recent status changes: 9 in the latest cycle").click()
    page.locator("#changes a").first.click()
    expect(page.get_by_role("heading", level=1)).to_contain_text("Unit")
    expect(page.locator("#changes")).to_be_hidden()


def test_a_failed_request_offers_another_try(site, browser):
    context = browser.new_context(base_url=site)
    page = context.new_page()
    page.route("**/api/fleet", lambda r: r.abort())
    page.goto("/app")
    expect(page.get_by_role("heading", name="This page could not load")).to_be_visible()
    page.unroute("**/api/fleet")
    page.get_by_role("button", name="Try again").click()
    expect(page.get_by_role("heading", level=1)).to_have_text("Fleet overview")
    context.close()


@pytest.mark.parametrize("width", [360, 768, 1024, 1440])
def test_nothing_runs_off_the_side(visit, width):
    page = visit("/", width=width, reduced_motion="reduce")
    for path in SCREENS:
        page.goto(path)
        expect(page.locator(".u, .panel").first).to_be_visible()
        wide = page.evaluate("document.documentElement.scrollWidth - document.documentElement.clientWidth")
        assert wide <= 0, (path, width, wide)
        small = page.evaluate(
            "[...document.querySelectorAll('button, .btn, nav a, select, input:not([type=checkbox], [type=file])')]"
            ".filter(n => n.checkVisibility() && n.getBoundingClientRect().height < 40)"
            ".map(n => n.textContent || n.id)"
        )
        if path != "/":
            assert not [t for t in small if t not in ("Overview", "Fleet")], (path, small)


def test_first_tap_names_a_unit_and_second_opens_it(visit):
    page = visit("/app", width=390, height=844, has_touch=True)
    chart = page.locator(".headroom")
    chart.scroll_into_view_if_needed()
    chart.tap(position={"x": 46, "y": 200})
    expect(page.locator("#tip")).to_contain_text("Tap again to open")
    chart.tap(position={"x": 46, "y": 200})
    expect(page.get_by_role("heading", level=1)).to_have_text("Unit 34")
