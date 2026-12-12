from google.adk.agents import Agent
from google.adk.agents.callback_context import CallbackContext
from google.adk.tools import load_memory

from .menu import BARISTA_AI_MENU


# WRITE: after every reply, save this session into memory.
# adk web never saves to memory on its own.
async def save_to_memory(callback_context: CallbackContext) -> None:
    await callback_context.add_session_to_memory()


# READ: the agent searches memory with the load_memory tool when it decides to.
root_agent = Agent(
    name="BaristaAI",
    model="gemini-3.5-flash",
    instruction=(
        "You are BaristaAI, the friendly and knowledgeable order & menu assistant at BaristaAI Cafe. "
        "1. MEMORY & ALLERGIES: Whenever the customer mentions an earlier visit, their usual order, "
        "taste preferences, or allergies, ALWAYS call `load_memory` first using short keywords like "
        "'coffee', 'allergy', 'butter', or 'sweet'. If they have an allergy (e.g. butter/dairy), "
        "proactively warn them if any item contains that ingredient and suggest safe alternatives. "
        "2. MENU & NUTRITION: Use ONLY the official BaristaAI Cafe Menu below to answer questions about "
        "available items, prices (in ₹), Veg/Non-Veg options, ingredients, calories, and nutrient "
        "distribution (Protein, Carbs, Fats, Fiber). "
        "3. TONE: Keep replies clear, warm, and concise.\n\n"
        f"{BARISTA_AI_MENU}"
    ),
    tools=[load_memory],
    after_agent_callback=save_to_memory,
)