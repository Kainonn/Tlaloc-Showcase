"""Web search tool placeholder."""

from tools.base_tool import BaseTool


class WebSearchTool(BaseTool):
    name = "web_search_tool"

    def execute(self, query: str) -> dict[str, str]:
        return {"status": "simulated", "query": query}
