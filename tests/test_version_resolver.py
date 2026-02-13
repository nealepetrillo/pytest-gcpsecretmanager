"""Tests for ``_version_resolver`` module."""

import pytest

from pytest_gcpsecretmanager._version_resolver import (
    ParsedSecretName,
    ParsedVersionName,
    parse_secret_name,
    parse_version_name,
)


class TestParseSecretName:
    def test_basic(self):
        result = parse_secret_name("projects/my-proj/secrets/my-secret")
        assert result == ParsedSecretName(project="my-proj", secret_id="my-secret")
        assert result.name == "projects/my-proj/secrets/my-secret"

    def test_numeric_project(self):
        result = parse_secret_name("projects/123456/secrets/db-pass")
        assert result.project == "123456"
        assert result.secret_id == "db-pass"

    def test_invalid_missing_secrets(self):
        with pytest.raises(ValueError, match="Invalid secret name"):
            parse_secret_name("projects/p")

    def test_invalid_with_version(self):
        with pytest.raises(ValueError, match="Invalid secret name"):
            parse_secret_name("projects/p/secrets/s/versions/1")

    def test_invalid_empty(self):
        with pytest.raises(ValueError, match="Invalid secret name"):
            parse_secret_name("")


class TestParseVersionName:
    def test_numeric_version(self):
        result = parse_version_name("projects/p/secrets/s/versions/3")
        assert result == ParsedVersionName(project="p", secret_id="s", version="3")
        assert result.name == "projects/p/secrets/s/versions/3"
        assert result.secret_name == "projects/p/secrets/s"

    def test_latest_version(self):
        result = parse_version_name("projects/p/secrets/s/versions/latest")
        assert result.version == "latest"

    def test_invalid_no_version(self):
        with pytest.raises(ValueError, match="Invalid secret version name"):
            parse_version_name("projects/p/secrets/s")

    def test_invalid_empty(self):
        with pytest.raises(ValueError, match="Invalid secret version name"):
            parse_version_name("")
