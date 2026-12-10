# Google-Agent-Development-Kit

Push Codes of my learning of multi agent systems via Google ADK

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