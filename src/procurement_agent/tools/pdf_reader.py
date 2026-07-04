from io import BytesIO

import requests
from agents import function_tool
from pypdf import PdfReader

from procurement_agent.schemas import PdfExtraction
from procurement_agent.tools.web_reader import DEFAULT_USER_AGENT


@function_tool
def extract_pdf_text_from_url(
    url: str,
    max_pages: int = 12,
    max_characters_per_page: int = 4000,
) -> PdfExtraction:
    """Download a PDF manual or datasheet and extract page text."""

    return extract_pdf_text_from_url_impl(url, max_pages, max_characters_per_page)


def extract_pdf_text_from_url_impl(
    url: str,
    max_pages: int = 12,
    max_characters_per_page: int = 4000,
) -> PdfExtraction:
    """Implementation for downloading a PDF manual or datasheet and extracting text."""

    response = requests.get(
        url,
        headers={"User-Agent": DEFAULT_USER_AGENT},
        timeout=35,
    )
    response.raise_for_status()

    reader = PdfReader(BytesIO(response.content))
    page_text: dict[int, str] = {}
    for page_index, page in enumerate(reader.pages[:max_pages], start=1):
        extracted_text = page.extract_text() or ""
        page_text[page_index] = " ".join(extracted_text.split())[:max_characters_per_page]

    text_excerpt = "\n\n".join(
        f"Page {page_number}: {text}"
        for page_number, text in page_text.items()
        if text
    )

    return PdfExtraction(
        url=url,
        page_count=len(reader.pages),
        text_excerpt=text_excerpt[: max_pages * max_characters_per_page],
        page_text=page_text,
    )
