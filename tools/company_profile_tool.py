"""Company profile tool placeholder."""

from tools.base_tool import BaseTool


class CompanyProfileTool(BaseTool):
    name = "company_profile_tool"

    def execute(self, company_name: str) -> dict[str, str]:
        return {
            "status": "simulated",
            "company_name": company_name,
            "profile": "baseline profile not collected yet",
        }
