from google.adk import Agent, Workflow
from google.adk.workflow import JoinNode

# Node 1A: Extract positive highlights
pros_agent = Agent(
    name="pros_agent",
    model="gemini-flash-latest",
    instruction="""
Extract only the positive points and strengths mentioned in the product review.
Do not invent any features that were not mentioned.
""",
)

# Node 1B: Extract complaints and defects
cons_agent = Agent(
    name="cons_agent",
    model="gemini-flash-latest",
    instruction="""
Extract the problems, complaints, or trade-offs mentioned in the product review.
Do not invent any additional drawbacks.
""",
)

# Node 1C: Extract buyer stance & ideal use case
verdict_agent = Agent(
    name="verdict_agent",
    model="gemini-flash-latest",
    instruction="""
Classify the buyer's overall stance as recommend, mixed, or avoid based on the review.
Briefly mention who this product is best suited for based strictly on the text.
""",
)

# Node 2: Combine parallel outputs
join_node = JoinNode(name="join_node")

# Node 3: Generate consolidated buyer summary
summary_agent = Agent(
    name="summary_agent",
    model="gemini-flash-latest",
    instruction="""
You are a product review analyst. You will receive extracted pros, cons, and an overall verdict.
Combine them into a well-structured, scannable buyer summary report.
""",
)

# Define the parallel workflow
root_agent = Workflow(
    name="product_review_workflow",
    edges=[
        # fan-out
        ("START", pros_agent, join_node),
        ("START", cons_agent, join_node),
        ("START", verdict_agent, join_node),
        # fan-in
        (join_node, summary_agent),
    ],
)