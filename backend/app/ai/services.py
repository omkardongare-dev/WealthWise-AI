from collections import defaultdict
from statistics import mean
from datetime import date
from sqlalchemy.orm import Session
from app.models import Transaction, Budget, Goal, Investment

CATEGORY_KEYWORDS = {
    "Food & Dining": ["swiggy", "zomato", "restaurant", "cafe", "food"],
    "Transport": ["uber", "ola", "fuel", "petrol", "metro", "bus"],
    "Shopping": ["amazon", "flipkart", "mall", "shopping"],
    "Bills & Utilities": ["electricity", "water", "internet", "mobile", "recharge"],
    "Healthcare": ["hospital", "pharmacy", "medicine", "doctor"],
    "Entertainment": ["movie", "netflix", "spotify", "game"],
}

def categorize_transaction(description: str) -> dict:
    text = description.lower()
    for category, words in CATEGORY_KEYWORDS.items():
        if any(word in text for word in words):
            return {"category": category, "confidence": 0.72, "method": "keyword_baseline"}
    return {"category": "Other", "confidence": 0.35, "method": "fallback"}

def anomaly_check(amount: float, recent_amounts: list[float]) -> dict:
    if len(recent_amounts) < 5:
        return {"is_anomaly": False, "risk": "insufficient_history", "score": None}
    avg = mean(recent_amounts)
    ratio = amount / max(avg, 1)
    flagged = ratio >= 3.0
    return {"is_anomaly": flagged, "risk": "high" if flagged else "normal", "score": round(min(ratio / 3, 1), 2)}

def expense_forecast(db: Session, user_id: int) -> dict:
    rows = db.query(Transaction).filter(Transaction.user_id == user_id, Transaction.kind == "expense").order_by(Transaction.transaction_date.desc()).limit(6).all()
    if not rows:
        return {"next_month_estimate": 0, "method": "no_history"}
    monthly = defaultdict(float)
    for row in rows:
        monthly[row.transaction_date.strftime("%Y-%m")] += row.amount
    values = list(monthly.values())
    estimate = mean(values)
    return {"next_month_estimate": round(estimate, 2), "method": "moving_average_baseline", "months_observed": len(values)}

def financial_health(db: Session, user_id: int) -> dict:
    rows = db.query(Transaction).filter(Transaction.user_id == user_id).all()
    income = sum(x.amount for x in rows if x.kind == "income")
    expense = sum(x.amount for x in rows if x.kind == "expense")
    savings_rate = max(0, (income - expense) / income) if income else 0
    goals = db.query(Goal).filter(Goal.user_id == user_id).all()
    goal_progress = mean([min(g.saved_amount / g.target_amount, 1) for g in goals]) if goals else 0.5
    score = round(min(100, max(0, savings_rate * 65 + goal_progress * 20 + (15 if income > 0 else 0))))
    return {"score": score, "savings_rate": round(savings_rate * 100, 1), "income_total": round(income, 2), "expense_total": round(expense, 2), "method": "transparent_weighted_baseline"}
