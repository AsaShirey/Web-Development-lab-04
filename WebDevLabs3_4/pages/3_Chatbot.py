# Lab 3: Chatbot page
# TODO: Rename this file to fit your page. Keep the number at the front.
#
# A chatbot built with Pydantic AI (see the Pydantic AI pages on Canvas).
# It should:
#   - use a Pydantic AI Agent with instructions that fit your project's theme (no tools yet)
#   - use Streamlit's chat elements: st.chat_message and st.chat_input
#   - remember the conversation (message_history, saved in st.session_state)
#   - use try/except so an error shows a message instead of crashing the page
#   - stay on theme, without using any API or external data
#
# Your Gemini API key goes in .streamlit/secrets.toml as GOOGLE_API_KEY.

import streamlit as st
from pydantic_ai import Agent
from pydantic_ai.models.google import GoogleModel
from pydantic_ai.providers.google import GoogleProvider

st.title("OrbitBot")

provider = GoogleProvider(api_key=st.secrets["GOOGLE_API_KEY"])
model = GoogleModel("gemini-3.5-flash", provider=provider)
agent = Agent(
    model,
    instructions="You are OrbitBot, a friendly guide to satellites, orbits and space careers "
                 "on a website about an internship at German Orbital Systems. Keep answers short. "
                 "You have no live data, so if asked for exact numbers, say you can't look that up. "
                 "If asked about something unrelated, steer back to space.",
)

# Streamlit reruns the file on every action, so the chat is saved in session_state
if "messages" not in st.session_state:
    st.session_state.messages = []
    st.session_state.history = []

for message in st.session_state.messages:
    with st.chat_message(message["role"]):
        st.write(message["content"])

prompt = st.chat_input("Ask about satellites...")

if prompt:
    with st.chat_message("user"):
        st.write(prompt)
    st.session_state.messages.append({"role": "user", "content": prompt})

    try:
        result = agent.run_sync(prompt, message_history=st.session_state.history)
        reply = result.output
        st.session_state.history = result.all_messages()
    except Exception:
        reply = "Sorry, something went wrong. Please try again."

    with st.chat_message("assistant"):
        st.write(reply)
    st.session_state.messages.append({"role": "assistant", "content": reply})
