"""Optional Crawl4AI adapter. Only offline HTML rendering is enabled here.
Live browser navigation requires isolated egress before activation.
"""
import asyncio
async def render_html(html):
    from crawl4ai import AsyncWebCrawler, BrowserConfig, CrawlerRunConfig
    # Do not run untrusted remote scripts or allow browser network access.
    config=BrowserConfig(headless=True,java_script_enabled=False)
    async with AsyncWebCrawler(config=config) as crawler:
        result=await crawler.arun(url='raw:'+html,config=CrawlerRunConfig(page_timeout=10000))
        if not result.success:raise ValueError('crawl failed')
        return str(result.markdown)[:20000]
