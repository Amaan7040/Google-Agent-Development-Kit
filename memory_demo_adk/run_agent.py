import asyncio
import json
import os
import sqlite3
import sys
import time

from dotenv import load_dotenv
from google.adk.memory import InMemoryMemoryService, SqliteMemoryService
from google.adk.runners import Runner
from google.adk.sessions import InMemorySessionService
from google.genai import types

# Ensure Rs/INR symbol and ANSI colors render cleanly on Windows terminals
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")
if os.name == "nt":
    os.system("")

load_dotenv("memory_concept/.env")

from memory_concept.agent import root_agent

APP_NAME = "memory_demo"
DB_PATH = "BaristaAI_cafe_memory.db"


class C:
    RESET = "\033[0m"
    BOLD = "\033[1m"
    DIM = "\033[2m"
    CYAN = "\033[96m"
    GREEN = "\033[92m"
    YELLOW = "\033[93m"
    MAGENTA = "\033[95m"
    RED = "\033[91m"


def print_banner():
    line = "=" * 70
    print(f"\n{C.BOLD}{C.CYAN}{line}{C.RESET}")
    print(f"{C.BOLD}{C.CYAN}  BARISTA-AI CAFE  |  Agentic Memory & Menu Assistant{C.RESET}")
    print(f"{C.DIM}  Model: gemini-3.5-flash  |  Storage: {DB_PATH}{C.RESET}")
    print(f"{C.BOLD}{C.CYAN}{line}{C.RESET}")


def print_session_header(session_num: int, title: str, session):
    print(f"\n{C.BOLD}{C.YELLOW}{'-' * 70}{C.RESET}")
    print(
        f"{C.BOLD}{C.YELLOW}SESSION {session_num}: {title}{C.RESET} "
        f"{C.DIM}(user: {session.user_id} | id: {session.id[:8]}){C.RESET}"
    )
    print(f"{C.BOLD}{C.YELLOW}{'-' * 70}{C.RESET}")


def live_cooldown(seconds: int, label: str = "Rate-limit cooldown"):
    for remaining in range(seconds, 0, -1):
        sys.stdout.write(
            f"\r{C.DIM}  [WAIT] {label}: {remaining:2d}s remaining...{C.RESET}"
        )
        sys.stdout.flush()
        time.sleep(1)
    sys.stdout.write("\r\033[K")
    sys.stdout.flush()


session_service = InMemorySessionService()
# memory_service = InMemoryMemoryService()
memory_service = SqliteMemoryService(f"sqlite:///{DB_PATH}")

runner = Runner(
    agent=root_agent,
    app_name=APP_NAME,
    session_service=session_service,
    memory_service=memory_service,
)


def chat(session, text: str):
    message = types.Content(role="user", parts=[types.Part(text=text)])
    print(f"\n{C.BOLD}{C.CYAN}[USER - {session.user_id.upper()}]{C.RESET}")
    print(f"  {text}\n")

    for attempt in range(3):
        try:
            for event in runner.run(
                user_id=session.user_id,
                session_id=session.id,
                new_message=message,
            ):
                if event.is_final_response() and event.content and event.content.parts:
                    reply = event.content.parts[0].text.strip()
                    print(f"{C.BOLD}{C.GREEN}[BaristaAI]{C.RESET}")
                    for line in reply.splitlines():
                        print(f"  {line}")
            break
        except Exception as e:
            if "429" in str(e) or "RESOURCE_EXHAUSTED" in str(e):
                print(f"{C.RED}  [WARN] Free-tier 5 RPM limit hit.{C.RESET}")
                live_cooldown(22, "Waiting for quota reset")
            else:
                raise

    print()
    # Free Tier limit = 5 RPM (1 req every 12s). 15s cooldown keeps requests safe.
    live_cooldown(15, "Free-tier 5 RPM cooldown")


def save_to_memory(session):
    session = asyncio.run(
        session_service.get_session(
            app_name=APP_NAME, user_id=session.user_id, session_id=session.id
        )
    )
    asyncio.run(memory_service.add_session_to_memory(session))
    print(
        f"{C.MAGENTA}  [SAVED] Full session [{session.id[:8]}] stored in SQLite memory.{C.RESET}"
    )


def save_latest_turn_to_memory(session):
    """Saves only the last 2 events (latest user message + agent reply)."""
    session = asyncio.run(
        session_service.get_session(
            app_name=APP_NAME, user_id=session.user_id, session_id=session.id
        )
    )
    asyncio.run(
        memory_service.add_events_to_memory(
            app_name=APP_NAME,
            user_id=session.user_id,
            session_id=session.id,
            events=session.events[-2:],
        )
    )
    print(
        f"{C.MAGENTA}  [SAVED] Latest turn of session [{session.id[:8]}] stored in SQLite memory.{C.RESET}"
    )


def _extract_readable_text(raw_content) -> str:
    """Extracts clean text from SQLite JSON event content."""
    if not raw_content:
        return ""
    if isinstance(raw_content, str):
        try:
            data = json.loads(raw_content)
            parts = data.get("parts", [])
            texts = [p.get("text", "").strip() for p in parts if p.get("text")]
            return " ".join(texts)
        except Exception:
            return raw_content.strip()
    return str(raw_content)


def show_memory():
    """Prints stored memory in a clean, readable terminal block."""
    print(f"\n{C.BOLD}{C.MAGENTA}+-- STORED SQLITE MEMORY --------------------------------------------+{C.RESET}")

    if hasattr(memory_service, "_session_events"):
        store = memory_service._session_events
        if not store:
            print(f"{C.DIM}| (empty){C.RESET}")
        for (_, user), sessions in store.items():
            print(f"{C.MAGENTA}|{C.RESET} {C.BOLD}User:{C.RESET} {user}")
            for session_id, events in sessions.items():
                print(f"{C.MAGENTA}|{C.RESET}   {C.DIM}Session {session_id[:8]}:{C.RESET}")
                for event in events:
                    text = " ".join(p.text for p in event.content.parts if p.text)
                    short = (text[:85] + "...") if len(text) > 85 else text
                    print(f"{C.MAGENTA}|{C.RESET}     - [{event.author}] {short}")

    elif os.path.exists(DB_PATH):
        conn = sqlite3.connect(DB_PATH)
        cursor = conn.cursor()
        tables = [
            row[0]
            for row in cursor.execute(
                "SELECT name FROM sqlite_master WHERE type='table';"
            ).fetchall()
        ]
        if not tables:
            print(f"{C.DIM}| (empty){C.RESET}")
        for table in tables:
            rows = cursor.execute(f"SELECT * FROM {table}").fetchall()
            cols = [desc[0] for desc in cursor.description]
            print(
                f"{C.MAGENTA}|{C.RESET} Table: {C.BOLD}{table}{C.RESET} "
                f"{C.DIM}({len(rows)} total records in {DB_PATH}){C.RESET}"
            )
            for row in rows[-4:]:
                record = dict(zip(cols, row))
                user = record.get("user_id", "amaan")
                sess = str(record.get("session_id", ""))[:8]
                author = record.get("author", "event")
                raw_text = record.get("content") or record.get("text") or str(row)
                clean_text = _extract_readable_text(raw_text).replace("\n", " ")
                if len(clean_text) > 78:
                    clean_text = clean_text[:78] + "..."
                print(
                    f"{C.MAGENTA}|{C.RESET}   - {C.DIM}[{user} | {sess}]{C.RESET} "
                    f"{C.BOLD}{author}:{C.RESET} {clean_text}"
                )
        conn.close()
    else:
        print(f"{C.DIM}| (empty){C.RESET}")

    print(f"{C.BOLD}{C.MAGENTA}+--------------------------------------------------------------------+{C.RESET}")


if __name__ == "__main__":
    print_banner()

    # --- SESSION 1: Save Order, Allergy & Fitness Preference ---
    s1 = asyncio.run(session_service.create_session(app_name=APP_NAME, user_id="amaan"))
    print_session_header(1, "Preference & Allergy Registration", s1)
    chat(
        s1,
        "One Classic Cold Coffee please — less sweet, strictly no butter as I am allergic, and remember I prefer high-protein food after workouts.",
    )
    save_to_memory(s1)
    show_memory()

    # --- SESSION 2: Usual Order + Allergy Trap + High-Protein Pick ---
    s2 = asyncio.run(session_service.create_session(app_name=APP_NAME, user_id="amaan"))
    print_session_header(2, "Allergy Trap & High-Protein Combo", s2)
    chat(
        s2,
        "Give me my usual cold coffee, a French Butter Croissant, and suggest one non-veg item with >30g protein. Also give total price and calories.",
    )
    save_latest_turn_to_memory(s2)

    # --- SESSION 3: Past Visit Recall + Budget Tea ---
    s3 = asyncio.run(session_service.create_session(app_name=APP_NAME, user_id="amaan"))
    print_session_header(3, "Memory Recall & Budget Tea", s3)
    chat(
        s3,
        "What is my allergy and usual coffee from earlier visits, and suggest one hot tea under ₹150?",
    )

    print(f"\n{C.BOLD}{C.CYAN}{'=' * 70}{C.RESET}")
    print(f"{C.BOLD}{C.GREEN}  [DONE] All BaristaAI sessions completed.{C.RESET}")
    print(f"{C.BOLD}{C.CYAN}{'=' * 70}{C.RESET}\n")