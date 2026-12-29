import os
import certifi
import sys
from pathlib import Path
from dotenv import load_dotenv
from langchain_mcp_adapters.client import MultiServerMCPClient
from langchain_groq import ChatGroq

os.environ["SSL_CERT_FILE"]=certifi.where()
os.environ["REQUESTS_CA_BUNDLE"]=certifi.where()

load_dotenv()

GROQ_API_KEY=os.getenv("GROQ_API_KEY")
if not GROQ_API_KEY:
    raise ValueError("GROQ_API_KEY missing")

llm=ChatGroq(model="openai/gpt-oss-120b",
             api_key=GROQ_API_KEY)

TAVILY_API_KEY=os.getenv("TAVILY_API_KEY")
AVIATIONSTACK_API_KEY=os.getenv("AVIATIONSTACK_API_KEY")
OPENWEATHER_API_KEY=os.getenv("OPENWEATHER_API_KEY")

client=MultiServerMCPClient({
    "tavily":{"transport":"streamable_http",
              "url":f"https://mcp.tavily.com/mcp/?tavilyApiKey={TAVILY_API_KEY}"},
    "aviationstack":{"transport":"stdio",
        "command":"uvx",
      "args":["aviationstack-mcp"],
      "env":{"AVIATION_STACK_API_KEY": AVIATIONSTACK_API_KEY or ""}
    },
    "weather":{"transport":"stdio",
               "command":sys.executable,
               "args":[str(Path(__file__).resolve().with_name("mcp_server.py"))],
               "env":{"OPENWEATHER_API_KEY":OPENWEATHER_API_KEY or ""}}
})

async def get_all_tools():
    tools=await client.get_tools()
    for tool in tools:
        print(tool.name)

_tools = {}


async def call_tool(server, name, arguments):
    if server not in _tools:
        tools = await client.get_tools(server_name=server)
        _tools[server] = {tool.name: tool for tool in tools}
    return await _tools[server][name].ainvoke(arguments)


async def tavily_mcp_search(query: str):
    return await call_tool("tavily", "tavily_search", {"query": query})


async def aviation_mcp_call(tool_name: str, tool_args: dict = None):
    return await call_tool("aviationstack", tool_name, tool_args or {})


async def weather_mcp_search(city: str):
    return await call_tool("weather", "get_current_weather", {"city": city})


async def forecast_mcp_search(city: str):
    return await call_tool("weather", "get_forecast", {"city": city})


def extract_destination(query:str):
    prompt=f"""Extract the main destination city for a weather lookup. Ignore the departure city.
    Query:
    {query}

Return only destination name"""
    response=llm.invoke(prompt)
    return response.content.strip()
