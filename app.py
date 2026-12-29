import traceback
from pathlib import Path

import uvicorn
from fastapi import FastAPI, Request
from fastapi.responses import HTMLResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from pydantic import BaseModel

from backend import run_travel_agent

BASE_DIR=Path(__file__).resolve().parent

app=FastAPI(title="TripMate",
            description="A travel planning agent",
            version="1.0.0")

app.mount("/static",
          StaticFiles(directory=str(BASE_DIR/"static")),
          name="static")

templates=Jinja2Templates(directory=str(BASE_DIR/"templates"))

class TravelRequest(BaseModel):
    message:str
    thread_id:str|None=None

@app.get("/",response_class=HTMLResponse)
async def home(request:Request):
    return templates.TemplateResponse(request=request,
                                      name="index.html",
                                      context={})

@app.post("/api/travel")
def travel_planner(request_data:TravelRequest):
    try:
        user_msg=request_data.message.strip()
        if not user_msg:
            return JSONResponse(status_code=400,
                                content={"success":False,
                                         "error":"message cannot be empty"})
        result=run_travel_agent(user_input=user_msg,
                                thread_id=request_data.thread_id)
        return JSONResponse(content={"success":True,
                                     "thread_id":result["thread_id"],
                                     "answer":result["answer"],
                                     "flight_results":result["flight_results"],
                                     "hotel_results":result["hotel_results"],
                                     "weather_results":result["weather_results"],
                                     "itinerary":result["itinerary"],
                                     "llm_calls":result["llm_calls"]}) 

    except Exception as e:
        traceback.print_tb(e.__traceback__)
        print("Travel planning failed:", type(e).__name__)

        return JSONResponse(status_code=500,
                            content={"success":False,
                                         "error":"Unable to generate a trip plan."})

@app.get("/health")
async def health_check():
    return {"status":"ok",
            "message":"app running"}

@app.get("/favicon.ico")
async def favicon():
    return JSONResponse(content={})


if __name__=="__main__":
    uvicorn.run("app:app",
                host="127.0.0.1",
                port=8000,
                reload=True)
