import streamlit as st
import os
import sys

# Path fix to ensure imports work
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), 'Source')))

from Source.engine import get_query_engine, format_response_with_citations
from Source.agent import initialize_agent_for_ui

st.set_page_config(page_title="Class IX Social Science Tutor", page_icon="📚", layout="centered")

@st.cache_resource
def load_system():
    api_key = os.environ.get("GROQ_API_KEY", "").strip()
    if not api_key:
        st.error("GROQ_API_KEY not found. Please set it in your .env file.")
        st.stop()
    try:
        query_engine, index = get_query_engine()
        return query_engine, api_key
    except Exception as e:
        st.error(f"Initialization error: {e}")
        st.stop()

@st.cache_resource
def get_agent(_query_engine, _api_key):
    """
    Cached agent initialization to preserve agent state across interactions.
    The agent maintains its own conversation history internally.
    """
    # Initialize with empty previous questions list
    # The past_questions_list will be updated via session state
    return initialize_agent_for_ui(_query_engine, _api_key, [])

query_engine, api_key = load_system()

# --- Agentic State Management ---
# We keep UI messages for display, but the Agent will now manage the "Logic" state.
if "messages" not in st.session_state:
    st.session_state.messages = [{"role": "assistant", "content": "Hello! I'm your AI Social Science Tutor. I can help you study or give you a quiz. What's on your mind?"}]
if "past_questions_list" not in st.session_state:
    st.session_state.past_questions_list = []

# --- Quiz State Management ---
# Streamlit app will manage quiz state since agent doesn't maintain state across interactions
if "quiz_active" not in st.session_state:
    st.session_state.quiz_active = False
if "quiz_topic" not in st.session_state:
    st.session_state.quiz_topic = ""
if "quiz_question_number" not in st.session_state:
    st.session_state.quiz_question_number = 0
if "quiz_total_questions" not in st.session_state:
    st.session_state.quiz_total_questions = 5  # Default
if "quiz_score" not in st.session_state:
    st.session_state.quiz_score = 0
if "quiz_current_question" not in st.session_state:
    st.session_state.quiz_current_question = ""
if "quiz_waiting_for_answer" not in st.session_state:
    st.session_state.quiz_waiting_for_answer = False

# --- Initialize the Agent (Cached) ---
agent = get_agent(query_engine, api_key)

# --- UI Header ---
st.title("📚 Agentic Social Science Tutor")

with st.sidebar:
    st.header("⚙️ Agent Controls")
    st.info("This agent autonomously manages your learning journey, including quizzes and scores.")
    if st.button("Reset Session"):
        for key in list(st.session_state.keys()):
            del st.session_state[key]
        st.rerun()

# --- Response Formatting ---
# Using format_response_with_citations directly from engine.py
# It already handles negative phrase detection and citation formatting

# --- Main Chat Interface ---
for message in st.session_state.messages:
    with st.chat_message(message["role"]):
        st.markdown(message["content"])

if prompt := st.chat_input("Start a quiz or ask a question..."):
    st.session_state.messages.append({"role": "user", "content": prompt})
    with st.chat_message("user"):
        st.markdown(prompt)

    with st.chat_message("assistant"):
        with st.spinner("Agent Reasoning..."):
            try:
                # --- AGENTIC ORCHESTRATION ---
                # We no longer check 'if quiz' or 'if is_ans' in Python.
                # We let the Agent decide its own course of action.
                
                # Execute Agentic Reasoning - No addendum needed as agent has unified prompt
                response = agent.chat(prompt)
                
                # Extract the actual response text from AgentChatResponse object
                # The AgentChatResponse object has a .response attribute with the final answer
                if hasattr(response, 'response'):
                    response_text = response.response
                else:
                    response_text = str(response)
                
                # For agent responses, we use the response text directly
                # format_response_with_citations is for RAG query responses, not agent responses
                processed_response = response_text
                
                # Store any generated questions to session state (for the agent's memory in Source/agent.py)
                # Update pattern matching to include spaces after options and handle different formats
                question_patterns = ["A) ", "A. ", "B) ", "B. ", "C) ", "C. ", "D) ", "D. ", "QUESTION:", "OPTIONS:"]
                if any(pattern in processed_response for pattern in question_patterns):
                    st.session_state.past_questions_list.append(processed_response[:100])

                st.markdown(processed_response)
                st.session_state.messages.append({"role": "assistant", "content": processed_response})
                
            except Exception as e:
                if "tool_use_failed" in str(e):
                    st.error("The agent encountered a tool conflict. I've reset the thought process, please try again.")
                else:
                    st.error(f"Error: {e}")
