"""Orchestrate staging, marts, quality checks, alerts, and exports."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import duckdb
import yaml


QUALITY_QUERIES = {
    "unique_loan_deal_id": """
        SELECT COUNT(*) FROM (
          SELECT deal_id FROM raw_loans GROUP BY deal_id HAVING COUNT(*) > 1
        )
    """,
    "unique_performance_grain": """
        SELECT COUNT(*) FROM (
          SELECT deal_id, snapshot_date FROM raw_performance
          GROUP BY deal_id, snapshot_date HAVING COUNT(*) > 1
        )
    """,
    "performance_has_parent_loan": """
        SELECT COUNT(*) FROM raw_performance p
        LEFT JOIN raw_loans l USING (deal_id) WHERE l.deal_id IS NULL
    """,
    "non_negative_financial_values": """
        SELECT COUNT(*) FROM raw_performance
        WHERE outstanding_receivable < 0 OR write_off_amount < 0 OR payment_amount < 0
    """,
}


def _json_default(value: Any) -> str:
    return value.isoformat() if hasattr(value, "isoformat") else str(value)


def _read_thresholds(path: str | Path) -> dict[str, dict[str, float]]:
    payload = yaml.safe_load(Path(path).read_text(encoding="utf-8"))
    return payload.get("alerts", {})


def _quality_results(connection: duckdb.DuckDBPyConnection) -> list[dict[str, Any]]:
    results = []
    for name, query in QUALITY_QUERIES.items():
        failures = int(connection.execute(query).fetchone()[0])
        results.append({"name": name, "passed": failures == 0, "failures": failures})
    return results


def _alert_results(metrics: dict[str, Any], thresholds: dict[str, dict[str, float]]) -> list[dict[str, Any]]:
    alerts = []
    for metric, levels in thresholds.items():
        value = float(metrics.get(metric) or 0)
        critical = float(levels["critical"])
        warning = float(levels["warning"])
        status = "critical" if value >= critical else "warning" if value >= warning else "healthy"
        alerts.append({
            "metric": metric,
            "value": value,
            "status": status,
            "warning_threshold": warning,
            "critical_threshold": critical,
        })
    return alerts


def run_pipeline(
    data_dir: str | Path,
    output_dir: str | Path,
    sql_dir: str | Path | None = None,
    thresholds_path: str | Path | None = None,
) -> dict[str, Any]:
    """Build monitoring marts and return the run summary."""
    project_root = Path(__file__).resolve().parents[2]
    data = Path(data_dir).resolve()
    output = Path(output_dir).resolve()
    sql = Path(sql_dir or project_root / "sql")
    thresholds_file = Path(thresholds_path or project_root / "config" / "thresholds.yaml")
    loans = data / "loans.parquet"
    performance = data / "performance.parquet"
    for required in (loans, performance):
        if not required.exists():
            raise FileNotFoundError(f"Required source not found: {required}")
    output.mkdir(parents=True, exist_ok=True)
    database_path = output / "risk_monitoring.duckdb"
    connection = duckdb.connect(str(database_path))
    loan_source = str(loans).replace("'", "''")
    performance_source = str(performance).replace("'", "''")
    connection.execute(f"CREATE OR REPLACE VIEW raw_loans AS SELECT * FROM read_parquet('{loan_source}')")
    connection.execute(f"CREATE OR REPLACE VIEW raw_performance AS SELECT * FROM read_parquet('{performance_source}')")
    quality = _quality_results(connection)
    if not all(check["passed"] for check in quality):
        connection.close()
        raise ValueError(f"Source quality checks failed: {quality}")
    for sql_file in sorted(sql.glob("*.sql")):
        connection.execute(sql_file.read_text(encoding="utf-8"))
    cursor = connection.execute("SELECT * FROM mart_portfolio_monthly ORDER BY snapshot_date DESC LIMIT 1")
    columns = [column[0] for column in cursor.description]
    latest = dict(zip(columns, cursor.fetchone()))
    alerts = _alert_results(latest, _read_thresholds(thresholds_file))
    marts = ["mart_portfolio_monthly", "mart_vintage", "mart_risk_segments"]
    for mart in marts:
        target = str((output / f"{mart}.parquet").resolve()).replace("'", "''")
        connection.execute(f"COPY {mart} TO '{target}' (FORMAT PARQUET, COMPRESSION ZSTD)")
    row_counts = {
        mart: int(connection.execute(f"SELECT COUNT(*) FROM {mart}").fetchone()[0])
        for mart in marts
    }
    connection.close()
    summary = {
        "status": "success",
        "database": str(database_path),
        "quality_checks": quality,
        "latest_portfolio_metrics": latest,
        "alerts": alerts,
        "mart_row_counts": row_counts,
    }
    (output / "run-summary.json").write_text(
        json.dumps(summary, indent=2, default=_json_default), encoding="utf-8"
    )
    lines = [
        "# Loan Risk Monitoring Summary", "",
        f"Latest snapshot: **{latest['snapshot_date']}**", "",
        "| Metric | Value | Status |", "|---|---:|---|",
    ]
    for alert in alerts:
        lines.append(f"| {alert['metric']} | {alert['value']:.2%} | {alert['status'].upper()} |")
    lines += ["", "## Data quality", ""]
    lines.extend(f"- {'PASS' if item['passed'] else 'FAIL'}: {item['name']}" for item in quality)
    (output / "run-summary.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    return summary

