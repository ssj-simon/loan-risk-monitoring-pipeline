CREATE OR REPLACE TABLE mart_risk_segments AS
SELECT
    p.snapshot_date,
    CASE WHEN l.home_based THEN 'Home-Based' ELSE 'Non-Home-Based' END AS business_location,
    CASE WHEN l.mortgage_payment > 0 THEN 'With Mortgage' ELSE 'Without Mortgage' END AS mortgage_segment,
    CASE
        WHEN l.fico < 575 THEN '<575'
        WHEN l.fico < 625 THEN '575-624'
        WHEN l.fico < 675 THEN '625-674'
        ELSE '675+'
    END AS fico_band,
    COUNT(*) AS deals,
    SUM(l.funded_amount) AS original_funded_amount,
    SUM(p.outstanding_receivable) AS outstanding_receivable,
    AVG(CASE WHEN p.days_past_due >= 30 THEN 1.0 ELSE 0.0 END) AS delinquency_unit_rate,
    AVG(CASE WHEN p.write_off_amount > 0 THEN 1.0 ELSE 0.0 END) AS write_off_unit_rate,
    SUM(p.write_off_amount) / NULLIF(SUM(l.funded_amount), 0) AS write_off_dollar_rate
FROM stg_performance p
JOIN stg_loans l USING (deal_id)
GROUP BY 1, 2, 3, 4
ORDER BY 1, 2, 3, 4;
