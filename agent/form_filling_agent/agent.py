# Form Filling Agent (Google ADK)
# Talks to the user and asks for the details that are still missing.
# Run from the project folder:  adk web agent

import os

from dotenv import load_dotenv
from google.adk.agents import Agent
from google.adk.models.lite_llm import LiteLlm

load_dotenv()

# ADK talks to NVIDIA through LiteLLM. "nvidia_nim/" tells LiteLLM to use build.nvidia.com.
MODEL = LiteLlm(model="nvidia_nim/nvidia/nemotron-3.5-lightning-30b-a3b", api_key=os.getenv("NVIDIA_API_KEY"))

# Details each form needs (same list as the backend)
FORM_FIELDS = {
    "pension": ["name", "dob", "aadhaar_last4", "address"],
    "scholarship": ["name", "dob", "father_name", "aadhaar_last4"],
    "ration": ["name", "aadhaar_last4", "address"]
}


# Function 1 (Tool 1): get_form_fields
# Purpose: Tell the agent which details the chosen form needs
# tool_context.state is the agent's memory for this chat.
# (ADK reads ": str" to know what to send, so we keep it.)

def get_form_fields(form_id: str, tool_context):
    """Get the list of details a form needs. form_id is one of: pension, scholarship, ration."""
    if form_id not in FORM_FIELDS:
        return {"error": "Unknown form. Choose pension, scholarship or ration."}

    tool_context.state["asked_fields"] = FORM_FIELDS[form_id]
    return {"form": form_id, "fields": FORM_FIELDS[form_id]}


# Function 2 (Tool 2): save_answer
# Purpose: Save one answer and say which details are still missing

def save_answer(field: str, value: str, tool_context):
    """Save one answer the user gave for a form field."""
    tool_context.state["answer_" + field] = value

    missing = []
    for f in tool_context.state.get("asked_fields", []):
        if "answer_" + f not in tool_context.state:
            missing.append(f)

    return {"saved": field, "still_missing": missing}


# Function 3: has_full_aadhaar
# Purpose: Check if the text has a full 12 digit Aadhaar number (spaces and dashes are ignored)

def has_full_aadhaar(text):
    text = str(text).replace(" ", "").replace("-", "")
    count = 0
    for ch in text:
        if ch.isdigit():
            count = count + 1
            if count >= 12:
                return True
        else:
            count = 0
    return False


# Function 4 (Guardrail): check_before_tool
# Purpose: ADK runs this before every tool. Block unasked details and full Aadhaar numbers.
# Return None = allow. Return a message = block.

def check_before_tool(tool, args, tool_context):
    if tool.name != "save_answer":
        return None

    if args.get("field") not in tool_context.state.get("asked_fields", []):
        return {"error": "This form does not ask for that detail. Do not save it."}

    if has_full_aadhaar(args.get("value", "")):
        return {"error": "Never save the full Aadhaar number. Ask only the last 4 digits."}

    return None


# The Agent
# Purpose: Join the model, the instructions, the 2 tools and the guardrail into one agent.
# adk web looks for this exact name: root_agent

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
