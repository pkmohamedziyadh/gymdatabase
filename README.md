# Iron Fitness — Gym Management System (DBMS Mini Project)

**Team Members:** Pk Mohamed Ziyadh, Amar Shadin P P, Farhan Av

![Iron Fitness on laptop and phone](docs/screenshots/preview.png)

A web app for a small gym: members, membership plans, trainers, payments (with instalments),
daily check-ins and six business reports. Built with **Flask + PostgreSQL**, normalized to **3NF**.

Works on phones (bottom tab bar) and laptops (sidebar), with light and dark mode.

## Project structure

```
app.py            Flask routes (all CRUD + reports)
db.py             PostgreSQL connection helpers, auto-setup of an empty database
reports.py        The 6 report queries (also shown on the Reports page via "Show SQL")
sql/
  01_schema.sql       CREATE TABLE statements with all constraints
  02_sample_data.sql  Sample data (dates relative to today)
  03_queries.sql      All assignment queries: CRUD, joins, subqueries, aggregates, views, reports
  04_views.sql        The 2 views used by the app
templates/        HTML pages (Jinja2)
docs/             ER diagram, query outputs, screenshots
static/style.css  Responsive design
```

## Run it on your laptop

1. Install PostgreSQL and create a database:
   ```
   createdb gymdb
   ```
2. Install Python packages:
   ```
   pip install -r requirements.txt
   ```
3. Tell the app where the database is (change user/password to yours):
   - macOS/Linux: `export DATABASE_URL=postgresql://postgres:postgres@localhost:5432/gymdb`
   - Windows (PowerShell): `$env:DATABASE_URL="postgresql://postgres:postgres@localhost:5432/gymdb"`
4. Start it:
   ```
   python app.py
   ```
   Open http://localhost:5000. On first start the tables and sample data are created automatically.

To open it on your phone, connect it to the same Wi-Fi and visit `http://<your-laptop-IP>:5000`.

## Deploy on Render

1. Push this folder to a GitHub repository.
2. On Render: **New → Blueprint**, pick the repo. `render.yaml` creates a free PostgreSQL database
   and the web service, and connects them.
3. The first start fills the empty database with the schema and sample data.

## Before a demo

Open **Reports → Reset demo data**. This reloads the sample data with dates relative to today, so
"expiring this week", "pending dues" and "at-risk members" always show results.

## Where each assignment requirement is demonstrated

| Requirement | In the app | In SQL |
|---|---|---|
| CRUD | Add/edit/delete members, trainers, plans, payments; check-in | `03_queries.sql` section A |
| Constraints | Try a wrong phone, duplicate plan name, double check-in → error shows the constraint name | `01_schema.sql` |
| Foreign keys | Deleting a member cascades; deleting a sold plan is blocked; deleting a trainer sets NULL | `01_schema.sql` |
| Joins | Trainers page (LEFT JOIN), Plans page (RIGHT JOIN), member pages (INNER) | section B |
| Subqueries | — | section C |
| Aggregates | Dashboard tiles, Reports | section D |
| Views | `v_active_memberships`, `v_member_dues` power the dashboard, payments and reports | section E |
| Reports | Reports page (6 reports, each with "Show SQL") | section F |
| Transaction | New subscription + first payment saved together (`conn.transaction()`) | `app.py` |
