#!/bin/bash

echo "🔍 JIRA Access Diagnostic Script"
echo "================================"
echo ""

# Your credentials
OAUTH_TOKEN="eyJraWQiOiJhdXRoLmF0bGFzc2lhbi5jb20tQUNDRVNTLTk0ZTczYTkwLTUxYWQtNGFjMS1hOWFjLWU4NGUwNDVjNDU3ZCIsImFsZyI6IlJTMjU2In0.eyJqdGkiOiJkYmYzMmM1YS02OTgxLTQ3NmItYjA3ZC0xMGU1ZThjOWZlZTMiLCJzdWIiOiI1ZTk0MTM4MTdiYzA2ODBjMmNhNGU0NDAiLCJuYmYiOjE3NTA5MTcyNjksImlzcyI6Imh0dHBzOi8vYXV0aC5hdGxhc3NpYW4uY29tIiwiaWF0IjoxNzUwOTE3MjY5LCJleHAiOjE3NTA5MjA4NjksImF1ZCI6Ikw3aWpjbm1vcEpMNWZuVTRsRE4ydHV6UU9TdU9OMVVkIiwiaHR0cHM6Ly9pZC5hdGxhc3NpYW4uY29tL3Nlc3Npb25faWQiOiI0ZWIyMTgzNS00YzNhLTRhNTItYjc0MS1hZDQ1YzlmMDMxNjciLCJodHRwczovL2lkLmF0bGFzc2lhbi5jb20vcmVmcmVzaF9jaGFpbl9pZCI6Ikw3aWpjbm1vcEpMNWZuVTRsRE4ydHV6UU9TdU9OMVVkLTVlOTQxMzgxN2JjMDY4MGMyY2E0ZTQ0MC1iYTgwYTQ1Yy04NzkyLTQwYzMtYmQ3Yy03OGU0Yzk3NjA0YjQiLCJodHRwczovL2lkLmF0bGFzc2lhbi5jb20vdWp0IjoiYzU3MGZmMTctMDdiMC00YjJkLWIzMzEtMDE1Mzc5ZDU1Y2VkIiwiaHR0cHM6Ly9pZC5hdGxhc3NpYW4uY29tL2F0bF90b2tlbl90eXBlIjoiQUNDRVNTIiwiaHR0cHM6Ly9hdGxhc3NpYW4uY29tL29hdXRoQ2xpZW50SWQiOiJMN2lqY25tb3BKTDVmblU0bEROMnR1elFPU3VPTjFVZCIsImh0dHBzOi8vYXRsYXNzaWFuLmNvbS9maXJzdFBhcnR5IjpmYWxzZSwiaHR0cHM6Ly9hdGxhc3NpYW4uY29tL3ZlcmlmaWVkIjp0cnVlLCJzY29wZSI6Im1hbmFnZTpqaXJhLWNvbmZpZ3VyYXRpb24gb2ZmbGluZV9hY2Nlc3MgcmVhZDpib2FyZC1zY29wZS5hZG1pbjpqaXJhLXNvZnR3YXJlIHJlYWQ6Ym9hcmQtc2NvcGU6amlyYS1zb2Z0d2FyZSByZWFkOmlzc3VlLWRldGFpbHM6amlyYSByZWFkOmlzc3VlLWV2ZW50OmppcmEgcmVhZDpqaXJhLXVzZXIgcmVhZDpqaXJhLXdvcmsgcmVhZDpqcWw6amlyYSByZWFkOm1lIHJlYWQ6cHJvamVjdC5mZWF0dXJlOmppcmEgcmVhZDpwcm9qZWN0OmppcmEgcmVhZDpzcHJpbnQ6amlyYS1zb2Z0d2FyZSB3cml0ZTpqaXJhLXdvcmsiLCJodHRwczovL2F0bGFzc2lhbi5jb20vc3lzdGVtQWNjb3VudEVtYWlsIjoiZmNhMGUxNjItODE4MC00NGEyLThlMDgtZGM5MjY3MzhjOGU1QGNvbm5lY3QuYXRsYXNzaWFuLmNvbSIsImh0dHBzOi8vYXRsYXNzaWFuLmNvbS9lbWFpbERvbWFpbiI6ImFydGh1ci5kaWdpdGFsIiwiaHR0cHM6Ly9pZC5hdGxhc3NpYW4uY29tL3Byb2Nlc3NSZWdpb24iOiJ1cy1lYXN0LTEiLCJodHRwczovL2F0bGFzc2lhbi5jb20vM2xvIjp0cnVlLCJodHRwczovL2lkLmF0bGFzc2lhbi5jb20vdmVyaWZpZWQiOnRydWUsImh0dHBzOi8vaWQuYXRsYXNzaWFuLmNvbS9ydGkiOiI2YjQ0NGQ0Zi0zNGJkLTRhMzEtOTE3YS1lN2NkOGI2Yjc1ZGEiLCJodHRwczovL2F0bGFzc2lhbi5jb20vc3lzdGVtQWNjb3VudEVtYWlsRG9tYWluIjoiY29ubmVjdC5hdGxhc3NpYW4uY29tIiwiY2xpZW50X2lkIjoiTDdpamNubW9wSkw1Zm5VNGxETjJ0dXpRT1N1T04xVWQiLCJodHRwczovL2F0bGFzc2lhbi5jb20vc3lzdGVtQWNjb3VudElkIjoiNzEyMDIwOjU3OWM4ZWI4LWVmYWMtNDJkYi1iZDY3LWVkNzQ3MjUyYzZkNiJ9.ant2f1G-mSeV1gELd-mMayngFz4zt7oCBxtFJJ3pUrGKbByjuSpsn4FDSNgmOKnB-HrryJ1dHT-AruevlxIG-pzlRk48ChYOptEOuON0Dm_FLxCdw-O4xbmKuIYjh3PHILdvavVAzr7D8knzd56boF3aO8QG8X7T6sxzPJvYTIoy11iQwLofJs7zyihxnTAOI856HxXTX1J7uFnNsM4mEIobbT3aJo27aReMNhxmKLmZFITnvCEk7gEpcRUz36UqsesHYX12J9yFWEEToy9_1cN8PWXbvyFcAkDERtdFugsRFthfWyTJUS1E-_IYxR6A15840SVuv9FBmtuXZvaV5Q"
CLOUD_ID="db05bdde-5560-489b-81e7-76e048657d3d"
API_TOKEN="ATATT3xFfGF0b_2yszoATWwmmeyf-romqIjEkrFEXQDnlMoqOPlVWxMS-DleAbPr4Bj8xeOULTS1nG8k1v_wg3l3D4koRt4Og02Tue2ThdHLNtjinJ1kekgwE91Q-5Lmb9rKpBqZi8KvnnxjpLkxDONIMK656aogW76ZD3FhgGPml4lAharloRQ=CE63BF34"
USERNAME="muhammad.ali@arthur.digital"

echo "🧪 Test 1: OAuth Token Access to ABSDEVS Instance"
echo "------------------------------------------------"
echo "Testing: https://api.atlassian.com/ex/jira/${CLOUD_ID}/rest/api/2/myself"
echo ""

curl -s -w "HTTP Status: %{http_code}\n" \
  -H "Authorization: Bearer ${OAUTH_TOKEN}" \
  -H "Accept: application/json" \
  "https://api.atlassian.com/ex/jira/${CLOUD_ID}/rest/api/2/myself" | jq '.' 2>/dev/null || echo "Failed to parse JSON"

echo ""
echo "🧪 Test 2: Direct JIRA API Access with API Token"
echo "-----------------------------------------------"
echo "Testing: https://absdevs.atlassian.net/rest/api/2/myself"
echo ""

curl -s -w "HTTP Status: %{http_code}\n" \
  -u "${USERNAME}:${API_TOKEN}" \
  -H "Accept: application/json" \
  "https://absdevs.atlassian.net/rest/api/2/myself" | jq '.' 2>/dev/null || echo "Failed to parse JSON"

echo ""
echo "🧪 Test 3: List Projects with OAuth"
echo "-----------------------------------"
echo "Testing: https://api.atlassian.com/ex/jira/${CLOUD_ID}/rest/api/2/project"
echo ""

curl -s -w "HTTP Status: %{http_code}\n" \
  -H "Authorization: Bearer ${OAUTH_TOKEN}" \
  -H "Accept: application/json" \
  "https://api.atlassian.com/ex/jira/${CLOUD_ID}/rest/api/2/project" | jq '.' 2>/dev/null || echo "Failed to parse JSON"

echo ""
echo "🧪 Test 4: List Projects with API Token"
echo "--------------------------------------"
echo "Testing: https://absdevs.atlassian.net/rest/api/2/project"
echo ""

curl -s -w "HTTP Status: %{http_code}\n" \
  -u "${USERNAME}:${API_TOKEN}" \
  -H "Accept: application/json" \
  "https://absdevs.atlassian.net/rest/api/2/project" | jq '.' 2>/dev/null || echo "Failed to parse JSON"

echo ""
echo "🧪 Test 5: Test Issue Creation with API Token"
echo "--------------------------------------------"
echo "Testing issue creation directly..."
echo ""

curl -s -w "HTTP Status: %{http_code}\n" \
  -X POST \
  -u "${USERNAME}:${API_TOKEN}" \
  -H "Accept: application/json" \
  -H "Content-Type: application/json" \
  -d '{
    "fields": {
      "project": {"key": "ABSDEVS"},
      "summary": "Test Issue from API - '$(date '+%Y-%m-%d %H:%M')'",
      "description": "This is a test issue created directly via JIRA REST API to verify connectivity.",
      "issuetype": {"name": "Task"}
    }
  }' \
  "https://absdevs.atlassian.net/rest/api/2/issue/" | jq '.' 2>/dev/null || echo "Failed to parse JSON"

echo ""
echo "✅ Diagnostic Complete!"
echo "======================"
echo ""
echo "📊 Analysis:"
echo "- If OAuth tests (1,3) fail with 401: Token doesn't have access to ABSDEVS instance"
echo "- If API Token tests (2,4,5) succeed: Use API Token for MCP server"
echo "- If Test 5 succeeds: Issue creation works - problem is with MCP server loading" 