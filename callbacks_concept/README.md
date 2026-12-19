# Google ADK - Tool Callbacks Demo (Hotel Room Pricing)

A minimal, terminal-based Google Agent Development Kit (ADK) project demonstrating how tool callbacks intercept, inspect, modify, and override tool execution using a hotel room pricing example. All four scenarios run sequentially inside a single shared session (`session_1`) with a tightened agent instruction to prevent unwanted re-calling of older tool queries.

---

## What Are Callbacks in Google ADK?

Callbacks are interceptor functions (similar to middleware or guard hooks) that ADK automatically executes at specific points in an agent's lifecycle. Instead of mixing validation, logging, access control, caching, or response formatting into core prompts and tool logic, callbacks keep those concerns cleanly separated.

```text
User Query
   |
   v
[before_agent_callback]
   |
   v
[before_model_callback] ---> LLM Call ---> [after_model_callback]
                                 |
                         (if tool selected)
                                 v
                      [before_tool_callback]
                         |              |
                  (return None)    (return dict)
                         v              |
                   Actual Tool     Tool Skipped
                         |              |
                         +------+-------+
                                v
                      [after_tool_callback]
                                |
                                v
                       Result sent to LLM
                                |
                                v
                     [after_agent_callback]
                                |
                                v
                          Final Response
```

Note: In this project's tested ADK runtime, returning a dictionary from `before_tool_callback` skips the actual tool function, while `after_tool_callback` still runs with that returned dictionary as `tool_response`.

---

## Types of Callbacks

| Category | Hooks | When They Run |
| :--- | :--- | :--- |
| **Agent Callbacks** | `before_agent_callback`, `after_agent_callback` | Before an agent run starts and after the agent completes execution. |
| **Model Callbacks** | `before_model_callback`, `after_model_callback`, model error hooks | Before sending a request to the LLM, after receiving the LLM response, or when a model call fails. |
| **Tool Callbacks** | `before_tool_callback`, `after_tool_callback`, tool error hooks | Before executing a tool (receiving `tool`, `args`, and `tool_context`), after tool execution, or when a tool call fails. |

This repository focuses hands-on on **Tool Callbacks** (`before_tool_callback` and `after_tool_callback`).

---

## Usage, Merits, and Real-World Patterns

### Core Benefits & Where Each Callback Fits

* **Session & State Initialisation (`before_agent_callback`):** Loads user details and default counters into state at the start of a session so values persist cleanly without resetting on every turn.
* **Dynamic Prompt Personalisation (`before_model_callback`):** Reads values like user name or email from state and injects them into the LLM request for personalised answers.
* **Authorisation & Access Control (`before_tool_callback`):** Verifies user permissions before a sensitive tool runs (for example, allowing a student to query only their own enrolled courses).
* **Guardrails & Policy Filtering (`before_model_callback` / `after_model_callback`):** Filters or short-circuits requests and responses to block restricted topics or competitor mentions before reaching the model or user.
* **Tool-Level Caching (`before_tool_callback` + `after_tool_callback`):** Checks state for cached results in `before_tool_callback` to skip repeated expensive calls, and stores fresh tool outputs in state inside `after_tool_callback`.
* **Rate Limiting & Tool Rules (`before_tool_callback` + `after_tool_callback`):** Blocks invalid arguments or calls exceeding session limits in `before_tool_callback`, and increments usage counters in `after_tool_callback`.
* **Output Transformation, Privacy & Error Handling (post-model/tool & error hooks):** Reformats responses, masks sensitive/private fields before delivery, and handles model or tool failures gracefully.

### Practical Real-World Examples

| Scenario | How Callbacks Help |
| :--- | :--- |
| **Login & User Profile Context** | Save the authenticated user profile into state on session start and inject it into prompts on every turn. |
| **Order & Account Authorisation** | Block users from cancelling another customer's order or viewing another student's records. |
| **Wallet Payment Bypass (Short-Circuiting)** | For Zomato-style wallet payments, skip the external payment gateway tool call and proceed directly with the order flow. |
| **High-Value Refund Approval (HITL)** | Pause or divert refund requests above ₹2,000 for human-in-the-loop approval before calling the refund tool. |
| **Rate Limiting & Token Budget Control** | Cap support tickets per session, limit rapid repeat orders per minute, or restrict excessive token usage. |
| **Competitor & Policy Guardrails** | Intercept queries mentioning competitor brands or prohibited topics and return a safe custom reply without calling the model. |
| **Price Formatting & Payment Fallback** | Convert prices into local currency in post-processing callbacks, and show fallback payment options if a payment API fails. |

---

## Project Structure

```text
callbacks_concept/
├── __init__.py      # Package marker for ADK discovery
├── .env             # API key configuration (ignored by git)
├── .gitignore       # Excludes .env, __pycache__/, and .adk/
├── agent.py         # Core tool, before_tool/after_tool callbacks, and root_agent
├── display.py       # Terminal formatting, ASCII trace layout, and summary table
└── run_agent.py     # Single-session Runner loop and sequential test cases
```

Note: `.adk/` and `__pycache__/` are created automatically at runtime and excluded via `.gitignore`.

---

## How This Code Works

### 1. `agent.py` (Core Tool & Callbacks Logic)

Contains the agent setup with zero formatting clutter.

* **Tool (`get_room_price`):** Takes `room_type: str` and returns a dictionary containing `room_type` and `price_per_night: 3000`. Its docstring tells the LLM when and how to invoke it.
* **`before_tool(tool, args, tool_context)`:**
  * `tool`: The tool object being invoked (useful when an agent has multiple tools and you need to filter via `tool.name`).
  * `args`: A mutable Python `dict` generated by the LLM (e.g., `{"room_type": "economy"}`). Editing `args["room_type"]` in place changes the argument passed to both the actual tool and `after_tool`.
  * `tool_context`: Runtime execution context (used in production apps to read/write `tool_context.state` for caching, counters, or permissions).
  * Uses substring checks (`"penthouse" in room`, `"economy" in room`) instead of strict equality so variations like `"penthouse room"` still match.
* **`after_tool(tool, args, tool_context, tool_response)`:**
  * Receives the same `args` (including any edits made in `before_tool`) plus `tool_response`.
  * When `before_tool` skipped the actual tool in the Penthouse case, `after_tool` received the shortcut dictionary returned by `before_tool`.
  * For Deluxe rooms, it returns a new dictionary overriding the price from `3000` to `2400` (`original_price: 3000`, `discount: 600`).
* **`root_agent` Wiring:**
  * Connects `tools=[get_room_price]`, `before_tool_callback=before_tool`, and `after_tool_callback=after_tool` on `Agent(name="hotel_agent", model="gemini-3.5-flash", ...)`.
  * Uses a tightened instruction telling the model to call `get_room_price` **only** for the room asked in the user's latest message so it does not re-call older rooms from session history.

#### Key Callback Rule: `return None` vs `return dict`

| Callback | `return None` | `return dict` |
| :--- | :--- | :--- |
| **`before_tool`** | Allows execution of the actual tool (with original or modified `args`). | Short-circuits execution: skips the actual tool and passes this `dict` forward. |
| **`after_tool`** | Keeps the incoming `tool_response` unchanged. | Overrides `tool_response` with the newly returned `dict` before sending it to the LLM. |

### 2. `run_agent.py` (Single-Session Runner & Event Loop)

Drives all four cases directly in the terminal without needing `adk web`.

* **Environment Setup:** Calls `load_dotenv()` before importing `root_agent` so the API key from `.env` is available during agent initialisation.
* **Session & Runner:** Creates an `InMemorySessionService`, registers a single shared session (`SESSION_ID = "session_1"`, `APP_NAME = "callbacks_demo"`, `USER_ID = "amaan"`), and binds `root_agent` to `Runner`.
* **Sending Queries:** Wraps each test prompt in `types.Content(role="user", parts=[types.Part(text=...)])` and iterates over events yielded by `runner.run_async(...)`.
* **Inspecting ADK Events:**
  * `part.function_call`: Shows the exact tool name and arguments requested by the LLM (`1. LLM call`).
  * `part.function_response`: Shows the final dictionary returned to the LLM after callbacks finish (`5. Sent to LLM`).
  * `event.is_final_response()`: Extracts the agent's final natural-language answer.
* **Rate-Limit Pacing:** Adds a short `asyncio.sleep(...)` delay between sequential test cases to reduce the risk of free-tier rate-limit errors.

### 3. `display.py` (Presentation Layer)

Holds all ASCII borders, `textwrap` indentation, per-step trace logging (`1. LLM call` through `5. Sent to LLM`), runtime trace counters, and the final `EXECUTION SUMMARY` table. Keeping styling isolated ensures `agent.py` and `run_agent.py` stay easy to read and debug.

---

## Test Cases & Single-Session Behaviour (Case A)

| Case | Room Query | `before_tool` Action | Actual Tool Ran | `after_tool` Action | Result Sent to LLM |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **Case 1** | Penthouse | `SKIP` (returns sold-out dict) | No | `KEEP` (runs with shortcut dict) | `status='sold_out'` message |
| **Case 2** | Economy | `MODIFY` (`economy` -> `Executive AC Room`, returns `None`) | Yes | `KEEP` (sees modified args) | `Executive AC Room`, `3000` |
| **Case 3** | Family | `ALLOW` (returns `None`) | Yes | `KEEP` (returns `None`) | `family`, `3000` |
| **Case 4** | Deluxe | `ALLOW` (returns `None`) | Yes | `OVERRIDE` (returns discounted dict) | `2400` (`original_price=3000`, `discount=600`) |

### Why the Tightened Instruction Matters in a Single Session

When multiple turns share `session_1`, ADK sends previous messages, tool calls, and tool responses as conversation context to the LLM. With a broad instruction like *"Always call get_room_price when asked about a room"*, the LLM re-called `penthouse` alongside `economy` during Case 2, causing unnecessary tool executions, higher latency, and extra token usage.

Tightening the instruction to target **only the latest user message** keeps the flow focused on one room per turn inside `session_1`. For strict production workloads, pair prompt rules with state-based deduplication or caching inside `before_tool` (since prompts alone are not a 100% guarantee across all LLM calls), or use isolated sessions when running unrelated test cases.

---

## Setup & Run Commands

From Windows PowerShell:

```powershell
# Activate your virtual environment if located in the parent directory
.\.venv\Scripts\Activate.ps1

# Install python-dotenv if not already installed
pip install python-dotenv

# Move into the project folder and run
cd callbacks_concept
python run_agent.py
```

If using `uv`:

```powershell
cd callbacks_concept
uv run python run_agent.py
```

Optional interactive ADK CLI chat (run from the parent folder containing `callbacks_concept/`):

```powershell
adk run callbacks_concept
```

---

## Sample Terminal Output

Illustrative layout showing how the single-session trace appears in the terminal (exact agent wording and timings vary per API run):

```text
==========================================================================
  GOOGLE ADK - TOOL CALLBACKS DEMO (HOTEL ROOM PRICING)
  Agent: hotel_agent | User: amaan | Session: session_1
==========================================================================

[CASE 1/4] BEFORE_TOOL -> SKIP TOOL (SOLD OUT)
--------------------------------------------------------------------------
  User     : What is the price of a penthouse room?

  Flow:
  1. LLM call       -> get_room_price(room_type='penthouse')
  2. before_tool    -> SKIP
     - Args in       : room_type='penthouse'
     - Rule          : 'penthouse' matched (sold out)
     - Returned      : room_type='Penthouse', status='sold_out',
                       message='Penthouse is currently sold out'
  3. Actual tool    -> SKIPPED (get_room_price did not run)
  4. after_tool     -> KEEP (from before_tool dict)
     - Args seen     : room_type='penthouse'
     - Returned      : None (kept output from step 2)
  5. Sent to LLM    -> room_type='Penthouse', status='sold_out',
                       message='Penthouse is currently sold out'

  Agent    : The penthouse room is currently sold out.
  Time     : ...
  Takeaway : before_tool returned a dict to skip the actual tool.
             after_tool still ran with that dict, and the same result
             was sent to the LLM.

...

[CASE 4/4] AFTER_TOOL -> OVERRIDE RESPONSE (DISCOUNT)
--------------------------------------------------------------------------
  User     : What is the price of a deluxe room?

  Flow:
  1. LLM call       -> get_room_price(room_type='deluxe')
  2. before_tool    -> ALLOW
     - Args in       : room_type='deluxe'
     - Rule          : No before_tool rule matched
     - Returned      : None (run tool normally)
  3. Actual tool    -> EXECUTED
     - Input         : room_type='deluxe'
     - Output        : room_type='deluxe', price_per_night=3000
  4. after_tool     -> OVERRIDE (from actual tool)
     - Args seen     : room_type='deluxe'
     - Rule          : 'deluxe' matched (discount 3000 -> 2400)
     - New output    : room_type='deluxe', price_per_night=2400,
                       original_price=3000, discount=600
  5. Sent to LLM    -> room_type='deluxe', price_per_night=2400,
                       original_price=3000, discount=600

  Agent    : The deluxe room is 2400 per night, down from 3000 (discount
             of 600).
  Time     : ...
  Takeaway : before_tool allowed the tool to run (returned 3000), and
             after_tool returned a new dict to override the price to 2400
             (600 discount).

==========================================================================
  EXECUTION SUMMARY (ACTUAL RUNTIME TRACE)
--------------------------------------------------------------------------
  Case    Room       Before   Tool Ran  After      Status      Time
  ------- ---------- -------- --------- ---------- ------- --------
  Case 1  Penthouse  SKIP     NO        KEEP       DONE        ...
  Case 2  Economy    MODIFY   YES       KEEP       DONE        ...
  Case 3  Family     ALLOW    YES       KEEP       DONE        ...
  Case 4  Deluxe     ALLOW    YES       OVERRIDE   DONE        ...
==========================================================================
```

---

## Conclusion

Tool callbacks give you clean, deterministic control over what an AI agent executes and what it receives back—without bloating system prompts or modifying tool implementations. Through four focused hotel pricing cases, this project demonstrates how returning `None` allows normal execution while returning a dictionary lets you short-circuit tools (`SKIP`) or override outputs (`OVERRIDE`), and how mutating `args` inside `before_tool` updates downstream execution seamlessly. Separating core ADK logic (`agent.py`), runner orchestration (`run_agent.py`), and terminal presentation (`display.py`) keeps the architecture modular and easy to extend toward agent/model callbacks, state-backed caching, authorisation guards, and human-in-the-loop approvals.