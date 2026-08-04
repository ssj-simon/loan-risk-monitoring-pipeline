# Loan Risk Monitoring Pipeline

An end-to-end analytics engineering project for monitoring small-business loan performance. The pipeline ingests loan and monthly performance snapshots, validates source quality, builds reusable DuckDB marts, calculates delinquency and write-off KPIs, and raises threshold-based alerts.

The project is designed around real risk analytics questions: Which vintages are deteriorating? Are write-offs increasing on a unit or dollar basis? Do Home-Based businesses perform differently with and without mortgage payments? Which FICO bands need attention?

## Business outputs

- Monthly portfolio health: active deals, exposure, outstanding receivables, payments, average DPD
- Delinquency: 30+ DPD units and unit rate
- Write-offs: unit count, unit rate, amount, and dollar rate
- Vintage curves by origination quarter and months on book
- Home-Based, mortgage, and FICO segmentation
- Data quality gates and configurable warning/critical thresholds

## Architecture

```text
Loans Parquet ---------+
                       +-> source quality gates -> staging views -> risk marts
Performance Parquet ---+                                      |
                                                              +-> Parquet exports
                                                              +-> JSON/Markdown summary
                                                              +-> threshold alerts
```

## Quick start

```bash
python -m venv .venv
source .venv/bin/activate
pip install -e ".[dev]"

loan-risk generate-sample
loan-risk run
```

The command creates:

```text
output/risk_monitoring.duckdb
output/mart_portfolio_monthly.parquet
output/mart_vintage.parquet
output/mart_risk_segments.parquet
output/run-summary.json
output/run-summary.md
```

Run the test suite with:

```bash
pytest -q
```

## Data model

### Inputs

`loans.parquet` contains one record per deal: funded date/amount, FICO, industry, Home-Based indicator, and mortgage payment.

`performance.parquet` contains one record per deal and snapshot date: outstanding receivable, days past due, write-off amount, and payment amount.

### Marts

| Mart | Grain | Main use |
|---|---|---|
| `mart_portfolio_monthly` | Snapshot month | Executive KPI trend |
| `mart_vintage` | Origination quarter × months on book | Cohort deterioration curves |
| `mart_risk_segments` | Snapshot × location × mortgage × FICO band | Policy and segment review |

## KPI definitions

| KPI | Definition |
|---|---|
| Delinquency unit rate | Deals with DPD ≥ 30 / active deals |
| Write-off unit rate | Deals with write-off amount > 0 / active deals |
| Write-off dollar rate | Write-off amount / original funded amount |
| Months on book | Whole months between funding month and snapshot month |

Both unit and dollar rates are retained because a stable unit rate can hide deterioration in larger balances.

## Alert configuration

Edit `config/thresholds.yaml` without changing pipeline code:

```yaml
alerts:
  write_off_dollar_rate:
    warning: 0.05
    critical: 0.10
```

The latest monthly snapshot is classified as `healthy`, `warning`, or `critical` for every monitored KPI.

## Source quality gates

The pipeline stops before transforming data when it detects:

- Duplicate loan IDs
- Duplicate deal/snapshot performance rows
- Performance records without a parent loan
- Negative outstanding, write-off, or payment values

## Example analytics queries

```sql
-- Vintages with the highest write-off rate at month 6
SELECT origination_quarter, write_off_dollar_rate
FROM mart_vintage
WHERE months_on_book = 6
ORDER BY write_off_dollar_rate DESC;

-- Home-Based performance split by mortgage segment
SELECT snapshot_date, mortgage_segment,
       SUM(deals) AS deals,
       SUM(write_off_dollar_rate * original_funded_amount)
         / SUM(original_funded_amount) AS weighted_write_off_rate
FROM mart_risk_segments
WHERE business_location = 'Home-Based'
GROUP BY 1, 2
ORDER BY 1, 2;
```

## Repository structure

```text
src/loan_risk_pipeline/  orchestration, CLI, sample generator
sql/                     staging and mart transformations
config/                  alert thresholds
tests/                   pipeline and metric validation
.github/workflows/       automated CI
```

## Production extensions

- Schedule incremental loads with Airflow or Dagster
- Materialize transformations in Snowflake through dbt
- Add vintage confidence intervals for small samples
- Publish Tableau/Power BI semantic models
- Send Slack alerts only after consecutive threshold breaches

## License

MIT
