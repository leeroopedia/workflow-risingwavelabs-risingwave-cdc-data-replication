-- Create CDC Source Tables in RisingWave (MongoDB)
-- ==================================================
-- Run against RisingWave (psql -h localhost -p 4566 -d dev -U root)
--
-- Prerequisites:
--   MongoDB running as a replica set
--   User with readAnyDatabase permission

CREATE TABLE IF NOT EXISTS users (
    _id JSONB PRIMARY KEY,
    payload JSONB
) WITH (
    connector = 'mongodb-cdc',
    mongodb.url = 'mongodb://mongodb:27017/?replicaSet=rs0',
    collection.name = 'random_data.*'
);
