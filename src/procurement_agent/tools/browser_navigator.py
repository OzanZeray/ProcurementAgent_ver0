from pathlib import Path

from agents import function_tool
from bs4 import BeautifulSoup
from playwright.sync_api import Error as PlaywrightError
from playwright.sync_api import sync_playwright

from procurement_agent.schemas import BrowserPageExtraction
from procurement_agent.tools.web_reader import _extract_relevant_links


@function_tool
def render_vendor_page_with_browser(
    url: str,
    wait_milliseconds: int = 1500,
    screenshot_path: str | None = None,
    max_characters: int = 12000,
) -> BrowserPageExtraction:
    """Render a JavaScript-heavy vendor page and return visible text plus relevant links."""

    return render_vendor_page_with_browser_impl(
        url=url,
        wait_milliseconds=wait_milliseconds,
        screenshot_path=screenshot_path,
        max_characters=max_characters,
    )


def render_vendor_page_with_browser_impl(
    url: str,
    wait_milliseconds: int = 1500,
    screenshot_path: str | None = None,
    max_characters: int = 12000,
) -> BrowserPageExtraction:
    """Implementation for rendering a JavaScript-heavy vendor page."""

    try:
        with sync_playwright() as playwright:
            browser = playwright.chromium.launch(headless=True)
            page = browser.new_page()
            page.goto(url, wait_until="domcontentloaded", timeout=30000)
            page.wait_for_timeout(wait_milliseconds)

            if screenshot_path:
                output_path = Path(screenshot_path)
                output_path.parent.mkdir(parents=True, exist_ok=True)
                page.screenshot(path=str(output_path), full_page=True)

            title = page.title() or url
            text = " ".join(page.locator("body").inner_text(timeout=10000).split())
            html = page.content()
            browser.close()
    except PlaywrightError as exc:
        raise RuntimeError(
            "Browser rendering failed. Run `python -m playwright install chromium` "
            "if Chromium is not installed."
        ) from exc

    links = _extract_relevant_links(BeautifulSoup(html, "html.parser"), url)
    return BrowserPageExtraction(
        url=url,
        title=title[:300],
        text_excerpt=text[:max_characters],
        links=links,
        screenshot_path=screenshot_path,
    )
