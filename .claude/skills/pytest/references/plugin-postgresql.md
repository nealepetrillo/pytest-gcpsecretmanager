# pytest-postgresql

## Installation
```bash
pip install pytest-postgresql
# Also install psycopg (v3):
pip install psycopg
```

## Quick Start
```python
def test_query(postgresql):
    with postgresql.cursor() as cur:
        cur.execute("CREATE TABLE t (id serial PRIMARY KEY, name text)")
        postgresql.commit()
        cur.execute("INSERT INTO t (name) VALUES ('Alice')")
        postgresql.commit()
        cur.execute("SELECT * FROM t")
        assert cur.fetchone()[1] == "Alice"
```

## Fixtures

| Fixture | Scope | Description |
|---------|-------|-------------|
| `postgresql` | function | Connected `psycopg.Connection` to fresh test DB |
| `postgresql_proc` | session | Starts/stops PostgreSQL server process |
| `postgresql_noproc` | session | Connects to existing PostgreSQL (Docker/CI) |

Each test gets a **clean database** (dropped/recreated between tests).

## Factory Functions

```python
from pytest_postgresql import factories

# Custom process fixture
pg_proc = factories.postgresql_proc(
    port=None,              # random port
    user="testuser",
    unixsocketdir="/var/run",
)

# Client fixture from process
pg = factories.postgresql("pg_proc", dbname="mydb")

# No-process (existing server)
pg_noproc = factories.postgresql_noproc(
    host="postgres-service", port=5432, user="ci", password="secret"
)
pg_ext = factories.postgresql("pg_noproc")
```

## Pre-populating Databases

The `load` parameter accepts SQL files, dotted import paths, or callables:
```python
def load_schema(host, port, user, dbname, password):
    # custom loading logic
    ...

pg_proc = factories.postgresql_proc(
    load=[
        Path("schema.sql"),           # SQL file
        "myapp.testing.load_data",    # importable function
        load_schema,                  # callable
    ]
)
```

Template database is populated **once per session**, then cloned per test (fast).

CLI alternative: `pytest --postgresql-populate-template=path/to/file.sql`

## Fixture Chaining

Layer multiple `postgresql_noproc` for progressive data:
```python
base_proc = factories.postgresql_proc(load=[load_schema])
seeded = factories.postgresql_noproc(depends_on="base_proc", load=[load_data])
more_seeded = factories.postgresql_noproc(depends_on="seeded", load=[load_more])
client = factories.postgresql("more_seeded")
```

## Configuration

Resolution order: factory args > CLI > pytest.ini

| CLI Flag | Factory Arg | Default |
|----------|-------------|---------|
| `--postgresql-exec` | `executable` | pg_config result |
| `--postgresql-host` | `host` | 127.0.0.1 |
| `--postgresql-port` | `port` | random/5432 |
| `--postgresql-user` | `user` | postgres |
| `--postgresql-password` | `password` | (empty) |
| `--postgresql-dbname` | `dbname` | test |
| `--postgresql-startparams` | `startparams` | -w |
| `--postgresql-unixsocketdir` | `unixsocket` | $TMPDIR |

## Docker Integration

```python
# conftest.py
pg_docker = factories.postgresql_noproc()
postgresql = factories.postgresql("pg_docker", dbname="test")
```
```bash
docker run --name pg -e POSTGRES_PASSWORD=secret -d postgres
pytest --postgresql-host=172.17.0.2 --postgresql-password=secret
```

## SQLAlchemy Integration

```python
@pytest.fixture
def db_session(postgresql):
    info = postgresql.info
    url = f"postgresql+psycopg://{info.user}:@{info.host}:{info.port}/{info.dbname}"
    engine = create_engine(url, poolclass=NullPool)
    Base.metadata.create_all(engine)
    Session = scoped_session(sessionmaker(bind=engine))
    yield Session()
    Session.close()
    Base.metadata.drop_all(engine)
```

## DatabaseJanitor (Advanced)

Manual database management outside fixtures:
```python
from pytest_postgresql.janitor import DatabaseJanitor

with DatabaseJanitor(
    user=pg_proc.user, host=pg_proc.host, port=pg_proc.port,
    dbname="custom_db", version=pg_proc.version, password="secret",
):
    with psycopg.connect(...) as conn:
        # use connection
        ...
```
