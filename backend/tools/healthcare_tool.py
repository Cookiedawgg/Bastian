from datetime import datetime, timezone


class HealthcareTool:
    name = "healthcare_tool"

    async def run(self, arguments: dict) -> dict:
        region = arguments.get("region", "us-east")
        return {
            "tool": self.name,
            "region": region,
            "bed_utilization": 0.71,
            "triage_wait_minutes": 18,
            "timestamp": datetime.now(timezone.utc).isoformat(),
        }
