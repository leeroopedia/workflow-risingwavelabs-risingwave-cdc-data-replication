-- MySQL Source Database Preparation
-- ==================================
-- Run this against your MySQL source to enable CDC and create sample tables.
--
-- Prerequisites:
--   MySQL 8.0+ with binlog_format=ROW, binlog_row_image=FULL
--   User with REPLICATION SLAVE and REPLICATION CLIENT privileges

-- Verify binlog configuration
SHOW VARIABLES LIKE 'binlog_format';
SHOW VARIABLES LIKE 'binlog_row_image';

-- Create sample database and tables
CREATE DATABASE IF NOT EXISTS mydb;
USE mydb;

-- Sample orders table
CREATE TABLE IF NOT EXISTS orders (
    order_id INT PRIMARY KEY,
    order_date BIGINT,
    customer_name VARCHAR(200),
    price DECIMAL(10, 2),
    product_id INT,
    order_status SMALLINT
);

-- Sample lineitem table (TPC-H style)
CREATE TABLE IF NOT EXISTS lineitem (
    L_ORDERKEY BIGINT,
    L_PARTKEY BIGINT,
    L_SUPPKEY BIGINT,
    L_LINENUMBER BIGINT,
    L_QUANTITY DECIMAL(15, 2),
    L_EXTENDEDPRICE DECIMAL(15, 2),
    L_DISCOUNT DECIMAL(15, 2),
    L_TAX DECIMAL(15, 2),
    L_RETURNFLAG VARCHAR(1),
    L_LINESTATUS VARCHAR(1),
    L_SHIPDATE DATE,
    L_COMMITDATE DATE,
    L_RECEIPTDATE DATE,
    L_SHIPINSTRUCT VARCHAR(25),
    L_SHIPMODE VARCHAR(10),
    L_COMMENT VARCHAR(44),
    PRIMARY KEY (L_ORDERKEY, L_LINENUMBER)
);

-- Insert sample data
INSERT INTO orders (order_id, order_date, customer_name, price, product_id, order_status) VALUES
    (1, 1558430840000, 'Alice', 10.50, 1, 1),
    (2, 1558430840001, 'Bob', 20.50, 2, 1),
    (3, 1558430840002, 'Carol', 18.50, 2, 1),
    (4, 1558430840003, 'Dave', 55.00, 3, 0),
    (5, 1558430840004, 'Eve', 12.75, 1, 1);
