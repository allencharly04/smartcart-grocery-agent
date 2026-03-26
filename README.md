# SmartCart — Grocery Agent

A Streamlit app that finds the best supermarket for your shopping list,
shows live stock levels, and lets you reserve low-stock items with a
non-refundable fee that acts as a credit toward your purchase.

## Features

- **Smart store picker** — compares total cost across all stores for your full list
- **Live stock levels** — colour-coded (green / amber / red) per item per store
- **Stock heatmap** — visual overview of all items × all stores at a glance
- **Price comparison chart** — bar chart showing total cost at each store
- **Reserve with fee-as-credit** — pay 5% of item price (min €0.20) to hold a
  low-stock item for 2 hours; that fee is deducted from your bill at the till
- **Reservation history** — full log in SQLite, persists across sessions

## Setup

### 1. Install Python 3.11+
Download from https://www.python.org/downloads/
Make sure to check "Add Python to PATH" during installation.

### 2. Install dependencies
Open a terminal in this folder and run:

```
pip install -r requirements.txt
```

### 3. Run the app

```
streamlit run app.py
```

The app opens automatically at http://localhost:8501

## Project structure

```
smartcart/
├── app.py          ← Main Streamlit application
├── data.py         ← Store catalogue, prices, stock levels, helper functions
├── database.py     ← SQLite setup and connection helper
├── requirements.txt
└── README.md
```

## Connecting real data (future)

| What           | Where in code       | Replace with                        |
|----------------|---------------------|-------------------------------------|
| Prices         | `data.py → PRICES`  | Store pricing API / web scraper     |
| Stock levels   | `data.py → STOCK`   | Store inventory API / POS feed      |
| Store list     | `data.py → STORES`  | Geo-database filtered by GPS        |
| Payment        | `app.py → Reserve`  | Stripe / PayPal for fee collection  |

## Reservation logic

The reservation fee is calculated as:

```
fee = max(€0.20, item_price × 5%)
```

- **Non-refundable**: if the customer cancels or doesn't show up, the store keeps the fee
- **Credit at till**: the fee is deducted from the item price when the customer pays in-store
- **2-hour hold**: the item is pulled from the shelf and held; if the customer doesn't arrive, it returns to the shelf
- This design filters out casual reservations while not penalising committed shoppers
