import asyncio
import time
import warnings

warnings.filterwarnings("ignore", message=r"\[EXPERIMENTAL\]")

from dotenv import load_dotenv

load_dotenv("streaming_bot/.env")  # Script mode mein .env manually load karna padta hai

from google.adk.agents.run_config import RunConfig, StreamingMode
from google.adk.runners import Runner
from google.adk.sessions import InMemorySessionService
from google.genai import types
from stream_agent.agent import root_agent

load_dotenv("stream_agent/.env")

APP_NAME = "chatbot"
USER_ID = "demo_user_amaan"

# 1. SessionService aur Runner setup
session_service = InMemorySessionService()
runner = Runner(agent=root_agent, app_name=APP_NAME, session_service=session_service)
session = asyncio.run(
    session_service.create_session(app_name=APP_NAME, user_id=USER_ID)
)


def _extract_text(obj) -> str:
    """Safely extract text whether obj is a str or a Content object."""
    if obj is None:
        return ""
    if isinstance(obj, str):
        return obj
    parts = getattr(obj, "parts", None)
    if parts:
        return "".join(
            p.text
            for p in parts
            if getattr(p, "text", None) and not getattr(p, "thought", False)
        )
    return ""


# 2. Streaming runner helper (clean terminal output + timestamps)
def ask_streaming(session_id: str, title: str, prompt: str) -> None:
    print("\n" + "=" * 68)
    print(f"  {title}")
    print("=" * 68)
    print(f"User : {prompt}\n")

    message = types.Content(role="user", parts=[types.Part(text=prompt)])
    start = time.perf_counter()
    first_text_at = None
    in_text_stream = False
    saw_partial_text = False
    pending_tool_calls = 0

    def stamp() -> str:
        return f"[+{time.perf_counter() - start:4.1f}s]"

    def end_text_line() -> None:
        nonlocal in_text_stream
        if in_text_stream:
            print()
            in_text_stream = False

    for event in runner.run(
        user_id=USER_ID,
        session_id=session_id,
        new_message=message,
        run_config=RunConfig(streaming_mode=StreamingMode.SSE),
    ):
        # A. Tool call triggered by the model
        calls = event.get_function_calls()
        if calls:
            end_text_line()
            pending_tool_calls += len(calls)
            for call in calls:
                print(
                    f"{stamp()} [TOOL CALL]   {call.name}({call.args})",
                    flush=True,
                )
            continue

        # B. Final dict returned by the tool back to the model
        responses = event.get_function_responses()
        if responses:
            end_text_line()
            pending_tool_calls = max(0, pending_tool_calls - len(responses))
            saw_partial_text = False
            for resp in responses:
                print(
                    f"{stamp()} [TOOL RESULT] {resp.name} -> {resp.response}",
                    flush=True,
                )
            continue

        # C. Safely read text from content or message (str or Content)
        raw_text = _extract_text(event.content) or _extract_text(
            getattr(event, "message", None)
        )
        if not raw_text:
            continue

        # D. Inside a tool call -> live internal progress updates
        if pending_tool_calls > 0:
            end_text_line()
            print(f"{stamp()} {raw_text.rstrip()}", flush=True)
            continue

        # E. Normal streamed text chunks from the LLM
        if event.partial:
            if not in_text_stream:
                if first_text_at is None:
                    first_text_at = time.perf_counter() - start
                print(f"{stamp()} Agent: ", end="", flush=True)
                in_text_stream = True
            saw_partial_text = True
            print(raw_text, end="", flush=True)
            continue

        # F. Fallback: agar partial chunks na milein
        if event.is_final_response() and not saw_partial_text:
            first_text_at = time.perf_counter() - start
            print(f"{stamp()} Agent: {raw_text}", flush=True)

    end_text_line()
    total = time.perf_counter() - start
    ttft = f"{first_text_at:.1f}s" if first_text_at is not None else "n/a"
    print(f"\n-- Done in {total:.1f}s | First text token at: {ttft} --")


# 3. Three demos in sequence
def main() -> None:
    print("\n" + "#" * 68)
    print("  GOOGLE ADK STREAMING DEMO (Terminal Edition)")
    print("#" * 68)

    # Demo 1: Pure text streaming (bina tool ke)
    ask_streaming(
        session.id,
        "DEMO 1: Normal Text Streaming (No Tool)",
        "Explain SSE streaming in 2 crisp lines.",
    )
    time.sleep(1.0)

    # Demo 2: Normal tool call (2.5s silent wait, koi internal step nahi)
    ask_streaming(
        session.id,
        "DEMO 2: Normal Tool Call (No Internal Progress)",
        "What is the AQI in Delhi right now?",
    )
    time.sleep(1.0)

    # Demo 3: Streaming tool call (live internal helper steps + final answer)
    ask_streaming(
        session.id,
        "DEMO 3: Streaming Tool Call (Live Internal Steps)",
        "What's the weather in Delhi? Then suggest 2 quick tips for today.",
    )


if __name__ == "__main__":
    main()