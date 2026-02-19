#!/usr/bin/env python3
from __future__ import annotations

from dataclasses import dataclass

import pandas as pd
import streamlit as st
import yfinance as yf

ASSETS = {
    "BTC-USD": "Bitcoin",
    "ETH-USD": "Ethereum",
    "VFV.TO": "Vanguard S&P 500 (CAD)",
    "VDY.TO": "Vanguard High Dividend (CAD)",
    "QQQ": "Invesco QQQ",
    "MSFT": "Microsoft",
    "NVDA": "NVIDIA",
}


@dataclass
class AssetSnapshot:
    ticker: str
    name: str
    last_price: float
    daily_change_pct: float


def fetch_price_history(tickers: list[str], period: str, interval: str) -> pd.DataFrame:
    data = yf.download(
        tickers=tickers,
        period=period,
        interval=interval,
        group_by="ticker",
        auto_adjust=True,
        progress=False,
        threads=True,
    )
    if isinstance(data.columns, pd.MultiIndex):
        return data
    return pd.concat({tickers[0]: data}, axis=1)


def compute_snapshot(data: pd.DataFrame, ticker: str, name: str) -> AssetSnapshot:
    closes = data[ticker]["Close"].dropna()
    last_price = float(closes.iloc[-1])
    if len(closes) > 1:
        prev_price = float(closes.iloc[-2])
        daily_change_pct = (last_price - prev_price) / prev_price * 100
    else:
        daily_change_pct = 0.0
    return AssetSnapshot(ticker=ticker, name=name, last_price=last_price, daily_change_pct=daily_change_pct)


def summarize_sentiment(snapshots: list[AssetSnapshot]) -> str:
    gains = [snap.daily_change_pct for snap in snapshots]
    positive = sum(change > 0 for change in gains)
    negative = sum(change < 0 for change in gains)
    if positive > negative:
        tone = "Bullish"
    elif negative > positive:
        tone = "Bearish"
    else:
        tone = "Mixed"
    avg_change = sum(gains) / len(gains)
    return f"{tone} (avg daily move {avg_change:.2f}%)"


def pick_assets_to_watch(snapshots: list[AssetSnapshot], top_n: int) -> list[AssetSnapshot]:
    return sorted(snapshots, key=lambda snap: abs(snap.daily_change_pct), reverse=True)[:top_n]


def render_overview(snapshots: list[AssetSnapshot]) -> None:
    st.subheader("Asset Performance")
    for snapshot in snapshots:
        delta = f"{snapshot.daily_change_pct:+.2f}%"
        st.metric(
            label=f"{snapshot.name} ({snapshot.ticker})",
            value=f"${snapshot.last_price:,.2f}",
            delta=delta,
        )


def render_charts(data: pd.DataFrame) -> None:
    st.subheader("Simple Price Charts")
    for ticker, name in ASSETS.items():
        closes = data[ticker]["Close"].dropna()
        st.line_chart(closes, height=220)
        st.caption(f"{name} ({ticker})")


def main() -> None:
    st.set_page_config(page_title="Daily Market Dashboard", layout="wide")
    st.title("📈 Personal Daily Market Dashboard")
    st.write("Tracks BTC, ETH, VFV, VDY, QQQ, MSFT, and NVDA.")

    with st.sidebar:
        st.header("Settings")
        period = st.selectbox("History period", ["5d", "1mo", "3mo", "6mo", "1y"], index=1)
        interval = st.selectbox("Interval", ["1d", "1h"], index=0)
        watch_count = st.slider("Assets to watch", min_value=2, max_value=5, value=3)

    tickers = list(ASSETS.keys())
    data = fetch_price_history(tickers, period=period, interval=interval)
    snapshots = [compute_snapshot(data, ticker, ASSETS[ticker]) for ticker in tickers]
    watchlist = pick_assets_to_watch(snapshots, watch_count)

    st.subheader("Daily Market Sentiment")
    st.info(summarize_sentiment(snapshots))

    col1, col2 = st.columns([2, 1])
    with col1:
        render_overview(snapshots)
    with col2:
        st.subheader("Assets to Watch")
        for snap in watchlist:
            st.write(f"• **{snap.name}** ({snap.ticker}) — {snap.daily_change_pct:+.2f}%")

    render_charts(data)


if __name__ == "__main__":
    main()
