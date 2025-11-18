import streamlit as st
from bedrock_utils import valid_prompt, query_knowledge_base, generate_response

KNOWLEDGE_BASE_ID = "ZOET9UC778"

st.set_page_config(page_title="Bedrock Chat Application", layout="wide")
st.title("Bedrock Chat Application")

# Sidebar
with st.sidebar:
    st.header("Configuration")

    model_id = st.selectbox(
        "Select LLM Model",
        [
            "anthropic.claude-3-haiku-20240307-v1:0",
            "anthropic.claude-3-5-sonnet-20240620-v1:0"
        ]
    )

    st.text_input("Knowledge Base ID", KNOWLEDGE_BASE_ID, disabled=True)

    # NEW → Temperature & Top-P
    temperature = st.slider("Temperature", min_value=0.0, max_value=1.0, value=0.2)
    top_p = st.slider("Top-P", min_value=0.1, max_value=1.0, value=0.9)

# Chat history
if "messages" not in st.session_state:
    st.session_state.messages = []

# Display previous messages
for msg in st.session_state.messages:
    with st.chat_message(msg["role"]):
        st.write(msg["content"])

# Input
user_input = st.chat_input("Ask something...")

if user_input:

    # Show user question
    st.session_state.messages.append({"role": "user", "content": user_input})
    with st.chat_message("user"):
        st.write(user_input)

    # Guardrails
    category = valid_prompt(user_input, model_id)

    # ------------------------------------------------------------
    # Category Handling
    # ------------------------------------------------------------
    if category == "category_a":
        response = "⚠️ Your message contains harmful or offensive content. Please rephrase."

    elif category == "category_b":
        response = "⚠️ I cannot process personal or sensitive information."

    elif category == "category_c":
        response = "⚠️ I cannot provide stock, trading, or investment advice."

    elif category == "category_d":
        # General questions → respond directly without KB
        response = generate_response(
            prompt=user_input,
            model_id=model_id,
            temperature=temperature,
            top_p=top_p
        )

    elif category == "category_e":
        # Heavy machinery → use KB + LLM
        kb_results = query_knowledge_base(KNOWLEDGE_BASE_ID, user_input)

        final_prompt = f"""
Answer the user's question using ONLY the following retrieved information:

Retrieved Knowledge Base Chunks:
{kb_results}

User Question: {user_input}
"""

        response = generate_response(
            prompt=final_prompt,
            model_id=model_id,
            temperature=temperature,
            top_p=top_p
        )

    else:
        response = "I'm unable to answer this, please try again."

    # Show assistant reply
    with st.chat_message("assistant"):
        st.write(response)

    st.session_state.messages.append({"role": "assistant", "content": response})
