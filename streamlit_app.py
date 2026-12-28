"""FusionForge AI - safe public Streamlit deployment. Python Interpreter intentionally excluded: no user code is run."""
import io
import os
import re
from collections import Counter

import pandas as pd
import requests
import streamlit as st

st.set_page_config(page_title="FusionForge AI", layout="wide")


def get_secret(name):
    try:
        return st.secrets.get(name)
    except Exception:
        return os.environ.get(name)


GROQ_KEY = get_secret("GROQ_API_KEY")


def ask_groq(messages):
    resp = requests.post(
        "https://api.groq.com/openai/v1/chat/completions",
        headers={"Authorization": "Bearer " + GROQ_KEY},
        json={"model": "openai/gpt-oss-120b", "messages": messages, "temperature": 0.4},
        timeout=60,
    )
    resp.raise_for_status()
    return resp.json()["choices"][0]["message"]["content"]


st.title("FusionForge AI")
st.caption("Agentic AI platform by Aditya Raj. Public safe build: Python Interpreter disabled online, local workspace only.")
if not GROQ_KEY:
    st.warning("LLM features await a GROQ_API_KEY in Streamlit secrets. CSV and document passage search work without it.")

tab_home, tab_chat, tab_docs, tab_csv = st.tabs(["Overview", "Chatbot", "Document Q&A", "CSV Visualisation"])

with tab_home:
    st.subheader("One workspace, five tools")
    cols = st.columns(3)
    cols[0].markdown("**Chatbot** - Groq-hosted LLM chat with history.")
    cols[1].markdown("**Document Q&A** - upload PDF/TXT, answers grounded in retrieved passages.")
    cols[2].markdown("**CSV Visualisation** - tables, summary stats and charts.")
    cols = st.columns(3)
    cols[0].markdown("**YouTube Summariser** - part of the local workspace.")
    cols[1].markdown("**Python Interpreter** - local-only by design; disabled in this public deployment.")
    cols[2].markdown("**Multi-agent research** - Planner/Researcher/Analyst/Writer in the local workspace.")
    st.markdown("Source: [github.com/AdityaRaj2434/FusionForgeAI](https://github.com/AdityaRaj2434/FusionForgeAI) - DOI: [10.5281/zenodo.21835830](https://doi.org/10.5281/zenodo.21835830)")

with tab_chat:
    if "messages" not in st.session_state:
        st.session_state.messages = []
    for msg in st.session_state.messages:
        with st.chat_message(msg["role"]):
            st.markdown(msg["content"])
    prompt = st.chat_input("Ask FusionForge anything...", disabled=not GROQ_KEY)
    if prompt:
        st.session_state.messages.append({"role": "user", "content": prompt})
        try:
            reply = ask_groq(st.session_state.messages[-12:])
        except Exception as exc:
            reply = "LLM request failed: " + str(exc)
        st.session_state.messages.append({"role": "assistant", "content": reply})
        st.rerun()

with tab_docs:
    upload = st.file_uploader("Upload a PDF or TXT document", type=["pdf", "txt"])
    if upload is not None:
        if upload.name.lower().endswith(".pdf"):
            from pypdf import PdfReader
            reader = PdfReader(io.BytesIO(upload.getvalue()))
            text = "\n".join((p.extract_text() or "") for p in reader.pages)
        else:
            text = upload.getvalue().decode("utf-8", errors="ignore")
        chunks = [text[i:i+1200] for i in range(0, len(text), 1000) if text[i:i+1200].strip()]
        st.success("Indexed " + str(len(chunks)) + " passage(s) from " + upload.name)
        question = st.text_input("Ask a question about this document")
        if question:
            terms = Counter(re.findall(r"[a-z0-9]+", question.lower()))
            top = sorted(chunks, key=lambda c: sum(c.lower().count(t) for t in terms), reverse=True)[:3]
            if GROQ_KEY and top:
                try:
                    st.markdown(ask_groq([
                        {"role": "system", "content": "Answer only from the provided passages."},
                        {"role": "user", "content": "Passages:\n" + "\n\n".join(top) + "\n\nQuestion: " + question},
                    ]))
                except Exception as exc:
                    st.error("LLM request failed: " + str(exc))
            for passage in top:
                with st.expander("Retrieved passage"):
                    st.write(passage)

with tab_csv:
    csv_file = st.file_uploader("Upload a CSV file", type=["csv"])
    if csv_file is not None:
        df = pd.read_csv(csv_file)
        st.dataframe(df.head(100), use_container_width=True)
        st.write("Rows: " + str(len(df)) + " - Columns: " + str(len(df.columns)))
        numeric = df.select_dtypes(include="number").columns.tolist()
        if numeric:
            st.dataframe(df[numeric].describe(), use_container_width=True)
            chosen = st.multiselect("Columns to chart", numeric, default=numeric[:2])
            if chosen:
                st.line_chart(df[chosen])
                st.bar_chart(df[chosen].head(50))
        else:
            st.info("No numeric columns found to chart.")

st.divider()
st.caption("Built by Aditya Raj - FusionForge AI safe public deployment - Python Interpreter disabled online.")

st.caption("Publication DOI: 10.1201/9781003675242-35")
