# StockPilot AI — Inventory Management System

A local-first inventory dashboard built with Python, Streamlit and SQLite. It helps a small shop track products, sales, stock levels and replenishment decisions.

## Features

- Product catalogue with SKU, category, supplier, cost and reorder threshold
- Sales entry that automatically deducts stock
- Stock receiving / restocking
- Dashboard with stock quantity, inventory value and low-stock watchlist
- CSV exports for product catalogue and sales
- Explainable inventory intelligence:
  - Recency-weighted 30-day demand estimate
  - Suggested reorder quantity using forecast demand and a safety-stock buffer
  - IQR-based unusual transaction detection
  - ABC classification by recorded sales revenue
- Local SQLite database; no cloud account required

## Run locally

Requires Python 3.9 or newer.

```bash
python -m venv .venv
```

Windows PowerShell:

```powershell
.venv\Scripts\Activate.ps1
```

Install dependencies and start:

```bash
pip install -r requirements.txt
streamlit run app.py
```

The app opens in your browser, usually at `http://localhost:8501`.

## AI / forecasting notes

The current AI engine is a transparent, local statistical baseline. It does not call an external LLM and does not require an API key. Forecasts are estimates, not guarantees; they become more useful after enough dated sales have been recorded. For production use, validate forecasts against historical results and account for seasonality, promotions, supplier lead times and stockouts.

## Data storage and privacy

The database `stockpilot.db` is created locally when the app first runs. It is excluded from Git by `.gitignore`. Do not commit real customer, supplier or commercially sensitive data to a public repository.

## Project structure

```text
ai-inventory-management-system/
├── app.py
├── database.py
├── ai_engine.py
├── requirements.txt
├── README.md
└── .gitignore
```

## Roadmap

- Supplier purchase orders and lead-time tracking
- Barcode scanning
- Role-based staff access
- Demand forecasting evaluation and seasonal models
- Optional LLM assistant for natural-language questions
- Cloud deployment and automated backups
