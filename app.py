import streamlit as st

from retail_lakehouse.agent.config import GEMINI_MODEL, LLM_PROVIDER, OLLAMA_MODEL
from retail_lakehouse.agent.graph import ask_agent

st.set_page_config(
    page_title="Retail Lakehouse AI Agent",
    page_icon="🛒",
    layout="wide",
)

st.title("Retail Lakehouse AI Agent")
st.caption("Ask SQL questions on Gold tables or ETL questions on pipeline design.")

with st.sidebar:
    st.header("Agent Info")
    active_model = OLLAMA_MODEL if LLM_PROVIDER == "ollama" else GEMINI_MODEL
    st.write(f"Provider: `{LLM_PROVIDER}`")
    st.write(f"Model: `{active_model}`")
    st.write("Router: keyword based")
    st.write("Agents: SQL Analyst, ETL Analyst")

    st.header("Example Questions")

    examples = [
        "Which store has highest revenue?",
        "Which product category has highest revenue?",
        "How many total orders and total revenue do we have?",
        "Which Airflow task builds Gold fact table?",
        "Explain data flow from source to Gold in simple steps",
    ]

    for example in examples:
        if st.button(example):
            st.session_state["example_question"] = example

if "messages" not in st.session_state:
    st.session_state["messages"] = []

for message in st.session_state["messages"]:
    with st.chat_message(message["role"]):
        st.markdown(message["content"])

question = st.chat_input("Ask SQL or ETL question")

if not question and "example_question" in st.session_state:
    question = st.session_state.pop("example_question")

if question:
    st.session_state["messages"].append(
        {
            "role": "user",
            "content": question,
        }
    )

    with st.chat_message("user"):
        st.markdown(question)

    with st.chat_message("assistant"):
        with st.spinner("Agent is thinking..."):
            try:
                result = ask_agent(question)
                answer = f"**Route:** `{result['route']}`\n\n{result['answer']}"
            except Exception as error:
                answer = f"Agent error: {error}"

        st.markdown(answer)

    st.session_state["messages"].append(
        {
            "role": "assistant",
            "content": answer,
        }
    )
