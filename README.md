# TripMate

TripMate turns a travel request into a day-by-day itinerary with flight guidance, hotel sources, weather notes and a budget estimate. It uses FastAPI, LangGraph, PostgreSQL and Model Context Protocol (MCP) tools. The browser UI uses plain HTML, CSS and JavaScript.

## Plan a trip

Try **“Plan five days in Kyoto with temple walks, vegetarian restaurants and a day trip to Nara.”** Set **From** to Delhi, choose dates, add two travelers and enter a total budget such as ₹180,000. Select **Plan my trip**.

- **Overview** shows the complete answer. **Itinerary** shows the detailed daily plan.
- **Flights** gives estimated fares, airports and routing advice. **Hotels** links to search sources when URLs are available. Verify prices and availability before booking.
- **Weather** shows the destination, current temperature, humidity, wind and up to five three-hour forecast slots in UTC. Saved plans retain the snapshot from when they were generated. Check the forecast again close to departure.
- **Edit request** resubmits the full request with its thread ID. **New trip** clears the form.
- **My trips** stores bookmarks and saved plans in this browser's local storage. Removing a plan here leaves server-side PostgreSQL checkpoints intact.

## Local setup

Use Python 3.12, a reachable PostgreSQL database and a working `uvx` executable on your PATH. The application initializes its checkpoint tables during import, so the database user needs permission to create them.

From the repository root in PowerShell, create an isolated environment.

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m pip install uv
.\.venv\Scripts\Activate.ps1
uvx --version
```

Create a local `.env` in the project root. Replace each placeholder with your own value and keep the file out of version control.

```dotenv
DATABASE_URL=postgresql://USER:PASSWORD@HOST:5432/DBNAME?sslmode=require
GROQ_API_KEY=your_groq_key
OPENROUTER_API_KEY=your_openrouter_key
TAVILY_API_KEY=your_tavily_key
AVIATIONSTACK_API_KEY=your_aviationstack_key
OPENWEATHER_API_KEY=your_openweather_key
```

The backend adds `sslmode=require` when omitted. For a local development server without TLS, specify `sslmode=disable` explicitly on the local connection.

The weather MCP server starts automatically using the active Python interpreter and the path of `mcp_server.py` relative to `mcp_client.py`. No machine-specific paths are required.

Start the development server from the activated environment.

```powershell
python app.py
```

Open [TripMate](http://127.0.0.1:8000/) or the [interactive API docs](http://127.0.0.1:8000/docs). FastAPI serves the frontend directly. Photos and fonts load from Unsplash and Google Fonts.

## How a request travels through the app

| Stage | Implementation |
| --- | --- |
| Web | `app.py` renders `templates/index.html`, serves `static/` and validates requests. |
| Flights | `backend.py` asks Groq for route advice using airport and airline lists from Aviationstack via `uvx aviationstack-mcp`. |
| Hotels | `mcp_client.py` queries Tavily's remote MCP server for hotel sources. |
| Weather | Groq extracts the destination. The local MCP server in `mcp_server.py` requests [current conditions](https://openweathermap.org/current) and a [three-hour forecast](https://openweathermap.org/api/forecast5) concurrently. Each call can succeed independently. |
| Planning | Two OpenRouter calls generate the itinerary and final answer. LangGraph checkpoints state in PostgreSQL using the thread ID. |

Trip details are sent to external providers. Avoid including payment details, credentials or personal documents in requests.

## API and smoke tests

```powershell
Invoke-RestMethod http://127.0.0.1:8000/health

$body = @{ message = "Plan a 5-day trip from Delhi to Kyoto for two people" } | ConvertTo-Json
$plan = Invoke-RestMethod -Method Post -Uri http://127.0.0.1:8000/api/travel -ContentType "application/json" -Body $body
$plan.answer
$plan.weather_results | ConvertTo-Json -Depth 5
```

`GET /health` checks that the app responds. The POST calls external services and writes checkpoints. It may consume provider quota.

`POST /api/travel` requires a nonblank `message` string and accepts an optional `thread_id`. Omit the ID for a new plan. The frontend includes selected preferences in the message.

| Response field | Meaning |
| --- | --- |
| `success`, `thread_id` | Completion flag and checkpoint identifier |
| `answer`, `itinerary` | Final summary and detailed itinerary |
| `flight_results`, `hotel_results` | Flight guidance and Tavily tool output |
| `weather_results` | Object with `city`, `current` and `forecast`. Missing conditions are `null` and missing forecasts are `[]`. |
| `llm_calls` | Internal graph counter, unsuitable for billing or token usage |

Blank messages return 400, invalid request bodies return 422 and unhandled planning errors return 500.

## Docker

The image uses Python 3.12, installs `uv` for `uvx` and copies only runtime files. The build context excludes environment files, Git metadata and Python caches. Supply credentials at runtime.

```powershell
docker build -t tripmate .
docker run --rm --env-file .env -p 127.0.0.1:8000:8000 tripmate
```

Use a database address reachable from inside the container.

## License

[MIT](LICENSE)
