import streamlit as st
import yfinance as yf
import pandas as pd
import plotly.graph_objects as go

st.set_page_config(page_title="AI Stock Decision Dashboard", layout="wide")

# ================= DATA =================
def get_data(ticker):
    df = yf.download(ticker, period="1y", progress=False)

    if isinstance(df.columns, pd.MultiIndex):
        df.columns = df.columns.get_level_values(0)

    return df

# ================= INDICATORS =================
def calculate_indicators(df):

    # Moving Average
    df['MA20'] = df['Close'].rolling(20).mean()
    df['MA50'] = df['Close'].rolling(50).mean()
    df['MA200'] = df['Close'].rolling(200).mean()

    # RSI
    delta = df['Close'].diff()
    gain = delta.clip(lower=0)
    loss = -delta.clip(upper=0)
    rs = gain.rolling(14).mean() / loss.rolling(14).mean()
    df['RSI'] = 100 - (100 / (1 + rs))

    # MACD
    exp1 = df['Close'].ewm(span=12, adjust=False).mean()
    exp2 = df['Close'].ewm(span=26, adjust=False).mean()
    df['MACD'] = exp1 - exp2
    df['Signal'] = df['MACD'].ewm(span=9, adjust=False).mean()

    # Volume
    df['Volume_MA20'] = df['Volume'].rolling(20).mean()

    # Support Resistance
    df['Support'] = df['Low'].rolling(20).min()
    df['Resistance'] = df['High'].rolling(20).max()

    return df.dropna()

# ================= BANDAR DETECTION =================
def detect_flow(price, ma20, volume, vol_avg):

    if volume > vol_avg and price > ma20:
        return "🟢 ACCUMULATION"
    elif volume > vol_avg and price < ma20:
        return "🔴 DISTRIBUTION"
    else:
        return "⚖️ NEUTRAL"

# ================= UI =================
st.title("🧠 AI Stock Decision Dashboard")

ticker = st.text_input("Masukkan Kode Saham (contoh: BBCA.JK)", "BBCA.JK")

df = get_data(ticker)

if not df.empty:

    df = calculate_indicators(df)
    last = df.iloc[-1]

    price = last['Close']
    ma20 = last['MA20']
    ma50 = last['MA50']
    ma200 = last['MA200']
    rsi = last['RSI']
    macd = last['MACD']
    signal = last['Signal']
    volume = last['Volume']
    vol_avg = last['Volume_MA20']
    support = last['Support']
    resistance = last['Resistance']

    # ================= TREND =================
    trend_score = 0
    if price > ma20: trend_score += 1
    if price > ma50: trend_score += 2
    if price > ma200: trend_score += 3

    if trend_score >= 5:
        trend_label = "UPTREND 🔥"
    elif trend_score >= 3:
        trend_label = "SIDEWAYS ⚖️"
    else:
        trend_label = "DOWNTREND 🔻"

    # ================= MOMENTUM =================
    momentum = 0

    if 50 < rsi < 70:
        momentum += 2
    elif rsi < 50:
        momentum -= 1

    if macd > signal:
        momentum += 2

    # ================= ENTRY ZONE =================
    if price <= support * 1.03:
        entry_zone = "🟢 NEAR SUPPORT (LOW RISK)"
    elif price >= resistance * 0.97:
        entry_zone = "⚠️ NEAR BREAKOUT"
    else:
        entry_zone = "⚖️ MID RANGE"

    # ================= FLOW =================
    flow = detect_flow(price, ma20, volume, vol_avg)

    # ================= RISK REWARD =================
    risk = price - support
    reward = resistance - price
    rr = reward / risk if risk != 0 else 0

    # ================= FINAL DECISION =================
    if trend_score >= 5 and momentum > 0 and "ACCUMULATION" in flow:
        final = "🔥 STRONG BUY"

    elif trend_score >= 4 and "SUPPORT" in entry_zone:
        final = "🟢 BUY ON WEAKNESS"

    elif trend_score >= 4 and "BREAKOUT" in entry_zone:
        final = "⚠️ WAIT BREAKOUT"

    elif trend_score < 3 and "DISTRIBUTION" in flow:
        final = "🔴 AVOID"

    else:
        final = "⚖️ HOLD / WAIT"

    # ================= UI OUTPUT =================

    col1, col2, col3, col4 = st.columns(4)
    col1.metric("Price", f"{price:,.0f}")
    col2.metric("RSI", f"{rsi:.2f}")
    col3.metric("Volume", f"{volume:,.0f}")
    col4.metric("RR Ratio", f"{rr:.2f}")

    st.markdown("---")

    st.subheader("🧠 FINAL DECISION")
    if "STRONG BUY" in final:
        st.success(final)
    elif "BUY" in final:
        st.success(final)
    elif "WAIT" in final:
        st.warning(final)
    elif "AVOID" in final:
        st.error(final)
    else:
        st.info(final)

    st.markdown("---")

    colA, colB = st.columns(2)

    with colA:
        st.subheader("📊 ANALYSIS")
        st.write(f"Trend: {trend_label}")
        st.write(f"Trend Score: {trend_score}")
        st.write(f"Momentum Score: {momentum}")
        st.write(f"Flow: {flow}")

    with colB:
        st.subheader("🎯 ENTRY PLAN")
        st.write(f"Entry Zone: {entry_zone}")
        st.write(f"Support: {support:,.0f}")
        st.write(f"Resistance: {resistance:,.0f}")
        st.write(f"Risk Reward: {rr:.2f}")

    st.markdown("---")

    # ================= CHART =================
    st.subheader("📉 Candlestick Chart")

    fig = go.Figure()

    fig.add_trace(go.Candlestick(
        x=df.index,
        open=df['Open'],
        high=df['High'],
        low=df['Low'],
        close=df['Close'],
        name='Price'
    ))

    fig.add_trace(go.Scatter(x=df.index, y=df['MA20'], name='MA20'))
    fig.add_trace(go.Scatter(x=df.index, y=df['MA50'], name='MA50'))
    fig.add_trace(go.Scatter(x=df.index, y=df['MA200'], name='MA200'))

    fig.add_hline(y=support, line_dash="dash", annotation_text="Support")
    fig.add_hline(y=resistance, line_dash="dash", annotation_text="Resistance")

    st.plotly_chart(fig, use_container_width=True)

    # ================= INDICATORS =================
    st.subheader("📊 RSI")
    st.line_chart(df['RSI'])

    st.subheader("⚡ MACD")
    st.line_chart(df[['MACD', 'Signal']])

else:
    st.warning("Data tidak tersedia")
