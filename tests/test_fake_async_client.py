"""Tests for ``FakeSecretManagerServiceAsyncClient``."""

import pytest

from pytest_gcpsecretmanager.exceptions import NotFound
from pytest_gcpsecretmanager.fake_async_client import (
    FakeSecretManagerServiceAsyncClient,
)
from pytest_gcpsecretmanager.fake_client import _FailureInjector
from pytest_gcpsecretmanager.state import SecretStore
from pytest_gcpsecretmanager.types import SecretVersionState


@pytest.fixture()
def async_client():
    store = SecretStore()
    injector = _FailureInjector()
    FakeSecretManagerServiceAsyncClient._store = store
    FakeSecretManagerServiceAsyncClient._failure_injector = injector
    c = FakeSecretManagerServiceAsyncClient()
    yield c
    FakeSecretManagerServiceAsyncClient._store = None
    FakeSecretManagerServiceAsyncClient._failure_injector = None


async def test_create_secret(async_client):
    s = await async_client.create_secret(
        parent="projects/p", secret_id="s", secret={}
    )
    assert s.name == "projects/p/secrets/s"


async def test_add_and_access(async_client):
    await async_client.create_secret(
        parent="projects/p", secret_id="s", secret={}
    )
    v = await async_client.add_secret_version(
        parent="projects/p/secrets/s", payload={"data": b"async-hello"}
    )
    assert "versions/1" in v.name

    resp = await async_client.access_secret_version(
        name="projects/p/secrets/s/versions/1"
    )
    assert resp.payload.data == b"async-hello"


async def test_access_latest(async_client):
    await async_client.create_secret(
        parent="projects/p", secret_id="s", secret={}
    )
    await async_client.add_secret_version(
        parent="projects/p/secrets/s", payload={"data": b"v1"}
    )
    await async_client.add_secret_version(
        parent="projects/p/secrets/s", payload={"data": b"v2"}
    )
    resp = await async_client.access_secret_version(
        name="projects/p/secrets/s/versions/latest"
    )
    assert resp.payload.data == b"v2"


async def test_get_secret(async_client):
    await async_client.create_secret(
        parent="projects/p", secret_id="s", secret={}
    )
    s = await async_client.get_secret(name="projects/p/secrets/s")
    assert s.name == "projects/p/secrets/s"


async def test_get_secret_not_found(async_client):
    with pytest.raises(NotFound):
        await async_client.get_secret(name="projects/p/secrets/nope")


async def test_delete_secret(async_client):
    await async_client.create_secret(
        parent="projects/p", secret_id="s", secret={}
    )
    await async_client.delete_secret(name="projects/p/secrets/s")
    with pytest.raises(NotFound):
        await async_client.get_secret(name="projects/p/secrets/s")


async def test_list_secrets(async_client):
    await async_client.create_secret(
        parent="projects/p", secret_id="a", secret={}
    )
    await async_client.create_secret(
        parent="projects/p", secret_id="b", secret={}
    )
    result = await async_client.list_secrets(parent="projects/p")
    assert len(result) == 2


async def test_get_secret_version(async_client):
    await async_client.create_secret(
        parent="projects/p", secret_id="s", secret={}
    )
    await async_client.add_secret_version(
        parent="projects/p/secrets/s", payload={"data": b"x"}
    )
    v = await async_client.get_secret_version(
        name="projects/p/secrets/s/versions/1"
    )
    assert v.state == SecretVersionState.ENABLED


async def test_list_secret_versions(async_client):
    await async_client.create_secret(
        parent="projects/p", secret_id="s", secret={}
    )
    await async_client.add_secret_version(
        parent="projects/p/secrets/s", payload={"data": b"a"}
    )
    await async_client.add_secret_version(
        parent="projects/p/secrets/s", payload={"data": b"b"}
    )
    versions = await async_client.list_secret_versions(
        parent="projects/p/secrets/s"
    )
    assert len(versions) == 2


async def test_disable_version(async_client):
    await async_client.create_secret(
        parent="projects/p", secret_id="s", secret={}
    )
    await async_client.add_secret_version(
        parent="projects/p/secrets/s", payload={"data": b"x"}
    )
    v = await async_client.disable_secret_version(
        name="projects/p/secrets/s/versions/1"
    )
    assert v.state == SecretVersionState.DISABLED


async def test_enable_version(async_client):
    await async_client.create_secret(
        parent="projects/p", secret_id="s", secret={}
    )
    await async_client.add_secret_version(
        parent="projects/p/secrets/s", payload={"data": b"x"}
    )
    await async_client.disable_secret_version(
        name="projects/p/secrets/s/versions/1"
    )
    v = await async_client.enable_secret_version(
        name="projects/p/secrets/s/versions/1"
    )
    assert v.state == SecretVersionState.ENABLED


async def test_destroy_version(async_client):
    await async_client.create_secret(
        parent="projects/p", secret_id="s", secret={}
    )
    await async_client.add_secret_version(
        parent="projects/p/secrets/s", payload={"data": b"x"}
    )
    v = await async_client.destroy_secret_version(
        name="projects/p/secrets/s/versions/1"
    )
    assert v.state == SecretVersionState.DESTROYED


async def test_static_helpers():
    assert (
        FakeSecretManagerServiceAsyncClient.secret_path("p", "s")
        == "projects/p/secrets/s"
    )
    assert (
        FakeSecretManagerServiceAsyncClient.secret_version_path("p", "s", "1")
        == "projects/p/secrets/s/versions/1"
    )


async def test_dict_request(async_client):
    await async_client.create_secret(
        request={"parent": "projects/p", "secret_id": "s"}
    )
    await async_client.add_secret_version(
        request={
            "parent": "projects/p/secrets/s",
            "payload": {"data": b"val"},
        }
    )
    resp = await async_client.access_secret_version(
        request={"name": "projects/p/secrets/s/versions/1"}
    )
    assert resp.payload.data == b"val"
