import asyncio
import json

import os
import certifi
from dotenv import load_dotenv
from typing import TypedDict,Annotated
import operator
import uuid
import psycopg
from psycopg.rows import dict_row
from langgraph.graph import StateGraph,START,END
from langgraph.checkpoint.postgres import PostgresSaver
from langchain_core.messages import AnyMessage,AIMessage,HumanMessage,SystemMessage
from langchain_groq import ChatGroq
from langchain_openrouter import ChatOpenRouter
from mcp_client import tavily_mcp_search,aviation_mcp_call,extract_destination,forecast_mcp_search,weather_mcp_search

load_dotenv(override=True)

os.environ["SSL_CERT_FILE"]=certifi.where()
os.environ["REQUESTS_CA_BUNDLE"]=certifi.where()

def get_database_url():
    database_url=os.getenv("DATABASE_URL")
    if not database_url:
        raise ValueError("DATABASE_URL is missing")

    if "sslmode=" not in database_url:
        seperator="&" if "?" in database_url else "?"
        database_url=f"{database_url}{seperator}sslmode=require"
    return database_url

GROQ_API_KEY=os.getenv("GROQ_API_KEY")
if not GROQ_API_KEY:
    raise ValueError("GROQ_API_KEY missing")

OPENROUTER_API_KEY=os.getenv("OPENROUTER_API_KEY")
if not OPENROUTER_API_KEY:
    raise ValueError("OPENROUTER_API_KEY missing")

flight_llm=ChatGroq(model="openai/gpt-oss-120b",
             api_key=GROQ_API_KEY)

llm=ChatOpenRouter(model="openrouter/free",
             api_key=OPENROUTER_API_KEY)

class TravelState(TypedDict):
    messages:Annotated[list[AnyMessage],operator.add]
    user_query:str
    flight_results:str
    hotel_results:str
    weather_results:dict
    itinerary:str
    llm_calls:int

FLIGHT_AGENT_PROMPT="""
You are a travel flight expert.
User Query:
{query}

Airport Information:
{airport_data}

Airline Information:
{airline_data}

Generate:
1.Likely departure airport
2.Likely arrival airport
3.Airlines serving this route
4.Typical flight duration
5.Estimated airfare range
6.Peak season pricing warning
7.Booking advice

Return concise travel guidance.
"""
def flight_agent(state:TravelState):
    query=state["user_query"]
    try:
        airports=asyncio.run(aviation_mcp_call("list_airports"))
        airlines=asyncio.run(aviation_mcp_call("list_airlines"))
        prompt=FLIGHT_AGENT_PROMPT.format(query=query,
                                          airport_data=str(airports)[:3000],
                                          airline_data=str(airlines)[:3000])
        response=flight_llm.invoke([SystemMessage(content="You are an expert travel flight planner"),
                                    HumanMessage(content=prompt)])
        flight_data=response.content
    except Exception:
        flight_data="Flight information unavailable."
    return {"flight_results":flight_data,
            "messages":[AIMessage(content="Flight recommendations generated")],
            "llm_calls":state.get("llm_calls",0)+1}

def hotel_agent(state:TravelState):
    query=f"Best hotels for {state['user_query']}"
    hotel_results=asyncio.run(tavily_mcp_search(query))

    return {"hotel_results":hotel_results,
            "messages":[AIMessage(content="Hotel info fetched.")],
            "llm_calls":state.get("llm_calls",0)+1}

def weather_payload(value):
    """Unwrap MCP text blocks and JSON without forwarding tool errors."""
    if isinstance(value, list):
        value = next((block for block in value if isinstance(block, dict) and block.get("type") == "text"), {})
    if isinstance(value, dict) and "text" in value:
        value = value["text"]
    if isinstance(value, str):
        try:
            value = json.loads(value)
        except ValueError:
            return {}
    return value if isinstance(value, dict) and "error" not in value else {}


async def fetch_weather(city):
    current, outlook = await asyncio.gather(
        weather_mcp_search(city), forecast_mcp_search(city), return_exceptions=True
    )
    current = weather_payload(current)
    slots = weather_payload(outlook).get("forecast")
    return {
        "city": current.get("city") or city,
        "current": current if "temperature_c" in current else None,
        "forecast": slots if isinstance(slots, list) else [],
    }


def weather_agent(state: TravelState):
    weather = {"city": None, "current": None, "forecast": []}
    try:
        city = extract_destination(state["user_query"])
        if city:
            weather = asyncio.run(fetch_weather(city))
    except Exception:
        # A destination lookup failure should not block the itinerary.
        pass
    return {"weather_results": weather,
            "messages": [AIMessage(content="Weather lookup completed.")]}


def itinerary_agent(state:TravelState):
    prompt=f"""
Create a complete travel itinerary.

User Query:
{state["user_query"]}

Flight Results:
{state["flight_results"]}

Hotel Results:
{state["hotel_results"]}

Weather Results:
{state["weather_results"]}
Weather is a short-term snapshot in Celsius with UTC forecast times. Do not invent missing data or assume it describes future trip dates.

Make a practical,budget-aware and easy to follow itinerary.
"""
    response=llm.invoke([SystemMessage(content="You are an expert Travel planner."),
                         HumanMessage(content=prompt)])

    return {"itinerary":response.content,
            "messages":[response],
            "llm_calls":state.get("llm_calls",0)+1}

def final_agent(state:TravelState):
    final_prompt=f"""
Generate the final travel response for the user

User Request:
{state["user_query"]}

Flights:
{state["flight_results"]}

Hotels:
{state["hotel_results"]}

Weather:
{state["weather_results"]}
Weather is a short-term snapshot in Celsius with UTC forecast times. Do not invent missing data or assume it describes future trip dates.

Itinerary:
{state["itinerary"]}

Format the final answer structured properly using these sections:
1.Trip summary
2.Flight information
3.Hotel suggestions
4.Weather information
5.Day-by-Day itinerary
6.Estimated budget
7.Final Recommendations

Important:
Be practical and clear.
Mention the live flight API may not provide ticket prices if not available
Keep the reponse useful and for real travel planning."""

    response=llm.invoke([SystemMessage(content="You are a professional AI trvel booking assistant."),
                         HumanMessage(content=final_prompt)])

    return {"messages":[response],
            "llm_calls":state.get("llm_calls",0)+1}

graph=StateGraph(TravelState)

graph.add_node("flight_agent",flight_agent)
graph.add_node("hotel_agent",hotel_agent)
graph.add_node("weather_agent",weather_agent)
graph.add_node("itinerary_agent",itinerary_agent)
graph.add_node("final_agent",final_agent)

graph.add_edge(START,"flight_agent")
graph.add_edge("flight_agent","hotel_agent")
graph.add_edge("hotel_agent","weather_agent")
graph.add_edge("weather_agent","itinerary_agent")
graph.add_edge("itinerary_agent","final_agent")
graph.add_edge("final_agent",END)

DATABASE_URL=get_database_url()
_conn=psycopg.connect(DATABASE_URL,autocommit=True,row_factory=dict_row)

checkpointer=PostgresSaver(_conn)
checkpointer.setup()

travel_graph=graph.compile(checkpointer=checkpointer)

def run_travel_agent(user_input:str,thread_id:str|None=None):
    if not thread_id:
        thread_id=f"user_{uuid.uuid4().hex}"

    config={"configurable":{"thread_id":thread_id}}

    result=travel_graph.invoke({"messages":[HumanMessage(content=user_input)],
                                "user_query":user_input,
                                "flight_results":"",
                                "hotel_results":"",
                                "weather_results":{},
                                "itinerary":"",
                                "llm_calls":0},
                                config=config)

    final_ans=result["messages"][-1].content

    return {"thread_id":thread_id,
            "answer":final_ans,
            "flight_results":result.get("flight_results",""),
            "hotel_results":result.get("hotel_results",""),
            "weather_results":result.get("weather_results",{}),
            "itinerary":result.get("itinerary",""),
            "llm_calls":result.get("llm_calls",0)}