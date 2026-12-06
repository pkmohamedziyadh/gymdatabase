-- =====================================================================
--  Gym Management System - Database Schema (PostgreSQL)
--  DBMS Mini Project | 5th Semester B.Tech CSE | S-VYASA
--  Normalized up to 3NF | 6 tables | 5 relationships
-- =====================================================================

-- Drop in reverse dependency order so the script can be re-run safely
-- (CASCADE also removes any views built on these tables)
DROP TABLE IF EXISTS attendance   CASCADE;
DROP TABLE IF EXISTS payment      CASCADE;
DROP TABLE IF EXISTS subscription CASCADE;
DROP TABLE IF EXISTS plan         CASCADE;
DROP TABLE IF EXISTS trainer      CASCADE;
DROP TABLE IF EXISTS member       CASCADE;


-- ---------------------------------------------------------------------
-- 1. MEMBER : people who join the gym
-- ---------------------------------------------------------------------
CREATE TABLE member (
    member_id   SERIAL        PRIMARY KEY,
    name        VARCHAR(60)   NOT NULL,
    phone       CHAR(10)      NOT NULL UNIQUE
                              CHECK (phone ~ '^[6-9][0-9]{9}$'),   -- valid Indian mobile
    email       VARCHAR(80)   UNIQUE,
    gender      CHAR(1)       NOT NULL
                              CHECK (gender IN ('M', 'F', 'O')),
    dob         DATE          NOT NULL
                              CHECK (dob > DATE '1940-01-01'),
    join_date   DATE          NOT NULL DEFAULT CURRENT_DATE,
    status      VARCHAR(10)   NOT NULL DEFAULT 'Active'
                              CHECK (status IN ('Active', 'Inactive'))
);


-- ---------------------------------------------------------------------
-- 2. TRAINER : staff who guide members
-- ---------------------------------------------------------------------
CREATE TABLE trainer (
    trainer_id      SERIAL        PRIMARY KEY,
    name            VARCHAR(60)   NOT NULL,
    phone           CHAR(10)      NOT NULL UNIQUE
                                  CHECK (phone ~ '^[6-9][0-9]{9}$'),
    specialization  VARCHAR(40)   NOT NULL,
    salary          NUMERIC(10,2) NOT NULL CHECK (salary > 0),
    hire_date       DATE          NOT NULL DEFAULT CURRENT_DATE
);


-- ---------------------------------------------------------------------
-- 3. PLAN : membership packages offered by the gym
-- ---------------------------------------------------------------------
CREATE TABLE plan (
    plan_id          SERIAL        PRIMARY KEY,
    plan_name        VARCHAR(40)   NOT NULL UNIQUE,
    duration_months  INT           NOT NULL
                                   CHECK (duration_months BETWEEN 1 AND 24),
    price            NUMERIC(10,2) NOT NULL CHECK (price > 0)
);


-- ---------------------------------------------------------------------
-- 4. SUBSCRIPTION : a member buying a plan for a period
--    (resolves the M:N between MEMBER and PLAN; trainer is optional)
-- ---------------------------------------------------------------------
CREATE TABLE subscription (
    subscription_id  SERIAL  PRIMARY KEY,
    member_id        INT     NOT NULL
                             REFERENCES member(member_id)  ON DELETE CASCADE,
    plan_id          INT     NOT NULL
                             REFERENCES plan(plan_id)      ON DELETE RESTRICT,
    trainer_id       INT     NULL
                             REFERENCES trainer(trainer_id) ON DELETE SET NULL,
    start_date       DATE    NOT NULL DEFAULT CURRENT_DATE,
    end_date         DATE    NOT NULL,
    CHECK (end_date > start_date)
);


-- ---------------------------------------------------------------------
-- 5. PAYMENT : money paid against a subscription (instalments allowed)
-- ---------------------------------------------------------------------
CREATE TABLE payment (
    payment_id       SERIAL        PRIMARY KEY,
    subscription_id  INT           NOT NULL
                                   REFERENCES subscription(subscription_id) ON DELETE CASCADE,
    amount           NUMERIC(10,2) NOT NULL CHECK (amount > 0),
    payment_date     DATE          NOT NULL DEFAULT CURRENT_DATE,
    mode             VARCHAR(10)   NOT NULL DEFAULT 'UPI'
                                   CHECK (mode IN ('Cash', 'UPI', 'Card'))
);


-- ---------------------------------------------------------------------
-- 6. ATTENDANCE : daily gym check-ins
-- ---------------------------------------------------------------------
CREATE TABLE attendance (
    attendance_id  SERIAL  PRIMARY KEY,
    member_id      INT     NOT NULL
                           REFERENCES member(member_id) ON DELETE CASCADE,
    check_in_date  DATE    NOT NULL DEFAULT CURRENT_DATE,
    check_in_time  TIME    NOT NULL DEFAULT LOCALTIME(0),
    UNIQUE (member_id, check_in_date)          -- one check-in per member per day
);


-- Indexes on foreign keys (speed up joins and reports)
CREATE INDEX idx_sub_member     ON subscription(member_id);
CREATE INDEX idx_sub_plan       ON subscription(plan_id);
CREATE INDEX idx_sub_trainer    ON subscription(trainer_id);
CREATE INDEX idx_pay_sub        ON payment(subscription_id);
CREATE INDEX idx_att_member     ON attendance(member_id);
