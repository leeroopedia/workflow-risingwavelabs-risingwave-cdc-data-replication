# CDC Data Replication with RisingWave

> Capture database changes in real time and replicate them into RisingWave for streaming transformations and downstream distribution.

## Overview

### What is this?

This workflow sets up **Change Data Capture (CDC)** pipelines using [RisingWave](https://github.com/risingwavelabs/risingwave), a Postgres-compatible streaming database. It connects directly to operational databases (MySQL, PostgreSQL, MongoDB), captures every INSERT, UPDATE, and DELETE from transaction logs, and materializes those changes into continuously-updated tables and views inside RisingWave.

### Why use this?

Without CDC replication, keeping an analytics system in sync with production databases typically requires scheduled batch ETL jobs that introduce latency (minutes to hours) and operational complexity. This workflow provides:

- **Sub-second latency** — changes appear in RisingWave almost immediately after they occur in the source database.
- **No external CDC infrastructure** — RisingWave embeds a Debezium-based CDC engine, so you don't need to deploy and manage a separate Kafka Connect cluster.
- **SQL-native transformations** — once data arrives, you transform it with standard SQL materialized views rather than custom code.

### When to use this?

Use this workflow when you need to:

- Build real-time dashboards from OLTP database data
- Synchronize data across systems with minimal delay
- Feed downstream analytics, search indices, or data lakes with change events
- Join CDC streams with other event sources (e.g., Kafka topics) in real time

**Example use cases:**

- Replicate a MySQL `orders` table into RisingWave, aggregate by status, and sink the result to Kafka for downstream consumers
- Mirror a PostgreSQL `users` table and build a continuously-updated `city_population` materialized view
- Capture MongoDB document changes and flatten JSONB payloads into relational columns

---

## Quick Start

### Prerequisites

- Docker and Docker Compose (for running RisingWave and source databases)
- Python 3.10+
- `psql` client (for ad-hoc queries against RisingWave)

### Installation

```bash
git clone https://github.com/leeroopedia/workflow-risingwavelabs-risingwave-cdc-data-replication.git
cd workflow-risingwavelabs-risingwave-cdc-data-replication
pip install -r requirements.txt
```

### Basic Usage (PostgreSQL CDC Example)

```bash
# 1. Start RisingWave + PostgreSQL source
python scripts/setup_docker.py --source postgres

# 2. Prepare the source database with sample data
psql -h localhost -p 5432 -U myuser -d mydb -f sql/postgres/prepare_source.sql

# 3. Run the full pipeline (edit config/pipeline_config.yaml to enable postgres first)
python scripts/run_pipeline.py --source postgres --config config/pipeline_config.yaml

# 4. Query the replicated data in RisingWave
psql -h localhost -p 4566 -U root -d dev -c "SELECT * FROM city_population;"

# 5. Tear down when done
python scripts/setup_docker.py --down
```

---

## Project Structure

```
workflow-risingwavelabs-risingwave-cdc-data-replication/
├── README.md
├── requirements.txt
├── .gitignore
├── config/
│   └── pipeline_config.yaml         # Central pipeline configuration
├── docker/
│   ├── docker-compose.yml            # Base: RisingWave + MinIO + metadata store
│   ├── docker-compose.mysql-cdc.yml  # Extension: MySQL source
│   └── docker-compose.postgres-cdc.yml  # Extension: PostgreSQL source
├── sql/
│   ├── mysql/
│   │   ├── prepare_source.sql        # MySQL: enable binlog, create tables, seed data
│   │   └── create_cdc_table.sql      # MySQL: CREATE TABLE ... WITH (connector='mysql-cdc')
│   ├── postgres/
│   │   ├── prepare_source.sql        # PostgreSQL: enable WAL, publications, seed data
│   │   └── create_cdc_table.sql      # PostgreSQL: CREATE TABLE ... WITH (connector='postgres-cdc')
│   ├── mongodb/
│   │   └── create_cdc_table.sql      # MongoDB: CREATE TABLE ... WITH (connector='mongodb-cdc')
│   ├── transformations/
│   │   └── create_materialized_views.sql  # Materialized views on CDC tables
│   └── sinks/
│       ├── create_kafka_sink.sql     # Kafka sink (Debezium JSON format)
│       └── create_jdbc_sink.sql      # JDBC sink (downstream database)
├── src/
│   ├── __init__.py
│   ├── validators/                   # Pre-flight checks for source databases
│   │   ├── __init__.py
│   │   ├── mysql_validator.py        # Check binlog format, GTID, server_id
│   │   └── postgres_validator.py     # Check wal_level, replication slots, publications
│   ├── connectors/                   # RisingWave interaction layer
│   │   ├── __init__.py
│   │   ├── risingwave_client.py      # psycopg2 wrapper for RisingWave DDL/DML
│   │   └── cdc_source.py            # Programmatic CDC table DDL generation
│   └── utils/
│       ├── __init__.py
│       └── config_loader.py          # YAML + env-var config loading
├── scripts/                          # Entry points
│   ├── run_pipeline.py               # Full 6-step pipeline orchestrator
│   ├── validate_source.py            # Standalone source validation
│   ├── verify_snapshot.py            # Check CDC snapshot progress
│   └── setup_docker.py              # Docker Compose helper
└── tests/
    ├── __init__.py
    └── test_cdc_source.py            # Unit tests for DDL generation
```

**Why this structure?** CDC replication is a data pipeline workflow with distinct phases: source preparation, connector setup, transformation, and delivery. The repository separates these concerns into `sql/` (declarative DDL organized by database type), `src/` (reusable Python modules for validation and connection), and `scripts/` (executable entry points). Docker Compose files are layered so you only start the services you need.

---

## Configuration

All settings live in `config/pipeline_config.yaml`. You can override any value with environment variables.

### Key Parameters

| Parameter | Description | Default |
|-----------|-------------|---------|
| `risingwave.host` | RisingWave frontend host | `localhost` |
| `risingwave.port` | RisingWave frontend port | `4566` |
| `sources.mysql.enabled` | Enable MySQL CDC source | `false` |
| `sources.mysql.hostname` | MySQL server host | `mysql` |
| `sources.mysql.port` | MySQL server port | `3306` |
| `sources.mysql.server_id` | Unique server ID for the CDC reader | `2` |
| `sources.postgres.enabled` | Enable PostgreSQL CDC source | `false` |
| `sources.postgres.hostname` | PostgreSQL server host | `postgres` |
| `sources.postgres.port` | PostgreSQL server port | `5432` |
| `sources.mongodb.enabled` | Enable MongoDB CDC source | `false` |
| `sources.mongodb.url` | MongoDB connection string | `mongodb://mongodb:27017/?replicaSet=rs0` |
| `sinks.kafka.enabled` | Enable Kafka downstream sink | `false` |
| `sinks.jdbc.enabled` | Enable JDBC downstream sink | `false` |

### Environment Variable Overrides

| Environment Variable | Overrides |
|---------------------|-----------|
| `RW_HOST` | `risingwave.host` |
| `RW_PORT` | `risingwave.port` |
| `MYSQL_HOST` | `sources.mysql.hostname` |
| `MYSQL_PASSWORD` | `sources.mysql.password` |
| `PG_HOST` | `sources.postgres.hostname` |
| `PG_PASSWORD` | `sources.postgres.password` |
| `MONGODB_URL` | `sources.mongodb.url` |

---

## Detailed Usage

### Step-by-Step Guide

The pipeline follows six steps, matching the [RisingWave CDC documentation](https://docs.risingwave.com/ingest/cdc-ingestion):

#### Step 1: Prepare Source Database

Configure your source database for change data capture:

**MySQL:**
```bash
# The Docker Compose file already configures binlog_format=ROW. For manual setups:
mysql -u root -p -e "SET GLOBAL binlog_format = 'ROW';"
mysql -u root -p -e "SET GLOBAL binlog_row_image = 'FULL';"
```

**PostgreSQL:**
```bash
# The Docker Compose file sets wal_level=logical. For manual setups:
psql -c "ALTER SYSTEM SET wal_level = logical;"
# Then restart PostgreSQL
```

#### Step 2: Deploy RisingWave

```bash
# Start RisingWave with MySQL source
python scripts/setup_docker.py --source mysql

# Or with PostgreSQL source
python scripts/setup_docker.py --source postgres
```

#### Step 3: Create CDC Source Tables

```bash
# Apply the CDC table definitions to RisingWave
psql -h localhost -p 4566 -U root -d dev -f sql/mysql/create_cdc_table.sql
# or
psql -h localhost -p 4566 -U root -d dev -f sql/postgres/create_cdc_table.sql
```

#### Step 4: Verify Initial Snapshot

```bash
python scripts/verify_snapshot.py --all
# or check a specific table
python scripts/verify_snapshot.py --table orders_rw --expected-count 5
```

#### Step 5: Create Transformations

```bash
psql -h localhost -p 4566 -U root -d dev -f sql/transformations/create_materialized_views.sql
```

#### Step 6: (Optional) Sink to Downstream

```bash
psql -h localhost -p 4566 -U root -d dev -f sql/sinks/create_kafka_sink.sql
```

### Advanced Options

Run the complete pipeline with one command:

```bash
python scripts/run_pipeline.py --config config/pipeline_config.yaml --source mysql
```

Validate a source database independently:

```bash
python scripts/validate_source.py mysql --host 192.168.1.10 --port 3306 --user cdc_user --password secret
python scripts/validate_source.py postgres --host 192.168.1.20 --port 5432 --user replicator --password secret
```

---

## Development

### Running Tests

```bash
# Unit tests (no database required)
python -m pytest tests/ -v

# Or run directly
python tests/test_cdc_source.py
```

### Code Style

Python code follows standard conventions. Format with:

```bash
python -m black src/ scripts/ tests/
```

---

## References

- [RisingWave GitHub Repository](https://github.com/risingwavelabs/risingwave)
- [RisingWave CDC Ingestion Guide](https://docs.risingwave.com/ingest/cdc-ingestion)
- [RisingWave Documentation](https://docs.risingwave.com)
- [Debezium Documentation](https://debezium.io/documentation/)

---

## License

This workflow is provided under the [Apache License 2.0](https://www.apache.org/licenses/LICENSE-2.0), consistent with the RisingWave project.
