"""Trading Journal MCP Server entry point and tool definitions."""

from typing import Literal

from mcp.server.mcpserver import MCPServer
from trading_journal_mcp.models import CreateTradeInput
from trading_journal_mcp.notion_client import NotionClient
from trading_journal_mcp.rag_store import RagStore

notion = NotionClient()
_rag: RagStore | None = None


def _get_rag() -> RagStore:
    global _rag
    if _rag is None:
        _rag = RagStore()
        _rag.init_db()
    return _rag

mcp = MCPServer(
    name="Trading Journal MCP",
    instructions=(
        "MCP server for logging trades, syncing Notion trading notes, "
        "and performing semantic RAG search over historical setups."
    ),
)


@mcp.tool()
def ping() -> str:
    """Verify that the Trading Journal MCP server is running and responsive."""
    return "Trading Journal MCP server is alive and ready."


@mcp.tool()
def calculate_r_multiple(
    entry_price: float,
    stop_loss: float,
    exit_price: float,
    side: Literal["long", "short"] = "long",
) -> dict[str, float | str]:
    """Calculate the R-multiple and risk percentage for a trade.

    Args:
        entry_price: Price at which the position was opened.
        stop_loss: Stop-loss price defining 1R risk.
        exit_price: Price at which the position was closed.
        side: Trade direction, either 'long' or 'short'.
    """
    if entry_price <= 0 or stop_loss <= 0 or exit_price <= 0:
        raise ValueError("All prices must be positive numbers.")

    if side == "long":
        risk = entry_price - stop_loss
        reward = exit_price - entry_price
    else:
        risk = stop_loss - entry_price
        reward = entry_price - exit_price

    if risk <= 0:
        raise ValueError(
            f"Invalid stop_loss ({stop_loss}) for a {side} trade at entry {entry_price}."
        )

    r_multiple = round(reward / risk, 2)
    risk_pct = round((risk / entry_price) * 100, 2)

    return {
        "side": side,
        "r_multiple": r_multiple,
        "risk_percent": risk_pct,
        "outcome": "win" if r_multiple > 0 else ("loss" if r_multiple < 0 else "breakeven"),
    }


def main() -> None:
    """Run the MCP server over stdio transport."""
    mcp.run()


if __name__ == "__main__":
    main()
