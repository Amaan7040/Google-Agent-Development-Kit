from typing import Literal
from pydantic import BaseModel, Field
from google.adk import Agent


class ExpenseEntry(BaseModel):
    title: str | None = Field(
        default=None,
        description="Short title or item name of the expense, properly capitalized",
    )
    amount_inr: int | None = Field(
        default=None,
        ge=0,
        le=1000000,
        description="Expense amount in INR as a plain integer. Convert '2.5k' to 2500",
    )
    category: Literal["Food", "Travel", "Bills", "Shopping", "Other"] = Field(
        default="Other",
        description="Category that best fits the expense",
    )
    payment_mode: Literal["UPI", "Card", "Cash", "NetBanking", "Unknown"] = Field(
        default="Unknown",
        description="Payment method mentioned in the message",
    )


root_agent = Agent(
    name="expense_extractor_agent",
    model="gemini-3.6-flash",
    description="Extracts structured expense details from a user's note.",
    instruction=(
        "Read the user's message and extract the expense details strictly into the schema. "
        "If something is not mentioned, use None or 'Unknown'. Never guess."
    ),
    output_schema=ExpenseEntry,
    output_key="expense_entry",
)