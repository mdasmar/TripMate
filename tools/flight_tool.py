import os
import re
import certifi
import airportsdata
import pycountry
from dotenv import load_dotenv
import requests

load_dotenv()

os.environ["SSL_CERT_FILE"]=certifi.where()
os.environ["REQUESTS_CA_BUNDLE"]=certifi.where()

API_KEY=os.getenv("AVIATIONSTACK_API_KEY")
DEFAULT_ORIGIN_IATA=os.getenv("DEFAULT_ORIGIN_IATA","HYD")
BASE_URL="https://api.aviationstack.com/v1/flights"
AIRPORTS=airportsdata.load("IATA")

COUNTRY_ALIASES = {
    # United States
    "usa": "US",
    "u.s.a": "US",
    "u.s.a.": "US",
    "us": "US",
    "u.s.": "US",
    "america": "US",
    "united states": "US",
    "united states of america": "US",

    # United Kingdom
    "uk": "GB",
    "u.k.": "GB",
    "gb": "GB",
    "britain": "GB",
    "great britain": "GB",
    "united kingdom": "GB",
    "england": "GB",
    "scotland": "GB",
    "wales": "GB",
    "northern ireland": "GB",

    # India
    "india": "IN",
    "ind": "IN",
    "bharat": "IN",
    "hindustan": "IN",
    "republic of india": "IN",

    # United Arab Emirates
    "uae": "AE",
    "u.a.e.": "AE",
    "united arab emirates": "AE",
    "emirates": "AE",

    # Canada
    "canada": "CA",
    "can": "CA",

    # Australia
    "australia": "AU",
    "aus": "AU",
    "aussie": "AU",

    # Germany
    "germany": "DE",
    "deutschland": "DE",
    "ger": "DE",

    # France
    "france": "FR",
    "fra": "FR",

    # China
    "china": "CN",
    "prc": "CN",
    "people's republic of china": "CN",

    # Japan
    "japan": "JP",
    "jpn": "JP",
    "nippon": "JP",
    "nihon": "JP",

    # Russia
    "russia": "RU",
    "rus": "RU",
    "russian federation": "RU",

    # South Korea
    "south korea": "KR",
    "republic of korea": "KR",
    "rok": "KR",

    # North Korea
    "north korea": "KP",
    "dprk": "KP",

    # New Zealand
    "new zealand": "NZ",
    "nz": "NZ",
    "nzd": "NZ",

    # Saudi Arabia
    "saudi arabia": "SA",
    "ksa": "SA",
    "saudi": "SA",

    # Other Countries
    "pakistan": "PK",
    "pak": "PK",
    "bangladesh": "BD",
    "nepal": "NP",
    "bhutan": "BT",
    "sri lanka": "LK",
    "maldives": "MV",
    "afghanistan": "AF",
    "singapore": "SG",
    "malaysia": "MY",
    "indonesia": "ID",
    "thailand": "TH",
    "vietnam": "VN",
    "philippines": "PH",
    "taiwan": "TW",
    "hong kong": "HK",
    "italy": "IT",
    "italia": "IT",
    "spain": "ES",
    "españa": "ES",
    "portugal": "PT",
    "netherlands": "NL",
    "holland": "NL",
    "switzerland": "CH",
    "sweden": "SE",
    "norway": "NO",
    "denmark": "DK",
    "finland": "FI",
    "ireland": "IE",
    "poland": "PL",
    "belgium": "BE",
    "austria": "AT",
    "greece": "GR",
    "ukraine": "UA",
    "turkey": "TR",
    "türkiye": "TR",
    "brazil": "BR",
    "brasil": "BR",
    "argentina": "AR",
    "mexico": "MX",
    "south africa": "ZA",
    "egypt": "EG",
    "nigeria": "NG",
    "kenya": "KE",
    "qatar": "QA",
    "kuwait": "KW",
    "oman": "OM",
    "bahrain": "BH",
    "iran": "IR",
    "iraq": "IQ",
    "israel": "IL",
    "palestine": "PS",
}

COUNTRY_MAIN_AIRPORT = {
    # South Asia
    "BD": "DAC",  # Bangladesh - Dhaka
    "IN": "DEL",  # India - New Delhi
    "PK": "ISB",  # Pakistan - Islamabad
    "NP": "KTM",  # Nepal - Kathmandu
    "BT": "PBH",  # Bhutan - Paro
    "LK": "CMB",  # Sri Lanka - Colombo
    "MV": "MLE",  # Maldives - Male
    "AF": "KBL",  # Afghanistan - Kabul

    # North America
    "US": "JFK",  # USA - New York
    "CA": "YYZ",  # Canada - Toronto
    "MX": "MEX",  # Mexico - Mexico City

    # Europe
    "GB": "LHR",  # United Kingdom - London Heathrow
    "DE": "FRA",  # Germany - Frankfurt
    "FR": "CDG",  # France - Paris
    "IT": "FCO",  # Italy - Rome
    "ES": "MAD",  # Spain - Madrid
    "PT": "LIS",  # Portugal - Lisbon
    "NL": "AMS",  # Netherlands - Amsterdam
    "CH": "ZRH",  # Switzerland - Zurich
    "SE": "ARN",  # Sweden - Stockholm
    "NO": "OSL",  # Norway - Oslo
    "DK": "CPH",  # Denmark - Copenhagen
    "FI": "HEL",  # Finland - Helsinki
    "IE": "DUB",  # Ireland - Dublin
    "PL": "WAW",  # Poland - Warsaw
    "BE": "BRU",  # Belgium - Brussels
    "AT": "VIE",  # Austria - Vienna
    "GR": "ATH",  # Greece - Athens
    "UA": "KBP",  # Ukraine - Kyiv
    "RU": "SVO",  # Russia - Moscow
    "TR": "IST",  # Turkey - Istanbul

    # East Asia
    "CN": "PEK",  # China - Beijing
    "JP": "HND",  # Japan - Tokyo Haneda
    "KR": "ICN",  # South Korea - Incheon
    "KP": "FNJ",  # North Korea - Pyongyang
    "TW": "TPE",  # Taiwan - Taipei
    "HK": "HKG",  # Hong Kong

    # Southeast Asia
    "SG": "SIN",  # Singapore - Changi
    "MY": "KUL",  # Malaysia - Kuala Lumpur
    "ID": "CGK",  # Indonesia - Jakarta
    "TH": "BKK",  # Thailand - Bangkok
    "VN": "SGN",  # Vietnam - Ho Chi Minh City
    "PH": "MNL",  # Philippines - Manila
    "MM": "RGN",  # Myanmar - Yangon
    "BN": "BWN",  # Brunei - Bandar Seri Begawan

    # Middle East
    "AE": "DXB",  # UAE - Dubai
    "SA": "JED",  # Saudi Arabia - Jeddah
    "QA": "DOH",  # Qatar - Doha
    "KW": "KWI",  # Kuwait - Kuwait City
    "OM": "MCT",  # Oman - Muscat
    "BH": "BAH",  # Bahrain - Manama
    "IR": "IKA",  # Iran - Tehran
    "IQ": "BGW",  # Iraq - Baghdad
    "IL": "TLV",  # Israel - Tel Aviv
    "JO": "AMM",  # Jordan - Amman
    "LB": "BEY",  # Lebanon - Beirut

    # Oceania
    "AU": "SYD",  # Australia - Sydney
    "NZ": "AKL",  # New Zealand - Auckland
    "FJ": "NAN",  # Fiji - Nadi

    # South America
    "BR": "GRU",  # Brazil - Sao Paulo
    "AR": "EZE",  # Argentina - Buenos Aires
    "CL": "SCL",  # Chile - Santiago
    "CO": "BOG",  # Colombia - Bogota
    "PE": "LIM",  # Peru - Lima
    "VE": "CCS",  # Venezuela - Caracas

    # Africa
    "ZA": "JNB",  # South Africa - Johannesburg
    "EG": "CAI",  # Egypt - Cairo
    "NG": "LOS",  # Nigeria - Lagos
    "KE": "NBO",  # Kenya - Nairobi
    "ET": "ADD",  # Ethiopia - Addis Ababa
    "MA": "CMN",  # Morocco - Casablanca
    "GH": "ACC",  # Ghana - Accra
    "TZ": "DAR",  # Tanzania - Dar es Salaam
    "UG": "EBB",  # Uganda - Entebbe
    "MU": "MRU",  # Mauritius
    "SC": "SEZ",  # Seychelles
}

CITY_MAIN_AIRPORT = {
    # India
    "delhi": "DEL",
    "new delhi": "DEL",
    "mumbai": "BOM",
    "bombay": "BOM",
    "kolkata": "CCU",
    "calcutta": "CCU",
    "chennai": "MAA",
    "madras": "MAA",
    "bangalore": "BLR",
    "bengaluru": "BLR",
    "hyderabad": "HYD",
    "bhubaneswar": "BBI",
    "ranchi": "IXR",
    "patna": "PAT",
    "gaya": "GAY",
    "pune": "PNQ",
    "ahmedabad": "AMD",
    "jaipur": "JAI",
    "lucknow": "LKO",
    "goa": "GOI",
    "kochi": "COK",
    "cochin": "COK",
    "guwahati": "GAU",
    "varanasi": "VNS",
    "banaras": "VNS",
    "amritsar": "ATQ",
    "chandigarh": "IXC",
    "srinagar": "SXR",
    "jammu": "IXJ",
    "leh": "IXL",
    "dehradun": "DED",
    "indore": "IDR",
    "bhopal": "BHO",
    "nagpur": "NAG",
    "raipur": "RPR",
    "surat": "STV",
    "vadodara": "BDQ",
    "udaipur": "UDR",
    "jodhpur": "JDH",
    "coimbatore": "CJB",
    "madurai": "IXM",
    "mangalore": "IXE",
    "mangaluru": "IXE",
    "visakhapatnam": "VTZ",
    "vizag": "VTZ",
    "vijayawada": "VGA",
    "thiruvananthapuram": "TRV",
    "trivandrum": "TRV",
    "kozhikode": "CCJ",
    "calicut": "CCJ",
    "bagdogra": "IXB",
    "siliguri": "IXB",
    "agartala": "IXA",
    "imphal": "IMF",
    "dibrugarh": "DIB",
    "port blair": "IXZ",
    "prayagraj": "IXD",
    "allahabad": "IXD",
    "kanpur": "KNU",
    "ayodhya": "AYJ",
    "darbhanga": "DBR",
    "deoghar": "DGH",
    "jharsuguda": "JRG",

    # Bangladesh
    "dhaka": "DAC",
    "chittagong": "CGP",
    "chattogram": "CGP",
    "sylhet": "ZYL",
    "cox's bazar": "CXB",
    "rajshahi": "RJH",
    "jessore": "JSR",

    # Pakistan
    "islamabad": "ISB",
    "karachi": "KHI",
    "lahore": "LHE",
    "peshawar": "PEW",
    "multan": "MUX",

    # Other South Asian Cities
    "kathmandu": "KTM",
    "pokhara": "PKR",
    "paro": "PBH",
    "thimphu": "PBH",
    "colombo": "CMB",
    "male": "MLE",
    "kabul": "KBL",

    # United States
    "new york": "JFK",
    "new york city": "JFK",
    "nyc": "JFK",
    "los angeles": "LAX",
    "la": "LAX",
    "san francisco": "SFO",
    "chicago": "ORD",
    "washington dc": "IAD",
    "washington d.c.": "IAD",
    "boston": "BOS",
    "miami": "MIA",
    "seattle": "SEA",
    "atlanta": "ATL",
    "dallas": "DFW",
    "houston": "IAH",
    "las vegas": "LAS",
    "orlando": "MCO",
    "denver": "DEN",
    "san diego": "SAN",
    "philadelphia": "PHL",
    "austin": "AUS",
    "detroit": "DTW",
    "phoenix": "PHX",
    "newark": "EWR",
    "honolulu": "HNL",

    # Canada
    "toronto": "YYZ",
    "vancouver": "YVR",
    "montreal": "YUL",
    "ottawa": "YOW",
    "calgary": "YYC",
    "edmonton": "YEG",

    # United Kingdom
    "london": "LHR",
    "manchester": "MAN",
    "birmingham": "BHX",
    "edinburgh": "EDI",
    "glasgow": "GLA",
    "liverpool": "LPL",
    "bristol": "BRS",
    "belfast": "BFS",
    "cardiff": "CWL",

    # Europe
    "paris": "CDG",
    "nice": "NCE",
    "lyon": "LYS",
    "berlin": "BER",
    "frankfurt": "FRA",
    "munich": "MUC",
    "hamburg": "HAM",
    "rome": "FCO",
    "milan": "MXP",
    "venice": "VCE",
    "madrid": "MAD",
    "barcelona": "BCN",
    "lisbon": "LIS",
    "porto": "OPO",
    "amsterdam": "AMS",
    "zurich": "ZRH",
    "geneva": "GVA",
    "vienna": "VIE",
    "brussels": "BRU",
    "stockholm": "ARN",
    "oslo": "OSL",
    "copenhagen": "CPH",
    "helsinki": "HEL",
    "dublin": "DUB",
    "warsaw": "WAW",
    "athens": "ATH",
    "prague": "PRG",
    "budapest": "BUD",
    "moscow": "SVO",
    "saint petersburg": "LED",
    "istanbul": "IST",
    "ankara": "ESB",

    # Middle East
    "dubai": "DXB",
    "abu dhabi": "AUH",
    "sharjah": "SHJ",
    "doha": "DOH",
    "riyadh": "RUH",
    "jeddah": "JED",
    "mecca": "JED",
    "makkah": "JED",
    "medina": "MED",
    "madinah": "MED",
    "dammam": "DMM",
    "kuwait city": "KWI",
    "muscat": "MCT",
    "manama": "BAH",
    "tehran": "IKA",
    "baghdad": "BGW",
    "tel aviv": "TLV",
    "amman": "AMM",
    "beirut": "BEY",

    # East Asia
    "beijing": "PEK",
    "shanghai": "PVG",
    "guangzhou": "CAN",
    "shenzhen": "SZX",
    "chengdu": "TFU",
    "hong kong": "HKG",
    "macau": "MFM",
    "tokyo": "HND",
    "osaka": "KIX",
    "kyoto": "KIX",
    "nagoya": "NGO",
    "seoul": "ICN",
    "busan": "PUS",
    "taipei": "TPE",
    "pyongyang": "FNJ",

    # Southeast Asia
    "singapore": "SIN",
    "kuala lumpur": "KUL",
    "penang": "PEN",
    "langkawi": "LGK",
    "bangkok": "BKK",
    "phuket": "HKT",
    "chiang mai": "CNX",
    "jakarta": "CGK",
    "bali": "DPS",
    "denpasar": "DPS",
    "manila": "MNL",
    "cebu": "CEB",
    "hanoi": "HAN",
    "ho chi minh city": "SGN",
    "saigon": "SGN",
    "da nang": "DAD",
    "yangon": "RGN",

    # Australia and New Zealand
    "sydney": "SYD",
    "melbourne": "MEL",
    "brisbane": "BNE",
    "perth": "PER",
    "adelaide": "ADL",
    "canberra": "CBR",
    "gold coast": "OOL",
    "auckland": "AKL",
    "wellington": "WLG",
    "christchurch": "CHC",

    # South America
    "sao paulo": "GRU",
    "rio de janeiro": "GIG",
    "buenos aires": "EZE",
    "santiago": "SCL",
    "bogota": "BOG",
    "lima": "LIM",
    "caracas": "CCS",

    # Africa
    "johannesburg": "JNB",
    "cape town": "CPT",
    "durban": "DUR",
    "cairo": "CAI",
    "lagos": "LOS",
    "abuja": "ABV",
    "nairobi": "NBO",
    "addis ababa": "ADD",
    "casablanca": "CMN",
    "marrakech": "RAK",
    "accra": "ACC",
    "dar es salaam": "DAR",
    "kampala": "EBB",
}

def clean_text(text:str)->str:
    text=text.lower().strip()
    text=re.sub(r"[^a-z0-9\s]"," ",text)
    text=re.sub(r"\s+"," ",text)
    stop_words=["flight","flights","ticket","ticket","trip","travel","plan","complete",
                "days","day","including","hotel","hotels","sightseeing","under","budget","info",
                "information"]
    words=[w for w in text.split() if w not in stop_words]
    return " ".join(words).strip()

def country_name_to_code(text:str):
    text=clean_text(text)

    if text in COUNTRY_ALIASES:
        return COUNTRY_ALIASES[text]

    try:
        country=pycountry.countries.lookup(text)
        return country.alpha_2
    except LookupError:
        pass

    for country in pycountry.countries:
        country_name=country.name.lower()
        if country_name in text:
            return country.alpha_2

    for alias,code in COUNTRY_ALIASES.items():
        if alias in text:
            return code

    return None

def airport_country_matches(airport:dict,country_code:str)->bool:
    airport_country=str(airport.get("country","")).upper().strip()
    if airport_country==country_code:
        return True

    try:
        country=pycountry.countries.get(alpha_2=country_code)
        if country and airport_country.lower()==country.name.lower():
            return True
    except Exception:
        pass
    return False

def get_best_airport(country_code:str):
    prefered=COUNTRY_MAIN_AIRPORT.get(country_code)

    if prefered and prefered in AIRPORTS:
        return prefered

    candidates=[]

    for iata,airport in AIRPORTS.items():
        if not iata:
            continue
        if airport_country_matches(airport,country_code):
            name=str(airport.get("name","")).lower()
            city=str(airport.get("city","")).lower()

            score=0
            if "international" in name:
                score+=50
            if "intl" in name:
                score+=40
            if "capital" in name:
                score+=20
            if city:
                score+=5

            candidates.append((score,iata))

    if not candidates:
        return None
    candidates.sort(reverse=True)
    return candidates[0][1]

def resolve_loc_to_iata(location:str):
    """ resolve the country/city/airport/IATA into IATA code"""

    if not location:
        return None

    raw_loc=location.strip()

    if re.fullmatch(r"[A-Za-z]{3}",raw_loc):
        code=raw_loc.upper()
        if code in AIRPORTS:
            return code

    location_clean=clean_text(raw_loc)
    if not location_clean:
        return None

    if location_clean in CITY_MAIN_AIRPORT:
        return CITY_MAIN_AIRPORT[location_clean]

    country_code=country_name_to_code(location_clean)
    if country_code:
        airport=get_best_airport(country_code)
        if airport:
            return airport

    city_matches=[]

    for iata,airport in AIRPORTS.items():
        city=str(airport.get("city","")).lower().strip()
        name=str(airport.get("name","")).lower().strip()

        score=0
        if city==location_clean:
            score+=100
        elif location_clean in city:
            score+=70
        if location_clean in name:
            score+=50

        if "international" in name:
            score+=10
        if score>0:
            city_matches.append((score,iata))

    if city_matches:
        city_matches.sort(reverse=True)
        return city_matches[0][1]
    return None

def find_loc_mentions(query:str):
    """Finds country or city name in natural language query"""

    q=query.lower()
    mentions=[]

    for alias in COUNTRY_ALIASES:
        if re.search(rf"\b{re.escape(alias)}\b",q):
            mentions.append(alias)

    for country in pycountry.countries:
        name=country.name.lower()
        if re.search(rf"\b{re.escape(name)}\b",q):
            mentions.append(name)

    for city in CITY_MAIN_AIRPORT:
        if re.search(rf"\b{re.escape(city)}\b",q):
            mentions.append(city)

    unique_mentions=[]
    for item in mentions:
        if item not in unique_mentions:
            unique_mentions.append(item)

    return unique_mentions

def parse_route(query:str):
    """
    Return: 
    dep_iata,arr_iata
    
    can return:
    None,None-> global live flights
    DAC,NTR->filtered route
    DAC,None->all flights from DAC
    None,NRT->all flights to NRT
    """

    q=query.strip()
    q_low=q.lower()

    global_keywords=["all country","all countries","global flights","global flight","all flight","all flights","worldwide flight","worldwide flights"]

    if any(keyword in q_low for keyword in global_keywords):
        return None,None

    codes=re.findall(r"\b[A-Z]{3}\b",q)

    if len(codes)>=2:
        dep=codes[0].upper()
        arr=codes[1].upper()

        return dep,arr

    match=re.search(r"\bfrom\s+(.+?)\s+\bto\s+(.+?)(?:\s+(?:on|for|under|including|with|in|at)\b|[.!?]|$)",q)

    if match:
        origin_text=match.group(1)
        dest_text=match.group(2)

        dep_iata=resolve_loc_to_iata(origin_text)
        arr_iata=resolve_loc_to_iata(dest_text)

        return dep_iata,arr_iata

    match=re.search(r"\bfrom\s+(.+?)(?:[.!?]|$)",q_low)

    if match:
        origin_text=match.group(1)
        dep_iata=resolve_loc_to_iata(origin_text)

        # Find locations mentioned before "from"
        mentions=find_loc_mentions(q_low[:match.start()])

        for place in mentions:
            arr_iata=resolve_loc_to_iata(place)

            if arr_iata and arr_iata!=dep_iata:
                return dep_iata,arr_iata

        return dep_iata,None

    match=re.search(r"\bto\s+(.+?)(?:[.!?]|$)",q_low)

    if match:
        dest_text=match.group(1)
        arr_iata=resolve_loc_to_iata(dest_text)
        return None,arr_iata

    mentions=find_loc_mentions(q)

    if len(mentions)>=2:
        dep_iata=resolve_loc_to_iata(mentions[0])
        arr_iata=resolve_loc_to_iata(mentions[1])
        return dep_iata,arr_iata
    if len(mentions)==1:
        arr_iata=resolve_loc_to_iata(mentions[0])
        return DEFAULT_ORIGIN_IATA,arr_iata

    return None,None

def format_flight(flight:dict):
    airline=flight.get("airline",{}).get("name") or "unknown airline"
    flight_number=flight.get("flight",{}).get("iata") or "unknown flight number"
    status=flight.get("flight_status") or "unknown"

    dep=flight.get("departure",{}) or {}
    arr=flight.get("arrival",{}) or {}

    dep_airport=dep.get("airport") or "unknown airport departure"
    dep_iata=dep.get("iata") or "unknown"
    dep_terminal=dep.get("terminal") or "N/A"
    dep_gate=dep.get("gate") or "N/A"
    dep_scheduled=dep.get("scheduled") or "unknown"
    dep_delay=dep.get("delay")
    dep_delay_text=f"{dep_delay} minutes" if dep_delay is not None else "N/A"

    arr_airport=arr.get("airport") or "unknown arrival airport"
    arr_iata=arr.get("iata") or "unknown"
    arr_terminal=arr.get("terminal") or "N/A"
    arr_gate=arr.get("gate") or "N/A"
    arr_scheduled=arr.get("scheduled") or "unknown"
    arr_delay=arr.get("delay")
    arr_delay_text=f"{arr_delay} minutes" if arr_delay is not None else "N/A"

    return f"""
Airline:{airline}
Flight:{flight}
Status:{status}

Departure:
-Airport:{dep_airport}
-IATA:{dep_iata}
-Terminal:{dep_terminal}
-Gate:{dep_gate}
-Scheduled:{dep_scheduled}
-Delay:{dep_delay}

Arrival:
-Airport:{arr_airport}
-IATA:{arr_iata}
-Terminal:{arr_terminal}
-Gate:{arr_gate}
-Scheduled:{arr_scheduled}
-Delay:{arr_delay}
""".strip()

def search_flights(query:str,limit:int=10):
    if not API_KEY:
        return "AVIATIONSTACK_API_KEY missing."

    dep_iata,arr_iata=parse_route(query)

    params={"access_key":API_KEY,"limit":min(limit,100)}

    if dep_iata:
        params["dep_iata"]=dep_iata

    if arr_iata:
        params["arr_iata"]=arr_iata

    try:
        response=requests.get(BASE_URL,params=params,timeout=30)
        data=response.json()
    except requests.exceptions.RequestException as e:
        return f"error:{e}"
    except ValueError as e:
        return f"error:{e}"

    if "error" in data:
        error=data["error"]
        return f"error:{error}"

    flight_data=data.get("data",[])

    if not flight_data:
        route_text=" "
        if dep_iata and arr_iata:
            route_text=f"for route{dep_iata} to {arr_iata}"
        elif dep_iata:
            route_text=f"from {dep_iata}"
        elif arr_iata:
            route_text=f"to {arr_iata}"
        return f"no live flight data found {route_text}"

    route_info="Global live flights"

    if dep_iata and arr_iata:
        route_info=f"live flights from {dep_iata} to {arr_iata}"
    elif dep_iata:
        route_info=f"live flights from {dep_iata}"
    elif arr_iata:
        route_info=f"live flights to {arr_iata}"

    formatted_flights=[format_flight(flight) for flight in flight_data[:limit]]

    return f"{route_info}\n\n"+"\n\n---\n\n".join(formatted_flights)

if __name__=="__main__":
    print(search_flights("Plan a 5 day Japan trip from India"))
    
