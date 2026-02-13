# pytest-xdist: Parallel & Distributed Testing

## Installation
```bash
pip install pytest-xdist
pip install pytest-xdist[psutil]  # for CPU detection
```

## Quick Start
```bash
pytest -n auto                    # workers = physical CPU count
pytest -n 4                       # explicit 4 workers
pytest -n logical                 # logical CPU count (requires psutil)
pytest -n 0                       # disable xdist
```

## Distribution Modes (`--dist`)

| Mode | Behavior |
|------|----------|
| `load` (default) | Dynamic: sends tests to any free worker |
| `loadscope` | Groups by module (functions) or class (methods), distributes groups |
| `loadfile` | Groups by file, distributes groups atomically |
| `loadgroup` | Groups by `@pytest.mark.xdist_group("name")` marker |
| `worksteal` | Even initial distribution, then steals from busy workers |
| `each` | Sends entire suite to every worker (multi-platform testing) |
| `no` | Sequential (normal pytest) |

```bash
pytest -n auto --dist=loadscope   # keep module/class tests together
pytest -n auto --dist=loadfile    # keep file tests together
pytest -n auto --dist=worksteal   # balanced with fixture reuse
```

### xdist_group marker
```python
@pytest.mark.xdist_group("serial")
def test_a(): ...

@pytest.mark.xdist_group("serial")
def test_b(): ...
# Both run on same worker with --dist=loadgroup
```

## CLI Options

| Option | Description |
|--------|-------------|
| `-n NUM` / `-n auto` / `-n logical` | Worker count |
| `--dist=MODE` | Distribution mode |
| `--maxprocesses=NUM` | Cap workers (with `-n auto`) |
| `--max-worker-restart=NUM` | Max crash restarts before failing |
| `-f` / `--looponfail` | Re-run failures in loop until green |
| `--tx=SPEC` | Execution environment spec (remote) |
| `--rsyncdir=DIR` | Dirs to rsync to remote workers |

Custom worker count: set `PYTEST_XDIST_AUTO_NUM_WORKERS` env var or implement `pytest_xdist_auto_num_workers` hook.

## Worker Identification

### Fixture
```python
def test_db(worker_id):
    # "gw0", "gw1", ... or "master" when not distributed
    db_name = f"test_db_{worker_id}"
```

### Environment Variables
- `PYTEST_XDIST_WORKER` -- worker name (e.g., `"gw2"`)
- `PYTEST_XDIST_WORKER_COUNT` -- total workers
- `PYTEST_XDIST_TESTRUNUID` -- unique run ID

### Programmatic
```python
from xdist import is_xdist_worker, is_xdist_controller, get_xdist_worker_id
```

## Session-Scoped Fixtures with xdist

**Problem:** Each worker runs session fixtures independently, causing resource conflicts.

**Solution:** Use `filelock` for coordination:
```python
import json
from filelock import FileLock

@pytest.fixture(scope="session")
def db_schema(tmp_path_factory, worker_id):
    if worker_id == "master":
        # Not distributed, just create
        _create_schema()
        return

    root_tmp = tmp_path_factory.getbasetemp().parent
    lock = root_tmp / "db.lock"
    data_file = root_tmp / "db_ready.json"

    with FileLock(str(lock)):
        if not data_file.exists():
            _create_schema()
            data_file.write_text(json.dumps({"ready": True}))
```

### testrun_uid fixture
Unique identifier for the test run, shared across all workers. Use for creating unique resources per run.

## Per-Worker Resources

### Unique log files
```python
# conftest.py
def pytest_configure(config):
    worker = os.environ.get("PYTEST_XDIST_WORKER", "master")
    config.addinivalue_line("log_file", f"tests_{worker}.log")
```

### Separate databases
```python
@pytest.fixture(scope="session")
def db_url(worker_id):
    return f"postgresql://localhost/test_{worker_id}"
```

## Important Notes

- Tests must be **independent** -- no shared mutable state
- Test **ordering is not guaranteed** across workers
- `conftest.py` hooks run **once per worker**
- `-s`/`--capture=no` **does not work** with xdist
- stdout/stderr output ordering may be interleaved
- Each worker performs independent collection
- `--looponfail` watches filesystem and re-runs on changes
