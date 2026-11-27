from benchmarks.evaluate_rqs import run_evaluation, format_markdown_report


def test_rq1_rq2_rq3_evaluation_pipeline():
    results = run_evaluation(stream_events=10, batch_size=10)

    rq1 = results["rq1_streaming_performance"]
    assert rq1["stream_events"] == 10
    assert rq1["batch_events"] == 10
    assert rq1["stream_throughput_eps"] > 0
    assert rq1["stream_latency_ms"]["p95"] >= rq1["stream_latency_ms"]["p50"]

    rq2 = results["rq2_credit_risk_sensitivity"]
    assert rq2["stress_differentiation_verified"] is True
    assert rq2["normal_vs_drought_score_delta"] > 0
    assert rq2["credit_limit_reduction_kes"] > 0

    rq3 = results["rq3_rag_retrieval_accuracy"]
    assert rq3["total_queries"] == 6
    assert rq3["top1_accuracy"] >= 0.8
    assert rq3["hit_at_2"] == 1.0
    assert rq3["mrr"] >= 0.85

    report = format_markdown_report(results)
    assert "RQ1:" in report
    assert "RQ2:" in report
    assert "RQ3:" in report
