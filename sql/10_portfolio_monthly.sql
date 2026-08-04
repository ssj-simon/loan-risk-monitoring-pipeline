CREATE OR REPLACE TABLE mart_portfolio_monthly AS
SELECT
    p.snapshot_date,
    COUNT(*) AS active_deals,
    SUM(l.funded_amount) AS original_funded_amount,
    SUM(p.outstanding_receivable) AS outstanding_receivable,
    SUM(CASE WHEN p.days_past_due >= 30 THEN 1 ELSE 0 END) AS delinquent_units,
    AVG(CASE WHEN p.days_past_due >= 30 THEN 1.0 ELSE 0.0 END) AS delinquency_unit_rate,
    SUM(CASE WHEN p.write_off_amount > 0 THEN 1 ELSE 0 END) AS write_off_units,
    AVG(CASE WHEN p.write_off_amount > 0 THEN 1.0 ELSE 0.0 END) AS write_off_unit_rate,
    SUM(p.write_off_amount) AS write_off_amount,
    SUM(p.write_off_amount) / NULLIF(SUM(l.funded_amount), 0) AS write_off_dollar_rate,
    AVG(p.days_past_due) AS average_days_past_due,
    SUM(p.payment_amount) AS payment_amount
FROM stg_performance p
JOIN stg_loans l USING (deal_id)
GROUP BY 1
ORDER BY 1;

