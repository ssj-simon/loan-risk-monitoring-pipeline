"""Create deterministic synthetic lending data for the demo pipeline."""

from __future__ import annotations

from datetime import date
from pathlib import Path

import duckdb


def generate_sample(output_dir: str | Path) -> tuple[Path, Path]:
    output = Path(output_dir)
    output.mkdir(parents=True, exist_ok=True)
    loans_path = output / "loans.parquet"
    performance_path = output / "performance.parquet"
    loans = [
        (1, date(2025, 7, 12), 60000.0, 710, "Retail", False, 2100.0),
        (2, date(2025, 8, 5), 45000.0, 650, "Construction", True, 1800.0),
        (3, date(2025, 10, 17), 80000.0, 690, "Healthcare", False, 2600.0),
        (4, date(2025, 11, 3), 35000.0, 560, "Transportation", True, 0.0),
        (5, date(2026, 1, 9), 100000.0, 735, "Professional Services", False, 3200.0),
        (6, date(2026, 1, 22), 50000.0, 590, "Retail", True, 1600.0),
        (7, date(2026, 3, 6), 75000.0, 675, "Food Services", True, 0.0),
        (8, date(2026, 4, 15), 90000.0, 720, "Healthcare", False, 2800.0),
    ]
    snapshots = [date(2026, 4, 30), date(2026, 5, 31), date(2026, 6, 30)]
    ending = {
        1: [(15000, 0, 0, 16000), (0, 0, 0, 15000), (0, 0, 0, 0)],
        2: [(26000, 20, 0, 7000), (22000, 35, 0, 4000), (18000, 62, 0, 4000)],
        3: [(51000, 0, 0, 12000), (39000, 0, 0, 12000), (27000, 0, 0, 12000)],
        4: [(28000, 50, 0, 2000), (0, 95, 26000, 0), (0, 95, 0, 0)],
        5: [(78000, 0, 0, 12000), (66000, 0, 0, 12000), (54000, 0, 0, 12000)],
        6: [(43000, 18, 0, 5000), (38000, 45, 0, 5000), (0, 100, 33000, 0)],
        7: [(68000, 0, 0, 7000), (60000, 10, 0, 8000), (52000, 25, 0, 8000)],
        8: [(90000, 0, 0, 0), (78000, 0, 0, 12000), (66000, 0, 0, 12000)],
    }
    performance = [
        (deal_id, snapshot, float(values[0]), int(values[1]), float(values[2]), float(values[3]))
        for deal_id, by_month in ending.items()
        for snapshot, values in zip(snapshots, by_month)
    ]
    connection = duckdb.connect(database=":memory:")
    connection.execute(
        "CREATE TABLE loans(deal_id INTEGER, funded_date DATE, funded_amount DOUBLE, "
        "fico INTEGER, industry VARCHAR, home_based BOOLEAN, mortgage_payment DOUBLE)"
    )
    connection.executemany("INSERT INTO loans VALUES (?, ?, ?, ?, ?, ?, ?)", loans)
    connection.execute(
        "CREATE TABLE performance(deal_id INTEGER, snapshot_date DATE, "
        "outstanding_receivable DOUBLE, days_past_due INTEGER, "
        "write_off_amount DOUBLE, payment_amount DOUBLE)"
    )
    connection.executemany("INSERT INTO performance VALUES (?, ?, ?, ?, ?, ?)", performance)
    loans_escaped = str(loans_path.resolve()).replace("'", "''")
    performance_escaped = str(performance_path.resolve()).replace("'", "''")
    connection.execute(f"COPY loans TO '{loans_escaped}' (FORMAT PARQUET, COMPRESSION ZSTD)")
    connection.execute(f"COPY performance TO '{performance_escaped}' (FORMAT PARQUET, COMPRESSION ZSTD)")
    connection.close()
    return loans_path, performance_path

