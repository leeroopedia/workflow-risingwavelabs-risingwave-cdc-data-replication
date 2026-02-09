-- Create Kafka Sink for Downstream Distribution
-- ================================================
-- Forwards CDC-transformed data to a Kafka topic in Debezium JSON format,
-- enabling downstream consumers to process change events.

SET sink_decouple = false;

CREATE SINK IF NOT EXISTS orders_status_sink
FROM orders_by_status
WITH (
    connector = 'kafka',
    properties.bootstrap.server = 'message_queue:29092',
    topic = 'orders_by_status',
    primary_key = 'status'
) FORMAT DEBEZIUM ENCODE JSON;

CREATE SINK IF NOT EXISTS city_population_sink
FROM city_population
WITH (
    connector = 'kafka',
    properties.bootstrap.server = 'message_queue:29092',
    topic = 'city_population',
    primary_key = 'city'
) FORMAT DEBEZIUM ENCODE JSON;
