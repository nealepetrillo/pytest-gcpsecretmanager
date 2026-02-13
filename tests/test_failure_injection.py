"""Tests for failure injection in both sync and async clients."""

import pytest

from pytest_gcpsecretmanager.exceptions import (
    DeadlineExceeded,
    NotFound,
    PermissionDenied,
    ResourceExhausted,
)
from pytest_gcpsecretmanager.fake_async_client import (
    FakeSecretManagerServiceAsyncClient,
)
from pytest_gcpsecretmanager.fake_client import (
    FakeSecretManagerServiceClient,
    _FailureInjector,
)
from pytest_gcpsecretmanager.state import SecretStore


@pytest.fixture()
def setup():
    store = SecretStore()
    injector = _FailureInjector()
    FakeSecretManagerServiceClient._store = store
    FakeSecretManagerServiceClient._failure_injector = injector
    FakeSecretManagerServiceAsyncClient._store = store
    FakeSecretManagerServiceAsyncClient._failure_injector = injector
    store.set_secret("s", "value")
    yield store, injector, FakeSecretManagerServiceClient(), FakeSecretManagerServiceAsyncClient()
    FakeSecretManagerServiceClient._store = None
    FakeSecretManagerServiceClient._failure_injector = None
    FakeSecretManagerServiceAsyncClient._store = None
    FakeSecretManagerServiceAsyncClient._failure_injector = None


class TestTransientFailureSync:
    def test_fails_then_succeeds(self, setup):
        store, injector, client, _ = setup
        injector.add_transient_failure(
            "access_secret_version", DeadlineExceeded("timeout"), count=2
        )
        with pytest.raises(DeadlineExceeded):
            client.access_secret_version(
                name="projects/test-project/secrets/s/versions/latest"
            )
        with pytest.raises(DeadlineExceeded):
            client.access_secret_version(
                name="projects/test-project/secrets/s/versions/latest"
            )
        # Third call succeeds
        resp = client.access_secret_version(
            name="projects/test-project/secrets/s/versions/latest"
        )
        assert resp.payload.data == b"value"

    def test_count_one(self, setup):
        _, injector, client, _ = setup
        injector.add_transient_failure(
            "access_secret_version", NotFound("gone"), count=1
        )
        with pytest.raises(NotFound):
            client.access_secret_version(
                name="projects/test-project/secrets/s/versions/latest"
            )
        resp = client.access_secret_version(
            name="projects/test-project/secrets/s/versions/latest"
        )
        assert resp.payload.data == b"value"


class TestPermanentFailureSync:
    def test_always_fails(self, setup):
        _, injector, client, _ = setup
        injector.add_permanent_failure(
            "access_secret_version", PermissionDenied("denied")
        )
        for _ in range(5):
            with pytest.raises(PermissionDenied):
                client.access_secret_version(
                    name="projects/test-project/secrets/s/versions/latest"
                )


class TestClear:
    def test_clear_removes_failures(self, setup):
        _, injector, client, _ = setup
        injector.add_permanent_failure(
            "access_secret_version", PermissionDenied("denied")
        )
        with pytest.raises(PermissionDenied):
            client.access_secret_version(
                name="projects/test-project/secrets/s/versions/latest"
            )
        injector.clear()
        resp = client.access_secret_version(
            name="projects/test-project/secrets/s/versions/latest"
        )
        assert resp.payload.data == b"value"


class TestMultiMethod:
    def test_different_methods(self, setup):
        _, injector, client, _ = setup
        injector.add_permanent_failure(
            "get_secret", NotFound("nope")
        )
        # access_secret_version should still work
        resp = client.access_secret_version(
            name="projects/test-project/secrets/s/versions/latest"
        )
        assert resp.payload.data == b"value"
        # get_secret should fail
        with pytest.raises(NotFound):
            client.get_secret(name="projects/test-project/secrets/s")


class TestTransientFailureAsync:
    async def test_fails_then_succeeds(self, setup):
        _, injector, _, async_client = setup
        injector.add_transient_failure(
            "access_secret_version", ResourceExhausted("rate limited"), count=2
        )
        with pytest.raises(ResourceExhausted):
            await async_client.access_secret_version(
                name="projects/test-project/secrets/s/versions/latest"
            )
        with pytest.raises(ResourceExhausted):
            await async_client.access_secret_version(
                name="projects/test-project/secrets/s/versions/latest"
            )
        resp = await async_client.access_secret_version(
            name="projects/test-project/secrets/s/versions/latest"
        )
        assert resp.payload.data == b"value"


class TestPermanentFailureAsync:
    async def test_always_fails(self, setup):
        _, injector, _, async_client = setup
        injector.add_permanent_failure(
            "access_secret_version", PermissionDenied("denied")
        )
        for _ in range(3):
            with pytest.raises(PermissionDenied):
                await async_client.access_secret_version(
                    name="projects/test-project/secrets/s/versions/latest"
                )
