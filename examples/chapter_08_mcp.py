"""Run the Chapter 7 exercise through a local MCP subprocess."""

import argparse
import asyncio
import json
import sys
from pathlib import Path

from mcp import Client, MCPError, StdioServerParameters

from expense_tools import TOOL_NAME, propose_call, validate_call


async def lookup_via_mcp(question, model=None):
    server = StdioServerParameters(
        command=sys.executable,
        args=["-B", str(Path(__file__).with_name("expense_mcp_server.py"))],
    )
    try:
        async with asyncio.timeout(45), Client(server) as client:
            response = await client.list_tools()
            tools = {tool.name: tool for tool in response.tools}
            tool = tools.get(TOOL_NAME)
            if not tool:
                return {"status": "unavailable"}

            calls = await asyncio.to_thread(
                propose_call, question, tool.name, tool.description,
                tool.input_schema, model,
            )
            if calls is None:
                return {"status": "unavailable"}
            if calls == []:
                return {"status": "no_call"}
            claim_id = validate_call(calls, question)
            if claim_id is None:
                return {"status": "invalid_call"}

            result = await client.call_tool(TOOL_NAME, {"claim_id": claim_id})
            data = result.structured_content
            if result.is_error or not isinstance(data, dict):
                return {"status": "unavailable"}
            if data.get("status") == "not_found":
                return {"status": "not_found"}
            if (
                data.get("status") == "found"
                and data.get("claim_id") == claim_id
                and isinstance(data.get("claim_status"), str)
            ):
                return {
                    "status": "found", "claim_id": claim_id,
                    "claim_status": data["claim_status"],
                }
    except (MCPError, OSError, TimeoutError):
        pass
    return {"status": "unavailable"}


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("question")
    parser.add_argument("--model", help="Name of an installed Ollama tool-capable model")
    args = parser.parse_args()
    print(json.dumps(asyncio.run(lookup_via_mcp(args.question, args.model)), indent=2))
