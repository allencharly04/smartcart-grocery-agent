"""
data.py — Store catalogue, price table, and stock levels.

In a real deployment:
  - PRICES would come from a store pricing API or scraper
  - STOCK would come from store inventory sensors / POS integration
  - STORES would come from a geo-database filtered by user location
"""

STORES = [
    {"id": "s1", "name": "REWE City",     "dist": "0.4 km", "hours": "7:00–22:00", "tags": ["close", "open"]},
    {"id": "s2", "name": "Aldi Süd",      "dist": "0.9 km", "hours": "8:00–20:00", "tags": ["deal",  "open"]},
    {"id": "s3", "name": "Edeka Markt",   "dist": "1.3 km", "hours": "7:00–22:00", "tags": ["open"]},
    {"id": "s4", "name": "Lidl Express",  "dist": "1.7 km", "hours": "8:00–21:00", "tags": ["deal"]},
]

# Price per unit in euros  {item: {store_id: price}}
PRICES = {
    "Milk":       {"s1": 1.05, "s2": 0.89, "s3": 1.19, "s4": 0.85},
    "Eggs":       {"s1": 2.49, "s2": 1.99, "s3": 2.79, "s4": 1.89},
    "Bread":      {"s1": 1.89, "s2": 1.49, "s3": 2.29, "s4": 1.39},
    "Detergent":  {"s1": 3.99, "s2": 2.99, "s3": 4.49, "s4": 2.79},
    "Pasta":      {"s1": 0.99, "s2": 0.79, "s3": 1.19, "s4": 0.69},
    "Olive Oil":  {"s1": 5.49, "s2": 4.29, "s3": 5.99, "s4": 3.99},
    "Tomatoes":   {"s1": 1.29, "s2": 0.99, "s3": 1.49, "s4": 0.89},
    "Yogurt":     {"s1": 1.59, "s2": 1.29, "s3": 1.79, "s4": 1.09},
    "Butter":     {"s1": 2.29, "s2": 1.79, "s3": 2.59, "s4": 1.69},
    "Cheese":     {"s1": 3.49, "s2": 2.89, "s3": 3.99, "s4": 2.69},
    "Chicken":    {"s1": 5.99, "s2": 4.99, "s3": 6.49, "s4": 4.79},
    "Rice":       {"s1": 1.49, "s2": 1.19, "s3": 1.69, "s4": 0.99},
    "Coffee":     {"s1": 4.99, "s2": 3.79, "s3": 5.49, "s4": 3.49},
    "Orange Juice":{"s1":1.99, "s2": 1.59, "s3": 2.29, "s4": 1.49},
}

# Units in stock  {item: {store_id: count}}
STOCK = {
    "Milk":        {"s1": 42, "s2": 18, "s3": 55, "s4":  3},
    "Eggs":        {"s1": 30, "s2": 24, "s3": 40, "s4": 12},
    "Bread":       {"s1": 15, "s2":  8, "s3": 22, "s4":  2},
    "Detergent":   {"s1": 20, "s2":  6, "s3": 18, "s4": 14},
    "Pasta":       {"s1": 60, "s2": 40, "s3": 70, "s4":  5},
    "Olive Oil":   {"s1": 25, "s2": 12, "s3": 30, "s4":  3},
    "Tomatoes":    {"s1": 50, "s2": 30, "s3": 45, "s4": 10},
    "Yogurt":      {"s1": 35, "s2": 20, "s3": 40, "s4":  8},
    "Butter":      {"s1": 22, "s2": 14, "s3": 28, "s4":  4},
    "Cheese":      {"s1": 18, "s2": 10, "s3": 22, "s4":  6},
    "Chicken":     {"s1": 12, "s2":  8, "s3": 15, "s4":  3},
    "Rice":        {"s1": 45, "s2": 35, "s3": 50, "s4": 20},
    "Coffee":      {"s1": 16, "s2":  9, "s3": 20, "s4":  5},
    "Orange Juice":{"s1": 28, "s2": 16, "s3": 32, "s4":  7},
}

# Low-stock threshold: items with fewer units than this trigger a reservation prompt
LOW_STOCK_THRESHOLD = 5
MED_STOCK_THRESHOLD = 15

# Reservation fee = 5% of item price, minimum €0.20
RESERVATION_FEE_PCT = 0.05
RESERVATION_FEE_MIN = 0.20
RESERVATION_HOLD_HOURS = 2


def get_price(item: str, store_id: str) -> float:
    """Return item price at a store. Falls back to €1.99 for unknown items."""
    p = PRICES.get(item, {})
    return p.get(store_id, 1.99)


def get_stock(item: str, store_id: str) -> int:
    """Return units available. Falls back to 10 for unknown items."""
    s = STOCK.get(item, {})
    return s.get(store_id, 10)


def calc_fee(item_price: float) -> float:
    """
    Reservation fee = max(€0.20, 5% of item price).
    Fee is non-refundable but credited against the purchase at the till.
    """
    return max(RESERVATION_FEE_MIN, round(item_price * RESERVATION_FEE_PCT, 2))


def find_best_store(shopping_list: list[dict]) -> dict:
    """
    Given a list of {name, qty} dicts, return the store with the lowest
    total cost. Ties broken by distance (first in STORES list = closest).
    """
    totals = {}
    for store in STORES:
        totals[store["id"]] = sum(
            get_price(item["name"], store["id"]) * item["qty"]
            for item in shopping_list
        )
    best_id = min(totals, key=totals.get)
    best_store = next(s for s in STORES if s["id"] == best_id)
    return {
        "store": best_store,
        "totals": totals,
        "best_total": totals[best_id],
        "worst_total": max(totals.values()),
        "savings": max(totals.values()) - totals[best_id],
    }
