from tools.tavily_tool import tavily_search
from tools.flight_tool import search_flights

# res=tavily_search("Best Hotels in india")
# print(res)

res=search_flights("Plan a 5 day Japan trip from India")
print(res)
