#!/usr/bin/env python3
"""
Test specifically for getting JIRA tickets.
"""

import requests
import json

API_BASE_URL = "http://localhost:8000"

def test_jira_tickets():
    """Test getting JIRA tickets for ABSDEVS project."""
    
    print("Testing JIRA Tickets Retrieval")
    print("=" * 50)
    
    # Test the exact request that was failing
    request_data = {
        "message": "List all JIRA project ABS Devs tickets.",
        "session_id": "my-session"
    }
    
    print(f"Request: {json.dumps(request_data, indent=2)}")
    print()
    
    try:
        response = requests.post(f"{API_BASE_URL}/chat", json=request_data, timeout=30)
        
        if response.status_code == 200:
            result = response.json()
            
            print(f"Response Status: {response.status_code}")
            print(f"Tool Executed: {result['tool_executed']}")
            print(f"Session ID: {result['session_id']}")
            print()
            
            if result['tool_executed']:
                print("✅ SUCCESS: Tool was executed!")
                print(f"Response Type: {type(result['response'])}")
                
                if isinstance(result['response'], str):
                    print(f"Response (first 300 chars): {result['response'][:300]}...")
                else:
                    print(f"Response: {json.dumps(result['response'], indent=2)}")
                
                print()
                print("Raw Tool Result:")
                if result['tool_result']:
                    print(json.dumps(result['tool_result'], indent=2))
                else:
                    print("None")
                    
            else:
                print("❌ FAILED: Tool was not executed")
                print(f"Raw response: {result['response']}")
                
        else:
            print(f"❌ HTTP Error: {response.status_code}")
            print(f"Response: {response.text}")
            
    except requests.exceptions.RequestException as e:
        print(f"❌ Connection Error: {e}")
        print("Make sure the API server is running on http://localhost:8000")
    
    print("\n" + "=" * 50)
    
    # Also test with JSON response format
    print("Testing with JSON response format...")
    
    request_json = {
        "message": "List all JIRA project ABS Devs tickets.",
        "session_id": "my-session-json",
        "response_format": "json"
    }
    
    try:
        response = requests.post(f"{API_BASE_URL}/chat", json=request_json, timeout=30)
        
        if response.status_code == 200:
            result = response.json()
            
            print(f"Tool Executed: {result['tool_executed']}")
            
            if result['tool_executed']:
                print("✅ JSON Format Response:")
                print(json.dumps(result['response'], indent=2))
            else:
                print("❌ Tool not executed in JSON format either")
                
        else:
            print(f"❌ HTTP Error: {response.status_code}")
            
    except requests.exceptions.RequestException as e:
        print(f"❌ Connection Error: {e}")

if __name__ == "__main__":
    test_jira_tickets() 