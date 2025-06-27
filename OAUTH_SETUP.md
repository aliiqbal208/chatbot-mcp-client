# Multi-Cloud OAuth MCP Setup Guide

This guide explains how to use the updated MCP (Model Context Protocol) implementation with multi-cloud OAuth authentication support.

## 🔧 What's New

The codebase has been updated to support **dynamic, user-based authentication** across different cloud environments using OAuth tokens. This allows users to:

1. **Pass authentication tokens dynamically** per request
2. **Support multiple cloud environments** with different credentials
3. **Use HTTP-based MCP servers** with authentication headers
4. **Maintain backward compatibility** with traditional stdio MCP servers

## 🚀 Key Features

### 1. HTTP MCP Server Support
- Uses `streamablehttp_client` for HTTP-based MCP connections
- Automatic header injection for authentication
- Support for both Bearer tokens and cloud-specific headers

### 2. Dynamic Authentication
- Per-request authentication token support
- No need to restart servers when switching users/clouds
- Secure credential handling without environment variables

### 3. Multi-Cloud Support
- **Authorization header**: `Bearer {token}` for OAuth tokens
- **X-Atlassian-Cloud-Id header**: For Atlassian cloud identification
- Extensible for other cloud providers

## 📝 Configuration

### HTTP MCP Server Configuration

Create or update your `servers_config.json` to include HTTP-based servers:

```json
{
  "mcpServers": {
    "jira-http": {
      "url": "http://localhost:9000/mcp",
      "headers": {
        "Content-Type": "application/json"
      }
    },
    "traditional-server": {
      "command": "uvx",
      "args": ["mcp-server-sqlite", "--db-path", "./test.db"]
    }
  }
}
```

### Authentication Headers

The system automatically adds these headers when tokens are provided:

- `Authorization: Bearer {your_token}`
- `X-Atlassian-Cloud-Id: {your_cloud_id}`

## 💡 Usage Examples

### 1. Command Line Interface

Run the main application with authentication prompts:

```bash
python mcp_simple_chatbot/main.py
```

You'll be prompted for:
- **Authentication token**: Your OAuth Bearer token
- **Cloud ID**: Your Atlassian Cloud ID (for Jira/Confluence)

### 2. Direct HTTP MCP Connection

```python
import asyncio
from mcp.client.streamable_http import streamablehttp_client
from mcp import ClientSession

async def main():
    user_token = "your_oauth_token_here"
    user_cloud_id = "your_cloud_id_here"
    
    async with streamablehttp_client(
        "http://localhost:9000/mcp",
        headers={
            "Authorization": f"Bearer {user_token}",
            "X-Atlassian-Cloud-Id": user_cloud_id,
        },
    ) as (read_stream, write_stream, _):
        async with ClientSession(read_stream, write_stream) as session:
            await session.initialize()
            
            # Call tools with authentication
            response = await session.call_tool(
                "jira_get_all_projects",
                {}
            )
            print(response)

asyncio.run(main())
```

### 3. FastAPI Endpoint with Authentication

```bash
curl -X POST "http://localhost:8000/chat" \
     -H "Content-Type: application/json" \
     -d '{
       "message": "List all JIRA projects",
       "auth_token": "your_oauth_token",
       "cloud_id": "your_cloud_id",
       "session_id": "user123"
     }'
```

### 4. Python API Client

```python
import httpx
import asyncio

async def test_oauth_api():
    async with httpx.AsyncClient() as client:
        response = await client.post(
            "http://localhost:8000/chat",
            json={
                "message": "Get issues from project ABC",
                "auth_token": "your_oauth_token",
                "cloud_id": "your_cloud_id",
                "response_format": "json"
            }
        )
        
        result = response.json()
        print(f"Response: {result['response']}")
        print(f"Tool executed: {result['tool_executed']}")

asyncio.run(test_oauth_api())
```

## 🔒 Security Considerations

1. **Token Handling**: Tokens are passed per-request and not stored permanently
2. **No Environment Variables**: Sensitive credentials aren't stored in environment
3. **Temporary Sessions**: Authentication servers are created and cleaned up per request
4. **Header Security**: All authentication headers are properly formatted and validated

## 🛠️ Testing

Use the provided test script to verify OAuth functionality:

```bash
# Update credentials in test_oauth_mcp.py first
python test_oauth_mcp.py
```

The test script will:
1. Test direct HTTP MCP connection with auth headers
2. Test FastAPI endpoint with authentication
3. Verify tool execution with proper credentials

## 📋 API Reference

### ChatRequest Model

```python
class ChatRequest(BaseModel):
    message: str                           # Required: User message
    session_id: Optional[str] = None       # Optional: Session identifier
    response_format: Optional[str] = "natural"  # "natural" or "json"
    auth_token: Optional[str] = None       # OAuth Bearer token
    cloud_id: Optional[str] = None         # Cloud identifier (e.g., Atlassian)
```

### Server Authentication

```python
# Create server with authentication
server = Server(
    name="jira-server",
    config={"url": "http://localhost:9000/mcp"},
    auth_token="your_token",
    cloud_id="your_cloud_id"
)

await server.initialize()  # Headers automatically applied
```

## 🔄 Migration from Old Setup

### Before (Environment-based)
```bash
export JIRA_API_TOKEN="token"
export JIRA_CLOUD_ID="cloud_id"
# Start server with env vars
```

### After (OAuth-based)
```python
# Pass tokens per request
await session.call_tool("tool_name", {}, auth_token="token", cloud_id="cloud_id")
```

## 🆘 Troubleshooting

### Common Issues

1. **"No authentication headers"**: Ensure `auth_token` is provided
2. **"Connection refused"**: Verify MCP server is running on correct port
3. **"Invalid token"**: Check token format and expiration
4. **"Missing cloud ID"**: Provide `cloud_id` for Atlassian services

### Debug Mode

Enable detailed logging:

```python
import logging
logging.basicConfig(level=logging.DEBUG)
```

## 🎯 Next Steps

1. **Configure your MCP server** to run on HTTP (port 9000)
2. **Update your credentials** in the test scripts
3. **Test the connection** using the provided examples
4. **Integrate OAuth flow** in your application

Your MCP setup now supports dynamic, secure, multi-cloud authentication! 🎉 