-- Create JDBC Sink for Database Replication
-- ===========================================
-- Forwards transformed data to a downstream PostgreSQL or MySQL database
-- via the JDBC connector.

CREATE SINK IF NOT EXISTS orders_jdbc_sink
FROM orders_by_status
WITH (
    connector = 'jdbc',
    jdbc.url = 'jdbc:postgresql://downstream-db:5432/analytics?user=analyst&password=secret',
    table.name = 'orders_summary',
    type = 'upsert',
    primary_key = 'status'
);
