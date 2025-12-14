# app.py – Student Finance Assistant (Final Version)

import streamlit as st
import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
from datetime import datetime, date, timedelta
from dateutil.relativedelta import relativedelta
import json
import os

st.set_page_config(page_title="Student Finance Assistant", layout="wide")

# =========================
# Data Persistence
# =========================
DATA_FILE = "finance_data.json"

def save_data():
    data = {
        "transactions": st.session_state.df.to_dict('records') if not st.session_state.df.empty else [],
        "accounts": st.session_state.accounts_df.to_dict('records') if not st.session_state.accounts_df.empty else [],
        "budgets": st.session_state.budgets,
        "subscriptions": st.session_state.manual_subscriptions.to_dict('records') if not st.session_state.manual_subscriptions.empty else [],
        "chat_history": st.session_state.get("chat_history", []),
        "custom_categories": st.session_state.get("custom_categories", []),
        "hidden_categories": st.session_state.get("hidden_categories", []),
        "ignored_anomalies": st.session_state.get("ignored_anomalies", []),
        "ignored_recurring": st.session_state.get("ignored_recurring", [])
    }
    with open(DATA_FILE, 'w', encoding='utf-8') as f:
        json.dump(data, f, ensure_ascii=False, indent=2, default=str)

def load_data():
    if os.path.exists(DATA_FILE):
        try:
            with open(DATA_FILE, 'r', encoding='utf-8') as f:
                data = json.load(f)
            
            if data.get("transactions"):
                st.session_state.df = pd.DataFrame(data["transactions"])
                if not st.session_state.df.empty:
                    st.session_state.df["date"] = pd.to_datetime(st.session_state.df["date"]).dt.date
                    st.session_state.df["amount"] = pd.to_numeric(st.session_state.df["amount"], errors='coerce')
                    st.session_state.df["merchant"] = st.session_state.df["merchant"].fillna("")
                    st.session_state.df["notes"] = st.session_state.df["notes"].fillna("")
            
            if data.get("accounts"):
                st.session_state.accounts_df = pd.DataFrame(data["accounts"])
                if not st.session_state.accounts_df.empty:
                    st.session_state.accounts_df["balance"] = pd.to_numeric(st.session_state.accounts_df["balance"], errors='coerce')
                    st.session_state.accounts_df["note"] = st.session_state.accounts_df["note"].fillna("")
            
            if data.get("budgets"):
                st.session_state.budgets = data["budgets"]
            
            if data.get("subscriptions"):
                st.session_state.manual_subscriptions = pd.DataFrame(data["subscriptions"])
                if not st.session_state.manual_subscriptions.empty:
                    st.session_state.manual_subscriptions["next_billing_date"] = pd.to_datetime(
                        st.session_state.manual_subscriptions["next_billing_date"]
                    ).dt.date
                    if "start_date" in st.session_state.manual_subscriptions.columns:
                        st.session_state.manual_subscriptions["start_date"] = pd.to_datetime(
                            st.session_state.manual_subscriptions["start_date"]
                        ).dt.date
                    st.session_state.manual_subscriptions["amount"] = pd.to_numeric(
                        st.session_state.manual_subscriptions["amount"], errors='coerce'
                    )
                    st.session_state.manual_subscriptions["notes"] = st.session_state.manual_subscriptions["notes"].fillna("")
            
            if data.get("chat_history"):
                st.session_state.chat_history = data["chat_history"]
            
            if data.get("custom_categories"):
                st.session_state.custom_categories = data["custom_categories"]
            
            if data.get("hidden_categories"):
                st.session_state.hidden_categories = data["hidden_categories"]
            
            if data.get("ignored_anomalies"):
                st.session_state.ignored_anomalies = data["ignored_anomalies"]
            
            if data.get("ignored_recurring"):
                st.session_state.ignored_recurring = data["ignored_recurring"]
                
        except Exception as e:
            st.error(f"Error loading data: {e}")

# =========================
# Session State
# =========================
DEFAULT_CATEGORIES = [
    "Food & Dining",
    "Shopping",
    "Entertainment",
    "Transportation",
    "Education",
    "Fitness",
    "Rent & Utilities",
    "Other"
]
INCOME_CATEGORIES = ["Salary / Internship", "Scholarship / Grant", "Allowance / Family", "Other Income"]

if "initialized" not in st.session_state:
    st.session_state.initialized = True
    st.session_state.page = "HOME"
    st.session_state.df = pd.DataFrame(columns=["date", "type", "category", "amount", "merchant", "notes"])
    st.session_state.accounts_df = pd.DataFrame(columns=["account_name", "account_type", "balance", "currency", "note", "created_at"])
    st.session_state.budgets = {"total_monthly": 2000.0, "by_category": {c: 0.0 for c in DEFAULT_CATEGORIES}}
    st.session_state.manual_subscriptions = pd.DataFrame(
        columns=["name", "amount", "currency", "billing_cycle", "next_billing_date", "start_date", "category", "notes", "active"]
    )
    st.session_state.chat_history = []
    st.session_state.custom_categories = []
    st.session_state.hidden_categories = []
    st.session_state.ignored_anomalies = []
    st.session_state.ignored_recurring = []
    load_data()

def goto(p): st.session_state.page = p

def get_all_categories():
    all_cats = DEFAULT_CATEGORIES + st.session_state.get("custom_categories", [])
    hidden = st.session_state.get("hidden_categories", [])
    return [cat for cat in all_cats if cat not in hidden]

def topbar(title):
    c = st.columns([6,1])
    with c[0]: st.subheader(title)
    with c[1]: st.button("Back to Home", use_container_width=True, on_click=lambda: goto("HOME"))

def card(label, sublabel, key, on_click):
    with st.container(border=True):
        st.markdown(f"### {label}")
        st.caption(sublabel)
        st.button("Open", key=key, use_container_width=True, on_click=on_click)

# =========================
# Anomaly Detection
# =========================
def detect_spending_anomalies(df, threshold=1.5):
    anomalies = []
    if df.empty:
        return anomalies
    
    exp = df[df["amount"] > 0].copy()
    if exp.empty:
        return anomalies
    
    for category in exp["category"].unique():
        cat_data = exp[exp["category"] == category]
        if len(cat_data) < 3:
            continue
        
        mean_amt = cat_data["amount"].mean()
        std_amt = cat_data["amount"].std()
        
        for idx, row in cat_data.iterrows():
            if row["amount"] > mean_amt * threshold and row["amount"] > mean_amt + 2 * std_amt:
                anomalies.append({
                    "date": row["date"],
                    "category": row["category"],
                    "merchant": row["merchant"],
                    "amount": row["amount"],
                    "average": mean_amt,
                    "diff": row["amount"] - mean_amt,
                    "percent_over": ((row["amount"] / mean_amt) - 1) * 100
                })
    
    return anomalies

def detect_unlisted_recurring(df):
    unlisted = []
    if df.empty:
        return unlisted
    
    exp = df[(df["amount"] > 0) & (df["merchant"].astype(str).str.len() > 0)].copy()
    if exp.empty:
        return unlisted
    
    subs_df = st.session_state.manual_subscriptions
    subscribed_merchants = set()
    if not subs_df.empty:
        subscribed_merchants = set(subs_df["name"].str.lower())
    
    for merchant, g in exp.groupby("merchant"):
        if merchant.lower() in subscribed_merchants:
            continue
        if len(g) < 3:
            continue
        
        g = g.sort_values("date").copy()
        g["day_of_month"] = pd.to_datetime(g["date"]).dt.day
        
        mean_amt = g["amount"].mean()
        std_amt = g["amount"].std()
        if std_amt > 0.05 * mean_amt:
            continue
        
        days = g["day_of_month"].values
        day_std = np.std(days)
        
        if day_std <= 2:
            median_day = int(np.median(days))
            last_date = g["date"].iloc[-1]
            
            today = date.today()
            if today.day >= median_day:
                next_month = today.month + 1 if today.month < 12 else 1
                next_year = today.year if today.month < 12 else today.year + 1
            else:
                next_month = today.month
                next_year = today.year
            
            try:
                next_expected = date(next_year, next_month, median_day)
            except ValueError:
                next_expected = date(next_year, next_month, min(median_day, 28))
            
            unlisted.append({
                "merchant": merchant,
                "amount": round(float(mean_amt), 2),
                "frequency": len(g),
                "day_of_month": median_day,
                "last_date": str(last_date),
                "next_expected": str(next_expected)
            })
    
    return unlisted

def detect_subscriptions(data):
    res = []
    exp = data[(data["amount"] > 0) & (data["merchant"].astype(str).str.len() > 0)].copy()
    if exp.empty:
        return res
    
    for merchant, g in exp.groupby("merchant"):
        if len(g) < 3:
            continue
        
        g = g.sort_values("date").copy()
        g["day_of_month"] = pd.to_datetime(g["date"]).dt.day
        
        mean_amt = g["amount"].mean()
        std_amt = g["amount"].std()
        if std_amt > 0.05 * mean_amt:
            continue
        
        days = g["day_of_month"].values
        day_std = np.std(days)
        
        if day_std <= 2:
            median_day = int(np.median(days))
            last_date = g["date"].iloc[-1]
            
            today = datetime.now().date()
            if today.day >= median_day:
                next_month = today.month + 1 if today.month < 12 else 1
                next_year = today.year if today.month < 12 else today.year + 1
            else:
                next_month = today.month
                next_year = today.year
            
            try:
                next_charge = date(next_year, next_month, median_day)
            except ValueError:
                next_charge = date(next_year, next_month, min(median_day, 28))
            
            res.append({
                "merchant": merchant,
                "mean_amount": round(float(mean_amt), 2),
                "times": int(len(g)),
                "day_of_month": median_day,
                "last_date": str(last_date),
                "next_date": str(next_charge)
            })
    
    return res

def show_subscription_reminders():
    today_date = date.today()
    reminder_days = 7
    
    subs_df = st.session_state.manual_subscriptions
    if subs_df.empty:
        return
    
    active_subs = subs_df[subs_df["active"] == True].copy()
    if active_subs.empty:
        return
    
    active_subs["next_billing_date"] = pd.to_datetime(active_subs["next_billing_date"]).dt.date
    
    upcoming = []
    for _, row in active_subs.iterrows():
        days_until = (row["next_billing_date"] - today_date).days
        if 0 <= days_until <= reminder_days:
            upcoming.append({
                "name": row["name"],
                "amount": row["amount"],
                "currency": row["currency"],
                "days_until": days_until,
                "billing_date": row["next_billing_date"]
            })
    
    if upcoming:
        st.warning("🔔 **Subscription Reminders**")
        for sub in upcoming:
            if sub["days_until"] == 0:
                st.error(f"⚠️ **{sub['name']}** - Billing TODAY! Amount: {sub['currency']} {sub['amount']:.2f}")
            elif sub["days_until"] == 1:
                st.warning(f"📅 **{sub['name']}** - Billing TOMORROW! Amount: {sub['currency']} {sub['amount']:.2f}")
            else:
                st.info(f"📅 **{sub['name']}** - Billing in {sub['days_until']} days ({sub['billing_date']}). Amount: {sub['currency']} {sub['amount']:.2f}")

# =========================
# AI Response Functions
# =========================
def get_ai_response(question):
    today_date = date.today()
    month_start = date(today_date.year, today_date.month, 1)
    month_end = month_start + relativedelta(months=1) - timedelta(days=1)
    
    df = st.session_state.df.copy()
    
    if question == "How much have I spent this month?":
        if df.empty:
            return "You haven't recorded any transactions yet. Start by adding your expenses in the Transactions page!"
        
        df["date"] = pd.to_datetime(df["date"]).dt.date
        mdf = df[(df["date"] >= month_start) & (df["date"] <= month_end)]
        total_spent = mdf[mdf["amount"] > 0]["amount"].sum()
        return f"This month ({month_start.strftime('%B %Y')}), you've spent **${total_spent:.2f}** so far."
    
    elif question == "What are my biggest spending categories?":
        if df.empty:
            return "You haven't recorded any transactions yet."
        
        df["date"] = pd.to_datetime(df["date"]).dt.date
        mdf = df[(df["date"] >= month_start) & (df["date"] <= month_end)]
        exp = mdf[mdf["amount"] > 0]
        
        if exp.empty:
            return "No expenses recorded this month."
        
        by_cat = exp.groupby("category")["amount"].sum().sort_values(ascending=False)
        top_3 = by_cat.head(3)
        
        result = "Your top spending categories this month are:\n"
        for i, (cat, amt) in enumerate(top_3.items(), 1):
            percentage = (amt / by_cat.sum()) * 100
            result += f"\n{i}. **{cat}**: ${amt:.2f} ({percentage:.1f}%)"
        return result
    
    elif question == "Am I over budget?":
        total_budget = st.session_state.budgets["total_monthly"]
        
        if total_budget == 0:
            return "You haven't set a monthly budget yet. Go to the Budgets page to set one!"
        
        if df.empty:
            return f"Your monthly budget is ${total_budget:.2f}. You haven't spent anything yet!"
        
        df["date"] = pd.to_datetime(df["date"]).dt.date
        mdf = df[(df["date"] >= month_start) & (df["date"] <= month_end)]
        total_spent = mdf[mdf["amount"] > 0]["amount"].sum()
        
        percentage = (total_spent / total_budget) * 100
        
        if total_spent > total_budget:
            over = total_spent - total_budget
            return f"⚠️ Yes, you're over budget! You've spent **${total_spent:.2f}** out of ${total_budget:.2f} ({percentage:.1f}%). You're over by **${over:.2f}**."
        else:
            remaining = total_budget - total_spent
            return f"✅ No, you're within budget! You've spent **${total_spent:.2f}** out of ${total_budget:.2f} ({percentage:.1f}%). You have **${remaining:.2f}** remaining."
    
    elif question == "What are my upcoming subscriptions?":
        subs_df = st.session_state.manual_subscriptions
        
        if subs_df.empty:
            return "You haven't added any subscriptions yet. Go to the Subscriptions page to add them!"
        
        active = subs_df[subs_df["active"] == True].copy()
        if active.empty:
            return "You have no active subscriptions."
        
        active["next_billing_date"] = pd.to_datetime(active["next_billing_date"]).dt.date
        active = active.sort_values("next_billing_date")
        
        result = "Your upcoming subscriptions:\n"
        for _, row in active.head(5).iterrows():
            days_until = (row["next_billing_date"] - today_date).days
            if days_until < 0:
                result += f"\n- **{row['name']}**: Overdue by {abs(days_until)} days (${row['amount']:.2f})"
            elif days_until == 0:
                result += f"\n- **{row['name']}**: Due TODAY (${row['amount']:.2f})"
            else:
                result += f"\n- **{row['name']}**: Due in {days_until} days on {row['next_billing_date']} (${row['amount']:.2f})"
        return result
    
    elif question == "Any unusual spending?":
        if df.empty:
            return "No transaction data to analyze."
        
        df["date"] = pd.to_datetime(df["date"]).dt.date
        anomalies = detect_spending_anomalies(df)
        unlisted = detect_unlisted_recurring(df)
        
        # Filter ignored items
        ignored_anom = st.session_state.get("ignored_anomalies", [])
        ignored_rec = st.session_state.get("ignored_recurring", [])
        
        active_anomalies = [a for a in anomalies if f"{a['date']}_{a['merchant']}_{a['amount']}" not in ignored_anom]
        active_unlisted = [u for u in unlisted if u['merchant'] not in ignored_rec]
        
        if not active_anomalies and not active_unlisted:
            return "✅ Everything looks normal! No unusual spending or unlisted subscriptions detected."
        
        result = ""
        if active_anomalies:
            result += f"⚠️ **Found {len(active_anomalies)} unusual transaction(s):**\n"
            for anom in active_anomalies[:3]:
                result += f"\n- {anom['category']} on {anom['date']}: ${anom['amount']:.2f} ({anom['percent_over']:.0f}% over average)"
        
        if active_unlisted:
            if result:
                result += "\n\n"
            result += f"🔁 **Found {len(active_unlisted)} potential unlisted subscription(s):**\n"
            for item in active_unlisted[:3]:
                result += f"\n- {item['merchant']}: ${item['amount']:.2f} (monthly on day ~{item['day_of_month']}, {item['frequency']} times)"
        
        result += "\n\n👉 Visit the **Alerts** page for more details."
        return result
    
    else:
        return "I can help you with your finances! Try clicking one of the example questions above."

# =========================
# Home Page
# =========================
def page_home():
    st.title("📌 Student Finance Assistant - Home")
    st.caption("Choose a feature to continue.")
    
    col1, col2 = st.columns([3, 1])
    with col1:
        if os.path.exists(DATA_FILE):
            file_time = datetime.fromtimestamp(os.path.getmtime(DATA_FILE))
            st.success(f"💾 Data loaded | Last saved: {file_time.strftime('%Y-%m-%d %H:%M:%S')}")
            st.caption(f"📊 {len(st.session_state.df)} transactions | {len(st.session_state.accounts_df)} accounts | {len(st.session_state.manual_subscriptions)} subscriptions")
        else:
            st.info("👋 Welcome! Start by adding transactions or linking accounts.")
    
    with col2:
        if st.button("🔄 Refresh"):
            st.rerun()
    
    df = st.session_state.df.copy()
    if not df.empty:
        df["date"] = pd.to_datetime(df["date"]).dt.date
        anomalies = detect_spending_anomalies(df)
        unlisted = detect_unlisted_recurring(df)
        
        # Filter ignored items
        ignored_anom = st.session_state.get("ignored_anomalies", [])
        ignored_rec = st.session_state.get("ignored_recurring", [])
        
        active_anomalies = [a for a in anomalies if f"{a['date']}_{a['merchant']}_{a['amount']}" not in ignored_anom]
        active_unlisted = [u for u in unlisted if u['merchant'] not in ignored_rec]
        
        if active_anomalies or active_unlisted:
            alert_col1, alert_col2 = st.columns(2)
            with alert_col1:
                if active_anomalies:
                    st.warning(f"🚨 {len(active_anomalies)} unusual spending detected!")
            with alert_col2:
                if active_unlisted:
                    st.warning(f"🔁 {len(active_unlisted)} potential unlisted subscriptions!")
            st.info("👉 Click the **Alerts** card below to review.")
    
    show_subscription_reminders()

    c1, c2, c3 = st.columns(3)
    with c1:
        card("🔗 Link Accounts", "Connect accounts", "home_link_accounts", lambda: goto("LINK_ACCOUNTS"))
    with c2:
        card("🧾 Transactions", "Add/view records", "home_transactions", lambda: goto("TRANSACTIONS"))
    with c3:
        card("💸 Budgets", "Set budgets", "home_budgets", lambda: goto("BUDGETS"))

    c4, c5, c6 = st.columns(3)
    with c4:
        card("📝 Subscriptions", "Manage subscriptions", "home_subs", lambda: goto("SUBSCRIPTIONS"))
    with c5:
        card("📊 Analytics", "Charts & trends", "home_analytics", lambda: goto("ANALYTICS"))
    with c6:
        card("🚨 Alerts", "Unusual spending alerts", "home_alerts", lambda: goto("ALERTS"))

    st.markdown("---")
    st.markdown("## 🤖 AI Finance Assistant")
    st.caption("Ask questions about your finances - powered by your real data!")
    
    st.markdown("### 💡 Try these questions:")
    
    example_questions = [
        "How much have I spent this month?",
        "What are my biggest spending categories?",
        "Am I over budget?",
        "What are my upcoming subscriptions?",
        "Any unusual spending?"
    ]
    
    col1, col2, col3 = st.columns(3)
    
    with col1:
        if st.button("💰 " + example_questions[0], use_container_width=True):
            response = get_ai_response(example_questions[0])
            st.session_state.chat_history.append(("user", example_questions[0]))
            st.session_state.chat_history.append(("assistant", response))
            save_data()
            st.rerun()
        
        if st.button("⚖️ " + example_questions[2], use_container_width=True):
            response = get_ai_response(example_questions[2])
            st.session_state.chat_history.append(("user", example_questions[2]))
            st.session_state.chat_history.append(("assistant", response))
            save_data()
            st.rerun()
    
    with col2:
        if st.button("📊 " + example_questions[1], use_container_width=True):
            response = get_ai_response(example_questions[1])
            st.session_state.chat_history.append(("user", example_questions[1]))
            st.session_state.chat_history.append(("assistant", response))
            save_data()
            st.rerun()
        
        if st.button("📅 " + example_questions[3], use_container_width=True):
            response = get_ai_response(example_questions[3])
            st.session_state.chat_history.append(("user", example_questions[3]))
            st.session_state.chat_history.append(("assistant", response))
            save_data()
            st.rerun()
    
    with col3:
        if st.button("🚨 " + example_questions[4], use_container_width=True):
            response = get_ai_response(example_questions[4])
            st.session_state.chat_history.append(("user", example_questions[4]))
            st.session_state.chat_history.append(("assistant", response))
            save_data()
            st.rerun()

    if "chat_history" not in st.session_state:
        st.session_state.chat_history = []

    with st.container(border=True, height=400):
        if st.session_state.chat_history:
            col1, col2 = st.columns([5, 1])
            with col2:
                if st.button("🗑️ Clear", use_container_width=True, key="clear_chat_top"):
                    st.session_state.chat_history = []
                    save_data()
                    st.rerun()
        
        if st.session_state.chat_history:
            for role, msg in st.session_state.chat_history:
                if role == "user":
                    st.chat_message("user").write(msg)
                else:
                    st.chat_message("assistant").write(msg)
        else:
            st.info("👋 Click on any question above to get started, or type your own question below!")
    
    col1, col2 = st.columns([5, 1])
    with col1:
        user_question = st.text_input("💬 Ask anything about your finances:", placeholder="e.g., How much did I spend on food last month?", key="user_input")
    with col2:
        st.write("")
        st.write("")
        send_btn = st.button("📤 Send", type="primary", use_container_width=True)
    
    if send_btn and user_question and user_question.strip():
        response = get_ai_response(user_question)
        st.session_state.chat_history.append(("user", user_question))
        st.session_state.chat_history.append(("assistant", response))
        save_data()
        st.rerun()
    
    st.markdown("---")
    with st.expander("⚙️ Data Management"):
        col1, col2, col3 = st.columns(3)
        
        with col1:
            st.markdown("**🗑️ Clear Data**")
            st.warning("⚠️ Permanent delete!")
            if st.button("Clear All Data", type="secondary"):
                if os.path.exists(DATA_FILE):
                    os.remove(DATA_FILE)
                st.session_state.clear()
                st.rerun()
        
        with col2:
            st.markdown("**📥 Backup**")
            if os.path.exists(DATA_FILE):
                with open(DATA_FILE, 'r', encoding='utf-8') as f:
                    data_json = f.read()
                st.download_button("Download Backup", data=data_json, file_name=f"finance_backup_{date.today()}.json", mime="application/json")
            else:
                st.caption("No data yet.")
        
        with col3:
            st.markdown("**🔍 Check Data**")
            if os.path.exists(DATA_FILE):
                st.caption(f"Size: {os.path.getsize(DATA_FILE) / 1024:.2f} KB")
                if st.button("View Raw Data"):
                    with open(DATA_FILE, 'r') as f:
                        st.json(json.load(f))

# =========================
# Link Accounts Page
# =========================
def page_link_accounts():
    topbar("🔗 Link Accounts")
    st.info("Simulation mode - no real bank APIs")

    with st.form("add_account", clear_on_submit=True):
        c1, c2, c3 = st.columns([2,1,1])
        with c1: name = st.text_input("Account name")
        with c2: a_type = st.selectbox("Type", ["Bank", "Credit Card", "E-Wallet", "Other"])
        with c3: currency = st.selectbox("Currency", ["USD", "CNY", "EUR"])

        c4, c5 = st.columns([1,2])
        with c4: balance = st.number_input("Balance", min_value=0.0, step=100.0)
        with c5: note = st.text_input("Note (optional)")

        if st.form_submit_button("➕ Add"):
            if not name:
                st.warning("Enter account name.")
            else:
                row = pd.DataFrame([{
                    "account_name": name, "account_type": a_type, "balance": balance,
                    "currency": currency, "note": note, "created_at": str(date.today())
                }])
                st.session_state.accounts_df = pd.concat([st.session_state.accounts_df, row], ignore_index=True)
                save_data()
                st.success("Added ✅")
                st.rerun()

    st.markdown("#### Linked Accounts")
    if st.session_state.accounts_df.empty:
        st.caption("No accounts yet.")
    else:
        st.dataframe(st.session_state.accounts_df, use_container_width=True)

# =========================
# Transactions Page
# =========================
def page_transactions():
    topbar("🧾 Transactions")
    st.caption("Convention: expenses are **positive**, income is **negative**")

    with st.sidebar:
        st.markdown("**📥 Import CSV**")
        up = st.file_uploader("Choose CSV", type=["csv"])
        if up:
            try:
                new_df = pd.read_csv(up)
                new_df["date"] = pd.to_datetime(new_df["date"]).dt.date
                new_df["amount"] = pd.to_numeric(new_df["amount"])
                st.session_state.df = new_df.copy()
                save_data()
                st.success("Imported ✅")
            except Exception as e:
                st.error(f"Failed: {e}")

        st.markdown("---")
        if not st.session_state.df.empty:
            st.download_button("Export CSV", data=st.session_state.df.to_csv(index=False).encode("utf-8"),
                              file_name="finance_data.csv", mime="text/csv")

    st.markdown("### 🧾 Quick Add")
    with st.form("add_txn", clear_on_submit=True):
        c1, c2, c3, c4 = st.columns(4)
        with c1: d = st.date_input("Date", value=date.today())
        with c2: ttype = st.selectbox("Type", ["Expense", "Income"])
        with c3:
            cat = st.selectbox("Category", get_all_categories() if ttype == "Expense" else INCOME_CATEGORIES)
        with c4: amt = st.number_input("Amount", min_value=0.0, step=1.0)
        c5, c6 = st.columns(2)
        with c5: merchant = st.text_input("Merchant (optional)")
        with c6: notes = st.text_input("Notes (optional)")

        if st.form_submit_button("➕ Add"):
            if amt == 0:
                st.warning("Amount cannot be 0.")
            else:
                signed = amt if ttype == "Expense" else -amt
                row = pd.DataFrame([{"date": d, "type": ttype, "category": cat, "amount": signed, "merchant": merchant, "notes": notes}])
                st.session_state.df = pd.concat([st.session_state.df, row], ignore_index=True)
                save_data()
                st.success("Added ✅")
                st.rerun()

    st.markdown("### Current Records")
    if st.session_state.df.empty:
        st.info("No transactions yet!")
    else:
        col1, col2 = st.columns([3, 1])
        with col2:
            sort_order = st.selectbox("Sort", ["Newest first", "Oldest first"], key="sort_txn")
        
        display_df = st.session_state.df.copy()
        display_df["date"] = pd.to_datetime(display_df["date"])
        display_df = display_df.sort_values("date", ascending=(sort_order == "Oldest first"))
        display_df["date"] = display_df["date"].dt.strftime('%Y-%m-%d')
        
        st.dataframe(display_df, use_container_width=True)
        
        total_expense = st.session_state.df[st.session_state.df["amount"] > 0]["amount"].sum()
        total_income = abs(st.session_state.df[st.session_state.df["amount"] < 0]["amount"].sum())
        net = total_income - total_expense
        
        col1, col2, col3 = st.columns(3)
        with col1:
            st.metric("Total Expenses", f"${total_expense:.2f}")
        with col2:
            st.metric("Total Income", f"${total_income:.2f}")
        with col3:
            st.metric("Net", f"${net:.2f}", delta=f"${net:.2f}")

# =========================
# Budgets Page
# =========================
def page_budgets():
    topbar("💸 Budgets")

    st.markdown("### Monthly Budget Settings")
    
    col1, col2 = st.columns([2, 1])
    with col1:
        total_budget = st.number_input("Total Monthly Budget ($)", min_value=0.0, step=100.0,
                                       value=float(st.session_state.budgets["total_monthly"]))
        st.session_state.budgets["total_monthly"] = total_budget
    
    with col2:
        if st.button("💾 Save", use_container_width=True):
            save_data()
            st.success("Saved ✅")

    st.markdown("---")
    
    st.markdown("### ➕ Manage Categories")
    
    tab1, tab2 = st.tabs(["Add Category", "Delete/Hide Categories"])
    
    with tab1:
        st.markdown("#### Add Custom Category")
        col1, col2 = st.columns([3, 1])
        with col1:
            new_category = st.text_input("Category Name", placeholder="e.g., Pet Care", key="new_cat_input")
        with col2:
            st.write("")
            st.write("")
            if st.button("➕ Add", use_container_width=True, type="primary"):
                if new_category and new_category.strip():
                    all_cats = get_all_categories()
                    if new_category not in all_cats:
                        st.session_state.custom_categories.append(new_category)
                        st.session_state.budgets["by_category"][new_category] = 0.0
                        save_data()
                        st.success(f"✅ Added '{new_category}'!")
                        st.rerun()
                    else:
                        st.warning("Category exists!")
                else:
                    st.warning("Enter a name.")
    
    with tab2:
        st.markdown("#### Delete/Hide Categories")
        
        all_visible = get_all_categories()
        
        if not all_visible:
            st.info("All hidden!")
        else:
            for cat in all_visible:
                with st.container(border=True):
                    col1, col2, col3 = st.columns([3, 1, 1])
                    with col1:
                        if cat in DEFAULT_CATEGORIES:
                            st.markdown(f"**📂 {cat}** (Default)")
                        else:
                            st.markdown(f"**📌 {cat}** (Custom)")
                        
                        if cat in st.session_state.budgets["by_category"]:
                            budget_val = st.session_state.budgets["by_category"][cat]
                            if budget_val > 0:
                                st.caption(f"Budget: ${budget_val:.2f}")
                    
                    with col2:
                        if cat not in DEFAULT_CATEGORIES:
                            if st.button("🗑️ Delete", key=f"del_cat_{cat}", type="secondary", use_container_width=True):
                                st.session_state.custom_categories.remove(cat)
                                if cat in st.session_state.budgets["by_category"]:
                                    del st.session_state.budgets["by_category"][cat]
                                save_data()
                                st.rerun()
                    
                    with col3:
                        if st.button("👁️ Hide", key=f"hide_cat_{cat}", type="secondary", use_container_width=True):
                            if "hidden_categories" not in st.session_state:
                                st.session_state.hidden_categories = []
                            st.session_state.hidden_categories.append(cat)
                            save_data()
                            st.rerun()
        
        if st.session_state.get("hidden_categories"):
            st.markdown("#### Hidden Categories")
            for cat in st.session_state.hidden_categories:
                with st.container(border=True):
                    col1, col2 = st.columns([4, 1])
                    with col1:
                        st.markdown(f"**🔒 {cat}**")
                    with col2:
                        if st.button("↩️ Restore", key=f"restore_{cat}", use_container_width=True):
                            st.session_state.hidden_categories.remove(cat)
                            save_data()
                            st.rerun()
    
    st.markdown("---")
    st.markdown("### Category Budgets")
    
    all_categories = get_all_categories()
    cols_per_row = 3
    
    for i in range(0, len(all_categories), cols_per_row):
        cols = st.columns(cols_per_row)
        for j, col in enumerate(cols):
            if i + j < len(all_categories):
                cat = all_categories[i + j]
                with col:
                    if cat not in st.session_state.budgets["by_category"]:
                        st.session_state.budgets["by_category"][cat] = 0.0
                    
                    st.session_state.budgets["by_category"][cat] = st.number_input(
                        f"{cat}", min_value=0.0, step=25.0,
                        value=float(st.session_state.budgets["by_category"].get(cat, 0.0)),
                        key=f"budget_{cat}"
                    )

    st.markdown("---")
    today_date = date.today()
    month_start = date(today_date.year, today_date.month, 1)
    month_end = month_start + relativedelta(months=1) - timedelta(days=1)

    df = st.session_state.df.copy()
    if not df.empty:
        df["date"] = pd.to_datetime(df["date"]).dt.date
        mdf = df[(df["date"] >= month_start) & (df["date"] <= month_end)]
    else:
        mdf = df

    total_spent = mdf[mdf["amount"] > 0]["amount"].sum() if not mdf.empty else 0.0

    st.markdown("### 📊 Budget Progress")
    
    col1, col2 = st.columns([2, 1])
    
    with col1:
        if total_budget > 0:
            progress = min(1.0, total_spent / total_budget)
            st.progress(progress)
            percentage = (total_spent / total_budget) * 100
            st.write(f"**${total_spent:.2f} / ${total_budget:.2f}** ({percentage:.1f}%)")
            
            if total_spent > total_budget:
                st.error(f"⚠️ Over by ${total_spent - total_budget:.2f}!")
            else:
                st.success(f"✅ ${total_budget - total_spent:.2f} remaining")
    
    with col2:
        st.metric("Spent", f"${total_spent:.2f}")
        st.metric("Budget", f"${total_budget:.2f}")

    st.markdown("### Category Progress")
    
    if not mdf.empty:
        exp = mdf[mdf["amount"] > 0]
        by_cat = exp.groupby("category")["amount"].sum().sort_values(ascending=False)
        
        for cat_name, spent in by_cat.items():
            limit = st.session_state.budgets["by_category"].get(cat_name, 0.0)
            
            with st.container(border=True):
                col1, col2, col3 = st.columns([2, 1, 1])
                
                with col1:
                    st.markdown(f"**{cat_name}**")
                    if limit > 0:
                        st.progress(min(1.0, spent / limit))
                
                with col2:
                    st.metric("Spent", f"${spent:.2f}")
                
                with col3:
                    if limit > 0:
                        st.metric("Budget", f"${limit:.2f}")
                        if spent > limit:
                            st.error(f"Over ${spent - limit:.2f}")
                    else:
                        st.caption("No limit")

# =========================
# Subscriptions Page
# =========================
def page_subscriptions():
    topbar("📝 Subscriptions")
    
    tab1, tab2, tab3 = st.tabs(["📋 My Subscriptions", "➕ Add Subscription", "🔍 Auto-Detected"])
    
    with tab1:
        st.markdown("### Your Subscriptions")
        
        subs_df = st.session_state.manual_subscriptions
        if subs_df.empty:
            st.info("No subscriptions. Add one in the 'Add Subscription' tab.")
        else:
            active = subs_df[subs_df["active"] == True].copy()
            inactive = subs_df[subs_df["active"] == False].copy()
            
            if not active.empty:
                st.markdown("#### ✅ Active")
                active["next_billing_date"] = pd.to_datetime(active["next_billing_date"]).dt.date
                
                if "start_date" in active.columns:
                    active["start_date"] = pd.to_datetime(active["start_date"]).dt.date
                
                for idx, row in active.iterrows():
                    with st.container(border=True):
                        col1, col2, col3 = st.columns([3, 2, 1])
                        
                        with col1:
                            st.markdown(f"**{row['name']}**")
                            st.caption(f"Category: {row['category']}")
                            if row['notes']:
                                st.caption(f"Notes: {row['notes']}")
                        
                        with col2:
                            st.write(f"💰 {row['currency']} {row['amount']:.2f}")
                            st.caption(f"📅 {row['billing_cycle']}")
                            
                            if row['billing_cycle'] == 'Monthly' and "start_date" in row and pd.notna(row.get('start_date')):
                                start = row['start_date']
                                today_date = date.today()
                                months_active = (today_date.year - start.year) * 12 + (today_date.month - start.month)
                                if months_active > 0:
                                    st.caption(f"⏱️ Active for {months_active} months")
                            
                            st.info(f"Next: {row['next_billing_date']}")
                        
                        with col3:
                            if st.button("🗑️", key=f"del_{idx}"):
                                st.session_state.manual_subscriptions = subs_df.drop(idx).reset_index(drop=True)
                                save_data()
                                st.rerun()
                            
                            if st.button("⏸️", key=f"pause_{idx}"):
                                st.session_state.manual_subscriptions.at[idx, "active"] = False
                                save_data()
                                st.rerun()
                
                st.markdown(f"**Total Monthly: ${active['amount'].sum():.2f}**")
            
            if not inactive.empty:
                st.markdown("#### ⏸️ Paused")
                for idx, row in inactive.iterrows():
                    with st.container(border=True):
                        col1, col2 = st.columns([4, 1])
                        with col1:
                            st.markdown(f"**{row['name']}** - {row['currency']} {row['amount']:.2f} / {row['billing_cycle']}")
                        with col2:
                            if st.button("▶️", key=f"resume_{idx}"):
                                st.session_state.manual_subscriptions.at[idx, "active"] = True
                                save_data()
                                st.rerun()
    
    with tab2:
        st.markdown("### Add Subscription")
        
        with st.form("add_sub", clear_on_submit=True):
            col1, col2 = st.columns(2)
            
            with col1:
                sub_name = st.text_input("Name*", placeholder="e.g., Netflix")
                sub_amount = st.number_input("Amount*", min_value=0.0, step=1.0)
                sub_currency = st.selectbox("Currency", ["USD", "CNY", "EUR"])
            
            with col2:
                sub_cycle = st.selectbox("Cycle*", ["Monthly", "Yearly", "Quarterly", "Weekly"])
                sub_start = st.date_input("Start Date*", value=date.today() - timedelta(days=180))
                sub_next = st.date_input("Next Billing*", value=date.today() + timedelta(days=30))
                sub_cat = st.selectbox("Category", get_all_categories())
            
            sub_notes = st.text_area("Notes (optional)")
            
            if st.form_submit_button("➕ Add"):
                if not sub_name or sub_amount <= 0:
                    st.error("Provide valid name and amount.")
                else:
                    new_sub = pd.DataFrame([{
                        "name": sub_name, "amount": sub_amount, "currency": sub_currency,
                        "billing_cycle": sub_cycle, "next_billing_date": sub_next, "start_date": sub_start,
                        "category": sub_cat, "notes": sub_notes, "active": True
                    }])
                    st.session_state.manual_subscriptions = pd.concat([st.session_state.manual_subscriptions, new_sub], ignore_index=True)
                    save_data()
                    st.success(f"✅ Added '{sub_name}'!")
                    st.rerun()
    
    with tab3:
        st.markdown("### Auto-Detected from Transactions")
        df = st.session_state.df.copy()
        subs = detect_subscriptions(df) if not df.empty else []
        
        if subs:
            st.success("Potential subscriptions detected:")
            st.caption("Same amount on same day each month")
            
            for item in subs:
                with st.container(border=True):
                    col1, col2 = st.columns([3, 1])
                    with col1:
                        st.markdown(f"**{item['merchant']}**")
                        st.caption(f"${item['mean_amount']:.2f} • {item['times']} times • Day {item['day_of_month']} each month")
                        st.caption(f"Last: {item['last_date']} • Next: {item['next_date']}")
                    with col2:
                        if st.button("➕ Add", key=f"add_detected_{item['merchant']}", use_container_width=True):
                            new_sub = pd.DataFrame([{
                                "name": item['merchant'], "amount": item['mean_amount'], "currency": "USD",
                                "billing_cycle": "Monthly", "next_billing_date": item['next_date'], "start_date": item['last_date'],
                                "category": "Other", "notes": "Auto-detected", "active": True
                            }])
                            st.session_state.manual_subscriptions = pd.concat([st.session_state.manual_subscriptions, new_sub], ignore_index=True)
                            save_data()
                            st.success(f"✅ Added '{item['merchant']}'!")
                            st.rerun()
        else:
            st.caption("No recurring payments detected.")

# =========================
# Alerts Page
# =========================
def page_alerts():
    topbar("🚨 Smart Alerts")
    
    st.markdown("### Unusual Spending Detection")
    
    df = st.session_state.df.copy()
    
    if df.empty:
        st.info("No data. Add transactions first.")
        return
    
    df["date"] = pd.to_datetime(df["date"]).dt.date
    
    col1, col2 = st.columns([3, 1])
    with col1:
        sensitivity = st.slider("Sensitivity (lower = more sensitive)", min_value=1.2, max_value=2.5, value=1.5, step=0.1)
    with col2:
        st.metric("Threshold", f"{sensitivity}x avg")
    
    anomalies = detect_spending_anomalies(df, threshold=sensitivity)
    
    # Filter out ignored anomalies
    ignored_list = st.session_state.get("ignored_anomalies", [])
    filtered_anomalies = []
    for anom in anomalies:
        # Create unique ID for this anomaly
        anom_id = f"{anom['date']}_{anom['merchant']}_{anom['amount']}"
        if anom_id not in ignored_list:
            filtered_anomalies.append(anom)
    
    if filtered_anomalies:
        st.error(f"⚠️ Found {len(filtered_anomalies)} unusual transaction(s)")
        
        for anom in filtered_anomalies:
            with st.container(border=True):
                col1, col2, col3, col4 = st.columns([2, 1, 1, 1])
                
                with col1:
                    st.markdown(f"**{anom['date']}** - {anom['category']}")
                    if anom['merchant']:
                        st.caption(f"Merchant: {anom['merchant']}")
                
                with col2:
                    st.metric("Amount", f"${anom['amount']:.2f}")
                    st.caption(f"Avg: ${anom['average']:.2f}")
                
                with col3:
                    st.error(f"🔺 {anom['percent_over']:.0f}% over")
                    st.caption(f"+${anom['diff']:.2f}")
                
                with col4:
                    anom_id = f"{anom['date']}_{anom['merchant']}_{anom['amount']}"
                    if st.button("🙈 Ignore", key=f"ignore_anom_{anom_id}", use_container_width=True):
                        if "ignored_anomalies" not in st.session_state:
                            st.session_state.ignored_anomalies = []
                        st.session_state.ignored_anomalies.append(anom_id)
                        save_data()
                        st.rerun()
    else:
        st.success("✅ No unusual spending!")
    
    # Show ignored anomalies with restore option
    if ignored_list:
        with st.expander(f"🙈 Ignored Unusual Spending ({len(ignored_list)})"):
            st.caption("These items have been ignored. Click restore to see them again.")
            for anom_id in ignored_list:
                with st.container(border=True):
                    col1, col2 = st.columns([4, 1])
                    with col1:
                        st.markdown(f"**{anom_id}**")
                    with col2:
                        if st.button("↩️ Restore", key=f"restore_anom_{anom_id}", use_container_width=True):
                            st.session_state.ignored_anomalies.remove(anom_id)
                            save_data()
                            st.rerun()
    
    st.markdown("---")
    st.markdown("### Unlisted Recurring Payments")
    
    unlisted = detect_unlisted_recurring(df)
    
    # Filter out ignored recurring payments
    ignored_recurring = st.session_state.get("ignored_recurring", [])
    filtered_unlisted = []
    for item in unlisted:
        if item['merchant'] not in ignored_recurring:
            filtered_unlisted.append(item)
    
    if filtered_unlisted:
        st.warning(f"⚠️ Found {len(filtered_unlisted)} potential unlisted subscription(s)")
        
        for item in filtered_unlisted:
            with st.container(border=True):
                col1, col2, col3, col4 = st.columns([2, 1, 1, 1])
                
                with col1:
                    st.markdown(f"**{item['merchant']}**")
                    st.caption(f"{item['frequency']} times • Day {item['day_of_month']} each month")
                    st.caption(f"Last: {item['last_date']} • Next: {item['next_expected']}")
                
                with col2:
                    st.metric("Amount", f"${item['amount']:.2f}")
                
                with col3:
                    if st.button("➕ Add to Subs", key=f"add_sub_{item['merchant']}", use_container_width=True):
                        goto("SUBSCRIPTIONS")
                
                with col4:
                    if st.button("🙈 Ignore", key=f"ignore_rec_{item['merchant']}", use_container_width=True):
                        if "ignored_recurring" not in st.session_state:
                            st.session_state.ignored_recurring = []
                        st.session_state.ignored_recurring.append(item['merchant'])
                        save_data()
                        st.rerun()
    else:
        st.success("✅ No unlisted recurring payments!")
    
    # Show ignored recurring with restore option
    if ignored_recurring:
        with st.expander(f"🙈 Ignored Recurring Payments ({len(ignored_recurring)})"):
            st.caption("These merchants have been ignored. Click restore to see them again.")
            for merchant in ignored_recurring:
                with st.container(border=True):
                    col1, col2 = st.columns([4, 1])
                    with col1:
                        st.markdown(f"**{merchant}**")
                    with col2:
                        if st.button("↩️ Restore", key=f"restore_rec_{merchant}", use_container_width=True):
                            st.session_state.ignored_recurring.remove(merchant)
                            save_data()
                            st.rerun()
    
    st.markdown("---")
    st.markdown("### 💡 Summary")
    
    if filtered_anomalies or filtered_unlisted:
        col1, col2 = st.columns(2)
        with col1:
            if filtered_anomalies:
                total = sum([a['amount'] for a in filtered_anomalies])
                st.metric("Total Unusual", f"${total:.2f}")
        with col2:
            if filtered_unlisted:
                total = sum([u['amount'] for u in filtered_unlisted]) * len(filtered_unlisted)
                st.metric("Est. Unlisted Monthly", f"${total:.2f}")
    else:
        st.info("All alerts cleared or ignored! 👍")

# =========================
# Analytics Page
# =========================
def page_analytics():
    topbar("📊 Analytics")

    df = st.session_state.df.copy()
    if df.empty:
        st.info("No data. Add transactions first.")
        return
    
    df["date"] = pd.to_datetime(df["date"]).dt.date
    df_temp = df.copy()
    df_temp["year_month"] = pd.to_datetime(df_temp["date"]).dt.to_period('M')
    available_months = sorted(df_temp["year_month"].unique(), reverse=True)
    
    if not available_months:
        st.info("No data.")
        return
    
    month_options = {str(m): m.strftime('%B %Y') for m in available_months}
    
    st.markdown("### Select Month and Chart")
    
    col1, col2 = st.columns(2)
    
    with col1:
        selected_key = st.selectbox("Month:", list(month_options.keys()), format_func=lambda x: month_options[x])
        selected_month = pd.Period(selected_key)
    
    with col2:
        chart_type = st.selectbox("Chart:", ["-- Select --", "Category Pie", "Daily Spend", "Budget vs Actual"])
    
    start = selected_month.to_timestamp().date()
    end = (selected_month + 1).to_timestamp().date() - timedelta(days=1)
    mdf = df[(df["date"] >= start) & (df["date"] <= end)]
    
    if chart_type == "-- Select --":
        st.info("👆 Select month and chart type")
        return
    
    st.markdown("---")
    
    if chart_type == "Category Pie":
        st.subheader(f"📊 Category Share - {month_options[selected_key]}")
        exp = mdf[mdf["amount"] > 0]
        if exp.empty:
            st.caption("No expenses.")
        else:
            pie = exp.groupby("category")["amount"].sum().reset_index()
            pie = pie.sort_values("amount", ascending=False)
            
            fig, ax = plt.subplots(figsize=(12, 10))
            total = pie["amount"].sum()
            pie["percent"] = (pie["amount"] / total * 100)
            
            wedges, texts, autotexts = ax.pie(
                pie["amount"], labels=None,
                autopct=lambda pct: f'{pct:.1f}%' if pct > 3 else '',
                startangle=90, colors=plt.cm.Set3(range(len(pie))),
                textprops={'fontsize': 11, 'weight': 'bold'}, pctdistance=0.85
            )
            
            legend_labels = [f"{row['category']}: ${row['amount']:.0f} ({row['percent']:.1f}%)" for _, row in pie.iterrows()]
            ax.legend(wedges, legend_labels, title="Categories", loc="center left", bbox_to_anchor=(1, 0, 0.5, 1), fontsize=9)
            ax.axis('equal')
            plt.tight_layout()
            st.pyplot(fig)
            plt.close()
            
            st.markdown("**Top 5:**")
            for idx, row in pie.head(5).iterrows():
                st.write(f"- {row['category']}: ${row['amount']:.2f} ({row['percent']:.1f}%)")
            
            col1, col2 = st.columns(2)
            with col1:
                st.metric("Total", f"${pie['amount'].sum():.2f}")
            with col2:
                st.metric("Transactions", f"{len(exp)}")

    elif chart_type == "Daily Spend":
        st.subheader(f"📅 Daily Spending - {month_options[selected_key]}")
        exp = mdf[mdf["amount"] > 0]
        if exp.empty:
            st.caption("No expenses.")
        else:
            daily = exp.groupby("date")["amount"].sum().reindex(pd.date_range(start, end), fill_value=0.0)
            
            fig, ax = plt.subplots(figsize=(14, 6))
            bars = ax.bar(daily.index, daily.values, color='steelblue', alpha=0.7)
            
            for i, (dt, val) in enumerate(daily.items()):
                if val > 0:
                    bars[i].set_color('coral')
            
            ax.set_xlabel("Date", fontsize=12)
            ax.set_ylabel("Amount ($)", fontsize=12)
            ax.set_title(f"Daily Spending - {month_options[selected_key]}", fontsize=14, fontweight='bold')
            ax.grid(True, alpha=0.3, axis='y')
            
            ax.tick_params(axis='x', rotation=45)
            step = max(1, len(daily) // 10)
            ax.set_xticks(daily.index[::step])
            ax.set_xticklabels([d.strftime('%m-%d') for d in daily.index[::step]])
            
            avg = daily[daily > 0].mean()
            if not np.isnan(avg):
                ax.axhline(y=avg, color='green', linestyle='--', linewidth=2, label=f'Avg: ${avg:.2f}')
                ax.legend()
            
            plt.tight_layout()
            st.pyplot(fig)
            plt.close()
            
            col1, col2, col3, col4 = st.columns(4)
            with col1:
                st.metric("Total", f"${daily.sum():.2f}")
            with col2:
                st.metric("Days w/ Spending", f"{(daily > 0).sum()}")
            with col3:
                st.metric("Avg/Day", f"${avg:.2f}" if not np.isnan(avg) else "N/A")
            with col4:
                st.metric("Highest", f"${daily.max():.2f}")

    elif chart_type == "Budget vs Actual":
        st.subheader(f"💰 Budget vs Actual - {month_options[selected_key]}")
        exp = mdf[mdf["amount"] > 0]
        if exp.empty:
            st.caption("No expenses.")
        else:
            actual = exp.groupby("category")["amount"].sum()
            budgets = st.session_state.budgets["by_category"]
            
            comp_data = []
            for cat in get_all_categories():
                budget = budgets.get(cat, 0.0)
                spent = actual.get(cat, 0.0)
                if budget > 0 or spent > 0:
                    comp_data.append({
                        "Category": cat, "Budget": budget, "Actual": spent,
                        "Difference": budget - spent,
                        "Percent": (spent / budget * 100) if budget > 0 else 0
                    })
            
            if comp_data:
                comp_df = pd.DataFrame(comp_data).sort_values("Actual", ascending=False)
                
                fig, ax = plt.subplots(figsize=(12, max(6, len(comp_df) * 0.4)))
                
                x = range(len(comp_df))
                width = 0.35
                
                ax.barh([i - width/2 for i in x], comp_df["Budget"], width, label='Budget', color='lightblue', alpha=0.8)
                ax.barh([i + width/2 for i in x], comp_df["Actual"], width, label='Actual', color='coral', alpha=0.8)
                
                ax.set_ylabel("Category", fontsize=12)
                ax.set_xlabel("Amount ($)", fontsize=12)
                ax.set_title(f"Budget vs Actual - {month_options[selected_key]}", fontsize=14, fontweight='bold')
                ax.set_yticks(x)
                ax.set_yticklabels(comp_df["Category"], fontsize=9)
                ax.legend(fontsize=11)
                ax.grid(True, alpha=0.3, axis='x')
                
                plt.tight_layout()
                st.pyplot(fig)
                plt.close()
                
                st.markdown("**Details:**")
                display = comp_df.copy()
                display["Budget"] = display["Budget"].apply(lambda x: f"${x:.2f}")
                display["Actual"] = display["Actual"].apply(lambda x: f"${x:.2f}")
                display["Difference"] = display["Difference"].apply(lambda x: f"${x:.2f}")
                display["Percent"] = display["Percent"].apply(lambda x: f"{x:.1f}%")
                st.dataframe(display, use_container_width=True)
                
                over_budget = comp_df[comp_df["Difference"] < 0]
                if not over_budget.empty:
                    st.error("⚠️ **Over Budget:**")
                    for _, row in over_budget.iterrows():
                        st.write(f"- **{row['Category']}**: Over ${abs(row['Difference']):.2f} ({row['Percent']:.1f}%)")

# =========================
# Router
# =========================
route = st.session_state.page
if route == "HOME": page_home()
elif route == "LINK_ACCOUNTS": page_link_accounts()
elif route == "TRANSACTIONS": page_transactions()
elif route == "BUDGETS": page_budgets()
elif route == "SUBSCRIPTIONS": page_subscriptions()
elif route == "ALERTS": page_alerts()
elif route == "ANALYTICS": page_analytics()
