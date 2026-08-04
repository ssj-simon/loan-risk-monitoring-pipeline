CREATE OR REPLACE VIEW stg_loans AS
SELECT
    CAST(deal_id AS BIGINT) AS deal_id,
    CAST(funded_date AS DATE) AS funded_date,
    CAST(funded_amount AS DOUBLE) AS funded_amount,
    CAST(fico AS INTEGER) AS fico,
    industry,
    CAST(home_based AS BOOLEAN) AS home_based,
    CAST(mortgage_payment AS DOUBLE) AS mortgage_payment,
    date_trunc('quarter', funded_date)::DATE AS origination_quarter
FROM raw_loans;

CREATE OR REPLACE VIEW stg_performance AS
SELECT
    CAST(deal_id AS BIGINT) AS deal_id,
    CAST(snapshot_date AS DATE) AS snapshot_date,
    CAST(outstanding_receivable AS DOUBLE) AS outstanding_receivable,
    CAST(days_past_due AS INTEGER) AS days_past_due,
    CAST(write_off_amount AS DOUBLE) AS write_off_amount,
    CAST(payment_amount AS DOUBLE) AS payment_amount,
    CASE
        WHEN days_past_due = 0 THEN 'Current'
        WHEN days_past_due <= 30 THEN '1-30'
        WHEN days_past_due <= 60 THEN '31-60'
        WHEN days_past_due <= 90 THEN '61-90'
        ELSE '90+'
    END AS delinquency_bucket
FROM raw_performance;

