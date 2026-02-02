import os
import streamlit as st
import google.generativeai as genai
import logging
import json

# --- PAGE SETUP ---
st.set_page_config(page_title="MarinersBase AI Assistant", page_icon="⚓")
st.title("⚓ MarinersBase AI Trip Assistant")
st.markdown("Enter your trip details below to generate a custom AI passage summary.")

# --- LOGGING ---
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("marinersbase")

# --- API CONFIGURATION ---
# Prefer storing GEMINI_API_KEY in Streamlit Secrets (st.secrets["GEMINI_API_KEY"])
# Fallback to environment variable GEMINI_API_KEY or manual entry in sidebar
secrets_key = st.secrets.get("GEMINI_API_KEY", None) if hasattr(st, "secrets") else None
env_key = os.getenv("GEMINI_API_KEY", None)
api_key = secrets_key or env_key or st.sidebar.text_input("Enter Gemini API Key (or set as secret)", type="password")

if not api_key:
    st.warning("Please provide a Gemini API key via Streamlit Secrets, environment variable GEMINI_API_KEY, or the sidebar to begin.")
    st.stop()

# Configure the client
try:
    genai.configure(api_key=api_key)
    model = genai.GenerativeModel("gemini-1.5-flash")
except Exception as e:
    logger.exception("Failed to configure Gemini client")
    st.error("Unable to configure the Gemini client. Check your API key and network.")
    st.stop()

# --- USER INPUTS ---
col1, col2 = st.columns(2)
with col1:
    destination = st.text_input("Destination Port", placeholder="e.g. Antigua").strip()
with col2:
    vessel_type = st.selectbox("Vessel Type", ["Sailboat", "Motor Yacht", "Catamaran"])

weather_notes = st.text_area("Current Weather/Sea State Notes", placeholder="e.g. 20kt NE winds, 2m swell").strip()

def build_prompt(vessel: str, dest: str, weather: str) -> str:
    safe_vessel = vessel or "vessel"
    safe_dest = dest or "your destination"
    safe_weather = weather or "no current weather notes provided"
    prompt = (
        f"You are an expert circumnavigator and weather router.\n"
        f"Provide a brief, professional sailing briefing for a {safe_vessel} heading to {safe_dest}.\n"
        f"Current conditions: {safe_weather}.\n\n"
        "Include:\n"
        "1. Navigational hazards to watch for.\n"
        "2. Best approach advice.\n"
        "3. A friendly 'MarinersBase' tip for the crew.\n\n"
        "Keep it concise (3-6 short paragraphs) and use plain, actionable language."
    )
    return prompt

def generate_briefing(prompt: str):
    try:
        resp = model.generate_content(prompt)
        text = None
        if hasattr(resp, "text"):
            text = resp.text
        elif isinstance(resp, dict):
            text = resp.get("candidates", [{}])[0].get("content") or resp.get("output") or json.dumps(resp)
        else:
            text = str(resp)
        return text
    except Exception:
        logger.exception("Error while generating content")
        raise

if st.button("Generate Passage Briefing"):
    if not destination:
        st.error("Please enter a destination.")
    else:
        prompt = build_prompt(vessel_type, destination, weather_notes)
        with st.spinner("Consulting the digital charts..."):
            try:
                briefing = generate_briefing(prompt)
                if not briefing:
                    st.error("No briefing text returned from the model.")
                else:
                    st.subheader(f"Briefing for {destination}")
                    st.markdown(briefing)
                    st.info("Disclaimer: For informational purposes only. Always consult official charts and local authorities.")
                    st.markdown(
                        f"""
                        <button onclick="navigator.clipboard.writeText({json.dumps(briefing)})">
                            Copy briefing to clipboard
                        </button>
                        """,
                        unsafe_allow_html=True,
                    )
            except Exception:
                st.error("Failed to generate briefing. See logs for details.")
                logger.exception("Generation failed")
