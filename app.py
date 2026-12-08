"""Gym Management System - DBMS Mini Project (Flask + PostgreSQL)."""
import os
from datetime import date

import psycopg
from psycopg import sql
from flask import Flask, flash, redirect, render_template, request, url_for

import db
from reports import REPORTS, REPORTS_BY_KEY

app = Flask(__name__)
app.secret_key = os.environ.get("SECRET_KEY", "dev-only-change-me")
app.teardown_appcontext(db.close_conn)

GYM_NAME = os.environ.get("GYM_NAME", "Iron Fitness")
FOOTER = os.environ.get("FOOTER_TEXT", "Team: Pk Mohamed Ziyadh · Amar Shadin P P · Farhan Av")

# Create tables + sample data the first time the app starts on an empty database
try:
    if db.run_setup(reset=False):
        print("Database initialised with schema and sample data.")
except psycopg.Error as exc:  # app still starts; pages will show the error
    print("Database setup skipped:", exc)


@app.context_processor
def inject_globals():
    return {"GYM_NAME": GYM_NAME, "FOOTER": FOOTER, "today": date.today()}


@app.template_filter("inr")
def inr(value):
    """Format a number as Indian rupees: 12500 -> ₹12,500"""
    if value is None:
        return "—"
    value = float(value)
    whole = int(round(value))
    s = str(abs(whole))
    if len(s) > 3:  # Indian digit grouping: 1,23,456
        head, tail = s[:-3], s[-3:]
        parts = []
        while len(head) > 2:
            parts.insert(0, head[-2:])
            head = head[:-2]
        if head:
            parts.insert(0, head)
        s = ",".join(parts + [tail])
    return ("-₹" if whole < 0 else "₹") + s


@app.template_filter("nice_date")
def nice_date(d):
    return d.strftime("%d %b %Y") if d else "—"


# ---------------------------------------------------------------------------
# Constraint violations -> friendly messages (the DB does the validation)
# ---------------------------------------------------------------------------
CONSTRAINT_MESSAGES = {
    "member_phone_key": "A member with this phone number already exists.",
    "member_phone_check": "Phone must be a valid 10-digit Indian mobile number (starts with 6-9).",
    "member_email_key": "This email is already registered to another member.",
    "member_gender_check": "Gender must be M, F or O.",
    "member_dob_check": "Date of birth looks wrong.",
    "member_status_check": "Status must be Active or Inactive.",
    "trainer_phone_key": "A trainer with this phone number already exists.",
    "trainer_phone_check": "Phone must be a valid 10-digit Indian mobile number (starts with 6-9).",
    "trainer_salary_check": "Salary must be greater than zero.",
    "plan_plan_name_key": "A plan with this name already exists.",
    "plan_duration_months_check": "Duration must be between 1 and 24 months.",
    "plan_price_check": "Price must be greater than zero.",
    "subscription_check": "End date must be after the start date.",
    "subscription_plan_id_fkey": "This plan has been sold to members, so it can't be deleted.",
    "payment_amount_check": "Amount must be greater than zero.",
    "payment_mode_check": "Payment mode must be Cash, UPI or Card.",
    "attendance_member_id_check_in_date_key": "This member has already checked in today.",
}


def db_error_message(exc):
    diag = getattr(exc, "diag", None)
    name = diag.constraint_name if diag else None
    if isinstance(exc, psycopg.errors.NotNullViolation) and diag and diag.column_name:
        return f"Please fill in {diag.column_name.replace('_', ' ')}.", "NOT NULL"
    msg = CONSTRAINT_MESSAGES.get(name) or (diag.message_primary if diag else str(exc))
    return msg, name


def flash_db_error(exc):
    msg, name = db_error_message(exc)
    flash(msg + (f"  [constraint: {name}]" if name else ""), "error")


def form_value(key):
    """Empty form fields become NULL so NOT NULL constraints can catch them."""
    value = request.form.get(key, "").strip()
    return value or None


# ---------------------------------------------------------------------------
# Form definitions (rendered by one generic template)
# ---------------------------------------------------------------------------
GENDERS = [("M", "Male"), ("F", "Female"), ("O", "Other")]
STATUSES = [("Active", "Active"), ("Inactive", "Inactive")]
MODES = [("UPI", "UPI"), ("Cash", "Cash"), ("Card", "Card")]


def member_fields(edit=False):
    fields = [
        {"name": "name", "label": "Full name", "type": "text", "required": True},
        {"name": "phone", "label": "Phone", "type": "tel", "required": True,
         "hint": "10-digit mobile number", "inputmode": "numeric", "maxlength": 10},
        {"name": "email", "label": "Email", "type": "email", "hint": "Optional"},
        {"name": "gender", "label": "Gender", "type": "select", "options": GENDERS, "required": True},
        {"name": "dob", "label": "Date of birth", "type": "date", "required": True},
    ]
    if edit:
        fields.append({"name": "status", "label": "Status", "type": "select", "options": STATUSES})
    return fields


TRAINER_FIELDS = [
    {"name": "name", "label": "Full name", "type": "text", "required": True},
    {"name": "phone", "label": "Phone", "type": "tel", "required": True,
     "inputmode": "numeric", "maxlength": 10},
    {"name": "specialization", "label": "Specialization", "type": "text", "required": True,
     "hint": "e.g. Yoga, CrossFit"},
    {"name": "salary", "label": "Monthly salary (₹)", "type": "number", "required": True, "step": "1"},
    {"name": "hire_date", "label": "Hire date", "type": "date"},
]

PLAN_FIELDS = [
    {"name": "plan_name", "label": "Plan name", "type": "text", "required": True},
    {"name": "duration_months", "label": "Duration (months)", "type": "number", "required": True, "step": "1"},
    {"name": "price", "label": "Price (₹)", "type": "number", "required": True, "step": "1"},
]


# ---------------------------------------------------------------------------
# Dashboard
# ---------------------------------------------------------------------------
@app.route("/")
def dashboard():
    stats = db.query("""
        SELECT
          (SELECT COUNT(DISTINCT member_id) FROM v_active_memberships)        AS active_members,
          (SELECT COUNT(*) FROM member)                                        AS total_members,
          (SELECT COALESCE(SUM(amount), 0) FROM payment
            WHERE payment_date > CURRENT_DATE - 30)                            AS revenue_30d,
          (SELECT COALESCE(SUM(amount_due), 0) FROM v_member_dues
            WHERE amount_due > 0)                                              AS dues,
          (SELECT COUNT(*) FROM attendance WHERE check_in_date = CURRENT_DATE) AS checkins_today
    """, one=True)
    _, expiring = db.query_table(REPORTS_BY_KEY["expiring"]["sql"])
    _, at_risk = db.query_table(REPORTS_BY_KEY["at_risk"]["sql"])
    return render_template("dashboard.html", stats=stats, expiring=expiring, at_risk=at_risk)


# ---------------------------------------------------------------------------
# Members
# ---------------------------------------------------------------------------
@app.route("/members")
def members():
    q = request.args.get("q", "").strip()
    rows = db.query("""
        SELECT m.member_id, m.name, m.phone, m.status, cur.plan_name, cur.days_left
        FROM member m
        LEFT JOIN LATERAL (
            SELECT plan_name, days_left FROM v_active_memberships v
            WHERE v.member_id = m.member_id
            ORDER BY end_date DESC LIMIT 1
        ) cur ON TRUE
        WHERE %(q)s = '' OR m.name ILIKE %(like)s OR m.phone LIKE %(like)s
        ORDER BY m.name
    """, {"q": q, "like": f"%{q}%"})
    return render_template("members.html", members=rows, q=q)


@app.route("/members/new", methods=["GET", "POST"])
def member_new():
    if request.method == "POST":
        try:
            row = db.execute("""
                INSERT INTO member (name, phone, email, gender, dob)
                VALUES (%s, %s, %s, %s, %s) RETURNING member_id
            """, [form_value(k) for k in ("name", "phone", "email", "gender", "dob")])
            flash("Member added. Now choose a plan for them.", "success")
            return redirect(url_for("subscription_new", member_id=row["member_id"]))
        except psycopg.Error as exc:
            flash_db_error(exc)
    return render_template("form.html", title="New member", fields=member_fields(),
                           values=request.form, back=url_for("members"), submit="Add member")


@app.route("/members/<int:member_id>")
def member_detail(member_id):
    member = db.query("SELECT * FROM member WHERE member_id = %s", [member_id], one=True)
    if not member:
        flash("Member not found.", "error")
        return redirect(url_for("members"))
    subs = db.query("""
        SELECT s.subscription_id, p.plan_name, COALESCE(t.name, '—') AS trainer,
               s.start_date, s.end_date, s.end_date >= CURRENT_DATE AS running,
               d.amount_paid, d.amount_due
        FROM subscription s
        JOIN plan p           ON p.plan_id = s.plan_id
        LEFT JOIN trainer t   ON t.trainer_id = s.trainer_id
        JOIN v_member_dues d  ON d.subscription_id = s.subscription_id
        WHERE s.member_id = %s
        ORDER BY s.start_date DESC
    """, [member_id])
    payments = db.query("""
        SELECT py.payment_id, py.amount, py.payment_date, py.mode, p.plan_name
        FROM payment py
        JOIN subscription s ON s.subscription_id = py.subscription_id
        JOIN plan p         ON p.plan_id = s.plan_id
        WHERE s.member_id = %s
        ORDER BY py.payment_date DESC
    """, [member_id])
    visits = db.query("""
        SELECT COUNT(*) FILTER (WHERE check_in_date > CURRENT_DATE - 30) AS last_30,
               COUNT(*) AS total, MAX(check_in_date) AS last_visit
        FROM attendance WHERE member_id = %s
    """, [member_id], one=True)
    return render_template("member_detail.html", m=member, subs=subs,
                           payments=payments, visits=visits)


@app.route("/members/<int:member_id>/edit", methods=["GET", "POST"])
def member_edit(member_id):
    member = db.query("SELECT * FROM member WHERE member_id = %s", [member_id], one=True)
    if not member:
        return redirect(url_for("members"))
    if request.method == "POST":
        try:
            db.execute("""
                UPDATE member SET name=%s, phone=%s, email=%s, gender=%s, dob=%s, status=%s
                WHERE member_id = %s
            """, [form_value(k) for k in ("name", "phone", "email", "gender", "dob", "status")]
                + [member_id])
            flash("Member updated.", "success")
            return redirect(url_for("member_detail", member_id=member_id))
        except psycopg.Error as exc:
            flash_db_error(exc)
    values = request.form if request.method == "POST" else member
    return render_template("form.html", title="Edit member", fields=member_fields(edit=True),
                           values=values, back=url_for("member_detail", member_id=member_id),
                           submit="Save changes")


@app.route("/members/<int:member_id>/delete", methods=["POST"])
def member_delete(member_id):
    db.execute("DELETE FROM member WHERE member_id = %s", [member_id])
    flash("Member deleted, along with their subscriptions, payments and attendance (ON DELETE CASCADE).",
          "success")
    return redirect(url_for("members"))


# ---------------------------------------------------------------------------
# Subscriptions
# ---------------------------------------------------------------------------
@app.route("/members/<int:member_id>/subscribe", methods=["GET", "POST"])
def subscription_new(member_id):
    member = db.query("SELECT member_id, name FROM member WHERE member_id = %s", [member_id], one=True)
    if not member:
        return redirect(url_for("members"))
    plans = db.query("SELECT plan_id, plan_name, duration_months, price FROM plan ORDER BY price")
    trainers = db.query("SELECT trainer_id, name, specialization FROM trainer ORDER BY name")
    fields = [
        {"name": "plan_id", "label": "Plan", "type": "select", "required": True,
         "options": [(p["plan_id"], f"{p['plan_name']} · {p['duration_months']} mo · {inr(p['price'])}")
                     for p in plans]},
        {"name": "trainer_id", "label": "Personal trainer", "type": "select", "blank": "No trainer",
         "options": [(t["trainer_id"], f"{t['name']} · {t['specialization']}") for t in trainers]},
        {"name": "start_date", "label": "Start date", "type": "date", "required": True},
        {"name": "amount", "label": "Amount paid now (₹)", "type": "number", "step": "1",
         "hint": "Leave empty if they'll pay later"},
        {"name": "mode", "label": "Payment mode", "type": "select", "options": MODES},
    ]
    if request.method == "POST":
        conn = db.get_conn()
        try:
            # Subscription + first payment are saved together in one transaction
            with conn.transaction():
                sub = db.execute("""
                    INSERT INTO subscription (member_id, plan_id, trainer_id, start_date, end_date)
                    SELECT %(m)s, plan_id, %(t)s, %(start)s::date,
                           (%(start)s::date + duration_months * INTERVAL '1 month')::date
                    FROM plan WHERE plan_id = %(p)s
                    RETURNING subscription_id
                """, {"m": member_id, "t": form_value("trainer_id"),
                      "start": form_value("start_date"), "p": form_value("plan_id")})
                if sub is None or isinstance(sub, int):
                    raise ValueError("Please choose a plan.")
                if form_value("amount"):
                    db.execute("INSERT INTO payment (subscription_id, amount, mode) VALUES (%s, %s, %s)",
                               [sub["subscription_id"], form_value("amount"), form_value("mode") or "UPI"])
                db.execute("UPDATE member SET status = 'Active' WHERE member_id = %s", [member_id])
            flash("Subscription created.", "success")
            return redirect(url_for("member_detail", member_id=member_id))
        except psycopg.Error as exc:
            flash_db_error(exc)
        except ValueError as exc:
            flash(str(exc), "error")
    values = request.form if request.method == "POST" else {"start_date": date.today().isoformat()}
    return render_template("form.html", title=f"New plan for {member['name']}", fields=fields,
                           values=values, back=url_for("member_detail", member_id=member_id),
                           submit="Create subscription")


# ---------------------------------------------------------------------------
# Payments
# ---------------------------------------------------------------------------
@app.route("/payments")
def payments():
    dues = db.query("SELECT * FROM v_member_dues WHERE amount_due > 0 ORDER BY amount_due DESC")
    recent = db.query("""
        SELECT py.payment_id, py.amount, py.payment_date, py.mode, m.member_id, m.name, p.plan_name
        FROM payment py
        JOIN subscription s ON s.subscription_id = py.subscription_id
        JOIN member m       ON m.member_id = s.member_id
        JOIN plan p         ON p.plan_id = s.plan_id
        ORDER BY py.payment_date DESC, py.payment_id DESC
        LIMIT 25
    """)
    return render_template("payments.html", dues=dues, recent=recent)


@app.route("/payments/new", methods=["GET", "POST"])
def payment_new():
    dues = db.query("SELECT * FROM v_member_dues WHERE amount_due > 0 ORDER BY member")
    fields = [
        {"name": "subscription_id", "label": "Member & plan", "type": "select", "required": True,
         "options": [(d["subscription_id"], f"{d['member']} · {d['plan_name']} · due {inr(d['amount_due'])}")
                     for d in dues]},
        {"name": "amount", "label": "Amount (₹)", "type": "number", "required": True, "step": "1"},
        {"name": "mode", "label": "Mode", "type": "select", "options": MODES},
        {"name": "payment_date", "label": "Date", "type": "date", "required": True},
    ]
    if request.method == "POST":
        sub_id = form_value("subscription_id")
        due = next((d["amount_due"] for d in dues if str(d["subscription_id"]) == sub_id), None)
        try:
            amount = float(form_value("amount") or 0)
        except ValueError:
            amount = 0
        if due is not None and amount > float(due):
            flash(f"Amount is more than the pending due of {inr(due)}.", "error")
        else:
            try:
                db.execute("""INSERT INTO payment (subscription_id, amount, mode, payment_date)
                              VALUES (%s, %s, %s, %s)""",
                           [sub_id, form_value("amount"), form_value("mode"), form_value("payment_date")])
                flash("Payment recorded.", "success")
                return redirect(url_for("payments"))
            except psycopg.Error as exc:
                flash_db_error(exc)
    if request.method == "POST":
        values = request.form
    else:
        pre = request.args.get("sub", "")
        due = next((d["amount_due"] for d in dues if str(d["subscription_id"]) == pre), "")
        values = {"subscription_id": pre, "amount": int(due) if due else "",
                  "payment_date": date.today().isoformat()}
    if not dues:
        flash("Nobody has pending dues right now.", "success")
        return redirect(url_for("payments"))
    return render_template("form.html", title="Record payment", fields=fields, values=values,
                           back=url_for("payments"), submit="Save payment")


@app.route("/payments/<int:payment_id>/delete", methods=["POST"])
def payment_delete(payment_id):
    db.execute("DELETE FROM payment WHERE payment_id = %s", [payment_id])
    flash("Payment deleted.", "success")
    return redirect(request.referrer or url_for("payments"))


# ---------------------------------------------------------------------------
# Attendance / check-in
# ---------------------------------------------------------------------------
@app.route("/checkin", methods=["GET", "POST"])
def checkin():
    if request.method == "POST":
        try:
            db.execute("INSERT INTO attendance (member_id) VALUES (%s)", [form_value("member_id")])
            flash("Checked in. Have a great workout!", "success")
        except psycopg.Error as exc:
            flash_db_error(exc)
        return redirect(url_for("checkin"))
    active = db.query("""
        SELECT DISTINCT v.member_id, v.member, v.plan_name,
               (a.attendance_id IS NOT NULL) AS done_today
        FROM v_active_memberships v
        LEFT JOIN attendance a ON a.member_id = v.member_id AND a.check_in_date = CURRENT_DATE
        ORDER BY done_today, v.member
    """)
    today_list = db.query("""
        SELECT a.check_in_time, m.name, m.member_id
        FROM attendance a JOIN member m ON m.member_id = a.member_id
        WHERE a.check_in_date = CURRENT_DATE
        ORDER BY a.check_in_time DESC
    """)
    return render_template("checkin.html", active=active, today_list=today_list)


# ---------------------------------------------------------------------------
# Trainers
# ---------------------------------------------------------------------------
@app.route("/trainers")
def trainers():
    rows = db.query("""
        SELECT t.*, COUNT(s.subscription_id) FILTER (WHERE s.end_date >= CURRENT_DATE) AS active_clients
        FROM trainer t
        LEFT JOIN subscription s ON s.trainer_id = t.trainer_id
        GROUP BY t.trainer_id
        ORDER BY t.name
    """)
    return render_template("trainers.html", trainers=rows)


@app.route("/trainers/new", methods=["GET", "POST"])
@app.route("/trainers/<int:trainer_id>/edit", methods=["GET", "POST"])
def trainer_form(trainer_id=None):
    current = None
    if trainer_id:
        current = db.query("SELECT * FROM trainer WHERE trainer_id = %s", [trainer_id], one=True)
    if request.method == "POST":
        vals = [form_value(k) for k in ("name", "phone", "specialization", "salary")]
        hire = form_value("hire_date") or date.today().isoformat()
        try:
            if trainer_id:
                db.execute("""UPDATE trainer SET name=%s, phone=%s, specialization=%s, salary=%s, hire_date=%s
                              WHERE trainer_id=%s""", vals + [hire, trainer_id])
            else:
                db.execute("""INSERT INTO trainer (name, phone, specialization, salary, hire_date)
                              VALUES (%s, %s, %s, %s, %s)""", vals + [hire])
            flash("Trainer saved.", "success")
            return redirect(url_for("trainers"))
        except psycopg.Error as exc:
            flash_db_error(exc)
    values = request.form if request.method == "POST" else (current or {})
    return render_template("form.html", title="Edit trainer" if trainer_id else "New trainer",
                           fields=TRAINER_FIELDS, values=values, back=url_for("trainers"),
                           submit="Save trainer")


@app.route("/trainers/<int:trainer_id>/delete", methods=["POST"])
def trainer_delete(trainer_id):
    db.execute("DELETE FROM trainer WHERE trainer_id = %s", [trainer_id])
    flash("Trainer removed. Their members now show 'No trainer' (ON DELETE SET NULL).", "success")
    return redirect(url_for("trainers"))


# ---------------------------------------------------------------------------
# Plans
# ---------------------------------------------------------------------------
@app.route("/plans")
def plans():
    rows = db.query("""
        SELECT p.*, COUNT(s.subscription_id) AS times_sold
        FROM subscription s
        RIGHT JOIN plan p ON p.plan_id = s.plan_id
        GROUP BY p.plan_id
        ORDER BY p.price
    """)
    return render_template("plans.html", plans=rows)


@app.route("/plans/new", methods=["GET", "POST"])
@app.route("/plans/<int:plan_id>/edit", methods=["GET", "POST"])
def plan_form(plan_id=None):
    current = None
    if plan_id:
        current = db.query("SELECT * FROM plan WHERE plan_id = %s", [plan_id], one=True)
    if request.method == "POST":
        vals = [form_value(k) for k in ("plan_name", "duration_months", "price")]
        try:
            if plan_id:
                db.execute("UPDATE plan SET plan_name=%s, duration_months=%s, price=%s WHERE plan_id=%s",
                           vals + [plan_id])
            else:
                db.execute("INSERT INTO plan (plan_name, duration_months, price) VALUES (%s, %s, %s)", vals)
            flash("Plan saved.", "success")
            return redirect(url_for("plans"))
        except psycopg.Error as exc:
            flash_db_error(exc)
    values = request.form if request.method == "POST" else (current or {})
    return render_template("form.html", title="Edit plan" if plan_id else "New plan",
                           fields=PLAN_FIELDS, values=values, back=url_for("plans"), submit="Save plan")


@app.route("/plans/<int:plan_id>/delete", methods=["POST"])
def plan_delete(plan_id):
    try:
        db.execute("DELETE FROM plan WHERE plan_id = %s", [plan_id])
        flash("Plan deleted.", "success")
    except psycopg.Error as exc:
        flash_db_error(exc)
    return redirect(url_for("plans"))


# ---------------------------------------------------------------------------
# Reports
# ---------------------------------------------------------------------------
@app.route("/reports")
def reports():
    results = []
    for r in REPORTS:
        cols, rows = db.query_table(r["sql"])
        results.append({**r, "cols": cols, "rows": rows})
    return render_template("reports.html", reports=results)


# ---------------------------------------------------------------------------
# Database browser (read-only): every table and view, its structure and rows
# ---------------------------------------------------------------------------
DB_TABLES = ["member", "trainer", "plan", "subscription", "payment", "attendance"]
DB_VIEWS = ["v_active_memberships", "v_member_dues"]
PAGE_SIZE = 50
CONSTRAINT_KINDS = {"p": "PRIMARY KEY", "f": "FOREIGN KEY", "u": "UNIQUE", "c": "CHECK"}


@app.route("/database")
def database():
    name = request.args.get("t", "member")
    if name not in DB_TABLES + DB_VIEWS:  # whitelist: only our own tables and views
        name = "member"
    is_view = name in DB_VIEWS
    try:
        page = max(1, int(request.args.get("page", 1)))
    except ValueError:
        page = 1

    counts = {t: db.query(sql.SQL("SELECT COUNT(*) AS n FROM {}").format(sql.Identifier(t)), one=True)["n"]
              for t in DB_TABLES + DB_VIEWS}
    columns = db.query("""
        SELECT column_name, data_type, character_maximum_length, numeric_precision, numeric_scale,
               is_nullable, column_default
        FROM information_schema.columns
        WHERE table_schema = 'public' AND table_name = %s
        ORDER BY ordinal_position
    """, [name])
    constraints, definition = [], None
    if is_view:
        definition = db.query("SELECT pg_get_viewdef(%s::regclass, true) AS d", [name], one=True)["d"]
    else:
        constraints = db.query("""
            SELECT conname, contype, pg_get_constraintdef(oid) AS def
            FROM pg_constraint
            WHERE conrelid = %s::regclass
            ORDER BY CASE contype WHEN 'p' THEN 1 WHEN 'f' THEN 2 WHEN 'u' THEN 3 ELSE 4 END, conname
        """, [name])
        for c in constraints:
            c["kind"] = CONSTRAINT_KINDS.get(c["contype"], c["contype"])

    total = counts[name]
    pages = max(1, -(-total // PAGE_SIZE))
    page = min(page, pages)
    cols, rows = db.query_table(
        sql.SQL("SELECT * FROM {} ORDER BY 1 LIMIT %s OFFSET %s").format(sql.Identifier(name)),
        [PAGE_SIZE, (page - 1) * PAGE_SIZE])
    pk_cols = set()
    fk_cols = set()
    for c in constraints:
        inside = c["def"].split("(", 1)[1].split(")", 1)[0] if "(" in c["def"] else ""
        names = {x.strip() for x in inside.split(",")}
        if c["contype"] == "p":
            pk_cols |= names
        elif c["contype"] == "f":
            fk_cols |= names
    return render_template("database.html", name=name, is_view=is_view, tables=DB_TABLES, views=DB_VIEWS,
                           counts=counts, columns=columns, constraints=constraints, definition=definition,
                           cols=cols, rows=rows, page=page, pages=pages, total=total,
                           pk_cols=pk_cols, fk_cols=fk_cols, page_size=PAGE_SIZE)


@app.route("/reset-demo", methods=["POST"])
def reset_demo():
    db.run_setup(reset=True)
    flash("Demo data reset. All dates are fresh relative to today.", "success")
    return redirect(url_for("dashboard"))


if __name__ == "__main__":
    app.run(debug=True, host="0.0.0.0", port=int(os.environ.get("PORT", 5000)))
