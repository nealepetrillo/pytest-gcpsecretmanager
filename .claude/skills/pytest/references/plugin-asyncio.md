# pytest-asyncio: Async Test Support

## Installation
```bash
pip install pytest-asyncio
```
Requires Python >= 3.10.

## Modes

### strict (default)
Must explicitly mark async tests and use `@pytest_asyncio.fixture` for async fixtures.
```python
import pytest

@pytest.mark.asyncio
async def test_something():
    result = await some_async_fn()
    assert result == expected
```

### auto
All async test functions automatically treated as asyncio tests. Both `@pytest.fixture` and `@pytest_asyncio.fixture` handled.
```ini
# pyproject.toml
[tool.pytest.ini_options]
asyncio_mode = "auto"
```
```python
# No decorator needed
async def test_something():
    result = await some_async_fn()
    assert result == expected
```

**auto mode is incompatible** with projects using multiple async libraries (e.g., trio).

## Event Loop Scope

Controls event loop lifetime. Default: function (max isolation).

```python
@pytest.mark.asyncio(loop_scope="module")  # shared across module
async def test_a(): ...

@pytest.mark.asyncio(loop_scope="session")  # shared across session
async def test_b(): ...
```

Available scopes: `function`, `class`, `module`, `package`, `session`

## Configuration Options

| Option | Default | Description |
|--------|---------|-------------|
| `asyncio_mode` | `strict` | `strict` or `auto` |
| `asyncio_default_test_loop_scope` | `function` | Default loop scope for tests |
| `asyncio_default_fixture_loop_scope` | fixture scope | Default loop scope for fixtures |
| `asyncio_debug` | `false` | Enable asyncio debug mode |

CLI overrides: `--asyncio-mode`, `--asyncio-debug`

## Async Fixtures

### strict mode
```python
import pytest_asyncio

@pytest_asyncio.fixture
async def db_connection():
    conn = await create_connection()
    yield conn
    await conn.close()

@pytest.mark.asyncio
async def test_query(db_connection):
    result = await db_connection.execute("SELECT 1")
    assert result == 1
```

### auto mode
```python
@pytest.fixture  # works in auto mode
async def db_connection():
    conn = await create_connection()
    yield conn
    await conn.close()
```

**Important**: In strict mode, use `@pytest_asyncio.fixture` (not `@pytest.fixture`) for proper loop handling.

## Patterns

### Parametrized async tests
```python
@pytest.mark.asyncio
@pytest.mark.parametrize("value", [1, 2, 3])
async def test_double(value):
    result = await async_double(value)
    assert result == value * 2
```

### Class-based
```python
@pytest.mark.asyncio
class TestAsyncOps:
    async def test_op1(self):
        assert await async_op() == "result"
```

### Session-scoped async fixture
```python
@pytest_asyncio.fixture(scope="session")
async def app():
    app = await create_app()
    yield app
    await app.shutdown()
```

## Important Notes

- Tests run **sequentially** (no concurrent async test execution)
- `unittest.TestCase` subclasses **not supported** -- use `unittest.IsolatedAsyncioTestCase`
- Event loop redefinition via `event_loop` fixture is **deprecated** (v0.23+) -- use `loop_scope` config
- Neighboring tests should use **identical loop scopes** for clarity
