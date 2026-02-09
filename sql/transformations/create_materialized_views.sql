-- Materialized Views for CDC Data Transformations
-- =================================================
-- Run against RisingWave after CDC source tables are created.
-- These views continuously process CDC change events in real time.

-- Aggregate: count of persons per city
CREATE MATERIALIZED VIEW IF NOT EXISTS city_population AS
SELECT
    city,
    COUNT(*) AS population
FROM
    person
GROUP BY
    city;

-- Aggregate: count of all lineitems
CREATE MATERIALIZED VIEW IF NOT EXISTS lineitem_count AS
SELECT
    COUNT(*) AS cnt
FROM
    lineitem_rw;

-- Aggregate: total order value by status
CREATE MATERIALIZED VIEW IF NOT EXISTS orders_by_status AS
SELECT
    O_ORDERSTATUS AS status,
    COUNT(*) AS order_count,
    SUM(O_TOTALPRICE) AS total_value
FROM
    orders_rw
GROUP BY
    O_ORDERSTATUS;

-- MongoDB: flatten JSONB payloads into relational columns
CREATE MATERIALIZED VIEW IF NOT EXISTS normalized_users AS
SELECT
    payload ->> 'name' AS name,
    payload ->> 'email' AS email,
    payload ->> 'address' AS address
FROM
    users;
