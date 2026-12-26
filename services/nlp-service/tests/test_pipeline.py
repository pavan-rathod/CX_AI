import sys, os 
sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))

from processors.nlp_pipeline import NLPPipeline

def test_full_pipeline():
    pipeline = NLPPipeline()
    result = pipeline.process(
        feedback_id = "test-001",
        raw_text = "Payment failed three times but money was deducted. Very frustrated!",
        tenant_id = "tenant-abc",
        source = "api",
    )
    assert result["feedback_id"] == "test-001"
    assert result["sentiment_label"] in ["POSITIVE","NEGATIVE","NEUTRAL"]
    assert result["emotion"] is not None
    assert result["department"] is not None
    assert result["severity"] in ["LOW","MEDIUM","HIGH","CRITICAL"]
    assert result["status"] == "processed"

def test_pipeline_batch():
    pipeline = NLPPipeline()
    items = [
        {"feedback_id":"b-001","text":"Great service! Very happy."},
        {"feedback_id":"b-002","text":"My refund was not processed after 30 days."},
    ]
    results = pipeline.process_batch(items)
    assert len(results) == 2 
    assert results[0]["feedback_id"] == "b-001"
    assert results[1]["feedback_id"] == "b-002"

def test_pipeline_empty_text():
    pipeline = NLPPipeline()
    result = pipeline.process(feedback_id="empty", raw_text="")
    assert result["status"] == "failed"

def test_pipeline_timing():
    import time
    pipeline = NLPPipeline()
    start = time.time()
    pipeline.process("t-001", "The login page is broken and I cannot access my account.")
    elapsed = time.time() - start
    # Should complete in under 10s even in stub mode 
    assert elapsed < 10, f"Pipeline took too long: {elapsed:.2f}s"


    