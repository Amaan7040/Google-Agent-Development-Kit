# Session State Management in Google ADK

A hands-on, minimal example demonstrating how **Session State** works under the hood in **Google Agent Development Kit (ADK)**. Built around a **Trip & Budget Planning Assistant**, this project tracks how state is initialized, injected per turn, mutated by tools, saved via `output_key`, and inspected in real time.

## Project Structure

```text
state_concept_in_ADK/
├── state_agent/
│   ├── __init__.py      # Exports root_agent for ADK Runner & ADK Web
│   ├── .env             # Environment variables (GOOGLE_API_KEY)
│   ├── .gitignore       # Ignores .env, venv, and __pycache__
│   └── agent.py         # Agent definition, instructions, and stateful tools
├── run_agent.py         # Custom script to run turns and log state transitions
└── README.md            # Project documentation
```

## Detailed Guide to State Concepts Used in This Project

Below is a breakdown of every state-related component used across `agent.py` and `run_agent.py`, what it does, and why it is needed:

### 1. `InMemorySessionService`
* **What it is:** The storage backend that holds all active conversation sessions and their state dictionaries in RAM during script execution.
* **Why it is used:** Every user interaction in ADK must belong to a session (`app_name`, `user_id`, `session_id`). `InMemorySessionService` manages these sessions without needing an external database during local development.

### 2. Initial Session State (`create_session(..., state={...})`)
* **What it is:** A Python dictionary passed when a new session is created (e.g., `state={"traveler_name": "Amaan"}`).
* **Why it is used:** To pre-populate known user or context data before the first message is even sent, so the agent immediately knows who it is talking to.

### 3. Instruction State Templating (`{traveler_name?}` and `{style?}`)
* **What it is:** Dynamic placeholders inside the `Agent(instruction=...)` string that automatically read values from `session.state` before every LLM call.
* **Why the `?` matters:** Writing `{style?}` instead of `{style}` marks the variable as optional. If `style` does not exist in `session.state` yet, ADK substitutes an empty string instead of throwing a `KeyError`.

### 4. Per-Turn State Injection (`runner.run(..., state_delta={...})`)
* **What it is:** A dictionary of key-value updates passed alongside a user message during `runner.run()`.
* **Why it is used:** Applications often track UI or external context changes on every turn (for example, the user toggling a dropdown from `budget` to `adventure` to `luxury`). Passing `state_delta` merges those updates into `session.state` right before the agent processes the message.

### 5. Reading and Writing State Inside Tools (`ToolContext`)
* **What it is:** When a tool function includes `tool_context: ToolContext` as a parameter, ADK automatically injects the current session context into that tool (without exposing it to the LLM schema).
* **Why it is used:**
  * **Writing state:** `save_destination_choice` sets `tool_context.state["selected_destination"] = destination.lower()` so the choice persists across future turns.
  * **Reading state:** `estimate_trip_cost` reads `tool_context.state.get("selected_destination")` so it knows which destination's per-day rate to calculate without forcing the user to repeat it.

### 6. Automatic Response Capture (`output_key="final_reply"`)
* **What it is:** An optional parameter on the `Agent` class that specifies a state key name.
* **Why it is used:** Whenever the agent finishes generating its final text response for a turn, ADK automatically saves that response into `session.state["final_reply"]`. This is especially useful in multi-agent pipelines where a downstream agent or workflow step needs to read the previous agent's output directly from state.

### 7. Event-Level State Deltas (`event.actions.state_delta`)
* **What it is:** Every action in ADK (injecting `state_delta`, running a stateful tool, or saving `output_key`) emits an `Event` object during `runner.run()`.
* **Why it is used:** Inspecting `event.actions.state_delta` lets you observe exact behind-the-scenes state mutations at the exact moment they occur during a turn.

### 8. Fetching Fresh State (`session_service.get_session(...)`)
* **What it is:** A method to retrieve the latest `Session` object from the `SessionService`.
* **Why it is used:** The `session` object returned by `create_session()` at the start is a static snapshot. As turns execute and tools mutate state, you must call `get_session()` to inspect the updated `session.state`.

## How State Flows Behind the Scenes

```text
[Session Created] --> state = {"traveler_name": "Amaan"}
        |
        v
[User Sends Message + state_delta={"style": "adventure"}]
        |
        +--> 1. ADK commits Input Delta to session state
        +--> 2. LLM reads prompt with injected {traveler_name?} & {style?}
        +--> 3. Tool runs: save_destination_choice("Manali")
        |         +--> Updates tool_context.state["selected_destination"] = "manali"
        +--> 4. Tool runs: estimate_trip_cost(days=3)
        |         +--> Reads "selected_destination" from state & calculates INR 10,500
        +--> 5. Agent replies & output_key saves response to state["final_reply"]
```

## Setup & Installation

1. **Navigate to the project directory:**

   ```bash
   cd state_concept_in_ADK
   ```

2. **Activate your virtual environment & install dependencies:**

   ```bash
   # Windows
   .\venv\Scripts\activate

   # Install Google ADK & python-dotenv
   pip install google-adk python-dotenv
   ```

3. **Configure your API key in `state_agent/.env`:**

   ```env
   GOOGLE_GENAI_USE_VERTEXAI=FALSE
   GOOGLE_API_KEY=your_gemini_api_key_here
   ```

## Running the Project

### Option 1: Run the Behind-the-Scenes CLI Trace (`run_agent.py`)

Execute the script to watch `[Input Delta]`, `[Tool Call]`, `[Event Delta]`, and `[State After Turn]` logs across multiple turns:

```bash
python run_agent.py
```

#### Sample Output:

```text
=================================================================
SESSION CREATED | ID: 9c4e7b1a-2f8d-41a0-b63e-5d1098a4c210
Initial State   : {"traveler_name": "Amaan"}
=================================================================

=== TURN 2 ======================================================
[User]          : Let's go with Manali for 3 days.
[Input Delta]   : {"style": "adventure"}
[Event Delta]   : {"style": "adventure"}
[Tool Call]     : save_destination_choice({'destination': 'Manali'})
[Tool Call]     : estimate_trip_cost({'days': 3})
[Event Delta]   : {"selected_destination": "manali"}
[Agent]         : Great choice for an adventure trip, Amaan! Manali for 3 days will cost around INR 10,500.
[Event Delta]   : {"final_reply": "Great choice for an adventure trip, Amaan! Manali for 3 days will cost around INR 10,500."}
[State After Turn]:
    - traveler_name          : Amaan
    - style                  : adventure
    - selected_destination   : manali
    - final_reply            : Great choice for an adventure trip, Amaan! Manali for 3 days will cost around INR 10,500.
=================================================================
```

### Option 2: Run with ADK Web UI

You can also test the same agent visually in the browser and inspect state inside the **State** tab of the ADK Dev UI:

```bash
adk web
```

## Key Takeaways for ADK Developers

* **Never rely on the initial `session` object:** Always call `session_service.get_session()` to inspect updated state after `runner.run()`.
* **Keep tools stateless in Python variables:** Store conversation-specific values inside `tool_context.state` instead of global Python variables so multiple user sessions never collide.
* **Use `{key?}` safely:** Always append `?` to state placeholders in `Agent(instruction=...)` when a key is populated mid-conversation rather than at session creation.