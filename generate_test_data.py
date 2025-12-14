import json
import random
from datetime import datetime, timedelta, date
from dateutil.relativedelta import relativedelta

# 生成过去3个月的随机日期
def random_date(start_days_ago=90, end_days_ago=0):
    days_ago = random.randint(end_days_ago, start_days_ago)
    return (datetime.now() - timedelta(days=days_ago)).strftime('%Y-%m-%d')

# 生成交易记录 - 控制总月开销在$2000左右
transactions = []

# 各类别的商家和金额范围 (USD) - 简化版
transaction_templates = [
    {"category": "Food & Dining", "merchants": ["McDonald's", "Starbucks", "Subway", "Local Restaurant", "Uber Eats", "DoorDash"], "range": (8, 35), "frequency": 25},
    {"category": "Shopping", "merchants": ["Amazon", "Target", "Walmart", "H&M", "CVS"], "range": (20, 120), "frequency": 12},
    {"category": "Entertainment", "merchants": ["Cinema", "Concert", "Bar", "Game Night", "Museum"], "range": (15, 80), "frequency": 10},
    {"category": "Transportation", "merchants": ["Metro", "Uber", "Lyft", "Gas Station", "Bus"], "range": (5, 30), "frequency": 15},
    {"category": "Education", "merchants": ["Bookstore", "Course Fee", "Amazon Books", "Library"], "range": (20, 150), "frequency": 5},
    {"category": "Fitness", "merchants": ["Sports Store", "Yoga Class", "Running Gear"], "range": (30, 100), "frequency": 4},
    {"category": "Rent & Utilities", "merchants": ["Landlord", "Electric Company", "Water Bill", "Internet Provider", "Phone Bill"], "range": (50, 1200), "frequency": 5},
    {"category": "Other", "merchants": ["Miscellaneous", "Various", "Random"], "range": (10, 60), "frequency": 8},
]

# 生成常规交易记录
for template in transaction_templates:
    for _ in range(template["frequency"]):
        amount = round(random.uniform(*template["range"]), 2)
        transactions.append({
            "date": random_date(),
            "type": "Expense",
            "category": template["category"],
            "amount": amount,
            "merchant": random.choice(template["merchants"]),
            "notes": random.choice(["", "", "", "Regular expense", "Monthly bill", ""])
        })

# *** 重要：添加未列入的重复支出（每月同一天，同样金额）***
# 这些不在订阅列表中，会被检测出来
recurring_charges = [
    {"merchant": "Planet Fitness", "amount": 24.99, "day": 5},
    {"merchant": "Hulu", "amount": 7.99, "day": 12},
    {"merchant": "Dropbox Plus", "amount": 11.99, "day": 20}
]

for charge in recurring_charges:
    # Add 3-4 occurrences over the past months
    for i in range(random.randint(3, 4)):
        # Go back i months
        target_date = datetime.now() - relativedelta(months=i)
        try:
            charge_date = date(target_date.year, target_date.month, charge["day"])
        except ValueError:
            # Handle months with fewer days
            charge_date = date(target_date.year, target_date.month, min(charge["day"], 28))
        
        transactions.append({
            "date": charge_date.strftime('%Y-%m-%d'),
            "type": "Expense",
            "category": "Other",
            "amount": charge["amount"],
            "merchant": charge["merchant"],
            "notes": ""
        })

# *** 添加异常交易（用于测试异常检测）***
anomalous_transactions = [
    {"date": random_date(30, 0), "category": "Shopping", "amount": 380.50, "merchant": "Whole Foods", "notes": "Party supplies"},
    {"date": random_date(60, 30), "category": "Food & Dining", "amount": 180.00, "merchant": "Fancy Restaurant", "notes": "Birthday dinner"},
    {"date": random_date(20, 0), "category": "Entertainment", "amount": 250.00, "merchant": "Concert Tickets", "notes": "Special event"},
]

for anom in anomalous_transactions:
    transactions.append({
        "date": anom["date"],
        "type": "Expense",
        "category": anom["category"],
        "amount": anom["amount"],
        "merchant": anom["merchant"],
        "notes": anom["notes"]
    })

# 生成收入记录
income_templates = [
    {"category": "Salary / Internship", "sources": ["Part-time Job", "Internship", "Freelance"], "range": (800, 1500)},
    {"category": "Scholarship / Grant", "sources": ["University Scholarship", "Research Grant"], "range": (500, 1200)},
    {"category": "Allowance / Family", "sources": ["Parents", "Family Support"], "range": (400, 800)},
    {"category": "Other Income", "sources": ["Freelance", "Tutoring", "Online Sales"], "range": (100, 400)},
]

for i in range(20):
    template = random.choice(income_templates)
    amount = -round(random.uniform(*template["range"]), 2)  # 收入是负数
    
    transactions.append({
        "date": random_date(),
        "type": "Income",
        "category": template["category"],
        "amount": amount,
        "merchant": random.choice(template["sources"]),
        "notes": random.choice(["", "Monthly income", "Extra income", ""])
    })

# 生成账户数据 (USD)
accounts = [
    {
        "account_name": "Chase Checking",
        "account_type": "Bank",
        "balance": 3250.50,
        "currency": "USD",
        "note": "Main checking account",
        "created_at": "2024-09-01"
    },
    {
        "account_name": "Discover Credit Card",
        "account_type": "Credit Card",
        "balance": 850.00,
        "currency": "USD",
        "note": "Credit limit: $5,000",
        "created_at": "2024-09-15"
    },
    {
        "account_name": "Venmo",
        "account_type": "E-Wallet",
        "balance": 245.80,
        "currency": "USD",
        "note": "For quick payments",
        "created_at": "2024-10-01"
    },
    {
        "account_name": "PayPal",
        "account_type": "E-Wallet",
        "balance": 567.30,
        "currency": "USD",
        "note": "Online payments",
        "created_at": "2024-10-01"
    }
]

# 生成预算数据 (USD, 月预算约$2000) - 简化类别
budgets = {
    "total_monthly": 2000.0,
    "by_category": {
        "Food & Dining": 500.0,
        "Shopping": 300.0,
        "Entertainment": 200.0,
        "Transportation": 200.0,
        "Education": 150.0,
        "Fitness": 150.0,
        "Rent & Utilities": 0.0,
        "Other": 200.0
    }
}

# 生成订阅数据 (USD, 所有 next_billing_date 都是未来日期)
# 注意：不包括 Planet Fitness, Hulu, Dropbox - 它们会被检测为未列入订阅
subscriptions = [
    {
        "name": "Netflix Premium",
        "amount": 15.99,
        "currency": "USD",
        "billing_cycle": "Monthly",
        "next_billing_date": (date.today() + timedelta(days=10)).strftime('%Y-%m-%d'),
        "start_date": "2023-06-15",
        "category": "Entertainment",
        "notes": "Family plan",
        "active": True
    },
    {
        "name": "Spotify Student",
        "amount": 5.99,
        "currency": "USD",
        "billing_cycle": "Monthly",
        "next_billing_date": (date.today() + timedelta(days=15)).strftime('%Y-%m-%d'),
        "start_date": "2024-03-01",
        "category": "Entertainment",
        "notes": "Student discount",
        "active": True
    },
    {
        "name": "iCloud+ 200GB",
        "amount": 2.99,
        "currency": "USD",
        "billing_cycle": "Monthly",
        "next_billing_date": (date.today() + timedelta(days=20)).strftime('%Y-%m-%d'),
        "start_date": "2023-09-20",
        "category": "Other",
        "notes": "Photo storage",
        "active": True
    },
    {
        "name": "Adobe Creative Cloud",
        "amount": 54.99,
        "currency": "USD",
        "billing_cycle": "Monthly",
        "next_billing_date": (date.today() + timedelta(days=5)).strftime('%Y-%m-%d'),
        "start_date": "2024-01-10",
        "category": "Education",
        "notes": "For design",
        "active": True
    },
    {
        "name": "LA Fitness",
        "amount": 49.99,
        "currency": "USD",
        "billing_cycle": "Monthly",
        "next_billing_date": (date.today() + timedelta(days=25)).strftime('%Y-%m-%d'),
        "start_date": "2024-07-01",
        "category": "Fitness",
        "notes": "24-hour access",
        "active": True
    },
    {
        "name": "Amazon Prime Student",
        "amount": 7.49,
        "currency": "USD",
        "billing_cycle": "Monthly",
        "next_billing_date": (date.today() + timedelta(days=12)).strftime('%Y-%m-%d'),
        "start_date": "2024-08-01",
        "category": "Shopping",
        "notes": "Free shipping",
        "active": True
    }
]

# 生成聊天历史
chat_history = [
    ["user", "How much have I spent this month?"],
    ["assistant", "Based on your recent transactions, you've spent approximately $1,850 this month so far."],
    ["user", "What are my biggest spending categories?"],
    ["assistant", "Your top spending categories are: Food & Dining (35%), Entertainment (18%), and Transportation (12%)."]
]

# 组合所有数据
data = {
    "transactions": transactions,
    "accounts": accounts,
    "budgets": budgets,
    "subscriptions": subscriptions,
    "chat_history": chat_history
}

# 保存到文件
with open('finance_data.json', 'w', encoding='utf-8') as f:
    json.dump(data, f, ensure_ascii=False, indent=2)

print("✅ Test data generated successfully!")
print(f"📊 Created {len(transactions)} transactions (including recurring charges and anomalies)")
print(f"🏦 Created {len(accounts)} accounts")
print(f"💰 Created budget with ${budgets['total_monthly']:.2f} monthly total")
print(f"📝 Created {len(subscriptions)} subscriptions")
print(f"💵 All amounts in USD")
print(f"\n🔁 Added 3 unlisted recurring charges for detection testing:")
print("   - Planet Fitness ($24.99 on day 5 each month)")
print("   - Hulu ($7.99 on day 12 each month)")
print("   - Dropbox Plus ($11.99 on day 20 each month)")
print(f"\n🚨 Added 3 anomalous transactions for unusual spending detection:")
print("   - Whole Foods: $380.50 (Shopping)")
print("   - Fancy Restaurant: $180.00 (Food & Dining)")
print("   - Concert Tickets: $250.00 (Entertainment)")
print("\n📁 File saved as: finance_data.json")
print("🔧 To use:")
print("   1. Delete old finance_data.json: rm finance_data.json")
print("   2. Run: python generate_test_data.py")
print("   3. Restart Streamlit: streamlit run app.py")
