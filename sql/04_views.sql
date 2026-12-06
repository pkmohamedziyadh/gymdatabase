-- =====================================================================
--  Views used by the web app (same definitions as Section E of 03_queries.sql)
-- =====================================================================

CREATE OR REPLACE VIEW v_active_memberships AS
SELECT s.subscription_id,
       m.member_id, m.name AS member, m.phone,
       p.plan_name,
       COALESCE(t.name, '-- No trainer --') AS trainer,
       s.start_date, s.end_date,
       s.end_date - CURRENT_DATE AS days_left
FROM subscription s
JOIN member  m      ON m.member_id  = s.member_id
JOIN plan    p      ON p.plan_id    = s.plan_id
LEFT JOIN trainer t ON t.trainer_id = s.trainer_id
WHERE s.end_date >= CURRENT_DATE;

CREATE OR REPLACE VIEW v_member_dues AS
SELECT s.subscription_id,
       m.name  AS member, m.phone,
       p.plan_name,
       p.price AS plan_price,
       COALESCE(SUM(py.amount), 0)           AS amount_paid,
       p.price - COALESCE(SUM(py.amount), 0) AS amount_due
FROM subscription s
JOIN member  m       ON m.member_id = s.member_id
JOIN plan    p       ON p.plan_id   = s.plan_id
LEFT JOIN payment py ON py.subscription_id = s.subscription_id
GROUP BY s.subscription_id, m.name, m.phone, p.plan_name, p.price;
