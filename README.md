# Personal Daily Market Dashboard

This project now includes **two ways** to use your daily dashboard:

1. **Web app (recommended)** via Streamlit
2. **CLI report generator** that saves chart images + text report

It tracks:
- BTC (BTC-USD)
- ETH (ETH-USD)
- VFV (VFV.TO)
- VDY (VDY.TO)
- QQQ
- MSFT
- NVDA

## Setup
```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

## See the app (web UI)
```bash
streamlit run app.py
```
Then open the local URL shown in terminal (usually `http://localhost:8501`).

## Run CLI dashboard generator
```bash
python daily_market_dashboard.py
```
Charts and a `daily_report.txt` summary are written to `dashboard_output/`.

## CLI options
```bash
python daily_market_dashboard.py --period 3mo --interval 1d --watch 4 --output-dir my_dashboard
```
