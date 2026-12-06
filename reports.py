"""The six business reports. The SQL is shown on the Reports page for the demo."""

REPORTS = [
    {
        "key": "expiring",
        "title": "Renewal call list",
        "why": "Memberships ending in the next 7 days - call these members to renew.",
        "sql": """SELECT member, phone, plan_name, end_date, days_left
FROM v_active_memberships
WHERE days_left <= 7
ORDER BY days_left;""",
    },
    {
        "key": "dues",
        "title": "Pending dues",
        "why": "Members who still owe money on their plan.",
        "sql": """SELECT member, phone, plan_name, plan_price,
       amount_paid, amount_due
FROM v_member_dues
WHERE amount_due > 0
ORDER BY amount_due DESC;""",
    },
    {
        "key": "revenue",
        "title": "Monthly revenue",
        "why": "Collections for the last 6 months.",
        "sql": """SELECT TO_CHAR(DATE_TRUNC('month', payment_date), 'Mon YYYY') AS month,
       COUNT(*)    AS payments,
       SUM(amount) AS revenue
FROM payment
WHERE payment_date >= DATE_TRUNC('month', CURRENT_DATE) - INTERVAL '5 months'
GROUP BY DATE_TRUNC('month', payment_date)
ORDER BY DATE_TRUNC('month', payment_date);""",
    },
    {
        "key": "at_risk",
        "title": "At-risk members",
        "why": "Paying members who haven't checked in for 14+ days - likely to quit.",
        "sql": """SELECT v.member, v.phone, v.plan_name,
       MAX(a.check_in_date)                AS last_visit,
       CURRENT_DATE - MAX(a.check_in_date) AS days_absent
FROM v_active_memberships v
LEFT JOIN attendance a ON a.member_id = v.member_id
GROUP BY v.member_id, v.member, v.phone, v.plan_name
HAVING MAX(a.check_in_date) IS NULL
    OR MAX(a.check_in_date) < CURRENT_DATE - 14
ORDER BY days_absent DESC NULLS FIRST;""",
    },
    {
        "key": "trainers",
        "title": "Trainer performance",
        "why": "Active clients and total revenue each trainer brings in.",
        "sql": """SELECT t.name AS trainer, t.specialization,
       COUNT(DISTINCT s.subscription_id)
         FILTER (WHERE s.end_date >= CURRENT_DATE) AS active_clients,
       COALESCE(SUM(py.amount), 0) AS revenue_generated
FROM trainer t
LEFT JOIN subscription s ON s.trainer_id = t.trainer_id
LEFT JOIN payment py     ON py.subscription_id = s.subscription_id
GROUP BY t.trainer_id, t.name, t.specialization
ORDER BY revenue_generated DESC;""",
    },
    {
        "key": "peak",
        "title": "Peak hours",
        "why": "Busiest check-in hours in the last 30 days - plan staff shifts around these.",
        "sql": """SELECT CASE WHEN check_in_time < '12:00' THEN 'Morning'
            ELSE 'Evening' END           AS slot,
       EXTRACT(HOUR FROM check_in_time) AS hour,
       COUNT(*)                         AS check_ins
FROM attendance
WHERE check_in_date >= CURRENT_DATE - 30
GROUP BY slot, hour
ORDER BY check_ins DESC;""",
    },
]

REPORTS_BY_KEY = {r["key"]: r for r in REPORTS}
