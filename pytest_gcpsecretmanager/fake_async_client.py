"""Fake asynchronous ``SecretManagerServiceAsyncClient``."""

from __future__ import annotations

from typing import Any

from pytest_gcpsecretmanager._version_resolver import (
    parse_secret_name,
    parse_version_name,
)
from pytest_gcpsecretmanager.fake_client import (
    _FailureInjector,
    _extract,
    _extract_payload_data,
)
from pytest_gcpsecretmanager.state import SecretStore
from pytest_gcpsecretmanager.types import (
    AccessSecretVersionResponse,
    Secret,
    SecretVersion,
)


class FakeSecretManagerServiceAsyncClient:
    """Async drop-in replacement for ``SecretManagerServiceAsyncClient``."""

    _store: SecretStore | None = None
    _failure_injector: _FailureInjector | None = None

    def __init__(self, *args: Any, **kwargs: Any) -> None:
        pass

    @property
    def _s(self) -> SecretStore:
        assert self._store is not None, (
            "FakeSecretManagerServiceAsyncClient._store not set — "
            "is the secret_manager fixture active?"
        )
        return self._store

    @property
    def failures(self) -> _FailureInjector:
        assert self._failure_injector is not None
        return self._failure_injector

    @staticmethod
    def secret_path(project: str, secret: str) -> str:
        return f"projects/{project}/secrets/{secret}"

    @staticmethod
    def secret_version_path(project: str, secret: str, version: str) -> str:
        return f"projects/{project}/secrets/{secret}/versions/{version}"

    async def create_secret(
        self,
        request: Any = None,
        *,
        parent: str | None = None,
        secret_id: str | None = None,
        secret: Any = None,
        **kw: Any,
    ) -> Secret:
        self.failures.check("create_secret")
        parent = _extract(request, {"parent": parent}, "parent") or ""
        secret_id = _extract(request, {"secret_id": secret_id}, "secret_id") or ""
        parsed = parse_secret_name(f"{parent}/secrets/__placeholder__")
        project = parsed.project
        return self._s.create_secret(project, secret_id)

    async def get_secret(
        self, request: Any = None, *, name: str | None = None, **kw: Any
    ) -> Secret:
        self.failures.check("get_secret")
        name = _extract(request, {"name": name}, "name") or ""
        parsed = parse_secret_name(name)
        return self._s.get_secret(parsed.project, parsed.secret_id)

    async def delete_secret(
        self, request: Any = None, *, name: str | None = None, **kw: Any
    ) -> None:
        self.failures.check("delete_secret")
        name = _extract(request, {"name": name}, "name") or ""
        parsed = parse_secret_name(name)
        self._s.delete_secret(parsed.project, parsed.secret_id)

    async def list_secrets(
        self, request: Any = None, *, parent: str | None = None, **kw: Any
    ) -> list[Secret]:
        self.failures.check("list_secrets")
        parent = _extract(request, {"parent": parent}, "parent") or ""
        project = parent.removeprefix("projects/")
        return self._s.list_secrets(project)

    async def add_secret_version(
        self,
        request: Any = None,
        *,
        parent: str | None = None,
        payload: Any = None,
        **kw: Any,
    ) -> SecretVersion:
        self.failures.check("add_secret_version")
        parent = _extract(request, {"parent": parent}, "parent") or ""
        data = _extract_payload_data(request, {"payload": payload})
        parsed = parse_secret_name(parent)
        return self._s.add_secret_version(parsed.project, parsed.secret_id, data)

    async def get_secret_version(
        self, request: Any = None, *, name: str | None = None, **kw: Any
    ) -> SecretVersion:
        self.failures.check("get_secret_version")
        name = _extract(request, {"name": name}, "name") or ""
        parsed = parse_version_name(name)
        return self._s.get_secret_version(
            parsed.project, parsed.secret_id, parsed.version
        )

    async def access_secret_version(
        self, request: Any = None, *, name: str | None = None, **kw: Any
    ) -> AccessSecretVersionResponse:
        self.failures.check("access_secret_version")
        name = _extract(request, {"name": name}, "name") or ""
        parsed = parse_version_name(name)
        return self._s.access_secret_version(
            parsed.project, parsed.secret_id, parsed.version
        )

    async def destroy_secret_version(
        self, request: Any = None, *, name: str | None = None, **kw: Any
    ) -> SecretVersion:
        self.failures.check("destroy_secret_version")
        name = _extract(request, {"name": name}, "name") or ""
        parsed = parse_version_name(name)
        return self._s.destroy_secret_version(
            parsed.project, parsed.secret_id, parsed.version
        )

    async def disable_secret_version(
        self, request: Any = None, *, name: str | None = None, **kw: Any
    ) -> SecretVersion:
        self.failures.check("disable_secret_version")
        name = _extract(request, {"name": name}, "name") or ""
        parsed = parse_version_name(name)
        return self._s.disable_secret_version(
            parsed.project, parsed.secret_id, parsed.version
        )

    async def enable_secret_version(
        self, request: Any = None, *, name: str | None = None, **kw: Any
    ) -> SecretVersion:
        self.failures.check("enable_secret_version")
        name = _extract(request, {"name": name}, "name") or ""
        parsed = parse_version_name(name)
        return self._s.enable_secret_version(
            parsed.project, parsed.secret_id, parsed.version
        )

    async def list_secret_versions(
        self, request: Any = None, *, parent: str | None = None, **kw: Any
    ) -> list[SecretVersion]:
        self.failures.check("list_secret_versions")
        parent = _extract(request, {"parent": parent}, "parent") or ""
        parsed = parse_secret_name(parent)
        return self._s.list_secret_versions(parsed.project, parsed.secret_id)
