from dotenv import load_dotenv
import streamlit as st
import google.generativeai as genai
import os

load_dotenv()

# --- CONFIGURATION ---
# PASTE YOUR KEY HERE DIRECTLY FOR THE HACKATHON
# (In a real app, use st.secrets or env vars, but for now, just paste it)
API_KEY = os.getenv("API_KEY")

genai.configure(api_key=API_KEY)

model = genai.GenerativeModel("gemini-1.5-pro-preview-0409")

# --- AGENT FUNCTIONS ---


def agent_xenologist(user_input_text):
    """The Scientist: Extracts raw facts."""
    system_prompt = """
    You are the Xenologist. Extract scientific facts from the provided text.
    Output strictly in JSON format: {"Target": "...", "Key_Findings": ["..."], "Confidence": "..."}
    """
    # In this SDK, we just pass the prompt + content together
    response = model.generate_content(
        system_prompt + "\n\nTEXT TO ANALYZE:\n" + user_input_text
    )
    return response.text


def agent_sentinel(original_text, xenologist_json):
    """The Fact-Checker: Verifies the JSON against the original text."""
    system_prompt = f"""
    You are the Sentinel. Verify the claims in the JSON against the source text.
    If a claim is not in the source, REMOVE IT.
    Output the cleaned, verified JSON.
    
    SOURCE TEXT: {original_text}
    CLAIMS JSON: {xenologist_json}
    """
    response = model.generate_content(system_prompt)
    return response.text


def agent_bard(verified_facts, user_age):
    """The Storyteller: Writes the narrative."""
    system_prompt = f"""
    You are the Cosmic Bard. Write a short, awe-inspiring story for a {user_age} year old student
    based STRICTLY on these verified facts: {verified_facts}.
    Use metaphors (e.g., 'cosmic dance' for gravity).
    """
    response = model.generate_content(system_prompt)
    return response.text


def agent_architect(story_text):
    """The Dev: Generates UI Config."""
    system_prompt = f"""
    You are the Architect. Based on the story, suggest ONE interactive element.
    Output JSON: {{"Module": "Spectral_Slider", "Config": "..."}}
    
    STORY: {story_text}
    """
    response = model.generate_content(system_prompt)
    return response.text


# --- FRONTEND (Streamlit) ---
st.set_page_config(page_title="Wandering Darkness", layout="wide")

st.title("🌌 Wandering Darkness: JWST Translator")
st.caption("Powered by Gemini 1.5 Flash (No Billing Required)")

# Sidebar for inputs
with st.sidebar:
    st.header("Mission Control")
    user_age = st.slider("Target Student Age", 5, 18, 12)
    # Hackathon Trick: Pre-fill this text area with a sample abstract so you don't have to type it live
    default_text = "The James Webb Space Telescope has revealed the chemical profile of the exoplanet WASP-39b, showing clear evidence of carbon dioxide in its atmosphere for the first time. This finding offers insights into the planet's formation history."
    raw_text = st.text_area("Paste JWST Abstract/Text:", value=default_text, height=200)
    run_btn = st.button("🚀 Launch Analysis", type="primary")

if run_btn:
    with st.spinner("Gemini Agents are analyzing the cosmos..."):

        # 1. Xenologist
        col1, col2 = st.columns(2)

        with col1:
            st.subheader("1. Xenologist (Analysis)")
            facts = agent_xenologist(raw_text)
            st.info(facts)

        # 2. Sentinel
        with col2:
            st.subheader("2. Sentinel (Verification)")
            verified = agent_sentinel(raw_text, facts)
            st.success(verified)

        st.divider()

        # 3. Bard
        st.subheader("3. The Story")
        story = agent_bard(verified, user_age)
        st.write(story)

        # 4. Architect
        st.subheader("4. Interaction Specs")
        ui_spec = agent_architect(story)
        st.json(ui_spec)
