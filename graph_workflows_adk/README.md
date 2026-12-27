# Graph Workflows in Google ADK

A concise guide to building structured multi-step AI pipelines using **Graphs** and the **`Workflow`** class in Google ADK 2.0 — with five standalone examples covering all foundational patterns.

> **Folder:** [`graph_workflows_adk`](https://github.com/Amaan7040/Google-Agent-Development-Kit/tree/main/graph_workflows_adk) · **Model:** `gemini-flash-latest` · **ADK 2.0 Support:** Python, TypeScript, Go, Java, Kotlin

---

## 1. What Are Graphs in Google ADK?

**Graph Workflows in ADK 2.0** orchestrate **agents, Python functions, and tools** as explicit **directed graphs** using `Workflow` and `edges`. Instead of letting one LLM decide every step, you explicitly define deterministic paths, parallel fan-outs, conditional branches, and human-in-the-loop checkpoints — all executed through the standard ADK `Runner`.

---

## 2. Why Graphs Are Needed in ADK 2.0

Prompting a single autonomous agent (`"Step 1... Step 2..."`) breaks down in production — LLMs are probabilistic, so they can skip steps, loop endlessly, or fail silently. ADK v1's `BaseAgent` templates (`Sequential`, `Parallel`, `Loop`) were also too rigid for custom routing and state flows.

Graph workflows in ADK 2.0 solve this by separating **control flow (code)** from **reasoning (LLM)**:

* **Deterministic reliability:** Steps run in the exact order defined in code, not left to prompt adherence.
* **Lower cost & latency:** Deterministic steps run at code speed with zero LLM routing calls. In Google's illustrative refund-workflow benchmark (`gemini-3.5-flash`, mock APIs), token usage dropped from **5,152 → 2,265 (~50%)** and latency from **7.2s → 5.7s (~20%)**.
* **No context bloat:** Programmatic routing and state boundaries ensure each agent only receives the data it needs instead of raw API/tool history.
* **Stronger security:** Decoupling routing from the LLM blocks prompt injections from triggering unauthorized paths or actions.

| Use a **Workflow** (Graph) when… | Use an **Agent** (LLM) when… |
| :--- | :--- |
| Step order and rules are predefined | Input is unstructured (text, emails, images) |
| You need strict compliance or predictable failures | Task is subjective (classification, drafting, summaries) |
| You want lower token usage and latency | Next action requires open-ended reasoning |

*(Sources: [Why we built ADK 2.0](https://developers.googleblog.com/why-we-built-adk-20/) · [ADK Graph Workflows](https://adk.dev/graphs/))*

---

## 3. Core Building Blocks

```python
from google.adk import Agent, Workflow, Event
from google.adk.workflow import START, JoinNode
```

* **`Workflow` class:** Acts as the container and orchestrator for the entire graph, holding all nodes and execution edges in one place. Because a `Workflow` itself behaves like a node/agent, you assign it directly to `root_agent` and execute it through the standard ADK `Runner` (or `adk web`).
* **Nodes:** Every individual step in a graph is a node — it can be a Python function (plain or decorated with `@node`), an LLM `Agent`, a tool (such as an API lookup or human-input checkpoint), or a nested sub-workflow. Splitting work into small, single-purpose nodes makes debugging and maintenance much easier.
* **`START` & `edges`:** `START` (imported constant or `"START"` string) marks the entry point where incoming user input enters the graph. `edges` establish direct connections between nodes and explicitly define whether the graph runs sequentially, splits in parallel, branches conditionally, or loops back.
* **Direct data flow:** By default, data moves along edges automatically without manual session state writes. Each node receives the previous node's return value via `node_input`, and whatever it returns is passed straight downstream to the next node.
* **Router:** A Python decision node that inspects `node_input` (and optionally shared state) to select which execution path runs next. Instead of asking an LLM where to jump, it returns `Event(route=...)` so branching remains predictable and code-controlled.
* **`JoinNode`:** Synchronizes multiple incoming parallel branches and waits until every upstream branch completes. It aggregates their outputs together before forwarding the combined result to the next downstream node for synthesis.
* **Schemas (`input_schema` / `output_schema`):** Pydantic `BaseModel` contracts attached to `Agent` nodes to enforce structured, type-safe data passing. `output_schema` forces the LLM to return validated fields, while `input_schema` declares the exact structure an agent expects from the previous step.

### `Event` (`output`, `state`, `route`, `message`)

Return (or `yield`) an `Event` whenever a node needs to control graph routing, update session state mid-execution, or stream progress/messages — rather than just passing a plain value to the next node:

| Parameter | Type | What It Does |
| :--- | :--- | :--- |
| **`output`** | Any (`str`, `dict`, `BaseModel`, etc.) | Explicitly sets the value forwarded downstream as the next node's `node_input` — needed whenever you also update `state` or choose a `route` in the same step. |
| **`state`** | `dict` | Saves or updates key-value pairs in shared session state mid-execution. Downstream nodes can read these saved values directly (for example, as matching function parameters). |
| **`route`** | `str` (or hashable key) | Tells the graph which matching branch key inside `edges` to execute next, skipping all other branches or triggering a loop back to an earlier node. |
| **`message`** | `str` | Emits text directly to the user interface — used either for final formatted responses or for streaming intermediate status updates while a node runs. |

```python
# Pass data downstream + save metadata into shared state
return Event(output=concept, state={"concept": concept, "level": "Intermediate"})

# Route to a branch or loop back + increment state counter
return Event(route="revise", output=node_input, state={"revision_count": revision_count + 1})

# Emit final user-facing response + reset state for the next run
return Event(message=f"Done:\n{result}", state={"revision_count": 0})

# Use yield to stream intermediate progress before forwarding output
yield Event(message="Validating input...")
yield Event(output=cleaned_input)
```

---

## 4. Types of Graph Workflows

Google ADK supports five practical graph patterns. Four are foundational building blocks, and the fifth combines them for real-world production systems.

### 4.1 Sequential Workflow

Nodes run one after another in a strict straight line. The output of Node A becomes the input of Node B, and so on. This can be **pure Python** (no LLM calls) or a **hybrid mix** of LLM agents, Python functions, and shared state.

```text
  START
    │
    ▼
  Node A
    │
    ▼
  Node B
    │
    ▼
  Node C
    │
    ▼
  Output
```

**Best for:** Multi-step calculations, data transformation pipelines, and content generation followed by structured formatting.

### 4.2 Parallel Workflow (Fan-out / Fan-in)

One input fans out to multiple independent nodes that run **at the same time**. A `JoinNode` collects every branch's result (fan-in) and passes them together to a downstream node for final synthesis.

```text
          START
            │
  ┌─────────┼─────────┐
  ▼         ▼         ▼
Node A    Node B    Node C
  │         │         │
  └─────────┼─────────┘
            ▼
        JoinNode
            │
            ▼
      Summary Node
            │
            ▼
          Output
```

**Best for:** Analyzing the same input from multiple angles simultaneously (sentiment, issues, recommendations) and running independent checks concurrently to save latency.

### 4.3 Conditional Workflow (Routing / Branching)

A classifier node inspects the input and produces a structured label. A router function returns `Event(route=...)` so only the **single matching branch** executes next.

```text
                  START
                    │
                    ▼
               Classifier
                    │
                    ▼
                 Router
                    │
     ┌──────────────┼──────────────┐
     ▼              ▼              ▼
 "branch_a"     "branch_b"     "branch_c"
     │              │              │
     ▼              ▼              ▼
Specialist A   Specialist B   Specialist C
```

**Best for:** Customer support triage, intent routing, escalation logic, and dynamic agent/tool selection.

### 4.4 Iterative Workflow (Cyclic / Feedback Loop)

Output flows from a generator node to an evaluator node. A router checks whether the result meets a quality threshold (or hits a maximum retry limit). If not, the graph **loops back** to the generator with feedback until approved or capped.

```text
                    START
                      │
                      ▼
          ┌─────► Generator
          │           │
          │           ▼
          │       Reviewer
          │           │
          │           ▼
          │      Route Check
          │     ┌─────┴─────┐
          │     │           │
          │ "revise"    "finish"
          │     │           │
          └─────┘           ▼
                      Final Output
```

**Best for:** Draft-and-critique writing, code generation with review/test retries, and self-correcting extractions. Always define a hard stop (like `MAX_REVISIONS`) and reset loop counters on finish.

### 4.5 Complex Workflow (Mixed Pattern)

A **complex workflow** combines two, three, or all four previous patterns inside a single `Workflow` graph to mirror real-world business pipelines.

```text
                  START
                    │
                    ▼
                 Parser
                    │
                    ▼
              Intent Router
                    │
      ┌─────────────┴─────────────┐
      │                           │
"simple_faq"                  "complex"
      │                           │
      ▼              ┌────────────┼────────────┐
 Quick Reply         ▼            ▼            ▼
    Agent       Fact-Check   Risk Check  Policy Lookup
      │            Agent        Agent          │
      │              │            │            │
      │              └────────────┼────────────┘
      │                           ▼
      │                       JoinNode
      │                           │
      │                           ▼
      │              ┌───────► Drafter
      │              │            │
      │              │            ▼
      │              │        Reviewer
      │              │      ┌─────┴─────┐
      │              │      │           │
      │              │  "revise"    "approve"
      │              │      │           │
      │              └──────┘           │
      ▼                                 ▼
   Output                            Output
```

For example, an enterprise support or document-review pipeline might:
1. Run **sequential** preprocessing (clean input and extract structured fields),
2. Apply **conditional** routing (fast-track simple queries vs. send complex cases down a full pipeline),
3. Execute **parallel** checks (compliance, sentiment, and factual checks at once), and
4. Use an **iterative** draft-review loop before sending the final response.

> **Note:** The five folders in this repository isolate the four foundational patterns (`Sequential`, `Conditional`, `Parallel`, and `Iterative`) so each concept is easy to learn independently before combining them into complex workflows.
---

## 5. Directory Structure

Each subfolder is named after **what it does**, not its graph pattern:

```text
graph_workflows_adk/
├── bank_support/agent.py
├── bill_calculator/agent.py
├── email_draft_refiner/agent.py
├── product_review_analyzer/agent.py
└── py_flashcard_generator/agent.py
```

| # | Folder | Purpose | Pattern | Model |
| :-: | :--- | :--- | :--- | :--- |
| 1 | `bill_calculator` | Final bill after discount, GST & shipping | Sequential (Pure Python) | None |
| 2 | `py_flashcard_generator` | Python concept flashcard with metadata & tip | Sequential Hybrid (State) | `gemini-flash-latest` |
| 3 | `bank_support` | Routes banking queries to the right specialist | Conditional (Routing) | `gemini-flash-latest` |
| 4 | `product_review_analyzer` | Pros, cons & buyer verdict summary | Parallel (Fan-out / Fan-in) | `gemini-flash-latest` |
| 5 | `email_draft_refiner` | Drafts, scores & refines emails in a loop | Iterative (Cyclic) | `gemini-flash-latest` |

---

## 6. Project Walkthroughs (All 5 Examples)

The walkthroughs below move from the simplest graph to the most advanced so each new concept builds naturally on the previous one.

---

### 6.1 `bill_calculator`

* **Main Purpose:** Takes a base item price (e.g., `"1000"`) and calculates the final payable e-commerce bill by applying a **10% discount**, adding **18% GST**, and adding **₹50 flat shipping**.
* **Workflow Type:** **Sequential (Pure Python)** — zero LLM calls; demonstrates that ADK graphs can run deterministic Python functions cleanly in order using Direct Data Flow (`node_input`).

#### How the Flow Works

```text
START ("1000") ──► apply_discount (900.0) ──► add_gst (1062.0) ──► add_shipping (1112.0)
```

1. **`apply_discount`**: Converts the input string to a float, deducts 10%, and rounds to 2 decimal places.
2. **`add_gst`**: Takes the discounted subtotal and adds 18% GST.
3. **`add_shipping`**: Adds ₹50 flat shipping and returns the final bill amount.

#### Real Example

* **Input:** `"1000"`
* **Step 1 (`apply_discount`):** `1000 * 0.90 = 900.0`
* **Step 2 (`add_gst`):** `900.0 * 1.18 = 1062.0`
* **Step 3 (`add_shipping`):** `1062.0 + 50.0 = 1112.0`
* **Final Output:** `1112.0` (₹1,112.00 payable)

---

### 6.2 `py_flashcard_generator`

* **Main Purpose:** Picks one useful backend Python concept and creates a quick study flashcard showing the concept name, difficulty level, estimated read time, and a practical interview tip or analogy.
* **Workflow Type:** **Sequential Hybrid (Agents + Python Functions + Shared State)** — combines LLM generation with Python metadata lookup and `Event(output=..., state=...)` / `Event(message=...)`.

#### How the Flow Works

```text
START ──► concept_generator_agent ──► attach_study_meta ──► concept_tip_agent ──► build_flashcard
                                        (saves state)                              (reads state)
```

1. **`concept_generator_agent`** *(LLM)*: Returns just the name of a useful backend Python concept (e.g., `Python Decorators`).
2. **`attach_study_meta`** *(Python)*: Looks up difficulty level and read time in `STUDY_META`, saves `concept`, `level`, and `read_time` into shared `state` via `Event`, and forwards the concept name downstream via `output`.
3. **`concept_tip_agent`** *(LLM)*: Generates one crisp analogy or interview tip for that concept.
4. **`build_flashcard`** *(Python)*: Receives the tip as `node_input`, pulls `concept`, `level`, and `read_time` automatically from shared state, and emits a clean formatted card via `Event(message=card)`.

#### Real Example *(illustrative LLM output)*

* **Input:** `"Generate a flashcard"`
* **After Node 1 (`concept_generator_agent`):** `"Python Decorators"`
* **After Node 2 (`attach_study_meta`):** Saves state `{"concept": "Python Decorators", "level": "Intermediate", "read_time": "15 mins"}`
* **After Node 3 (`concept_tip_agent`):** `"Think of a decorator like a gift wrapper: it adds logging, auth, or timing around a function without modifying the function's core code."`
* **Final Output (`build_flashcard`):**

```text
Concept: Python Decorators
Level: Intermediate (15 mins)
Quick Tip: Think of a decorator like a gift wrapper: it adds logging, auth, or timing around a function without modifying the function's core code.
```

---

### 6.3 `bank_support`

* **Main Purpose:** Acts as a smart banking helpdesk that reads a customer's message, identifies the issue type (`fraud`, `upi_payment`, `account`, or `general`), and forwards it to the right specialist for an accurate, safe response.
* **Workflow Type:** **Conditional / Routing** — uses Pydantic `output_schema` for reliable classification and a router returning `Event(route=..., output=...)` to execute exactly one of four specialist branches.

#### How the Flow Works

```text
                                              ┌── "fraud"       ──► fraud_agent
START ──► query_classifier ──► route_query ───┼── "upi_payment" ──► upi_agent
             (BankQuery)                      ├── "account"     ──► account_agent
                                              └── "general"     ──► general_agent
```

1. **`query_classifier`** *(LLM + `output_schema=BankQuery`)*: Classifies the message strictly into one of four categories (`fraud`, `upi_payment`, `account`, `general`) while preserving the user's original query text.
2. **`route_query`** *(Python router)*: Reads `node_input.category` and emits `Event(route=node_input.category, output=node_input)`.
3. **Only one specialist runs** *(LLM + `input_schema=BankQuery`)*:
   * **`fraud_agent`**: Immediate security steps, reminds the user to contact the **1930 cybercrime helpline** / bank fraud desk, and warns never to share OTP/PIN.
   * **`upi_agent`**: Clear steps for failed/pending UPI transfers, asks for UTR/reference number and transaction date without fabricating refund statuses.
   * **`account_agent`**: Step-by-step guidance for KYC updates, login recovery, or account statements.
   * **`general_agent`**: Concise guidance for account opening, FD opening, loans, and other general banking queries.

#### Real Example *(illustrative LLM output)*

* **Input:** `"Rs. 2,500 got debited from my bank account via UPI but the shopkeeper didn't receive it."`
* **After Node 1 (`query_classifier`):** `{"category": "upi_payment", "query": "Rs. 2,500 got debited from my bank account via UPI but the shopkeeper didn't receive it."}`
* **After Node 2 (`route_query`):** Emits `route="upi_payment"` → skips `fraud_agent`, `account_agent`, and `general_agent`.
* **After Node 3B (`upi_agent`):** Gives clear next steps (wait briefly for auto-reversal, check transaction status inside the UPI app, keep the **UTR/reference number** and **transaction date** ready if raising a dispute with your bank) without guessing the refund status.

---

### 6.4 `product_review_analyzer`

* **Main Purpose:** Reads a raw product review and turns it into a clean, scannable buyer summary highlighting the positives, drawbacks, overall recommendation, and ideal buyer profile.
* **Workflow Type:** **Parallel (Fan-out / Fan-in)** — runs three specialized extraction agents concurrently from `START`, synchronizes them at a `JoinNode`, and merges their aggregated results using a final summary agent.

#### How the Flow Works

```text
          ┌──► pros_agent    ──┐
START ────┼──► cons_agent    ──┼──► join_node ──► summary_agent ──► Buyer Summary
          └──► verdict_agent ──┘
```

1. **Fan-out (Parallel Execution):** All three agents receive the original review at the exact same time:
   * **`pros_agent`**: Pulls only positive highlights mentioned in the text.
   * **`cons_agent`**: Pulls only complaints, defects, or trade-offs mentioned in the text.
   * **`verdict_agent`**: Labels the overall stance (`recommend`, `mixed`, or `avoid`) and notes who the product suits best.
2. **Fan-in (`join_node`):** Synchronizes all three incoming branches and aggregates their outputs together.
3. **`summary_agent`** *(LLM)*: Synthesizes all three extracted pieces into one crisp, easy-to-scan buyer report.

#### Real Example *(illustrative LLM output)*

* **Input:** `"Great sound quality and battery easily lasts two days on these earbuds. Call clarity outdoors is average though, and the charging case scratches quickly. Still good value for casual music listeners under ₹2,000."`
* **Parallel Outputs:**
  * `pros_agent`: Great sound quality; ~2-day battery life; good value for price.
  * `cons_agent`: Average outdoor call clarity; charging case scratches easily.
  * `verdict_agent`: `recommend` (with minor trade-offs) — best suited for casual music listeners looking for value.
* **Final Output (`summary_agent`):** Produces a structured buyer summary with **Pros**, **Cons**, **Overall Verdict**, and **Best For** sections grounded strictly in the original review.

---

### 6.5 `email_draft_refiner`

* **Main Purpose:** Takes a rough email situation, drafts an email, strictly reviews and scores it (`0–10`) across six communication criteria, and automatically loops back to revise it until the email scores **8 or higher** (or hits **3 revisions**).
* **Workflow Type:** **Iterative / Cyclic (Feedback Loop)** — demonstrates back-edges, Pydantic review scoring, state-tracked revision counts (`Event(route=..., output=..., state=...)`), loop termination guards, and state reset on completion (`Event(message=..., state=...)`).

> **Demo Note:** In this learning example, `drafter_agent` uses a two-mode instruction that **intentionally produces a rough, weak draft on Pass 1** (when only a topic is given) and switches to a polished professional writer on Pass 2+ (when a draft + feedback arrive). This guarantees the reader can observe the full iterative feedback loop in action rather than seeing the email pass on the first try.

#### How the Flow Works

```text
START ──► drafter_agent ──► reviewer_agent ──► route_review
                ▲           (EmailReview)           │
                │                             score < 8 &
                └─────── "revise" ──────  revisions < 3
                        (+1 count)                  │
                                              score >= 8 or
                                              revisions >= 3
                                                    │
                                              "finish" ──► display_email (resets count to 0)
```

1. **`drafter_agent`** *(LLM)*:
   * **Mode 1 (initial topic only):** Deliberately generates an unclear, wordy, poorly structured draft with missing details.
   * **Mode 2 (draft + feedback):** Ignores Mode 1 and rewrites the email incorporating every review point into a clear, polite, complete message.
2. **`reviewer_agent`** *(LLM + `output_schema=EmailReview`)*: Evaluates the draft across six criteria — **Clarity**, **Professional tone**, **Conciseness**, **Clear call-to-action (CTA)**, **Completeness of information** (easy for a first-time reader), and **Structure & formatting** — returning the draft unchanged, a `0–10` score, and actionable feedback.
3. **`route_review`** *(Python router)*:
   * If `score >= 8` or `revision_count >= MAX_REVISIONS` (3), routes to **`"finish"`**.
   * Otherwise, increments `revision_count` in shared `state` and routes back to **`"revise"`** (`drafter_agent`).
4. **`display_email`** *(Python)*: Displays the final email, approval status, quality score, and total revisions via `Event(message=...)`, then resets `revision_count` back to `0` for clean subsequent runs.

#### Real Example *(illustrative LLM output)*

* **Input:** `"Ask my manager for 2 days of casual leave next Thursday and Friday to attend a family wedding."`
* **Pass 1 (`drafter_agent`, Mode 1):** Produces a vague, messy note without a subject line, exact dates, or handover plan.
* **Pass 1 (`reviewer_agent`):** Scores **`3/10`** — flags missing subject line, missing exact dates, overly casual tone, lack of coverage/handover info, and unclear CTA.
* **Router (`route_review`):** `3 < 8` and `revision_count = 0 < 3` → increments `revision_count` to `1` and loops back to `drafter_agent`.
* **Pass 2 (`drafter_agent`, Mode 2):** Rewrites a crisp, friendly, well-structured email with a clear `Subject:` line, exact leave dates, backup contact/handover plan, and a polite approval request.
* **Pass 2 (`reviewer_agent`):** Scores **`9/10`**.
* **Router (`route_review`):** `9 >= 8` → routes to `display_email`.
* **Final Output (`display_email`):**

```text
Subject: Leave Request — Casual Leave for 2 Days (Next Thursday & Friday)

Hi [Manager's Name],

I would like to request two days of casual leave next Thursday and Friday to attend a family wedding.

I will wrap up all pending tasks before leaving and share a brief handover note with [Teammate's Name], who can handle any urgent updates while I am away. I will be back online on Monday.

Could you please approve my request?

Best regards,
[Your Name]

Status: Email approved
Quality Score: 9/10
Total Revisions: 1
```

---

## 7. Run Locally

```bash
cd graph_workflows_adk
# Add GOOGLE_API_KEY=your_key to your environment or .env (not needed for bill_calculator)
adk web
```

Open the local URL shown in the terminal, pick any workflow from the dropdown, and send a test prompt.

---

## 8. Official References

* [Why we built ADK 2.0 — Google Developers Blog](https://developers.googleblog.com/why-we-built-adk-20/)
* [Welcome to ADK 2.0 — Docs](https://adk.dev/2.0/)
* [Graph-based agent workflows — Docs](https://adk.dev/graphs/)
* [Workflows overview — Docs](https://adk.dev/workflows/)