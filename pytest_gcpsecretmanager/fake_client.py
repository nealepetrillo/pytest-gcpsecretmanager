"""Fake synchronous ``SecretManagerServiceClient``."""

from __future__ import annotations

from collections import deque
from dataclasses import dataclass
from typing import Any

from pytest_gcpsecretmanager._version_resolver import (
    parse_secret_name,
    parse_version_name,
)
from pytest_gcpsecretmanager.state import SecretStore
from pytest_gcpsecretmanager.types import (
    AccessSecretVersionResponse,
    Secret,
    SecretVersion,
)


# ------------------------------------------------------------------
# Failure injection
# ------------------------------------------------------------------


@dataclass
class _FailureEntry:
    exception: Exception
    remaining: int | None  # None = permanent


class _FailureInjector:
    """Manages per-method failure queues for the fake client."""

    def __init__(self) -> None:
        self._queues: dict[str, deque[_FailureEntry]] = {}

    def add_transient_failure(
        self, method: str, exception: Exception, count: int = 1
    ) -> None:
        self._queues.setdefault(method, deque()).append(
            _FailureEntry(exception=exception, remaining=count)
        )

    def add_permanent_failure(self, method: str, exception: Exception) -> None:
        self._queues.setdefault(method, deque()).append(
            _FailureEntry(exception=exception, remaining=None)
        )

    def check(self, method: str) -> None:
        """Raise the next queued failure for *method*, if any."""
        q = self._queues.get(method)
        if not q:
            return
        entry = q[0]
        if entry.remaining is None:
            # permanent
            raise entry.exception
        entry.remaining -= 1
        if entry.remaining <= 0:
            q.popleft()
        raise entry.exception

    def clear(self) -> None:
        self._queues.clear()


# ------------------------------------------------------------------
# Request argument extraction helpers
# ------------------------------------------------------------------


def _extract(request: Any, kwargs: dict[str, Any], key: str) -> Any:
    """Extract *key* from the request dict/object or from **kwargs."""
    if request is not None:
        if isinstance(request, dict):
            return request.get(key)
        return getattr(request, key, None)
    return kwargs.get(key)


def _extract_payload_data(request: Any, kwargs: dict[str, Any]) -> bytes:
    """Extract payload data from request, handling dict and object forms."""
    payload = _extract(request, kwargs, "payload")
    if payload is None:
        return b""
    if isinstance(payload, dict):
        data: Any = payload.get("data", b"")
    else:
        data = getattr(payload, "data", b"")
    if isinstance(data, str):
        return data.encode("utf-8")
    return bytes(data)


# ------------------------------------------------------------------
# Fake client
# ------------------------------------------------------------------


class FakeSecretManagerServiceClient:
    """Drop-in replacement for ``google.cloud.secretmanager.SecretManagerServiceClient``."""

    _store: SecretStore | None = None
    _failure_injector: _FailureInjector | None = None

    def __init__(self, *args: Any, **kwargs: Any) -> None:
        # Ignore all constructor arguments (credentials, transport, etc.)
        pass

    @property
    def _s(self) -> SecretStore:
        assert self._store is not None, (
            "FakeSecretManagerServiceClient._store not set — "
            "is the secret_manager fixture active?"
        )
        return self._store

    @property
    def failures(self) -> _FailureInjector:
        assert self._failure_injector is not None
        return self._failure_injector

    # -- static path helpers ------------------------------------------

    @staticmethod
    def secret_path(project: str, secret: str) -> str:
        return f"projects/{project}/secrets/{secret}"

    @staticmethod
    def secret_version_path(project: str, secret: str, version: str) -> str:
        return f"projects/{project}/secrets/{secret}/versions/{version}"

    # -- API methods --------------------------------------------------

    def create_secret(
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

    def get_secret(
        self, request: Any = None, *, name: str | None = None, **kw: Any
    ) -> Secret:
        self.failures.check("get_secret")
        name = _extract(request, {"name": name}, "name") or ""
        parsed = parse_secret_name(name)
        return self._s.get_secret(parsed.project, parsed.secret_id)

    def delete_secret(
        self, request: Any = None, *, name: str | None = None, **kw: Any
    ) -> None:
        self.failures.check("delete_secret")
        name = _extract(request, {"name": name}, "name") or ""
        parsed = parse_secret_name(name)
        self._s.delete_secret(parsed.project, parsed.secret_id)

    def list_secrets(
        self, request: Any = None, *, parent: str | None = None, **kw: Any
    ) -> list[Secret]:
        self.failures.check("list_secrets")
        parent = _extract(request, {"parent": parent}, "parent") or ""
        # parent is "projects/{project}"
        project = parent.removeprefix("projects/")
        return self._s.list_secrets(project)

    def add_secret_version(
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

    def get_secret_version(
        self, request: Any = None, *, name: str | None = None, **kw: Any
    ) -> SecretVersion:
        self.failures.check("get_secret_version")
        name = _extract(request, {"name": name}, "name") or ""
        parsed = parse_version_name(name)
        return self._s.get_secret_version(
            parsed.project, parsed.secret_id, parsed.version
        )

    def access_secret_version(
        self, request: Any = None, *, name: str | None = None, **kw: Any
    ) -> AccessSecretVersionResponse:
        self.failures.check("access_secret_version")
        name = _extract(request, {"name": name}, "name") or ""
        parsed = parse_version_name(name)
        return self._s.access_secret_version(
            parsed.project, parsed.secret_id, parsed.version
        )

    def destroy_secret_version(
        self, request: Any = None, *, name: str | None = None, **kw: Any
    ) -> SecretVersion:
        self.failures.check("destroy_secret_version")
        name = _extract(request, {"name": name}, "name") or ""
        parsed = parse_version_name(name)
        return self._s.destroy_secret_version(
            parsed.project, parsed.secret_id, parsed.version
        )

    def disable_secret_version(
        self, request: Any = None, *, name: str | None = None, **kw: Any
    ) -> SecretVersion:
        self.failures.check("disable_secret_version")
        name = _extract(request, {"name": name}, "name") or ""
        parsed = parse_version_name(name)
        return self._s.disable_secret_version(
            parsed.project, parsed.secret_id, parsed.version
        )

    def enable_secret_version(
        self, request: Any = None, *, name: str | None = None, **kw: Any
    ) -> SecretVersion:
        self.failures.check("enable_secret_version")
        name = _extract(request, {"name": name}, "name") or ""
        parsed = parse_version_name(name)
        return self._s.enable_secret_version(
            parsed.project, parsed.secret_id, parsed.version
        )

    def list_secret_versions(
        self, request: Any = None, *, parent: str | None = None, **kw: Any
    ) -> list[SecretVersion]:
        self.failures.check("list_secret_versions")
        parent = _extract(request, {"parent": parent}, "parent") or ""
        parsed = parse_secret_name(parent)
        return self._s.list_secret_versions(parsed.project, parsed.secret_id)
