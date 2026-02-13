"""pytest plugin entry point — hooks, fixtures, and marker registration."""

from __future__ import annotations

from collections.abc import Generator

import pytest

from pytest_gcpsecretmanager._patching import SecretManagerPatcher
from pytest_gcpsecretmanager.fake_async_client import (
    FakeSecretManagerServiceAsyncClient,
)
from pytest_gcpsecretmanager.fake_client import (
    FakeSecretManagerServiceClient,
    _FailureInjector,
)
from pytest_gcpsecretmanager.state import SecretStore


def pytest_configure(config: pytest.Config) -> None:
    config.addinivalue_line(
        "markers",
        "secret(secret_id, value, *, project=None): "
        "pre-populate a secret in the fake Secret Manager store.",
    )
    config.addinivalue_line(
        "markers",
        "secret_failure(method, exception, *, transient=False, count=1): "
        "inject a failure into a fake Secret Manager client method.",
    )


@pytest.fixture()
def secret_manager(
    request: pytest.FixtureRequest,
) -> Generator[SecretStore, None, None]:
    """Function-scoped fixture providing an in-memory ``SecretStore``.

    Patches ``SecretManagerServiceClient`` and
    ``SecretManagerServiceAsyncClient`` for the duration of the test.
    Processes ``@pytest.mark.secret`` and ``@pytest.mark.secret_failure``
    markers.
    """
    store = SecretStore()
    injector = _FailureInjector()

    # Wire class-level attributes so any new client instance uses this store
    FakeSecretManagerServiceClient._store = store
    FakeSecretManagerServiceClient._failure_injector = injector
    FakeSecretManagerServiceAsyncClient._store = store
    FakeSecretManagerServiceAsyncClient._failure_injector = injector

    patcher = SecretManagerPatcher()
    patcher.start()

    # Process markers
    for marker in request.node.iter_markers("secret"):
        _process_secret_marker(store, marker)
    for marker in request.node.iter_markers("secret_failure"):
        _process_failure_marker(injector, marker)

    yield store

    patcher.stop()
    FakeSecretManagerServiceClient._store = None
    FakeSecretManagerServiceClient._failure_injector = None
    FakeSecretManagerServiceAsyncClient._store = None
    FakeSecretManagerServiceAsyncClient._failure_injector = None


@pytest.fixture()
def secret_manager_client(
    secret_manager: SecretStore,
) -> FakeSecretManagerServiceClient:
    """Return a ``FakeSecretManagerServiceClient`` instance backed by the
    current test's ``SecretStore``."""
    return FakeSecretManagerServiceClient()


@pytest.fixture()
def secret_manager_async_client(
    secret_manager: SecretStore,
) -> FakeSecretManagerServiceAsyncClient:
    """Return a ``FakeSecretManagerServiceAsyncClient`` instance backed by the
    current test's ``SecretStore``."""
    return FakeSecretManagerServiceAsyncClient()


@pytest.fixture()
def secret_failure_injector(secret_manager: SecretStore) -> _FailureInjector:
    """Return the active ``_FailureInjector`` for programmatic failure injection."""
    assert FakeSecretManagerServiceClient._failure_injector is not None
    return FakeSecretManagerServiceClient._failure_injector


# ------------------------------------------------------------------
# Marker processing
# ------------------------------------------------------------------


def _process_secret_marker(store: SecretStore, marker: pytest.Mark) -> None:
    args = marker.args
    kwargs = marker.kwargs
    if len(args) < 2:
        raise pytest.UsageError(
            "@pytest.mark.secret requires at least two positional arguments: "
            "secret_id and value"
        )
    secret_id: str = args[0]
    value = args[1]
    project: str | None = kwargs.get("project")

    if isinstance(value, list):
        store.set_secret_sequence(secret_id, value, project=project)
    else:
        store.set_secret(secret_id, value, project=project)


def _process_failure_marker(injector: _FailureInjector, marker: pytest.Mark) -> None:
    args = marker.args
    kwargs = marker.kwargs
    if len(args) < 2:
        raise pytest.UsageError(
            "@pytest.mark.secret_failure requires at least two positional arguments: "
            "method and exception"
        )
    method: str = args[0]
    exception: Exception = args[1]
    transient: bool = kwargs.get("transient", False)
    count: int = kwargs.get("count", 1)

    if transient:
        injector.add_transient_failure(method, exception, count=count)
    else:
        injector.add_permanent_failure(method, exception)
