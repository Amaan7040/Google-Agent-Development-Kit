# BaristaAI Cafe — Long-Term Memory & Menu Assistant (Google ADK)

**BaristaAI** is an intelligent cafe order and nutrition assistant built with the **Google Agent Development Kit (ADK)** and **Gemini 3.5 Flash**. It demonstrates how AI agents remember customer preferences, dietary restrictions, and allergies across separate conversation sessions using ADK's persistent memory architecture.

In this project, **BaristaAI** manages a 60-item Indian cafe menu (with pricing in ₹, Veg/Non-Veg tags, ingredients, calories, and macro-nutrients) while remembering user-specific details—such as **Amaan's butter allergy**, preference for **less sweet Classic Cold Coffee**, and **post-workout high-protein meals**—across independent sessions backed by **SQLite Full-Text Search (FTS5)**.

---

## Table of Contents

1. [What is Memory in Google ADK?](#1-what-is-memory-in-google-adk)
2. [How Memory Retrieval Works: `load_memory` vs `preload_memory`](#2-how-memory-retrieval-works-load_memory-vs-preload_memory)
3. [How Memory Ingestion Works: `add_session_to_memory()` vs `add_events_to_memory()`](#3-how-memory-ingestion-works-add_session_to_memory-vs-add_events_to_memory)
4. [Types of Memory Services in ADK](#4-types-of-memory-services-in-adk)
5. [Session `State` vs Long-Term `Memory` (Comparison)](#5-session-state-vs-long-term-memory-comparison)
6. [Project Directory Structure](#6-project-directory-structure)
7. [Setup & Installation Guide](#7-setup--installation-guide)
8. [Execution Output & Walkthrough (Screenshots)](#8-execution-output--walkthrough-screenshots)
9. [Conclusion](#9-conclusion)

---

## 1. What is Memory in Google ADK?

In Google ADK, **Memory** (`BaseMemoryService`) is a **long-term, cross-session knowledge store** that allows an agent to recall information from past conversations even after a session ends or the application restarts.

By default, an LLM only sees messages inside the current active `Session`. Once a user starts a new session (for example, visiting the cafe the next day), the new session starts with a blank slate. **ADK Memory solves this** by indexing past conversation events under an `(app_name, user_id)` namespace so the agent can search and retrieve relevant historical context whenever needed.

### The Memory Lifecycle in ADK
1. **Interact (`Runner` + `SessionService`):** The user chats with the agent inside a `Session` (`s1`), generating `Event` objects (user messages, tool calls, and agent responses).
2. **Ingest (`MemoryService`):** Completed sessions or specific turns are saved into long-term storage using `add_session_to_memory()` or `add_events_to_memory()`.
3. **Retrieve (`load_memory` / `preload_memory`):** In a brand-new session (`s2`), the agent queries the `MemoryService` using keywords or semantic meaning to bring relevant past facts back into context.

---

## 2. How Memory Retrieval Works: `load_memory` vs `preload_memory`

Google ADK provides two built-in tools to retrieve memories from a configured `MemoryService`. Both call `memory_service.search_memory(app_name, user_id, query)` under the hood, but they differ in **when** and **how** they trigger.

### A. `load_memory` (Reactive / On-Demand Retrieval)
* **Purpose:** Gives the LLM a callable tool (`tools=[load_memory]`) so the model itself decides *when* to search past memories.
* **How Searching & Retrieval Happen:**
  1. The user sends a message (e.g., *"Can I get my usual cold coffee?"*).
  2. The LLM reads its instructions and decides that past context is needed.
  3. The LLM emits a function call: `load_memory(query="coffee")` (or `"allergy"`, `"butter"`).
  4. ADK executes `search_memory()` against the backend (`InMemory`, `SQLite FTS5`, or `Vertex AI`) for that specific `app_name` and `user_id`.
  5. Matching memory snippets are returned to the LLM as a tool response, and the LLM generates its final answer.
* **Pros:** Saves input tokens and avoids unnecessary database lookups on general questions (e.g., *"What teas do you have?"*).
* **Cons:** Requires an extra model round-trip (1 call to invoke the tool + 1 call to generate the final reply).

### B. `preload_memory` (Proactive / Automatic Retrieval)
* **Purpose:** Automatically fetches relevant memories **before every single LLM call** without waiting for the model to ask for them (`tools=[preload_memory]`).
* **How Searching & Retrieval Happen:**
  1. Before sending the prompt to Gemini, `preload_memory` intercepts the request lifecycle (`process_llm_request`).
  2. It automatically takes the user's current message text as the search `query` and runs `search_memory()`.
  3. Any matching memories are injected straight into the agent's system instructions for that turn.
  4. The LLM answers immediately in a single step.
* **Pros:** Zero extra tool-calling latency; the agent never forgets to check memory even if prompt instructions are minimal.
* **Cons:** Runs on every turn (even greetings like *"Hi"*), which increases token usage and can occasionally inject irrelevant matches if the user's message is vague.

| Feature | `load_memory` | `preload_memory` |
| :--- | :--- | :--- |
| **Trigger Mechanism** | **Model-driven** (LLM explicitly calls the tool) | **Framework-driven** (Runs automatically before every turn) |
| **Search Query Source** | Clean keywords chosen by the LLM (e.g., `"butter"`) | Raw text of the user's latest message |
| **API Calls per Turn** | 2 calls when triggered; 1 call when skipped | Always 1 call per turn |
| **Best Use Case** | Explicit recall (*"my usual"*, *"my allergy"*) & token efficiency | Assistants that must passively apply background context on every turn |

---

## 3. How Memory Ingestion Works: `add_session_to_memory()` vs `add_events_to_memory()`

Before an agent can search memories, conversation data must be explicitly written to the `MemoryService`. ADK provides two ingestion methods:

### 1. `add_session_to_memory(session)`
* **What it does:** Takes an entire `Session` object and ingests **all conversation events** from that session into long-term memory at once.
* **Usage in Code:**
  ```python
  # Manual ingestion after a session finishes (used in run_agent.py)
  session = await session_service.get_session(
      app_name=APP_NAME, user_id=session.user_id, session_id=session.id
  )
  await memory_service.add_session_to_memory(session)

  # Automatic ingestion via agent callback (used in agent.py)
  async def save_to_memory(callback_context: CallbackContext) -> None:
      await callback_context.add_session_to_memory()
  ```
* **When to use:** At the end of a short session, or inside an `after_agent_callback` when using `adk web` (since `adk web` does not persist sessions to memory automatically).

### 2. `add_events_to_memory(app_name, user_id, session_id, events)`
* **What it does:** Ingests only a **specific list or slice of `Event` objects** (such as the latest user message and agent response) rather than the entire session history.
* **Usage in Code:**
  ```python
  # Save only the last 2 events (latest user prompt + BaristaAI reply)
  await memory_service.add_events_to_memory(
      app_name=APP_NAME,
      user_id=session.user_id,
      session_id=session.id,
      events=session.events[-2:],
  )
  ```
* **When to use:** In long, multi-turn conversations where you want to save memory turn-by-turn incrementally without re-processing or duplicating earlier events in the same session.

---

## 4. Types of Memory Services in ADK

ADK decouples memory logic from storage backends through the `BaseMemoryService` interface. You can swap backends with a single line of code depending on whether you are prototyping locally or deploying to production.

### 1. `InMemoryMemoryService`
* **Definition:** A lightweight, non-persistent memory service that stores all ingested events in a Python dictionary inside RAM (`_session_events`), keyed by `(app_name, user_id)`. All data disappears when the Python process terminates.
* **How Searching Works:** Uses **basic lexical / word-overlap matching**. It extracts lowercase words from the search query and compares them against the words in stored event texts, returning sessions/events that contain matching keywords.
* **Pros & Cons:** Zero setup and instant speed, but cannot survive restarts and fails on synonyms (e.g., searching `"dairy"` won't match `"butter"`).
* **Best For:** Quick local experiments, unit tests, and learning ADK concepts.

### 2. `SqliteMemoryService` *(Used in this Project)*
* **Definition:** A persistent, file-based local memory service (`SqliteMemoryService("sqlite:///BaristaAI_cafe_memory.db")`) that stores conversation history on disk inside a SQLite database.
* **How Searching Works:** Uses **SQLite FTS5 (Full-Text Search)** virtual tables (`memory_events_fts`). When events are ingested, ADK indexes their text into an inverted full-text index (`memory_events_fts_idx`, `memory_events_fts_data`). When `search_memory()` runs, SQLite executes fast full-text keyword queries filtered by `app_name` and `user_id`.
* **Pros & Cons:** Survives script restarts, requires no cloud account or internet database, and handles fast keyword lookups—though it still relies on text/keyword indexing rather than vector embeddings.
* **Best For:** Local applications, single-server deployments, and persistent offline prototypes.

### 3. `VertexAiMemoryBankService` (and `VertexAiRagMemoryService`)
* **Definition:** Google Cloud's fully managed, enterprise-grade memory service powered by **Vertex AI Agent Engine**. Unlike `InMemory` or `SQLite` which store raw conversation transcripts, **Memory Bank** uses an LLM behind the scenes to extract, summarize, and consolidate durable facts (e.g., *"User is allergic to butter"*), automatically resolving contradictions over time.
* **How Searching Works:** Uses **dense vector embeddings and semantic similarity search**. Queries are converted into embeddings so the agent can retrieve memories by *meaning* rather than exact word matches (e.g., asking *"What should I avoid eating?"* retrieves *"strictly no butter as I am allergic"*).
* **Pros & Cons:** Scales across distributed cloud instances, keeps memory clean via automatic fact consolidation, and supports semantic recall; requires a GCP project and Vertex AI configuration.
* **Best For:** Production multi-user applications, enterprise chatbots, and scalable personalized agents.

| Memory Service | Persistence | Search Mechanism | Fact Consolidation | Ideal Environment |
| :--- | :--- | :--- | :--- | :--- |
| **`InMemoryMemoryService`** | Temporary (RAM only) | Basic word/token matching | Raw event storage | Testing & quick demos |
| **`SqliteMemoryService`** | Persistent (Local `.db` file) | **SQLite FTS5** Full-Text Search | Raw event storage | Local apps & single-node setups |
| **`VertexAiMemoryBankService`** | Persistent (Managed Cloud) | **Vector Embeddings** (Semantic) | LLM-extracted structured facts | Enterprise & cloud production |

---

## 5. Session `State` vs Long-Term `Memory` (Comparison)

Developers often confuse **Session State** (`session.state`) with **Memory** (`MemoryService`). Both store information, but they serve completely different architectural purposes:

| Dimension | Session `State` (`session.state`) | Long-Term `Memory` (`MemoryService`) |
| :--- | :--- | :--- |
| **Primary Purpose** | Working scratchpad for the **current active conversation** | Long-term knowledge base across **all past conversations** |
| **Scope** | Tied to a single `session_id` (plus optional `user:` / `app:` prefixes in persistent session services) | Scoped across all sessions belonging to `(app_name, user_id)` |
| **Lifespan** | Lives only as long as that specific session exists | Persists indefinitely across days, weeks, and new sessions |
| **Data Structure** | Structured **Key-Value dictionary** (e.g., `{"current_cart_total": 690, "step": "checkout"}`) | Unstructured **Conversation Events / Extracted Facts** |
| **Retrieval Mechanism** | Direct $O(1)$ dictionary key lookup or `{key}` template injection in instructions | **Search query** (`load_memory` / `preload_memory`) via FTS5 or vector similarity |
| **How It Is Updated** | Mutated via `EventActions(state_delta=...)`, tools, or callbacks | Populated via `add_session_to_memory()` or `add_events_to_memory()` |
| **Example in BaristaAI** | Tracking items currently added in the active order | Remembering Amaan's **butter allergy** from last week's visit |

---

## 6. Project Directory Structure

```text
memory_demo_adk/
├── memory_concept/
│   ├── __init__.py               # Exposes root_agent for ADK CLI / adk web discovery
│   ├── .env                      # Stores GOOGLE_API_KEY (excluded from Git)
│   ├── .gitignore                # Ignores .env, __pycache__, and local .db files
│   ├── agent.py                  # Defines BaristaAI agent, system prompt, load_memory & callback
│   └── menu.py                   # 60-item Veg & Non-Veg cafe menu with ₹ pricing & macros
├── screenshots/                  # Terminal execution screenshots for documentation
│   ├── image_55bd04.png
│   ├── image_55bd4b.png
│   ├── image_55c04a.png
│   ├── image_55c08a.png
│   ├── image_55c0e5.png
│   ├── image_55c123.png
│   ├── image_55c40f.png
│   └── image_55c487.png
├── BaristaAI_cafe_memory.db      # Auto-generated SQLite FTS5 database storing Amaan's memory
├── README.md                     # Complete project & ADK memory documentation
└── run_agent.py                  # Multi-session runner, SQLite inspector & rate-limit handler
```

### File-by-File Breakdown
* **`memory_concept/menu.py`:** Contains `BARISTA_AI_MENU` with **60 curated items** across 8 categories (*Hot Coffees, Cold Coffees, Hot Teas, Coolers & Smoothies, All-Day Breakfast, Sandwiches/Burgers/Wraps, Quick Bites & Salads, and Bakery & Desserts*), complete with Veg/Non-Veg labels, ingredients, INR prices, calories, and Protein/Carbs/Fats/Fiber breakdowns.
* **`memory_concept/agent.py`:** Configures `root_agent` (`BaristaAI`) on `gemini-3.5-flash`, injects the full menu into instructions, attaches `tools=[load_memory]` for reactive memory search, and sets `after_agent_callback=save_to_memory` for `adk web` compatibility.
* **`memory_concept/__init__.py`:** Imports `agent` so ADK recognizes `memory_concept` as a valid agent package.
* **`run_agent.py`:** The main executable script. It initializes `InMemorySessionService` and `SqliteMemoryService`, simulates 3 distinct sessions for `user_id="amaan"`, inspects the SQLite FTS5 tables via `show_memory()`, and includes a 15-second live cooldown + `429 RESOURCE_EXHAUSTED` auto-retry handler for Gemini Free Tier limits (5 RPM).

---

## 7. Setup & Installation Guide

### Prerequisites
* Python **3.10+**
* A valid **Gemini API Key** from Google AI Studio

### Step 1: Create & Activate a Virtual Environment
```bash
cd memory_demo_adk
python -m venv venv

# On Windows (PowerShell / Git Bash):
venv\Scripts\activate

# On macOS / Linux:
source venv/bin/activate
```

### Step 2: Install Dependencies
```bash
pip install google-adk python-dotenv
```

### Step 3: Configure Environment Variables
Create or edit `memory_concept/.env` and add your API key:
```env
GOOGLE_API_KEY=your_gemini_api_key_here
```

### Step 4: Run the Multi-Session Agent Script
```bash
python run_agent.py
```

*(Optional)* To test interactively in a browser UI instead of the terminal:
```bash
adk web
```
Then select **`memory_concept`** from the top-left agent dropdown.

---

## 8. Execution Output & Walkthrough (Screenshots)

Running `python run_agent.py` executes three independent sessions for **`user_id="amaan"`**, proving how preferences stored in Session 1 protect and personalize future sessions.

### Session 1: Preference & Allergy Registration (`id: 6c769a5b`)
* **User Input:** Amaan orders a *Classic Cold Coffee* (less sweet), explicitly states a **strict butter allergy**, and asks the agent to remember his **post-workout high-protein** preference.
* **Agent Behavior:** BaristaAI verifies from `menu.py` that the *Classic Cold Coffee (₹210)* is 100% butter-free and suggests butter-free high-protein items (*Grilled Chicken Pesto Sandwich — 36g protein*, *Chicken Caesar Salad — 33g protein*, *Tandoori Paneer Tikka Panini — 21g protein*). Finally, `save_to_memory(s1)` writes the entire session into `BaristaAI_cafe_memory.db`.

![Session 1 Order & Allergy Check](screenshots/image_55bd04.png)
![Session 1 High-Protein Recommendations & Save](screenshots/image_55bd4b.png)

---

### SQLite Memory Database Inspection (`BaristaAI_cafe_memory.db`)
* `show_memory()` inspects the generated SQLite database, confirming that `SqliteMemoryService` automatically creates and populates `adk_memory_metadata`, `memory_events`, and the **SQLite FTS5 full-text search tables** (`memory_events_fts`, `memory_events_fts_data`, `memory_events_fts_idx`, `memory_events_fts_docsize`, `memory_events_fts_config`).

![SQLite FTS5 Memory Tables Part 1](screenshots/image_55c04a.png)
![SQLite FTS5 Memory Tables Part 2](screenshots/image_55c08a.png)

---

### Session 2: Allergy Trap & High-Protein Combo (`id: 9902ab09`)
* **User Input:** In a brand-new session, Amaan asks for *"my usual cold coffee"*, a **French Butter Croissant**, and a **non-veg item with >30g protein**, along with total price and calories.
* **Agent Behavior:** BaristaAI invokes `load_memory`, recalls Amaan's **butter allergy** and **less-sweet Classic Cold Coffee**, triggers an **Allergy Warning** because the *French Butter Croissant* contains cultured table butter, recommends the butter-free *Smashed Avocado & Feta Sourdough Toast (₹310)* as a safe swap, selects the *Grilled Chicken Pesto Sandwich (36g protein | ₹315 | 480 kcal)*, and calculates the exact bill (**₹690 / 1,020 kcal**). Afterward, `save_latest_turn_to_memory(s2)` stores only the final 2 events incrementally.

![Session 2 Proactive Allergy Warning](screenshots/image_55c0e5.png)
![Session 2 Order Summary & Calorie Math](screenshots/image_55c123.png)

---

### Session 3: Cross-Session Memory Recall & Budget Tea (`id: a0a42e47`)
* **User Input:** Amaan asks BaristaAI to state his allergy and usual coffee from earlier visits and recommend a hot tea under **₹150**.
* **Agent Behavior:** BaristaAI calls `load_memory`, accurately reports his **Butter allergy** and **Classic Cold Coffee (₹210, less sweet)**, and recommends the butter-free **Kulhad Masala Chai [Veg] for ₹120** (130 kcal) alongside *Adrak Tulsi Chai (₹125)* and *Lemon Honey Ginger Infusion (₹150)*.

![Session 3 Memory Recall](screenshots/image_55c40f.png)
![Session 3 Budget Tea Recommendation & Completion](screenshots/image_55c487.png)

---

## 9. Conclusion

This project demonstrates how **Google ADK's Memory architecture** transforms a stateless LLM into a context-aware, personalized assistant:

1. **Clear Separation of Concerns:** Static domain knowledge (the 60-item menu) lives cleanly in `menu.py`, short-term turn context stays inside `InMemorySessionService`, and long-term user preferences persist on disk via `SqliteMemoryService`.
2. **Smart Tool-Driven Recall:** Using `load_memory` ensures the agent only queries past memories when contextually relevant—preventing critical safety issues like food allergies while keeping token consumption efficient.
3. **Flexible Ingestion Granularity:** Combining `add_session_to_memory()` for full onboarding sessions with `add_events_to_memory()` for incremental turn updates gives fine-grained control over what gets indexed into memory.
4. **Production-Ready Upgrade Path:** Because ADK abstracts storage behind `BaseMemoryService`, migrating BaristaAI from local SQLite FTS5 to semantic cloud memory (`VertexAiMemoryBankService`) requires changing only a single line of configuration.