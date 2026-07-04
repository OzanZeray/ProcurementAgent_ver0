from bs4 import BeautifulSoup

from procurement_agent.tools.web_reader import _extract_relevant_links


def test_extract_relevant_links_finds_manual_and_contact_links() -> None:
    soup = BeautifulSoup(
        """
        <html>
          <body>
            <a href="/manual.pdf">Manual PDF</a>
            <a href="/contact">Contact sales</a>
            <a href="/blog">Company news</a>
          </body>
        </html>
        """,
        "html.parser",
    )

    links = _extract_relevant_links(soup, "https://vendor.example/product")

    assert [link.reason for link in links] == [
        "Possible PDF manual, datasheet, or catalog.",
        "Possible vendor contact page.",
    ]
    assert str(links[0].url) == "https://vendor.example/manual.pdf"
