"""Tests for stand-in types."""

import pytest

from pytest_gcpsecretmanager._crc32c import crc32c
from pytest_gcpsecretmanager.types import (
    AccessSecretVersionResponse,
    Replication,
    Secret,
    SecretPayload,
    SecretVersion,
    SecretVersionState,
)


class TestSecretPayload:
    def test_data_and_crc(self):
        payload = SecretPayload(data=b"hello")
        assert payload.data == b"hello"
        assert payload.data_crc32c == crc32c(b"hello")

    def test_empty_data(self):
        payload = SecretPayload(data=b"")
        assert payload.data_crc32c == crc32c(b"")

    def test_frozen(self):
        payload = SecretPayload(data=b"x")
        with pytest.raises(AttributeError):
            payload.data = b"y"  # type: ignore[misc]


class TestAccessSecretVersionResponse:
    def test_fields(self):
        payload = SecretPayload(data=b"val")
        resp = AccessSecretVersionResponse(name="projects/p/secrets/s/versions/1", payload=payload)
        assert resp.name == "projects/p/secrets/s/versions/1"
        assert resp.payload.data == b"val"


class TestSecretVersion:
    def test_defaults(self):
        sv = SecretVersion(name="projects/p/secrets/s/versions/1")
        assert sv.state == SecretVersionState.ENABLED
        assert sv.create_time is not None


class TestSecretVersionState:
    def test_values(self):
        assert SecretVersionState.ENABLED == 1
        assert SecretVersionState.DISABLED == 2
        assert SecretVersionState.DESTROYED == 3


class TestSecret:
    def test_defaults(self):
        s = Secret(name="projects/p/secrets/s")
        assert isinstance(s.replication, Replication)
        assert isinstance(s.replication.automatic, Replication.Automatic)
        assert s.labels == {}


class TestReplication:
    def test_automatic_alias(self):
        assert Replication.Automatic is not None
        r = Replication()
        assert isinstance(r.automatic, Replication.Automatic)
