"""Tests for ``SecretStore`` in-memory data model."""

import threading

import pytest

from pytest_gcpsecretmanager.exceptions import (
    AlreadyExists,
    FailedPrecondition,
    NotFound,
)
from pytest_gcpsecretmanager.state import SecretStore
from pytest_gcpsecretmanager.types import SecretVersionState


@pytest.fixture()
def store():
    return SecretStore(default_project="test-proj")


class TestCreateSecret:
    def test_basic(self, store):
        s = store.create_secret("p", "my-secret")
        assert s.name == "projects/p/secrets/my-secret"

    def test_duplicate_raises(self, store):
        store.create_secret("p", "s")
        with pytest.raises(AlreadyExists):
            store.create_secret("p", "s")

    def test_labels(self, store):
        s = store.create_secret("p", "s", labels={"env": "test"})
        assert s.labels == {"env": "test"}


class TestGetSecret:
    def test_found(self, store):
        store.create_secret("p", "s")
        s = store.get_secret("p", "s")
        assert s.name == "projects/p/secrets/s"

    def test_not_found(self, store):
        with pytest.raises(NotFound):
            store.get_secret("p", "nope")


class TestDeleteSecret:
    def test_delete_existing(self, store):
        store.create_secret("p", "s")
        store.delete_secret("p", "s")
        with pytest.raises(NotFound):
            store.get_secret("p", "s")

    def test_delete_nonexistent(self, store):
        with pytest.raises(NotFound):
            store.delete_secret("p", "nope")


class TestListSecrets:
    def test_empty(self, store):
        assert store.list_secrets("p") == []

    def test_filters_by_project(self, store):
        store.create_secret("p1", "a")
        store.create_secret("p2", "b")
        result = store.list_secrets("p1")
        assert len(result) == 1
        assert result[0].name == "projects/p1/secrets/a"


class TestAddSecretVersion:
    def test_basic(self, store):
        store.create_secret("p", "s")
        v = store.add_secret_version("p", "s", b"data")
        assert v.name == "projects/p/secrets/s/versions/1"
        assert v.state == SecretVersionState.ENABLED

    def test_increments_version(self, store):
        store.create_secret("p", "s")
        v1 = store.add_secret_version("p", "s", b"a")
        v2 = store.add_secret_version("p", "s", b"b")
        assert "versions/1" in v1.name
        assert "versions/2" in v2.name

    def test_not_found(self, store):
        with pytest.raises(NotFound):
            store.add_secret_version("p", "nope", b"x")


class TestAccessSecretVersion:
    def test_by_number(self, store):
        store.create_secret("p", "s")
        store.add_secret_version("p", "s", b"hello")
        resp = store.access_secret_version("p", "s", "1")
        assert resp.payload.data == b"hello"
        assert "versions/1" in resp.name

    def test_latest(self, store):
        store.create_secret("p", "s")
        store.add_secret_version("p", "s", b"old")
        store.add_secret_version("p", "s", b"new")
        resp = store.access_secret_version("p", "s", "latest")
        assert resp.payload.data == b"new"

    def test_latest_skips_disabled(self, store):
        store.create_secret("p", "s")
        store.add_secret_version("p", "s", b"v1")
        store.add_secret_version("p", "s", b"v2")
        store.disable_secret_version("p", "s", "2")
        resp = store.access_secret_version("p", "s", "latest")
        assert resp.payload.data == b"v1"

    def test_disabled_raises(self, store):
        store.create_secret("p", "s")
        store.add_secret_version("p", "s", b"data")
        store.disable_secret_version("p", "s", "1")
        with pytest.raises(FailedPrecondition):
            store.access_secret_version("p", "s", "1")

    def test_destroyed_raises(self, store):
        store.create_secret("p", "s")
        store.add_secret_version("p", "s", b"data")
        store.destroy_secret_version("p", "s", "1")
        with pytest.raises(NotFound):
            store.access_secret_version("p", "s", "1")

    def test_secret_not_found(self, store):
        with pytest.raises(NotFound):
            store.access_secret_version("p", "nope", "1")


class TestVersionStateTransitions:
    def test_disable(self, store):
        store.create_secret("p", "s")
        store.add_secret_version("p", "s", b"x")
        v = store.disable_secret_version("p", "s", "1")
        assert v.state == SecretVersionState.DISABLED

    def test_enable(self, store):
        store.create_secret("p", "s")
        store.add_secret_version("p", "s", b"x")
        store.disable_secret_version("p", "s", "1")
        v = store.enable_secret_version("p", "s", "1")
        assert v.state == SecretVersionState.ENABLED

    def test_destroy(self, store):
        store.create_secret("p", "s")
        store.add_secret_version("p", "s", b"x")
        v = store.destroy_secret_version("p", "s", "1")
        assert v.state == SecretVersionState.DESTROYED


class TestGetSecretVersion:
    def test_basic(self, store):
        store.create_secret("p", "s")
        store.add_secret_version("p", "s", b"data")
        v = store.get_secret_version("p", "s", "1")
        assert v.state == SecretVersionState.ENABLED

    def test_not_found_secret(self, store):
        with pytest.raises(NotFound):
            store.get_secret_version("p", "nope", "1")

    def test_not_found_version(self, store):
        store.create_secret("p", "s")
        with pytest.raises(NotFound):
            store.get_secret_version("p", "s", "99")


class TestListSecretVersions:
    def test_empty(self, store):
        store.create_secret("p", "s")
        assert store.list_secret_versions("p", "s") == []

    def test_multiple(self, store):
        store.create_secret("p", "s")
        store.add_secret_version("p", "s", b"a")
        store.add_secret_version("p", "s", b"b")
        versions = store.list_secret_versions("p", "s")
        assert len(versions) == 2


class TestSetSecret:
    def test_creates_and_adds_version(self, store):
        store.set_secret("my-secret", "hello")
        resp = store.access_secret_version("test-proj", "my-secret", "latest")
        assert resp.payload.data == b"hello"

    def test_updates_existing(self, store):
        store.set_secret("s", "v1")
        store.set_secret("s", "v2")
        resp = store.access_secret_version("test-proj", "s", "latest")
        assert resp.payload.data == b"v2"

    def test_bytes_value(self, store):
        store.set_secret("s", b"\x00\x01\x02")
        resp = store.access_secret_version("test-proj", "s", "latest")
        assert resp.payload.data == b"\x00\x01\x02"

    def test_custom_project(self, store):
        store.set_secret("s", "val", project="custom")
        resp = store.access_secret_version("custom", "s", "latest")
        assert resp.payload.data == b"val"


class TestSetSecretSequence:
    def test_multiple_versions(self, store):
        store.set_secret_sequence("s", ["a", "b", "c"])
        resp = store.access_secret_version("test-proj", "s", "latest")
        assert resp.payload.data == b"c"
        # Check version 1
        resp = store.access_secret_version("test-proj", "s", "1")
        assert resp.payload.data == b"a"

    def test_mixed_types(self, store):
        store.set_secret_sequence("s", ["text", b"bytes"])
        r1 = store.access_secret_version("test-proj", "s", "1")
        r2 = store.access_secret_version("test-proj", "s", "2")
        assert r1.payload.data == b"text"
        assert r2.payload.data == b"bytes"


class TestThreadSafety:
    def test_concurrent_writes(self, store):
        store.create_secret("p", "s")
        errors = []

        def add_versions():
            try:
                for _ in range(50):
                    store.add_secret_version("p", "s", b"data")
            except Exception as e:
                errors.append(e)

        threads = [threading.Thread(target=add_versions) for _ in range(4)]
        for t in threads:
            t.start()
        for t in threads:
            t.join()

        assert not errors
        versions = store.list_secret_versions("p", "s")
        assert len(versions) == 200
