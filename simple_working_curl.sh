#!/bin/bash

echo "🎯 SIMPLE WORKING CURL - Natural Language JIRA"
echo "============================================="
echo ""

# Your working OAuth token
AUTH_TOKEN="eyJraWQiOiJhdXRoLmF0bGFzc2lhbi5jb20tQUNDRVNTLTk0ZTczYTkwLTUxYWQtNGFjMS1hOWFjLWU4NGUwNDVjNDU3ZCIsImFsZyI6IlJTMjU2In0.eyJqdGkiOiJkYmYzMmM1YS02OTgxLTQ3NmItYjA3ZC0xMGU1ZThjOWZlZTMiLCJzdWIiOiI1ZTk0MTM4MTdiYzA2ODBjMmNhNGU0NDAiLCJuYmYiOjE3NTA5MTcyNjksImlzcyI6Imh0dHBzOi8vYXV0aC5hdGxhc3NpYW4uY29tIiwiaWF0IjoxNzUwOTE3MjY5LCJleHAiOjE3NTA5MjA4NjksImF1ZCI6Ikw3aWpjbm1vcEpMNWZuVTRsRE4ydHV6UU9TdU9OMVVkIiwiaHR0cHM6Ly9pZC5hdGxhc3NpYW4uY29tL3Nlc3Npb25faWQiOiI0ZWIyMTgzNS00YzNhLTRhNTItYjc0MS1hZDQ1YzlmMDMxNjciLCJodHRwczovL2lkLmF0bGFzc2lhbi5jb20vcmVmcmVzaF9jaGFpbl9pZCI6Ikw3aWpjbm1vcEpMNWZuVTRsRE4ydHV6UU9TdU9OMVVkLTVlOTQxMzgxN2JjMDY4MGMyY2E0ZTQ0MC1iYTgwYTQ1Yy04NzkyLTQwYzMtYmQ3Yy03OGU0Yzk3NjA0YjQiLCJodHRwczovL2lkLmF0bGFzc2lhbi5jb20vdWp0IjoiYzU3MGZmMTctMDdiMC00YjJkLWIzMzEtMDE1Mzc5ZDU1Y2VkIiwiaHR0cHM6Ly9pZC5hdGxhc3NpYW4uY29tL2F0bF90b2tlbl90eXBlIjoiQUNDRVNTIiwiaHR0cHM6Ly9hdGxhc3NpYW4uY29tL29hdXRoQ2xpZW50SWQiOiJMN2lqY25tb3BKTDVmblU0bEROMnR1elFPU3VPTjFVZCIsImh0dHBzOi8vYXRsYXNzaWFuLmNvbS9maXJzdFBhcnR5IjpmYWxzZSwiaHR0cHM6Ly9hdGxhc3NpYW4uY29tL3ZlcmlmaWVkIjp0cnVlLCJzY29wZSI6Im1hbmFnZTpqaXJhLWNvbmZpZ3VyYXRpb24gb2ZmbGluZV9hY2Nlc3MgcmVhZDpib2FyZC1zY29wZS5hZG1pbjpqaXJhLXNvZnR3YXJlIHJlYWQ6Ym9hcmQtc2NvcGU6amlyYS1zb2Z0d2FyZSByZWFkOmlzc3VlLWRldGFpbHM6amlyYSByZWFkOmlzc3VlLWV2ZW50OmppcmEgcmVhZDpqaXJhLXVzZXIgcmVhZDpqaXJhLXdvcmsgcmVhZDpqcWw6amlyYSByZWFkOm1lIHJlYWQ6cHJvamVjdC5mZWF0dXJlOmppcmEgcmVhZDpwcm9qZWN0OmppcmEgcmVhZDpzcHJpbnQ6amlyYS1zb2Z0d2FyZSB3cml0ZTpqaXJhLXdvcmsiLCJodHRwczovL2F0bGFzc2lhbi5jb20vc3lzdGVtQWNjb3VudEVtYWlsIjoiZmNhMGUxNjItODE4MC00NGEyLThlMDgtZGM5MjY3MzhjOGU1QGNvbm5lY3QuYXRsYXNzaWFuLmNvbSIsImh0dHBzOi8vYXRsYXNzaWFuLmNvbS9lbWFpbERvbWFpbiI6ImFydGh1ci5kaWdpdGFsIiwiaHR0cHM6Ly9pZC5hdGxhc3NpYW4uY29tL3Byb2Nlc3NSZWdpb24iOiJ1cy1lYXN0LTEiLCJodHRwczovL2F0bGFzc2lhbi5jb20vM2xvIjp0cnVlLCJodHRwczovL2lkLmF0bGFzc2lhbi5jb20vdmVyaWZpZWQiOnRydWUsImh0dHBzOi8vaWQuYXRsYXNzaWFuLmNvbS9ydGkiOiI2YjQ0NGQ0Zi0zNGJkLTRhMzEtOTE3YS1lN2NkOGI2Yjc1ZGEiLCJodHRwczovL2F0bGFzc2lhbi5jb20vc3lzdGVtQWNjb3VudEVtYWlsRG9tYWluIjoiY29ubmVjdC5hdGxhc3NpYW4uY29tIiwiY2xpZW50X2lkIjoiTDdpamNubW9wSkw1Zm5VNGxETjJ0dXpRT1N1T04xVWQiLCJodHRwczovL2F0bGFzc2lhbi5jb20vc3lzdGVtQWNjb3VudElkIjoiNzEyMDIwOjU3OWM4ZWI4LWVmYWMtNDJkYi1iZDY3LWVkNzQ3MjUyYzZkNiJ9.ant2f1G-mSeV1gELd-mMayngFz4zt7oCBxtFJJ3pUrGKbByjuSpsn4FDSNgmOKnB-HrryJ1dHT-AruevlxIG-pzlRk48ChYOptEOuON0Dm_FLxCdw-O4xbmKuIYjh3PHILdvavVAzr7D8knzd56boF3aO8QG8X7T6sxzPJvYTIoy11iQwLofJs7zyihxnTAOI856HxXTX1J7uFnNsM4mEIobbT3aJo27aReMNhxmKLmZFITnvCEk7gEpcRUz36UqsesHYX12J9yFWEEToy9_1cN8PWXbvyFcAkDERtdFugsRFthfWyTJUS1E-_IYxR6A15840SVuv9FBmtuXZvaV5Q"
CLOUD_ID="db05bdde-5560-489b-81e7-76e048657d3d"

echo "📋 Working JIRA Operations (OAuth-only)"
echo ""

echo "🔍 1. Show all available projects"
echo "---------------------------------"
curl -X POST 'http://localhost:8000/chat' \
--header 'Content-Type: application/json' \
--data '{
    "message": "Show me all available JIRA projects",
    "session_id": "projects-'$(date +%s)'",
    "auth_token": "'$AUTH_TOKEN'",
    "cloud_id": "'$CLOUD_ID'"
}' | jq '.response'

echo ""
echo "🎫 2. Get issues from a project"
echo "-------------------------------"
curl -X POST 'http://localhost:8000/chat' \
--header 'Content-Type: application/json' \
--data '{
    "message": "Show me all issues in the ABSDEVS project",
    "session_id": "issues-'$(date +%s)'",
    "auth_token": "'$AUTH_TOKEN'",
    "cloud_id": "'$CLOUD_ID'"
}' | jq '.response'

echo ""
echo "👤 3. Get user information"
echo "-------------------------"
curl -X POST 'http://localhost:8000/chat' \
--header 'Content-Type: application/json' \
--data '{
    "message": "Show me my JIRA user information",
    "session_id": "user-'$(date +%s)'",
    "auth_token": "'$AUTH_TOKEN'",
    "cloud_id": "'$CLOUD_ID'"
}' | jq '.response'

echo ""
echo "✅ Working OAuth Operations Complete!"
echo "====================================="
echo ""
echo "📝 Simple Template for Natural Language JIRA:"
echo ""
echo 'curl -X POST '\''http://localhost:8000/chat'\'' \'
echo '--header '\''Content-Type: application/json'\'' \'
echo '--data '\''{'
echo '    "message": "YOUR_REQUEST_HERE",'
echo '    "session_id": "unique-id",'
echo '    "auth_token": "'$AUTH_TOKEN'",'
echo '    "cloud_id": "'$CLOUD_ID'"'
echo '}'\'''
echo ""
echo "🎯 Try these natural language requests:"
echo "- 'Show me all issues in project ABSDEVS'"
echo "- 'List all projects I have access to'"
echo "- 'Get my user information'"
echo ""
echo "⚠️  Note: Issue CREATION requires the MCP Atlassian server to be running"
echo "   The OAuth tools can only READ data, not create/modify issues" 