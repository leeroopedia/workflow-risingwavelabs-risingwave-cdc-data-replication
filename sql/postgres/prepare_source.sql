-- PostgreSQL Source Database Preparation
-- =======================================
-- Run this against your PostgreSQL source to enable CDC and create sample tables.
--
-- Prerequisites:
--   PostgreSQL 12+ with wal_level=logical
--   User with REPLICATION privilege

-- Create sample tables
CREATE TABLE IF NOT EXISTS person (
    "id" INT PRIMARY KEY,
    "name" VARCHAR(64),
    "email_address" VARCHAR(200),
    "credit_card" VARCHAR(200),
    "city" VARCHAR(200)
);

-- Set REPLICA IDENTITY FULL so UPDATE and DELETE events include all column values
ALTER TABLE public.person REPLICA IDENTITY FULL;

-- Create a publication for the table (required for logical replication)
CREATE PUBLICATION rw_publication FOR TABLE public.person;

-- Create sample orders table
CREATE TABLE IF NOT EXISTS orders (
    O_ORDERKEY BIGINT PRIMARY KEY,
    O_CUSTKEY BIGINT,
    O_ORDERSTATUS VARCHAR(1),
    O_TOTALPRICE DECIMAL(15, 2),
    O_ORDERDATE DATE,
    O_ORDERPRIORITY VARCHAR(15),
    O_CLERK VARCHAR(15),
    O_SHIPPRIORITY BIGINT,
    O_COMMENT VARCHAR(79)
);

ALTER TABLE public.orders REPLICA IDENTITY FULL;

-- Add orders to the publication
ALTER PUBLICATION rw_publication ADD TABLE public.orders;

-- Insert sample data
INSERT INTO person ("id", "name", "email_address", "credit_card", "city") VALUES
    (1000, 'Alice Smith', 'alice@example.com', '4111111111111111', 'New York'),
    (1001, 'Bob Jones', 'bob@example.com', '4222222222222222', 'San Francisco'),
    (1002, 'Carol White', 'carol@example.com', '4333333333333333', 'New York'),
    (1003, 'Dave Brown', 'dave@example.com', '4444444444444444', 'Chicago'),
    (1004, 'Eve Davis', 'eve@example.com', '4555555555555555', 'San Francisco'),
    (1005, 'Frank Miller', 'frank@example.com', '4666666666666666', 'Chicago'),
    (1006, 'Grace Wilson', 'grace@example.com', '4777777777777777', 'New York'),
    (1007, 'Hank Moore', 'hank@example.com', '4888888888888888', 'Boston'),
    (1008, 'Ivy Taylor', 'ivy@example.com', '4999999999999999', 'Boston'),
    (1009, 'Jack Anderson', 'jack@example.com', '4000000000000000', 'Chicago');
