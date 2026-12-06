import asyncio
import json

from dotenv import load_dotenv

load_dotenv("state_agent/.env")  # adk web does this for you; a script must do it itself

from google.adk.runners import Runner
from google.adk.sessions import InMemorySessionService
from google.genai import types

from state_agent.agent import root_agent  # <- your existing agent

APP_NAME = "session_agent"
USER_ID = "Amaan"

# ---------------------------------------------------------------
# 1. SessionService: where sessions are stored
# ---------------------------------------------------------------
session_service = InMemorySessionService()

# ---------------------------------------------------------------
# 2. Runner: connects the agent to the session service
# ---------------------------------------------------------------
runner = Runner(
    agent=root_agent,
    app_name=APP_NAME,
    session_service=session_service,
)


# ---------------------------------------------------------------
# 3. Create a session (one conversation)
#    Session services are async, so we wrap the call in asyncio.run()
# ---------------------------------------------------------------
def create_session():
    session = asyncio.run(
        session_service.create_session(
            app_name=APP_NAME,
            user_id=USER_ID,
            state={"traveler_name": "Nitish"},
        )
    )
    print("\n" + "=" * 65)
    print(f"SESSION CREATED | ID: {session.id}")
    print(f"Initial State   : {json.dumps(dict(session.state))}")
    print("=" * 65 + "\n")
    return session


# ---------------------------------------------------------------
# Helper: Fetch fresh session state
# ---------------------------------------------------------------
def get_current_state(session_id: str) -> dict:
    session = asyncio.run(
        session_service.get_session(
            app_name=APP_NAME,
            user_id=USER_ID,
            session_id=session_id,
        )
    )
    return dict(session.state)


# ---------------------------------------------------------------
# 4. Send one message to a session through the Runner
#    and log behind-the-scenes state changes
# ---------------------------------------------------------------
turn_count = 0


def ask(session_id: str, text: str, state_delta: dict | None = None):
    global turn_count
    turn_count += 1

    print(f"=== TURN {turn_count} " + "=" * 54)
    print(f"[User]          : {text}")
    if state_delta:
        print(f"[Input Delta]   : {json.dumps(state_delta)}")

    message = types.Content(
        role="user",
        parts=[types.Part(text=text)],
    )

    for event in runner.run(
        user_id=USER_ID,
        session_id=session_id,
        new_message=message,
        state_delta=state_delta,
    ):
        # Track tool calls made by the agent
        if event.get_function_calls():
            for fn in event.get_function_calls():
                print(f"[Tool Call]     : {fn.name}({fn.args})")

        # Track behind-the-scenes state deltas emitted on events
        if event.actions and event.actions.state_delta:
            print(f"[Event Delta]   : {json.dumps(event.actions.state_delta)}")

        # Track final response for this turn
        if event.is_final_response() and event.content and event.content.parts:
            reply = event.content.parts[0].text.strip()
            print(f"[Agent]         : {reply}")

    # Snapshot of state right after this turn completes
    current_state = get_current_state(session_id)
    print("[State After Turn]:")
    for k, v in current_state.items():
        val_str = str(v).replace("\n", " ")
        print(f"    • {k:<22} : {val_str}")
    print("=" * 65 + "\n")


# ---------------------------------------------------------------
# 5. Look at the session's final state at the very end
#    Fetch the session fresh: the object from create_session is a stale copy
# ---------------------------------------------------------------
def show_state(session_id: str):
    session = asyncio.run(
        session_service.get_session(
            app_name=APP_NAME,
            user_id=USER_ID,
            session_id=session_id,
        )
    )
    print("=" * 65)
    print("FINAL SESSION STATE")
    print("=" * 65)
    for key, value in session.state.items():
        val_str = str(value).replace("\n", " ")
        print(f"  • {key:<22} : {val_str}")
    print("=" * 65 + "\n")


# ---------------------------------------------------------------
# Demo
# ---------------------------------------------------------------
chat_1 = create_session()

ask(chat_1.id, "Suggest places for a weekend trip.", state_delta={"style": "budget"})
ask(chat_1.id, "Let's go with Manali for 3 days.", state_delta={"style": "adventure"})
ask(chat_1.id, "Actually, switch to Goa for 4 days.", state_delta={"style": "luxury"})

show_state(chat_1.id)