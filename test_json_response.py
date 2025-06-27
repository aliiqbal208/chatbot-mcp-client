#!/usr/bin/env python3
"""
Test script to demonstrate JSON vs Natural Language response formats.
"""

import requests
import json

API_BASE_URL = "http://localhost:8000"

def test_response_formats():
    """Test both natural and JSON response formats."""
    
    print("Testing Response Formats")
    print("=" * 50)
    
    # Test message that will trigger a tool
    test_message = "Get my JIRA user profile"
    session_id = "test-formats"
    
    print(f"Test message: '{test_message}'\n")
    
    # Test 1: Natural Language Response (default)
    print("1. Natural Language Response (default):")
    print("-" * 40)
    
    request_natural = {
        "message": test_message,
        "session_id": session_id,
        "response_format": "natural"  # or omit this field
    }
    
    try:
        response = requests.post(f"{API_BASE_URL}/chat", json=request_natural, timeout=30)
        if response.status_code == 200:
            result = response.json()
            print(f"Tool executed: {result['tool_executed']}")
            print(f"Response type: {type(result['response'])}")
            print(f"Response: {result['response'][:200]}...")
            print()
        else:
            print(f"Error: {response.status_code} - {response.text}")
            return
    except requests.exceptions.RequestException as e:
        print(f"Connection error: {e}")
        return
    
    # Test 2: JSON Response
    print("2. JSON Response:")
    print("-" * 40)
    
    request_json = {
        "message": test_message,
        "session_id": session_id + "-json",
        "response_format": "json"
    }
    
    try:
        response = requests.post(f"{API_BASE_URL}/chat", json=request_json, timeout=30)
        if response.status_code == 200:
            result = response.json()
            print(f"Tool executed: {result['tool_executed']}")
            print(f"Response type: {type(result['response'])}")
            print(f"Response (formatted):")
            print(json.dumps(result['response'], indent=2))
            print()
        else:
            print(f"Error: {response.status_code} - {response.text}")
    except requests.exceptions.RequestException as e:
        print(f"Connection error: {e}")
    
    print("=" * 50)
    print("Summary:")
    print("- response_format='natural' (default): Returns human-readable text")
    print("- response_format='json': Returns structured JSON data")
    print("- Both formats include the raw tool_result in the response")

if __name__ == "__main__":
    test_response_formats() 