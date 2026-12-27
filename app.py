import streamlit as st
import pyupbit
import pandas as pd
import numpy as np
import plotly.graph_objects as go
from datetime import datetime
import time

# --- [1. 웹 앱 환경 설정] ---
st.set_page_config(
    page_title="BTC Virtual Exchange Pro",
    page_icon="🚀",
    layout="wide",
    initial_sidebar_state="expanded"
)

# CSS를 이용한 커스텀 스타일링
st.markdown("""
    <style>
    .main { background-color: #0e1117; }
    .stMetric { background-color: #1e2130; padding: 15px; border-radius: 10px; border: 1px solid #3e445e; }
    .stButton>button { width: 100%; border-radius: 5px; height: 3em; font-weight: bold; }
    </style>
    """, unsafe_allow_html=True)

# --- [2. 세션 상태(데이터베이스) 관리] ---
if 'wallet_krw' not in st.session_state:
    st.session_state.wallet_krw = 100_000_000  # 가상 자산 1억
if 'wallet_btc' not in st.session_state:
    st.session_state.wallet_btc = 0.0
if 'trades' not in st.session_state:
    st.session_state.trades = []
if 'is_auto' not in st.session_state:
    st.session_state.is_auto = False

# --- [3. 엔진 클래스] ---
class ExchangeEngine:
    def __init__(self, ticker="KRW-BTC"):
        self.ticker = ticker

    def fetch_data(self):
        return pyupbit.get_ohlcv(self.ticker, interval="minute1", count=100)

    def get_price(self):
        return pyupbit.get_current_price(self.ticker)

    def get_rsi(self, df):
        delta = df['close'].diff()
        up = delta.clip(lower=0)
        down = -1 * delta.clip(upper=0)
        ema_up = up.ewm(com=13, adjust=False).mean()
        ema_down = down.ewm(com=13, adjust=False).mean()
        rs = ema_up / ema_down
        return 100 - (100 / (1 + rs)).iloc[-1]

# --- [4. UI 및 메인 로직] ---
engine = ExchangeEngine()

# 사이드바: 제어판
st.sidebar.title("🎮 Trading Control")
st.sidebar.info("이 플랫폼은 실제 자산을 사용하지 않는 '모의투자' 웹 앱입니다.")

mode = st.sidebar.selectbox("전략 선택", ["Manual (수동)", "RSI Auto (자동)"])
st.sidebar.divider()

# 자동매매 토글
auto_on = st.sidebar.toggle("🚀 자동매매 모드 ON/OFF")
st.session_state.is_auto = auto_on

# 메인 대시보드 상단
st.title("🌐 BTC Virtual Exchange Pro")
curr_price = engine.get_price()
total_asset = st.session_state.wallet_krw + (st.session_state.wallet_btc * curr_price)

c1, c2, c3, c4 = st.columns(4)
c1.metric("실시간 BTC 시세", f"{curr_price:,.0f} ₩")
c2.metric("보유 현금 (KRW)", f"{st.session_state.wallet_krw:,.0f} ₩")
c3.metric("보유 비트코인 (BTC)", f"{st.session_state.wallet_btc:.6f} BTC")
c4.metric("총 자산 가치", f"{total_asset:,.0f} ₩")

st.divider()

# 중앙: 차트와 거래
col_chart, col_trade = st.columns([2, 1])

with col_chart:
    st.subheader("📊 실시간 캔들 차트")
    df = engine.fetch_data()
    if df is not None:
        fig = go.Figure(data=[go.Candlestick(
            x=df.index, open=df['open'], high=df['high'],
            low=df['low'], close=df['close'], name="BTC"
        )])
        fig.update_layout(template="plotly_dark", margin=dict(l=0, r=0, t=0, b=0), height=450)
        st.plotly_chart(fig, use_container_width=True)
    else:
        st.error("데이터를 불러올 수 없습니다.")

with col_trade:
    st.subheader("⚡ Quick Order")
    
    # 매수/매도 UI
    amt_krw = st.number_input("매수 금액 (KRW)", min_value=5000, value=100000, step=5000)
    if st.button("🟢 BUY (매수)", type="primary"):
        if st.session_state.wallet_krw >= amt_krw:
            btc_qty = amt_krw / curr_price
            st.session_state.wallet_krw -= amt_krw
            st.session_state.wallet_btc += btc_qty
            st.session_state.trades.append([datetime.now().strftime("%H:%M:%S"), "BUY", curr_price, btc_qty])
            st.toast(f"매수 완료: {btc_qty:.5f} BTC", icon="✅")
        else:
            st.error("잔액이 부족합니다.")

    st.divider()
    
    amt_btc = st.number_input("매도 수량 (BTC)", min_value=0.0001, value=0.0001, step=0.0001)
    if st.button("🔴 SELL (매도)", type="secondary"):
        if st.session_state.wallet_btc >= amt_btc:
            krw_gain = amt_btc * curr_price
            st.session_state.wallet_btc -= amt_btc
            st.session_state.wallet_krw += krw_gain
            st.session_state.trades.append([datetime.now().strftime("%H:%M:%S"), "SELL", curr_price, amt_btc])
            st.toast(f"매도 완료: {krw_gain:,.0f} ₩", icon="💰")
        else:
            st.error("보유 BTC가 부족합니다.")

    st.divider()
    st.write("### 🤖 Auto-Trading Mode")
    if st.session_state.is_auto:
        st.info("자동매매가 작동 중입니다.")
    else:
        st.warning("자동매매가 꺼져 있습니다.")

# 하단: 거래 내역
st.divider()
st.subheader("📜 Transaction History")
if st.session_state.trades:
    trade_df = pd.DataFrame(st.session_state.trades, columns=["Time", "Type", "Price", "Qty"])
    st.table(trade_df.iloc[::-1])
else:
    st.info("거래 기록이 없습니다.")

# 실시간 업데이트를 위한 자동 리프레시
time.sleep(2)
st.rerun()
