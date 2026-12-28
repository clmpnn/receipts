"""The page, in a real browser."""

import datetime as dt
import re
from collections.abc import Iterator

import pytest
from playwright.sync_api import Browser, Page, expect, sync_playwright

import main


@pytest.fixture(scope="session")
def browser() -> Iterator[Browser]:
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch()
        yield browser
        browser.close()


@pytest.fixture
def page(browser: Browser, ledger: None, site: str) -> Iterator[Page]:
    context = browser.new_context(base_url=site)
    page = context.new_page()
    page.goto("/")
    expect(page.get_by_role("cell", name="Kopitiam")).to_have_count(2)
    yield page
    context.close()


def save(page: Page, merchant: str = "Grab", total: str = "25.00") -> None:
    page.get_by_label("Merchant").fill(merchant)
    page.get_by_label("Total in dollars").fill(total)
    page.get_by_role("button", name="Save receipt").click()


def test_a_receipt_shows_up_with_its_tax(page):
    save(page)

    expect(page.get_by_role("status")).to_have_text("Saved. $2.06 of it is GST, at 9%.")
    first = page.locator("#rows tr").first
    expect(first).to_contain_text("Grab")
    expect(first).to_contain_text("$2.06")
    expect(page.locator("#count")).to_have_text(str(len(main.SAMPLES) + 1))


def test_the_date_decides_the_rate(page):
    page.get_by_label("Date on the receipt").fill("2023-12-31")
    save(page)

    expect(page.get_by_role("status")).to_have_text("Saved. $1.85 of it is GST, at 8%.")


def test_a_name_with_code_in_it_is_shown_and_not_run(page):
    attack = "<img src=x onerror=\"document.title = 'hacked'\">"
    save(page, merchant=attack)

    expect(page.locator("#rows tr").first).to_contain_text(attack)
    expect(page.locator("#rows img")).to_have_count(0)
    expect(page).to_have_title("Singapore GST Ledger")


def test_early_in_the_morning_in_singapore_it_is_already_today(browser, ledger, site):
    """At 7:00 there, it is still 23:00 of the day before in UTC."""
    context = browser.new_context(base_url=site, timezone_id="Asia/Singapore")
    page = context.new_page()
    singapore = dt.timezone(dt.timedelta(hours=8))
    page.clock.set_fixed_time(dt.datetime(2026, 12, 28, 7, 0, tzinfo=singapore))
    page.goto("/")

    expect(page.get_by_label("Date on the receipt")).to_have_value("2026-12-28")
    context.close()


def test_a_refusal_by_the_server_reads_like_a_sentence(page):
    # The field stops long names itself. Take that away to hear the server's answer.
    page.locator("#merchant").evaluate("field => field.removeAttribute('maxlength')")
    save(page, merchant="x" * 256)

    expect(page.get_by_role("status")).to_have_text(
        "Merchant: String should have at most 255 characters"
    )


def test_delete_appears_with_the_first_own_receipt_and_spares_the_samples(page):
    delete = page.get_by_role("button", name="Delete my receipts")
    expect(delete).to_be_hidden()
    save(page)
    page.on("dialog", lambda dialog: dialog.accept())
    delete.click()

    expect(page.get_by_role("status")).to_have_text("Your receipts are deleted.")
    expect(page.locator("#rows tr")).to_have_count(len(main.SAMPLES))
    expect(delete).to_be_hidden()


def test_the_page_says_when_the_database_does_not_answer(page, monkeypatch):
    monkeypatch.setattr(main, "DATABASE_URL", "postgresql://me:secret@127.0.0.1:1/db")
    page.reload()

    expect(page.locator("#rows")).to_have_text(re.compile("does not answer"))


@pytest.mark.parametrize("width", [320, 375, 768, 1280])
def test_the_page_never_scrolls_sideways(page, width):
    page.set_viewport_size({"width": width, "height": 800})
    table = page.get_by_role("region", name="Receipts").last
    assert table.evaluate("table => table.scrollWidth === table.clientWidth")

    # With the longest values, the table scrolls by itself, and the page stays put.
    save(page, merchant="W" * 60, total="21474836.47")
    expect(page.locator("#rows tr").first).to_contain_text("W" * 60)
    assert page.evaluate("document.documentElement.scrollWidth") == width


@pytest.mark.parametrize("scheme", ["light", "dark"])
def test_every_text_can_be_read(page, scheme):
    """WCAG 2.2 asks for a contrast of at least 4.5 to 1."""
    page.emulate_media(color_scheme=scheme)
    save(page)
    expect(page.get_by_role("button", name="Delete my receipts")).to_be_visible()

    assert page.evaluate(CONTRAST) == []


# Returns every text with too little contrast to the nearest background behind it.
CONTRAST = """() => {
  const rgb = (color) => color.match(/[\\d.]+/g).map(Number);
  const light = (color) => {
    const [r, g, b] = rgb(color).map((v) => v / 255)
      .map((v) => (v <= 0.03928 ? v / 12.92 : ((v + 0.055) / 1.055) ** 2.4));
    return 0.2126 * r + 0.7152 * g + 0.0722 * b;
  };
  const behind = (element) => {
    for (let at = element; at; at = at.parentElement) {
      const color = getComputedStyle(at).backgroundColor;
      if (rgb(color)[3] !== 0) return color;
    }
    return "rgb(255, 255, 255)";
  };
  return [...document.querySelectorAll("body *:not(script)")]
    .filter((element) => element.checkVisibility() && [...element.childNodes]
      .some((node) => node.nodeType === Node.TEXT_NODE && node.data.trim()))
    .map((element) => {
      const a = light(getComputedStyle(element).color);
      const b = light(behind(element));
      const ratio = (Math.max(a, b) + 0.05) / (Math.min(a, b) + 0.05);
      return [element.textContent.trim().slice(0, 30), Math.round(ratio * 100) / 100];
    })
    .filter(([, ratio]) => ratio < 4.5);
}"""
