#!/usr/bin/env python3
"""
Script to check available MCP tools for debugging.
"""

import asyncio
import json
import logging
import os
import shutil
from contextlib import AsyncExitStack
from typing import Any

from dotenv import load_dotenv
from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

# Configure logging
logging.basicConfig(level=logging.INFO)

class Server:
    """Manages MCP server connections and tool listing."""

    def __init__(self, name: str, config: dict[str, Any]) -> None:
        self.name: str = name
        self.config: dict[str, Any] = config
        self.session: ClientSession | None = None
        self.exit_stack: AsyncExitStack = AsyncExitStack()

    async def initialize(self) -> None:
        """Initialize the server connection."""
        command = (
            shutil.which("npx")
            if self.config["command"] == "npx"
            else self.config["command"]
        )
        if command is None:
            raise ValueError("The command must be a valid string and cannot be None.")

        server_params = StdioServerParameters(
            command=command,
            args=self.config["args"],
            env={**os.environ, **self.config["env"]}
            if self.config.get("env")
            else None,
        )
        try:
            stdio_transport = await self.exit_stack.enter_async_context(
                stdio_client(server_params)
            )
            read, write = stdio_transport
            session = await self.exit_stack.enter_async_context(
                ClientSession(read, write)
            )
            await session.initialize()
            self.session = session
            logging.info(f"Successfully initialized server: {self.name}")
        except Exception as e:
            logging.error(f"Error initializing server {self.name}: {e}")
            await self.cleanup()
            raise

    async def list_tools(self) -> list[Any]:
        """List available tools from the server."""
        if not self.session:
            raise RuntimeError(f"Server {self.name} not initialized")

        try:
            tools_response = await self.session.list_tools()
            logging.info(f"Raw tools response from {self.name}: {tools_response}")
            
            tools = []
            for item in tools_response:
                if isinstance(item, tuple) and item[0] == "tools":
                    for tool in item[1]:
                        tools.append({
                            "name": tool.name,
                            "description": tool.description,
                            "inputSchema": tool.inputSchema,
                            "title": getattr(tool, 'title', None)
                        })
            return tools
        except Exception as e:
            logging.error(f"Error listing tools from {self.name}: {e}")
            return []

    async def cleanup(self) -> None:
        """Clean up server resources."""
        try:
            await self.exit_stack.aclose()
            self.session = None
        except Exception as e:
            logging.error(f"Error during cleanup of server {self.name}: {e}")

async def main():
    """Check available tools from all configured servers."""
    load_dotenv()
    
    # Load configuration
    config_path = "servers_config.json"
    if not os.path.exists(config_path):
        config_path = os.path.join("mcp_simple_chatbot", "servers_config.json")
    
    with open(config_path, "r") as f:
        server_config = json.load(f)
    
    servers = [
        Server(name, srv_config)
        for name, srv_config in server_config["mcpServers"].items()
    ]
    
    all_tools = {}
    
    for server in servers:
        try:
            print(f"\n{'='*50}")
            print(f"Initializing server: {server.name}")
            print(f"Command: {server.config['command']}")
            print(f"Args: {server.config['args']}")
            print(f"{'='*50}")
            
            await server.initialize()
            tools = await server.list_tools()
            
            print(f"\nTools available from {server.name}:")
            print(f"Total tools: {len(tools)}")
            
            for tool in tools:
                print(f"\n  Tool: {tool['name']}")
                print(f"    Description: {tool['description']}")
                if tool['title']:
                    print(f"    Title: {tool['title']}")
                print(f"    Input Schema: {json.dumps(tool['inputSchema'], indent=6)}")
            
            all_tools[server.name] = tools
            
        except Exception as e:
            print(f"Failed to initialize server {server.name}: {e}")
            all_tools[server.name] = []
        finally:
            await server.cleanup()
    
    print(f"\n{'='*50}")
    print("SUMMARY")
    print(f"{'='*50}")
    
    total_tools = 0
    for server_name, tools in all_tools.items():
        tool_count = len(tools)
        total_tools += tool_count
        print(f"{server_name}: {tool_count} tools")
        for tool in tools:
            print(f"  - {tool['name']}")
    
    print(f"\nTotal tools across all servers: {total_tools}")

if __name__ == "__main__":
    asyncio.run(main()) 