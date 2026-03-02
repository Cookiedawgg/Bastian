from datetime import datetime, timezone


class FinanceTool:
    name = "finance_tool"

    async def run(self, arguments: dict) -> dict:
        symbol = arguments.get("symbol", "ACME")
        return {
            "tool": self.name,
            "symbol": symbol,
            "price": 148.32,
            "change_percent": 1.4,
            "timestamp": datetime.now(timezone.utc).isoformat(),
        }
