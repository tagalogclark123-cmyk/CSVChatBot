import streamlit as st
import pandas as pd
import os
import io
import time

from utils import query_agent

# --- Page Configuration ---
st.set_page_config(
    page_title="CSV Chatbot",
    page_icon="📊",
    layout="wide"
)

# --- State Management ---
if "chats" not in st.session_state:
    st.session_state.chats = {}
if "active_chat_id" not in st.session_state:
    st.session_state.active_chat_id = None
if "csv_files" not in st.session_state:
    st.session_state.csv_files = {}

# --- Helper Functions ---
def start_new_chat():
    chat_id = f"chat_{int(time.time())}"
    st.session_state.active_chat_id = chat_id
    st.session_state.chats[chat_id] = {
        "title": "New Chat",
        "messages": [{"role": "assistant", "content": "Hello! Upload a CSV file and I'll help you analyze it. 🤔"}]
    }
    st.session_state.csv_files[chat_id] = None
    st.rerun()

def delete_chat(chat_id_to_delete):
    del st.session_state.chats[chat_id_to_delete]
    if chat_id_to_delete in st.session_state.csv_files:
        del st.session_state.csv_files[chat_id_to_delete]
    if st.session_state.active_chat_id == chat_id_to_delete:
        st.session_state.active_chat_id = None

# --- Sidebar ---
with st.sidebar:
    st.header("⚙️ Configuration")
    if st.button("➕ New Chat", use_container_width=True):
        start_new_chat()
    st.markdown("---")
    if st.session_state.chats:
        st.subheader("Your Chats")
        chat_ids = sorted(st.session_state.chats.keys(), reverse=True)
        for chat_id in chat_ids:
            col1, col2 = st.columns([4, 1])
            with col1:
                chat_title = st.session_state.chats[chat_id]["title"]
                if st.button(chat_title, key=f"switch_{chat_id}", use_container_width=True):
                    st.session_state.active_chat_id = chat_id
                    st.rerun()
            with col2:
                st.button("🗑️", key=f"delete_{chat_id}", on_click=delete_chat, args=(chat_id,), use_container_width=True)
    st.markdown("---")
    st.subheader("Model Settings")
    temperature = st.slider(
        "🌡️ Temperature", min_value=0.0, max_value=1.0, value=0.2, step=0.1,
        help="Controls randomness. Lower values are more deterministic."
    )

# --- Main Chat Interface ---
st.title("Sheet Happens 😅: Your CSV Chatbot")

if st.session_state.active_chat_id:
    active_chat_id = st.session_state.active_chat_id
    active_chat = st.session_state.chats[active_chat_id]

    # --- MODIFIED: Create a static container for the header elements ---
    header_container = st.container()
    with header_container:
        # File uploader and processing logic
        csv_file = st.file_uploader(
            "📂 Upload your CSV file", type="csv", key=f"uploader_{active_chat_id}"
        )
        if csv_file:
            current_file_info = st.session_state.csv_files.get(active_chat_id)
            if current_file_info is None or current_file_info['name'] != csv_file.name:
                st.session_state.csv_files[active_chat_id] = {'name': csv_file.name, 'content': csv_file.getvalue()}
                active_chat["title"] = f"Chat with {csv_file.name}"
                active_chat["messages"] = [{"role": "assistant", "content": f"✅ Great! **{csv_file.name}** is loaded. What would you like to know?"}]
                st.rerun()

        # "View CSV Head" expander, now fixed at the top
        if st.session_state.csv_files.get(active_chat_id):
            with st.expander("🧐 View CSV Head", expanded=False): # Set expanded=False by default
                csv_content = st.session_state.csv_files[active_chat_id]['content']
                df = pd.read_csv(io.BytesIO(csv_content), on_bad_lines='skip')
                st.dataframe(df.head())
        
        st.markdown("<hr>", unsafe_allow_html=True) # Visual separator

    # --- MODIFIED: Create a dynamic container for chat messages ---
    chat_container = st.container()
    with chat_container:
        for message in active_chat["messages"]:
            with st.chat_message(message["role"]):
                st.markdown(message["content"])

    # Chat input logic remains at the bottom
    if prompt := st.chat_input("Ask your question here..."):
        if not st.session_state.csv_files.get(active_chat_id):
            st.warning("Please upload a CSV file for this chat first.", icon="⚠️")
            st.stop()
        
        try:
            api_key = st.secrets.get("GOOGLE_API_KEY") or os.getenv("GOOGLE_API_KEY")
        except (FileNotFoundError, AttributeError):
            api_key = os.getenv("GOOGLE_API_KEY")

        if not api_key:
            st.warning("Google API Key not found. Please set it as a secret or in your .env file.", icon="🔑")
            st.stop()
        
        # Add messages and get response
        active_chat["messages"].append({"role": "user", "content": prompt})
        
        with st.chat_message("user"):
             st.markdown(prompt)

        with st.chat_message("assistant"):
            with st.spinner("🧠 Thinking..."):
                file_content = st.session_state.csv_files[active_chat_id]['content']
                file_like_object = io.BytesIO(file_content)
                file_like_object.name = st.session_state.csv_files[active_chat_id]['name']

                response = query_agent(
                    csv_file=file_like_object, query=prompt,
                    api_key=api_key, temperature=temperature
                )
                st.markdown(response)
        
        active_chat["messages"].append({"role": "assistant", "content": response})
        st.rerun() # Rerun to display the new messages in the container

else:
    st.markdown("Click the **'➕ New Chat'** button in the sidebar to start a conversation.")