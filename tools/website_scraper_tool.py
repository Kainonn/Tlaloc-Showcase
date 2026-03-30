"""Website scraper tool placeholder."""

from tools.base_tool import BaseTool


class WebsiteScraperTool(BaseTool):
    name = "website_scraper_tool"

    def execute(self, url: str) -> dict[str, str]:
        return {"status": "simulated", "url": url}
