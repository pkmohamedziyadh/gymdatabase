-- =====================================================================
--  Gym Management System - SQL Queries (PostgreSQL)
--  Run AFTER 01_schema.sql and 02_sample_data.sql
--
--  Section A : CRUD operations
--  Section B : Joins (INNER, LEFT, RIGHT, SELF)
--  Section C : Nested queries / subqueries
--  Section D : Aggregate functions
--  Section E : Views
--  Section F : Reports
-- =====================================================================


-- =====================================================================
-- SECTION A : CRUD OPERATIONS
-- A new member joins, buys a plan, pays, gets updated, and finally leaves.
-- =====================================================================

-- A1. CREATE : register a new member (join_date and status use DEFAULT)
INSERT INTO member (name, phone, email, gender, dob)
VALUES ('Tanvi Bhat', '9845100016', 'tanvi.b@gmail.com', 'F', '2003-03-15');

-- A2. CREATE : she buys a Quarterly plan with trainer Meera Iyer
INSERT INTO subscription (member_id, plan_id, trainer_id, start_date, end_date)
SELECT m.member_id, p.plan_id, t.trainer_id,
       CURRENT_DATE, (CURRENT_DATE + p.duration_months * INTERVAL '1 month')::date
FROM member m, plan p, trainer t
WHERE m.phone = '9845100016' AND p.plan_name = 'Quarterly' AND t.name = 'Meera Iyer';

-- A3. CREATE : she pays the first instalment (payment_date and mode use DEFAULT)
INSERT INTO payment (subscription_id, amount)
SELECT s.subscription_id, 2500
FROM subscription s JOIN member m ON m.member_id = s.member_id
WHERE m.phone = '9845100016';

-- A4. READ : view her complete record
SELECT m.member_id, m.name, m.join_date, m.status,
       p.plan_name, s.start_date, s.end_date, py.amount, py.mode
FROM member m
JOIN subscription s ON s.member_id = m.member_id
JOIN plan p         ON p.plan_id   = s.plan_id
JOIN payment py     ON py.subscription_id = s.subscription_id
WHERE m.phone = '9845100016';

-- A5. UPDATE : she changes her email
UPDATE member
SET email = 'tanvi.bhat@outlook.com'
WHERE phone = '9845100016';

-- A6. UPDATE : the gym raises the Monthly plan price by 10%
UPDATE plan
SET price = price * 1.10
WHERE plan_name = 'Monthly';

SELECT plan_name, price FROM plan WHERE plan_name = 'Monthly';

-- A7. UPDATE : mark members Inactive if none of their subscriptions is still running
UPDATE member
SET status = 'Inactive'
WHERE member_id NOT IN (SELECT member_id FROM subscription WHERE end_date >= CURRENT_DATE)
  AND member_id IN     (SELECT member_id FROM subscription);

SELECT name, status FROM member WHERE status = 'Inactive';

-- A8. DELETE : she cancels and is removed.
--     ON DELETE CASCADE removes her subscription and payment automatically.
DELETE FROM member WHERE phone = '9845100016';

SELECT COUNT(*) AS remaining_rows_for_tanvi
FROM subscription s JOIN member m ON m.member_id = s.member_id
WHERE m.phone = '9845100016';

-- Restore the Monthly price so later reports use the original data
UPDATE plan SET price = 1500 WHERE plan_name = 'Monthly';


-- =====================================================================
-- SECTION B : JOINS
-- =====================================================================

-- B1. INNER JOIN (3 tables) : every subscription with member and plan details
SELECT m.name AS member, p.plan_name, p.price, s.start_date, s.end_date
FROM subscription s
INNER JOIN member m ON m.member_id = s.member_id
INNER JOIN plan p   ON p.plan_id   = s.plan_id
ORDER BY s.start_date DESC
LIMIT 10;

-- B2. LEFT OUTER JOIN : every trainer and how many members they guide
--     (trainers with zero clients still appear)
SELECT t.name AS trainer, t.specialization,
       COUNT(s.subscription_id) AS total_clients
FROM trainer t
LEFT JOIN subscription s ON s.trainer_id = t.trainer_id
GROUP BY t.trainer_id, t.name, t.specialization
ORDER BY total_clients DESC;

-- B3. RIGHT OUTER JOIN : popularity of every plan, including plans nobody bought
SELECT p.plan_name, p.price, COUNT(s.subscription_id) AS times_sold
FROM subscription s
RIGHT JOIN plan p ON p.plan_id = s.plan_id
GROUP BY p.plan_id, p.plan_name, p.price
ORDER BY times_sold DESC;

-- B4. SELF JOIN : members who share a trainer (useful for forming workout groups)
SELECT DISTINCT m1.name AS member_1, m2.name AS member_2, t.name AS common_trainer
FROM subscription s1
JOIN subscription s2 ON s1.trainer_id = s2.trainer_id
                    AND s1.member_id  < s2.member_id
JOIN member  m1 ON m1.member_id  = s1.member_id
JOIN member  m2 ON m2.member_id  = s2.member_id
JOIN trainer t  ON t.trainer_id  = s1.trainer_id
WHERE s1.end_date >= CURRENT_DATE AND s2.end_date >= CURRENT_DATE
ORDER BY common_trainer;


-- =====================================================================
-- SECTION C : NESTED QUERIES (SUBQUERIES)
-- =====================================================================

-- C1. Subquery with NOT IN : registered members who never bought a plan
SELECT member_id, name, phone, join_date
FROM member
WHERE member_id NOT IN (SELECT member_id FROM subscription);

-- C2. Correlated subquery with NOT EXISTS :
--     members with a running subscription who have NOT visited in the last 7 days
SELECT m.name, m.phone
FROM member m
WHERE EXISTS (SELECT 1 FROM subscription s
              WHERE s.member_id = m.member_id AND s.end_date >= CURRENT_DATE)
  AND NOT EXISTS (SELECT 1 FROM attendance a
                  WHERE a.member_id = m.member_id
                    AND a.check_in_date >= CURRENT_DATE - 7);

-- C3. Subquery in WHERE with aggregate : plans priced above the average plan price
SELECT plan_name, price
FROM plan
WHERE price > (SELECT AVG(price) FROM plan)
ORDER BY price;

-- C4. Subquery in HAVING : the trainer(s) with the most clients
SELECT t.name AS trainer, COUNT(*) AS clients
FROM trainer t
JOIN subscription s ON s.trainer_id = t.trainer_id
GROUP BY t.trainer_id, t.name
HAVING COUNT(*) = (SELECT MAX(cnt)
                   FROM (SELECT COUNT(*) AS cnt
                         FROM subscription
                         WHERE trainer_id IS NOT NULL
                         GROUP BY trainer_id) AS x);


-- =====================================================================
-- SECTION D : AGGREGATE FUNCTIONS (COUNT, SUM, AVG, MIN, MAX)
-- =====================================================================

-- D1. All five aggregates in one query : overall payment statistics
SELECT COUNT(*)              AS total_payments,
       SUM(amount)           AS total_revenue,
       ROUND(AVG(amount), 2) AS avg_payment,
       MIN(amount)           AS smallest_payment,
       MAX(amount)           AS largest_payment
FROM payment;

-- D2. GROUP BY + HAVING : revenue by payment mode (only modes above Rs 10,000)
SELECT mode, COUNT(*) AS payments, SUM(amount) AS revenue
FROM payment
GROUP BY mode
HAVING SUM(amount) > 10000
ORDER BY revenue DESC;

-- D3. COUNT with GROUP BY : members by gender and status
SELECT gender, status, COUNT(*) AS members
FROM member
GROUP BY gender, status
ORDER BY gender, status;

-- D4. AVG, MIN, MAX on derived values : member age profile
SELECT ROUND(AVG(EXTRACT(YEAR FROM AGE(dob))), 1) AS avg_age,
       MIN(EXTRACT(YEAR FROM AGE(dob)))           AS youngest,
       MAX(EXTRACT(YEAR FROM AGE(dob)))           AS oldest
FROM member;


-- =====================================================================
-- SECTION E : VIEWS
-- =====================================================================

-- E1. View of all memberships that are currently running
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

SELECT member, plan_name, trainer, end_date, days_left
FROM v_active_memberships
ORDER BY days_left;

-- E2. View of amount paid vs amount due for every subscription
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

SELECT member, plan_name, plan_price, amount_paid, amount_due
FROM v_member_dues
ORDER BY amount_due DESC
LIMIT 8;


-- =====================================================================
-- SECTION F : REPORTS
-- =====================================================================

-- R1. RENEWAL CALL LIST : memberships expiring in the next 7 days
SELECT member, phone, plan_name, end_date, days_left
FROM v_active_memberships
WHERE days_left <= 7
ORDER BY days_left;

-- R2. PENDING DUES : who owes money, and the total outstanding
SELECT member, phone, plan_name, plan_price, amount_paid, amount_due
FROM v_member_dues
WHERE amount_due > 0
ORDER BY amount_due DESC;

SELECT SUM(amount_due) AS total_outstanding
FROM v_member_dues
WHERE amount_due > 0;

-- R3. MONTHLY REVENUE : collections for the last 6 months
SELECT TO_CHAR(DATE_TRUNC('month', payment_date), 'Mon YYYY') AS month,
       COUNT(*)    AS payments,
       SUM(amount) AS revenue
FROM payment
WHERE payment_date >= DATE_TRUNC('month', CURRENT_DATE) - INTERVAL '5 months'
GROUP BY DATE_TRUNC('month', payment_date)
ORDER BY DATE_TRUNC('month', payment_date);

-- R4. AT-RISK MEMBERS : paying members with no check-in for 14+ days
SELECT v.member, v.phone, v.plan_name,
       MAX(a.check_in_date)                  AS last_visit,
       CURRENT_DATE - MAX(a.check_in_date)   AS days_absent
FROM v_active_memberships v
LEFT JOIN attendance a ON a.member_id = v.member_id
GROUP BY v.member_id, v.member, v.phone, v.plan_name
HAVING MAX(a.check_in_date) IS NULL
    OR MAX(a.check_in_date) < CURRENT_DATE - 14
ORDER BY days_absent DESC NULLS FIRST;

-- R5. TRAINER PERFORMANCE : active clients and revenue each trainer brings in
SELECT t.name AS trainer, t.specialization,
       COUNT(DISTINCT s.subscription_id) FILTER (WHERE s.end_date >= CURRENT_DATE) AS active_clients,
       COALESCE(SUM(py.amount), 0) AS revenue_generated
FROM trainer t
LEFT JOIN subscription s ON s.trainer_id = t.trainer_id
LEFT JOIN payment py     ON py.subscription_id = s.subscription_id
GROUP BY t.trainer_id, t.name, t.specialization
ORDER BY revenue_generated DESC;

-- R6. PEAK HOURS : busiest check-in slots in the last 30 days
SELECT CASE WHEN check_in_time < '12:00' THEN 'Morning (before 12)'
            ELSE 'Evening (after 12)' END  AS slot,
       EXTRACT(HOUR FROM check_in_time)    AS hour,
       COUNT(*)                            AS check_ins
FROM attendance
WHERE check_in_date >= CURRENT_DATE - 30
GROUP BY slot, hour
ORDER BY check_ins DESC;
