"""StockHawk - Streamlit version.

Run locally:  streamlit run app.py
Not financial advice.
"""

import matplotlib.pyplot as plt
import streamlit as st

import predictor
from chatbot import StockHawkBot

st.set_page_config(page_title="StockHawk", page_icon="🦅", layout="wide")
st.title("🦅 StockHawk")
st.caption("A simple trend forecast for learning. Not financial advice.")

if "bot" not in st.session_state:
    st.session_state.bot = StockHawkBot()
    st.session_state.messages = []
    st.session_state.result = None
bot = st.session_state.bot


@st.cache_data(ttl=600, show_spinner=False)
def run_analysis(ticker, period, horizon):
    return predictor.analyze(ticker, period, horizon)


# ---------- Sidebar ----------
with st.sidebar:
    st.header("Settings")
    ticker = st.text_input("Ticker", value="AAPL")
    period = st.selectbox("History", ["3mo", "6mo", "1y", "2y", "5y"], index=2)
    horizon = st.slider("Forecast days", 1, 30, 5)
    go = st.button("Analyze", type="primary", use_container_width=True)
    st.caption(f"Chatbot mode: {bot.mode}")

if go:
    try:
        with st.spinner("Loading data..."):
            st.session_state.result = run_analysis(ticker, period, horizon)
        bot.set_context(predictor.summary_text(st.session_state.result))
    except Exception as e:
        st.session_state.result = None
        st.error(str(e))

# ---------- Results ----------
r = st.session_state.result
if r:
    c1, c2, c3 = st.columns(3)
    c1.metric(r["ticker"] + " last close", f"${r['last_price']:.2f}")
    c2.metric("Outlook", r["outlook"])
    c3.metric("RSI (14)", f"{r['rsi']:.1f}" if r["rsi"] is not None else "n/a")

    df = r["history"]
    fig, ax = plt.subplots(figsize=(9, 4))
    ax.plot(df.index, df["Close"], label="Close")
    ax.plot(df.index, r["sma20"], label="SMA20", alpha=0.7)
    ax.plot(df.index, r["sma50"], label="SMA50", alpha=0.7)
    fx = [df.index[-1]] + r["forecast_dates"]
    fy = [r["last_price"]] + r["forecast_prices"]
    ax.plot(fx, fy, "--", marker="o", label="Forecast")
    ax.legend()
    ax.grid(alpha=0.3)
    fig.autofmt_xdate()
    st.pyplot(fig)

    with st.expander("Full analysis"):
        st.text(predictor.summary_text(r))
else:
    st.info("Pick a ticker in the sidebar and click Analyze.")

# ---------- Chat ----------
st.divider()
st.subheader("Ask StockHawk")

for m in st.session_state.messages:
    with st.chat_message(m["role"]):
        st.markdown(m["content"])

prompt = st.chat_input("Ask about RSI, moving averages, or the forecast...")
if prompt:
    st.session_state.messages.append({"role": "user", "content": prompt})
    with st.chat_message("user"):
        st.markdown(prompt)
    with st.chat_message("assistant"):
        with st.spinner("Thinking..."):
            reply = bot.ask(prompt)
        st.markdown(reply)
    st.session_state.messages.append({"role": "assistant", "content": reply})
