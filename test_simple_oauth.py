#!/usr/bin/env python3
"""
Simple test script following the user's exact example for OAuth MCP authentication.
"""

import asyncio
import httpx
import json


USER_TOKEN = "eyJraWQiOiJhdXRoLmF0bGFzc2lhbi5jb20tQUNDRVNTLTk0ZTczYTkwLTUxYWQtNGFjMS1hOWFjLWU4NGUwNDVjNDU3ZCIsImFsZyI6IlJTMjU2In0.eyJqdGkiOiI3MmMxYzRjNS1mNGI0LTRmMWYtOWJhNy0xZjI3ZWQ2Mzg4NjIiLCJzdWIiOiI1ZTk0MTM4MTdiYzA2ODBjMmNhNGU0NDAiLCJuYmYiOjE3NTA4NDU5MDMsImlzcyI6Imh0dHBzOi8vYXV0aC5hdGxhc3NpYW4uY29tIiwiaWF0IjoxNzUwODQ1OTAzLCJleHAiOjE3NTA4NDk1MDMsImF1ZCI6Ikw3aWpjbm1vcEpMNWZuVTRsRE4ydHV6UU9TdU9OMVVkIiwiaHR0cHM6Ly9pZC5hdGxhc3NpYW4uY29tL3Nlc3Npb25faWQiOiI0ZWIyMTgzNS00YzNhLTRhNTItYjc0MS1hZDQ1YzlmMDMxNjciLCJodHRwczovL2lkLmF0bGFzc2lhbi5jb20vYXRsX3Rva2VuX3R5cGUiOiJBQ0NFU1MiLCJodHRwczovL2F0bGFzc2lhbi5jb20vb2F1dGhDbGllbnRJZCI6Ikw3aWpjbm1vcEpMNWZuVTRsRE4ydHV6UU9TdU9OMVVkIiwiaHR0cHM6Ly9hdGxhc3NpYW4uY29tL2ZpcnN0UGFydHkiOmZhbHNlLCJodHRwczovL2F0bGFzc2lhbi5jb20vdmVyaWZpZWQiOnRydWUsImh0dHBzOi8vaWQuYXRsYXNzaWFuLmNvbS9yZWZyZXNoX2NoYWluX2lkIjoiTDdpamNubW9wSkw1Zm5VNGxETjJ0dXpRT1N1T04xVWQtNWU5NDEzODE3YmMwNjgwYzJjYTRlNDQwLTc4N2QwMTBjLTkzNDAtNDJkMy04Mzk5LWY3YTcwM2M3N2U3OSIsInNjb3BlIjoibWFuYWdlOmppcmEtY29uZmlndXJhdGlvbiBvZmZsaW5lX2FjY2VzcyByZWFkOmJvYXJkLXNjb3BlLmFkbWluOmppcmEtc29mdHdhcmUgcmVhZDpib2FyZC1zY29wZTpqaXJhLXNvZnR3YXJlIHJlYWQ6aXNzdWUtZGV0YWlsczpqaXJhIHJlYWQ6aXNzdWUtZXZlbnQ6amlyYSByZWFkOmppcmEtdXNlciByZWFkOmppcmEtd29yayByZWFkOmpxbDpqaXJhIHJlYWQ6bWUgcmVhZDpwcm9qZWN0LmZlYXR1cmU6amlyYSByZWFkOnByb2plY3Q6amlyYSByZWFkOnNwcmludDpqaXJhLXNvZnR3YXJlIHdyaXRlOmppcmEtd29yayIsImh0dHBzOi8vYXRsYXNzaWFuLmNvbS9zeXN0ZW1BY2NvdW50RW1haWwiOiJmY2EwZTE2Mi04MTgwLTQ0YTItOGUwOC1kYzkyNjczOGM4ZTVAY29ubmVjdC5hdGxhc3NpYW4uY29tIiwiaHR0cHM6Ly9hdGxhc3NpYW4uY29tL2VtYWlsRG9tYWluIjoiYXJ0aHVyLmRpZ2l0YWwiLCJodHRwczovL2lkLmF0bGFzc2lhbi5jb20vcHJvY2Vzc1JlZ2lvbiI6InVzLWVhc3QtMSIsImh0dHBzOi8vaWQuYXRsYXNzaWFuLmNvbS9ydGkiOiJjOTZiMjdiNi01NTJkLTQzOTgtOTY4MS02ZDQxMzYwODNkMDQiLCJodHRwczovL2F0bGFzc2lhbi5jb20vM2xvIjp0cnVlLCJodHRwczovL2lkLmF0bGFzc2lhbi5jb20vdmVyaWZpZWQiOnRydWUsImh0dHBzOi8vaWQuYXRsYXNzaWFuLmNvbS91anQiOiIzZTEwNWJiMy03NzUzLTQ2YjAtYTNjMy01MmJiNWU4ODc3ZmEiLCJodHRwczovL2F0bGFzc2lhbi5jb20vc3lzdGVtQWNjb3VudEVtYWlsRG9tYWluIjoiY29ubmVjdC5hdGxhc3NpYW4uY29tIiwiY2xpZW50X2lkIjoiTDdpamNubW9wSkw1Zm5VNGxETjJ0dXpRT1N1T04xVWQiLCJodHRwczovL2F0bGFzc2lhbi5jb20vc3lzdGVtQWNjb3VudElkIjoiNzEyMDIwOjU3OWM4ZWI4LWVmYWMtNDJkYi1iZDY3LWVkNzQ3MjUyYzZkNiJ9.nBiBQ4qjR-A0ey0MZtbRnWhmtkbaPtt1n32eNCN7KWVy_Qg-6EAJa_QITTt2QlEGi9cfAz8yjq-_sgTOU3FIZSgZzHyJ4-ofCpk9b9VR6e-_B_-_1FKj8dt1je5x4SqPjB3uUS_X2M17nIQxQRUKJS7ngA-H7_GUWvSut5akJNsC4JxLT7Mfojeq3eojbbnoASZs8q5yY7YgYZveR0eIsqEX8y0W_JG-wyksoio8ObI1m_D0tklZw8UWqKM6gzosA_LNZwu8HvjDduOwFBHHDpTvqv6s0f37KhkeWoNljbOLk3eIMWTcS2F9U6F_mqB4iVghvbitko-iyD0mz6gffA"
CLOUD_ID = "db05bdde-5560-489b-81e7-76e048657d3d"


# Replace these with your actual credentials
# USER_TOKEN = "your_actual_token_here"
# CLOUD_ID = "your_actual_cloud_id_here"

async def test_oauth_chat():
    """Test the /chat endpoint with OAuth authentication."""
    
    print("🔐 Testing OAuth Chat API")
    print("=" * 50)
    
    # Test data
    request_data = {
        "message": "List all available JIRA projects",
        "session_id": "oauth-test",
        "auth_token": USER_TOKEN,
        "cloud_id": CLOUD_ID,
        "response_format": "natural"
    }
    
    print(f"📡 Making request to /chat with authentication")
    print(f"   Token provided: {bool(USER_TOKEN and USER_TOKEN != 'your_actual_token_here')}")
    print(f"   Cloud ID provided: {bool(CLOUD_ID and CLOUD_ID != 'your_actual_cloud_id_here')}")
    
    async with httpx.AsyncClient(timeout=30.0) as client:
        try:
            response = await client.post(
                "http://localhost:8000/chat",
                json=request_data
            )
            
            print(f"\n📊 Response Status: {response.status_code}")
            
            if response.status_code == 200:
                result = response.json()
                print("✅ Request successful!")
                print(f"   Tool executed: {result.get('tool_executed', False)}")
                print(f"   Response preview: {str(result.get('response', ''))[:100]}...")
                
                if result.get('tool_executed'):
                    print("🎯 HTTP MCP call was successful!")
                else:
                    print("ℹ️  No tool was executed")
                    
            else:
                print("❌ Request failed")
                print(f"   Error: {response.text}")
                
        except Exception as e:
            print(f"❌ Request error: {e}")

async def test_without_auth():
    """Test the /chat endpoint without authentication."""
    
    print("\n🔓 Testing Chat API without authentication")
    print("=" * 50)
    
    request_data = {
        "message": "Hello, are you working?",
        "session_id": "no-auth-test"
    }
    
    async with httpx.AsyncClient(timeout=30.0) as client:
        try:
            response = await client.post(
                "http://localhost:8000/chat",
                json=request_data
            )
            
            print(f"📊 Response Status: {response.status_code}")
            
            if response.status_code == 200:
                result = response.json()
                print("✅ Request successful!")
                print(f"   Response: {result.get('response', '')[:100]}...")
            else:
                print("❌ Request failed")
                print(f"   Error: {response.text}")
                
        except Exception as e:
            print(f"❌ Request error: {e}")

async def main():
    """Run the tests."""
    
    print("🚀 OAuth MCP Testing")
    print("=" * 50)
    
    if USER_TOKEN == "your_actual_token_here":
        print("⚠️  Using placeholder token - update USER_TOKEN for real authentication")
    
    # Test 1: With authentication
    await test_oauth_chat()
    
    # Test 2: Without authentication
    await test_without_auth()
    
    print("\n✅ Tests completed!")

if __name__ == "__main__":
    asyncio.run(main()) 