import os
import httpx
from dotenv import load_dotenv

load_dotenv()

WAQI_TOKEN = os.getenv("WAQI_TOKEN", "demo")
OWM_KEY    = os.getenv("OWM_API_KEY", "")

WAQI_BASE = "https://api.waqi.info"
OWM_BASE  = "https://api.openweathermap.org/data/2.5"

# Delhi bounding box — saare stations iske andar hain
DELHI_BOUNDS = "28.40,76.80,28.90,77.50"  # lat_min,lon_min,lat_max,lon_max

# In-memory cache — har 10 min mein refresh
_stations_cache: list[dict] = []
_cache_time: float = 0


async def fetch_all_delhi_stations() -> list[dict]:
    """
    WAQI bounding box API se Delhi ke SAARE live stations fetch karo.
    Hardcoded slugs ki zaroorat nahi — automatically sab aa jayenge.
    Cache 10 min ke liye rakho.
    """
    import time
    global _stations_cache, _cache_time

    # Cache valid hai toh wahi return karo
    if _stations_cache and (time.time() - _cache_time) < 600:
        return _stations_cache

    url = f"{WAQI_BASE}/map/bounds/?latlng={DELHI_BOUNDS}&token={WAQI_TOKEN}"
    try:
        async with httpx.AsyncClient(timeout=15) as client:
            r = await client.get(url)
        data = r.json()
        if data["status"] != "ok":
            return _stations_cache  # return old cache if available

        stations = []
        for s in data["data"]:
            try:
                aqi_val = s.get("aqi", "-")
                if aqi_val == "-" or aqi_val is None:
                    continue
                stations.append({
                    "station": s["station"]["name"],
                    "aqi":     int(aqi_val),
                    "lat":     s["lat"],
                    "lon":     s["lon"],
                    "source":  "live",
                })
            except Exception:
                continue

        if stations:
            _stations_cache = stations
            _cache_time = time.time()

        return _stations_cache

    except Exception:
        return _stations_cache  # fallback to old cache


async def fetch_all_stations() -> list[dict]:
    """
    fetch_all_stations — existing code ka drop-in replacement.
    Ab hardcoded slugs nahi, bounding box se saare stations aate hain.
    Detailed pollutant data (pm25, pm10, no2) bhi fetch karta hai.
    """
    stations = await fetch_all_delhi_stations()

    # Detailed data fetch karo har station ke liye
    detailed = []
    async with httpx.AsyncClient(timeout=10) as client:
        for s in stations:
            try:
                url = f"{WAQI_BASE}/feed/geo:{s['lat']};{s['lon']}/?token={WAQI_TOKEN}"
                r = await client.get(url)
                data = r.json()
                if data["status"] != "ok":
                    detailed.append(s)
                    continue
                d    = data["data"]
                iaqi = d.get("iaqi", {})
                detailed.append({
                    "station": s["station"],
                    "aqi":     d["aqi"],
                    "pm25":    iaqi.get("pm25", {}).get("v"),
                    "pm10":    iaqi.get("pm10", {}).get("v"),
                    "no2":     iaqi.get("no2",  {}).get("v"),
                    "so2":     iaqi.get("so2",  {}).get("v"),
                    "co":      iaqi.get("co",   {}).get("v"),
                    "o3":      iaqi.get("o3",   {}).get("v"),
                    "lat":     s["lat"],
                    "lon":     s["lon"],
                    "source":  "live",
                })
            except Exception:
                detailed.append(s)
                continue

    return detailed


async def search_station(query: str) -> list[dict]:
    """
    User jo bhi station naam daale — search karke results do.
    Example: search_station("rohini") → Rohini ka live AQI
    """
    # Pehle Delhi ke saare stations lo
    all_stations = await fetch_all_delhi_stations()

    query_lower = query.lower().strip()

    # Local match karo pehle (fast)
    matches = [
        s for s in all_stations
        if query_lower in s["station"].lower()
    ]

    if matches:
        return matches

    # WAQI search API try karo (broader search)
    try:
        url = f"{WAQI_BASE}/search/?keyword={query}&token={WAQI_TOKEN}"
        async with httpx.AsyncClient(timeout=10) as client:
            r = await client.get(url)
        data = r.json()
        if data["status"] != "ok":
            return []

        results = []
        for s in data["data"][:5]:  # top 5 results
            try:
                results.append({
                    "station": s["station"]["name"],
                    "aqi":     s.get("aqi", None),
                    "lat":     s["station"]["geo"][0],
                    "lon":     s["station"]["geo"][1],
                    "source":  "live",
                })
            except Exception:
                continue
        return results

    except Exception:
        return []


async def fetch_aqi_by_coords(lat: float, lon: float) -> dict | None:
    """Nearest station ka AQI by coordinates — unchanged."""
    url = f"{WAQI_BASE}/feed/geo:{lat};{lon}/?token={WAQI_TOKEN}"
    try:
        async with httpx.AsyncClient(timeout=10) as client:
            r = await client.get(url)
        data = r.json()
        if data["status"] != "ok":
            return None
        d    = data["data"]
        iaqi = d.get("iaqi", {})
        return {
            "aqi":     d["aqi"],
            "pm25":    iaqi.get("pm25", {}).get("v"),
            "pm10":    iaqi.get("pm10", {}).get("v"),
            "no2":     iaqi.get("no2",  {}).get("v"),
            "so2":     iaqi.get("so2",  {}).get("v"),
            "co":      iaqi.get("co",   {}).get("v"),
            "o3":      iaqi.get("o3",   {}).get("v"),
            "station": d["city"]["name"],
            "lat":     d["city"]["geo"][0],
            "lon":     d["city"]["geo"][1],
            "source":  "live",
        }
    except Exception:
        return None


async def fetch_aqi_by_name(station_name: str) -> dict | None:
    """
    Station naam se directly AQI fetch karo.
    Example: fetch_aqi_by_name("Rohini") → live AQI
    """
    url = f"{WAQI_BASE}/feed/{station_name}/?token={WAQI_TOKEN}"
    try:
        async with httpx.AsyncClient(timeout=10) as client:
            r = await client.get(url)
        data = r.json()
        if data["status"] != "ok":
            # Try search fallback
            results = await search_station(station_name)
            if results:
                return await fetch_aqi_by_coords(results[0]["lat"], results[0]["lon"])
            return None
        d    = data["data"]
        iaqi = d.get("iaqi", {})
        return {
            "aqi":     d["aqi"],
            "pm25":    iaqi.get("pm25", {}).get("v"),
            "pm10":    iaqi.get("pm10", {}).get("v"),
            "no2":     iaqi.get("no2",  {}).get("v"),
            "station": d["city"]["name"],
            "lat":     d["city"]["geo"][0],
            "lon":     d["city"]["geo"][1],
            "source":  "live",
        }
    except Exception:
        return None


async def fetch_weather(lat: float, lon: float) -> dict | None:
    """Weather data from OpenWeatherMap — unchanged."""
    if not OWM_KEY:
        return None
    url = f"{OWM_BASE}/weather?lat={lat}&lon={lon}&appid={OWM_KEY}&units=metric"
    try:
        async with httpx.AsyncClient(timeout=10) as client:
            r = await client.get(url)
        d = r.json()
        return {
            "temperature": d["main"]["temp"],
            "humidity":    d["main"]["humidity"],
            "wind_speed":  d["wind"]["speed"],
            "wind_deg":    d["wind"].get("deg", 0),
            "description": d["weather"][0]["description"],
        }
    except Exception:
        return None