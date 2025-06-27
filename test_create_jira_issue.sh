#!/bin/bash

# Test script for creating JIRA issues
# Based on the user's OAuth credentials and project setup

echo "🎯 Testing JIRA Issue Creation"
echo "================================"

# OAuth credentials from user's Postman request
AUTH_TOKEN="eyJraWQiOiJhdXRoLmF0bGFzc2lhbi5jb20tQUNDRVNTLTk0ZTczYTkwLTUxYWQtNGFjMS1hOWFjLWU4NGUwNDVjNDU3ZCIsImFsZyI6IlJTMjU2In0.eyJqdGkiOiJkYmYzMmM1YS02OTgxLTQ3NmItYjA3ZC0xMGU1ZThjOWZlZTMiLCJzdWIiOiI1ZTk0MTM4MTdiYzA2ODBjMmNhNGU0NDAiLCJuYmYiOjE3NTA5MTcyNjksImlzcyI6Imh0dHBzOi8vYXV0aC5hdGxhc3NpYW4uY29tIiwiaWF0IjoxNzUwOTE3MjY5LCJleHAiOjE3NTA5MjA4NjksImF1ZCI6Ikw3aWpjbm1vcEpMNWZuVTRsRE4ydHV6UU9TdU9OMVVkIiwiaHR0cHM6Ly9pZC5hdGxhc3NpYW4uY29tL3Nlc3Npb25faWQiOiI0ZWIyMTgzNS00YzNhLTRhNTItYjc0MS1hZDQ1YzlmMDMxNjciLCJodHRwczovL2lkLmF0bGFzc2lhbi5jb20vcmVmcmVzaF9jaGFpbl9pZCI6Ikw3aWpjbm1vcEpMNWZuVTRsRE4ydHV6UU9TdU9OMVVkLTVlOTQxMzgxN2JjMDY4MGMyY2E0ZTQ0MC1iYTgwYTQ1Yy04NzkyLTQwYzMtYmQ3Yy03OGU0Yzk3NjA0YjQiLCJodHRwczovL2lkLmF0bGFzc2lhbi5jb20vdWp0IjoiYzU3MGZmMTctMDdiMC00YjJkLWIzMzEtMDE1Mzc5ZDU1Y2VkIiwiaHR0cHM6Ly9pZC5hdGxhc3NpYW4uY29tL2F0bF90b2tlbl90eXBlIjoiQUNDRVNTIiwiaHR0cHM6Ly9hdGxhc3NpYW4uY29tL29hdXRoQ2xpZW50SWQiOiJMN2lqY25tb3BKTDVmblU0bEROMnR1elFPU3VPTjFVZCIsImh0dHBzOi8vYXRsYXNzaWFuLmNvbS9maXJzdFBhcnR5IjpmYWxzZSwiaHR0cHM6Ly9hdGxhc3NpYW4uY29tL3ZlcmlmaWVkIjp0cnVlLCJzY29wZSI6Im1hbmFnZTpqaXJhLWNvbmZpZ3VyYXRpb24gb2ZmbGluZV9hY2Nlc3MgcmVhZDpib2FyZC1zY29wZS5hZG1pbjpqaXJhLXNvZnR3YXJlIHJlYWQ6Ym9hcmQtc2NvcGU6amlyYS1zb2Z0d2FyZSByZWFkOmlzc3VlLWRldGFpbHM6amlyYSByZWFkOmlzc3VlLWV2ZW50OmppcmEgcmVhZDpqaXJhLXVzZXIgcmVhZDpqaXJhLXdvcmsgcmVhZDpqcWw6amlyYSByZWFkOm1lIHJlYWQ6cHJvamVjdC5mZWF0dXJlOmppcmEgcmVhZDpwcm9qZWN0OmppcmEgcmVhZDpzcHJpbnQ6amlyYS1zb2Z0d2FyZSB3cml0ZTpqaXJhLXdvcmsiLCJodHRwczovL2F0bGFzc2lhbi5jb20vc3lzdGVtQWNjb3VudEVtYWlsIjoiZmNhMGUxNjItODE4MC00NGEyLThlMDgtZGM5MjY3MzhjOGU1QGNvbm5lY3QuYXRsYXNzaWFuLmNvbSIsImh0dHBzOi8vYXRsYXNzaWFuLmNvbS9lbWFpbERvbWFpbiI6ImFydGh1ci5kaWdpdGFsIiwiaHR0cHM6Ly9pZC5hdGxhc3NpYW4uY29tL3Byb2Nlc3NSZWdpb24iOiJ1cy1lYXN0LTEiLCJodHRwczovL2F0bGFzc2lhbi5jb20vM2xvIjp0cnVlLCJodHRwczovL2lkLmF0bGFzc2lhbi5jb20vdmVyaWZpZWQiOnRydWUsImh0dHBzOi8vaWQuYXRsYXNzaWFuLmNvbS9ydGkiOiI2YjQ0NGQ0Zi0zNGJkLTRhMzEtOTE3YS1lN2NkOGI2Yjc1ZGEiLCJodHRwczovL2F0bGFzc2lhbi5jb20vc3lzdGVtQWNjb3VudEVtYWlsRG9tYWluIjoiY29ubmVjdC5hdGxhc3NpYW4uY29tIiwiY2xpZW50X2lkIjoiTDdpamNubW9wSkw1Zm5VNGxETjJ0dXpRT1N1T04xVWQiLCJodHRwczovL2F0bGFzc2lhbi5jb20vc3lzdGVtQWNjb3VudElkIjoiNzEyMDIwOjU3OWM4ZWI4LWVmYWMtNDJkYi1iZDY3LWVkNzQ3MjUyYzZkNiJ9.ant2f1G-mSeV1gELd-mMayngFz4zt7oCBxtFJJ3pUrGKbByjuSpsn4FDSNgmOKnB-HrryJ1dHT-AruevlxIG-pzlRk48ChYOptEOuON0Dm_FLxCdw-O4xbmKuIYjh3PHILdvavVAzr7D8knzd56boF3aO8QG8X7T6sxzPJvYTIoy11iQwLofJs7zyihxnTAOI856HxXTX1J7uFnNsM4mEIobbT3aJo27aReMNhxmKLmZFITnvCEk7gEpcRUz36UqsesHYX12J9yFWEEToy9_1cN8PWXbvyFcAkDERtdFugsRFthfWyTJUS1E-_IYxR6A15840SVuv9FBmtuXZvaV5Q"
CLOUD_ID="db05bdde-5560-489b-81e7-76e048657d3d"
API_BASE="http://localhost:8000"

echo ""
echo "🔧 Test 1: Natural Language Request for Issue Creation"
echo "------------------------------------------------------"
echo "This should trigger the traditional MCP jira_create_issue tool"
echo ""

curl -X POST "${API_BASE}/chat" \
--header 'Content-Type: application/json' \
--data "{
    \"message\": \"Create a new task issue in project ABSDEVS with summary 'Client Demo Setup' and description 'Prepare demo environment for upcoming client presentation'\",
    \"session_id\": \"test-create-issue\",
    \"auth_token\": \"${AUTH_TOKEN}\",
    \"cloud_id\": \"${CLOUD_ID}\"
}" | jq '.'

echo ""
echo "🎯 Test 2: Direct OAuth Tool Call (will redirect to MCP)"
echo "--------------------------------------------------------"
echo "This tests the oauth_jira_create_issue tool (placeholder implementation)"
echo ""

curl -X POST "${API_BASE}/chat" \
--header 'Content-Type: application/json' \
--data "{
    \"message\": \"Use oauth_jira_create_issue tool to create issue in ABSDEVS\",
    \"session_id\": \"test-oauth-create\",
    \"auth_token\": \"${AUTH_TOKEN}\",
    \"cloud_id\": \"${CLOUD_ID}\"
}" | jq '.'

echo ""
echo "🚀 Test 3: JSON Tool Call Format"
echo "--------------------------------"
echo "Direct JSON tool call for issue creation"
echo ""

curl -X POST "${API_BASE}/chat" \
--header 'Content-Type: application/json' \
--data "{
    \"message\": \"{\\\"tool\\\": \\\"jira_create_issue\\\", \\\"arguments\\\": {\\\"project_key\\\": \\\"ABSDEVS\\\", \\\"summary\\\": \\\"Client Demo Preparation\\\", \\\"issue_type\\\": \\\"Task\\\", \\\"description\\\": \\\"Set up demo environment and prepare presentation materials for the upcoming client demo\\\"}}\",
    \"session_id\": \"test-json-create\",
    \"auth_token\": \"${AUTH_TOKEN}\",
    \"cloud_id\": \"${CLOUD_ID}\"
}" | jq '.'

echo ""
echo "📋 Test 4: Complex Issue Creation with Components"
echo "------------------------------------------------"
echo "Create issue with additional fields and components"
echo ""

curl -X POST "${API_BASE}/chat" \
--header 'Content-Type: application/json' \
--data "{
    \"message\": \"Create a Bug issue in ABSDEVS project with summary 'Demo Environment Issue' and description 'Fix authentication problems in demo environment' and assign it to Frontend component\",
    \"session_id\": \"test-complex-create\",
    \"auth_token\": \"${AUTH_TOKEN}\",
    \"cloud_id\": \"${CLOUD_ID}\"
}" | jq '.'

echo ""
echo "🔍 Test 5: Check Available Tools"
echo "-------------------------------"
echo "Verify all JIRA tools are available"
echo ""

curl -X GET "${API_BASE}/tools" | jq '.[] | select(.name | contains("jira")) | {name: .name, description: .description}'

echo ""
echo "✅ Test 6: Check Projects (to verify OAuth is working)"
echo "----------------------------------------------------"
echo "Verify OAuth authentication works by listing projects"
echo ""

curl -X POST "${API_BASE}/chat" \
--header 'Content-Type: application/json' \
--data "{
    \"message\": \"List all JIRA projects\",
    \"session_id\": \"test-projects\",
    \"auth_token\": \"${AUTH_TOKEN}\",
    \"cloud_id\": \"${CLOUD_ID}\"
}" | jq '.'

echo ""
echo "🎉 All tests completed!"
echo "======================="
echo ""
echo "📝 Expected Behavior:"
echo "- Tests 1, 3, 4: Should use traditional MCP jira_create_issue tool"
echo "- Test 2: Should show placeholder message redirecting to MCP tool"  
echo "- Test 5: Should show all available JIRA tools (OAuth + MCP)"
echo "- Test 6: Should successfully list projects using OAuth"
echo ""
echo "💡 Note: Issue creation may require the MCP Atlassian server to be running"
echo "   and properly configured. OAuth tools for creation are placeholders that"
echo "   redirect to traditional MCP tools for complex operations." 