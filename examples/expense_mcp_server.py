"""Local MCP server for the fictional expense tool."""

from typing import Annotated, Literal

from mcp.server.mcpserver import MCPServer
from pydantic import BaseModel, Field

from expense_tools import CLAIM_PATTERN, DEMO_EMPLOYEE, TOOL_DESCRIPTION
from expense_tools import lookup_expense_claim as lookup


mcp = MCPServer("Book expense demo")


class ClaimResult(BaseModel):
    status: Literal["found", "not_found"]
    claim_id: str | None = None
    claim_status: str | None = None


@mcp.tool(description=TOOL_DESCRIPTION)
def lookup_expense_claim(
    claim_id: Annotated[str, Field(pattern=f"^{CLAIM_PATTERN}$")],
) -> ClaimResult:
    return ClaimResult(**lookup(claim_id, employee_id=DEMO_EMPLOYEE))


if __name__ == "__main__":
    mcp.run(transport="stdio")
