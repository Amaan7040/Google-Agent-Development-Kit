# `expense_extractor_agent` — Structured Output Agent (Google ADK)

`expense_extractor_agent` is a lightweight Google Agent Development Kit (ADK) agent that converts unstructured natural-language expense notes into clean, strictly validated JSON using **Pydantic `output_schema`**.

---

## How It Works

1. **Input:** Takes a casual user message describing an expense (e.g., *"Paid 2.5k for flight tickets via Card"*).
2. **Extraction & Normalization:** Uses `gemini-3.6-flash` to extract key fields while following a strict **no-guessing** rule (missing details default to `None` or `"Unknown"`).
3. **Structured Output:** Enforces the `ExpenseEntry` Pydantic schema so the response is always valid JSON—never free-form prose—and saves the result into session state under the key `expense_entry`.

---

## Output Schema (`ExpenseEntry`)

| Field | Type | Validation / Allowed Values | Description |
| :--- | :--- | :--- | :--- |
| `title` | `str \| None` | Default: `None` | Short, properly capitalized title of the expense |
| `amount_inr` | `int \| None` | `0` to `1,000,000` (Default: `None`) | Expense amount in INR as a plain integer (e.g., converts `'2.5k'` $\rightarrow$ `2500`) |
| `category` | `Literal` | `"Food"`, `"Travel"`, `"Bills"`, `"Shopping"`, `"Other"` | Best-matching expense category (Default: `"Other"`) |
| `payment_mode` | `Literal` | `"UPI"`, `"Card"`, `"Cash"`, `"NetBanking"`, `"Unknown"` | Payment method mentioned in the text (Default: `"Unknown"`) |

---

## Example Usage

### User Prompt
> *"Paid 2.5k for dinner with friends using UPI"*

### Agent JSON Output (`state['expense_entry']`)
```json
{
  "title": "Dinner With Friends",
  "amount_inr": 2500,
  "category": "Food",
  "payment_mode": "UPI"
}
```

---

## Setup & Running with ADK

1. **Install dependencies:**
   ```bash
   pip install google-adk pydantic python-dotenv
   ```

2. **Add your API key in `.env` inside the agent folder:**
   ```env
   GOOGLE_API_KEY=your_gemini_api_key_here
   ```

3. **Start ADK Web UI from the parent directory:**
   ```bash
   adk web
   ```
   Open `http://127.0.0.1:8000`, select **`expense_extractor_agent`**, and send any expense sentence to test the JSON output.