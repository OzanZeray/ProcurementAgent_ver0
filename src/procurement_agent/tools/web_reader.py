from urllib.parse import urljoin

import requests
from agents import function_tool
from bs4 import BeautifulSoup

from procurement_agent.schemas import LinkCandidate, WebPageExtraction

DEFAULT_USER_AGENT = (
    "Mozilla/5.0 (compatible; ProcurementResearchAgent/0.1; "
    "+https://example.invalid/procurement-agent)"
)
LINK_KEYWORDS = (
    "manual",
    "datasheet",
    "data sheet",
    "catalog",
    "specification",
    "technical",
    "download",
    "pdf",
    "contact",
    "price",
)


@function_tool
def fetch_vendor_page(url: str, max_characters: int = 12000) -> WebPageExtraction:
    """Fetch a vendor or distributor page and return text plus relevant links."""

    return fetch_vendor_page_impl(url, max_characters)


def fetch_vendor_page_impl(url: str, max_characters: int = 12000) -> WebPageExtraction:
    """Implementation for fetching a vendor or distributor page."""

    response = requests.get(
        url,
        headers={"User-Agent": DEFAULT_USER_AGENT},
        timeout=25,
    )
    response.raise_for_status()

    soup = BeautifulSoup(response.text, "html.parser")
    for removable in soup(["script", "style", "noscript", "svg"]):
        removable.decompose()

    title = soup.title.get_text(" ", strip=True) if soup.title else url
    page_text = " ".join(soup.get_text(" ", strip=True).split())
    links = _extract_relevant_links(soup, url)

    return WebPageExtraction(
        url=url,
        title=title[:300],
        status_code=response.status_code,
        text_excerpt=page_text[:max_characters],
        links=links,
    )


def _extract_relevant_links(soup: BeautifulSoup, base_url: str) -> list[LinkCandidate]:
    """Extract likely procurement, manual, datasheet, and contact links."""

    candidates: list[LinkCandidate] = []
    seen_urls: set[str] = set()

    for anchor in soup.find_all("a", href=True):
        label = " ".join(anchor.get_text(" ", strip=True).split())
        href = str(anchor.get("href", "")).strip()
        absolute_url = urljoin(base_url, href)
        haystack = f"{label} {href}".lower()

        if absolute_url in seen_urls:
            continue
        if not any(keyword in haystack for keyword in LINK_KEYWORDS):
            continue

        reason = _link_reason(haystack)
        candidates.append(
            LinkCandidate(
                label=label[:200] or absolute_url,
                url=absolute_url,
                reason=reason,
            )
        )
        seen_urls.add(absolute_url)

        if len(candidates) >= 30:
            break

    return candidates


def _link_reason(haystack: str) -> str:
    """Explain why a link is relevant to procurement research."""

    if "pdf" in haystack:
        return "Possible PDF manual, datasheet, or catalog."
    if "manual" in haystack:
        return "Possible manual."
    if "data sheet" in haystack or "datasheet" in haystack:
        return "Possible datasheet."
    if "contact" in haystack:
        return "Possible vendor contact page."
    if "price" in haystack:
        return "Possible pricing page."
    return "Possible technical or procurement source."
