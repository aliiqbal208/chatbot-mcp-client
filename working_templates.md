# 🎯 WORKING JIRA CURL TEMPLATES

## 📋 Your Project Information

From your successful API call, these are your exact project details:

| **Project Key** | **Project Name** | **Type**      | **URL** |
|----------------|------------------|---------------|---------|
| **ABSDEVS**     | ABS Devs        | Service Desk  | https://thefreetest.atlassian.net |
| **JT**          | Jira test       | Software      | https://thefreetest.atlassian.net |
| **TES**         | Testing         | Software      | https://thefreetest.atlassian.net |

## 🔧 Fix for 413 Error

The **413 Payload Too Large** error suggests your server is sending too much context to the LLM. Here are solutions:

### Option 1: Check Server Configuration
```bash
# Check if your server has context/history limiting
grep -r "max.*context\|max.*tokens\|truncate" *.py
```

### Option 2: Restart Server with Fresh State
```bash
# Kill all processes and restart
pkill -f "python.*run_api.py"
python run_api.py &
```

### Option 3: Use Direct Tool Calls (Bypass LLM)
Instead of natural language, use direct JSON tool calls to avoid LLM payload limits.

## ✅ WORKING CURL TEMPLATES

### 1. **List All Projects** (Working)
```bash
curl -X POST 'http://localhost:8002/chat' \
--header 'Content-Type: application/json' \
--data '{
    "message": "List all projects",
    "session_id": "projects-'$(date +%s)'",
    "auth_token": "YOUR_TOKEN_HERE",
    "cloud_id": "db05bdde-5560-489b-81e7-76e048657d3d"
}'
```

### 2. **Get Issues from TES Project** (Use Correct Key)
```bash
curl -X POST 'http://localhost:8002/chat' \
--header 'Content-Type: application/json' \
--data '{
    "message": "{\"tool\": \"oauth_jira_get_issues\", \"arguments\": {\"project_key\": \"TES\"}}",
    "session_id": "tes-issues-'$(date +%s)'",
    "auth_token": "YOUR_TOKEN_HERE",
    "cloud_id": "db05bdde-5560-489b-81e7-76e048657d3d"
}'
```

### 3. **Get Issues from ABSDEVS Project**
```bash
curl -X POST 'http://localhost:8002/chat' \
--header 'Content-Type: application/json' \
--data '{
    "message": "{\"tool\": \"oauth_jira_get_issues\", \"arguments\": {\"project_key\": \"ABSDEVS\"}}",
    "session_id": "abs-issues-'$(date +%s)'",
    "auth_token": "YOUR_TOKEN_HERE",
    "cloud_id": "db05bdde-5560-489b-81e7-76e048657d3d"
}'
```

### 4. **Create Issue in TES Project** (If MCP Server Works)
```bash
curl -X POST 'http://localhost:8002/chat' \
--header 'Content-Type: application/json' \
--data '{
    "message": "{\"tool\": \"jira_create_issue\", \"arguments\": {\"project_key\": \"TES\", \"summary\": \"Test Issue\", \"issue_type\": \"Task\", \"description\": \"Test description\"}}",
    "session_id": "create-'$(date +%s)'",
    "auth_token": "YOUR_TOKEN_HERE",
    "cloud_id": "db05bdde-5560-489b-81e7-76e048657d3d"
}'
```

## 🚨 CRITICAL: Use Exact Project Keys

**NEVER use:**
- `"ABS Devs"` (with spaces)
- `"Testing"` (project name)
- `"Jira test"` (project name)

**ALWAYS use:**
- `"ABSDEVS"` ✅
- `"TES"` ✅
- `"JT"` ✅

## 🔍 Troubleshooting Steps

### Step 1: Test Server Health
```bash
curl -X GET 'http://localhost:8002/health'
```

### Step 2: Test with Minimal Message
```bash
curl -X POST 'http://localhost:8002/chat' \
--header 'Content-Type: application/json' \
--data '{
    "message": "hi",
    "session_id": "test-'$(date +%s)'",
    "auth_token": "YOUR_TOKEN_HERE",
    "cloud_id": "db05bdde-5560-489b-81e7-76e048657d3d"
}'
```

### Step 3: Check Available Tools
```bash
curl -X GET 'http://localhost:8002/tools'
```

## 💡 Next Steps

1. **Copy your working OAuth token** from the successful project list call
2. **Use exact project keys**: `ABSDEVS`, `TES`, or `JT`
3. **Always use fresh session IDs**: `session-$(date +%s)`
4. **If 413 persists**: Check server logs for context size limits

## 📝 Your Working Template

Replace `YOUR_TOKEN_HERE` with your actual token:

```bash
curl -X POST 'http://localhost:8002/chat' \
--header 'Content-Type: application/json' \
--data '{
    "message": "YOUR_NATURAL_LANGUAGE_OR_TOOL_CALL",
    "session_id": "unique-'$(date +%s)'",
    "auth_token": "eyJraWQiOiJhdXRoLmF0bGFzc2lhbi5jb20tQUNDRVNTLTk0ZTczYTkwLTUxYWQtNGFjMS1hOWFjLWU4NGUwNDVjNDU3ZCIsImFsZyI6IlJTMjU2In0.eyJqdGkiOiI5MjY5ZDIxZi1mNjJiLTQyNWQtYjEzOC0yYjNiZDliZTczNDQiLCJzdWIiOiI1ZTk0MTM4MTdiYzA2ODBjMmNhNGU0NDAiLCJuYmYiOjE3NTA5MjM0OTEsImlzcyI6Imh0dHBzOi8vYXV0aC5hdGxhc3NpYW4uY29tIiwiaWF0IjoxNzUwOTIzNDkxLCJleHAiOjE3NTA5MjcwOTEsImF1ZCI6Ikw3aWpjbm1vcEpMNWZuVTRsRE4ydHV6UU9TdU9OMVVkIiwiaHR0cHM6Ly9pZC5hdGxhc3NpYW4uY29tL3VqdCI6IjMwNDEzN2NjLTcyNmItNDE4MC04ZTk1LTVlZTEyNzZlMjM3OCIsImh0dHBzOi8vaWQuYXRsYXNzaWFuLmNvbS9zZXNzaW9uX2lkIjoiNGViMjE4MzUtNGMzYS00YTUyLWI3NDEtYWQ0NWM5ZjAzMTY3IiwiaHR0cHM6Ly9pZC5hdGxhc3NpYW4uY29tL2F0bF90b2tlbl90eXBlIjoiQUNDRVNTIiwiaHR0cHM6Ly9hdGxhc3NpYW4uY29tL29hdXRoQ2xpZW50SWQiOiJMN2lqY25tb3BKTDVmblU0bEROMnR1elFPU3VPTjFVZCIsImh0dHBzOi8vaWQuYXRsYXNzaWFuLmNvbS9yZWZyZXNoX2NoYWluX2lkIjoiTDdpamNubW9wSkw1Zm5VNGxETjJ0dXpRT1N1T04xVWQtNWU5NDEzODE3YmMwNjgwYzJjYTRlNDQwLTdmMGM5MTFmLWNhZGItNGMxYS04ZmI4LTA5YTYzMDIyZTk1MyIsImh0dHBzOi8vYXRsYXNzaWFuLmNvbS9maXJzdFBhcnR5IjpmYWxzZSwiaHR0cHM6Ly9hdGxhc3NpYW4uY29tL3ZlcmlmaWVkIjp0cnVlLCJzY29wZSI6Im1hbmFnZTpqaXJhLWNvbmZpZ3VyYXRpb24gb2ZmbGluZV9hY2Nlc3MgcmVhZDpib2FyZC1zY29wZS5hZG1pbjpqaXJhLXNvZnR3YXJlIHJlYWQ6Ym9hcmQtc2NvcGU6amlyYS1zb2Z0d2FyZSByZWFkOmlzc3VlLWRldGFpbHM6amlyYSByZWFkOmlzc3VlLWV2ZW50OmppcmEgcmVhZDpqaXJhLXVzZXIgcmVhZDpqaXJhLXdvcmsgcmVhZDpqcWw6amlyYSByZWFkOm1lIHJlYWQ6cHJvamVjdC5mZWF0dXJlOmppcmEgcmVhZDpwcm9qZWN0OmppcmEgcmVhZDpzcHJpbnQ6amlyYS1zb2Z0d2FyZSB3cml0ZTpqaXJhLXdvcmsiLCJodHRwczovL2F0bGFzc2lhbi5jb20vc3lzdGVtQWNjb3VudEVtYWlsIjoiZmNhMGUxNjItODE4MC00NGEyLThlMDgtZGM5MjY3MzhjOGU1QGNvbm5lY3QuYXRsYXNzaWFuLmNvbSIsImh0dHBzOi8vYXRsYXNzaWFuLmNvbS9lbWFpbERvbWFpbiI6ImFydGh1ci5kaWdpdGFsIiwiaHR0cHM6Ly9pZC5hdGxhc3NpYW4uY29tL3Byb2Nlc3NSZWdpb24iOiJ1cy1lYXN0LTEiLCJodHRwczovL2lkLmF0bGFzc2lhbi5jb20vcnRpIjoiYTMzMDcxNTUtNDc1OC00ZjMzLWFhMzYtMzViMmMzNjVkY2E3IiwiaHR0cHM6Ly9hdGxhc3NpYW4uY29tLzNsbyI6dHJ1ZSwiaHR0cHM6Ly9pZC5hdGxhc3NpYW4uY29tL3ZlcmlmaWVkIjp0cnVlLCJodHRwczovL2F0bGFzc2lhbi5jb20vc3lzdGVtQWNjb3VudEVtYWlsRG9tYWluIjoiY29ubmVjdC5hdGxhc3NpYW4uY29tIiwiY2xpZW50X2lkIjoiTDdpamNubW9wSkw1Zm5VNGxETjJ0dXpRT1N1T04xVWQiLCJodHRwczovL2F0bGFzc2lhbi5jb20vc3lzdGVtQWNjb3VudElkIjoiNzEyMDIwOjU3OWM4ZWI4LWVmYWMtNDJkYi1iZDY3LWVkNzQ3MjUyYzZkNiJ9.jjmsnjA1trDzL5o06imNp7_u0m_Wi8rEf-3C8AlqiZGiIkG-6Ojx_VY3ozL9KDw2iVJw1o1Y5WOBO6xhVnbM_-5C80qqBIGFgNfWDZCk29fGiVVM7S_hkYh_9wqH81xBn2nTeFP7f9-a8irJJq9QbwtpUYpqJHRz71Bur0CkI44fV0cMXCn9dFtW2WHXOAmAy6KYoMl1sBhCHVFCbayMOoeh5vCv6WORCtxeyvwaVtjzgJ--TCUJA-o5ZnPKD0mtEXoJC7VBA1U62EpD0mnqoRpfYS6HgW1FbS1QkJSNuDAo0tzMtO-2GzhhJfvFTB6CPYyVahtlnBIrdUpNzvV0VQ",
    "cloud_id": "db05bdde-5560-489b-81e7-76e048657d3d"
}'
``` 