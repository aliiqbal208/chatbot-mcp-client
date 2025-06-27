import utils.http_session
import asyncio
import json
import logging
import os
import shutil
from contextlib import AsyncExitStack
from typing import Any, Dict, List, Optional

import aiohttp
import httpx
from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException
from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client
from mcp.client.streamable_http import streamablehttp_client
from pydantic import BaseModel

# Configure logging
logging.basicConfig(
    level=logging.INFO, format="%(asctime)s - %(levelname)s - %(message)s"
)


class ChatRequest(BaseModel):
    message: str
    session_id: Optional[str] = None
    response_format: Optional[str] = "natural"  # "natural" or "json"
    # New authentication fields for multi-cloud OAuth
    auth_token: Optional[str] = None
    cloud_id: Optional[str] = None


class ChatResponse(BaseModel):
    response: Any  # Can be string or dict/object for JSON responses
    session_id: str
    tool_executed: bool = False
    tool_result: Optional[Any] = None


class Configuration:
    """Manages configuration and environment variables for the MCP client."""

    def __init__(self) -> None:
        """Initialize configuration with environment variables."""
        self.load_env()
        print("open api LLM_API_KEY",os.getenv("LLM_API_KEY"))
        self.api_key = os.getenv("LLM_API_KEY")

    @staticmethod
    def load_env() -> None:
        """Load environment variables from .env file."""
        load_dotenv()

    @staticmethod
    def load_config(file_path: str) -> dict[str, Any]:
        """Load server configuration from JSON file.

        Args:
            file_path: Path to the JSON configuration file.

        Returns:
            Dict containing server configuration.

        Raises:
            FileNotFoundError: If configuration file doesn't exist.
            JSONDecodeError: If configuration file is invalid JSON.
        """
        with open(file_path, "r") as f:
            return json.load(f)

    @property
    def llm_api_key(self) -> str:
        """Get the LLM API key.

        Returns:
            The API key as a string.

        Raises:
            ValueError: If the API key is not found in environment variables.
        """
        if not self.api_key:
            raise ValueError("LLM_API_KEY not found in environment variables")
        return self.api_key


class Server:
    """Manages MCP server connections and tool execution."""

    def __init__(self, name: str, config: dict[str, Any], auth_token: Optional[str] = None, cloud_id: Optional[str] = None) -> None:
        self.name: str = name
        self.config: dict[str, Any] = config
        self.auth_token: Optional[str] = auth_token
        self.cloud_id: Optional[str] = cloud_id
        self.stdio_context: Any | None = None
        self.session: ClientSession | None = None
        self._cleanup_lock: asyncio.Lock = asyncio.Lock()
        self.exit_stack: AsyncExitStack = AsyncExitStack()

    async def initialize(self) -> None:
        """Initialize the server connection."""
        # Check if this is an HTTP MCP server or stdio server
        if "url" in self.config:
            # HTTP MCP server - use streamablehttp_client
            await self._initialize_http_server()
        else:
            # Traditional stdio server
            await self._initialize_stdio_server()

    async def _initialize_http_server(self) -> None:
        """Initialize HTTP-based MCP server connection with authentication."""
        try:
            url = self.config["url"]
            headers = {}
            
            # Add authentication headers if provided
            if self.auth_token:
                headers["Authorization"] = f"Bearer {self.auth_token}"
            if self.cloud_id:
                headers["X-Atlassian-Cloud-Id"] = self.cloud_id
            
            # Add any additional headers from config
            if "headers" in self.config:
                headers.update(self.config["headers"])
            
            logging.info(f"Connecting to HTTP MCP server at {url} with headers: {list(headers.keys())}")
            
            # Use streamablehttp_client for HTTP connections
            http_transport = await self.exit_stack.enter_async_context(
                streamablehttp_client(url, headers=headers)
            )
            read, write, _ = http_transport
            session = await self.exit_stack.enter_async_context(
                ClientSession(read, write)
            )
            await session.initialize()
            self.session = session
            
        except Exception as e:
            logging.error(f"Error initializing HTTP server {self.name}: {e}")
            await self.cleanup()
            raise

    async def _initialize_stdio_server(self) -> None:
        """Initialize traditional stdio-based MCP server connection."""
        command = (
            shutil.which("npx")
            if self.config["command"] == "npx"
            else self.config["command"]
        )
        if command is None:
            raise ValueError("The command must be a valid string and cannot be None.")

        server_params = StdioServerParameters(
            command=command,
            args=self.config["args"],
            env={**os.environ, **self.config["env"]}
            if self.config.get("env")
            else None,
        )
        try:
            stdio_transport = await self.exit_stack.enter_async_context(
                stdio_client(server_params)
            )
            read, write = stdio_transport
            session = await self.exit_stack.enter_async_context(
                ClientSession(read, write)
            )
            await session.initialize()
            self.session = session
        except Exception as e:
            logging.error(f"Error initializing stdio server {self.name}: {e}")
            await self.cleanup()
            raise

    async def list_tools(self) -> list[Any]:
        """List available tools from the server.

        Returns:
            A list of available tools.

        Raises:
            RuntimeError: If the server is not initialized.
        """
        if not self.session:
            raise RuntimeError(f"Server {self.name} not initialized")

        tools_response = await self.session.list_tools()
        tools = []

        for item in tools_response:
            if isinstance(item, tuple) and item[0] == "tools":
                tools.extend(
                    Tool(tool.name, tool.description, tool.inputSchema, getattr(tool, 'title', None))
                    for tool in item[1]
                )

        return tools

    async def execute_tool(
        self,
        tool_name: str,
        arguments: dict[str, Any],
        retries: int = 2,
        delay: float = 1.0,
    ) -> Any:
        """Execute a tool with retry mechanism.

        Args:
            tool_name: Name of the tool to execute.
            arguments: Tool arguments.
            retries: Number of retry attempts.
            delay: Delay between retries in seconds.

        Returns:
            Tool execution result.

        Raises:
            RuntimeError: If server is not initialized.
            Exception: If tool execution fails after all retries.
        """
        if not self.session:
            raise RuntimeError(f"Server {self.name} not initialized")

        # Log tool call details
        logging.info(f"🔧 TOOL CALL - Server: {self.name}, Tool: {tool_name}")
        logging.info(f"📝 TOOL PARAMS - {tool_name}: {json.dumps(arguments, indent=2)}")

        attempt = 0
        while attempt < retries:
            try:
                logging.info(f"Executing {tool_name}...")
                result = await self.session.call_tool(tool_name, arguments)
                logging.info(f"✅ TOOL SUCCESS - {tool_name} executed successfully")
                return result

            except Exception as e:
                attempt += 1
                logging.warning(
                    f"Error executing tool: {e}. Attempt {attempt} of {retries}."
                )
                if attempt < retries:
                    logging.info(f"Retrying in {delay} seconds...")
                    await asyncio.sleep(delay)
                else:
                    logging.error("Max retries reached. Failing.")
                    raise

    async def cleanup(self) -> None:
        """Clean up server resources."""
        async with self._cleanup_lock:
            try:
                await self.exit_stack.aclose()
                self.session = None
                self.stdio_context = None
            except Exception as e:
                logging.error(f"Error during cleanup of server {self.name}: {e}")


class Tool:
    """Represents a tool with its properties and formatting."""

    def __init__(
        self,
        name: str,
        description: str,
        input_schema: dict[str, Any],
        title: str | None = None,
    ) -> None:
        self.name: str = name
        self.title: str | None = title
        self.description: str = description
        self.input_schema: dict[str, Any] = input_schema

    def format_for_llm(self) -> str:
        """Format tool information for LLM consumption.

        Returns:
            A formatted string describing the tool.
        """
        # Create a more detailed description including parameters
        params_info = ""
        if "properties" in self.input_schema:
            params = []
            for param_name, param_info in self.input_schema["properties"].items():
                param_type = param_info.get("type", "unknown")
                param_desc = param_info.get("description", "")
                required = param_name in self.input_schema.get("required", [])
                req_marker = " (required)" if required else " (optional)"
                params.append(f"  - {param_name} ({param_type}){req_marker}: {param_desc}")
            if params:
                params_info = f"\n  Parameters:\n" + "\n".join(params)

        return f"Tool: {self.name}\n  Description: {self.description}{params_info}\n"


class LLMClient:
    """Manages communication with the LLM provider."""

    def __init__(self, api_key: str) -> None:
        self.api_key: str = api_key
        self.model: str = os.getenv("OPENAI_MODEL", "gpt-4o-mini")

    def get_response(self, messages: list[dict[str, str]]) -> str:
        """Get a response from the LLM.

        Args:
            messages: A list of message dictionaries.

        Returns:
            The LLM's response as a string.

        Raises:
            httpx.RequestError: If the request to the LLM fails.
        """
        url = "https://api.openai.com/v1/chat/completions"

        headers = {
            "Content-Type": "application/json",
            "Authorization": f"Bearer {self.api_key}",
        }
        payload = {
            "messages": messages,
            "model": self.model,
            "temperature": 0.7,
            "max_tokens": 4096,
            "top_p": 1,
            "stream": False,
            "stop": None,
        }

        try:
            with httpx.Client(timeout=30.0) as client:  # Increased timeout to 30 seconds
                response = client.post(url, headers=headers, json=payload)
                response.raise_for_status()
                data = response.json()
                return data["choices"][0]["message"]["content"]

        except httpx.RequestError as e:
            error_message = f"Error getting LLM response: {str(e)}"
            logging.error(error_message)

            if isinstance(e, httpx.HTTPStatusError):
                status_code = e.response.status_code
                logging.error(f"Status code: {status_code}")
                logging.error(f"Response details: {e.response.text}")

            raise HTTPException(status_code=500, detail=f"OpenAI API error: {error_message}")


class ChatSession:
    """Manages individual chat interactions for HTTP requests."""

    def __init__(self, servers: list[Server], llm_client: LLMClient) -> None:
        self.servers: list[Server] = servers
        self.llm_client: LLMClient = llm_client
        self.tools_description: str = ""
        self.system_message: str = ""

    async def initialize(self) -> None:
        """Initialize servers and prepare system message."""
        for server in self.servers:
            try:
                await server.initialize()
            except Exception as e:
                logging.error(f"Failed to initialize server: {e}")
                raise HTTPException(status_code=500, detail=f"Server initialization failed: {e}")

        all_tools = []
        for server in self.servers:
            tools = await server.list_tools()
            all_tools.extend(tools)

        self.tools_description = "\n".join([tool.format_for_llm() for tool in all_tools])

        self.system_message = (
            "You are a helpful assistant with access to these tools:\n\n"
            f"{self.tools_description}\n"
            "Choose the appropriate tool based on the user's question. "
            "If no tool is needed, reply directly.\n\n"
            "TOOL USAGE GUIDELINES:\n"
            "- For getting tickets/issues from a project: Use 'jira_get_project_issues' with project_key\n"
            "- For searching across projects: Use 'jira_search' with JQL query\n"
            "- For getting user info: Use 'jira_get_user_profile'\n"
            "- For specific issue details: Use 'jira_get_issue'\n\n"
            "IMPORTANT PROJECT KEYS:\n"
            "- 'ABS Devs' or 'ABS DEVS' project = project_key 'ABSDEVS'\n"
            "- 'Testing' project = project_key 'TES'\n"
            "- Always use the exact project key, not abbreviated versions\n\n"
            "CRITICAL INSTRUCTION: When you need to use a tool, respond with EXACTLY this JSON format and ABSOLUTELY NOTHING ELSE:\n"
            "{\n"
            '    "tool": "tool-name",\n'
            '    "arguments": {\n'
            '        "argument-name": "value"\n'
            "    }\n"
            "}\n\n"
            "STRICT RULES FOR TOOL CALLS:\n"
            "- NO explanatory text like 'To list tickets...' or 'We need to use...'\n" 
            "- NO introductory sentences\n"
            "- NO markdown code blocks (```)\n"
            "- NO additional formatting\n"
            "- START your response immediately with { and end with }\n"
            "- ONLY pure JSON when calling tools\n\n"
            "After I provide the tool's response, THEN provide a natural, conversational response that:\n"
            "1. Transforms the raw data into helpful information\n"
            "2. Keeps responses concise but informative\n"
            "3. Focuses on the most relevant information\n"
            "4. Uses appropriate context from the user's question\n"
            "5. Avoids simply repeating the raw data\n\n"
            "Use only the tools that are explicitly defined above."
        )

    async def process_llm_response(self, llm_response: str) -> tuple[str, bool, Any]:
        """Process the LLM response and execute tools if needed.

        Args:
            llm_response: The response from the LLM.

        Returns:
            Tuple of (response_text, tool_executed, tool_result)
        """
        import re

        # Try multiple approaches to extract JSON from the response
        json_str = None
        
        # Approach 1: Try parsing the entire response as JSON
        try:
            tool_call = json.loads(llm_response.strip())
            if "tool" in tool_call and "arguments" in tool_call:
                json_str = llm_response.strip()
        except json.JSONDecodeError:
            pass
        
        if not json_str:
            # Approach 2: Extract JSON from markdown code blocks
            code_block_pattern = r'```(?:json)?\s*(\{[^`]*"tool"[^`]*"arguments"[^`]*\})\s*```'
            code_block_match = re.search(code_block_pattern, llm_response, re.DOTALL)
            
            if code_block_match:
                json_str = code_block_match.group(1).strip()
        
        if not json_str:
            # Approach 3: Extract JSON from mixed text using brace counting
            # Find any opening brace that might start a tool call
            tool_start = llm_response.find('"tool"')
            if tool_start != -1:
                # Look backwards for the opening brace
                brace_start = llm_response.rfind('{', 0, tool_start)
                if brace_start != -1:
                    # Count braces to find the matching closing brace
                    brace_count = 0
                    end_pos = brace_start
                    for i, char in enumerate(llm_response[brace_start:]):
                        if char == '{':
                            brace_count += 1
                        elif char == '}':
                            brace_count -= 1
                            if brace_count == 0:
                                end_pos = brace_start + i + 1
                                break
                    
                    if end_pos > brace_start:
                        potential_json = llm_response[brace_start:end_pos].strip()
                        # Verify it contains both "tool" and "arguments"
                        if '"tool"' in potential_json and '"arguments"' in potential_json:
                            json_str = potential_json
        
        if not json_str:
            # Approach 4: Look for any JSON-like structure that might be a tool call
            broad_pattern = r'\{[^{}]*?"tool"[^{}]*?\}'
            broad_match = re.search(broad_pattern, llm_response, re.DOTALL)
            if broad_match:
                # Try to extract a larger JSON object that might contain arguments
                start = broad_match.start()
                brace_count = 0
                end = start
                for i, char in enumerate(llm_response[start:]):
                    if char == '{':
                        brace_count += 1
                    elif char == '}':
                        brace_count -= 1
                        if brace_count == 0:
                            end = start + i + 1
                            break
                
                if end > start:
                    json_str = llm_response[start:end].strip()
        
        if json_str:
            try:
                tool_call = json.loads(json_str)
                if "tool" in tool_call and "arguments" in tool_call:
                    logging.info(f"Executing tool: {tool_call['tool']}")
                    logging.info(f"With arguments: {tool_call['arguments']}")

                    for server in self.servers:
                        tools = await server.list_tools()
                        if any(tool.name == tool_call["tool"] for tool in tools):
                            try:
                                result = await server.execute_tool(
                                    tool_call["tool"], tool_call["arguments"]
                                )
                                return f"Tool execution result: {result}", True, result
                            except Exception as e:
                                error_msg = f"Error executing tool: {str(e)}"
                                logging.error(error_msg)
                                return error_msg, True, None

                    return f"No server found with tool: {tool_call['tool']}", True, None
            except json.JSONDecodeError:
                logging.warning("Found JSON-like pattern but couldn't parse it")
        
        # If no valid JSON tool call found, try parsing the entire response as JSON
        try:
            tool_call = json.loads(llm_response)
            if "tool" in tool_call and "arguments" in tool_call:
                logging.info(f"Executing tool: {tool_call['tool']}")
                logging.info(f"With arguments: {tool_call['arguments']}")

                for server in self.servers:
                    tools = await server.list_tools()
                    if any(tool.name == tool_call["tool"] for tool in tools):
                        try:
                            result = await server.execute_tool(
                                tool_call["tool"], tool_call["arguments"]
                            )
                            return f"Tool execution result: {result}", True, result
                        except Exception as e:
                            error_msg = f"Error executing tool: {str(e)}"
                            logging.error(error_msg)
                            return error_msg, True, None

                return f"No server found with tool: {tool_call['tool']}", True, None
        except json.JSONDecodeError:
            pass
            
        return llm_response, False, None

    async def process_message(self, message: str, conversation_history: List[Dict[str, str]] = None, response_format: str = "natural") -> ChatResponse:
        """Process a single message and return response.

        Args:
            message: User's input message
            conversation_history: Previous conversation messages

        Returns:
            ChatResponse object with the response
        """
        if conversation_history is None:
            conversation_history = []

        # Build message history
        messages = [{"role": "system", "content": self.system_message}]
        messages.extend(conversation_history)
        messages.append({"role": "user", "content": message})

        try:
            # Get LLM response
            llm_response = self.llm_client.get_response(messages)
            logging.info(f"LLM Response: {llm_response}")

            # Process for tool execution
            result, tool_executed, tool_result = await self.process_llm_response(llm_response)

            if tool_executed and result != llm_response:
                # Tool was executed
                if response_format == "json" and tool_result is not None:
                    # Return raw JSON result if requested
                    # Extract JSON from MCP response format
                    json_response = "No data returned"
                    
                    # Convert tool_result to JSON-serializable format
                    serializable_tool_result = None
                    try:
                        if hasattr(tool_result, '__dict__'):
                            # Convert object to dict
                            serializable_tool_result = tool_result.__dict__
                        else:
                            serializable_tool_result = tool_result
                    except:
                        serializable_tool_result = str(tool_result)
                    
                    # Extract clean JSON from MCP response
                    if isinstance(tool_result, dict) and "content" in tool_result:
                        content = tool_result["content"]
                        if isinstance(content, list) and len(content) > 0:
                            if content[0].get("type") == "text":
                                try:
                                    json_response = json.loads(content[0]["text"])
                                except json.JSONDecodeError:
                                    json_response = content[0]["text"]
                    elif hasattr(tool_result, 'content'):
                        # Handle CallToolResult objects
                        content = getattr(tool_result, 'content', [])
                        if isinstance(content, list) and len(content) > 0:
                            if hasattr(content[0], 'text'):
                                try:
                                    json_response = json.loads(content[0].text)
                                except json.JSONDecodeError:
                                    json_response = content[0].text
                            elif isinstance(content[0], dict) and content[0].get("type") == "text":
                                try:
                                    json_response = json.loads(content[0]["text"])
                                except json.JSONDecodeError:
                                    json_response = content[0]["text"]
                    
                    return ChatResponse(
                        response=json_response,
                        session_id="default",
                        tool_executed=True,
                        tool_result=serializable_tool_result
                    )
                else:
                    # Get natural language response from LLM
                    messages.append({"role": "assistant", "content": llm_response})
                    messages.append({"role": "system", "content": result})

                    final_response = self.llm_client.get_response(messages)
                    logging.info(f"Final Response: {final_response}")
                    
                    return ChatResponse(
                        response=final_response,
                        session_id="default",
                        tool_executed=True,
                        tool_result=tool_result
                    )
            else:
                return ChatResponse(
                    response=result,
                    session_id="default",
                    tool_executed=tool_executed,
                    tool_result=tool_result
                )

        except Exception as e:
            logging.error(f"Error processing message: {e}")
            raise HTTPException(status_code=500, detail=f"Error processing message: {str(e)}")

    async def process_message_with_auth(
        self, 
        message: str, 
        conversation_history: List[Dict[str, str]] = None, 
        response_format: str = "natural",
        auth_context: Dict[str, str] = None
    ) -> ChatResponse:
        """Process a message with optional OAuth authentication context.
        
        Args:
            message: User message
            conversation_history: Previous conversation
            response_format: "natural" or "json"
            auth_context: Dict containing auth_token and cloud_id if provided
            
        Returns:
            ChatResponse with the bot's response
        """
        try:
            if conversation_history is None:
                conversation_history = []

            # Build system message with available tools
            available_tools = []
            
            # Always add traditional MCP server tools
            if self.servers:
                for server in self.servers:
                    try:
                        server_tools = await server.list_tools()
                        for tool in server_tools:
                            if hasattr(tool, 'name'):
                                available_tools.append(Tool(
                                    tool.name,
                                    tool.description,
                                    getattr(tool, 'input_schema', {})
                                ))
                    except Exception as e:
                        logging.warning(f"Could not load tools from server {server.name}: {e}")
            
            # Always add OAuth Jira tools (they will check for auth when executed)
            available_tools.extend([
                # Get/Search Operations
                Tool("oauth_jira_get_issue", "Get a specific JIRA issue by key", {
                    "type": "object",
                    "properties": {
                        "issue_key": {"type": "string", "description": "The issue key (e.g., TEST-123)", "required": True},
                        "fields": {"type": "string", "description": "Comma-separated list of fields to retrieve"},
                        "expand": {"type": "string", "description": "Comma-separated list of expansion options"},
                        "comment_limit": {"type": "number", "description": "Limit for comments", "default": 10},
                        "properties": {"type": "string", "description": "Comma-separated list of properties"},
                        "update_history": {"type": "boolean", "description": "Include update history", "default": True}
                    },
                    "required": ["issue_key"]
                }),
                Tool("oauth_jira_search", "Search JIRA issues using JQL", {
                    "type": "object",
                    "properties": {
                        "jql": {"type": "string", "description": "JQL query string", "required": True},
                        "fields": {"type": "string", "description": "Comma-separated list of fields to retrieve"},
                        "limit": {"type": "number", "description": "Maximum number of results", "default": 50},
                        "start_at": {"type": "number", "description": "Starting index", "default": 0},
                        "expand": {"type": "string", "description": "Comma-separated list of expansion options"}
                    },
                    "required": ["jql"]
                }),
                Tool("oauth_jira_search_fields", "Search for JIRA field definitions", {
                    "type": "object",
                    "properties": {
                        "query": {"type": "string", "description": "Field name or pattern to search"},
                        "field_type": {"type": "string", "description": "Filter by field type"}
                    }
                }),
                Tool("oauth_jira_get_all_projects", "Get all JIRA projects", {
                    "type": "object",
                    "properties": {
                        "include_archived": {"type": "boolean", "description": "Include archived projects", "default": False}
                    }
                }),
                Tool("oauth_jira_get_project_issues", "Get issues for a specific project", {
                    "type": "object",
                    "properties": {
                        "project_key": {"type": "string", "description": "Project key", "required": True},
                        "start_at": {"type": "number", "description": "Starting index", "default": 0},
                        "max_results": {"type": "number", "description": "Maximum results", "default": 50},
                        "jql_filter": {"type": "string", "description": "Additional JQL filter"}
                    },
                    "required": ["project_key"]
                }),
                Tool("oauth_jira_get_project_versions", "Get versions for a project", {
                    "type": "object",
                    "properties": {
                        "project_key": {"type": "string", "description": "Project key", "required": True}
                    },
                    "required": ["project_key"]
                }),
                Tool("oauth_jira_get_user_profile", "Get user profile information", {
                    "type": "object",
                    "properties": {
                        "user_identifier": {"type": "string", "description": "User email or account ID", "required": True}
                    },
                    "required": ["user_identifier"]
                }),
                Tool("oauth_jira_get_transitions", "Get available transitions for an issue", {
                    "type": "object",
                    "properties": {
                        "issue_key": {"type": "string", "description": "Issue key", "required": True}
                    },
                    "required": ["issue_key"]
                }),
                Tool("oauth_jira_get_worklog", "Get worklog entries for an issue", {
                    "type": "object",
                    "properties": {
                        "issue_key": {"type": "string", "description": "Issue key", "required": True},
                        "start_at": {"type": "number", "description": "Starting index", "default": 0},
                        "max_results": {"type": "number", "description": "Maximum results", "default": 50}
                    },
                    "required": ["issue_key"]
                }),
                Tool("oauth_jira_get_link_types", "Get available issue link types", {
                    "type": "object",
                    "properties": {}
                }),
                
                # Project and Board Operations  
                Tool("oauth_jira_get_agile_boards", "Get Agile boards", {
                    "type": "object",
                    "properties": {
                        "project_key": {"type": "string", "description": "Filter by project key"},
                        "board_type": {"type": "string", "description": "Board type (scrum, kanban)"},
                        "start_at": {"type": "number", "description": "Starting index", "default": 0},
                        "max_results": {"type": "number", "description": "Maximum results", "default": 50}
                    }
                }),
                Tool("oauth_jira_get_board_issues", "Get issues from an Agile board", {
                    "type": "object",
                    "properties": {
                        "board_id": {"type": "string", "description": "Board ID", "required": True},
                        "jql": {"type": "string", "description": "JQL filter"},
                        "start_at": {"type": "number", "description": "Starting index", "default": 0},
                        "max_results": {"type": "number", "description": "Maximum results", "default": 50}
                    },
                    "required": ["board_id"]
                }),
                Tool("oauth_jira_get_sprints_from_board", "Get sprints from an Agile board", {
                    "type": "object",
                    "properties": {
                        "board_id": {"type": "string", "description": "Board ID", "required": True},
                        "state": {"type": "string", "description": "Sprint state (active, closed, future)"},
                        "start_at": {"type": "number", "description": "Starting index", "default": 0},
                        "max_results": {"type": "number", "description": "Maximum results", "default": 50}
                    },
                    "required": ["board_id"]
                }),
                Tool("oauth_jira_get_sprint_issues", "Get issues in a sprint", {
                    "type": "object",
                    "properties": {
                        "sprint_id": {"type": "string", "description": "Sprint ID", "required": True},
                        "jql": {"type": "string", "description": "Additional JQL filter"},
                        "start_at": {"type": "number", "description": "Starting index", "default": 0},
                        "max_results": {"type": "number", "description": "Maximum results", "default": 50}
                    },
                    "required": ["sprint_id"]
                }),
                
                # Create Operations
                Tool("oauth_jira_create_issue", "Create a new JIRA issue", {
                    "type": "object",
                    "properties": {
                        "project_key": {"type": "string", "description": "Project key", "required": True},
                        "summary": {"type": "string", "description": "Issue summary", "required": True},
                        "issue_type": {"type": "string", "description": "Issue type", "required": True},
                        "description": {"type": "string", "description": "Issue description"},
                        "assignee": {"type": "string", "description": "Assignee email or account ID"},
                        "components": {"type": "string", "description": "Comma-separated component names"},
                        "additional_fields": {"type": "object", "description": "Additional fields as JSON object"}
                    },
                    "required": ["project_key", "summary", "issue_type"]
                }),
                Tool("oauth_jira_batch_create_issues", "Create multiple JIRA issues", {
                    "type": "object",
                    "properties": {
                        "issues": {"type": "string", "description": "JSON array of issue objects", "required": True},
                        "validate_only": {"type": "boolean", "description": "Only validate, don't create", "default": False}
                    },
                    "required": ["issues"]
                }),
                Tool("oauth_jira_create_issue_link", "Create a link between two issues", {
                    "type": "object",
                    "properties": {
                        "inward_issue": {"type": "string", "description": "Inward issue key", "required": True},
                        "outward_issue": {"type": "string", "description": "Outward issue key", "required": True},
                        "link_type": {"type": "string", "description": "Link type name", "required": True},
                        "comment": {"type": "string", "description": "Optional comment"}
                    },
                    "required": ["inward_issue", "outward_issue", "link_type"]
                }),
                Tool("oauth_jira_batch_create_versions", "Create multiple project versions", {
                    "type": "object",
                    "properties": {
                        "project_key": {"type": "string", "description": "Project key", "required": True},
                        "versions": {"type": "string", "description": "JSON array of version objects", "required": True}
                    },
                    "required": ["project_key", "versions"]
                }),
                
                # Update Operations
                Tool("oauth_jira_update_issue", "Update an existing JIRA issue", {
                    "type": "object",
                    "properties": {
                        "issue_key": {"type": "string", "description": "Issue key", "required": True},
                        "fields": {"type": "object", "description": "Fields to update", "required": True},
                        "notify_users": {"type": "boolean", "description": "Send notifications", "default": True}
                    },
                    "required": ["issue_key", "fields"]
                }),
                Tool("oauth_jira_transition_issue", "Transition an issue to a new status", {
                    "type": "object",
                    "properties": {
                        "issue_key": {"type": "string", "description": "Issue key", "required": True},
                        "transition": {"type": "string", "description": "Transition name or ID", "required": True},
                        "fields": {"type": "object", "description": "Additional fields to update"},
                        "comment": {"type": "string", "description": "Transition comment"}
                    },
                    "required": ["issue_key", "transition"]
                }),
                Tool("oauth_jira_update_sprint", "Update a sprint", {
                    "type": "object",
                    "properties": {
                        "sprint_id": {"type": "string", "description": "Sprint ID", "required": True},
                        "name": {"type": "string", "description": "Sprint name"},
                        "goal": {"type": "string", "description": "Sprint goal"},
                        "start_date": {"type": "string", "description": "Start date (ISO format)"},
                        "end_date": {"type": "string", "description": "End date (ISO format)"}
                    },
                    "required": ["sprint_id"]
                }),
                
                # Comment and Worklog Operations
                Tool("oauth_jira_add_comment", "Add a comment to an issue", {
                    "type": "object",
                    "properties": {
                        "issue_key": {"type": "string", "description": "Issue key", "required": True},
                        "body": {"type": "string", "description": "Comment text", "required": True},
                        "visibility": {"type": "object", "description": "Comment visibility settings"}
                    },
                    "required": ["issue_key", "body"]
                }),
                Tool("oauth_jira_add_worklog", "Add a worklog entry to an issue", {
                    "type": "object",
                    "properties": {
                        "issue_key": {"type": "string", "description": "Issue key", "required": True},
                        "time_spent": {"type": "string", "description": "Time spent (e.g., '2h 30m')", "required": True},
                        "comment": {"type": "string", "description": "Work description"},
                        "started": {"type": "string", "description": "Start time (ISO format)"},
                        "visibility": {"type": "object", "description": "Worklog visibility settings"}
                    },
                    "required": ["issue_key", "time_spent"]
                }),
                
                # Delete and Link Operations
                Tool("oauth_jira_delete_issue", "Delete a JIRA issue", {
                    "type": "object",
                    "properties": {
                        "issue_key": {"type": "string", "description": "Issue key", "required": True},
                        "delete_subtasks": {"type": "boolean", "description": "Delete subtasks", "default": False}
                    },
                    "required": ["issue_key"]
                }),
                Tool("oauth_jira_remove_issue_link", "Remove a link between issues", {
                    "type": "object",
                    "properties": {
                        "link_id": {"type": "string", "description": "Issue link ID", "required": True}
                    },
                    "required": ["link_id"]
                }),
                Tool("oauth_jira_link_to_epic", "Link an issue to an epic", {
                    "type": "object",
                    "properties": {
                        "issue_key": {"type": "string", "description": "Issue key", "required": True},
                        "epic_key": {"type": "string", "description": "Epic key", "required": True}
                    },
                    "required": ["issue_key", "epic_key"]
                }),
                
                # Attachment and Advanced Operations
                Tool("oauth_jira_download_attachments", "Download attachments from an issue", {
                    "type": "object",
                    "properties": {
                        "issue_key": {"type": "string", "description": "Issue key", "required": True},
                        "attachment_ids": {"type": "string", "description": "Comma-separated attachment IDs"},
                        "download_path": {"type": "string", "description": "Download directory path"}
                    },
                    "required": ["issue_key"]
                }),
                Tool("oauth_jira_batch_get_changelogs", "Get change logs for multiple issues", {
                    "type": "object",
                    "properties": {
                        "issue_keys": {"type": "string", "description": "Comma-separated issue keys", "required": True},
                        "start_at": {"type": "number", "description": "Starting index", "default": 0},
                        "max_results": {"type": "number", "description": "Maximum results", "default": 50}
                    },
                    "required": ["issue_keys"]
                }),
                
                # Legacy OAuth tools (keeping for backward compatibility)
                Tool("oauth_jira_get_issues", "Get issues from a JIRA project using OAuth", {
                    "type": "object",
                    "properties": {
                        "project_key": {"type": "string", "description": "The project key (e.g. ABSDEVS, JT, TES)", "required": True},
                        "max_results": {"type": "number", "description": "Maximum number of issues to return", "default": 50}
                    },
                    "required": ["project_key"]
                }),
                Tool("oauth_jira_get_user_info", "Get current user information using OAuth", {
                    "type": "object",
                    "properties": {}
                })
            ])
            
            # Build tools description for LLM
            if available_tools:
                tools_description = "\n".join([tool.format_for_llm() for tool in available_tools])
                system_message = (
                    "You are a helpful assistant with access to these tools:\n\n"
                    f"{tools_description}\n"
                    "Choose the appropriate tool based on the user's question. "
                    "If no tool is needed, reply directly.\n\n"
                    "CRITICAL INSTRUCTION: When you need to use a tool, respond with EXACTLY this JSON format ON A SINGLE LINE and NOTHING ELSE:\n"
                    '{"tool": "tool-name", "arguments": {"argument-name": "value"}}\n\n'
                    "IMPORTANT RULES:\n"
                    "- Do NOT add any text before or after the JSON\n"
                    "- Do NOT wrap the JSON in code blocks or markdown\n"
                    "- Do NOT include explanatory text when calling tools\n"
                    "- Use single line JSON format only\n"
                    "- After I provide the tool's response, THEN provide a natural response explaining the results"
                )
            else:
                system_message = (
                    "You are a helpful assistant. "
                    "For JIRA-related queries, inform the user that they need to provide authentication tokens."
                )

            messages = [{"role": "system", "content": system_message}]
            messages.extend(conversation_history)
            messages.append({"role": "user", "content": message})

            llm_response = self.llm_client.get_response(messages)
            logging.info(f"LLM Response: {llm_response}")

            # Process for tool execution
            result, tool_executed, tool_result = await self._process_llm_response_with_auth(
                llm_response, 
                available_tools, 
                auth_context
            )

            if tool_executed and result != llm_response:
                # Tool was executed
                if response_format == "json" and tool_result is not None:
                    return ChatResponse(
                        response=tool_result,
                        session_id="default",
                        tool_executed=True,
                        tool_result=tool_result
                    )
                else:
                    # Get natural language response from LLM
                    messages.append({"role": "assistant", "content": llm_response})
                    messages.append({"role": "system", "content": result})

                    final_response = self.llm_client.get_response(messages)
                    logging.info(f"Final Response: {final_response}")
                    
                    return ChatResponse(
                        response=final_response,
                        session_id="default",
                        tool_executed=True,
                        tool_result=tool_result
                    )
            else:
                return ChatResponse(
                    response=result,
                    session_id="default",
                    tool_executed=tool_executed,
                    tool_result=tool_result
                )

        except Exception as e:
            logging.error(f"Error processing message: {e}")
            raise HTTPException(status_code=500, detail=f"Error processing message: {str(e)}")

    async def _process_llm_response_with_auth(
        self, 
        llm_response: str, 
        available_tools: List[Tool], 
        auth_context: Dict[str, str] = None
    ) -> tuple[str, bool, Any]:
        """Process LLM response and execute tools with authentication if needed."""
        import json
        import re

        # Try to extract JSON from the response - improved patterns
        # First try: Look for JSON in code blocks
        code_block_pattern = r'```(?:json)?\s*(\{[^`]*"tool"[^`]*"arguments"[^`]*\})\s*```'
        code_block_match = re.search(code_block_pattern, llm_response, re.DOTALL)
        
        if code_block_match:
            json_str = code_block_match.group(1).strip()
            logging.info(f"Found JSON in code block: {json_str}")
        else:
            # Second try: Look for JSON anywhere in the response (more robust)
            # This pattern handles multi-line JSON with escaped newlines
            json_pattern = r'\{\s*["\']tool["\']\s*:\s*["\'][^"\']+["\']\s*,\s*["\']arguments["\']\s*:\s*\{[^{}]*\}\s*\}'
            json_match = re.search(json_pattern, llm_response, re.DOTALL | re.IGNORECASE)
            
            if json_match:
                json_str = json_match.group().strip()
                logging.info(f"Found JSON pattern: {json_str}")
            else:
                # Third try: Look for more flexible pattern that handles escaped newlines
                flexible_pattern = r'\{[^{}]*["\']tool["\'][^{}]*["\']arguments["\'][^{}]*\}'
                flexible_match = re.search(flexible_pattern, llm_response, re.DOTALL)
                json_str = flexible_match.group().strip() if flexible_match else None
                if json_str:
                    logging.info(f"Found flexible JSON pattern: {json_str}")
        
        # If we found potential JSON, try to parse it
        if json_str:
            try:
                # Clean up the JSON string - handle escaped newlines
                cleaned_json = json_str.replace('\\n', '').replace('\n', '').strip()
                logging.info(f"Cleaned JSON: {cleaned_json}")
                
                tool_call = json.loads(cleaned_json)
                if "tool" in tool_call and "arguments" in tool_call:
                    logging.info(f"Executing tool: {tool_call['tool']}")
                    logging.info(f"With arguments: {tool_call['arguments']}")

                    # Check if tool is available
                    tool_name = tool_call["tool"]
                    if any(tool.name == tool_name for tool in available_tools):
                        try:
                            # Check if it's an OAuth tool first
                            if tool_name.startswith('oauth_jira_'):
                                # Remove oauth_ prefix for internal execution
                                internal_tool_name = tool_name.replace('oauth_', '')
                                result = await self._execute_direct_tool(
                                    internal_tool_name, 
                                    tool_call["arguments"], 
                                    auth_context
                                )
                            else:
                                # Execute traditional MCP server tool
                                result = await self._execute_mcp_tool(
                                    tool_name,
                                    tool_call["arguments"]
                                )
                            return f"Tool execution result: {result}", True, result
                        except Exception as e:
                            error_msg = f"Error executing tool: {str(e)}"
                            logging.error(error_msg)
                            return error_msg, True, None

                    return f"Tool not available: {tool_call['tool']}", False, None
            except json.JSONDecodeError as e:
                logging.warning(f"Found JSON-like pattern but couldn't parse it: {e}")
                logging.warning(f"Raw JSON string: {repr(json_str)}")
        
        # Try parsing entire response as JSON (original approach)
        try:
            tool_call = json.loads(llm_response.strip())
            if "tool" in tool_call and "arguments" in tool_call:
                tool_name = tool_call["tool"]
                if any(tool.name == tool_name for tool in available_tools):
                    try:
                        # Check if it's an OAuth tool first
                        if tool_name.startswith('oauth_jira_'):
                            # Remove oauth_ prefix for internal execution
                            internal_tool_name = tool_name.replace('oauth_', '')
                            result = await self._execute_direct_tool(
                                internal_tool_name, 
                                tool_call["arguments"], 
                                auth_context
                            )
                        else:
                            # Execute traditional MCP server tool
                            result = await self._execute_mcp_tool(
                                tool_name,
                                tool_call["arguments"]
                            )
                        return f"Tool execution result: {result}", True, result
                    except Exception as e:
                        error_msg = f"Error executing tool: {str(e)}"
                        logging.error(error_msg)
                        return error_msg, True, None
        except json.JSONDecodeError:
            logging.info("Response is not pure JSON, treating as regular response")
            
        return llm_response, False, None

    async def _execute_direct_tool(
        self, 
        tool_name: str, 
        arguments: dict, 
        auth_context: Dict[str, str] = None
    ) -> Any:
        """Execute tools directly within the API with OAuth authentication."""
        
        # Log direct tool call details
        logging.info(f"🔧 DIRECT TOOL CALL - Tool: {tool_name}")
        logging.info(f"📝 DIRECT TOOL PARAMS - {tool_name}: {json.dumps(arguments, indent=2)}")
        
        if auth_context:
            auth_keys = list(auth_context.keys())
            logging.info(f"🔑 AUTH CONTEXT - Available keys: {auth_keys}")
        
        # Get/Search Operations
        if tool_name == "jira_get_issue":
            return await self._jira_get_issue(arguments, auth_context)
        elif tool_name == "jira_search":
            return await self._jira_search(arguments, auth_context)
        elif tool_name == "jira_search_fields":
            return await self._jira_search_fields(arguments, auth_context)
        elif tool_name == "jira_get_all_projects":
            return await self._jira_get_all_projects(arguments, auth_context)
        elif tool_name == "jira_get_project_issues":
            return await self._jira_get_project_issues(arguments, auth_context)
        elif tool_name == "jira_get_project_versions":
            return await self._jira_get_project_versions(arguments, auth_context)
        elif tool_name == "jira_get_user_profile":
            return await self._jira_get_user_profile(arguments, auth_context)
        elif tool_name == "jira_get_transitions":
            return await self._jira_get_transitions(arguments, auth_context)
        elif tool_name == "jira_get_worklog":
            return await self._jira_get_worklog(arguments, auth_context)
        elif tool_name == "jira_get_link_types":
            return await self._jira_get_link_types(arguments, auth_context)
        
        # Project and Board Operations
        elif tool_name == "jira_get_agile_boards":
            return await self._jira_get_agile_boards(arguments, auth_context)
        elif tool_name == "jira_get_board_issues":
            return await self._jira_get_board_issues(arguments, auth_context)
        elif tool_name == "jira_get_sprints_from_board":
            return await self._jira_get_sprints_from_board(arguments, auth_context)
        elif tool_name == "jira_get_sprint_issues":
            return await self._jira_get_sprint_issues(arguments, auth_context)
            
        # Create Operations
        elif tool_name == "jira_create_issue":
            return await self._jira_create_issue(arguments, auth_context)
        elif tool_name == "jira_batch_create_issues":
            return await self._jira_batch_create_issues(arguments, auth_context)
        elif tool_name == "jira_create_issue_link":
            return await self._jira_create_issue_link(arguments, auth_context)
        elif tool_name == "jira_batch_create_versions":
            return await self._jira_batch_create_versions(arguments, auth_context)
            
        # Update Operations
        elif tool_name == "jira_update_issue":
            return await self._jira_update_issue(arguments, auth_context)
        elif tool_name == "jira_transition_issue":
            return await self._jira_transition_issue(arguments, auth_context)
        elif tool_name == "jira_update_sprint":
            return await self._jira_update_sprint(arguments, auth_context)
            
        # Comment and Worklog Operations
        elif tool_name == "jira_add_comment":
            return await self._jira_add_comment(arguments, auth_context)
        elif tool_name == "jira_add_worklog":
            return await self._jira_add_worklog(arguments, auth_context)
            
        # Delete and Link Operations
        elif tool_name == "jira_delete_issue":
            return await self._jira_delete_issue(arguments, auth_context)
        elif tool_name == "jira_remove_issue_link":
            return await self._jira_remove_issue_link(arguments, auth_context)
        elif tool_name == "jira_link_to_epic":
            return await self._jira_link_to_epic(arguments, auth_context)
            
        # Attachment and Advanced Operations
        elif tool_name == "jira_download_attachments":
            return await self._jira_download_attachments(arguments, auth_context)
        elif tool_name == "jira_batch_get_changelogs":
            return await self._jira_batch_get_changelogs(arguments, auth_context)
            
        # Legacy tools (backward compatibility)
        elif tool_name == "jira_get_issues":
            return await self._jira_get_issues(arguments, auth_context)
        elif tool_name == "jira_get_user_info":
            return await self._jira_get_user_info(arguments, auth_context)
        else:
            logging.error(f"❌ DIRECT TOOL ERROR - Unknown OAuth tool: {tool_name}")
            raise ValueError(f"Unknown OAuth tool: {tool_name}. This tool might be available through MCP servers instead.")

    async def _execute_mcp_tool(self, tool_name: str, arguments: dict) -> Any:
        """Execute a tool from traditional MCP servers."""
        
        # Log MCP tool call details
        logging.info(f"🔧 MCP TOOL CALL - Tool: {tool_name}")
        logging.info(f"📝 MCP TOOL PARAMS - {tool_name}: {json.dumps(arguments, indent=2)}")
        
        for server in self.servers:
            try:
                # Check if this server has the requested tool
                server_tools = await server.list_tools()
                tool_found = False
                for tool in server_tools:
                    if hasattr(tool, 'name') and tool.name == tool_name:
                        tool_found = True
                        break
                
                if tool_found:
                    # Execute the tool on this server
                    result = await server.execute_tool(tool_name, arguments)
                    logging.info(f"✅ MCP TOOL SUCCESS - {tool_name} executed successfully on server {server.name}")
                    return result
                    
            except Exception as e:
                logging.warning(f"Failed to execute {tool_name} on server {server.name}: {e}")
                continue
        
        logging.error(f"❌ MCP TOOL ERROR - Tool {tool_name} not found on any MCP server")
        raise ValueError(f"Tool {tool_name} not found on any MCP server")

    async def _jira_get_all_projects(self, arguments: dict, auth_context: Dict[str, str]) -> dict:
        """Get all JIRA projects using OAuth authentication."""
        import aiohttp
        
        if not auth_context or not auth_context.get('auth_token'):
            raise ValueError("Authentication required for JIRA operations")

        auth_token = auth_context['auth_token']
        cloud_id = auth_context['cloud_id']
        include_archived = arguments.get('include_archived', 'false').lower() == 'true'
        
        logging.info(f"Getting JIRA projects with OAuth token: {auth_token[:20]}...")
        
        # Use Atlassian Cloud API with v2 instead of v3
        base_url = f"https://api.atlassian.com/ex/jira/{cloud_id}/rest/api/2"
        projects_url = f"{base_url}/project"
        
        headers = {
            "Authorization": f"Bearer {auth_token}",
            "Accept": "application/json",
            "Content-Type": "application/json"
        }
        
        params = {}
        # Note: the basic /project endpoint doesn't support status filtering in the same way
            
        try:
            async with aiohttp.ClientSession() as session:
                async with session.get(projects_url, headers=headers, params=params) as response:
                    response_text = await response.text()
                    logging.info(f"JIRA API response status: {response.status}")
                    logging.info(f"JIRA API response: {response_text[:500]}...")  # Log first 500 chars
                    
                    if response.status == 200:
                        data = await response.json() if response_text else []
                        projects = []
                        
                        # Handle both array response (basic /project) and object response (/project/search)
                        project_list = data if isinstance(data, list) else data.get('values', [])
                        
                        for project in project_list:
                            projects.append({
                                "key": project.get('key'),
                                "name": project.get('name'),
                                "id": project.get('id'),
                                "projectTypeKey": project.get('projectTypeKey'),
                                "lead": project.get('lead', {}).get('displayName') if project.get('lead') else None,
                                "description": project.get('description', '')[:100] if project.get('description') else None
                            })
                        
                        logging.info(f"Found {len(projects)} projects")
                        
                        return {
                            "projects": projects,
                            "total": len(projects),
                            "authenticated": True,
                            "cloud_id": cloud_id
                        }
                    else:
                        logging.error(f"JIRA API error {response.status}: {response_text}")
                        raise ValueError(f"Failed to fetch projects from JIRA API: {response.status} - {response_text}")
                        
        except aiohttp.ClientError as e:
            logging.error(f"Network error calling JIRA API: {e}")
            raise ValueError(f"Network error connecting to JIRA API: {str(e)}")
        except Exception as e:
            logging.error(f"Unexpected error calling JIRA API: {e}")
            raise ValueError(f"Error fetching JIRA projects: {str(e)}")

    async def _jira_get_issues(self, arguments: dict, auth_context: Dict[str, str]) -> dict:
        """Get issues from a JIRA project using OAuth authentication."""
        import aiohttp
        
        if not auth_context or not auth_context.get('auth_token'):
            raise ValueError("Authentication required for JIRA operations")

        auth_token = auth_context['auth_token']
        cloud_id = auth_context['cloud_id']
        project_key = arguments.get('project_key')
        max_results = arguments.get('max_results', 50)
        
        if not project_key:
            raise ValueError("project_key is required")
        
        logging.info(f"Getting issues for project {project_key} with OAuth token")
        
        # Use Atlassian Cloud API with v2 
        base_url = f"https://api.atlassian.com/ex/jira/{cloud_id}/rest/api/2"
        search_url = f"{base_url}/search"
        
        headers = {
            "Authorization": f"Bearer {auth_token}",
            "Accept": "application/json",
            "Content-Type": "application/json"
        }
        
        # JQL query to get issues from the specified project
        jql = f"project = {project_key} ORDER BY created DESC"
        
        params = {
            "jql": jql,
            "maxResults": max_results,
            "fields": "key,summary,status,assignee,priority,created,updated,description,issuetype"
        }
        
        try:
            async with aiohttp.ClientSession() as session:
                async with session.get(search_url, headers=headers, params=params) as response:
                    if response.status == 200:
                        data = await response.json()
                        issues = []
                        
                        for issue in data.get('issues', []):
                            fields = issue.get('fields', {})
                            assignee = fields.get('assignee')
                            assignee_name = assignee.get('displayName') if assignee else "Unassigned"
                            
                            issues.append({
                                "key": issue.get('key'),
                                "summary": fields.get('summary'),
                                "status": fields.get('status', {}).get('name'),
                                "assignee": assignee_name,
                                "priority": fields.get('priority', {}).get('name') if fields.get('priority') else None,
                                "created": fields.get('created'),
                                "updated": fields.get('updated'),
                                "issueType": fields.get('issuetype', {}).get('name'),
                                "description": fields.get('description', '')[:200] if fields.get('description') else None
                            })
                        
                        return {
                            "issues": issues,
                            "total": data.get('total', len(issues)),
                            "project_key": project_key,
                            "authenticated": True,
                            "cloud_id": cloud_id,
                            "maxResults": max_results
                        }
                    else:
                        error_text = await response.text()
                        logging.error(f"JIRA API error {response.status}: {error_text}")
                        raise ValueError(f"Failed to fetch issues from JIRA API: {response.status} - {error_text}")
                        
        except aiohttp.ClientError as e:
            logging.error(f"Network error calling JIRA API: {e}")
            raise ValueError(f"Network error connecting to JIRA API: {str(e)}")
        except Exception as e:
            logging.error(f"Unexpected error calling JIRA API: {e}")
            raise ValueError(f"Error fetching JIRA issues: {str(e)}")

    async def _jira_get_user_info(self, arguments: dict, auth_context: Dict[str, str]) -> dict:
        """Get current user information for diagnostic purposes."""
        import aiohttp
        
        if not auth_context or not auth_context.get('auth_token'):
            raise ValueError("Authentication required for JIRA operations")

        auth_token = auth_context['auth_token']
        cloud_id = auth_context['cloud_id']
        
        logging.info(f"Getting current user info with OAuth token")
        
        # Use Atlassian Cloud API to get current user
        base_url = f"https://api.atlassian.com/ex/jira/{cloud_id}/rest/api/2"
        user_url = f"{base_url}/myself"
        
        headers = {
            "Authorization": f"Bearer {auth_token}",
            "Accept": "application/json",
            "Content-Type": "application/json"
        }
        
        try:
            async with aiohttp.ClientSession() as session:
                async with session.get(user_url, headers=headers) as response:
                    response_text = await response.text()
                    logging.info(f"User API response status: {response.status}")
                    logging.info(f"User API response: {response_text[:500]}...")
                    
                    if response.status == 200:
                        data = await response.json() if response_text else {}
                        
                        return {
                            "user": {
                                "accountId": data.get('accountId'),
                                "displayName": data.get('displayName'),
                                "emailAddress": data.get('emailAddress'),
                                "accountType": data.get('accountType'),
                                "active": data.get('active')
                            },
                            "authenticated": True,
                            "cloud_id": cloud_id,
                            "permissions": "User info accessible"
                        }
                    else:
                        logging.error(f"User API error {response.status}: {response_text}")
                        raise ValueError(f"Failed to fetch user info: {response.status} - {response_text}")
                        
        except aiohttp.ClientError as e:
            logging.error(f"Network error calling user API: {e}")
            raise ValueError(f"Network error connecting to user API: {str(e)}")
        except Exception as e:
            logging.error(f"Unexpected error calling user API: {e}")
            raise ValueError(f"Error fetching user info: {str(e)}")

    # Additional OAuth JIRA tool implementations
    async def _jira_get_issue(self, arguments: dict, auth_context: Dict[str, str]) -> dict:
        """Get a specific JIRA issue by key."""
        import aiohttp
        
        if not auth_context or not auth_context.get('auth_token'):
            raise ValueError("Authentication required for JIRA operations")

        issue_key = arguments.get('issue_key')
        if not issue_key:
            raise ValueError("issue_key is required")

        auth_token = auth_context['auth_token']
        cloud_id = auth_context['cloud_id']
        
        base_url = f"https://api.atlassian.com/ex/jira/{cloud_id}/rest/api/2"
        issue_url = f"{base_url}/issue/{issue_key}"
        
        headers = {
            "Authorization": f"Bearer {auth_token}",
            "Accept": "application/json"
        }
        
        # Build query parameters
        params = {}
        if arguments.get('fields'):
            params['fields'] = arguments['fields']
        if arguments.get('expand'):
            params['expand'] = arguments['expand']
        if arguments.get('properties'):
            params['properties'] = arguments['properties']
        
        try:
            async with aiohttp.ClientSession() as session:
                async with session.get(issue_url, headers=headers, params=params) as response:
                    if response.status == 200:
                        data = await response.json()
                        return {"success": True, "issue": data}
                    else:
                        error_text = await response.text()
                        return {"success": False, "error": f"Failed to fetch issue: {response.status} - {error_text}"}
        except Exception as e:
            return {"success": False, "error": f"Error fetching issue: {str(e)}"}

    async def _jira_search(self, arguments: dict, auth_context: Dict[str, str]) -> dict:
        """Search JIRA issues using JQL."""
        import aiohttp
        
        if not auth_context or not auth_context.get('auth_token'):
            raise ValueError("Authentication required for JIRA operations")

        jql = arguments.get('jql')
        if not jql:
            raise ValueError("jql is required")

        auth_token = auth_context['auth_token']
        cloud_id = auth_context['cloud_id']
        
        base_url = f"https://api.atlassian.com/ex/jira/{cloud_id}/rest/api/2"
        search_url = f"{base_url}/search"
        
        headers = {
            "Authorization": f"Bearer {auth_token}",
            "Accept": "application/json"
        }
        
        params = {
            "jql": jql,
            "maxResults": arguments.get('limit', 50),
            "startAt": arguments.get('start_at', 0)
        }
        
        if arguments.get('fields'):
            params['fields'] = arguments['fields']
        if arguments.get('expand'):
            params['expand'] = arguments['expand']
        
        try:
            async with aiohttp.ClientSession() as session:
                async with session.get(search_url, headers=headers, params=params) as response:
                    if response.status == 200:
                        data = await response.json()
                        return {"success": True, "results": data}
                    else:
                        error_text = await response.text()
                        return {"success": False, "error": f"Search failed: {response.status} - {error_text}"}
        except Exception as e:
            return {"success": False, "error": f"Error searching issues: {str(e)}"}

    async def _jira_search_fields(self, arguments: dict, auth_context: Dict[str, str]) -> dict:
        """Search for JIRA field definitions."""
        import aiohttp
        
        if not auth_context or not auth_context.get('auth_token'):
            raise ValueError("Authentication required for JIRA operations")

        auth_token = auth_context['auth_token']
        cloud_id = auth_context['cloud_id']
        
        base_url = f"https://api.atlassian.com/ex/jira/{cloud_id}/rest/api/2"
        fields_url = f"{base_url}/field"
        
        headers = {
            "Authorization": f"Bearer {auth_token}",
            "Accept": "application/json"
        }
        
        try:
            async with aiohttp.ClientSession() as session:
                async with session.get(fields_url, headers=headers) as response:
                    if response.status == 200:
                        data = await response.json()
                        query = arguments.get('query', '').lower()
                        field_type = arguments.get('field_type', '').lower()
                        
                        # Filter fields if query provided
                        if query or field_type:
                            filtered_fields = []
                            for field in data:
                                if query and query not in field.get('name', '').lower():
                                    continue
                                if field_type and field_type not in field.get('schema', {}).get('type', '').lower():
                                    continue
                                filtered_fields.append(field)
                            data = filtered_fields
                        
                        return {"success": True, "fields": data}
                    else:
                        error_text = await response.text()
                        return {"success": False, "error": f"Failed to fetch fields: {response.status} - {error_text}"}
        except Exception as e:
            return {"success": False, "error": f"Error fetching fields: {str(e)}"}

    async def _jira_get_project_issues(self, arguments: dict, auth_context: Dict[str, str]) -> dict:
        """Get issues for a specific project."""
        project_key = arguments.get('project_key')
        if not project_key:
            raise ValueError("project_key is required")
        
        # Build JQL query
        jql = f"project = {project_key}"
        if arguments.get('jql_filter'):
            jql += f" AND {arguments['jql_filter']}"
        jql += " ORDER BY created DESC"
        
        # Use the search method
        search_args = {
            "jql": jql,
            "start_at": arguments.get('start_at', 0),
            "limit": arguments.get('max_results', 50)
        }
        
        return await self._jira_search(search_args, auth_context)

    async def _jira_get_project_versions(self, arguments: dict, auth_context: Dict[str, str]) -> dict:
        """Get versions for a project."""
        import aiohttp
        
        if not auth_context or not auth_context.get('auth_token'):
            raise ValueError("Authentication required for JIRA operations")

        project_key = arguments.get('project_key')
        if not project_key:
            raise ValueError("project_key is required")

        auth_token = auth_context['auth_token']
        cloud_id = auth_context['cloud_id']
        
        base_url = f"https://api.atlassian.com/ex/jira/{cloud_id}/rest/api/2"
        versions_url = f"{base_url}/project/{project_key}/version"
        
        headers = {
            "Authorization": f"Bearer {auth_token}",
            "Accept": "application/json"
        }
        
        try:
            async with aiohttp.ClientSession() as session:
                async with session.get(versions_url, headers=headers) as response:
                    if response.status == 200:
                        data = await response.json()
                        return {"success": True, "versions": data}
                    else:
                        error_text = await response.text()
                        return {"success": False, "error": f"Failed to fetch versions: {response.status} - {error_text}"}
        except Exception as e:
            return {"success": False, "error": f"Error fetching versions: {str(e)}"}

    async def _jira_get_user_profile(self, arguments: dict, auth_context: Dict[str, str]) -> dict:
        """Get user profile information."""
        import aiohttp
        
        if not auth_context or not auth_context.get('auth_token'):
            raise ValueError("Authentication required for JIRA operations")

        user_identifier = arguments.get('user_identifier')
        if not user_identifier:
            raise ValueError("user_identifier is required")

        auth_token = auth_context['auth_token']
        cloud_id = auth_context['cloud_id']
        
        base_url = f"https://api.atlassian.com/ex/jira/{cloud_id}/rest/api/2"
        user_url = f"{base_url}/user"
        
        headers = {
            "Authorization": f"Bearer {auth_token}",
            "Accept": "application/json"
        }
        
        # Try by email first, then by accountId
        params = {}
        if "@" in user_identifier:
            params['emailAddress'] = user_identifier
        else:
            params['accountId'] = user_identifier
        
        try:
            async with aiohttp.ClientSession() as session:
                async with session.get(user_url, headers=headers, params=params) as response:
                    if response.status == 200:
                        data = await response.json()
                        return {"success": True, "user": data}
                    else:
                        error_text = await response.text()
                        return {"success": False, "error": f"User not found: {response.status} - {error_text}", "user_identifier": user_identifier}
        except Exception as e:
            return {"success": False, "error": f"Error fetching user: {str(e)}", "user_identifier": user_identifier}

    async def _jira_get_transitions(self, arguments: dict, auth_context: Dict[str, str]) -> dict:
        """Get available transitions for an issue."""
        import aiohttp
        
        if not auth_context or not auth_context.get('auth_token'):
            raise ValueError("Authentication required for JIRA operations")

        issue_key = arguments.get('issue_key')
        if not issue_key:
            raise ValueError("issue_key is required")

        auth_token = auth_context['auth_token']
        cloud_id = auth_context['cloud_id']
        
        base_url = f"https://api.atlassian.com/ex/jira/{cloud_id}/rest/api/2"
        transitions_url = f"{base_url}/issue/{issue_key}/transitions"
        
        headers = {
            "Authorization": f"Bearer {auth_token}",
            "Accept": "application/json"
        }
        
        try:
            async with aiohttp.ClientSession() as session:
                async with session.get(transitions_url, headers=headers) as response:
                    if response.status == 200:
                        data = await response.json()
                        return {"success": True, "transitions": data.get('transitions', [])}
                    else:
                        error_text = await response.text()
                        return {"success": False, "error": f"Failed to fetch transitions: {response.status} - {error_text}"}
        except Exception as e:
            return {"success": False, "error": f"Error fetching transitions: {str(e)}"}

    async def _jira_get_worklog(self, arguments: dict, auth_context: Dict[str, str]) -> dict:
        """Get worklog entries for an issue."""
        import aiohttp
        
        if not auth_context or not auth_context.get('auth_token'):
            raise ValueError("Authentication required for JIRA operations")

        issue_key = arguments.get('issue_key')
        if not issue_key:
            raise ValueError("issue_key is required")

        auth_token = auth_context['auth_token']
        cloud_id = auth_context['cloud_id']
        
        base_url = f"https://api.atlassian.com/ex/jira/{cloud_id}/rest/api/2"
        worklog_url = f"{base_url}/issue/{issue_key}/worklog"
        
        headers = {
            "Authorization": f"Bearer {auth_token}",
            "Accept": "application/json"
        }
        
        params = {
            "startAt": arguments.get('start_at', 0),
            "maxResults": arguments.get('max_results', 50)
        }
        
        try:
            async with aiohttp.ClientSession() as session:
                async with session.get(worklog_url, headers=headers, params=params) as response:
                    if response.status == 200:
                        data = await response.json()
                        return {"success": True, "worklogs": data.get('worklogs', []), "total": data.get('total', 0)}
                    else:
                        error_text = await response.text()
                        return {"success": False, "error": f"Failed to fetch worklog: {response.status} - {error_text}"}
        except Exception as e:
            return {"success": False, "error": f"Error fetching worklog: {str(e)}"}

    async def _jira_get_link_types(self, arguments: dict, auth_context: Dict[str, str]) -> dict:
        """Get available issue link types."""
        import aiohttp
        
        if not auth_context or not auth_context.get('auth_token'):
            raise ValueError("Authentication required for JIRA operations")

        auth_token = auth_context['auth_token']
        cloud_id = auth_context['cloud_id']
        
        base_url = f"https://api.atlassian.com/ex/jira/{cloud_id}/rest/api/2"
        link_types_url = f"{base_url}/issueLinkType"
        
        headers = {
            "Authorization": f"Bearer {auth_token}",
            "Accept": "application/json"
        }
        
        try:
            async with aiohttp.ClientSession() as session:
                async with session.get(link_types_url, headers=headers) as response:
                    if response.status == 200:
                        data = await response.json()
                        return {"success": True, "link_types": data.get('issueLinkTypes', [])}
                    else:
                        error_text = await response.text()
                        return {"success": False, "error": f"Failed to fetch link types: {response.status} - {error_text}"}
        except Exception as e:
            return {"success": False, "error": f"Error fetching link types: {str(e)}"}

    # Placeholder implementations for more complex tools
    async def _jira_get_agile_boards(self, arguments: dict, auth_context: Dict[str, str]) -> dict:
        """Get Agile boards."""
        return {"success": False, "error": "Agile boards API requires additional configuration. Use traditional MCP jira_get_agile_boards tool instead."}

    async def _jira_get_board_issues(self, arguments: dict, auth_context: Dict[str, str]) -> dict:
        """Get issues from an Agile board."""
        return {"success": False, "error": "Board issues API requires Agile REST API. Use traditional MCP jira_get_board_issues tool instead."}

    async def _jira_get_sprints_from_board(self, arguments: dict, auth_context: Dict[str, str]) -> dict:
        """Get sprints from an Agile board."""
        return {"success": False, "error": "Sprints API requires Agile REST API. Use traditional MCP jira_get_sprints_from_board tool instead."}

    async def _jira_get_sprint_issues(self, arguments: dict, auth_context: Dict[str, str]) -> dict:
        """Get issues in a sprint."""
        return {"success": False, "error": "Sprint issues API requires Agile REST API. Use traditional MCP jira_get_sprint_issues tool instead."}

    async def _jira_create_issue(self, arguments: dict, auth_context: Dict[str, str]) -> dict:
        """Create a new JIRA issue using OAuth authentication."""
        if not auth_context.get("auth_token") or not auth_context.get("cloud_id"):
            return {"success": False, "error": "OAuth authentication required (auth_token and cloud_id)"}
        
        # Required parameters
        project_key = arguments.get("project_key")
        summary = arguments.get("summary")
        issue_type = arguments.get("issue_type", "Task")
        
        if not project_key or not summary:
            return {"success": False, "error": "project_key and summary are required"}
        
        # Optional parameters
        description = arguments.get("description", "")
        priority = arguments.get("priority")
        assignee = arguments.get("assignee")
        labels = arguments.get("labels", [])
        
        try:
            cloud_id = auth_context["cloud_id"]
            headers = {
                "Authorization": f"Bearer {auth_context['auth_token']}",
                "Content-Type": "application/json",
                "Accept": "application/json"
            }
            
            # First, get the project to validate it exists and get metadata
            project_url = f"https://api.atlassian.com/ex/jira/{cloud_id}/rest/api/2/project/{project_key}"
            
            async with aiohttp.ClientSession() as session:
                async with session.get(project_url, headers=headers) as response:
                    if response.status == 404:
                        return {"success": False, "error": f"Project '{project_key}' not found"}
                    elif response.status != 200:
                        return {"success": False, "error": f"Failed to validate project: {response.status}"}
                    
                    project_data = await response.json()
                    project_id = project_data["id"]
                
                # Get issue types for the project
                meta_url = f"https://api.atlassian.com/ex/jira/{cloud_id}/rest/api/2/issue/createmeta?projectIds={project_id}&expand=projects.issuetypes.fields"
                
                async with session.get(meta_url, headers=headers) as response:
                    if response.status != 200:
                        # Fallback to basic issue creation without field validation
                        logging.warning(f"Could not get create metadata: {response.status}")
                        issue_type_id = "10001"  # Default Task type ID
                        logging.info(f"🔍 ISSUE TYPE - Using fallback ID: {issue_type_id} for type: {issue_type}")
                    else:
                        meta_data = await response.json()
                        logging.info(f"🔍 METADATA RESPONSE - Got create metadata successfully")
                        
                        # Log available issue types for debugging
                        available_types = []
                        if meta_data.get("projects"):
                            for project in meta_data["projects"]:
                                for it in project.get("issuetypes", []):
                                    available_types.append(f"{it['name']} (ID: {it['id']})")
                        
                        logging.info(f"📋 AVAILABLE ISSUE TYPES - {', '.join(available_types)}")
                        
                        # Find the issue type ID
                        issue_type_id = None
                        if meta_data.get("projects"):
                            for project in meta_data["projects"]:
                                for it in project.get("issuetypes", []):
                                    if it["name"].lower() == issue_type.lower():
                                        issue_type_id = it["id"]
                                        logging.info(f"✅ ISSUE TYPE MATCH - Found '{it['name']}' with ID: {it['id']}")
                                        break
                                if issue_type_id:
                                    break
                        
                        if not issue_type_id:
                            logging.warning(f"⚠️ ISSUE TYPE NOT FOUND - '{issue_type}' not found in available types")
                            # Try default types
                            issue_type_mapping = {
                                "task": "10001",
                                "bug": "10004", 
                                "story": "10002",
                                "epic": "10000"
                            }
                            issue_type_id = issue_type_mapping.get(issue_type.lower(), "10001")
                            logging.info(f"🔄 USING FALLBACK - Trying fallback ID: {issue_type_id} for type: {issue_type}")
                
                # Prepare the issue creation payload
                fields = {
                    "project": {"key": project_key},
                    "summary": summary,
                    "issuetype": {"id": issue_type_id}
                }
                
                # Add description if provided
                if description:
                    fields["description"] = description
                
                # Add priority if provided
                if priority:
                    fields["priority"] = {"name": priority}
                
                # Add assignee if provided
                if assignee:
                    fields["assignee"] = {"name": assignee}
                
                # Add labels if provided
                if labels and isinstance(labels, list):
                    fields["labels"] = labels
                
                # Create the issue
                create_url = f"https://api.atlassian.com/ex/jira/{cloud_id}/rest/api/2/issue"
                payload = {"fields": fields}
                
                async with session.post(create_url, headers=headers, json=payload) as response:
                    if response.status == 201:
                        issue_data = await response.json()
                        issue_key = issue_data["key"]
                        issue_id = issue_data["id"]
                        issue_url = f"https://{project_data['key'].lower()}.atlassian.net/browse/{issue_key}"
                        
                        return {
                            "success": True,
                            "issue_key": issue_key,
                            "issue_id": issue_id,
                            "issue_url": issue_url,
                            "project_key": project_key,
                            "summary": summary,
                            "issue_type": issue_type,
                            "message": f"Issue {issue_key} created successfully"
                        }
                    else:
                        error_text = await response.text()
                        logging.error(f"Issue creation failed: {response.status} - {error_text}")
                        return {
                            "success": False, 
                            "error": f"Issue creation failed: {response.status}",
                            "details": error_text
                        }
                        
        except Exception as e:
            logging.error(f"Error creating JIRA issue: {e}")
            return {"success": False, "error": f"Error creating issue: {str(e)}"}

    async def _jira_batch_create_issues(self, arguments: dict, auth_context: Dict[str, str]) -> dict:
        """Create multiple JIRA issues."""
        return {"success": False, "error": "Batch issue creation requires complex validation. Use traditional MCP jira_batch_create_issues tool instead."}

    async def _jira_create_issue_link(self, arguments: dict, auth_context: Dict[str, str]) -> dict:
        """Create a link between two issues."""
        return {"success": False, "error": "Issue linking requires specific permissions. Use traditional MCP jira_create_issue_link tool instead."}

    async def _jira_batch_create_versions(self, arguments: dict, auth_context: Dict[str, str]) -> dict:
        """Create multiple project versions."""
        return {"success": False, "error": "Version creation requires project admin permissions. Use traditional MCP jira_batch_create_versions tool instead."}

    async def _jira_update_issue(self, arguments: dict, auth_context: Dict[str, str]) -> dict:
        """Update an existing JIRA issue."""
        return {"success": False, "error": "Issue updates require complex field validation. Use traditional MCP jira_update_issue tool instead."}

    async def _jira_transition_issue(self, arguments: dict, auth_context: Dict[str, str]) -> dict:
        """Transition an issue to a new status."""
        return {"success": False, "error": "Issue transitions require workflow permissions. Use traditional MCP jira_transition_issue tool instead."}

    async def _jira_update_sprint(self, arguments: dict, auth_context: Dict[str, str]) -> dict:
        """Update a sprint."""
        return {"success": False, "error": "Sprint updates require Agile REST API. Use traditional MCP jira_update_sprint tool instead."}

    async def _jira_add_comment(self, arguments: dict, auth_context: Dict[str, str]) -> dict:
        """Add a comment to an issue."""
        return {"success": False, "error": "Adding comments requires additional permissions. Use traditional MCP jira_add_comment tool instead."}

    async def _jira_add_worklog(self, arguments: dict, auth_context: Dict[str, str]) -> dict:
        """Add a worklog entry to an issue."""
        return {"success": False, "error": "Adding worklogs requires time tracking permissions. Use traditional MCP jira_add_worklog tool instead."}

    async def _jira_delete_issue(self, arguments: dict, auth_context: Dict[str, str]) -> dict:
        """Delete a JIRA issue."""
        return {"success": False, "error": "Issue deletion requires delete permissions. Use traditional MCP jira_delete_issue tool instead."}

    async def _jira_remove_issue_link(self, arguments: dict, auth_context: Dict[str, str]) -> dict:
        """Remove a link between issues."""
        return {"success": False, "error": "Link removal requires specific permissions. Use traditional MCP jira_remove_issue_link tool instead."}

    async def _jira_link_to_epic(self, arguments: dict, auth_context: Dict[str, str]) -> dict:
        """Link an issue to an epic."""
        return {"success": False, "error": "Epic linking requires Agile permissions. Use traditional MCP jira_link_to_epic tool instead."}

    async def _jira_download_attachments(self, arguments: dict, auth_context: Dict[str, str]) -> dict:
        """Download attachments from an issue."""
        return {"success": False, "error": "Attachment downloads require file handling. Use traditional MCP jira_download_attachments tool instead."}

    async def _jira_batch_get_changelogs(self, arguments: dict, auth_context: Dict[str, str]) -> dict:
        """Get change logs for multiple issues."""
        return {"success": False, "error": "Changelog retrieval requires expand permissions. Use traditional MCP jira_batch_get_changelogs tool instead."}

    async def cleanup_servers(self) -> None:
        """Clean up all servers properly."""
        for server in reversed(self.servers):
            try:
                await server.cleanup()
            except Exception as e:
                logging.warning(f"Warning during final cleanup: {e}")


# Global variables for the FastAPI app
app = FastAPI(title="MCP Chatbot API", description="HTTP API for MCP-based chatbot", version="1.0.0")
chat_session: Optional[ChatSession] = None
session_store: Dict[str, List[Dict[str, str]]] = {}  # Simple in-memory session store


@app.on_event("startup")
async def startup_event():
    """Initialize the chatbot on startup."""
    global chat_session
    
    config = Configuration()
    try:
        # Try to load config from the package directory first
        import os
        config_path = os.path.join(os.path.dirname(__file__), "servers_config.json")
        if not os.path.exists(config_path):
            config_path = "servers_config.json"  # Fallback to current directory
        
        server_config = config.load_config(config_path)
        
        # Only initialize stdio servers during startup
        # HTTP servers will be created on-demand when auth tokens are provided
        stdio_servers = []
        for name, srv_config in server_config["mcpServers"].items():
            # Skip HTTP servers during startup (they need authentication)
            if "url" not in srv_config:
                stdio_servers.append(Server(name, srv_config))
        
        llm_client = LLMClient(config.llm_api_key)
        chat_session = ChatSession(stdio_servers, llm_client)
        
        # Only initialize stdio servers
        if stdio_servers:
            await chat_session.initialize()
            logging.info(f"Chatbot initialized successfully with {len(stdio_servers)} stdio servers")
        else:
            logging.info("Chatbot initialized - HTTP servers will be created on-demand")
            
    except Exception as e:
        logging.error(f"Failed to initialize chatbot: {e}")
        # Don't raise the exception - allow startup to continue
        # HTTP servers will be created on-demand
        llm_client = LLMClient(config.llm_api_key)
        chat_session = ChatSession([], llm_client)
        logging.info("Chatbot initialized with empty server list - servers will be created on-demand")


@app.on_event("shutdown")
async def shutdown_event():
    """Cleanup on shutdown."""
    global chat_session
    if chat_session:
        await chat_session.cleanup_servers()


@app.post("/chat", response_model=ChatResponse)
async def chat_endpoint(request: ChatRequest) -> ChatResponse:
    """Chat endpoint to send messages to the chatbot.
    
    This endpoint serves MCP functionality directly and supports OAuth authentication
    by passing auth tokens to the underlying MCP tools when available.
    
    Args:
        request: ChatRequest containing the message and optional session_id, auth_token, cloud_id
        
    Returns:
        ChatResponse with the bot's response
    """
    global chat_session, session_store
    
    session_id = request.session_id or "default"
    
    # Get conversation history for this session
    conversation_history = session_store.get(session_id, [])
    
    try:
        # Store auth credentials for use by MCP tools if provided
        auth_context = {}
        if request.auth_token and request.cloud_id:
            auth_context = {
                "auth_token": request.auth_token,
                "cloud_id": request.cloud_id
            }
            logging.info(f"OAuth authentication provided for session {session_id}")
        
        # Use the existing chat session but pass auth context
        if not chat_session:
            # Initialize a basic chat session if none exists
            config = Configuration()
            llm_client = LLMClient(config.llm_api_key)
            chat_session = ChatSession([], llm_client)
        
        # Process the message with auth context
        response = await chat_session.process_message_with_auth(
            request.message, 
            conversation_history, 
            request.response_format,
            auth_context
        )
        
        # Update conversation history
        conversation_history.append({"role": "user", "content": request.message})
        conversation_history.append({"role": "assistant", "content": response.response})
        session_store[session_id] = conversation_history
        
        response.session_id = session_id
        return response
        
    except Exception as e:
        logging.error(f"Error in chat endpoint: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/health")
async def health_check():
    """Health check endpoint."""
    return {"status": "healthy", "chatbot_initialized": chat_session is not None}


@app.delete("/session/{session_id}")
async def clear_session(session_id: str):
    """Clear conversation history for a specific session."""
    global session_store
    if session_id in session_store:
        del session_store[session_id]
        return {"message": f"Session {session_id} cleared"}
    else:
        return {"message": f"Session {session_id} not found"}


@app.get("/tools")
async def list_tools():
    """List all available tools from MCP servers and OAuth integrations."""
    global chat_session
    
    tools_info = {
        "oauth_tools": [
            {
                "name": "oauth_jira_get_all_projects",
                "description": "Get all JIRA projects using OAuth",
                "requires_auth": True,
                "auth_fields": ["auth_token", "cloud_id"]
            },
            {
                "name": "oauth_jira_get_issues", 
                "description": "Get issues from a JIRA project using OAuth",
                "requires_auth": True,
                "auth_fields": ["auth_token", "cloud_id"]
            },
            {
                "name": "oauth_jira_get_user_info",
                "description": "Get current user information using OAuth", 
                "requires_auth": True,
                "auth_fields": ["auth_token", "cloud_id"]
            }
        ],
        "mcp_server_tools": []
    }
    
    if chat_session and chat_session.servers:
        for server in chat_session.servers:
            try:
                server_tools = await server.list_tools()
                for tool in server_tools:
                    # Handle both dict and Tool object formats
                    if hasattr(tool, 'name'):
                        # Tool object format
                        tools_info["mcp_server_tools"].append({
                            "server": server.name,
                            "name": tool.name,
                            "description": tool.description,
                            "requires_auth": False
                        })
                    else:
                        # Dict format
                        tools_info["mcp_server_tools"].append({
                            "server": server.name,
                            "name": tool.get("name"),
                            "description": tool.get("description"),
                            "requires_auth": False
                        })
            except Exception as e:
                logging.warning(f"Could not list tools for server {server.name}: {e}")
                logging.warning(f"Exception details: {str(e)}")
    
    return tools_info


@app.get("/")
async def root():
    """Root endpoint with API information."""
    return {
        "message": "MCP Chatbot API",
        "endpoints": {
            "POST /chat": "Send a message to the chatbot",
            "GET /health": "Health check", 
            "GET /tools": "List all available tools",
            "DELETE /session/{session_id}": "Clear session history",
            "GET /docs": "API documentation"
        }
    }


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8002) 