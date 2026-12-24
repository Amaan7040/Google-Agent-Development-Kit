import asyncio
from typing import AsyncGenerator
from google.adk.agents import Agent
from google.adk.events import Event


# ---------------------------------------------------------------
# Internal helper functions (simulate real work inside the tool)
# ---------------------------------------------------------------
async def _connect_weather_service() -> None:
    """Simulate opening a connection to a weather API."""
    await asyncio.sleep(2.0)


async def _fetch_raw_forecast(city: str) -> dict:
    """Simulate fetching raw data from an external API."""
    await asyncio.sleep(2.5)
    return {
        "city": city,
        "temp_c": 31,
        "sky": "sunny",
        "humidity": "45%",
    }


async def _format_forecast(raw: dict) -> dict:
    """Simulate cleaning/formatting the payload for the LLM."""
    await asyncio.sleep(1.5)
    return {
        "city": raw["city"],
        "temperature_c": raw["temp_c"],
        "condition": raw["sky"],
        "humidity": raw["humidity"],
    }


# ---------------------------------------------------------------
# Tool 1: NORMAL tool (NO internal streaming)
# - Terminal stays silent until the full 2.5s task finishes
# ---------------------------------------------------------------
async def get_air_quality(city: str) -> dict:
    """Get the current Air Quality Index (AQI) for a city."""
    await asyncio.sleep(2.5)
    return {
        "city": city,
        "aqi": 182,
        "category": "Moderate",
        "advice": "Avoid long outdoor workouts in heavy traffic areas.",
    }


# ---------------------------------------------------------------
# Tool 2: STREAMING tool (AsyncGenerator)
# - yield Event(message=..., partial=True) -> live update to user
# - yield dict (once, at the end)          -> final result for LLM
# ---------------------------------------------------------------
async def get_weather(city: str) -> AsyncGenerator[Event | dict, None]:
    """Get the current weather for a city with live internal updates."""
    yield Event(
        message="  [step 1/3] _connect_weather_service() -> connecting...\n",
        partial=True,
    )
    await _connect_weather_service()

    yield Event(
        message=f"  [step 2/3] _fetch_raw_forecast('{city}') -> querying API...\n",
        partial=True,
    )
    raw_data = await _fetch_raw_forecast(city)

    yield Event(
        message="  [step 3/3] _format_forecast(raw_data) -> formatting output...\n",
        partial=True,
    )
    final_result = await _format_forecast(raw_data)

    # Sirf ye final dict model ko wapas bheja jaata hai
    yield final_result


# Original repo ka optional callback (har complete response par ek baar chalta hai)
def show_callback(callback_context, llm_response):
    if llm_response.partial:
        return None
    print(" [cb] ", end="", flush=True)


root_agent = Agent(
    name="streaming_bot",
    model="gemini-3.5-flash",  # Repo wala model; agar aapke setup mein error aaye to supported model name daal dein
    description="Demo chatbot comparing normal streaming, normal tools, and streaming tools.",
    instruction=(
        "You are a friendly, helpful assistant. "
        "Use get_air_quality whenever asked about AQI or pollution. "
        "Use get_weather whenever asked about weather or temperature. "
        "Keep your replies crisp and clear."
    ),
    tools=[get_air_quality, get_weather],
    # after_model_callback=show_callback,
)