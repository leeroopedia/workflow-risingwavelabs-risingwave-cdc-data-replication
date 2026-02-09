-- Create CDC Source Tables in RisingWave (PostgreSQL)
-- =====================================================
-- Run against RisingWave (psql -h localhost -p 4566 -d dev -U root)

-- Step 1: Store the PostgreSQL password as a RisingWave secret
CREATE SECRET IF NOT EXISTS postgres_pwd WITH (backend = 'meta') AS '123456';

-- Step 2: Create CDC table for 'person'
CREATE TABLE IF NOT EXISTS person (
    "id" INT,
    "name" VARCHAR,
    "email_address" VARCHAR,
    "credit_card" VARCHAR,
    "city" VARCHAR,
    PRIMARY KEY ("id")
) WITH (
    connector = 'postgres-cdc',
    hostname = 'postgres-source',
    port = '5432',
    username = 'myuser',
    password = secret postgres_pwd,
    database.name = 'mydb',
    schema.name = 'public',
    table.name = 'person',
    slot.name = 'person'
);

-- Step 3: Create CDC table for 'orders'
CREATE TABLE IF NOT EXISTS orders_rw (
    O_ORDERKEY BIGINT,
    O_CUSTKEY BIGINT,
    O_ORDERSTATUS VARCHAR,
    O_TOTALPRICE DECIMAL,
    O_ORDERDATE DATE,
    O_ORDERPRIORITY VARCHAR,
    O_CLERK VARCHAR,
    O_SHIPPRIORITY BIGINT,
    O_COMMENT VARCHAR,
    PRIMARY KEY (O_ORDERKEY)
) WITH (
    connector = 'postgres-cdc',
    hostname = 'postgres-source',
    port = '5432',
    username = 'myuser',
    password = secret postgres_pwd,
    database.name = 'mydb',
    schema.name = 'public',
    table.name = 'orders',
    slot.name = 'orders'
);
