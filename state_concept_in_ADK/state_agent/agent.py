from google.adk.agents.llm_agent import Agent
from google.adk.tools import ToolContext

DESTINATION_COST_PER_DAY = {
    "goa": 4500,
    "manali": 3500,
    "jaipur": 3000,
}


def save_destination_choice(destination: str, tool_context: ToolContext) -> dict:
    """Save the trip destination the traveler wants to visit.
    Call this whenever the traveler picks or changes a destination."""
    tool_context.state["selected_destination"] = destination.lower()
    return {"status": "saved", "destination": destination}


def estimate_trip_cost(days: int, tool_context: ToolContext) -> dict:
    """Estimate the total trip cost for a given number of days based on the selected destination."""
    destination = tool_context.state.get("selected_destination")
    if destination is None:
        return {"status": "error", "message": "No destination selected yet."}
    per_day = DESTINATION_COST_PER_DAY.get(destination)
    if per_day is None:
        return {"status": "error", "message": f"No cost data found for {destination}."}
    return {
        "status": "success",
        "destination": destination,
        "days": days,
        "estimated_cost_inr": per_day * days,
    }


root_agent = Agent(
    model="gemini-3.5-flash",
    name="state_agent",
    description="A helpful trip planning assistant.",
    instruction="""You are a trip planning assistant.
The traveler's name is {traveler_name?}.
Greet the traveler by name.

Planning style: {style?}
If a planning style is set, tailor your suggestions to that style.

When the traveler chooses or changes a destination, call save_destination_choice.
When the traveler asks for a trip cost estimate or specifies days for their trip, call estimate_trip_cost.
Keep answers short.""",
    tools=[save_destination_choice, estimate_trip_cost],
    output_key="final_reply",
)