CREATE OR REPLACE TABLE mart_vintage AS
SELECT
    l.origination_quarter,
    date_diff('month', date_trunc('month', l.funded_date), date_trunc('month', p.snapshot_date)) AS months_on_book,
    COUNT(*) AS deals,
    SUM(l.funded_amount) AS original_funded_amount,
    SUM(p.outstanding_receivable) AS outstanding_receivable,
    SUM(p.write_off_amount) AS write_off_amount,
    SUM(p.write_off_amount) / NULLIF(SUM(l.funded_amount), 0) AS write_off_dollar_rate,
    AVG(CASE WHEN p.days_past_due >= 30 THEN 1.0 ELSE 0.0 END) AS delinquency_unit_rate
FROM stg_performance p
JOIN stg_loans l USING (deal_id)
GROUP BY 1, 2
ORDER BY 1, 2;

