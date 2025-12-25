import os
from dotenv import load_dotenv
import streamlit as st
import vertexai
from vertexai.generative_models import GenerativeModel, Part, SafetySetting

load_dotenv()

# 1. SETUP (Do this once)
PROJECT_ID = os.getenv("PROJECT_ID", "default-api-key")
vertexai.init(project=PROJECT_ID, location="us-central1")

# Load the model (Gemini 1.5 Pro is best for scientific analysis)
model = GenerativeModel("gemini-1.5-pro-preview-0409")

# 2. DEFINE THE AGENTS (As Functions)


def agent_xenologist(user_input_text, image_part=None):
    """The Scientist: Extracts raw facts."""
    system_prompt = """
    You are the Xenologist. Extract scientific facts from the provided text/image.
    Output strictly in JSON format: {"Target": "...", "Key_Findings": ["..."], "Confidence": "..."}
    """

    contents = [system_prompt, user_input_text]
    if image_part:
        contents.append(image_part)

    response = model.generate_content(contents)
    return response.text


def agent_sentinel(original_text, xenologist_json):
    """The Fact-Checker: Verifies the JSON against the original text."""
    system_prompt = """
    You are the Sentinel. Verify the claims in the JSON against the source text.
    If a claim is not in the source, REMOVE IT.
    Output the cleaned, verified JSON.
    """

    response = model.generate_content(
        [system_prompt, f"Source: {original_text}", f"Claims: {xenologist_json}"]
    )
    return response.text


def agent_bard(verified_facts, user_age):
    """The Storyteller: Writes the narrative."""
    system_prompt = f"""
    You are the Cosmic Bard. Write a short, awe-inspiring story for a {user_age} year old student
    based STRICTLY on these verified facts: {verified_facts}.
    Use metaphors (e.g., 'cosmic dance' for gravity).
    """

    response = model.generate_content([system_prompt])
    return response.text


def agent_architect(story_text):
    """The Dev: Generates UI Config."""
    system_prompt = """
    You are the Architect. Based on the story, suggest ONE interactive element.
    Output JSON: {"Module": "Spectral_Slider", "Config": "..."}
    """
    response = model.generate_content([system_prompt, story_text])
    return response.text


# 3. THE FRONTEND (Streamlit)
st.title("Wandering Darkness: JWST Translator")

# Input Section
uploaded_file = st.file_uploader("Upload JWST Paper (PDF)", type="pdf")
jwst_image = st.file_uploader("Upload Spectrum Image", type=["jpg", "png"])
user_age = st.slider("Target Student Age", 5, 18, 12)

if st.button("Analyze & Generate"):
    with st.spinner("Gemini Agents are working..."):

        # In a real hackathon, just paste the text from the PDF here to save time parsing
        raw_text = "Paste your PDF text here or use a PDF parsing lib like PyPDF2"

        # Step 1: Xenologist
        st.subheader("1. Xenologist Analysis")
        # Note: In real code, process the image into 'Part' format first
        facts = agent_xenologist(raw_text)
        st.code(facts)

        # Step 2: Sentinel
        st.subheader("2. Sentinel Verification")
        verified = agent_sentinel(raw_text, facts)
        st.success("Facts Verified")

        # Step 3: Bard
        st.subheader("3. The Story")
        story = agent_bard(verified, user_age)
        st.write(story)

        # Step 4: Architect
        st.subheader("4. Interactive Module Spec")
        ui_spec = agent_architect(story)
        st.json(ui_spec)
