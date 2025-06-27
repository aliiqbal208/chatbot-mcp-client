#!/usr/bin/env python3
"""
Script to run the MCP Chatbot HTTP API server.
"""

import uvicorn

if __name__ == "__main__":
    uvicorn.run(
        "mcp_simple_chatbot.api:app",
        host="0.0.0.0",
        port=8001,
        reload=True,
        log_level="info"
    ) 