"""Independent deterministic MCP client. Its bearer can propose but cannot approve."""
import argparse
import asyncio
import json
import os
from uuid import uuid4

import httpx
from mcp import ClientSession
from mcp.client.streamable_http import streamable_http_client


async def run(url, token, command):
    async with httpx.AsyncClient(headers={"Authorization": f"Bearer {token}"}) as http:
        async with streamable_http_client(url, http_client=http) as streams:
            async with ClientSession(*streams[:2]) as client:
                await client.initialize()
                async def call(name, args=None):
                    result = await client.call_tool(name, args or {})
                    if result.isError:
                        raise RuntimeError(result.content[0].text)
                    return result.structuredContent
                profile = await call("discover_capabilities")
                if command is None:
                    return profile
                if command not in {cap["command"] for cap in profile["capabilities"]}:
                    raise ValueError("Command unavailable in discovered manifest")
                machine = await call("get_machine_state")
                return await call("submit_command", {"action": command, "operation_id": str(uuid4()),
                                                      "state_version": machine["version"]})


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--url", default="http://127.0.0.1:8000/mcp")
    parser.add_argument("--command")
    args = parser.parse_args()
    print(json.dumps(asyncio.run(run(args.url, os.environ["GHOSTBUS_MCP_TOKEN"], args.command)), indent=2))
