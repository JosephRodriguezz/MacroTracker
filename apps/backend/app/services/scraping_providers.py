from dataclasses import dataclass
from typing import Protocol
from urllib import request
import json

from app.core.config import get_settings


class ScrapeProviderError(Exception):
    pass


@dataclass(frozen=True)
class ScrapedPage:
    url: str
    title: str | None
    markdown: str


class ScrapeProvider(Protocol):
    name: str

    def scrape(self, url: str) -> ScrapedPage:
        pass


class FirecrawlProvider:
    name = "firecrawl"

    def scrape(self, url: str) -> ScrapedPage:
        settings = get_settings()
        if not settings.firecrawl_api_key:
            raise ScrapeProviderError("FIRECRAWL_API_KEY is required for Firecrawl scraping")

        payload = json.dumps({"url": url, "formats": ["markdown"]}).encode("utf-8")
        http_request = request.Request(
            settings.firecrawl_api_url,
            data=payload,
            headers={
                "Authorization": f"Bearer {settings.firecrawl_api_key}",
                "Content-Type": "application/json",
            },
            method="POST",
        )

        try:
            with request.urlopen(http_request, timeout=30) as response:
                data = json.loads(response.read().decode("utf-8"))
        except OSError as exc:
            raise ScrapeProviderError(f"Firecrawl request failed: {exc}") from exc

        page_data = data.get("data", data)
        markdown = page_data.get("markdown") or page_data.get("content")
        if not markdown:
            raise ScrapeProviderError("Firecrawl response did not include markdown content")

        metadata = page_data.get("metadata") or {}
        return ScrapedPage(
            url=page_data.get("url") or url,
            title=metadata.get("title") or page_data.get("title"),
            markdown=markdown,
        )


class Crawl4AIProvider:
    name = "crawl4ai"

    def scrape(self, url: str) -> ScrapedPage:
        try:
            from crawl4ai import WebCrawler
        except ImportError as exc:
            raise ScrapeProviderError("crawl4ai is not installed") from exc

        crawler = WebCrawler()
        result = crawler.run(url=url)
        markdown = getattr(result, "markdown", None) or getattr(result, "cleaned_html", None)
        if not markdown:
            raise ScrapeProviderError("Crawl4AI response did not include readable content")

        return ScrapedPage(
            url=getattr(result, "url", None) or url,
            title=getattr(result, "title", None),
            markdown=markdown,
        )


def get_scrape_provider(provider_name: str) -> ScrapeProvider:
    if provider_name == "crawl4ai":
        return Crawl4AIProvider()
    if provider_name == "firecrawl":
        return FirecrawlProvider()
    raise ScrapeProviderError(f"Unsupported scrape provider: {provider_name}")
