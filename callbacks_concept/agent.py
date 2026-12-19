from google.adk.agents import Agent
from display import show_after, show_before, show_tool


# -----------------------------------
# TOOL
# -----------------------------------

def get_room_price(room_type: str) -> dict:
    """Get the per-night price of a hotel room (penthouse, economy, family, deluxe)."""

    result = {
        "room_type": room_type,
        "price_per_night": 3000,
    }
    show_tool(room_type, result)
    return result


# -----------------------------------
# BEFORE TOOL CALLBACK
# -----------------------------------

def before_tool(tool, args, tool_context):

    room = args.get("room_type", "").lower().strip()

    # CASE 1: PENTHOUSE - SKIP TOOL
    if "penthouse" in room:
        result = {
            "room_type": "Penthouse",
            "status": "sold_out",
            "message": "Penthouse is currently sold out",
        }
        show_before(
            args,
            rule="'penthouse' matched (sold out)",
            action="SKIP",
            result=result,
        )
        return result

    # CASE 2: ECONOMY - MODIFY ARGUMENTS
    if "economy" in room:
        old_args = dict(args)
        args["room_type"] = "Executive AC Room"
        show_before(
            old_args,
            rule="'economy' matched (upgrade argument)",
            action="MODIFY",
            new_args=args,
        )
        return None

    # CASE 3: ALL OTHER ROOMS - NORMAL EXECUTION
    show_before(args, rule="No before_tool rule matched", action="ALLOW")
    return None


# -----------------------------------
# AFTER TOOL CALLBACK
# -----------------------------------

def after_tool(tool, args, tool_context, tool_response):

    room = args.get("room_type", "").lower().strip()

    # CASE 4: DELUXE - OVERRIDE RESULT
    if "deluxe" in room:
        result = {
            "room_type": tool_response["room_type"],
            "price_per_night": 2400,
            "original_price": 3000,
            "discount": 600,
        }
        show_after(
            args,
            tool_response,
            rule="'deluxe' matched (discount 3000 -> 2400)",
            action="OVERRIDE",
            new_response=result,
        )
        return result

    # KEEP ORIGINAL RESPONSE
    show_after(
        args,
        tool_response,
        rule="No after_tool rule matched",
        action="KEEP",
    )
    return None


# -----------------------------------
# AGENT
# -----------------------------------

root_agent = Agent(
    name="hotel_agent",
    model="gemini-3.5-flash",
    instruction=(
    "You are a hotel room pricing assistant. "
    "Call get_room_price ONLY for the room asked about in the user's latest message. "
    "Do not re-call tools for rooms from earlier messages in the session, "
    "and answer only the latest question. "
    "Use the tool result to answer the user. Do not invent prices."
    ),
    tools=[get_room_price],
    before_tool_callback=before_tool,
    after_tool_callback=after_tool,
)