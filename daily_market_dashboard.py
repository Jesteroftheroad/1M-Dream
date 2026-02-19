#!/usr/bin/env python3
from __future__ import annotations

import argparse
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path

import matplotlib.pyplot as plt
import pandas as pd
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


def render_chart(data: pd.DataFrame, ticker: str, name: str, output_dir: Path) -> Path:
    closes = data[ticker]["Close"].dropna()
    fig, ax = plt.subplots(figsize=(8, 3))
    ax.plot(closes.index, closes.values, color="#1f77b4", linewidth=2)
    ax.set_title(f"{name} ({ticker})")
    ax.set_ylabel("Price")
    ax.grid(True, linestyle="--", alpha=0.4)
    fig.autofmt_xdate()
    output_path = output_dir / f"{ticker.replace('-', '_')}.png"
    fig.tight_layout()
    fig.savefig(output_path, dpi=150)
    plt.close(fig)
    return output_path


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


def format_snapshot(snapshot: AssetSnapshot) -> str:
    direction = "▲" if snapshot.daily_change_pct >= 0 else "▼"
    return (
        f"{snapshot.name} ({snapshot.ticker}): "
        f"${snapshot.last_price:,.2f} {direction} {snapshot.daily_change_pct:+.2f}%"
    )


def build_report(snapshots: list[AssetSnapshot], watchlist: list[AssetSnapshot]) -> str:
    lines = [
        "Daily Market Dashboard",
        f"Report generated: {datetime.now().strftime('%Y-%m-%d %H:%M')}",
        "",
        "Market Sentiment:",
        f"  {summarize_sentiment(snapshots)}",
        "",
        "Asset Performance:",
    ]
    lines.extend(f"  - {format_snapshot(snapshot)}" for snapshot in snapshots)
    lines.append("")
    lines.append("Assets to Watch:")
    lines.extend(f"  - {format_snapshot(snapshot)}" for snapshot in watchlist)
    return "\n".join(lines)


def main() -> None:
    parser = argparse.ArgumentParser(description="Build a personal daily market dashboard.")
    parser.add_argument("--period", default="1mo", help="Price history period (default: 1mo).")
    parser.add_argument("--interval", default="1d", help="Price history interval (default: 1d).")
    parser.add_argument("--output-dir", default="dashboard_output", help="Directory for charts.")
    parser.add_argument("--watch", type=int, default=3, help="Number of assets to highlight.")
    args = parser.parse_args()

    output_dir = Path(args.output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)

    tickers = list(ASSETS.keys())
    data = fetch_price_history(tickers, period=args.period, interval=args.interval)

    snapshots = [compute_snapshot(data, ticker, ASSETS[ticker]) for ticker in tickers]
    for ticker, name in ASSETS.items():
        render_chart(data, ticker, name, output_dir)

    watchlist = pick_assets_to_watch(snapshots, args.watch)
    report = build_report(snapshots, watchlist)
    report_path = output_dir / "daily_report.txt"
    report_path.write_text(report)
    print(report)


if __name__ == "__main__":
    main()
