from pathlib import Path

import duckdb

from loan_risk_pipeline.pipeline import run_pipeline
from loan_risk_pipeline.sample import generate_sample


def test_pipeline_builds_expected_marts(tmp_path: Path) -> None:
    data = tmp_path / "data"
    output = tmp_path / "output"
    generate_sample(data)
    summary = run_pipeline(data, output)
    assert summary["status"] == "success"
    assert all(check["passed"] for check in summary["quality_checks"])
    assert summary["mart_row_counts"]["mart_portfolio_monthly"] == 3
    assert (output / "run-summary.json").exists()
    assert (output / "mart_vintage.parquet").exists()


def test_write_off_metrics_and_segments(tmp_path: Path) -> None:
    data = tmp_path / "data"
    output = tmp_path / "output"
    generate_sample(data)
    summary = run_pipeline(data, output)
    latest = summary["latest_portfolio_metrics"]
    assert latest["write_off_units"] == 1
    assert latest["write_off_amount"] == 33000.0
    connection = duckdb.connect(str(output / "risk_monitoring.duckdb"), read_only=True)
    segments = connection.execute(
        "SELECT COUNT(*) FROM mart_risk_segments WHERE business_location = 'Home-Based'"
    ).fetchone()[0]
    connection.close()
    assert segments > 0

