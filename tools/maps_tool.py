"""Maps tool placeholder."""

from tools.base_tool import BaseTool


class MapsTool(BaseTool):
    name = "maps_tool"

    def execute(self, *args, **kwargs) -> dict[str, str]:
        return {"status": "disabled", "reason": "external calls not enabled"}
