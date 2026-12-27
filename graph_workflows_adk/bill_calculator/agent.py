from google.adk import Workflow
from google.adk.workflow import START


def apply_discount(node_input: str) -> float:
    price = float(node_input)
    return round(price * 0.90, 2)  # 10% flat discount


def add_gst(node_input: float) -> float:
    return round(node_input * 1.18, 2)  # 18% GST


def add_shipping(node_input: float) -> float:
    return round(node_input + 50.0, 2)  # ₹50 flat shipping


root_agent = Workflow(
    name="price_pipeline_workflow",
    edges=[
        (START, apply_discount, add_gst, add_shipping)
    ],
)