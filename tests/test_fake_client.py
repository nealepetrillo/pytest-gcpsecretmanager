"""Tests for ``FakeSecretManagerServiceClient``."""

import pytest

from pytest_gcpsecretmanager.exceptions import NotFound
from pytest_gcpsecretmanager.fake_client import (
    FakeSecretManagerServiceClient,
    _FailureInjector,
)
from pytest_gcpsecretmanager.state import SecretStore
from pytest_gcpsecretmanager.types import SecretVersionState


@pytest.fixture()
def client():
    store = SecretStore()
    injector = _FailureInjector()
    FakeSecretManagerServiceClient._store = store
    FakeSecretManagerServiceClient._failure_injector = injector
    c = FakeSecretManagerServiceClient()
    yield c
    FakeSecretManagerServiceClient._store = None
    FakeSecretManagerServiceClient._failure_injector = None


class TestStaticHelpers:
    def test_secret_path(self):
        assert (
            FakeSecretManagerServiceClient.secret_path("my-proj", "my-secret")
            == "projects/my-proj/secrets/my-secret"
        )

    def test_secret_version_path(self):
        assert (
            FakeSecretManagerServiceClient.secret_version_path("p", "s", "3")
            == "projects/p/secrets/s/versions/3"
        )


class TestCreateSecret:
    def test_keyword_args(self, client):
        s = client.create_secret(parent="projects/p", secret_id="s", secret={})
        assert s.name == "projects/p/secrets/s"

    def test_dict_request(self, client):
        s = client.create_secret(
            request={"parent": "projects/p", "secret_id": "s", "secret": {}}
        )
        assert s.name == "projects/p/secrets/s"


class TestAddSecretVersion:
    def test_keyword_args(self, client):
        client.create_secret(parent="projects/p", secret_id="s", secret={})
        v = client.add_secret_version(
            parent="projects/p/secrets/s", payload={"data": b"hello"}
        )
        assert "versions/1" in v.name

    def test_dict_request(self, client):
        client.create_secret(
            request={"parent": "projects/p", "secret_id": "s"}
        )
        v = client.add_secret_version(
            request={
                "parent": "projects/p/secrets/s",
                "payload": {"data": b"value"},
            }
        )
        assert "versions/1" in v.name


class TestAccessSecretVersion:
    def test_keyword(self, client):
        client.create_secret(parent="projects/p", secret_id="s", secret={})
        client.add_secret_version(
            parent="projects/p/secrets/s", payload={"data": b"secret-val"}
        )
        resp = client.access_secret_version(
            name="projects/p/secrets/s/versions/1"
        )
        assert resp.payload.data == b"secret-val"

    def test_latest(self, client):
        client.create_secret(parent="projects/p", secret_id="s", secret={})
        client.add_secret_version(
            parent="projects/p/secrets/s", payload={"data": b"v1"}
        )
        client.add_secret_version(
            parent="projects/p/secrets/s", payload={"data": b"v2"}
        )
        resp = client.access_secret_version(
            name="projects/p/secrets/s/versions/latest"
        )
        assert resp.payload.data == b"v2"

    def test_dict_request(self, client):
        client.create_secret(parent="projects/p", secret_id="s", secret={})
        client.add_secret_version(
            parent="projects/p/secrets/s", payload={"data": b"val"}
        )
        resp = client.access_secret_version(
            request={"name": "projects/p/secrets/s/versions/1"}
        )
        assert resp.payload.data == b"val"


class TestGetSecret:
    def test_basic(self, client):
        client.create_secret(parent="projects/p", secret_id="s", secret={})
        s = client.get_secret(name="projects/p/secrets/s")
        assert s.name == "projects/p/secrets/s"

    def test_not_found(self, client):
        with pytest.raises(NotFound):
            client.get_secret(name="projects/p/secrets/nope")


class TestDeleteSecret:
    def test_basic(self, client):
        client.create_secret(parent="projects/p", secret_id="s", secret={})
        client.delete_secret(name="projects/p/secrets/s")
        with pytest.raises(NotFound):
            client.get_secret(name="projects/p/secrets/s")


class TestListSecrets:
    def test_basic(self, client):
        client.create_secret(parent="projects/p", secret_id="a", secret={})
        client.create_secret(parent="projects/p", secret_id="b", secret={})
        result = client.list_secrets(parent="projects/p")
        assert len(result) == 2


class TestGetSecretVersion:
    def test_basic(self, client):
        client.create_secret(parent="projects/p", secret_id="s", secret={})
        client.add_secret_version(
            parent="projects/p/secrets/s", payload={"data": b"x"}
        )
        v = client.get_secret_version(
            name="projects/p/secrets/s/versions/1"
        )
        assert v.state == SecretVersionState.ENABLED


class TestListSecretVersions:
    def test_basic(self, client):
        client.create_secret(parent="projects/p", secret_id="s", secret={})
        client.add_secret_version(
            parent="projects/p/secrets/s", payload={"data": b"a"}
        )
        client.add_secret_version(
            parent="projects/p/secrets/s", payload={"data": b"b"}
        )
        versions = client.list_secret_versions(
            parent="projects/p/secrets/s"
        )
        assert len(versions) == 2


class TestVersionStateChanges:
    def test_disable(self, client):
        client.create_secret(parent="projects/p", secret_id="s", secret={})
        client.add_secret_version(
            parent="projects/p/secrets/s", payload={"data": b"x"}
        )
        v = client.disable_secret_version(
            name="projects/p/secrets/s/versions/1"
        )
        assert v.state == SecretVersionState.DISABLED

    def test_enable(self, client):
        client.create_secret(parent="projects/p", secret_id="s", secret={})
        client.add_secret_version(
            parent="projects/p/secrets/s", payload={"data": b"x"}
        )
        client.disable_secret_version(
            name="projects/p/secrets/s/versions/1"
        )
        v = client.enable_secret_version(
            name="projects/p/secrets/s/versions/1"
        )
        assert v.state == SecretVersionState.ENABLED

    def test_destroy(self, client):
        client.create_secret(parent="projects/p", secret_id="s", secret={})
        client.add_secret_version(
            parent="projects/p/secrets/s", payload={"data": b"x"}
        )
        v = client.destroy_secret_version(
            name="projects/p/secrets/s/versions/1"
        )
        assert v.state == SecretVersionState.DESTROYED


class TestObjectRequest:
    """Test with an object that has attribute access (simulating protobuf)."""

    def test_access_with_object(self, client):
        client.create_secret(parent="projects/p", secret_id="s", secret={})
        client.add_secret_version(
            parent="projects/p/secrets/s", payload={"data": b"obj-val"}
        )

        class FakeRequest:
            name = "projects/p/secrets/s/versions/1"

        resp = client.access_secret_version(request=FakeRequest())
        assert resp.payload.data == b"obj-val"
