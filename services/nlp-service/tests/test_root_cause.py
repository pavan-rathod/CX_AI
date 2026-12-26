import sys, os 
sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))

from models.root_cause.root_cause_engine import RootCauseEngine

def test_payment_issue():
    engine = RootCauseEngine()
    result = engine.analyze("Payment failed three times but money was deducted.")
    assert result["department"] == "Payments"
    assert result["severity"] in ["HIGH", "CRITICAL"]
    assert result["intent"] == "complaint"

def test_delivery_issue():
    engine = RootCauseEngine()
    result = engine.analyze("My delivery is delayed for 10 days. No tracking update.")
    assert result["department"] == "Logistics"

def test_severity_critical():
    engine = RootCauseEngine()
    result = engine.analyze("This is fraud! Unauthorized charges on my account!")
    assert result["severity"] == "CRITICAL"

def test_result_schema():
    engine = RootCauseEngine()
    result = engine.analyze("The app crashed during checkout.")
    required = ["root_cause","department","severity","intent","entities","topics","aspects"]
    for k in required:
        assert k in result, f"Missing key: {k}"

def test_aspect_extraction():
    engine = RootCauseEngine()
    result = engine.analyze("The payment failed again. App is broken.")
    # Should detect aspects 
    assert isinstance(result["aspects"], list)

    