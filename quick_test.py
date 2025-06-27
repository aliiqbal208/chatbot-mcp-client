#!/usr/bin/env python3
"""
Quick test for the MCP Chatbot API - specifically for JIRA functionality.
"""

import requests
import json
import time

API_BASE_URL = "http://localhost:8000"

def test_api():
    """Quick test of the API."""
    
    # Wait a moment for the API to be ready
    print("Testing API...")
    
    # 1. Health check
    try:
        response = requests.get(f"{API_BASE_URL}/health", timeout=10)
        print(f"Health check: {response.status_code}")
        if response.status_code == 200:
            health = response.json()
            print(f"  Status: {health.get('status')}")
            print(f"  Chatbot initialized: {health.get('chatbot_initialized')}")
        else:
            print(f"  Error: {response.text}")
            return
    except requests.exceptions.RequestException as e:
        print(f"Connection error: {e}")
        print("Make sure the API server is running on http://localhost:8000")
        return
    
    print()
    
    # 2. Test simple chat
    print("Testing simple chat...")
    chat_request = {
        "message": "Hello, are you working?",
        "session_id": "test-session"
    }
    
    response = requests.post(f"{API_BASE_URL}/chat", json=chat_request, timeout=30)
    if response.status_code == 200:
        result = response.json()
        print(f"✓ Simple chat works")
        print(f"  Response: {result['response'][:100]}...")
        print(f"  Tool executed: {result['tool_executed']}")
    else:
        print(f"✗ Simple chat failed: {response.status_code} - {response.text}")
        return
    
    print()
    
    # 3. Test JIRA project list
    print("Testing JIRA project listing...")
    chat_request = {
        "message": "List all available JIRA projects",
        "session_id": "test-session"
    }
    
    response = requests.post(f"{API_BASE_URL}/chat", json=chat_request, timeout=30)
    if response.status_code == 200:
        result = response.json()
        print(f"✓ JIRA project listing")
        print(f"  Tool executed: {result['tool_executed']}")
        print(f"  Response: {result['response'][:200]}...")
        if result['tool_result']:
            print(f"  Raw tool result available: {type(result['tool_result'])}")
    else:
        print(f"✗ JIRA project listing failed: {response.status_code} - {response.text}")
    
    print()
    
    # 4. Test JIRA issues for specific project
    print("Testing JIRA issues for ABSDEVS project...")
    chat_request = {
        "message": "Get all issues from the ABSDEVS project",
        "session_id": "test-session"
    }
    
    response = requests.post(f"{API_BASE_URL}/chat", json=chat_request, timeout=30)
    if response.status_code == 200:
        result = response.json()
        print(f"✓ JIRA issues query")
        print(f"  Tool executed: {result['tool_executed']}")
        print(f"  Response: {result['response'][:200]}...")
        if result['tool_result']:
            print(f"  Raw tool result available: {type(result['tool_result'])}")
    else:
        print(f"✗ JIRA issues query failed: {response.status_code} - {response.text}")

if __name__ == "__main__":
    test_api() 