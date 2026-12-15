"""End-to-end browser tests for the static model app in web/ (Playwright, local Chrome)."""

from __future__ import annotations

import functools
import http.server
import json
import threading
from collections.abc import Iterator
from pathlib import Path

import pytest

playwright = pytest.importorskip("playwright.sync_api")

ROOT = Path(__file__).resolve().parents[1]
WEB = ROOT / "web"
GOLDEN = json.loads((ROOT / "tests" / "fixtures" / "golden.json").read_text())
FY26, FY27 = 10, 11
pytestmark = pytest.mark.e2e


def eps(case: str, col: int) -> str:
    return f"${GOLDEN[case]['pnl']['eps'][col]:.2f}"


class QuietHandler(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *args: object) -> None:  # keep test output clean
        pass


@pytest.fixture(scope="module")
def base_url() -> Iterator[str]:
    handler = functools.partial(QuietHandler, directory=str(WEB))
    server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), handler)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    yield f"http://127.0.0.1:{server.server_address[1]}/"
    server.shutdown()


@pytest.fixture(scope="module")
def browser() -> Iterator[object]:
    with playwright.sync_playwright() as p:
        b = p.chromium.launch(channel="chrome")
        yield b
        b.close()


@pytest.fixture
def page(browser, base_url):  # noqa: ANN001, ANN201
    ctx = browser.new_context(viewport={"width": 1366, "height": 900}, bypass_csp=True,
                              accept_downloads=True)
    pg = ctx.new_page()
    errors: list[str] = []
    pg.on("pageerror", lambda e: errors.append(str(e)))
    pg.on("console", lambda m: errors.append(m.text) if m.type == "error" else None)
    pg.goto(base_url)
    pg.wait_for_selector("#tab-overview .kpi")
    yield pg
    ctx.close()
    assert errors == [], errors


def kpi(pg, label: str) -> str:  # noqa: ANN001
    card = pg.locator("section.panel:not([hidden]) .kpi", has=pg.locator(".l", has_text=label))
    return card.locator(".v").first.inner_text()


def go_model(pg) -> None:  # noqa: ANN001
    pg.click(".tabs button[data-tab='model']")
    pg.wait_for_selector("#in-nim")


def test_landing_page_shows_base_case_results(page) -> None:  # noqa: ANN001
    assert kpi(page, "FY2026E diluted EPS") == eps("s1b1", FY26) == "$9.42"
    assert kpi(page, "FY2027E diluted EPS") == eps("s1b1", FY27)
    assert kpi(page, "Tie-out checks") == "30 / 30"
    assert page.locator("#tab-overview svg rect").count() > 20
    assert page.locator("#status").is_hidden()
    rows = page.locator("#tab-overview tbody tr", has_text="Bear")
    assert eps("s3b1", FY27) in rows.first.inner_text()


@pytest.mark.parametrize("scenario,case", [(1, "s2b1"), (2, "s3b1"), (0, "s1b1")])
def test_scenario_switch_updates_eps(page, scenario: int, case: str) -> None:  # noqa: ANN001
    page.click(f"#seg-scenario button[data-s='{scenario}']")
    assert kpi(page, "FY2027E diluted EPS") == eps(case, FY27)
    button = page.locator(f"#seg-scenario button[data-s='{scenario}']")
    assert button.get_attribute("aria-pressed") == "true"


@pytest.mark.parametrize("tab", ["model", "peers", "checks", "about"])
def test_every_page_renders(page, tab: str) -> None:  # noqa: ANN001
    page.click(f".tabs button[data-tab='{tab}']")
    page.wait_for_function(f"location.hash === '#{tab}'")
    panel = page.locator(f"#tab-{tab}")
    assert panel.is_visible()
    assert panel.locator("table tbody tr").count() >= 5
    assert page.locator("#controls").is_visible() == (tab in {"model", "peers"})


def test_editing_a_driver_updates_outputs_live(page) -> None:  # noqa: ANN001
    go_model(page)
    before = kpi(page, "FY27E EPS")
    page.fill("#in-nim", "1.60")
    after = kpi(page, "FY27E EPS")
    assert float(after.strip("$")) > float(before.strip("$"))
    assert page.locator("#custom-count").inner_text() == "1 driver edited"
    assert "changed" in page.locator(".driver", has=page.locator("#in-nim")).get_attribute("class")
    assert page.locator("#model-scn").inner_text() == "Base (edited)"
    page.click("#reset-drivers")
    assert kpi(page, "FY27E EPS") == before
    assert page.locator("#custom-state").is_hidden()


def test_invalid_driver_input_is_rejected(page) -> None:  # noqa: ANN001
    go_model(page)
    before = kpi(page, "FY26E EPS")
    page.fill("#in-tax_rate", "95")
    assert page.locator("#in-tax_rate").get_attribute("aria-invalid") == "true"
    error = page.locator(".driver .err").filter(has_text="between")
    assert "between 0 and 50" in error.inner_text()
    assert kpi(page, "FY26E EPS") == before


def test_statement_tabs_and_csv_download(page) -> None:  # noqa: ANN001
    go_model(page)
    page.click("[data-stmt='revenue']")
    assert "Asset Servicing" in page.locator("#stmt").inner_text()
    page.click("[data-stmt='expenses']")
    assert "Total noninterest expense" in page.locator("#stmt").inner_text()
    with page.expect_download() as info:
        page.click("text=Download CSV")
    lines = Path(info.value.path()).read_text().splitlines()
    assert lines[0].startswith("Line,Unit,3Q25")
    assert len(lines) == 1 + len(GOLDEN["s1b1"]["expenses"])


def test_basis_switch_changes_rate_not_fees(page) -> None:  # noqa: ANN001
    go_model(page)
    page.click("[data-stmt='revenue']")
    fees = page.locator("#stmt tr", has_text="Securities Services fees").last
    fee_row = fees.inner_text()
    page.click("#seg-basis button[data-b='2']")
    assert fees.inner_text() == fee_row
    assert kpi(page, "FY26E EPS") == eps("s1b2", FY26)


def test_peer_rows_follow_the_scenario(page) -> None:  # noqa: ANN001
    page.click(".tabs button[data-tab='peers']")
    live = page.locator("#tab-peers tr.live").last
    base_rate = live.locator("td").nth(3).inner_text()
    page.click("#seg-scenario button[data-s='2']")  # Bear cuts the Asset Servicing rate 3%
    bear_rate = page.locator("#tab-peers tr.live").last.locator("td").nth(3).inner_text()
    assert float(bear_rate) == pytest.approx(float(base_rate) * 0.97, abs=0.006)
    published = page.locator("#tab-peers tbody tr:not(.live)").nth(2).locator("td").nth(3)
    assert published.inner_text() == f"{GOLDEN['s3b1']['peers'][2]:.2f}"


def test_checks_page_lists_30_passes(page) -> None:  # noqa: ANN001
    page.click(".tabs button[data-tab='checks']")
    assert page.locator("#tab-checks .banner .big").inner_text() == "ALL PASS"
    assert page.locator("#tab-checks tbody tr").count() == 30
    assert page.locator("#tab-checks .badge.ok").count() == 30


def test_back_button_returns_to_previous_page(page) -> None:  # noqa: ANN001
    page.click(".tabs button[data-tab='peers']")
    page.click(".tabs button[data-tab='about']")
    page.go_back()
    page.wait_for_function("location.hash === '#peers'")
    assert page.locator("#tab-peers").is_visible()


def test_error_state_offers_retry(browser, base_url) -> None:  # noqa: ANN001
    ctx = browser.new_context(bypass_csp=True)
    pg = ctx.new_page()
    pg.route("**/data/model.json", lambda r: r.fulfill(status=404, body="missing"))
    pg.goto(base_url)
    pg.wait_for_selector("#status.error")
    assert pg.locator("#status button", has_text="Retry").is_visible()
    assert pg.locator("#controls").is_hidden()
    ctx.close()


def test_mobile_layout_has_no_horizontal_overflow(browser, base_url) -> None:  # noqa: ANN001
    ctx = browser.new_context(viewport={"width": 375, "height": 812}, is_mobile=True,
                              bypass_csp=True)
    pg = ctx.new_page()
    for tab in ["overview", "model", "peers", "checks", "about"]:
        pg.goto(f"{base_url}#{tab}")
        pg.wait_for_selector(f"#tab-{tab}:not([hidden]) .card, #tab-{tab}:not([hidden]) .hero")
        overflow = pg.evaluate("document.documentElement.scrollWidth - window.innerWidth")
        assert overflow <= 1, (tab, overflow)
    ctx.close()
