from __future__ import annotations

import os
from datetime import datetime
from pathlib import Path

import pandas as pd
import streamlit as st
from dotenv import load_dotenv

from agent.core_agent import CSVAgent


load_dotenv()

BASE_DIR = Path(__file__).parent
RAW_DIR = BASE_DIR / "data" / "raw"
PROCESSED_DIR = BASE_DIR / "data" / "processed"


st.set_page_config(page_title="CSV Agent", page_icon="CSV", layout="wide")
st.title("CSV Agent")

st.sidebar.header("Cau hinh")
provider_options = ["gemini", "openai"]
default_provider = os.getenv("LLM_PROVIDER", "gemini").lower()
provider = st.sidebar.selectbox(
    "LLM provider",
    provider_options,
    index=provider_options.index(default_provider) if default_provider in provider_options else 0,
)
default_model = (
    os.getenv("GEMINI_MODEL", "gemini-2.5-flash")
    if provider == "gemini"
    else os.getenv("OPENAI_MODEL", "gpt-4.1-mini")
)
model = st.sidebar.text_input("Model", value=default_model)
max_retries = st.sidebar.number_input("So lan tu sua code", min_value=1, max_value=5, value=3)

uploaded_file = st.file_uploader("Tai file CSV", type=["csv"])
user_request = st.text_area(
    "Yeu cau lam sach du lieu",
    placeholder="VD: Dien gia tri thieu o cot Age bang gia tri trung binh va xoa cac dong trung lap.",
    height=120,
)

if uploaded_file is not None:
    preview_df = pd.read_csv(uploaded_file)
    uploaded_file.seek(0)
    st.subheader("Xem truoc du lieu")
    st.dataframe(preview_df.head(20), use_container_width=True)
    st.caption(f"{preview_df.shape[0]} dong, {preview_df.shape[1]} cot")

run_clicked = st.button("Chay Agent", type="primary", disabled=uploaded_file is None or not user_request.strip())

if run_clicked and uploaded_file is not None:
    RAW_DIR.mkdir(parents=True, exist_ok=True)
    PROCESSED_DIR.mkdir(parents=True, exist_ok=True)

    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    raw_path = RAW_DIR / f"{timestamp}_{uploaded_file.name}"
    output_path = PROCESSED_DIR / "cleaned_data.csv"
    raw_path.write_bytes(uploaded_file.getvalue())

    with st.spinner("Agent dang phan tich, sinh code Pandas va kiem tra ket qua..."):
        try:
            agent = CSVAgent(provider=provider, model=model, max_retries=int(max_retries))
            result = agent.run(raw_path, user_request, output_path)
        except Exception as exc:
            st.error(f"Khong the chay agent: {type(exc).__name__}: {exc}")
            st.stop()

    if result.success and result.output_path is not None:
        st.success(result.message)

        cleaned_df = pd.read_csv(result.output_path)
        left, right = st.columns(2)
        left.metric("Dong sau xu ly", cleaned_df.shape[0])
        right.metric("Cot sau xu ly", cleaned_df.shape[1])

        if result.plan:
            st.subheader("Ke hoach")
            for step in result.plan:
                st.write(f"- {step}")

        if result.explanation:
            st.subheader("Giai thich")
            st.write(result.explanation)

        st.subheader("Du lieu sau xu ly")
        st.dataframe(cleaned_df.head(50), use_container_width=True)

        with result.output_path.open("rb") as file:
            st.download_button(
                "Tai cleaned_data.csv",
                data=file,
                file_name="cleaned_data.csv",
                mime="text/csv",
            )
    else:
        st.error(result.message)

    with st.expander("Chi tiet quan sat va code chay"):
        st.markdown("### Quan sat du lieu")
        for observation in result.observations:
            st.code(observation)

        st.markdown("### Lich su thuc thi")
        for index, execution in enumerate(result.execution_history, start=1):
            st.markdown(f"**Attempt {index}: {'success' if execution.success else 'failed'}**")
            st.code(execution.code, language="python")
            if execution.stdout:
                st.text(execution.stdout)
            if execution.error:
                st.error(execution.error)

