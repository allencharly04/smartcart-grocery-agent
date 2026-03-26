import streamlit as st
import pandas as pd
import plotly.graph_objects as go
import plotly.express as px
from datetime import datetime, timedelta
import json
import time
from database import init_db, get_db
from data import STORES, PRICES, STOCK, get_price, get_stock, calc_fee

# ── Page config ─────────────────────────────────────────────────────────────
st.set_page_config(
    page_title="SmartCart — Grocery Agent",
    page_icon="🛒",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ── Custom CSS ───────────────────────────────────────────────────────────────
st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=DM+Sans:wght@300;400;500;600&family=DM+Mono:wght@400;500&display=swap');

html, body, [class*="css"] { font-family: 'DM Sans', sans-serif; }

.main-header {
    background: linear-gradient(135deg, #2d6a4f 0%, #40916c 100%);
    padding: 20px 24px;
    border-radius: 14px;
    margin-bottom: 24px;
    display: flex;
    align-items: center;
    gap: 16px;
}
.metric-card {
    background: #ffffff;
    border: 1px solid #e0e8e0;
    border-radius: 12px;
    padding: 16px;
    text-align: center;
}
.store-card {
    background: #ffffff;
    border: 1.5px solid #e0e8e0;
    border-radius: 14px;
    padding: 16px;
    margin-bottom: 12px;
}
.best-store-card {
    background: #d8f3dc;
    border: 2px solid #2d6a4f;
    border-radius: 14px;
    padding: 16px;
    margin-bottom: 12px;
}
.low-stock-badge {
    background: #fdecea;
    color: #c0392b;
    padding: 3px 8px;
    border-radius: 6px;
    font-size: 12px;
    font-weight: 600;
}
.med-stock-badge {
    background: #fff3e0;
    color: #e76f00;
    padding: 3px 8px;
    border-radius: 6px;
    font-size: 12px;
    font-weight: 600;
}
.high-stock-badge {
    background: #d8f3dc;
    color: #2d6a4f;
    padding: 3px 8px;
    border-radius: 6px;
    font-size: 12px;
    font-weight: 600;
}
.fee-credit-box {
    background: #d8f3dc;
    border: 1px solid #52b788;
    border-radius: 10px;
    padding: 12px 16px;
    margin: 12px 0;
    font-size: 13px;
    color: #2d6a4f;
}
.stButton > button {
    border-radius: 10px;
    font-family: 'DM Sans', sans-serif;
    font-weight: 500;
}
div[data-testid="stSidebarContent"] { background: #f0f7f1; }
</style>
""", unsafe_allow_html=True)

# ── Init DB & session state ──────────────────────────────────────────────────
init_db()

if "shopping_list" not in st.session_state:
    st.session_state.shopping_list = []
if "analysis_done" not in st.session_state:
    st.session_state.analysis_done = False
if "best_store_id" not in st.session_state:
    st.session_state.best_store_id = None

# ── Sidebar ──────────────────────────────────────────────────────────────────
with st.sidebar:
    st.markdown("## 🛒 SmartCart")
    st.markdown("*Grocery Agent v2*")
    st.divider()

    st.markdown("### Quick Add Items")
    quick_items = ["Milk", "Eggs", "Bread", "Detergent", "Pasta", "Olive Oil", "Tomatoes", "Yogurt"]
    cols = st.columns(2)
    for i, item in enumerate(quick_items):
        with cols[i % 2]:
            if st.button(item, key=f"quick_{item}", use_container_width=True):
                existing = next((x for x in st.session_state.shopping_list if x["name"].lower() == item.lower()), None)
                if existing:
                    existing["qty"] += 1
                else:
                    st.session_state.shopping_list.append({"name": item, "qty": 1})
                st.rerun()

    st.divider()
    st.markdown("### Add Custom Item")
    with st.form("add_item_form", clear_on_submit=True):
        new_item = st.text_input("Item name", placeholder="e.g. Coffee beans")
        new_qty = st.number_input("Quantity", min_value=1, max_value=50, value=1)
        submitted = st.form_submit_button("➕ Add to List", use_container_width=True)
        if submitted and new_item.strip():
            existing = next((x for x in st.session_state.shopping_list if x["name"].lower() == new_item.lower()), None)
            if existing:
                existing["qty"] += new_qty
            else:
                st.session_state.shopping_list.append({"name": new_item.strip(), "qty": new_qty})
            st.rerun()

    st.divider()
    if st.button("🗑 Clear List", use_container_width=True):
        st.session_state.shopping_list = []
        st.session_state.analysis_done = False
        st.rerun()

# ── Header ───────────────────────────────────────────────────────────────────
st.markdown("""
<div class="main-header">
  <div style="font-size:36px;">🛒</div>
  <div>
    <h2 style="color:white;margin:0;font-size:22px;">SmartCart — Grocery Agent</h2>
    <p style="color:rgba(255,255,255,0.8);margin:0;font-size:13px;">Real-time stock levels · Best deals · Reserve with fee-as-credit</p>
  </div>
</div>
""", unsafe_allow_html=True)

# ── Main Tabs ────────────────────────────────────────────────────────────────
tab1, tab2, tab3, tab4 = st.tabs(["📋 Shopping List", "🏪 Stores", "🎯 Best Match", "🔖 Reserved Items"])

# ══ TAB 1: SHOPPING LIST ═════════════════════════════════════════════════════
with tab1:
    st.markdown("### Your Shopping List")

    if not st.session_state.shopping_list:
        st.info("Your list is empty. Use the sidebar to add items.")
    else:
        st.markdown(f"**{len(st.session_state.shopping_list)} item(s)** in your list")

        for i, item in enumerate(st.session_state.shopping_list):
            col1, col2, col3, col4 = st.columns([4, 1, 1, 1])
            with col1:
                st.markdown(f"**{item['name']}**")
            with col2:
                if st.button("−", key=f"dec_{i}"):
                    if item["qty"] > 1:
                        st.session_state.shopping_list[i]["qty"] -= 1
                    st.rerun()
            with col3:
                st.markdown(f"<div style='text-align:center;padding:6px;font-family:DM Mono,monospace;font-weight:500'>{item['qty']}</div>", unsafe_allow_html=True)
            with col4:
                if st.button("＋", key=f"inc_{i}"):
                    st.session_state.shopping_list[i]["qty"] += 1
                    st.rerun()

        st.divider()

        if st.button("🔍 Find Best Store", type="primary", use_container_width=True):
            with st.spinner("Checking live stock and prices across all stores..."):
                time.sleep(0.8)
                totals = {}
                for s in STORES:
                    totals[s["id"]] = sum(
                        get_price(item["name"], s["id"]) * item["qty"]
                        for item in st.session_state.shopping_list
                    )
                best_id = min(totals, key=totals.get)
                st.session_state.best_store_id = best_id
                st.session_state.store_totals = totals
                st.session_state.analysis_done = True
            st.success("Analysis complete! Check the **Best Match** tab.")

# ══ TAB 2: STORES ════════════════════════════════════════════════════════════
with tab2:
    st.markdown("### Connected Supermarkets")
    st.caption("Stock levels are updated every 15 minutes via store sensors.")

    for store in STORES:
        items = list(STOCK.keys())
        avg_stock = sum(get_stock(it, store["id"]) for it in items) / len(items)
        pct = min(100, (avg_stock / 60) * 100)
        stock_color = "#2d6a4f" if pct > 60 else "#e76f00" if pct > 30 else "#c0392b"

        with st.container():
            col1, col2 = st.columns([3, 1])
            with col1:
                st.markdown(f"**{store['name']}**")
                st.caption(f"{store['dist']} away · {store['hours']}")
                tags = " ".join([
                    f"`{'Nearby' if t == 'close' else 'Best Prices' if t == 'deal' else 'Open'}`"
                    for t in store["tags"]
                ])
                st.markdown(tags)
            with col2:
                st.metric("Stock Level", f"{pct:.0f}%")

            st.progress(int(pct), text="")
            st.divider()

    # Stock heatmap
    st.markdown("### 📊 Stock Heatmap — All Items × All Stores")
    stock_data = []
    for item in STOCK.keys():
        row = {"Item": item}
        for store in STORES:
            row[store["name"]] = get_stock(item, store["id"])
        stock_data.append(row)

    df_stock = pd.DataFrame(stock_data).set_index("Item")
    fig = px.imshow(
        df_stock,
        color_continuous_scale=[[0, "#fdecea"], [0.3, "#fff3e0"], [1, "#d8f3dc"]],
        text_auto=True,
        aspect="auto",
        title="Units available per store"
    )
    fig.update_layout(
        font_family="DM Sans",
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        margin=dict(t=40, b=20, l=20, r=20),
        coloraxis_showscale=False,
    )
    fig.update_traces(textfont_size=12)
    st.plotly_chart(fig, use_container_width=True)

# ══ TAB 3: BEST MATCH ════════════════════════════════════════════════════════
with tab3:
    if not st.session_state.analysis_done:
        st.info("Add items to your list and click **Find Best Store** to see results.")
    else:
        totals = st.session_state.store_totals
        best_id = st.session_state.best_store_id
        best_store = next(s for s in STORES if s["id"] == best_id)
        best_total = totals[best_id]
        worst_total = max(totals.values())
        savings = worst_total - best_total

        # Hero metrics
        col1, col2, col3, col4 = st.columns(4)
        col1.metric("Best Store", best_store["name"])
        col2.metric("Total Cost", f"€{best_total:.2f}")
        col3.metric("You Save", f"€{savings:.2f}", delta=f"vs most expensive")
        col4.metric("Distance", best_store["dist"])

        st.divider()

        # Store comparison bar chart
        st.markdown("### Price Comparison — All Stores")
        store_names = [s["name"] for s in STORES]
        store_totals_list = [totals[s["id"]] for s in STORES]
        colors = ["#2d6a4f" if s["id"] == best_id else "#b7dfc5" for s in STORES]

        fig2 = go.Figure(go.Bar(
            x=store_names,
            y=store_totals_list,
            marker_color=colors,
            text=[f"€{v:.2f}" for v in store_totals_list],
            textposition="outside",
        ))
        fig2.update_layout(
            font_family="DM Sans",
            paper_bgcolor="rgba(0,0,0,0)",
            plot_bgcolor="rgba(0,0,0,0)",
            yaxis_title="Total (€)",
            showlegend=False,
            margin=dict(t=20, b=20, l=20, r=20),
            yaxis=dict(gridcolor="#e0e8e0"),
        )
        st.plotly_chart(fig2, use_container_width=True)

        st.divider()

        # Per-item breakdown
        st.markdown("### Item Breakdown")
        low_stock_items = []

        for item in st.session_state.shopping_list:
            stk = get_stock(item["name"], best_id)
            pr = get_price(item["name"], best_id)
            total_item = pr * item["qty"]

            col1, col2, col3, col4 = st.columns([3, 1, 1, 2])
            with col1:
                st.markdown(f"**{item['name']}** ×{item['qty']}")
            with col2:
                st.markdown(f"€{pr:.2f} each")
            with col3:
                st.markdown(f"**€{total_item:.2f}**")
            with col4:
                if stk < 5:
                    st.markdown(f'<span class="low-stock-badge">Only {stk} left!</span>', unsafe_allow_html=True)
                    low_stock_items.append({**item, "price": pr, "stock": stk})
                elif stk < 15:
                    st.markdown(f'<span class="med-stock-badge">{stk} units left</span>', unsafe_allow_html=True)
                else:
                    st.markdown(f'<span class="high-stock-badge">In stock ({stk})</span>', unsafe_allow_html=True)

        # Low stock reservations
        if low_stock_items:
            st.divider()
            st.markdown("### ⚠ Low Stock — Reserve Before You Go")

            st.markdown("""
<div class="fee-credit-box">
<strong>How reservations work:</strong> Pay a small non-refundable fee now. That fee becomes a <strong>credit deducted from your total at the till</strong> — so you're not losing money, you're pre-paying part of the item. This filters out casual reservations so store staff only pull items for serious buyers. Item held for <strong>2 hours</strong>.
</div>
""", unsafe_allow_html=True)

            db = get_db()
            for item in low_stock_items:
                fee = calc_fee(item["price"])
                pay_at_till = item["price"] - fee

                already_reserved = db.execute(
                    "SELECT id FROM reservations WHERE item_name=? AND store_name=? AND status='active'",
                    (item["name"], best_store["name"])
                ).fetchone()

                with st.container():
                    col1, col2, col3 = st.columns([3, 2, 1])
                    with col1:
                        st.markdown(f"**{item['name']}** — only **{item['stock']}** left at {best_store['name']}")
                        st.caption(f"Item price: €{item['price']:.2f}")
                    with col2:
                        st.markdown(f"Reserve fee: **€{fee:.2f}** *(= credit at till)*")
                        st.caption(f"You'll pay €{pay_at_till:.2f} in-store")
                    with col3:
                        if already_reserved:
                            st.success("Reserved ✓")
                        else:
                            if st.button(f"Reserve", key=f"res_{item['name']}"):
                                expiry = datetime.now() + timedelta(hours=2)
                                db.execute(
                                    "INSERT INTO reservations (item_name, store_name, store_id, item_price, fee_paid, expiry, status) VALUES (?,?,?,?,?,?,?)",
                                    (item["name"], best_store["name"], best_id, item["price"], fee, expiry.isoformat(), "active")
                                )
                                db.commit()
                                st.rerun()
            db.close()

# ══ TAB 4: RESERVED ITEMS ════════════════════════════════════════════════════
with tab4:
    db = get_db()
    reservations = db.execute(
        "SELECT * FROM reservations WHERE status='active' ORDER BY created_at DESC"
    ).fetchall()

    if not reservations:
        st.info("No active reservations. Reserve low-stock items from the **Best Match** tab.")
    else:
        # Summary metrics
        total_fees = sum(r["fee_paid"] for r in reservations)
        col1, col2, col3 = st.columns(3)
        col1.metric("Active Reservations", len(reservations))
        col2.metric("Fees Paid (as credit)", f"€{total_fees:.2f}")
        col3.metric("You Save at Till", f"€{total_fees:.2f}")

        st.divider()
        st.markdown("### Your Reserved Items")

        for r in reservations:
            expiry_dt = datetime.fromisoformat(r["expiry"])
            mins_left = max(0, int((expiry_dt - datetime.now()).total_seconds() / 60))
            pct_left = max(0, (expiry_dt - datetime.now()).total_seconds() / 7200 * 100)
            pay_at_till = r["item_price"] - r["fee_paid"]

            with st.container():
                col1, col2, col3 = st.columns([4, 2, 1])
                with col1:
                    st.markdown(f"**{r['item_name']}** at {r['store_name']}")
                    st.caption(f"Item: €{r['item_price']:.2f} · Fee paid as credit: €{r['fee_paid']:.2f} · Pay at till: €{pay_at_till:.2f}")
                    st.progress(int(pct_left), text=f"⏱ {mins_left} minutes remaining")
                with col2:
                    st.markdown(f"<div style='background:#d8f3dc;border-radius:8px;padding:8px 12px;text-align:center'><strong style='font-size:18px;color:#2d6a4f'>€{r['fee_paid']:.2f}</strong><br><span style='font-size:11px;color:#52b788'>credit at till</span></div>", unsafe_allow_html=True)
                with col3:
                    if st.button("Cancel", key=f"cancel_{r['id']}"):
                        db.execute("UPDATE reservations SET status='cancelled' WHERE id=?", (r["id"],))
                        db.commit()
                        st.warning(f"Reservation cancelled. Note: €{r['fee_paid']:.2f} fee is non-refundable.")
                        st.rerun()

                st.caption("⚠ Fee is non-refundable. Item returns to shelf if not collected in time.")
                st.divider()

    # Reservation history
    st.markdown("### Reservation History")
    history = db.execute(
        "SELECT * FROM reservations ORDER BY created_at DESC LIMIT 20"
    ).fetchall()

    if history:
        df_hist = pd.DataFrame([dict(r) for r in history])[
            ["item_name", "store_name", "item_price", "fee_paid", "status", "created_at"]
        ]
        df_hist.columns = ["Item", "Store", "Price (€)", "Fee Paid (€)", "Status", "Reserved At"]
        st.dataframe(df_hist, use_container_width=True, hide_index=True)
    else:
        st.caption("No history yet.")

    db.close()
