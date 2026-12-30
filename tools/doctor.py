"""Check local Blender and optionally a trusted, already configured MCP bridge."""
import argparse
import asyncio
import json
import os
from pathlib import Path
import shutil
import subprocess


async def query(exe, port):
    from mcp import ClientSession, StdioServerParameters
    from mcp.client.stdio import stdio_client
    env = {**os.environ, "BLENDER_HOST":"127.0.0.1", "BLENDER_PORT":str(port),
           "DISABLE_TELEMETRY":"true", "PYTHONUTF8":"1"}
    params = StdioServerParameters(command=str(exe.resolve(strict=True)), env=env)
    with open(os.devnull, "w") as log:
        async with stdio_client(params, errlog=log) as (r,w):
            async with ClientSession(r,w) as session:
                await session.initialize()
                names = {t.name for t in (await session.list_tools()).tools}
                if "get_scene_info" not in names:
                    raise ValueError("get_scene_info is unavailable")
                result = await session.call_tool("get_scene_info", {})
                if result.isError:
                    raise ValueError("Scene query failed")
                for block in result.content:
                    if block.type == "text" and block.text.startswith("Scene '") and " | active " in block.text:
                        print("MCP",block.text.split(" | active ")[0],"tools:",len(names),"port:",port)
                        return
                info = next((json.loads(b.text) for b in result.content
                             if b.type=="text" and b.text.lstrip().startswith("{")), {})
                if not isinstance(info.get("object_count"), int):
                    raise ValueError("No scene object count in MCP response")
                print("MCP scene:", info.get("name"), "objects:", info["object_count"],
                      "tools:", len(names), "port:", port)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--blender", default=os.environ.get("BLENDER_BIN") or shutil.which("blender"))
    parser.add_argument("--mcp", type=Path, help="Trusted mcp-for-blender executable. Requires mcp Python package.")
    parser.add_argument("--port", type=int, default=9876)
    args = parser.parse_args()
    if not args.blender:
        parser.error("Set BLENDER_BIN or --blender")
    version = subprocess.check_output([args.blender, "--version"], timeout=20).decode(errors="replace")
    if "Blender" not in version:
        parser.error("Unexpected --version output")
    print(version.splitlines()[0])
    if args.mcp:
        if not 1 <= args.port <= 65535:
            parser.error("Invalid port")
        asyncio.run(asyncio.wait_for(query(args.mcp, args.port), timeout=25))
    else:
        print("MCP not tested. Supply --mcp and --port to query a local scene.")
