#!/usr/bin/env python3
"""
Test script demonstrating /chat endpoint making HTTP calls to /mcp with authentication.
This shows the complete flow: Chat API -> HTTP MCP Server with OAuth tokens.
"""

import asyncio
import httpx
import json
import logging

# Configure logging to see the HTTP calls
logging.basicConfig(level=logging.INFO, format="%(asctime)s - %(levelname)s - %(message)s")

# Test configuration - replace with your actual credentials
USER_TOKEN = "your_bearer_token_here"  # Replace with actual token
CLOUD_ID = "your_cloud_id_here"        # Replace with actual cloud ID

CHAT_API_URL = "http://localhost:8000"
MCP_SERVER_URL = "http://localhost:9000/mcp"


async def test_chat_to_mcp_flow():
    """Test the complete flow: /chat -> /mcp with authentication."""
    print("🔄 Testing Chat API -> MCP Server Flow")
    print("=" * 60)
    
    async with httpx.AsyncClient() as client:
        try:
            # Test 1: Call /chat endpoint with authentication
            print("📡 Step 1: Calling /chat endpoint with authentication...")
            
            chat_request = {
                "message": "List all available JIRA projects",
                "session_id": "test-mcp-flow",
                "auth_token": USER_TOKEN,
                "cloud_id": CLOUD_ID,
                "response_format": "natural"
            }
            
            print(f"   Request: {json.dumps(chat_request, indent=2)}")
            
            response = await client.post(
                f"{CHAT_API_URL}/chat",
                json=chat_request,
                timeout=30.0
            )
            
            if response.status_code == 200:
                result = response.json()
                print("✅ Chat API call successful!")
                print(f"   Response: {result['response'][:200]}...")
                print(f"   Tool executed: {result['tool_executed']}")
                print(f"   Session ID: {result['session_id']}")
                
                if result['tool_executed']:
                    print("🎯 Tool was executed - this means HTTP call to /mcp was successful!")
                else:
                    print("ℹ️  No tool executed - check if MCP server is running")
                
            else:
                print(f"❌ Chat API call failed: {response.status_code}")
                print(f"   Error: {response.text}")
                return False
                
        except Exception as e:
            print(f"❌ Error during chat API call: {e}")
            return False
    
    return True


async def test_direct_mcp_connection():
    """Test direct connection to MCP server to verify it's running."""
    print("\n🔗 Testing Direct MCP Server Connection")
    print("=" * 60)
    
    try:
        from mcp.client.streamable_http import streamablehttp_client
        from mcp import ClientSession
        
        print(f"📡 Connecting directly to MCP server at {MCP_SERVER_URL}")
        print(f"   Using token: {USER_TOKEN[:10]}..." if USER_TOKEN != "your_bearer_token_here" else "   No token provided")
        print(f"   Using cloud ID: {CLOUD_ID}")
        
        async with streamablehttp_client(
            MCP_SERVER_URL,
            headers={
                "Authorization": f"Bearer {USER_TOKEN}",
                "X-Atlassian-Cloud-Id": CLOUD_ID,
                "Content-Type": "application/json"
            },
        ) as (read_stream, write_stream, _):
            async with ClientSession(read_stream, write_stream) as session:
                await session.initialize()
                print("✅ Direct MCP connection successful!")
                
                # List available tools
                tools_response = await session.list_tools()
                print("📋 Available tools:")
                for item in tools_response:
                    if isinstance(item, tuple) and item[0] == "tools":
                        for tool in item[1]:
                            print(f"   - {tool.name}: {tool.description}")
                
                return True
                
    except Exception as e:
        print(f"❌ Direct MCP connection failed: {e}")
        print("   Make sure your MCP server is running on http://localhost:9000/mcp")
        return False


async def test_health_check():
    """Test the health check endpoint."""
    print("\n❤️  Testing Health Check")
    print("=" * 60)
    
    async with httpx.AsyncClient() as client:
        try:
            response = await client.get(f"{CHAT_API_URL}/health")
            if response.status_code == 200:
                health = response.json()
                print("✅ Health check successful!")
                print(f"   Status: {health.get('status')}")
                print(f"   Chatbot initialized: {health.get('chatbot_initialized')}")
                return True
            else:
                print(f"❌ Health check failed: {response.status_code}")
                return False
        except Exception as e:
            print(f"❌ Health check error: {e}")
            return False


async def main():
    """Run all tests to verify the chat -> MCP flow."""
    print("🚀 Chat to MCP Flow Testing Suite")
    print("=" * 60)
    
    # Check credentials
    if USER_TOKEN == "your_bearer_token_here" or CLOUD_ID == "your_cloud_id_here":
        print("⚠️  WARNING: Using placeholder credentials!")
        print("   Please update USER_TOKEN and CLOUD_ID with real values")
        print("   The tests will still run but may fail authentication\n")
    
    # Test sequence
    results = []
    
    # 1. Health check
    print("Test 1: API Health Check")
    results.append(await test_health_check())
    
    # 2. Direct MCP connection
    print("\nTest 2: Direct MCP Connection")
    results.append(await test_direct_mcp_connection())
    
    # 3. Complete flow test
    print("\nTest 3: Chat API -> MCP Flow")
    results.append(await test_chat_to_mcp_flow())
    
    # Summary
    print("\n📊 Test Results Summary")
    print("=" * 60)
    passed = sum(results)
    total = len(results)
    
    print(f"✅ Passed: {passed}/{total}")
    print(f"❌ Failed: {total - passed}/{total}")
    
    if passed == total:
        print("🎉 All tests passed! Your chat -> MCP flow is working correctly!")
    else:
        print("⚠️  Some tests failed. Check the logs above for details.")
        print("\n🔧 Troubleshooting:")
        print("   1. Make sure your MCP server is running on http://localhost:9000/mcp")
        print("   2. Make sure your chat API is running on http://localhost:8000")
        print("   3. Check that your auth_token and cloud_id are valid")
        print("   4. Review the server logs for more details")


if __name__ == "__main__":
    print("Starting Chat -> MCP flow tests...")
    asyncio.run(main()) 