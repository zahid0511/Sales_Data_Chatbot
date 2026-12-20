import os
import requests
import pandas as pd
import streamlit as st

API_URL = os.getenv("BACKEND_URL", "http://backend:8000")

st.set_page_config(page_title="AI Sales Analyzer", page_icon="📊", layout="wide")
st.title("📊 AI Sales Data Analyzer")

api_key = st.sidebar.text_input("Enter Gemini API Key", type="password")

# 1. Load Preview from FastAPI
st.subheader("📁 Sales Dataset Preview")
try:
    res = requests.get(f"{API_URL}/data/preview", timeout=10)
    res.raise_for_status()
    st.dataframe(pd.DataFrame(res.json()["rows"]), use_container_width=True)
except Exception as e:
    st.error(f"Could not connect to backend: {e}")

# 2. Deterministic KPIs (Fast, Free, 100% Accurate)
st.subheader("⚡ Instant KPIs (DuckDB)")
kpis = [
    "Total Revenue",
    "Average Order Value",
    "Highest Revenue Product",
    "City-wise Revenue",
    "Best Salesperson"
]
selected_kpi = st.selectbox("Select a KPI", kpis)

if st.button("🔍 Calculate KPI"):
    res = requests.post(f"{API_URL}/analyze/kpi", json={"kpi_name": selected_kpi}, timeout=15)
    if res.ok:
        data = res.json()
        st.dataframe(pd.DataFrame(data["result"]), use_container_width=True)
        with st.expander("🔍 View Executed SQL"):
            st.code(data["executed_sql"], language="sql")
    else:
        st.error(res.json().get("detail", "KPI calculation failed."))

# 3. Custom AI Query (Governed Self-Correcting Agent)
st.subheader("💬 Ask Your Own Question")
custom_question = st.text_input("Example: Which city sold the most laptops?")

if st.button("🚀 Ask AI"):
    if not api_key:
        st.warning("Enter your Gemini API key in the sidebar first.")
    elif not custom_question:
        st.warning("Please enter a question.")
    else:
        with st.spinner("Agent is generating and verifying SQL..."):
            res = requests.post(
                f"{API_URL}/analyze/ai",
                json={"question": custom_question, "api_key": api_key},
                timeout=60
            )
            if res.ok:
                payload = res.json()
                st.success(f"Verified in {payload['attempts_used']} attempt(s)!")
                st.write(payload["answer"])

                if payload["data"]:
                    st.dataframe(pd.DataFrame(payload["data"]), use_container_width=True)

                with st.expander("🔍 View Verified SQL & Agent Execution Trace"):
                    st.markdown("**Final Executed SQL:**")
                    st.code(payload["final_sql"], language="sql")
                    st.markdown("**Execution Trace:**")
                    st.json(payload["execution_trace"])
            else:
                st.error(res.json().get("detail", "AI query failed."))