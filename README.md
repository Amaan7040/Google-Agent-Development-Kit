# Google-Agent-Development-Kit

Push Codes of my learning of multi agent systems via Google ADK

## What's Inside

- **[`basic_llm_bot/`](./basic_llm_bot)** — Basic LLM chatbot built using Google ADK.
- **[`code_executor_bot/`](./code_executor_bot)** — Agent demonstrating built-in code execution capabilities.
- **[`multi_agent_bot/`](./multi_agent_bot)** — Multi-agent system orchestrating tools and sub-agents.
- **[`mcp_agent/`](./mcp_agent)** — Agent integrated with Model Context Protocol (MCP).
- **[`internals/`](./internals)** — Core ADK internals (sessions, events, and runner).
- **[`state_concept_in_ADK/`](./state_concept_in_ADK)** — Managing session state in Google ADK.
- **[`streaming_concept/`](./streaming_concept)** — Implementing streaming responses in Google ADK.
- **[`callbacks_concept/`](./callbacks_concept)** — **Tool Callbacks Demo (Hotel Room Pricing)**: Minimal terminal-based ADK demo showing how `before_tool_callback` and `after_tool_callback` intercept, inspect, modify, and override tool execution within a single shared session (`session_1`).
- **[`coding_agent/`](./coding_agent)** — **Autonomous MCP Coding & Safe-Shell Agent**: Builds, tests, debugs, runs, and publishes small Python web apps inside an isolated workspace using *Filesystem*, *Safe-Shell*, and *GitHub* MCP toolsets with security guardrails and Human-in-the-Loop (HITL) approval controls (includes a demo recording).
- **[`memory_demo_adk/`](./memory_demo_adk)** — **BaristaAI Cafe (Long-Term Memory & Menu Assistant)**: Built with Google ADK and *Gemini 3.5 Flash*, managing a 60-item Indian cafe menu (₹ pricing, Veg/Non-Veg, calories, macros) while demonstrating cross-session persistent memory (`load_memory` vs `preload_memory`) backed by SQLite FTS5 to remember allergies and preferences.
- **[`movie_ticket_refund_agent/`](./movie_ticket_refund_agent)** — **CineVault (AI Movie Ticket Refund Agent)**: Conversational support agent built with Google ADK and `gemini-3.5-flash-lite` using a local SQLite database. Checks refund eligibility, uses HITL confirmation (`adk_request_confirmation`), auto-approves valid refunds with tracking IDs (`RFD-YYYYMMDD-XXXXXX`), and enforces account privacy guardrails.

## Setup & Run Commands

1. **Clone the repository:**
   ```bash
   git clone [https://github.com/Amaan7040/Google-Agent-Development-Kit.git](https://github.com/Amaan7040/Google-Agent-Development-Kit.git)
   cd Google-Agent-Development-Kit
   ```

2. **Create and activate a virtual environment (`venv`):**
   ```bash
   # Windows (PowerShell)
   python -m venv venv
   .\venv\Scripts\Activate.ps1

   # macOS / Linux
   python3 -m venv venv
   source venv/bin/activate
   ```

3. **Install dependencies:**
   ```bash
   pip install -r requirements.txt
   ```

4. **Create a new agent project (Optional — Scaffold via ADK CLI):**
   ```bash
   adk create <your_folder_name>
   ```
   Running this command launches an interactive setup asking 3 prompts (**Choose a model**, **Choose a backend** — Google AI or Vertex AI, and **Enter your API key**), and automatically generates your agent directory with the required starter files:
   ```text
   <your_folder_name>/
   ├── __init__.py   # Imports the agent module
   ├── agent.py      # Defines root_agent with model, instructions, and tools
   └── .env          # Stores GOOGLE_API_KEY and backend configuration
   ```

5. **Configure `.env` for existing agents in this repo:**
   If you are running an existing folder from this repository, create a `.env` file inside that agent's directory and add your Gemini API key:
   ```env
   GOOGLE_API_KEY=your_api_key_here
   ```

6. **Run an agent:**
   ```bash
   # Using ADK Web UI (run from the root folder)
   adk web

   # Or using ADK CLI
   adk run <agent_folder_name>
   ```