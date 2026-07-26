import hashlib
import asyncio
from playwright.async_api import async_playwright
from bs4 import BeautifulSoup
import httpx
from app.config import get_settings

settings = get_settings()


class WebScraper:
    def __init__(self):
        self.browser = None
        self.context = None

    async def start(self):
        self.playwright = await async_playwright().start()
        self.browser = await self.playwright.chromium.launch(headless=settings.scrape_headless)
        self.context = await self.browser.new_context(
            user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
        )

    async def stop(self):
        if self.browser:
            await self.browser.close()
        if self.playwright:
            await self.playwright.stop()

    async def scrape_url(self, url: str, page_type: str = "general") -> dict:
        try:
            page = await self.context.new_page()
            await page.goto(url, timeout=settings.scrape_timeout * 1000, wait_until="domcontentloaded")
            await page.wait_for_timeout(2000)

            html = await page.content()
            title = await page.title()
            await page.close()

            soup = BeautifulSoup(html, "html.parser")

            for tag in soup(["script", "style", "nav", "footer", "header"]):
                tag.decompose()

            text = soup.get_text(separator="\n", strip=True)
            content_hash = hashlib.sha256(text.encode()).hexdigest()

            return {
                "url": url,
                "page_type": page_type,
                "title": title,
                "content": text,
                "content_hash": content_hash,
                "content_length": len(text),
            }
        except Exception as e:
            return {
                "url": url,
                "page_type": page_type,
                "title": None,
                "content": f"Error: {str(e)}",
                "content_hash": None,
                "content_length": 0,
            }

    async def scrape_competitor_pages(self, urls: list[dict]) -> list[dict]:
        results = []
        for item in urls:
            result = await self.scrape_url(item["url"], item.get("page_type", "general"))
            results.append(result)
            await asyncio.sleep(1)
        return results

    async def detect_changes(self, new_hash: str, old_hash: str | None) -> bool:
        if old_hash is None:
            return False
        return new_hash != old_hash

    async def scrape_rss_feed(self, feed_url: str) -> list[dict]:
        import feedparser
        async with httpx.AsyncClient() as client:
            resp = await client.get(feed_url, timeout=30)
            feed = feedparser.parse(resp.text)

        items = []
        for entry in feed.entries[:10]:
            items.append({
                "url": entry.get("link", ""),
                "title": entry.get("title", ""),
                "page_type": "blog",
                "published": entry.get("published", ""),
            })
        return items
