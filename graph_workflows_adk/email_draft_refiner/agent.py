from google.adk import Agent, Workflow, Event
from pydantic import BaseModel, Field

MAX_REVISIONS = 3


# Define the review schema
class EmailReview(BaseModel):
    email_draft: str
    score: int = Field(ge=0, le=10)
    feedback: str


# Node 1: Draft or revise the email
drafter_agent = Agent(
    name="drafter_agent",
    model="gemini-flash-latest",
    # The Below instruction is designed to handle both drafting and revising emails based on the input provided.
    instruction="""
You are a crisp unprofessional email writer.
If you receive a topic or situation, write a unclear, bad, unconcise email (no Subject + Body).

If you receive an existing email draft along with feedback, revise the email incorporating every point and do the following:
You are a crisp professional email writer.
If you receive a topic or situation, write a clear, polite, concise email (no Subject + Body), with friendly tone and complete information about it.
Return only the email.
""",
)

# Node 2: Strictly review the email draft
reviewer_agent = Agent(
    name="reviewer_agent",
    model="gemini-flash-latest",
    instruction="""
You are a strict communication reviewer. Evaluate the provided email draft based on:
- Clarity
- Professional tone
- Conciseness
- Clear call-to-action (CTA)
- Completeness of information -> like based on the topic the email has enough information to convey the message effectively and easily to a newbie reader.
- Structure and formatting
Assign an overall score between 0 and 10 and provide actionable feedback for improvement.
Include the original email draft unchanged in email_draft.
""",
    output_schema=EmailReview,
)

# Node 3: Decide whether to revise or finish
def route_review(node_input: EmailReview, revision_count: int = 0):
    if node_input.score >= 8 or revision_count >= MAX_REVISIONS:
        return Event(route="finish", output=node_input)
    return Event(
        route="revise",
        output=node_input,
        state={"revision_count": revision_count + 1},
    )

# Node 4: Display the final email and reset state
def display_email(node_input: EmailReview, revision_count: int = 0):
    status = "Email approved" if node_input.score >= 8 else "Maximum revisions reached"
    return Event(
        message=(
            f"{node_input.email_draft}\n\n"
            f"Status: {status}\n"
            f"Quality Score: {node_input.score}/10\n"
            f"Total Revisions: {revision_count}"
        ),
        state={"revision_count": 0},
    )

# Define the iterative workflow
root_agent = Workflow(
    name="email_refinement_workflow",
    edges=[
        ("START", drafter_agent, reviewer_agent, route_review),
        (route_review, {
            "revise": drafter_agent,
            "finish": display_email,
        }),
    ],
)