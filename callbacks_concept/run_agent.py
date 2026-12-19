import asyncio
import time
from dotenv import load_dotenv
from google.adk.runners import Runner
from google.adk.sessions import InMemorySessionService
from google.genai import types

load_dotenv()

from agent import root_agent
from display import (
    record_case,
    reset_trace,
    show_banner,
    show_case_footer,
    show_case_header,
    show_llm_call,
    show_summary,
    show_to_llm,
)

APP_NAME = "callbacks_demo"
USER_ID = "amaan"
SESSION_ID = "session_1"

CASES = [
    {
        "room": "Penthouse",
        "title": "BEFORE_TOOL -> SKIP TOOL (SOLD OUT)",
        "query": "What is the price of a penthouse room?",
        "takeaway": (
            "before_tool returned a dict to skip the actual tool. "
            "after_tool still ran with that dict, and the same result "
            "was sent to the LLM."
        ),
    },
    {
        "room": "Economy",
        "title": "BEFORE_TOOL -> MODIFY ARGS",
        "query": "How much does an economy room cost?",
        "takeaway": (
            "before_tool changed 'economy' to 'Executive AC Room' and "
            "returned None. Both the tool and after_tool received the "
            "modified argument."
        ),
    },
    {
        "room": "Family",
        "title": "NORMAL EXECUTION (PASS-THROUGH)",
        "query": "Tell me the price of a family room.",
        "takeaway": (
            "Both callbacks returned None. The tool ran normally and "
            "its original output went straight to the LLM unchanged."
        ),
    },
    {
        "room": "Deluxe",
        "title": "AFTER_TOOL -> OVERRIDE RESPONSE (DISCOUNT)",
        "query": "What is the price of a deluxe room?",
        "takeaway": (
            "before_tool allowed the tool to run (returned 3000), and "
            "after_tool returned a new dict to override the price to "
            "2400 (600 discount)."
        ),
    },
]


async def main() -> None:
    session_service = InMemorySessionService()
    await session_service.create_session(
        app_name=APP_NAME,
        user_id=USER_ID,
        session_id=SESSION_ID,
    )

    runner = Runner(
        agent=root_agent,
        app_name=APP_NAME,
        session_service=session_service,
    )

    show_banner(root_agent.name, USER_ID, SESSION_ID)

    for index, case in enumerate(CASES, start=1):
        reset_trace()
        show_case_header(index, len(CASES), case["title"], case["query"])

        message = types.Content(
            role="user",
            parts=[types.Part(text=case["query"])],
        )

        start = time.perf_counter()
        response_parts = []
        status = "DONE"

        try:
            async for event in runner.run_async(
                user_id=USER_ID,
                session_id=SESSION_ID,
                new_message=message,
            ):
                if event.content and event.content.parts:
                    for part in event.content.parts:
                        fc = getattr(part, "function_call", None)
                        if fc:
                            show_llm_call(fc.name, fc.args)
                        fr = getattr(part, "function_response", None)
                        if fr:
                            show_to_llm(fr.response)

                    if event.is_final_response():
                        text = "".join(p.text for p in event.content.parts if p.text)
                        if text:
                            response_parts.append(text)
        except Exception as exc:
            status = "ERROR"
            response_parts.append(f"{type(exc).__name__}: {exc}")

        elapsed = time.perf_counter() - start
        final_text = "\n".join(response_parts) or "(No text response returned)"

        show_case_footer(
            final_text,
            elapsed,
            case["takeaway"],
            is_error=(status == "ERROR"),
        )
        record_case(index, case["room"], status, elapsed)

        if index < len(CASES):
            await asyncio.sleep(2)

    show_summary()


if __name__ == "__main__":
    asyncio.run(main())