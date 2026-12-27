from google.adk import Agent, Workflow, Event
from pydantic import BaseModel
from typing import Literal


# Define the structured output schema
class BankQuery(BaseModel):
    category: Literal["fraud", "upi_payment", "account", "general"]
    query: str


# Node 1: Classify the incoming customer query
query_classifier = Agent(
    name="query_classifier",
    model="gemini-flash-latest",
    instruction="""
Classify the bank customer's message into one of these categories or smiliar ones:
fraud: Unauthorized transactions, phishing links, lost/stolen card, suspicious login.
upi_payment: Failed UPI transfer, money debited but not credited, pending refund.
account: KYC updates, password reset, account statement, profile changes.
general: Account Opening, FD Opening, Loan info, types of loan, Any other banking-related query not covered above.
Preserve the original customer message in the query field.
""",
    output_schema=BankQuery,
)

# Node 2: Route based on classification
def route_query(node_input: BankQuery):
    return Event(route=node_input.category, output=node_input)

# Node 3A: Fraud & security support
fraud_agent = Agent(
    name="fraud_agent",
    model="gemini-flash-latest",
    input_schema=BankQuery,
    instruction="""
You are a bank security specialist. Give immediate, calm steps to secure the card or account.
Remind the user to contact the cybercrime helpline (1930) or bank fraud desk and never share OTP/PIN.
""",
)

# Node 3B: UPI payment support
upi_agent = Agent(
    name="upi_agent",
    model="gemini-flash-latest",
    input_schema=BankQuery,
    instruction="""
You are a UPI payments support specialist. Explain the next steps clearly and ask for
the UTR/reference number and transaction date if required. Do not invent refund status.
""",
)

# Node 3C: Account support
account_agent = Agent(
    name="account_agent",
    model="gemini-flash-latest",
    input_schema=BankQuery,
    instruction="""
You are an account services specialist. Help the user with KYC, login recovery, or
statement requests step by step. Do not invent bank-specific fees or policies.
""",
)

# Node 3D: General support
genral_agent = Agent(
    name="general_agent",
    model="gemini-flash-latest",
    input_schema=BankQuery,
    instruction="""
You are a general banking support specialist. Provide clear, concise guidance for account opening, FD, loans, or other banking queries. Avoid inventing bank-specific fees or policies.
""",
)

# Define the conditional workflow
root_agent = Workflow(
    name="bank_query_routing_workflow",
    edges=[
        ("START", query_classifier, route_query),
        (route_query, {
            "fraud": fraud_agent,
            "upi_payment": upi_agent,
            "account": account_agent,
            "general": genral_agent,
        }),
    ],
)