"""In-memory data model for GCP Secret Manager."""

from __future__ import annotations

import threading
from dataclasses import dataclass, field
from datetime import datetime, timezone

from pytest_gcpsecretmanager.exceptions import (
    AlreadyExists,
    FailedPrecondition,
    NotFound,
)
from pytest_gcpsecretmanager.types import (
    AccessSecretVersionResponse,
    Secret,
    SecretPayload,
    SecretVersion,
    SecretVersionState,
)

DEFAULT_PROJECT = "test-project"


@dataclass
class StoredSecretVersion:
    version_number: int
    data: bytes
    state: SecretVersionState = SecretVersionState.ENABLED
    create_time: datetime = field(default_factory=lambda: datetime.now(timezone.utc))


@dataclass
class StoredSecret:
    project: str
    secret_id: str
    versions: dict[int, StoredSecretVersion] = field(default_factory=dict)
    next_version: int = 1
    create_time: datetime = field(default_factory=lambda: datetime.now(timezone.utc))
    labels: dict[str, str] = field(default_factory=dict)

    @property
    def name(self) -> str:
        return f"projects/{self.project}/secrets/{self.secret_id}"


class SecretStore:
    """Thread-safe in-memory secret store matching GCP Secret Manager semantics."""

    def __init__(self, default_project: str = DEFAULT_PROJECT) -> None:
        self.default_project = default_project
        self._lock = threading.Lock()
        # keyed by (project, secret_id)
        self._secrets: dict[tuple[str, str], StoredSecret] = {}

    def _key(self, project: str, secret_id: str) -> tuple[str, str]:
        return (project, secret_id)

    # ------------------------------------------------------------------
    # Low-level API (matches GCP semantics)
    # ------------------------------------------------------------------

    def create_secret(
        self,
        project: str,
        secret_id: str,
        *,
        labels: dict[str, str] | None = None,
    ) -> Secret:
        key = self._key(project, secret_id)
        with self._lock:
            if key in self._secrets:
                raise AlreadyExists(
                    f"Secret already exists: projects/{project}/secrets/{secret_id}"
                )
            stored = StoredSecret(
                project=project,
                secret_id=secret_id,
                labels=labels or {},
            )
            self._secrets[key] = stored
            return Secret(
                name=stored.name,
                create_time=stored.create_time,
                labels=stored.labels,
            )

    def get_secret(self, project: str, secret_id: str) -> Secret:
        key = self._key(project, secret_id)
        with self._lock:
            stored = self._secrets.get(key)
            if stored is None:
                raise NotFound(
                    f"Secret not found: projects/{project}/secrets/{secret_id}"
                )
            return Secret(
                name=stored.name,
                create_time=stored.create_time,
                labels=stored.labels,
            )

    def delete_secret(self, project: str, secret_id: str) -> None:
        key = self._key(project, secret_id)
        with self._lock:
            if key not in self._secrets:
                raise NotFound(
                    f"Secret not found: projects/{project}/secrets/{secret_id}"
                )
            del self._secrets[key]

    def list_secrets(self, project: str) -> list[Secret]:
        with self._lock:
            return [
                Secret(
                    name=s.name,
                    create_time=s.create_time,
                    labels=s.labels,
                )
                for (p, _), s in self._secrets.items()
                if p == project
            ]

    def add_secret_version(
        self, project: str, secret_id: str, data: bytes
    ) -> SecretVersion:
        key = self._key(project, secret_id)
        with self._lock:
            stored = self._secrets.get(key)
            if stored is None:
                raise NotFound(
                    f"Secret not found: projects/{project}/secrets/{secret_id}"
                )
            ver = StoredSecretVersion(
                version_number=stored.next_version,
                data=data,
            )
            stored.versions[stored.next_version] = ver
            stored.next_version += 1
            return SecretVersion(
                name=f"{stored.name}/versions/{ver.version_number}",
                create_time=ver.create_time,
                state=ver.state,
            )

    def get_secret_version(
        self, project: str, secret_id: str, version: str
    ) -> SecretVersion:
        key = self._key(project, secret_id)
        with self._lock:
            stored = self._secrets.get(key)
            if stored is None:
                raise NotFound(
                    f"Secret not found: projects/{project}/secrets/{secret_id}"
                )
            ver = self._resolve_version(stored, version)
            return SecretVersion(
                name=f"{stored.name}/versions/{ver.version_number}",
                create_time=ver.create_time,
                state=ver.state,
            )

    def list_secret_versions(self, project: str, secret_id: str) -> list[SecretVersion]:
        key = self._key(project, secret_id)
        with self._lock:
            stored = self._secrets.get(key)
            if stored is None:
                raise NotFound(
                    f"Secret not found: projects/{project}/secrets/{secret_id}"
                )
            return [
                SecretVersion(
                    name=f"{stored.name}/versions/{v.version_number}",
                    create_time=v.create_time,
                    state=v.state,
                )
                for v in stored.versions.values()
            ]

    def access_secret_version(
        self, project: str, secret_id: str, version: str
    ) -> AccessSecretVersionResponse:
        key = self._key(project, secret_id)
        with self._lock:
            stored = self._secrets.get(key)
            if stored is None:
                raise NotFound(
                    f"Secret not found: projects/{project}/secrets/{secret_id}"
                )
            ver = self._resolve_version(stored, version)
            if ver.state == SecretVersionState.DISABLED:
                raise FailedPrecondition(
                    f"Secret version is disabled: "
                    f"{stored.name}/versions/{ver.version_number}"
                )
            if ver.state == SecretVersionState.DESTROYED:
                raise NotFound(
                    f"Secret version is destroyed: "
                    f"{stored.name}/versions/{ver.version_number}"
                )
            return AccessSecretVersionResponse(
                name=f"{stored.name}/versions/{ver.version_number}",
                payload=SecretPayload(data=ver.data),
            )

    def destroy_secret_version(
        self, project: str, secret_id: str, version: str
    ) -> SecretVersion:
        return self._set_version_state(
            project, secret_id, version, SecretVersionState.DESTROYED
        )

    def disable_secret_version(
        self, project: str, secret_id: str, version: str
    ) -> SecretVersion:
        return self._set_version_state(
            project, secret_id, version, SecretVersionState.DISABLED
        )

    def enable_secret_version(
        self, project: str, secret_id: str, version: str
    ) -> SecretVersion:
        return self._set_version_state(
            project, secret_id, version, SecretVersionState.ENABLED
        )

    # ------------------------------------------------------------------
    # High-level convenience API
    # ------------------------------------------------------------------

    def set_secret(
        self,
        secret_id: str,
        value: str | bytes,
        *,
        project: str | None = None,
    ) -> None:
        """Create-or-update a secret with a single version."""
        proj = project or self.default_project
        data = value.encode("utf-8") if isinstance(value, str) else value
        key = self._key(proj, secret_id)
        with self._lock:
            if key not in self._secrets:
                self._secrets[key] = StoredSecret(project=proj, secret_id=secret_id)
            stored = self._secrets[key]
            ver = StoredSecretVersion(
                version_number=stored.next_version,
                data=data,
            )
            stored.versions[stored.next_version] = ver
            stored.next_version += 1

    def set_secret_sequence(
        self,
        secret_id: str,
        values: list[str | bytes],
        *,
        project: str | None = None,
    ) -> None:
        """Create a secret and add multiple versions."""
        proj = project or self.default_project
        key = self._key(proj, secret_id)
        with self._lock:
            if key not in self._secrets:
                self._secrets[key] = StoredSecret(project=proj, secret_id=secret_id)
            stored = self._secrets[key]
            for value in values:
                data = value.encode("utf-8") if isinstance(value, str) else value
                ver = StoredSecretVersion(
                    version_number=stored.next_version,
                    data=data,
                )
                stored.versions[stored.next_version] = ver
                stored.next_version += 1

    # ------------------------------------------------------------------
    # Internals
    # ------------------------------------------------------------------

    def _resolve_version(
        self, stored: StoredSecret, version: str
    ) -> StoredSecretVersion:
        """Resolve a version string (number or "latest") to a StoredSecretVersion.

        Must be called while holding ``self._lock``.
        """
        if version == "latest":
            # Scan in descending order, return first ENABLED
            for v in sorted(
                stored.versions.values(),
                key=lambda v: v.version_number,
                reverse=True,
            ):
                if v.state == SecretVersionState.ENABLED:
                    return v
            raise NotFound(f"No enabled version found for secret: {stored.name}")

        try:
            ver_num = int(version)
        except ValueError:
            raise NotFound(f"Invalid version: {version!r}")

        ver = stored.versions.get(ver_num)
        if ver is None:
            raise NotFound(
                f"Secret version not found: {stored.name}/versions/{version}"
            )
        return ver

    def _set_version_state(
        self,
        project: str,
        secret_id: str,
        version: str,
        state: SecretVersionState,
    ) -> SecretVersion:
        key = self._key(project, secret_id)
        with self._lock:
            stored = self._secrets.get(key)
            if stored is None:
                raise NotFound(
                    f"Secret not found: projects/{project}/secrets/{secret_id}"
                )
            ver = self._resolve_version(stored, version)
            ver.state = state
            return SecretVersion(
                name=f"{stored.name}/versions/{ver.version_number}",
                create_time=ver.create_time,
                state=ver.state,
            )
