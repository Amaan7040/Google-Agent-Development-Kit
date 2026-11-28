from google.adk.agents.llm_agent import Agent

root_agent = Agent(
    model='gemini-3.6-flash',
    name='session_agent',
    description='A helpful assistant for user questions.',
    instruction='Answer user questions to the best of your knowledge',
)
