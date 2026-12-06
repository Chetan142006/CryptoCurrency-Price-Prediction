from __future__ import annotations

import json
from pathlib import Path

import pandas as pd

try:
    import streamlit as st
except ImportError as exc:  # pragma: no cover
    raise RuntimeError("Install streamlit to run the dashboard.") from exc

st.set_page_config(page_title="Crypto Forecasting", layout="wide")
st.title("Cryptocurrency Forecasting Dashboard")

result_path = Path(st.sidebar.text_input("Experiment report", "results/real_binance_experiment.json"))
if result_path.is_file():
    report = json.loads(result_path.read_text(encoding="utf-8"))
    st.json(report.get("summary", report))
else:
    st.info("Run an experiment first, then select its JSON report.")

csv_path = Path(st.sidebar.text_input("Market data CSV", "results/binance_ohlcv.csv"))
if csv_path.is_file():
    frame = pd.read_csv(csv_path)
    if {"open_time", "close", "symbol"} <= set(frame.columns):
        symbol = st.selectbox("Symbol", sorted(frame["symbol"].unique()))
        selected = frame[frame["symbol"] == symbol].copy()
        selected["open_time"] = pd.to_datetime(selected["open_time"])
        st.line_chart(selected.set_index("open_time")["close"])
