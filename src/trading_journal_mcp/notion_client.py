import asyncio
import httpx

from trading_journal_mcp.config import settings
from trading_journal_mcp.models import CreateTradeInput

class NotionClient:
    BASE_URL: str = "https://api.notion.com/v1/"

    def __init__(self) -> None:
        self.headers = {
            "Authorization": f"Bearer {settings.notion_api_key.get_secret_value()}",
            "Notion-Version": "2022-06-28",
            "Content-Type": "application/json",
        }

    async def search_pages(self, page_size: int = 10) -> dict:
        "Download pages from Notion available for integreation."
        url = f"{self.BASE_URL}search"
        payload = {
            "filter": {"property": "object", "value": "page"},
            "page_size": page_size,
        }

        async with httpx.AsyncClient(timeout=15.0) as client:
            response = await client.post(url, headers=self.headers, json=payload)
            if response.is_error: print(response.text)
            response.raise_for_status() # Error checking if not 2xx
            return response.json()

    async def add_trade(self, trade: CreateTradeInput) -> dict:
        "Updates Trading Journal page."
        url = f"{self.BASE_URL}pages"
        properties: dict = {
            "#": {"title": [{"text": {"content": trade.title}}]},
            "Asset": {"select": {"name": trade.asset}},
            "Position": {"select": {"name": trade.position}},
            "Notes": {"rich_text": [{"text": {"content": trade.notes}}]},
        }
        if trade.session is not None:
            properties["Session"] = {"select": {"name": trade.session}}
        if trade.r_factor is not None:
            properties["R/Factor"] = {"number": trade.r_factor}
        if trade.confidence is not None:
            properties["Confidence 1-5"] = {"number": trade.confidence}

        payload = {
            "parent": {"database_id": settings.notion_db_id},
            "properties": properties,
        }
        async with httpx.AsyncClient(timeout=15.0) as client:
            response = await client.post(url, headers=self.headers, json=payload)
            if response.is_error:
                print(response.text)
            response.raise_for_status() # Error checking if not 2xx
            return response.json()

    async def get_page_content(self, page_id: int):
        "Updates Trading Journal page."
        url = f"{self.BASE_URL}blocks/{page_id}/children?page_size=100"

        async with httpx.AsyncClient(timeout=15.0) as client:
            response = await client.get(url, headers=self.headers)
            if response.is_error:
                print(response.text)
            response.raise_for_status() # Error checking if not 2xx
            blocks = response.json().get("results", [])

        lines: list[str] = []
        for block in blocks:
            block_type = block.get("type", "")
            rich_text = block.get(block_type, {}).get("rich_text", [])
            text = "".join(item.get("plain_text", "") for item in rich_text)
            if text:
                lines.append(text)

        return "\n".join(lines)

if __name__ == "__main__":
    async def main() -> None:
        global page_id
        client = NotionClient()
        data = await client.search_pages(page_size=10)
        print("Liczba stron:", len(data.get("results", [])))
        for page in data.get("results", []):
            page_id = page.get("id")
            print(page["id"], "->", page.get("url"))

        print(await client.get_page_content(page_id))

        new_trade = CreateTradeInput(
            title="Test MCP",
            asset="SOLUSDT",
            position="Long",
            session="NY",
            r_factor=2.0,
            confidence=4,
            notes="Czyste wejście na retest",
        )
        await client.add_trade(new_trade)

    asyncio.run(main())