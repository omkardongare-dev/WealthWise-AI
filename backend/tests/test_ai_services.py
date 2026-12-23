from app.ai.services import categorize_transaction, anomaly_check

def test_categorize_food():
    assert categorize_transaction("Swiggy dinner")["category"] == "Food & Dining"

def test_anomaly_needs_history():
    assert anomaly_check(1000, [100, 120])["risk"] == "insufficient_history"
