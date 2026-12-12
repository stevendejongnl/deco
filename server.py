#!/usr/bin/env python3
"""MCP server for the TP-Link Deco mesh."""
import threading

import anyio
from mcp.server.fastmcp import FastMCP

from deco.service import default_service

mcp = FastMCP("deco")
router_lock = threading.Lock()


async def in_thread(method, *arguments):
    def locked():
        with router_lock:
            return getattr(default_service(), method)(*arguments)
    return await anyio.to_thread.run_sync(locked)


@mcp.tool()
async def deco_nodes() -> list:
    """List the Deco units in the mesh."""
    return await in_thread("nodes")


@mcp.tool()
async def deco_clients() -> list:
    """List clients with their address, online state and preferred Deco."""
    return await in_thread("clients")


@mcp.tool()
async def deco_client(mac: str) -> dict:
    """Return the raw record of one client."""
    return await in_thread("client", mac)


@mcp.tool()
async def deco_pin_client(mac: str, node: str) -> dict:
    """CHANGES THE ROUTER. Set the preferred Deco (by name) of one client.
    The router's control port is away for up to two minutes afterwards."""
    return await in_thread("prefer", mac, node)


@mcp.tool()
async def deco_unpin_client(mac: str) -> dict:
    """CHANGES THE ROUTER. Let one client choose its Deco automatically again."""
    return await in_thread("prefer", mac, None)


@mcp.tool()
async def deco_rename_client(mac: str, name: str) -> dict:
    """CHANGES THE ROUTER. Give one client a readable name.
    The router's control port is away for up to two minutes afterwards."""
    return await in_thread("rename", {mac: name})


@mcp.tool()
async def deco_remove_clients(macs: list[str]) -> dict:
    """CHANGES THE ROUTER. Forget offline clients; online clients are refused."""
    return await in_thread("remove", macs)


if __name__ == "__main__":
    mcp.run()
