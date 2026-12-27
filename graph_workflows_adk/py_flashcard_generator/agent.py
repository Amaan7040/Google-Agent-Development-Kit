from google.adk import Agent, Workflow, Event

STUDY_META = {
    "Python Decorators": ("Intermediate", "15 mins"),
    "List Comprehension": ("Beginner", "10 mins"),
    "Asyncio Event Loop": ("Advanced", "25 mins"),
}

# Node 1: Generate a Python concept name
concept_generator_agent = Agent(
    name="concept_generator_agent",
    model="gemini-flash-latest",
    instruction=(
        "Return the name of one useful Python concept for backend developers. "
        "Return only the concept name."
    ),
)

# Node 2: Save concept and metadata into workflow state
def attach_study_meta(node_input: str):
    concept = node_input.strip()
    level, read_time = STUDY_META.get(concept, ("Intermediate", "15 mins"))
    return Event(
        output=concept,
        state={
            "concept": concept,
            "level": level,
            "read_time": read_time,
        },
    )

# Node 3: Generate an interview tip or analogy
concept_tip_agent = Agent(
    name="concept_tip_agent",
    model="gemini-flash-latest",
    instruction="Give one practical, crisp real-world analogy or interview tip for the provided Python concept.",
)

# Node 4: Build the final flashcard
def build_flashcard(node_input: str, concept: str = "", level: str = "", read_time: str = ""):
    card = (
        f"Concept: {concept}\n"
        f"Level: {level} ({read_time})\n"
        f"Quick Tip: {node_input}"
    )
    return Event(message=card)

# Define the sequential hybrid workflow
root_agent = Workflow(
    name="concept_card_workflow",
    edges=[
        ("START", concept_generator_agent, attach_study_meta, concept_tip_agent, build_flashcard)
    ],
)