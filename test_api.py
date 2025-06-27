#!/usr/bin/env python3
"""
Test client for the MCP Chatbot HTTP API.
"""

import requests
import json

API_BASE_URL = "http://localhost:8000"

def test_chat_api():
    """Test the chat API endpoint."""
    
    # Test health check
    print("Testing health check...")
    response = requests.get(f"{API_BASE_URL}/health")
    print(f"Health check: {response.json()}")
    print()
    
    # Test chat endpoint
    print("Testing chat endpoint...")
    
    # Example 1: Simple question
    chat_request = {
        "message": "Hello, how are you?",
        "session_id": "test-session-1"
    }
    
    response = requests.post(f"{API_BASE_URL}/chat", json=chat_request)
    if response.status_code == 200:
        result = response.json()
        print(f"User: {chat_request['message']}")
        print(f"Bot: {result['response']}")
        print(f"Tool executed: {result['tool_executed']}")
        print()
    else:
        print(f"Error: {response.status_code} - {response.text}")
        return
    
    # Example 2: JIRA tool request
    chat_request = {
        "message": "List all tickets in the ABS DEVS project",
        "session_id": "test-session-1"
    }
    
    response = requests.post(f"{API_BASE_URL}/chat", json=chat_request)
    if response.status_code == 200:
        result = response.json()
        print(f"User: {chat_request['message']}")
        print(f"Bot: {result['response']}")
        print(f"Tool executed: {result['tool_executed']}")
        if result['tool_result']:
            print(f"Tool result: {json.dumps(result['tool_result'], indent=2)}")
        print()
    else:
        print(f"Error: {response.status_code} - {response.text}")

def interactive_chat():
    """Interactive chat session with the API."""
    session_id = "interactive-session"
    
    print("Interactive Chat Session")
    print("Type 'quit' to exit")
    print("-" * 40)
    
    while True:
        user_input = input("You: ").strip()
        if user_input.lower() in ['quit', 'exit']:
            break
            
        chat_request = {
            "message": user_input,
            "session_id": session_id
        }
        
        try:
            response = requests.post(f"{API_BASE_URL}/chat", json=chat_request)
            if response.status_code == 200:
                result = response.json()
                print(f"Bot: {result['response']}")
                if result['tool_executed']:
                    print(f"[Tool was executed: {result['tool_executed']}]")
                print()
            else:
                print(f"Error: {response.status_code} - {response.text}")
                break
        except requests.exceptions.ConnectionError:
            print("Error: Could not connect to the API server. Make sure it's running on http://localhost:8000")
            break

if __name__ == "__main__":
    import sys
    
    if len(sys.argv) > 1 and sys.argv[1] == "interactive":
        interactive_chat()
    else:
        test_chat_api() 