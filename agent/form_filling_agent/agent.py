# FILE: agent/form_filling_agent/agent.py  (Monica)
# What it does : Chat agent (Google ADK). Asks the user, one by one, for the details
#                the form still needs. Never asks for the full Aadhaar number.
# Where it starts:
#   Run  adk web agent  -> ADK opens this file and starts  root_agent  (at the bottom).
#   It runs on its own (a chat page), not through Jyoshna's backend.

import os

from dotenv import load_dotenv
from google.adk.agents import Agent
from google.adk.models.lite_llm import LiteLlm

load_dotenv()

MODEL = LiteLlm(
    model="nvidia_nim/nvidia/nemotron-3.5-lightning-30b-a3b",
    api_key=os.getenv("NVIDIA_API_KEY")
)

FORM_FIELDS = {
    "pension": ["name", "dob", "aadhaar_last4", "address"],
    "scholarship": ["name", "dob", "father_name", "aadhaar_last4"],
    "ration": ["name", "aadhaar_last4", "address"]
}


# Function 1 (Tool 1): get_form_fields
# Purpose   : Tell the agent which details the chosen form needs, and remember them.
# Called by : the AI model, when the user says which form they want.
# Note      : tool_context.state is the agent's memory. ADK needs ": str" and the """text""".

def get_form_fields(form_id: str, tool_context):
    """Get the list of details a form needs. form_id is one of: pension, scholarship, ration."""
    if form_id not in FORM_FIELDS:
        return {"error": "Unknown form. Choose pension, scholarship or ration."}

    tool_context.state["asked_fields"] = FORM_FIELDS[form_id]
    return {"form": form_id, "fields": FORM_FIELDS[form_id]}


# Function 2 (Tool 2): save_answer
# Purpose   : Save one answer and say which details are still missing.
# Called by : the AI model, after each answer (only if check_before_tool allows it).

def save_answer(field: str, value: str, tool_context):
    """Save one answer the user gave for a form field."""
    tool_context.state["answer_" + field] = value

    missing = []
    for form_field in tool_context.state.get("asked_fields", []):
        if "answer_" + form_field not in tool_context.state:
            missing.append(form_field)

    return {"saved": field, "still_missing": missing}


# Function 3: has_full_aadhaar
# Purpose   : True if the text has a full 12 digit Aadhaar number (spaces and dashes ignored).
# Called by : check_before_tool (below), and tests/test_agent.py

def has_full_aadhaar(text):
    text = str(text).replace(" ", "").replace("-", "")
    digits_in_a_row = 0
    for letter in text:
        if letter.isdigit():
            digits_in_a_row = digits_in_a_row + 1
            if digits_in_a_row >= 12:
                return True
        else:
            digits_in_a_row = 0
    return False


# Function 4 (Guardrail): check_before_tool
# Purpose   : Safety check. Blocks details the form did not ask for, and full Aadhaar numbers.
#             Returns None = allow, a message = block.
# Called by : ADK, automatically before every tool.

def check_before_tool(tool, args, tool_context):
    if tool.name != "save_answer":
        return None

    if args.get("field") not in tool_context.state.get("asked_fields", []):
        return {"error": "This form does not ask for that detail. Do not save it."}

    if has_full_aadhaar(args.get("value", "")):
        return {"error": "Never save the full Aadhaar number. Ask only the last 4 digits."}

    return None


# root_agent   (STARTING POINT of this file)
# Purpose   : Joins the model, instructions, the 2 tools and the guardrail into one agent.
# Called by : adk web agent  (ADK looks for this exact name)

root_agent = Agent(
    name="form_filling_agent",
    model=MODEL,
    description="Helps elderly and rural users fill government forms.",
    instruction="""You help elderly and rural people in India fill a government form.
Speak in simple words, in the user's language (Kannada, Hindi or English).
1. Ask which form they want, then call get_form_fields.
2. Ask for ONE missing detail at a time. Call save_answer after each answer.
3. Ask only the last 4 digits of Aadhaar, never the full number.
4. Never ask for details the form does not need.
5. When nothing is missing, read all answers back and tell them to say yes on the review screen.""",
    tools=[get_form_fields, save_answer],
    before_tool_callback=check_before_tool
)
