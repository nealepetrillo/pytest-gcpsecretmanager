"""Lightweight stand-in types matching GCP Secret Manager protobuf shapes."""

from __future__ import annotations

import enum
from dataclasses import dataclass, field
from datetime import datetime, timezone

from pytest_gcpsecretmanager._crc32c import crc32c


class SecretVersionState(enum.IntEnum):
    STATE_UNSPECIFIED = 0
    ENABLED = 1
    DISABLED = 2
    DESTROYED = 3


@dataclass(frozen=True)
class SecretPayload:
    data: bytes
    data_crc32c: int = field(init=False)

    def __post_init__(self) -> None:
        object.__setattr__(self, "data_crc32c", crc32c(self.data))


@dataclass(frozen=True)
class AccessSecretVersionResponse:
    name: str
    payload: SecretPayload


@dataclass(frozen=True)
class SecretVersion:
    name: str
    create_time: datetime = field(default_factory=lambda: datetime.now(timezone.utc))
    state: SecretVersionState = SecretVersionState.ENABLED


@dataclass(frozen=True)
class ReplicationAutomatic:
    pass


@dataclass(frozen=True)
class Replication:
    automatic: ReplicationAutomatic = field(default_factory=ReplicationAutomatic)

    Automatic = ReplicationAutomatic


@dataclass(frozen=True)
class Secret:
    name: str
    replication: Replication = field(default_factory=Replication)
    create_time: datetime = field(default_factory=lambda: datetime.now(timezone.utc))
    labels: dict[str, str] = field(default_factory=dict)
