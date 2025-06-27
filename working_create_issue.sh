#!/bin/bash

# Working JIRA Issue Creation Curl Command
# This uses the traditional MCP jira_create_issue tool pathway

echo "🚀 Creating JIRA Issue via Traditional MCP Tool"
echo "=============================================="

# Using your OAuth credentials
AUTH_TOKEN="eyJraWQiOiJhdXRoLmF0bGFzc2lhbi5jb20tQUNDRVNTLTk0ZTczYTkwLTUxYWQtNGFjMS1hOWFjLWU4NGUwNDVjNDU3ZCIsImFsZyI6IlJTMjU2In0.eyJqdGkiOiJkYmYzMmM1YS02OTgxLTQ3NmItYjA3ZC0xMGU1ZThjOWZlZTMiLCJzdWIiOiI1ZTk0MTM4MTdiYzA2ODBjMmNhNGU0NDAiLCJuYmYiOjE3NTA5MTcyNjksImlzcyI6Imh0dHBzOi8vYXV0aC5hdGxhc3NpYW4uY29tIiwiaWF0IjoxNzUwOTE3MjY5LCJleHAiOjE3NTA5MjA4NjksImF1ZCI6Ikw3aWpjbm1vcEpMNWZuVTRsRE4ydHV6UU9TdU9OMVVkIiwiaHR0cHM6Ly9pZC5hdGxhc3NpYW4uY29tL3Nlc3Npb25faWQiOiI0ZWIyMTgzNS00YzNhLTRhNTItYjc0MS1hZDQ1YzlmMDMxNjciLCJodHRwczovL2lkLmF0bGFzc2lhbi5jb20vcmVmcmVzaF9jaGFpbl9pZCI6Ikw3aWpjbm1vcEpMNWZuVTRsRE4ydHV6UU9TdU9OMVVkLTVlOTQxMzgxN2JjMDY4MGMyY2E0ZTQ0MC1iYTgwYTQ1Yy04NzkyLTQwYzMtYmQ3Yy03OGU0Yzk3NjA0YjQiLCJodHRwczovL2lkLmF0bGFzc2lhbi5jb20vdWp0IjoiYzU3MGZmMTctMDdiMC00YjJkLWIzMzEtMDE1Mzc5ZDU1Y2VkIiwiaHR0cHM6Ly9pZC5hdGxhc3NpYW4uY29tL2F0bF90b2tlbl90eXBlIjoiQUNDRVNTIiwiaHR0cHM6Ly9hdGxhc3NpYW4uY29tL29hdXRoQ2xpZW50SWQiOiJMN2lqY25tb3BKTDVmblU0bEROMnR1elFPU3VPTjFVZCIsImh0dHBzOi8vYXRsYXNzaWFuLmNvbS9maXJzdFBhcnR5IjpmYWxzZSwiaHR0cHM6Ly9hdGxhc3NpYW4uY29tL3ZlcmlmaWVkIjp0cnVlLCJzY29wZSI6Im1hbmFnZTpqaXJhLWNvbmZpZ3VyYXRpb24gb2ZmbGluZV9hY2Nlc3MgcmVhZDpib2FyZC1zY29wZS5hZG1pbjpqaXJhLXNvZnR3YXJlIHJlYWQ6Ym9hcmQtc2NvcGU6amlyYS1zb2Z0d2FyZSByZWFkOmlzc3VlLWRldGFpbHM6amlyYSByZWFkOmlzc3VlLWV2ZW50OmppcmEgcmVhZDpqaXJhLXVzZXIgcmVhZDpqaXJhLXdvcmsgcmVhZDpqcWw6amlyYSByZWFkOm1lIHJlYWQ6cHJvamVjdC5mZWF0dXJlOmppcmEgcmVhZDpwcm9qZWN0OmppcmEgcmVhZDpzcHJpbnQ6amlyYS1zb2Z0d2FyZSB3cml0ZTpqaXJhLXdvcmsiLCJodHRwczovL2F0bGFzc2lhbi5jb20vc3lzdGVtQWNjb3VudEVtYWlsIjoiZmNhMGUxNjItODE4MC00NGEyLThlMDgtZGM5MjY3MzhjOGU1QGNvbm5lY3QuYXRsYXNzaWFuLmNvbSIsImh0dHBzOi8vYXRsYXNzaWFuLmNvbS9lbWFpbERvbWFpbiI6ImFydGh1ci5kaWdpdGFsIiwiaHR0cHM6Ly9pZC5hdGxhc3NpYW4uY29tL3Byb2Nlc3NSZWdpb24iOiJ1cy1lYXN0LTEiLCJodHRwczovL2F0bGFzc2lhbi5jb20vM2xvIjp0cnVlLCJodHRwczovL2lkLmF0bGFzc2lhbi5jb20vdmVyaWZpZWQiOnRydWUsImh0dHBzOi8vaWQuYXRsYXNzaWFuLmNvbS9ydGkiOiI2YjQ0NGQ0Zi0zNGJkLTRhMzEtOTE3YS1lN2NkOGI2Yjc1ZGEiLCJodHRwczovL2F0bGFzc2lhbi5jb20vc3lzdGVtQWNjb3VudEVtYWlsRG9tYWluIjoiY29ubmVjdC5hdGxhc3NpYW4uY29tIiwiY2xpZW50X2lkIjoiTDdpamNubW9wSkw1Zm5VNGxETjJ0dXpRT1N1T04xVWQiLCJodHRwczovL2F0bGFzc2lhbi5jb20vc3lzdGVtQWNjb3VudElkIjoiNzEyMDIwOjU3OWM4ZWI4LWVmYWMtNDJkYi1iZDY3LWVkNzQ3MjUyYzZkNiJ9.ant2f1G-mSeV1gELd-mMayngFz4zt7oCBxtFJJ3pUrGKbByjuSpsn4FDSNgmOKnB-HrryJ1dHT-AruevlxIG-pzlRk48ChYOptEOuON0Dm_FLxCdw-O4xbmKuIYjh3PHILdvavVAzr7D8knzd56boF3aO8QG8X7T6sxzPJvYTIoy11iQwLofJs7zyihxnTAOI856HxXTX1J7uFnNsM4mEIobbT3aJo27aReMNhxmKLmZFITnvCEk7gEpcRUz36UqsesHYX12J9yFWEEToy9_1cN8PWXbvyFcAkDERtdFugsRFthfWyTJUS1E-_IYxR6A15840SVuv9FBmtuXZvaV5Q"
CLOUD_ID="db05bdde-5560-489b-81e7-76e048657d3d"

echo "📋 Method 1: Direct JSON Tool Call (Recommended)"
echo "-----------------------------------------------"
echo "This directly calls the MCP jira_create_issue tool"
echo ""

curl -X POST 'http://localhost:8000/chat' \
--header 'Content-Type: application/json' \
--data "{
    \"message\": \"{\\\"tool\\\": \\\"jira_create_issue\\\", \\\"arguments\\\": {\\\"project_key\\\": \\\"ABSDEVS\\\", \\\"summary\\\": \\\"Client Demo Preparation - $(date '+%Y-%m-%d %H:%M')\\\", \\\"issue_type\\\": \\\"Task\\\", \\\"description\\\": \\\"Set up demo environment and prepare presentation materials for the upcoming client demo. Created via API test.\\\"}}\",
    \"session_id\": \"create-issue-$(date +%s)\",
    \"auth_token\": \"${AUTH_TOKEN}\",
    \"cloud_id\": \"${CLOUD_ID}\"
}" | jq '.'

echo ""
echo "📝 Method 2: Natural Language (Alternative)"
echo "------------------------------------------"
echo "Let the LLM choose the tool automatically"
echo ""

curl -X POST 'http://localhost:8000/chat' \
--header 'Content-Type: application/json' \
--data "{
    \"message\": \"Please create a new Task issue in the ABSDEVS project. Use the summary 'Client Demo Setup - $(date '+%m/%d %H:%M')' and description 'Prepare demo environment for client presentation. This includes setting up authentication, preparing test data, and ensuring all features work properly.'\",
    \"session_id\": \"natural-create-$(date +%s)\",
    \"auth_token\": \"${AUTH_TOKEN}\",
    \"cloud_id\": \"${CLOUD_ID}\"
}" | jq '.'

echo ""
echo "✅ Issue Creation Attempts Complete!"
echo "==================================="
echo ""
echo "💡 Expected Results:"
echo ""
echo "🎯 If MCP Atlassian Server is Running:"
echo "   - Should create actual JIRA issues"
echo "   - Will return issue keys (e.g., ABSDEVS-123)"
echo "   - Issues will appear in your JIRA instance"
echo ""
echo "⚠️  If MCP Atlassian Server is NOT Running:"
echo "   - Will show 'Tool not found on any MCP server' error"
echo "   - No actual issues will be created"
echo "   - You'll need to start the MCP server first"
echo ""
echo "🔧 To Start MCP Atlassian Server:"
echo "   - Check your servers_config.json"
echo "   - Ensure mcp-atlassian server is configured"
echo "   - Run: python run_api.py (should start all configured servers)"
echo ""
echo "📊 Your OAuth Token Scope Includes:"
echo "   - manage:jira-configuration"
echo "   - write:jira-work"
echo "   - This should allow issue creation!" 