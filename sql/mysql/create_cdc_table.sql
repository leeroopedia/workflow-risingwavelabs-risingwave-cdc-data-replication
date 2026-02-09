-- Create CDC Source Tables in RisingWave (MySQL)
-- ================================================
-- Run against RisingWave (psql -h localhost -p 4566 -d dev -U root)

-- Step 1: Store the MySQL password as a RisingWave secret
CREATE SECRET IF NOT EXISTS mysql_pwd WITH (backend = 'meta') AS '123456';

-- Step 2: Create a shared MySQL CDC source
-- A shared source allows multiple tables to reuse a single CDC connection.
CREATE SOURCE IF NOT EXISTS mysql_mydb WITH (
    connector = 'mysql-cdc',
    hostname = 'mysql',
    port = '3306',
    username = 'root',
    password = secret mysql_pwd,
    database.name = 'mydb',
    server.id = '2'
);

-- Step 3: Create CDC tables referencing the shared source
CREATE TABLE IF NOT EXISTS orders_rw (
    order_id INT,
    order_date BIGINT,
    customer_name VARCHAR,
    price DECIMAL,
    product_id INT,
    order_status SMALLINT,
    PRIMARY KEY (order_id)
) FROM mysql_mydb TABLE 'mydb.orders';

CREATE TABLE IF NOT EXISTS lineitem_rw (
    L_ORDERKEY BIGINT,
    L_PARTKEY BIGINT,
    L_SUPPKEY BIGINT,
    L_LINENUMBER BIGINT,
    L_QUANTITY DECIMAL,
    L_EXTENDEDPRICE DECIMAL,
    L_DISCOUNT DECIMAL,
    L_TAX DECIMAL,
    L_RETURNFLAG VARCHAR,
    L_LINESTATUS VARCHAR,
    L_SHIPDATE DATE,
    L_COMMITDATE DATE,
    L_RECEIPTDATE DATE,
    L_SHIPINSTRUCT VARCHAR,
    L_SHIPMODE VARCHAR,
    L_COMMENT VARCHAR,
    PRIMARY KEY (L_ORDERKEY, L_LINENUMBER)
) FROM mysql_mydb TABLE 'mydb.lineitem';
