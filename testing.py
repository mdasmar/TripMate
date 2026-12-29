from tools.tavily_tool import tavily_search
from tools.flight_tool import search_flights
from backend import run_travel_agent

# res=tavily_search("Best Hotels in india")
# print(res)

# res=search_flights("Plan a 5 day Japan trip from India")
# print(res)

res=run_travel_agent(user_input="Plan a 7 day Bangladesh ctrip from India including flights,hotels,tour places under 1 lakh",thread_id="test")
print(res["answer"])

